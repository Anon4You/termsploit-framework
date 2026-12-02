import sys
import urllib.error
import urllib.request

from ...module import Opt, module

SECURITY_HEADERS = [
    "Content-Security-Policy",
    "Strict-Transport-Security",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
    "Cross-Origin-Opener-Policy",
]

DISCLOSURE_HEADERS = ["Server", "X-Powered-By", "X-AspNet-Version"]


@module(
    path="auxiliary/analyze/headers",
    name="HTTP Security Headers",
    description="Analyze the HTTP security headers returned by a web server.",
    options=[
        Opt("URL", "Target URL", required=True),
        Opt("TIMEOUT", "Request timeout in seconds", type="float", default="10"),
    ],
)
def run(opts):
    request = urllib.request.Request(
        opts["URL"], headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}
    )
    try:
        response = urllib.request.urlopen(request, timeout=opts["TIMEOUT"])
        headers = response.headers
    except urllib.error.HTTPError as exc:
        headers = exc.headers
    except Exception as exc:
        sys.stderr.write(f"[-] request failed: {exc}\n")
        return 2

    present, missing = [], []
    for name in SECURITY_HEADERS:
        value = headers.get(name)
        if value:
            present.append((name, value))
        else:
            missing.append(name)

    print(f"[*] {len(present)}/{len(SECURITY_HEADERS)} security headers present")
    for name, value in present:
        print(f"[+] {name}: {value}")
    for name in missing:
        print(f"[-] {name}: missing")

    for name in DISCLOSURE_HEADERS:
        value = headers.get(name)
        if value:
            print(f"[!] discloses {name}: {value}")
    return 0
