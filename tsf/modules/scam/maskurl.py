import sys
import urllib.parse

from ...module import Opt, module
from ..osint.common import fetch


@module(
    path="auxiliary/gather/urlmask",
    name="URL Masker",
    description="Shorten a URL and build a user@host style masked link.",
    options=[
        Opt("URL", "URL to mask", required=True),
        Opt("DOMAIN", "Display domain placed before the @", default=""),
    ],
)
def run(opts):
    url = opts["URL"].strip()
    if not url.startswith(("http://", "https://")):
        sys.stderr.write("[-] URL must start with http:// or https://\n")
        return 2

    endpoint = "https://is.gd/create.php?format=simple&url=" + urllib.parse.quote(url, safe="")
    status, body, _ = fetch(endpoint, timeout=15)
    if status != 200 or not body:
        sys.stderr.write("[-] shortening failed\n")
        return 2
    short = body.decode("utf-8", "replace").strip()
    if not short.startswith("http"):
        sys.stderr.write(f"[-] unexpected response: {short}\n")
        return 2

    print(f"[*] short url : {short}")
    if opts.get("DOMAIN"):
        masked = f"{opts['DOMAIN']}@{short.split('://', 1)[-1]}"
        print(f"[+] masked url: {masked}")
    return 0
