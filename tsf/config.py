import os
from pathlib import Path

VERSION = "2.1.0"
AUTHOR = "Anon4You"
REPO = "https://github.com/Anon4You/termsploit-framework"
DOCS = "https://anon4you.github.io/termsploit-framework/"

ROOT = Path(os.environ.get("TSF_ROOT") or Path(__file__).resolve().parent.parent)
BANNER_DIR = ROOT / "banners"
BIN_DIR = ROOT / "bin"


def binary(name: str):
    """Return the path to a bundled Go binary, or None."""
    for candidate in (BIN_DIR / name, BIN_DIR / f"{name}.exe"):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None
