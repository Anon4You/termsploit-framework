import os
import re
import shlex
import sys
import textwrap

from . import ui
from .module import MODULES, find, types
from .repl import Repl


def _convert(opt, raw):
    if raw is None:
        return None
    value = str(raw)
    if opt.type == "bool":
        return value.strip().lower() in ("1", "true", "yes", "on", "y")
    if opt.type in ("int",):
        return int(value)
    if opt.type in ("float",):
        return float(value)
    if opt.type == "port":
        port = int(value)
        if not 0 < port < 65536:
            raise ValueError("port must be 1-65535")
        return port
    if opt.type == "enum":
        if opt.choices and value not in opt.choices:
            raise ValueError(f"must be one of: {', '.join(opt.choices)}")
        return value
    return value


class Console:
    def __init__(self, show_banner=True):
        self.current = None
        self.opts = {}
        self.globals = {}
        self.last_search = []
        self.show_banner = show_banner

    # -- prompt -------------------------------------------------------
    def prompt(self):
        label = self.current.short if self.current else "tsf"
        return (
            ui.paint("Anon4You", "underline")
            + " ("
            + ui.paint(label, "green")
            + ") "
            + ui.paint(">", "green")
            + " "
        )

    # -- helpers ------------------------------------------------------
    def _current_value(self, opt):
        if opt.name in self.opts:
            return self.opts[opt.name]
        if opt.name in self.globals:
            return self.globals[opt.name]
        return opt.default

    def _resolved(self):
        values, missing = {}, []
        for opt in self.current.options:
            raw = self._current_value(opt)
            if opt.required and (raw is None or str(raw).strip() == ""):
                missing.append(opt.name)
                continue
            try:
                values[opt.name] = _convert(opt, raw)
            except (TypeError, ValueError):
                if opt.required:
                    missing.append(opt.name)
        return values, missing

    def _print_options(self, opts):
        if ui.narrow():
            for opt in opts:
                value = self._current_value(opt)
                shown = value if value not in (None, "") else "<not set>"
                label = opt.name + (" (required)" if opt.required else "")
                ui.kv(label, f"{opt.desc} (current: {shown})")
            return
        rows = []
        for opt in opts:
            value = self._current_value(opt)
            shown = value if value not in (None, "") else "<not set>"
            rows.append([opt.name, shown, "yes" if opt.required else "no", opt.desc])
        if rows:
            ui.table(["Name", "Current Setting", "Required", "Description"], rows)
        else:
            ui.warn("this module has no options")

    # -- command handlers --------------------------------------------
    def cmd_help(self, args):
        rows = [
            ["banner", "Show a random banner"],
            ["back", "Leave the current module"],
            ["cat <file>", "Print a file"],
            ["cd [directory]", "Change the working directory"],
            ["clear", "Clear the screen and scrollback"],
            ["ls [directory]", "List directory contents"],
            ["exit / quit", "Exit the console"],
            ["help / ?", "Show this help"],
            ["info [module]", "Show module details"],
            ["search <term>", "Search modules"],
            ["set <NAME> <value>", "Set a module option"],
            ["setg <NAME> <value>", "Set a global option"],
            ["show modules", "List all modules"],
            ["show <type|group>", "List modules by type or group"],
            ["show options", "Show current module options"],
            ["show missing", "Show required options still unset"],
            ["unset <NAME> / all", "Clear a module option"],
            ["unsetg <NAME> / all", "Clear a global option"],
            ["use <module>", "Select a module"],
            ["run", "Run the current module"],
            ["check", "Run the current module's check"],
            ["sessions / jobs", "Show sessions / jobs"],
            ["version", "Show framework version"],
        ]
        ui.rule("=")
        print(ui.paint("  Console commands", "bold", "cyan"))
        ui.rule("=")
        if ui.narrow():
            for cmd, desc in rows:
                ui.kv(cmd, desc)
            return
        ui.table(["Command", "Description"], rows)

    def cmd_show(self, args):
        what = (args[0].lower() if args else "modules")
        if what in ("modules", "all"):
            self._list_modules(list(MODULES.values()))
        elif what == "options":
            if not self.current:
                ui.warn("no module selected")
            else:
                self._print_options(self.current.options)
        elif what == "missing":
            if not self.current:
                ui.warn("no module selected")
                return
            missing = [o for o in self.current.options if o.required and str(self._current_value(o)).strip() == ""]
            if missing:
                self._print_options(missing)
            else:
                ui.good("no missing required options")
        elif what in ("advanced", "evasion"):
            if not self.current:
                ui.warn("no module selected")
            else:
                self._print_options(self.current.options)
        elif what in types():
            self._list_modules([m for m in MODULES.values() if m.type == what])
        elif any(m.path.split("/")[1] == what for m in MODULES.values() if "/" in m.path):
            self._list_modules([m for m in MODULES.values() if m.path.split("/")[1] == what])
        else:
            ui.bad(f"unknown show target '{what}' (try: modules, options, missing, {', '.join(types())})")

    def cmd_use(self, args):
        if not args:
            ui.bad("usage: use <module>")
            return
        term = args[0]
        if term.isdigit() and self.last_search:
            index = int(term) - 1
            if 0 <= index < len(self.last_search):
                return self._enter(self.last_search[index])
            ui.bad("search index out of range")
            return
        matches = find(term)
        if not matches:
            ui.bad(f"no module matching '{term}'")
        elif len(matches) == 1:
            self._enter(matches[0])
        else:
            ui.note(f"{len(matches)} modules match '{term}':")
            self._list_modules(matches)

    def _enter(self, mod):
        self.current = mod
        self.opts = {}
        if ui.narrow():
            ui.good(f"using {ui.paint(mod.path, 'bold', 'cyan')}")
            for line in textwrap.wrap(mod.name, max(10, ui.term_width() - 6)):
                print("      " + line)
        else:
            ui.good(f"Using {ui.paint(mod.path, 'bold', 'cyan')} - {mod.name}")
        return mod

    def cmd_back(self, args):
        if self.current:
            self.current = None
            self.opts = {}
            ui.info("returned to top level")
        else:
            ui.warn("already at top level")

    def cmd_info(self, args):
        mod = self.current
        if args:
            matches = find(args[0])
            if len(matches) == 1:
                mod = matches[0]
            elif not matches:
                ui.bad(f"no module matching '{args[0]}'")
                return
            else:
                self._list_modules(matches)
                return
        if not mod:
            ui.warn("usage: info <module>")
            return
        ui.rule("=")
        if ui.narrow():
            ui.kv("Name:", mod.name)
            ui.kv("Module:", mod.path)
            ui.kv("Author:", ", ".join(mod.authors))
            ui.kv("Description:", mod.description)
            if mod.references:
                ui.kv("References:", ", ".join(mod.references))
        else:
            print(f"  {ui.paint('Name:', 'bold', 'cyan')}        {mod.name}")
            print(f"  {ui.paint('Module:', 'bold', 'cyan')}      {mod.path}")
            print(f"  {ui.paint('Author:', 'bold', 'cyan')}      {', '.join(mod.authors)}")
            print(f"  {ui.paint('Description:', 'bold', 'cyan')} {mod.description}")
            if mod.references:
                print(f"  {ui.paint('References:', 'bold', 'cyan')}  {', '.join(mod.references)}")
        print()
        print(f"  {ui.paint('Available options:', 'bold', 'cyan')}")
        self._print_options(mod.options)
        ui.rule("=")

    def cmd_cd(self, args):
        if len(args) > 1:
            ui.bad("usage: cd [directory]")
            return
        target = os.path.expanduser(args[0] if args else "~")
        try:
            os.chdir(target)
        except OSError as exc:
            ui.bad(f"cd: {exc}")
            return
        ui.info(f"cwd: {os.getcwd()}")

    def cmd_ls(self, args):
        if len(args) > 1:
            ui.bad("usage: ls [directory]")
            return
        target = os.path.expanduser(args[0] if args else ".")
        try:
            entries = sorted(os.listdir(target))
        except OSError as exc:
            ui.bad(f"ls: {exc}")
            return
        for name in entries:
            suffix = "/" if os.path.isdir(os.path.join(target, name)) else ""
            print(name + suffix)

    def cmd_cat(self, args):
        if not args:
            ui.bad("usage: cat <file>")
            return
        for name in args:
            try:
                with open(os.path.expanduser(name), "r", errors="replace") as handle:
                    sys.stdout.write(handle.read())
            except OSError as exc:
                ui.bad(f"cat: {exc}")

    def cmd_search(self, args):
        if not args:
            ui.bad("usage: search <term>")
            return
        term = " ".join(args).lower()
        matches = [m for m in MODULES.values() if term in m.path or term in m.name.lower() or term in m.description.lower()]
        self.last_search = sorted(matches, key=lambda m: m.path)
        if not matches:
            ui.warn(f"no modules matching '{term}'")
            return
        if ui.narrow():
            for i, mod in enumerate(self.last_search, 1):
                print(f"  {ui.paint(str(i), 'green')}. " + ui.paint(mod.path, "bold", "cyan"))
                text = f"{mod.name} - {mod.description}"
                for line in textwrap.wrap(text, max(10, ui.term_width() - 5)):
                    print("     " + line)
            return
        rows = [[i + 1, m.path, m.name, m.description] for i, m in enumerate(self.last_search)]
        ui.table(["#", "Module", "Name", "Description"], rows)

    def cmd_set(self, args, global_scope=False):
        if not self.current and not global_scope:
            ui.warn("no module selected")
            return
        if len(args) < 1:
            ui.bad("usage: set <NAME> <value>")
            return
        name = args[0].upper()
        store = self.globals if global_scope else self.opts
        if len(args) == 1:
            opt = self.current.option(name) if self.current else None
            if opt and opt.type == "bool":
                store[name] = "true"
                ui.good(f"{name} => true")
                return
            ui.bad("usage: set <NAME> <value>")
            return
        value = " ".join(args[1:])
        opt = self.current.option(name) if self.current else None
        if not global_scope and opt is None:
            ui.bad(f"unknown option '{name}' (try 'show options')")
            return
        if opt:
            try:
                _convert(opt, value)
            except (TypeError, ValueError) as exc:
                ui.bad(f"invalid value for {name}: {exc}")
                return
        store[name] = value
        ui.good(f"{name} => {value}")

    def cmd_unset(self, args, global_scope=False):
        store = self.globals if global_scope else self.opts
        if not args:
            ui.bad("usage: unset <NAME> | unset all")
            return
        if args[0].lower() == "all":
            store.clear()
            ui.good("cleared all")
            return
        name = args[0].upper()
        if store.pop(name, None) is not None:
            ui.good(f"unset {name}")
        else:
            ui.warn(f"{name} was not set")

    def cmd_run(self, args, mode="run"):
        if not self.current:
            ui.warn("no module selected")
            return
        if mode == "check" and not self.current.check:
            ui.bad(f"check is not supported by {self.current.path}")
            return
        values, missing = self._resolved()
        if missing:
            ui.bad(f"missing required options: {', '.join(missing)}")
            return
        ui.info(f"running {ui.paint(self.current.path, 'bold', 'cyan')}")
        sys.stdout.flush()
        handler = self.current.check if mode == "check" else self.current.run
        try:
            rc = handler(values)
        except KeyboardInterrupt:
            print()
            ui.warn("interrupted")
            return
        if rc not in (None, 0):
            ui.bad(f"module exited with status {rc}")

    # -- module listing ----------------------------------------------
    def _list_modules(self, mods):
        if not mods:
            ui.warn("no modules")
            return
        ordered = sorted(mods, key=lambda m: m.path)
        if ui.narrow():
            for mod in ordered:
                print("  " + ui.paint(">", "green") + " " + ui.paint(mod.path, "bold", "cyan"))
                text = f"{mod.name} - {mod.description}"
                for line in textwrap.wrap(text, max(10, ui.term_width() - 4)):
                    print("    " + line)
            print(ui.paint(f"\n  {len(ordered)} modules", "grey"))
            return
        rows = [[m.path, m.name, m.description] for m in ordered]
        ui.table(["Module", "Name", "Description"], rows)
        print(ui.paint(f"\n  {len(rows)} modules", "grey"))

    # -- dispatch -----------------------------------------------------
    def handle(self, line):
        for raw in re.split(r"[;\n]+", line):
            result = self._handle(raw.strip())
            if result == "exit":
                return result
        return None

    def _handle(self, line):
        if not line or line.startswith("#"):
            return None
        try:
            parts = shlex.split(line)
        except ValueError as exc:
            ui.bad(str(exc))
            return None
        cmd, args = parts[0].lower(), parts[1:]

        if cmd in ("exit", "quit"):
            return "exit"
        if cmd in ("help", "?"):
            self.cmd_help(args)
        elif cmd == "banner":
            ui.banner()
        elif cmd in ("version",):
            ui.version_info()
        elif cmd == "clear":
            sys.stdout.write("\033[H\033[2J\033[3J")
            sys.stdout.flush()
        elif cmd == "cd":
            self.cmd_cd(args)
        elif cmd == "ls":
            self.cmd_ls(args)
        elif cmd == "cat":
            self.cmd_cat(args)
        elif cmd == "show":
            self.cmd_show(args)
        elif cmd == "use":
            self.cmd_use(args)
        elif cmd == "back":
            self.cmd_back(args)
        elif cmd == "info":
            self.cmd_info(args)
        elif cmd == "search":
            self.cmd_search(args)
        elif cmd == "set":
            self.cmd_set(args)
        elif cmd == "setg":
            self.cmd_set(args, global_scope=True)
        elif cmd == "unset":
            self.cmd_unset(args)
        elif cmd == "unsetg":
            self.cmd_unset(args, global_scope=True)
        elif cmd == "run":
            self.cmd_run(args)
        elif cmd == "check":
            self.cmd_run(args, mode="check")
        elif cmd == "sessions":
            ui.info("no active sessions")
        elif cmd == "jobs":
            ui.info("no active jobs")
        else:
            ui.bad(f"unknown command '{cmd}' (type 'help')")
        return None

    # -- run loops ----------------------------------------------------
    def start(self):
        if self.show_banner:
            ui.banner()
        repl = Repl(self)
        try:
            while True:
                try:
                    line = repl.read(self.prompt())
                except (EOFError, KeyboardInterrupt):
                    print()
                    break
                if self.handle(line) == "exit":
                    break
        finally:
            repl.save()
        if sys.stdout.isatty():
            with ui.spinner("shutting down", 3.0, "magenta"):
                pass
            ui.farewell()
        return 0

    def run_script(self, script):
        for raw in re.split(r"[;\n]+", script):
            raw = raw.strip()
            if not raw:
                continue
            print(f"{self.prompt()}{raw}")
            if self.handle(raw) == "exit":
                break
        return 0
