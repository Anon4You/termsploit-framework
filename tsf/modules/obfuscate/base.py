import base64
import binascii
import gzip
import sys
import urllib.parse
import zlib
from pathlib import Path

from ...module import Opt, module

MODES = ["encode", "decode"]
METHODS = [
    "base64",
    "base32",
    "base58",
    "hex",
    "reverse",
    "xor",
    "gzip-base64",
    "zlib-base64",
    "url",
    "tsf",
]

B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58encode(data):
    number = int.from_bytes(data, "big")
    encoded = ""
    while number:
        number, index = divmod(number, 58)
        encoded = B58_ALPHABET[index] + encoded
    padding = len(data) - len(data.lstrip(b"\x00"))
    return "1" * padding + encoded


def b58decode(text):
    number = 0
    for char in text:
        try:
            number = number * 58 + B58_ALPHABET.index(char)
        except ValueError:
            raise ValueError(f"invalid base58 character: {char!r}")
    raw = number.to_bytes((number.bit_length() + 7) // 8, "big") if number else b""
    padding = len(text) - len(text.lstrip("1"))
    return b"\x00" * padding + raw


def xor_bytes(data, key):
    if not key:
        raise ValueError("KEY must not be empty")
    return bytes(byte ^ key[index % len(key)] for index, byte in enumerate(data))


def _b64decode(data):
    text = b"".join(data.split())
    return base64.b64decode(text + b"=" * (-len(text) % 4), validate=True)


def _b32decode(data):
    text = b"".join(data.split()).upper()
    return base64.b32decode(text + b"=" * (-len(text) % 8))


def encode(data, method, key):
    if method == "base64":
        return base64.b64encode(data)
    if method == "base32":
        return base64.b32encode(data)
    if method == "base58":
        return b58encode(data).encode()
    if method == "hex":
        return binascii.hexlify(data)
    if method == "reverse":
        return data[::-1]
    if method == "xor":
        return base64.b64encode(xor_bytes(data, key))
    if method == "gzip-base64":
        return base64.b64encode(gzip.compress(data, mtime=0))
    if method == "zlib-base64":
        return base64.b64encode(zlib.compress(data))
    if method == "url":
        return urllib.parse.quote_from_bytes(data).encode()
    if method == "tsf":
        return b"tsf:" + b58encode(xor_bytes(data[::-1], key)).encode()
    raise ValueError(f"unknown method: {method}")


def decode(data, method, key):
    if method == "base64":
        return _b64decode(data)
    if method == "base32":
        return _b32decode(data)
    if method == "base58":
        return b58decode(data.decode().strip())
    if method == "hex":
        return binascii.unhexlify(b"".join(data.split()))
    if method == "reverse":
        return data[::-1]
    if method == "xor":
        return xor_bytes(_b64decode(data), key)
    if method == "gzip-base64":
        return gzip.decompress(_b64decode(data))
    if method == "zlib-base64":
        return zlib.decompress(_b64decode(data))
    if method == "url":
        return urllib.parse.unquote_to_bytes(data)
    if method == "tsf":
        text = data.strip()
        if text.startswith(b"tsf:"):
            text = text[4:]
        return xor_bytes(b58decode(text.decode()), key)[::-1]
    raise ValueError(f"unknown method: {method}")


def _read(opts):
    if opts.get("FILE"):
        return Path(opts["FILE"]).read_bytes()
    if opts.get("DATA"):
        return opts["DATA"].encode()
    raise ValueError("set DATA or FILE")


def _write(data, output):
    if output:
        Path(output).write_bytes(data)
        print(f"[+] wrote {len(data)} bytes to {output}")
        return 0
    try:
        print(data.decode())
    except UnicodeDecodeError:
        sys.stderr.write("[-] result is binary; set OUTPUT to write it to a file\n")
        return 1
    return 0


@module(
    path="module/obfuscate/base",
    name="Base Obfuscator",
    description="Encode or decode data with base64, base32, base58, hex, URL, XOR, reverse, compression, or the tsf layer.",
    options=[
        Opt("MODE", "Operation", required=True, type="enum", choices=MODES),
        Opt("METHOD", "Transform", type="enum", choices=METHODS, default="base64"),
        Opt("KEY", "XOR key for xor and tsf", default="tsf"),
        Opt("DATA", "Text input", default=""),
        Opt("FILE", "Read input from a file instead of DATA", type="path"),
        Opt("OUTPUT", "Write the result to a file", type="path"),
    ],
)
def run(opts):
    try:
        data = _read(opts)
        key = opts["KEY"].encode()
        if opts["MODE"] == "encode":
            result = encode(data, opts["METHOD"], key)
        else:
            result = decode(data, opts["METHOD"], key)
        return _write(result, opts.get("OUTPUT"))
    except (OSError, ValueError, binascii.Error, zlib.error, gzip.BadGzipFile) as exc:
        sys.stderr.write(f"[-] {exc}\n")
        return 1
