import base64
import hashlib
import hmac
import json
import sys
import time

from ...module import Opt, module

HMAC_ALGS = {
    "HS256": hashlib.sha256,
    "HS384": hashlib.sha384,
    "HS512": hashlib.sha512,
}


def _decode(part):
    padded = part + "=" * (-len(part) % 4)
    return base64.urlsafe_b64decode(padded.encode())


def _json(part, label):
    try:
        value = json.loads(_decode(part))
    except (ValueError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid {label} segment: {exc}")
    return value


@module(
    path="module/analyze/jwt",
    name="JWT Analyzer",
    description="Decode a JWT, inspect claims, and verify HMAC signatures with a known secret.",
    options=[
        Opt("JWT", "JWT value", required=True),
        Opt("SECRET", "HMAC secret for signature verification", default=""),
    ],
)
def run(opts):
    token = opts["JWT"].strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    parts = token.split(".")
    if len(parts) != 3:
        sys.stderr.write("[-] JWT must have three dot-separated segments\n")
        return 2
    try:
        header = _json(parts[0], "header")
        payload = _json(parts[1], "payload")
    except ValueError as exc:
        sys.stderr.write(f"[-] {exc}\n")
        return 2
    if not isinstance(header, dict):
        sys.stderr.write("[-] JWT header must be a JSON object\n")
        return 2

    print("[*] header:")
    print(json.dumps(header, indent=2))
    print("[*] payload:")
    print(json.dumps(payload, indent=2))

    alg = str(header.get("alg", ""))
    if alg.lower() == "none":
        print("[!] alg is none; the token is unsigned")

    if isinstance(payload, dict):
        now = int(time.time())
        claims = (("exp", "expired"), ("nbf", "not valid yet"), ("iat", "issued in the future"))
        for name, message in claims:
            value = payload.get(name)
            if not isinstance(value, (int, float)):
                continue
            if name == "exp" and now >= value:
                print(f"[!] token {message}")
            elif name == "nbf" and now < value:
                print(f"[!] token {message}")
            elif name == "iat" and value > now:
                print(f"[!] token {message}")

    secret = opts.get("SECRET", "")
    if not secret:
        print("[*] signature not verified; set SECRET to verify an HMAC token")
        return 0

    digest = HMAC_ALGS.get(alg)
    if not digest:
        print(f"[-] cannot verify {alg or 'unknown'} with a shared secret")
        return 0
    signing_input = f"{parts[0]}.{parts[1]}".encode()
    expected = hmac.new(secret.encode(), signing_input, digest).digest()
    try:
        supplied = _decode(parts[2])
    except ValueError:
        supplied = b""
    if hmac.compare_digest(expected, supplied):
        print("[+] signature valid")
    else:
        print("[-] signature invalid")
    return 0
