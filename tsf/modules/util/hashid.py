import re

from ...module import Opt, module

BY_LENGTH = {
    32: ["MD5", "NTLM"],
    40: ["SHA1"],
    56: ["SHA224"],
    64: ["SHA256", "SHA3-256", "BLAKE2s"],
    96: ["SHA384"],
    128: ["SHA512", "SHA3-512", "BLAKE2b"],
}

PREFIX = {
    "$2a$": "bcrypt",
    "$2b$": "bcrypt",
    "$2y$": "bcrypt",
    "$argon2": "Argon2",
    "$1$": "MD5-crypt",
    "$5$": "SHA256-crypt",
    "$6$": "SHA512-crypt",
    "$y$": "yescrypt",
}


@module(
    path="auxiliary/analyze/hashid",
    name="Hash Identifier",
    description="Guess the algorithm of a hash from its format and length.",
    options=[
        Opt("HASH", "Hash value to identify", required=True),
    ],
)
def run(opts):
    value = opts["HASH"].strip()
    guesses = []

    for prefix, name in PREFIX.items():
        if value.startswith(prefix):
            guesses.append(name)

    if not guesses and re.fullmatch(r"[A-Fa-f0-9]+", value):
        guesses.extend(BY_LENGTH.get(len(value), []))

    if not guesses:
        print("[-] unknown hash format")
        return 1

    print(f"[*] length: {len(value)}")
    for name in guesses:
        print(f"[+] possible: {name}")
    return 0
