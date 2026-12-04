import http.client
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

from ...module import Opt, module
from .common import read_lines


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _clean_list(value):
    return [item.strip().lstrip(".") for item in value.split(",") if item.strip()]


def _candidates(word, extensions):
    word = word.lstrip("/")
    if not word:
        return
    yield word
    if word.endswith("/"):
        return
    for extension in extensions:
        yield f"{word}.{extension}"


def _probe(url, timeout, user_agent, statuses):
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=timeout) as response:
            status = response.status
            length = response.headers.get("Content-Length", "-")
    except urllib.error.HTTPError as exc:
        status = exc.code
        length = exc.headers.get("Content-Length", "-")
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError):
        return None
    if status in statuses:
        return url, status, length
    return None


@module(
    path="module/brute/dir",
    name="Directory Brute",
    description="Discover web paths with status-code filtering and optional extensions.",
    options=[
        Opt("URL", "Base URL", required=True),
        Opt("WORDLIST", "Path wordlist", required=True, type="path"),
        Opt("EXTENSIONS", "Comma-separated extensions (php,html)", default=""),
        Opt("STATUS", "Interesting status codes", default="200,204,301,302,307,401,403"),
        Opt("THREADS", "Concurrent requests", type="int", default="10"),
        Opt("TIMEOUT", "Request timeout in seconds", type="float", default="5"),
        Opt("USERAGENT", "HTTP User-Agent", default="tsf/2.0"),
    ],
)
def run(opts):
    base = opts["URL"]
    if not base.startswith(("http://", "https://")):
        sys.stderr.write("[-] URL must start with http:// or https://\n")
        return 2
    if not base.endswith("/"):
        base += "/"

    try:
        statuses = {int(value) for value in _clean_list(opts["STATUS"])}
        words = list(read_lines(opts["WORDLIST"]))
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"[-] {exc}\n")
        return 2
    if not statuses or not words:
        sys.stderr.write("[-] status list or wordlist is empty\n")
        return 2

    extensions = _clean_list(opts["EXTENSIONS"])
    urls = []
    for word in words:
        for candidate in _candidates(word, extensions):
            path = urllib.parse.quote(candidate, safe="/?=&%")
            urls.append(urllib.parse.urljoin(base, path))

    threads = max(1, min(opts["THREADS"], 50))
    print(f"[*] target    : {base}")
    print(f"[*] requests  : {len(urls):,} with {threads} threads")
    print(f"[*] statuses  : {', '.join(str(code) for code in sorted(statuses))}")

    found = 0
    start = time.time()
    with ThreadPoolExecutor(max_workers=threads) as pool:
        futures = [
            pool.submit(_probe, url, opts["TIMEOUT"], opts["USERAGENT"], statuses)
            for url in urls
        ]
        for future in as_completed(futures):
            try:
                result = future.result()
            except Exception:
                result = None
            if result:
                url, status, length = result
                found += 1
                print(f"[+] {status} {length:>8} {url}")
    elapsed = time.time() - start
    print(f"[+] found {found} path(s) in {elapsed:.1f}s")
    return 0 if found else 1
