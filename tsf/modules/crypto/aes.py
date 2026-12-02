import os
import sys

from ...module import Opt, module

MAGIC = b"TSF1"
SALT_LEN = 16
NONCE_LEN = 12
ITERATIONS = 200_000


def _derive(password, salt):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITERATIONS)
    return kdf.derive(password.encode("utf-8"))


@module(
    path="auxiliary/crypto/aes",
    name="AES-GCM File Vault",
    description="Encrypt or decrypt a file with AES-256-GCM and a password.",
    options=[
        Opt("MODE", "Operation to perform", required=True, type="enum", choices=["encrypt", "decrypt"]),
        Opt("FILE", "Input file", required=True, type="path"),
        Opt("PASSWORD", "Vault password", required=True),
        Opt("OUTPUT", "Output file (defaults to FILE + .enc / .dec)", type="path"),
    ],
)
def run(opts):
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        sys.stderr.write("[-] install cryptography: pip install cryptography\n")
        return 2

    path = opts["FILE"]
    try:
        data = open(path, "rb").read()
    except OSError as exc:
        sys.stderr.write(f"[-] cannot read input: {exc}\n")
        return 2

    if opts["MODE"] == "encrypt":
        salt = os.urandom(SALT_LEN)
        nonce = os.urandom(NONCE_LEN)
        key = _derive(opts["PASSWORD"], salt)
        ciphertext = AESGCM(key).encrypt(nonce, data, MAGIC)
        output = opts.get("OUTPUT") or path + ".enc"
        open(output, "wb").write(MAGIC + salt + nonce + ciphertext)
        print(f"[+] encrypted {path} -> {output} ({len(ciphertext)} bytes)")
        return 0

    if not data.startswith(MAGIC) or len(data) < len(MAGIC) + SALT_LEN + NONCE_LEN:
        sys.stderr.write("[-] not a termsploit vault file\n")
        return 2
    offset = len(MAGIC)
    salt = data[offset : offset + SALT_LEN]
    nonce = data[offset + SALT_LEN : offset + SALT_LEN + NONCE_LEN]
    ciphertext = data[offset + SALT_LEN + NONCE_LEN :]
    key = _derive(opts["PASSWORD"], salt)
    try:
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, MAGIC)
    except Exception:
        sys.stderr.write("[-] wrong password or corrupted file\n")
        return 1
    output = opts.get("OUTPUT") or path.removesuffix(".enc") + ".dec"
    open(output, "wb").write(plaintext)
    print(f"[+] decrypted {path} -> {output} ({len(plaintext)} bytes)")
    return 0
