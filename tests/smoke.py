import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def tsf(*args):
    return subprocess.run(
        [sys.executable, "-m", "tsf", "-q", *args],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )


out = tsf("-x", "show modules").stdout
assert "auxiliary/scan/port" in out, out

out = tsf("-v").stdout
assert "modules" in out and "auxiliary" in out, out

out = tsf(
    "-x",
    "use auxiliary/analyze/encode; set MODE base64-encode; set DATA hello; run",
).stdout
assert "aGVsbG8=" in out, out

out = tsf(
    "-x",
    "use auxiliary/analyze/encode; set MODE base64-decode; set DATA aGVsbG8=; run",
).stdout
assert "hello" in out, out

from tsf.console import Console
from tsf.modules import load_all
from tsf.repl import suggestions

load_all()
console = Console(show_banner=False)
assert console.prompt() == "Anon4You (tsf) > "
assert suggestions(console, "us") == ["use"]
console.handle("use auxiliary/analyze/encode")
assert console.prompt() == "Anon4You (analyze/encode) > "
assert "base64-encode" in suggestions(console, "set MODE b")

print("smoke ok")
