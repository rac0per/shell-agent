"""Interactive, session-scoped question answering."""
import os
from pathlib import Path
import sys

from openai import OpenAI, OpenAIError


def chat(state):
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
                messages = [{"role": "system", "content": "Answer the user's questions in their language. You have no tools or local system access."}]
                turns = state.db.execute(
                    "SELECT question,answer FROM chat_turns WHERE session=? ORDER BY rowid DESC LIMIT 12",
                    (run.session,)).fetchall()
                for turn in reversed(turns):
                    messages.extend([{"role": "user", "content": turn["question"]},
                                     {"role": "assistant", "content": turn["answer"]}])
                messages.append({"role": "user", "content": question})
                response = client.chat.completions.create(model="deepseek-flash", messages=messages,
                    extra_body={"thinking": {"type": "disabled"}})
                answer = response.choices[0].message.content if response.choices else None
                if not answer or not answer.strip():
                    raise ValueError("DeepSeek returned an empty answer.")
                state.db.execute("INSERT INTO chat_turns VALUES(?,?,?)", (run.session, question, answer))
                print(answer, flush=True)
    except (EOFError, KeyboardInterrupt):
        print()
    except (OpenAIError, ValueError) as error:
        run.transition("planning", "failed", "chat_failed", done=True)
        print(f"Chat failed ({type(error).__name__}). Check the provider connection and API key.", file=sys.stderr)
        return 1
    run.transition("planning", "completed", "chat_closed", done=True)
    return 0
