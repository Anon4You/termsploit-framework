import shutil
import socket
import subprocess
import sys

from ...module import Opt, module


def _run(command, timeout=20):
    if not shutil.which(command[0]):
        return ""
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def _dig(domain, record):
    out = _run(["dig", "+short", record, domain], timeout=10)
    return [line.strip().rstrip(".") for line in out.splitlines() if line.strip()]


@module(
    path="auxiliary/osint/website",
    name="Website Recon",
    description="Gather DNS records and WHOIS registration data for a domain.",
    options=[
        Opt("DOMAIN", "Domain to inspect", required=True),
    ],
)
def run(opts):
    domain = opts["DOMAIN"].strip().replace("http://", "").replace("https://", "").strip("/")

    a_records = _dig(domain, "A")
    if not a_records:
        try:
            a_records = [socket.gethostbyname(domain)]
        except OSError:
            a_records = []

    print(f"[*] DNS records for {domain}")
    for key, record in (("A", "A"), ("AAAA", "AAAA"), ("NS", "NS"), ("MX", "MX"), ("TXT", "TXT")):
        values = _dig(domain, record)
        if values:
            print(f"  {key:<5} {', '.join(values[:6])}")

    print(f"\n[*] WHOIS for {domain}")
    whois = _run(["whois", domain], timeout=25)
    if not whois:
        sys.stderr.write("[-] whois not available (pkg install whois)\n")
        return 0 if a_records else 1

    interesting = (
        "Registrar:",
        "Creation Date:",
        "Updated Date:",
        "Registry Expiry Date:",
        "Registrant Organization:",
        "Name Server:",
        "Domain Status:",
    )
    for line in whois.splitlines():
        if any(line.strip().startswith(marker) for marker in interesting):
            print("  " + line.strip())
    return 0
