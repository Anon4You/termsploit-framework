import hashlib
import subprocess
import sys
import time

from ... import config
from ...module import Opt, module

ALGOS = [
    "md5",
    "sha1",
    "sha224",
    "sha256",
    "sha384",
    "sha512",
    "sha3_256",
    "sha3_512",
    "blake2b",
    "blake2s",
]

GO_ALGOS = {"md5", "sha1", "sha224", "sha256", "sha384", "sha512"}

LEN_TO_ALGO = {32: "md5", 40: "sha1", 56: "sha224", 64: "sha256", 96: "sha384", 128: "sha512"}


def detect(target):
    if target.startswith("$"):
        return None
    return LEN_TO_ALGO.get(len(target))


def digest(algo, word):
    try:
        return hashlib.new(algo, word).hexdigest()
    except ValueError:
        return None


@module(
    path="auxiliary/brute/hash",
    name="Hash Cracker",
    description="Crack a password hash against a wordlist.",
    options=[
        Opt("HASH", "Hash digest to crack", required=True),
        Opt("HASHTYPE", "Algorithm (auto-detected when blank)", type="enum", choices=ALGOS),
        Opt("WORDLIST", "Path to the wordlist", required=True, type="path"),
    ],
)
def run(opts):
    target = opts["HASH"].strip().lower()
    algo = opts.get("HASHTYPE") or detect(target)
    if not algo:
        sys.stderr.write("[-] could not detect hash type; set HASHTYPE\n")
        return 2

    print(f"[*] algorithm : {algo}")
    print(f"[*] target    : {target}")
    print(f"[*] wordlist  : {opts['WORDLIST']}")

    binary = config.binary("tsfbrute")
    if binary and algo in GO_ALGOS:
        command = [binary, "-hash", target, "-wordlist", opts["WORDLIST"]]
        if opts.get("HASHTYPE"):
            command += ["-type", algo]
        print("[*] engine    : go")
        sys.stdout.flush()
        return subprocess.call(command)
    print("[*] engine    : python")

    count = 0
    start = time.time()
    try:
        with open(opts["WORDLIST"], "r", errors="replace") as fh:
            for line in fh:
                word = line.rstrip("\r\n")
                count += 1
                if digest(algo, word.encode()) == target:
                    print(f"[+] cracked after {count} tries: {word}")
                    return 0
                if count % 200000 == 0:
                    rate = count / max(time.time() - start, 1e-6)
                    sys.stderr.write(f"\r[*] {count} tried ({rate:,.0f}/s)")
                    sys.stderr.flush()
    except FileNotFoundError:
        sys.stderr.write(f"[-] wordlist not found: {opts['WORDLIST']}\n")
        return 2
    print(f"\n[-] no match after {count} tries")
    return 1
