import base64
import binascii
import sys
import urllib.parse

from ...module import Opt, module

MODES = [
    "base64-encode",
    "base64-decode",
    "hex-encode",
    "hex-decode",
    "url-encode",
    "url-decode",
]


@module(
    path="auxiliary/analyze/encode",
    name="Encode / Decode",
    description="Encode or decode data using base64, hex or URL encoding.",
    options=[
        Opt("MODE", "Operation", required=True, type="enum", choices=MODES),
        Opt("DATA", "Value to transform", default=""),
        Opt("FILE", "Read input from a file instead of DATA", type="path"),
    ],
)
def run(opts):
    if opts.get("FILE"):
        try:
            data = open(opts["FILE"], "rb").read()
        except OSError as exc:
            sys.stderr.write(f"[-] cannot read file: {exc}\n")
            return 2
    else:
        data = (opts.get("DATA") or "").encode()

    mode = opts["MODE"]
    try:
        if mode == "base64-encode":
            result = base64.b64encode(data).decode()
        elif mode == "base64-decode":
            result = base64.b64decode(data).decode("utf-8", "replace")
        elif mode == "hex-encode":
            result = binascii.hexlify(data).decode()
        elif mode == "hex-decode":
            result = binascii.unhexlify(data.strip()).decode("utf-8", "replace")
        elif mode == "url-encode":
            result = urllib.parse.quote_from_bytes(data)
        else:  # url-decode
            result = urllib.parse.unquote_to_bytes(data).decode("utf-8", "replace")
    except (binascii.Error, ValueError) as exc:
        sys.stderr.write(f"[-] {mode} failed: {exc}\n")
        return 1

    print(result)
    return 0
