import urllib.parse

from ...module import Opt, module
from ..osint.common import fetch

COMMON_FILES = [
    ".git/config",
    ".env",
    "robots.txt",
    "sitemap.xml",
    "phpinfo.php",
    "config.php",
    "wp-config.php",
    "backup.zip",
    ".DS_Store",
]

XSS_PAYLOAD = "<script>alert(1)</script>"
SQL_PAYLOADS = ["'", "\"", "' OR '1'='1"]
SQL_ERRORS = [
    "you have an error in your sql syntax",
    "warning: mysql",
    "unclosed quotation mark",
    "quoted string not properly terminated",
    "sqlstate",
    "ora-01756",
    "microsoft ole db provider for sql server",
]


@module(
    path="auxiliary/scan/vuln",
    name="Web Vulnerability Scanner",
    description="Look for exposed files, reflected XSS and error-based SQL injection.",
    options=[
        Opt("URL", "Base URL (e.g. https://example.com/page)", required=True),
        Opt("PARAMS", "Comma-separated parameters to test", default="id,input,q"),
        Opt("TIMEOUT", "Per-request timeout in seconds", type="float", default="8"),
    ],
)
def run(opts):
    base = opts["URL"]
    timeout = max(1.0, opts["TIMEOUT"])
    origin = base.split("?", 1)[0].rstrip("/")

    print(f"[*] checking exposed files on {origin}")
    for path in COMMON_FILES:
        status, body, _ = fetch(f"{origin}/{path}", timeout=timeout)
        if status == 200 and body:
            print(f"[+] exposed file: {origin}/{path}")

    params = [p.strip() for p in opts["PARAMS"].split(",") if p.strip()]
    print(f"\n[*] testing {len(params)} parameters")

    for param in params:
        url = base + ("&" if "?" in base else "?") + param + "=" + urllib.parse.quote(XSS_PAYLOAD)
        status, body, _ = fetch(url, timeout=timeout)
        if body and XSS_PAYLOAD.encode() in body:
            print(f"[+] reflected XSS on '{param}'")

        for payload in SQL_PAYLOADS:
            probe = base + ("&" if "?" in base else "?") + param + "=" + urllib.parse.quote(payload)
            status, body, _ = fetch(probe, timeout=timeout)
            text = body.decode("utf-8", "replace").lower()
            if any(signature in text for signature in SQL_ERRORS):
                print(f"[+] possible SQL injection on '{param}' with payload: {payload}")
                break
    return 0
