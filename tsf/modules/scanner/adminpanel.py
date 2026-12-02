import sys
from concurrent.futures import ThreadPoolExecutor

from ...module import Opt, module
from ..osint.common import fetch

PATHS = [
    "/admin",
    "/admin.php",
    "/administrator",
    "/admin/login",
    "/login",
    "/wp-admin",
    "/wp-login.php",
    "/user/login",
    "/backend",
    "/controlpanel",
    "/manage",
    "/dashboard",
    "/phpmyadmin",
    "/server-status",
]

INTERESTING = {200, 301, 302, 401, 403}


@module(
    path="auxiliary/scan/adminpanel",
    name="Admin Panel Finder",
    description="Probe common administrative panel paths on a web server.",
    options=[
        Opt("URL", "Base URL (e.g. https://example.com)", required=True),
        Opt("THREADS", "Concurrent probes", type="int", default="10"),
        Opt("TIMEOUT", "Per-request timeout in seconds", type="float", default="8"),
    ],
)
def run(opts):
    base = opts["URL"].rstrip("/")
    threads = max(1, opts["THREADS"])
    timeout = max(1.0, opts["TIMEOUT"])

    def probe(path):
        status, _, final = fetch(base + path, timeout=timeout)
        return path, status, final

    print(f"[*] probing {len(PATHS)} admin paths on {base}")
    found = []
    with ThreadPoolExecutor(max_workers=threads) as pool:
        for path, status, final in pool.map(probe, PATHS):
            if status in INTERESTING:
                found.append((path, status))
                print(f"[+] {status} {base + path}")

    if not found:
        print("[-] no admin panels found")
        return 0
    print(f"\n[*] {len(found)} candidate panels")
    return 0
