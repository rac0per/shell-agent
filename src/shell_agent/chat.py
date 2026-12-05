"""Interactive, session-scoped question answering."""
import os
import platform
from pathlib import Path
import sys

from openai import OpenAI, OpenAIError
from pydantic import BaseModel, ConfigDict, Field


from .retrieval import retrieve


class ChatReply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    command: str | None
    explanation: str = Field(min_length=1)


def reply(client, messages):
    response = client.chat.completions.create(
        model="deepseek-flash", messages=messages, response_format={"type": "json_object"},
        extra_body={"thinking": {"type": "disabled"}})
    content = response.choices[0].message.content if response.choices else None
    if not content:
        raise ValueError("Empty model response.")
    result = ChatReply.model_validate_json(content)
    if result.command is not None and not result.command.strip():
        raise ValueError("Empty command.")
    return result



def chat(state, *, rag=True):
    key = os.getenv("DEEPSEEK_API_KEY")
    if not key:
        print("Set DEEPSEEK_API_KEY to start a chat.", file=sys.stderr)
        return 2
    run = state.start(Path.cwd())
    print(f"Session {run.session} | Type /exit to finish.", flush=True)
    try:
        with OpenAI(api_key=key, base_url="https://api.deepseek.com", timeout=30, max_retries=0) as client:
            while True:
                question = input("You> ").strip()
                if question == "/exit":
                    break
                if not question:
                    continue
                shell = "Windows PowerShell" if platform.system() == "Windows" else "Linux Bash"
                instruction = (
                    f"The current shell is {shell}. Answer in the user's language. Return JSON "
                    'matching this example: {"command":null,"explanation":"Answer"}. No extra fields. '
                    "For an operation request, "
                    "generate one command or pipeline for this shell and explain its scope and effects. "
                    "Use relative paths for the current directory. When revising a proposal, retain "
                    "previous requirements unless changed. For questions or necessary clarification, "
                    "use null for command. You have no tools. Never claim to have run the command."
                )
                notes = retrieve(question, platform.system()) if rag else []
                if notes:
                    instruction += "\nUse relevant reference material as factual background:\n" + "\n".join(
                        note["title"] + ": " + note["text"] for note in notes)
                messages = [{"role": "system", "content": instruction}]
                turns = state.db.execute(
                    "SELECT question,answer FROM chat_turns WHERE session=? ORDER BY rowid DESC LIMIT 12",
                    (run.session,)).fetchall()
                for turn in reversed(turns):
                    messages.extend([{"role": "user", "content": turn["question"]},
                                     {"role": "assistant", "content": turn["answer"]}])
                messages.append({"role": "user", "content": question})
                result = reply(client, messages)
                state.db.execute("INSERT INTO chat_turns VALUES(?,?,?)", (run.session, question, result.model_dump_json()))
                if result.command:
                    print(f"Command preview ({shell}):\n{result.command}\n")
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
