import shutil
import subprocess
import sys

from ...module import Opt, module


def _backend():
    if shutil.which("qpdf"):
        return "qpdf", None
    try:
        import pikepdf

        return "pikepdf", pikepdf
    except ImportError:
        pass
    try:
        import pypdf

        return "pypdf", pypdf
    except ImportError:
        pass
    try:
        import PyPDF2

        return "pypdf2", PyPDF2
    except ImportError:
        return None, None


def _try_qpdf(path, password):
    try:
        result = subprocess.run(
            ["qpdf", f"--password={password}", "--check", path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
        return result.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _try_pikepdf(pikepdf, path, password):
    try:
        pdf = pikepdf.open(path, password=password)
        pdf.close()
        return True
    except Exception:
        return False


def _try_pypdf(lib, path, password):
    try:
        reader = lib.PdfReader(path)
        if not reader.is_encrypted:
            return True
        return reader.decrypt(password) > 0
    except Exception:
        return False


@module(
    path="auxiliary/brute/pdf",
    name="PDF Password Cracker",
    description="Crack the password of an encrypted PDF document.",
    options=[
        Opt("PDFFILE", "Encrypted PDF document", required=True, type="path"),
        Opt("WORDLIST", "Path to the wordlist", required=True, type="path"),
    ],
)
def run(opts):
    kind, lib = _backend()
    if not kind:
        sys.stderr.write("[-] install a PDF backend: pkg install qpdf  (or pip install pypdf)\n")
        return 2
    print(f"[*] backend: {kind}")

    count = 0
    try:
        with open(opts["WORDLIST"], "r", errors="replace") as fh:
            for line in fh:
                password = line.rstrip("\r\n")
                count += 1
                if kind == "qpdf":
                    ok = _try_qpdf(opts["PDFFILE"], password)
                elif kind == "pikepdf":
                    ok = _try_pikepdf(lib, opts["PDFFILE"], password)
                else:
                    ok = _try_pypdf(lib, opts["PDFFILE"], password)
                if ok:
                    print(f"[+] password after {count} tries: {password}")
                    return 0
    except FileNotFoundError:
        sys.stderr.write(f"[-] wordlist not found: {opts['WORDLIST']}\n")
        return 2

    print(f"[-] no match after {count} tries")
    return 1
