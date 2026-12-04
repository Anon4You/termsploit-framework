import base64
import contextlib
import hashlib
import io
import hmac
import json
import os
import socketserver
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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
assert "module/scanner/port" in out, out
assert "module/obfuscate/base" in out, out

out = tsf("-v").stdout
assert "31 modules" in out and "7 brute" in out and "4 analyze" in out and "4 scanner" in out, out

out = tsf("-x", "use module/brute/ssh; show options").stdout
assert "module/brute/ssh" in out, out

out = tsf("-x", "use /brute/ssh; show options").stdout
assert "module/brute/ssh" in out, out

out = tsf("-x", "show brute").stdout
assert "module/brute/dir" in out, out

out = tsf(
    "-x",
    "use module/obfuscate/base; set MODE encode; set METHOD base64; set DATA hello; run",
).stdout
assert "aGVsbG8=" in out, out

out = tsf(
    "-x",
    "use module/obfuscate/base; set MODE decode; set METHOD base64; set DATA aGVsbG8=; run",
).stdout
assert "hello" in out, out

out = tsf(
    "-x",
    "use module/obfuscate/base; set MODE encode; set METHOD url; set DATA \"a b\"; run",
).stdout
assert "a%20b" in out, out

out = tsf(
    "-x",
    "use module/obfuscate/base; set MODE decode; set METHOD url; set DATA a%20b; run",
).stdout
assert "a b" in out, out

from tsf.console import Console
from tsf.modules import load_all
from tsf.modules.obfuscate.base import decode as base_decode
from tsf.modules.obfuscate.base import encode as base_encode
from tsf.modules.obfuscate.script import EXTENSIONS, detect_language, deobfuscate, obfuscate
from tsf.repl import suggestions

load_all()

from tsf.module import MODULES

assert len(MODULES) == 31
assert all(path.startswith("module/") and path.count("/") == 2 for path in MODULES)

for method in ["base64", "base32", "base58", "hex", "reverse", "xor", "gzip-base64", "zlib-base64", "url", "tsf"]:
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
    assert tsf("-x", f"use module/obfuscate/script; set FILE {script}; run").returncode == 0
    obfuscated = Path(tmp) / "demo_ob.sh"
    assert obfuscated.exists()
    assert tsf("-x", f"use module/obfuscate/script; set MODE deobfuscate; set FILE {obfuscated}; run").returncode == 0
    restored = Path(tmp) / "demo_dc.sh"
    assert restored.exists() and 'echo "hello"' in restored.read_text()

    source = Path(tmp) / "demo.py"
    source.write_text("print('hello')\n")
    assert tsf("-x", f"use module/obfuscate/script; set FILE {source}; run").returncode == 0
    wrapped = Path(tmp) / "demo_ob.py"
    assert wrapped.exists()
    assert tsf("-x", f"use module/obfuscate/script; set MODE deobfuscate; set FILE {wrapped}; run").returncode == 0
    restored = Path(tmp) / "demo_dc.py"
    assert restored.exists() and "print('hello')" in restored.read_text()

class _BruteHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/private":
            expected = "Basic " + base64.b64encode(b"admin:secret").decode()
            if self.headers.get("Authorization") != expected:
                self.send_response(401)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            body = b"ok"
        elif self.path == "/cors":
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "https://example.com")
            self.send_header("Access-Control-Allow-Credentials", "true")
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"ok")
            return
        elif self.path in ("/", "/admin", "/admin/"):
            body = b"ok"
        else:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "https://example.com")
        self.send_header("Access-Control-Allow-Methods", "GET")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), _BruteHandler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
try:
    with tempfile.TemporaryDirectory() as tmp:
        paths = Path(tmp) / "paths.txt"
        paths.write_text("admin\nmissing\n")
        out = tsf(
            "-x",
            f"use module/brute/dir; set URL http://127.0.0.1:{server.server_address[1]}/; set WORDLIST {paths}; run",
        ).stdout
        assert "admin" in out and "[+] 200" in out, out

        passwords = Path(tmp) / "passwords.txt"
        passwords.write_text("wrong\nsecret\n")
        out = tsf(
            "-x",
            f"use module/brute/http; set URL http://127.0.0.1:{server.server_address[1]}/private; set USERNAME admin; set WORDLIST {passwords}; run",
        ).stdout
        assert "admin:secret" in out, out

        out = tsf(
            "-x",
            f"use module/analyze/cors; set URL http://127.0.0.1:{server.server_address[1]}/cors; set ORIGIN https://example.com; run",
        ).stdout
        assert "origin is reflected" in out and "exposes authenticated data" in out, out
finally:
    server.shutdown()
    server.server_close()


header = base64.urlsafe_b64encode(
    json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode()
).rstrip(b"=").decode()
payload = base64.urlsafe_b64encode(
    json.dumps({"sub": "alice", "exp": 4102444800}, separators=(",", ":")).encode()
).rstrip(b"=").decode()
signature = base64.urlsafe_b64encode(
    hmac.new(b"secret", f"{header}.{payload}".encode(), hashlib.sha256).digest()
).rstrip(b"=").decode()
out = tsf(
    "-x",
    f"use module/analyze/jwt; set JWT {header}.{payload}.{signature}; set SECRET secret; run",
).stdout
assert "alice" in out and "[+] signature valid" in out, out

class _Banner(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.sendall(b"DemoService 1.0\r\n")


banner_server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _Banner)
banner_server.daemon_threads = True
threading.Thread(target=banner_server.serve_forever, daemon=True).start()
try:
    out = tsf(
        "-x",
        f"use module/scanner/service; set RHOSTS 127.0.0.1; set PORTS {banner_server.server_address[1]}; run",
    ).stdout
    assert "DemoService 1.0" in out, out
finally:
    banner_server.shutdown()
    banner_server.server_close()

for path in ("module/brute/ssh", "module/brute/ftp", "module/brute/http", "module/brute/dir", "module/analyze/jwt", "module/analyze/cors", "module/scanner/service"):
    out = tsf("-x", f"use {path}; show options").stdout
    assert path in out, out

console = Console(show_banner=False)
assert console.prompt() == "Anon4You (tsf) > "
assert suggestions(console, "us") == ["use"]
console.handle("use module/obfuscate/base")
assert console.prompt() == "Anon4You (obfuscate/base) > "
assert "encode" in suggestions(console, "set MODE e")
assert "cd" in suggestions(console, "c")
assert "ls" in suggestions(console, "l")

output = io.StringIO()
with contextlib.redirect_stdout(output):
    console.handle("clear; banner")
    console.handle("clear;banner")
assert "unknown command" not in output.getvalue(), output.getvalue()
assert "\033[3J" in output.getvalue()

old_cwd = os.getcwd()
with tempfile.TemporaryDirectory() as tmp:
    try:
        with contextlib.redirect_stdout(io.StringIO()) as output:
            console.handle(f"cd {tmp}")
        assert os.getcwd() == tmp, output.getvalue()
        Path(tmp, "note.txt").write_text("hello from cat\n")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            console.handle("ls")
            console.handle("cat note.txt")
        assert "note.txt" in output.getvalue()
        assert "hello from cat" in output.getvalue()
    finally:
        os.chdir(old_cwd)

print("smoke ok")
