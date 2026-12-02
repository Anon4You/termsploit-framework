import re
import shutil
import subprocess
import sys

from ...module import Opt, module

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

DISPOSABLE = {
    "mailinator.com",
    "guerrillamail.com",
    "10minutemail.com",
    "tempmail.com",
    "throwawaymail.com",
    "yopmail.com",
    "trashmail.com",
    "sharklasers.com",
    "getnada.com",
    "maildrop.cc",
}


def _mx_records(domain):
    try:
        import dns.resolver

        try:
            answers = dns.resolver.resolve(domain, "MX")
            return sorted(str(r.exchange).rstrip(".") for r in answers)
        except Exception:
            pass
    except ImportError:
        pass

    dig = shutil.which("dig")
    if not dig:
        return []
    try:
        out = subprocess.run(
            [dig, "+short", "MX", domain],
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    records = []
    for line in out.splitlines():
        parts = line.split()
        if parts:
            records.append(parts[-1].rstrip("."))
    return sorted(records)


@module(
    path="auxiliary/osint/email",
    name="Email Recon",
    description="Validate an email address and inspect its domain's mail records.",
    options=[
        Opt("EMAIL", "Email address to inspect", required=True),
    ],
)
def run(opts):
    email = opts["EMAIL"].strip()
    if not EMAIL_RE.match(email):
        sys.stderr.write("[-] invalid email syntax\n")
        return 1

    local, domain = email.rsplit("@", 1)
    records = _mx_records(domain)
    disposable = domain.lower() in DISPOSABLE

    rows = [
        ["Email", email],
        ["Local part", local],
        ["Domain", domain],
        ["Disposable", "yes" if disposable else "no"],
        ["MX records", ", ".join(records) if records else "none found"],
        ["Deliverable", "likely" if records else "unknown"],
    ]
    for key, value in rows:
        print(f"  {key:<12} {value}")
    return 0 if records else 1
