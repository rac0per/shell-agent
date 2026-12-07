"""Desktop chat and local command review."""
import json
import os
from pathlib import Path
import platform
from queue import Empty, Queue
import sys
from threading import Event, Thread
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from tkinter.scrolledtext import ScrolledText

from .state import State
from .tasks import run_command


class Desktop:
    def __init__(self, root, workspace, state):
        self.root = root
        self.workspace = workspace
        self.state = state
        self.events = Queue()
        self.answer = Queue()
        self.cancelled = Event()
        self.worker = None
        self.pending = False
        self.review_open = False
        self.run_id = None
        self.live = {}
        self.chat_session = None
        self.chat_previews = {}
        self.chat_status = {}
        self.sessions = []
        self.session = state.active()["id"]

        root.title("Shell Agent")
        root.geometry("960x650")
        root.minsize(720, 520)
        layout = ttk.Panedwindow(root, orient="horizontal")
        layout.pack(fill="both", expand=True, padx=16, pady=16)
        sidebar = ttk.Frame(layout, padding=(0, 0, 12, 0))
        main = ttk.Frame(layout, padding=(12, 0, 0, 0))
        layout.add(sidebar, weight=1)
        layout.add(main, weight=4)

        ttk.Label(sidebar, text="Sessions", font=("TkDefaultFont", 12, "bold")).pack(anchor="w")
        self.session_list = tk.Listbox(sidebar, width=20, exportselection=False)
        self.session_list.pack(fill="both", expand=True, pady=8)
        self.session_list.bind("<<ListboxSelect>>", self.select_session)
        ttk.Button(sidebar, text="New session", command=self.new_session).pack(fill="x")

        ttk.Label(main, text=f"{platform.system()}  ·  {workspace}", wraplength=580).pack(anchor="w", pady=(3, 12))
        self.tabs = ttk.Notebook(main)
        self.tabs.pack(fill="both", expand=True)
        chat_tab = ttk.Frame(self.tabs, padding=10)
        command_tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(chat_tab, text="Chat")
        self.tabs.add(command_tab, text="Commands")
        self.chat_output = ScrolledText(chat_tab, wrap="word", state="disabled")
        self.chat_output.pack(fill="both", expand=True)
        self.chat_notice = ttk.Label(chat_tab, wraplength=540)
        self.chat_notice.pack(anchor="w", pady=6)
        chat_controls = ttk.Frame(chat_tab)
        chat_controls.pack(fill="x")
        self.question = tk.StringVar()
        question_entry = ttk.Entry(chat_controls, textvariable=self.question)
        question_entry.pack(side="left", fill="x", expand=True)
        question_entry.bind("<Return>", lambda _: self.send_chat())
        self.send_button = ttk.Button(chat_controls, text="Send", command=self.send_chat)
        self.send_button.pack(side="left", padx=6)
        self.review_chat_button = ttk.Button(chat_tab, text="Review latest command", command=self.review_chat)
        self.review_chat_button.pack(anchor="e", pady=(8, 0))
        main = command_tab
        self.program = tk.StringVar(value="git")
        self.arguments = tk.StringVar(value='["status", "--short"]')
        self.host = tk.BooleanVar()
        for label, variable in (("Executable", self.program), ("Arguments (JSON list)", self.arguments)):
            row = ttk.Frame(main)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=label, width=22).pack(side="left")
            ttk.Entry(row, textvariable=variable).pack(side="left", fill="x", expand=True)
        controls = ttk.Frame(main)
        controls.pack(fill="x", pady=8)
        ttk.Checkbutton(controls, text="Use current account permissions", variable=self.host).pack(side="left")
        self.submit_button = ttk.Button(controls, text="Review command", command=self.submit)
        self.submit_button.pack(side="left", padx=8)
        self.cancel_button = ttk.Button(controls, text="Cancel run", command=self.cancel, state="disabled")
        self.cancel_button.pack(side="left")

        self.timeline = ttk.Treeview(main, columns=("state",), show="tree headings", height=4, selectmode="browse")
        self.timeline.heading("#0", text="Run")
        self.timeline.heading("state", text="Status")
        self.timeline.column("state", width=130, stretch=False)
        self.timeline.pack(fill="x", pady=(2, 8))
        self.timeline.bind("<<TreeviewSelect>>", lambda _: self.render_output())
        self.output = ScrolledText(main, height=10, wrap="word", state="disabled")
        self.output.pack(fill="both", expand=True)
        decisions = ttk.Frame(main)
        decisions.pack(fill="x", pady=(8, 0))
        self.approve = ttk.Button(decisions, text="Approve once", command=lambda: self.decide(True))
        self.decline = ttk.Button(decisions, text="Decline", command=lambda: self.decide(False))
        self.approve.pack(side="right")
        self.decline.pack(side="right", padx=6)
        for variable in (self.program, self.arguments, self.host):
            variable.trace_add("write", self.edited)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.reload_sessions()
        self.refresh()
        root.after(30, self.poll)

    def reload_sessions(self):
        self.sessions = list(self.state.sessions())
        self.session_list.delete(0, "end")
        for index, session in enumerate(self.sessions):
            self.session_list.insert("end", session["title"])
            if session["id"] == self.session:
                self.session_list.selection_set(index)

    def select_session(self, _event):
        selected = self.session_list.curselection()
        if selected:
            self.session = self.state.manage("use", self.sessions[selected[0]]["id"])
            self.refresh()

    def new_session(self):
        title = simpledialog.askstring("New session", "Session name", parent=self.root)
        if title and title.strip():
            self.session = self.state.manage("new", title.strip())
            self.reload_sessions()
            self.refresh()

    def submit(self):
        if self.worker is not None:
            return
        try:
            args = json.loads(self.arguments.get())
            if not isinstance(args, list) or any(not isinstance(arg, str) or "\x00" in arg for arg in args):
                raise ValueError("Enter a JSON list of argument strings.")
            program = self.program.get().strip()
            if not program or "\x00" in program:
                raise ValueError("Enter an executable name or path.")
        except ValueError as error:
            messagebox.showerror("Invalid command", str(error), parent=self.root)
            return
        self.start_command([program, *args], self.host.get())

    def start_command(self, command, host):
        self.tabs.select(1)
        self.cancelled.clear()
        self.review_open = True
        self.timeline.selection_remove(*self.timeline.selection())
        self.worker = Thread(target=self.run, args=(self.session, command, host))
        self.worker.start()
        self.refresh()

    def send_chat(self):
        question = self.question.get().strip()
        if not question or self.worker is not None:
            return
        self.chat_previews.pop(self.session, None)
        key = os.getenv("DEEPSEEK_API_KEY")
        if not key:
            self.chat_status[self.session] = "Set DEEPSEEK_API_KEY before starting the desktop app."
            self.render_chat()
            return
        self.question.set("")
        self.chat_session = self.session
        self.chat_status[self.session] = f"You: {question}\nWaiting for DeepSeek…"
        self.worker = Thread(target=self.run_chat, args=(self.session, key, question))
        self.worker.start()
        self.refresh()

    def run_chat(self, session, key, question):
        from openai import OpenAIError
        from .chat import ask, chat_client

        state = State()
        try:
            run = state.start(self.workspace, session_id=session)
            try:
                with chat_client(key) as client:
                    response, notes = ask(state, session, client, question)
            except (OpenAIError, ValueError) as error:
                run.transition("planning", "failed", "chat_failed", done=True)
                response = None
                notice = f"Chat failed ({type(error).__name__}). Check the model connection or try again."
            else:
                run.transition("planning", "completed", "chat_closed", done=True)
                notice = "\n".join(f"Retrieved: {note['title']} ({note['source']})" for note in notes)
            self.events.put(("chat_reply", (session, response, notice)))
        finally:
            state.db.close()
            self.events.put(("done", None))

    def review_chat(self):
        from .chat import preview_arguments

        if self.worker is None and self.session in self.chat_previews:
            command = self.chat_previews.pop(self.session)
            self.start_command(preview_arguments(command), host=False)

    def run(self, session, command, host):
        def show(message):
            self.events.put(("output", message + "\n"))

        def confirm(_prompt):
            self.events.put(("review", None))
            return self.answer.get()

        def write(stdout, stderr):
            self.events.put(("output", (stdout + stderr).decode(errors="replace")))

        state = State()
        try:
            run = state.start(self.workspace, session_id=session)
            self.events.put(("started", run.id))
            run_command(run, command, confirm, show, write, host=host, cancelled=self.cancelled.is_set)
        finally:
            state.db.close()
            self.events.put(("done", None))

    def edited(self, *_args):
        if self.review_open:
            self.cancel()

    def decide(self, answer):
        if not self.pending:
            return
        self.pending = False
        self.review_open = False
        self.answer.put(answer)
        self.render_output()

    def cancel(self):
        self.cancelled.set()
        self.decide(None)

    def poll(self):
        try:
            while True:
                event, value = self.events.get_nowait()
                if event == "started":
                    self.run_id = value
                    self.live[value] = ""
                elif event == "output":
                    self.live[self.run_id] += value
                elif event == "review":
                    self.pending = True
                    if self.cancelled.is_set():
                        self.decide(None)
                elif event == "chat_reply":
                    session, response, notice = value
                    self.chat_status[session] = notice
                    if response is not None and response.command:
                        self.chat_previews[session] = response.command
                else:
                    self.worker.join()
                    self.worker = None
                    self.chat_session = None
                    self.review_open = False
                self.refresh()
        except Empty:
            self.root.after(30, self.poll)

    def refresh(self):
        selected = self.timeline.selection()
        rows = self.state.history(self.session)
        self.timeline.delete(*self.timeline.get_children())
        for run in reversed(rows):
            self.timeline.insert("", "end", iid=run["id"], text=run["id"][:12], values=(run["phase"],))
        available = self.timeline.get_children()
        if available:
            item = selected[0] if selected and selected[0] in available else available[0]
            if self.pending and self.run_id in available:
                item = self.run_id
            self.timeline.selection_set(item)
        self.submit_button.configure(state="disabled" if self.worker else "normal")
        self.cancel_button.configure(state="normal" if self.worker and self.chat_session is None else "disabled")
        self.render_output()
        self.render_chat()

    def render_chat(self):
        self.chat_output.configure(state="normal")
        self.chat_output.delete("1.0", "end")
        for turn in reversed(self.state.chat_turns(self.session)):
            reply = json.loads(turn["answer"])
            self.chat_output.insert("end", f"You\n{turn['question']}\n\nShell Agent\n{reply['explanation']}\n")
            if reply.get("command"):
                self.chat_output.insert("end", f"Command preview\n{reply['command']}\n")
            self.chat_output.insert("end", "\n")
        self.chat_output.configure(state="disabled")
        self.chat_output.see("end")
        self.chat_notice.configure(text=self.chat_status.get(self.session, ""))
        self.send_button.configure(state="disabled" if self.worker else "normal")
        eligible = self.worker is None and self.session in self.chat_previews
        self.review_chat_button.configure(state="normal" if eligible else "disabled")

    def render_output(self):
        selection = self.timeline.selection()
        run_id = selection[0] if selection else None
        eligible = self.pending and run_id == self.run_id
        for button in (self.approve, self.decline):
            button.configure(state="normal" if eligible else "disabled")
        message = self.live.get(run_id, "")
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", message)
        self.output.configure(state="disabled")

    def close(self):
        if self.worker is not None:
            self.cancel()
            self.root.after(30, self.close)
        else:
            self.root.destroy()


def main():
    try:
        root = tk.Tk()
    except tk.TclError as error:
        print(f"Desktop needs a graphical session: {error}", file=sys.stderr)
        return 2
    state = State()
    try:
        Desktop(root, Path.cwd().resolve(), state)
        root.mainloop()
    finally:
        state.db.close()
    return 0
