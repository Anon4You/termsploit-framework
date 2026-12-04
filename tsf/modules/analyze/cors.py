import sys
import urllib.error
import urllib.request

from ...module import Opt, module


def _request(url, method, origin, request_method, timeout):
    headers = {
        "Origin": origin,
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)",
        "Accept": "*/*",
    }
    if method == "OPTIONS":
        headers["Access-Control-Request-Method"] = request_method
        headers["Access-Control-Request-Headers"] = "authorization, content-type"
    request = urllib.request.Request(url, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.headers
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers
    except (OSError, ValueError) as exc:
        raise RuntimeError(str(exc))


@module(
    path="module/analyze/cors",
    name="CORS Policy Checker",
    description="Check CORS origin reflection, credentials, and preflight policy.",
    options=[
        Opt("URL", "Target URL", required=True),
        Opt("ORIGIN", "Origin to test", default="https://example.com"),
        Opt("PREFLIGHT", "Also send an OPTIONS preflight", type="bool", default="true"),
        Opt("REQUEST_METHOD", "Method requested during preflight", default="GET"),
        Opt("TIMEOUT", "Request timeout in seconds", type="float", default="8"),
    ],
)
def run(opts):
    url = opts["URL"]
    origin = opts["ORIGIN"]
    try:
        status, headers = _request(url, "GET", origin, opts["REQUEST_METHOD"], opts["TIMEOUT"])
    except RuntimeError as exc:
        sys.stderr.write(f"[-] request failed: {exc}\n")
        return 2

    allow_origin = headers.get("Access-Control-Allow-Origin")
    allow_credentials = (headers.get("Access-Control-Allow-Credentials") or "").lower() == "true"
    vary = headers.get("Vary") or ""

    print(f"[*] GET {url} -> {status}")
    if not allow_origin:
        print("[-] no Access-Control-Allow-Origin header")
    else:
        print(f"[*] Access-Control-Allow-Origin: {allow_origin}")
        print(f"[*] credentials allowed: {'yes' if allow_credentials else 'no'}")
        if allow_origin == "*":
            print("[*] wildcard origin; any site can read responses without credentials")
            if allow_credentials:
                print("[!] wildcard origin combined with credentials is invalid/insecure")
        elif allow_origin == origin:
            print("[!] origin is reflected by the server")
            if allow_credentials:
                print("[!] reflected origin with credentials exposes authenticated data")
        elif allow_origin == "null":
            print("[!] null origin is allowed")
        else:
            print(f"[*] fixed origin allowed: {allow_origin}")
        if allow_origin != "*" and "origin" not in vary.lower():
            print("[!] missing Vary: Origin header on a reflected policy")

    if not opts.get("PREFLIGHT"):
        return 0
    try:
        status, headers = _request(url, "OPTIONS", origin, opts["REQUEST_METHOD"], opts["TIMEOUT"])
    except RuntimeError as exc:
        print(f"[!] preflight failed: {exc}")
        return 0

    print(f"\n[*] OPTIONS {url} -> {status}")
    for name in ("Access-Control-Allow-Origin", "Access-Control-Allow-Methods", "Access-Control-Allow-Headers", "Access-Control-Max-Age"):
        value = headers.get(name)
        if value:
            print(f"[*] {name}: {value}")
    if not headers.get("Access-Control-Allow-Origin"):
        print("[-] preflight has no Access-Control-Allow-Origin header")
    return 0
