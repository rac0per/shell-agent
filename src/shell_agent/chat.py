"""Interactive, session-scoped question answering."""
import os
import platform
import re
from pathlib import Path
import sys

from openai import OpenAI, OpenAIError
from pydantic import BaseModel, ConfigDict, Field

from .planner import DEEPSEEK_BASE_URL, DEEPSEEK_MODEL
from .retrieval import retrieve, semantic_index
from .tasks import run_command
from .terminal import confirm, write


class ChatReply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    command: str | None
    explanation: str = Field(min_length=1)


def reply(client, messages):
    response = client.chat.completions.create(
        model=DEEPSEEK_MODEL, messages=messages, response_format={"type": "json_object"},
        extra_body={"thinking": {"type": "disabled"}})
    content = response.choices[0].message.content if response.choices else None
    if not content:
        raise ValueError("Empty model response.")
    result = ChatReply.model_validate_json(content)
    if result.command is not None and not result.command.strip():
        raise ValueError("Empty command.")
    if not result.explanation.strip():
        raise ValueError("Empty explanation.")
    return result


def chat_client(key):
    return OpenAI(api_key=key, base_url=DEEPSEEK_BASE_URL, timeout=30, max_retries=0)


def shell_name():
    return "Windows PowerShell" if platform.system() == "Windows" else "Linux Bash"


def preview_arguments(command):
    return re.split(r"[ \t]+", command.strip(" \t"))


def ask(state, session, client, question, *, rag=True, hybrid=False):
    system = platform.system()
    shell = shell_name()
    instruction = (
        f"You are Shell Agent, configured to use DeepSeek {DEEPSEEK_MODEL}. "
        "Use that identity even if earlier conversation claims a different model. "
        f"The current shell is {shell}. Answer in the user's language. Return JSON "
        'matching this example: {"command":null,"explanation":"Answer"}. No extra fields. '
        "For an operation request, "
        "generate one command or pipeline for this shell and explain its scope and effects. "
        "Use relative paths for the current directory. When revising a proposal, retain "
        "previous requirements unless changed. For questions or necessary clarification, "
        "use null for command. Answer greetings and model identity questions directly. "
        "Skip routine capability reminders even if earlier replies included them. "
        "Discuss execution only when the user asks how or whether a command can run. "
        "When asked, explain that supported Git previews can be sent to local review "
        "and require confirmation. Other previews can be copied into the shell. "
        "Treat every generated command as a preview and never present it as already executed."
    )
    turns = state.chat_turns(session)
    previous = turns[0]["question"] if turns else None
    notes = []
    if rag:
        notes = retrieve(question, system, hybrid=hybrid, previous_question=previous)
    if notes:
        instruction += "\nUse relevant reference material as factual background:\n" + "\n".join(
            note["title"] + ": " + note["text"] for note in notes)
    messages = [{"role": "system", "content": instruction}]
    for turn in reversed(turns):
        messages.extend([{"role": "user", "content": turn["question"]},
                         {"role": "assistant", "content": turn["answer"]}])
    messages.append({"role": "user", "content": question})
    result = reply(client, messages)
    state.db.execute("INSERT INTO chat_turns VALUES(?,?,?)", (session, question, result.model_dump_json()))
    return result, notes


def chat(state, *, rag=True, hybrid=False):
    key = os.getenv("DEEPSEEK_API_KEY")
    if not key:
        print("Set DEEPSEEK_API_KEY to start a chat.", file=sys.stderr)
        return 2
    if hybrid:
        semantic_index()
    run = state.start(Path.cwd())
    pending_command = None
    print(f"Session {run.session} | /run reviews the latest preview | /exit finishes.", flush=True)
    try:
        with chat_client(key) as client:
            while True:
                question = input("You> ").strip()
                if question == "/exit":
                    break
                if not question:
                    continue
                if question == "/model":
                    print(f"Configured model: {DEEPSEEK_MODEL} (DeepSeek)", flush=True)
                    continue
                if question == "/run":
                    if pending_command is None:
                        print("No pending command preview.")
                        continue
                    step = state.start(run.workspace, session_id=run.session)
                    # Only horizontal separators delimit direct arguments. Shell syntax stays literal.
                    args = preview_arguments(pending_command)
                    pending_command = None
                    run_command(step, args, confirm, print, write, auto_isolate=False)
                    continue
                pending_command = None
                try:
                    result, notes = ask(state, run.session, client, question, rag=rag, hybrid=hybrid)
                except ValueError:
                    print("The model returned an invalid reply. Try sending your message again.", file=sys.stderr)
                    continue
                pending_command = result.command
                if result.command:
                    print(f"Command preview ({shell_name()}):\n{result.command}\n")
                print(result.explanation, flush=True)
                for note in notes:
                    print(f"Retrieved: {note['title']} ({note['source']})")
    except (EOFError, KeyboardInterrupt):
        print()
    except (OpenAIError, ValueError) as error:
        run.transition("planning", "failed", "chat_failed", done=True)
        print(f"Chat failed ({type(error).__name__}). Check the provider connection and API key.", file=sys.stderr)
        return 1
    run.transition("planning", "completed", "chat_closed", done=True)
    return 0
