import sys
import zipfile

from ...module import Opt, module


def _unlock(archive, names, password):
    for name in names:
        try:
            with archive.open(name, pwd=password) as fh:
                fh.read(1)
            return True
        except RuntimeError:
            continue
        except (OSError, ValueError, zipfile.BadZipFile):
            continue
    return False


@module(
    path="auxiliary/brute/zip",
    name="ZIP Password Cracker",
    description="Crack the password of an encrypted ZIP archive.",
    options=[
        Opt("ZIPFILE", "Encrypted ZIP archive", required=True, type="path"),
        Opt("WORDLIST", "Path to the wordlist", required=True, type="path"),
        Opt("EXTRACT", "Directory to extract into on success", type="path"),
    ],
)
def run(opts):
    try:
        archive = zipfile.ZipFile(opts["ZIPFILE"])
    except (FileNotFoundError, zipfile.BadZipFile) as exc:
        sys.stderr.write(f"[-] cannot open archive: {exc}\n")
        return 2

    names = archive.namelist()
    if not names:
        sys.stderr.write("[-] archive is empty\n")
        return 2

    count = 0
    try:
        with open(opts["WORDLIST"], "r", errors="replace") as fh:
            for line in fh:
                password = line.rstrip("\r\n").encode("utf-8", "ignore")
                count += 1
                if _unlock(archive, names, password):
                    text = password.decode("utf-8", "replace")
                    print(f"[+] password after {count} tries: {text}")
                    if opts.get("EXTRACT"):
                        archive.extractall(opts["EXTRACT"], pwd=password)
                        print(f"[+] extracted to {opts['EXTRACT']}")
                    return 0
    except FileNotFoundError:
        sys.stderr.write(f"[-] wordlist not found: {opts['WORDLIST']}\n")
        return 2

    print(f"[-] no match after {count} tries")
    return 1
