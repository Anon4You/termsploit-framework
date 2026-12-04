import os
import re
import sys
from pathlib import Path

from .module import MODULES, types

_RL_ANSI = re.compile(r"(\x1b\[[0-9;]*m)")

COMMANDS = [
    "back",
    "banner",
    "cat",
    "cd",
    "check",
    "clear",
    "exit",
    "help",
    "info",
    "ls",
    "jobs",
    "quit",
    "run",
    "search",
    "sessions",
    "set",
    "setg",
    "show",
    "unset",
    "unsetg",
    "use",
    "version",
]


def history_path():
    override = os.environ.get("TSF_HISTORY")
    if override:
        return Path(override)
    return Path.home() / ".tsf_history"


def suggestions(console, buffer):
    stripped = buffer.lstrip()
    if not stripped:
        return []
    parts = stripped.split()
    if len(parts) == 1 and not stripped.endswith(" "):
        prefix = parts[0]
        return [c for c in COMMANDS if c.startswith(prefix)]

    cmd = parts[0].lower()
    prefix = "" if stripped.endswith(" ") else parts[-1]

    if cmd in ("use", "info"):
        pool = sorted(MODULES)
    elif cmd == "show":
        pool = ["modules", "options", "missing", "advanced", *types()]
    elif cmd in ("set", "setg", "unset", "unsetg"):
        if not console.current:
            return []
        value_position = len(parts) >= 3 or (len(parts) == 2 and stripped.endswith(" "))
        opt = console.current.option(parts[1]) if len(parts) >= 2 else None
        if value_position and cmd in ("set", "setg") and opt:
            if opt.type == "enum" and opt.choices:
                pool = list(opt.choices)
            elif opt.type == "bool":
                pool = ["true", "false"]
            else:
                return []
        else:
            pool = [o.name for o in console.current.options]
    else:
        return []

    return [c for c in pool if c.lower().startswith(prefix.lower())]


class Repl:
    def __init__(self, console):
        self.console = console
        self.path = history_path()
        self._session = None
        self._readline = None
        self._ansi = None
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass
        self._setup()

    def _setup(self):
        interactive = sys.stdin.isatty() and sys.stdout.isatty()
        if interactive and not os.environ.get("TSF_NO_PT"):
            try:
                self._setup_prompt_toolkit()
                return
            except Exception:
                self._session = None
        self._setup_readline()

    def _setup_prompt_toolkit(self):
        from prompt_toolkit import PromptSession
        from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
        from prompt_toolkit.completion import Completer, Completion
        from prompt_toolkit.formatted_text import ANSI
        from prompt_toolkit.history import InMemoryHistory
        from prompt_toolkit.styles import Style

        console = self.console

        class TSFCompleter(Completer):
            def get_completions(self, document, complete_event):
                buffer = document.text_before_cursor
                stripped = buffer.lstrip()
                parts = stripped.split()
                prefix = "" if not parts or stripped.endswith(" ") else parts[-1]
                for candidate in suggestions(console, buffer):
                    yield Completion(candidate, start_position=-len(prefix))

        try:
            lines = self.path.read_text(errors="replace").splitlines()
        except OSError:
            lines = []
        history = InMemoryHistory([line for line in lines if line.strip()][::-1])
        self._ansi = ANSI
        style = Style.from_dict({
            "auto-suggestion": "fg:#00ff5f",
            "completion-menu.completion": "bg:#0a0a0a fg:#00ff5f",
            "completion-menu.completion.current": "bg:#00af00 fg:#000000",
            "completion-menu.meta.completion": "bg:#0a0a0a fg:#808080",
            "completion-menu.meta.completion.current": "bg:#00af00 fg:#000000",
        })
        self._session = PromptSession(
            history=history,
            auto_suggest=AutoSuggestFromHistory(),
            completer=TSFCompleter(),
            complete_while_typing=True,
            style=style,
        )

    def _setup_readline(self):
        try:
            import readline
        except ImportError:
            return
        self._readline = readline
        try:
            readline.read_history_file(str(self.path))
        except OSError:
            pass
        readline.set_history_length(2000)
        readline.set_completer_delims(" \t\n")
        try:
            readline.set_auto_history(False)
        except AttributeError:
            pass
        console = self.console

        def complete(text, state):
            matches = suggestions(console, readline.get_line_buffer())
            return matches[state] if state < len(matches) else None

        readline.set_completer(complete)
        readline.parse_and_bind("tab: complete")

    def read(self, prompt):
        if self._session is not None:
            line = self._session.prompt(self._ansi(prompt))
            if line.strip():
                self._append(line)
            return line
        line = input(_RL_ANSI.sub(lambda m: "\001" + m.group(1) + "\002", prompt))
        if self._readline is not None and line.strip():
            try:
                self._readline.add_history(line)
            except Exception:
                pass
        return line

    def _append(self, line):
        try:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        except OSError:
            pass

    def save(self):
        if self._readline is not None:
            try:
                self._readline.write_history_file(str(self.path))
            except OSError:
                pass
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass
