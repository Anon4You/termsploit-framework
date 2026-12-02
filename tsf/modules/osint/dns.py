import shutil
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor

from ...module import Opt, module

DEFAULT_SUBS = [
    "www", "mail", "api", "dev", "staging", "test", "admin", "blog", "shop",
    "app", "cdn", "static", "vpn", "git", "cpanel", "webmail", "smtp", "ftp",
    "portal", "dashboard", "docs", "support", "ns1", "ns2", "mx",
]

RECORD_TYPES = ["A", "AAAA", "NS", "MX", "TXT", "CNAME", "SOA"]


def _dig(name, record):
    if not shutil.which("dig"):
        return []
    try:
        out = subprocess.run(
            ["dig", "+short", record, name], capture_output=True, text=True, timeout=10
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [line.strip().rstrip(".") for line in out.splitlines() if line.strip()]


def _resolve(host):
    try:
        return socket.gethostbyname(host)
    except OSError:
        return None


@module(
    path="auxiliary/osint/dns",
    name="DNS Enumeration",
    description="Look up DNS records and discover common subdomains for a domain.",
    options=[
        Opt("DOMAIN", "Domain to enumerate", required=True),
        Opt("SUBDOMAINS", "Brute-force common subdomains", type="bool", default="true"),
        Opt("WORDLIST", "Custom subdomain wordlist", type="path"),
        Opt("THREADS", "Concurrent resolvers", type="int", default="20"),
    ],
)
def run(opts):
    domain = opts["DOMAIN"].strip().replace("http://", "").replace("https://", "").strip("/")

    if not shutil.which("dig"):
        print("[!] dig not found; record lookups skipped (pkg install dnsutils)")
    print(f"[*] DNS records for {domain}")
    for record in RECORD_TYPES:
        values = _dig(domain, record)
        if values:
            print(f"  {record:<6} {', '.join(values[:6])}")

    if not opts.get("SUBDOMAINS"):
        return 0

    if opts.get("WORDLIST"):
        try:
            words = [
                line.strip()
                for line in open(opts["WORDLIST"], errors="replace")
                if line.strip() and not line.startswith("#")
            ]
        except OSError as exc:
            print(f"[-] cannot read wordlist: {exc}")
            return 2
    else:
        words = DEFAULT_SUBS

    threads = max(1, opts["THREADS"])
    print(f"\n[*] probing {len(words)} subdomains")

    def probe(word):
        host = f"{word}.{domain}"
        ip = _resolve(host)
        return host, ip

    found = []
    with ThreadPoolExecutor(max_workers=threads) as pool:
        for host, ip in pool.map(probe, words):
            if ip:
                found.append(host)
                print(f"[+] {host} -> {ip}")

    print(f"\n[*] {len(found)} subdomains found")
    return 0
