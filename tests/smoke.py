import os
import subprocess
import sys
import tempfile
from pathlib import Path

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
assert "auxiliary/obfuscate/base" in out, out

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

out = tsf(
    "-x",
    "use auxiliary/obfuscate/base; set MODE decode; set METHOD base64; set DATA aGVsbG8=; run",
).stdout
assert "hello" in out, out

from tsf.console import Console
from tsf.modules import load_all
from tsf.modules.obfuscate.base import decode as base_decode
from tsf.modules.obfuscate.base import encode as base_encode
from tsf.modules.obfuscate.script import EXTENSIONS, detect_language, deobfuscate, obfuscate
from tsf.repl import suggestions

load_all()

for method in ["base64", "base32", "base58", "hex", "reverse", "xor", "gzip-base64", "zlib-base64", "tsf"]:
    wrapped = base_encode(b"hello\x00world", method, b"key")
    assert base_decode(wrapped, method, b"key") == b"hello\x00world", method

for suffix, language in EXTENSIONS.items():
    assert detect_language("script" + suffix, "") == language, suffix

samples = {
    "bash": '#!/usr/bin/env bash\necho "hello"\n',
    "python": '#!/usr/bin/env python3\nprint("hello")\n',
    "ruby": '#!/usr/bin/env ruby\nputs "hello"\n',
    "lua": '#!/usr/bin/env lua\nprint("hello")\n',
    "javascript": '#!/usr/bin/env node\nconsole.log("hello");\n',
    "php": '#!/usr/bin/env php\n<?php\necho "hello\\n";\n?>\n',
    "powershell": 'Write-Host "hello"\n',
}
for language, source in samples.items():
    wrapper = obfuscate(source, language)
    assert "hello" not in wrapper, language
    restored = deobfuscate(wrapper, language)
    if language == "php":
        assert restored.startswith("#!/usr/bin/env php\n<?php\n"), restored
        assert 'echo "hello\\n";' in restored, restored
    else:
        assert restored == source, language

with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp) / "demo.sh"
    script.write_text('echo "hello"\n')
    assert tsf("-x", f"use auxiliary/obfuscate/script; set FILE {script}; run").returncode == 0
    obfuscated = Path(tmp) / "demo_ob.sh"
    assert obfuscated.exists()
    assert tsf("-x", f"use auxiliary/obfuscate/script; set MODE deobfuscate; set FILE {obfuscated}; run").returncode == 0
    restored = Path(tmp) / "demo_dc.sh"
    assert restored.exists() and 'echo "hello"' in restored.read_text()

    source = Path(tmp) / "demo.py"
    source.write_text("print('hello')\n")
    assert tsf("-x", f"use auxiliary/obfuscate/script; set FILE {source}; run").returncode == 0
    wrapped = Path(tmp) / "demo_ob.py"
    assert wrapped.exists()
    assert tsf("-x", f"use auxiliary/obfuscate/script; set MODE deobfuscate; set FILE {wrapped}; run").returncode == 0
    restored = Path(tmp) / "demo_dc.py"
    assert restored.exists() and "print('hello')" in restored.read_text()

console = Console(show_banner=False)
assert console.prompt() == "Anon4You (tsf) > "
assert suggestions(console, "us") == ["use"]
console.handle("use auxiliary/analyze/encode")
assert console.prompt() == "Anon4You (analyze/encode) > "
assert "base64-encode" in suggestions(console, "set MODE b")

print("smoke ok")
