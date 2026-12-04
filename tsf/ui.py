import itertools
import os
import random
import re
import shutil
import sys
import textwrap
import threading
import time
import unicodedata

from . import config

_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")

_CODES = {
    "reset": "0",
    "bold": "1",
    "dim": "2",
    "underline": "4",
    "red": "31",
    "green": "32",
    "yellow": "33",
    "blue": "34",
    "magenta": "35",
    "cyan": "36",
    "white": "37",
    "grey": "90",
}

_ENABLED = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def paint(text, *styles):
    if not _ENABLED or not styles:
        return text
    seq = ";".join(_CODES.get(s, s) for s in styles)
    return f"\033[{seq}m{text}\033[0m"


def info(msg):
    print(paint("[*]", "blue") + " " + msg)


def good(msg):
    print(paint("[+]", "green") + " " + msg)


def warn(msg):
    print(paint("[!]", "yellow") + " " + msg)


def bad(msg):
    print(paint("[-]", "red") + " " + msg)


def note(msg):
    print(paint("[?]", "magenta") + " " + msg)


_FAREWELLS = (
    "goodbye. stay sharp.",
    "session closed. stay dangerous.",
    "thanks for using termsploit-framework.",
    "logging off. keep the signal clean.",
)


def farewell():
    print(paint("[+]", "green") + " " + paint(random.choice(_FAREWELLS), "green"))


def rule(char="-", cols=None):
    print(paint(char * (cols or min(66, term_width())), "grey"))


def term_width():
    try:
        cols = shutil.get_terminal_size((80, 24)).columns
    except OSError:
        cols = 80
    return max(30, cols)


def narrow():
    return term_width() < 70


def kv(key, desc, indent=2):
    room = max(20, term_width() - indent)
    if len(key) + 2 + len(desc) <= room:
        print(" " * indent + paint(key, "bold", "cyan") + "  " + desc)
        return
    print(" " * indent + paint(key, "bold", "cyan"))
    for part in textwrap.wrap(desc, max(10, room - 2)):
        print(" " * (indent + 2) + part)


def _char_width(char):
    if unicodedata.combining(char):
        return 0
    return 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1


def _visible_width(text):
    return sum(_char_width(char) for char in _ANSI_RE.sub("", text))


def _clip_ansi(text, width):
    parts = []
    used = 0
    index = 0
    while index < len(text):
        match = _ANSI_RE.match(text, index)
        if match:
            parts.append(match.group(0))
            index = match.end()
            continue
        char = text[index]
        size = _char_width(char)
        if used + size > width:
            break
        parts.append(char)
        used += size
        index += 1
    return "".join(parts)


def banner():
    try:
        files = sorted(p for p in config.BANNER_DIR.iterdir() if p.is_file())
    except (FileNotFoundError, NotADirectoryError):
        files = []
    arts = []
    for path in files:
        try:
            text = path.read_text(errors="replace")
        except OSError:
            continue
        if not text.strip():
            continue
        widest = max((_visible_width(line) for line in text.splitlines()), default=0)
        arts.append((widest, text))
    if arts:
        cols = term_width()
        fitting = [text for widest, text in arts if widest <= cols]
        if fitting:
            art = random.choice(fitting)
        else:
            _, art = min(arts, key=lambda item: item[0])
            art = "\n".join(_clip_ansi(line, cols) for line in art.splitlines())
        print(paint(art.rstrip("\n"), "cyan"))
    version_info()


def _wrap_counts(items, prefix):
    lines = []
    current = prefix
    for item in items:
        separator = "" if current == prefix else "  "
        if len(current) + len(separator) + len(item) > term_width() and current != prefix:
            lines.append(current)
            current = prefix + item
        else:
            current += separator + item
    if current != prefix:
        lines.append(current)
    return lines


def version_info():
    from .module import MODULES

    type_count = {}
    category_count = {}
    for path in MODULES:
        parts = path.split("/")
        type_count[parts[0]] = type_count.get(parts[0], 0) + 1
        category = parts[1] if len(parts) >= 3 else parts[0]
        category_count[category] = category_count.get(category, 0) + 1

    print(paint(f"  termsploit-framework v{config.VERSION}", "bold", "green"))
    repo_line = f"  {config.REPO}"
    if len(repo_line) <= term_width():
        print(paint(repo_line, "grey"))
    print()
    print(paint(f"       =[ termsploit v{config.VERSION}", "cyan"))
    print(paint(f"  +----=[ {len(MODULES)} modules", "cyan"))
    if len(type_count) > 1:
        type_items = [
            f"{count} {name}"
            for name, count in sorted(type_count.items(), key=lambda item: (-item[1], item[0]))
        ]
        for line in _wrap_counts(type_items, "  +----=[ "):
            print(paint(line, "cyan"))
    category_items = [
        f"{count} {name}"
        for name, count in sorted(category_count.items(), key=lambda item: (-item[1], item[0]))
    ]
    for line in _wrap_counts(category_items, "  +----=[ "):
        print(paint(line, "cyan"))
    docs = f"  Docs: {config.DOCS}"
    if len(docs) <= term_width():
        print(paint(docs, "grey"))
    print()


def _clip(text, width):
    if width <= 0:
        return ""
    if len(text) <= width:
        return text
    if width <= 3:
        return text[:width]
    return text[: width - 1] + "…"


def table(headers, rows, indent=2):
    data = [
        ["" if v is None else str(v).replace("\n", " ") for v in row]
        for row in rows
    ]
    cols = len(headers)
    avail = max(20, term_width() - indent)
    sep = 2
    widths = [len(str(h)) for h in headers]
    for row in data:
        for i in range(min(cols, len(row))):
            widths[i] = max(widths[i], len(row[i]))
    while sum(widths) + sep * (cols - 1) > avail and max(widths) > 4:
        idx = max(range(cols), key=lambda i: widths[i])
        widths[idx] -= 1
    widths = [max(4, w) for w in widths]
    pad = " " * indent
    head = pad + "  ".join(
        paint(_clip(str(h), widths[i]).ljust(widths[i]), "bold", "cyan")
        for i, h in enumerate(headers)
    )
    print(head)
    print(pad + "  ".join(paint("-" * w, "grey") for w in widths))
    for row in data:
        cells = []
        for i in range(cols):
            value = row[i] if i < len(row) else ""
            cells.append(_clip(value, widths[i]).ljust(widths[i]))
        print(pad + "  ".join(cells))


def ask(prompt, default=None):
    suffix = f" [{default}]" if default else ""
    try:
        value = input(paint(prompt + suffix + ": ", "green"))
    except (EOFError, KeyboardInterrupt):
        print()
        return default
    return value.strip() or default


def confirm(prompt):
    return ask(prompt + " [y/N]").strip().lower() in ("y", "yes")


class _Spinner:
    FRAMES = "|/-\\"

    def __init__(self, message, min_seconds=0.0, color="cyan"):
        self.message = message
        self.min_seconds = min_seconds
        self.color = color
        self._stop = threading.Event()
        self._thread = None
        self._start = 0.0
        self._enabled = sys.stdout.isatty()

    def __enter__(self):
        if not self._enabled:
            return self
        self._start = time.monotonic()
        self._thread = threading.Thread(target=self._spin, daemon=True)
        self._thread.start()
        return self

    def _spin(self):
        frames = itertools.cycle(self.FRAMES)
        label = paint(self.message, self.color)
        while not self._stop.is_set():
            sys.stdout.write(f"\r{label} {paint(next(frames), 'green')}")
            sys.stdout.flush()
            time.sleep(0.08)

    def __exit__(self, *exc):
        if not self._enabled:
            return False
        remaining = self.min_seconds - (time.monotonic() - self._start)
        if remaining > 0:
            time.sleep(remaining)
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=1)
        sys.stdout.write("\r" + " " * (len(self.message) + 2) + "\r")
        sys.stdout.flush()
        return False


def spinner(message, min_seconds=0.0, color="cyan"):
    return _Spinner(message, min_seconds, color)
