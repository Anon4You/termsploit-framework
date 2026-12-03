import base64
import binascii
import gzip
import re
import secrets
import string
import sys
import zlib
from pathlib import Path

from ...module import Opt, module

MODES = ["obfuscate", "deobfuscate"]
LANGUAGES = ["bash", "python", "ruby", "lua", "javascript", "php", "powershell"]
CHOICES = ["auto"] + LANGUAGES
MAGIC = b"TSF2"
KEY_LEN = 16

EXTENSIONS = {
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "bash",
    ".py": "python",
    ".pyw": "python",
    ".rb": "ruby",
    ".lua": "lua",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".php": "php",
    ".ps1": "powershell",
}

DEFAULT_EXT = {
    "bash": ".sh",
    "python": ".py",
    "ruby": ".rb",
    "lua": ".lua",
    "javascript": ".js",
    "php": ".php",
    "powershell": ".ps1",
}

DEFAULT_SHEBANG = {
    "bash": "#!/usr/bin/env bash",
    "python": "#!/usr/bin/env python3",
    "ruby": "#!/usr/bin/env ruby",
    "lua": "#!/usr/bin/env lua",
    "php": "#!/usr/bin/env php",
}

OCTAL_RE = re.compile(r"'((?:\\[0-7]{3})+)'")
NUM_RE = re.compile(r"\d{1,3}(?:\s*,\s*\d{1,3}){15,}")
LEGACY_QUOTED_RE = re.compile(r"['\"]([A-Za-z0-9+/=\s]{8,})['\"]", re.S)
LEGACY_LUA_RE = re.compile(r'load\(\s*"((?:\\\d{1,3})*)"\s*\)\s*\(\s*\)')
OCTAL_ESCAPE_RE = re.compile(r"\\([0-7]{3})")


def _names(count):
    names = set()
    while len(names) < count:
        names.add("_" + "".join(secrets.choice(string.ascii_lowercase) for _ in range(8)))
    return list(names)


def _xor(data, key):
    return bytes(value ^ key[index % len(key)] for index, value in enumerate(data))


def _mask(data, key):
    return bytes((value + key[index % len(key)] + index) % 256 for index, value in enumerate(data))


def _unmask(data, key):
    return bytes((value - key[index % len(key)] - index) % 256 for index, value in enumerate(data))


def _numbers(data):
    return ",".join(str(value) for value in data)


def _b64decode(blob):
    if isinstance(blob, str):
        blob = blob.encode()
    text = b"".join(blob.split())
    return base64.b64decode(text + b"=" * (-len(text) % 4), validate=True)


def _escape_octal(data):
    return "".join(f"\\{value:03o}" for value in data)


def _octal_chunks(octal):
    units = [octal[index:index + 4] for index in range(0, len(octal), 4)]
    count = 2 if len(units) < 4096 else 4
    size = max(1, (len(units) + count - 1) // count)
    return ["".join(units[index:index + size]) for index in range(0, len(units), size)]


def detect_language(path, source):
    suffix = Path(path).suffix.lower()
    if suffix in EXTENSIONS:
        return EXTENSIONS[suffix]

    first_line = source.splitlines()[0].lower() if source.splitlines() else ""
    if first_line.startswith("#!"):
        for token, language in [
            ("python", "python"),
            ("bash", "bash"),
            ("zsh", "bash"),
            ("/sh", "bash"),
            ("ruby", "ruby"),
            ("lua", "lua"),
            ("node", "javascript"),
            ("php", "php"),
            ("pwsh", "powershell"),
            ("powershell", "powershell"),
        ]:
            if token in first_line:
                return language

    if "<?php" in source:
        return "php"
    if re.search(r"^\s*(?:def|class|import|from)\s", source, re.M) or "print(" in source:
        return "python"
    if re.search(r"\b(?:const|let|var)\s+[\w$]|console\.log|=>", source):
        return "javascript"
    if re.search(r"^\s*(?:Write-Host|param\s*\(|\$\w+\s*=)", source, re.M | re.I):
        return "powershell"
    if re.search(r"^\s*(?:puts|require)\b|\bdo\s*\|", source, re.M):
        return "ruby"
    if re.search(r"^\s*local\s+|\bfunction\s+\w+\s*\(", source, re.M):
        return "lua"
    if re.search(r"^\s*(?:echo|if|for|while|case)\s|\bfi\b|\bdone\b", source, re.M):
        return "bash"
    raise ValueError("cannot detect language; set LANG")


def _split_shebang(source):
    first, separator, rest = source.partition("\n")
    if first.startswith("#!"):
        return first, rest
    return None, source


def _strip_php(body):
    body = re.sub(r"^\s*<\?php\s*", "", body, count=1)
    return re.sub(r"\?>\s*$", "", body)


def obfuscate(source, language):
    if language not in LANGUAGES:
        raise ValueError(f"unknown language: {language}")

    shebang, body = _split_shebang(source)
    if language == "php":
        body = _strip_php(body)
    plain = MAGIC + body.encode()

    if language == "bash":
        chunks = _octal_chunks(_escape_octal(gzip.compress(plain, mtime=0)))
        names = _names(len(chunks))
        loader = "\n".join(f"{name}='{chunk}'" for name, chunk in zip(names, chunks))
        expression = "".join("${" + name + "}" for name in names)
        loader += f'\neval "$(printf \'%b\' "{expression}" | gzip -dc | tail -c +5)"\n'
    else:
        p, k, d, i = _names(4)
        key = secrets.token_bytes(KEY_LEN)
        if language in ("python", "ruby", "php"):
            packet = key + _xor(zlib.compress(plain), key)
        elif language == "powershell":
            packet = key + _xor(gzip.compress(plain, mtime=0), key)
        elif language == "lua":
            packet = key + _mask(plain, key)
        else:
            packet = key + _xor(plain, key)
        nums = _numbers(packet)

        if language == "python":
            z = _names(1)[0]
            loader = (
                f"import zlib as {z}\n"
                f"{p}=bytes([{nums}])\n"
                f"{k}={p}[:16]\n"
                f"{d}=bytes({p}[{i}+16]^{k}[{i}%16] for {i} in range(len({p})-16))\n"
                f"exec({z}.decompress({d})[4:])\n"
            )
        elif language == "ruby":
            loader = (
                "require'zlib'\n"
                f"{p}=[{nums}].pack('C*')\n"
                f"{k}={p}[0,16]\n"
                f"{d}={p}[16..-1].bytes.each_with_index.map{{|v,i|v^{k}.getbyte(i%16)}}.pack('C*')\n"
                f"eval(Zlib::Inflate.inflate({d})[4..-1].force_encoding('UTF-8'))\n"
            )
        elif language == "php":
            p, k, d, i = "$" + p, "$" + k, "$" + d, "$" + i
            loader = (
                "<?php\n"
                f"{p}=[{nums}];\n"
                f"{p}=pack('C*',...{p});\n"
                f"{k}=substr({p},0,16);\n"
                f"{d}='';\n"
                f"for({i}=0;{i}<strlen({p})-16;{i}++){d}.=chr(ord({p}[{i}+16])^ord({k}[{i}%16]));\n"
                f"eval(substr(gzuncompress({d}),4));\n"
            )
        elif language == "powershell":
            p, k, d, i = "$" + p, "$" + k, "$" + d, "$" + i
            m, g, r = ("$" + name for name in _names(3))
            loader = (
                "Add-Type -AssemblyName System.IO.Compression\n"
                f"{p}=[byte[]]({nums})\n"
                f"{k}={p}[0..15]\n"
                f"{d}=[byte[]]::new({p}.Length-16)\n"
                f"for({i}=0;{i} -lt {d}.Length;{i}++){{{d}[{i}]={p}[{i}+16] -bxor {k}[{i}%16]}}\n"
                f"{m}=New-Object IO.MemoryStream(,{d})\n"
                f"{g}=New-Object IO.Compression.GZipStream({m},[IO.Compression.CompressionMode]::Decompress)\n"
                f"{r}=New-Object IO.StreamReader({g})\n"
                f"Invoke-Expression ({r}.ReadToEnd()).Substring(4)\n"
            )
        elif language == "javascript":
            loader = (
                f"var {p}=[{nums}],{k}={p}.slice(0,16),{d}=new Uint8Array({p}.length-16);\n"
                f"for(var {i}=0;{i}<{d}.length;{i}++){d}[{i}]={p}[{i}+16]^{k}[{i}%16];\n"
                f"eval(new TextDecoder().decode({d}).slice(4));\n"
            )
        else:
            key_refs = ",".join(f"{p}[{index}]" for index in range(1, KEY_LEN + 1))
            b = _names(1)[0]
            loader = (
                f"local {p}={{{nums}}}\n"
                f"local {k}={{{key_refs}}}\n"
                f"local {b}={{}}\n"
                f"for {i}=17,#{p} do {b}[{i}-16]=string.char(({p}[{i}]-{k}[({i}-17)%16+1]-({i}-17))%256) end\n"
                f"load(table.concat({b}):sub(5))()\n"
            )

    line = shebang or DEFAULT_SHEBANG.get(language)
    return (line + "\n" if line else "") + loader


def _new_body(text, language):
    if language == "bash":
        chunks = OCTAL_RE.findall(text)
        if not chunks:
            return None
        raw = bytes(int(value, 8) for value in OCTAL_ESCAPE_RE.findall("".join(chunks)))
        plain = gzip.decompress(raw)
        if not plain.startswith(MAGIC):
            raise ValueError("bad payload")
        return plain[len(MAGIC):].decode()

    candidates = []
    for match in NUM_RE.finditer(text):
        values = [int(value) for value in re.findall(r"\d+", match.group(0))]
        if len(values) >= KEY_LEN + 4 and all(value <= 255 for value in values):
            candidates.append(values)
    if not candidates:
        return None

    values = max(candidates, key=len)
    key = bytes(values[:KEY_LEN])
    payload = bytes(values[KEY_LEN:])
    if language == "lua":
        plain = _unmask(payload, key)
    else:
        plain = _xor(payload, key)
    if language in ("python", "ruby", "php"):
        plain = zlib.decompress(plain)
    elif language == "powershell":
        plain = gzip.decompress(plain)
    if not plain.startswith(MAGIC):
        raise ValueError("bad payload")
    return plain[len(MAGIC):].decode()


def deobfuscate(wrapper, language):
    if language not in LANGUAGES:
        raise ValueError(f"unknown language: {language}")

    shebang, text = _split_shebang(wrapper)
    body = _new_body(text, language)
    if body is None:
        if language == "lua":
            match = LEGACY_LUA_RE.search(text)
            if match:
                body = bytes(int(value) for value in re.findall(r"\\(\d{1,3})", match.group(1))).decode()
        if body is None:
            match = LEGACY_QUOTED_RE.search(text)
            if match:
                body = _b64decode(match.group(1)).decode()
            elif re.fullmatch(r"[A-Za-z0-9+/=\s]+", text.strip()):
                body = _b64decode(text.strip()).decode()
            else:
                raise ValueError("no obfuscated payload found")

    if language == "php":
        body = "<?php\n" + body.lstrip()
    line = shebang if shebang else ""
    return (line + "\n" if line else "") + body


def default_output(path, mode, language):
    path = Path(path)
    suffix = path.suffix or DEFAULT_EXT[language]
    stem = path.stem
    if mode == "deobfuscate":
        stem = re.sub(r"[._-](?:obf|ob)$", "", stem, flags=re.I)
        return path.with_name(f"{stem}_dc{suffix}")
    return path.with_name(f"{stem}_ob{suffix}")


@module(
    path="auxiliary/obfuscate/script",
    name="Script Obfuscator",
    description="Auto-detect a script by path or shebang and wrap it in a compressed, key-masked numeric loader; recover the original source.",
    options=[
        Opt("MODE", "Operation", type="enum", choices=MODES, default="obfuscate"),
        Opt("LANG", "Script language", type="enum", choices=CHOICES, default="auto"),
        Opt("FILE", "Script or wrapped file", required=True, type="path"),
        Opt("OUTPUT", "Output file (default: <name>_ob.<ext> or <name>_dc.<ext>)", type="path"),
    ],
)
def run(opts):
    try:
        source = Path(opts["FILE"]).read_text()
    except (OSError, UnicodeDecodeError) as exc:
        sys.stderr.write(f"[-] cannot read input: {exc}\n")
        return 2

    try:
        language = opts["LANG"]
        if language == "auto":
            language = detect_language(opts["FILE"], source)
        if opts["MODE"] == "obfuscate":
            result = obfuscate(source, language)
        else:
            result = deobfuscate(source, language)
    except (ValueError, binascii.Error, UnicodeDecodeError, zlib.error, OSError) as exc:
        sys.stderr.write(f"[-] {exc}\n")
        return 1

    output = opts.get("OUTPUT") or default_output(opts["FILE"], opts["MODE"], language)
    try:
        Path(output).write_text(result)
    except OSError as exc:
        sys.stderr.write(f"[-] cannot write output: {exc}\n")
        return 2

    print(f"[+] {opts['MODE']}d {opts['FILE']} -> {output} ({len(result)} bytes)")
    return 0
