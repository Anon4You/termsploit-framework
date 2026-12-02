import threading
import time
import urllib.request

from ...module import Opt, module
from .common import user_agent


@module(
    path="auxiliary/dos/http",
    name="HTTP Flood Stress Test",
    description="Send HTTP GET requests at a URL to stress-test a web server.",
    options=[
        Opt("URL", "Target URL", required=True),
        Opt("THREADS", "Number of request threads", type="int", default="32"),
        Opt("DURATION", "Duration in seconds", type="int", default="30"),
        Opt("RATE", "Requests per second per thread", type="int", default="10"),
    ],
)
def run(opts):
    url = opts["URL"]
    threads = max(1, opts["THREADS"])
    duration = max(1, opts["DURATION"])
    rate = max(1, opts["RATE"])
    deadline = time.time() + duration
    counts = [0] * threads

    def worker(idx):
        sent = 0
        interval = 1.0 / rate
        while time.time() < deadline:
            req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
            try:
                urllib.request.urlopen(req, timeout=5).read(128)
                sent += 1
            except Exception:
                sent += 1
            counts[idx] = sent
            time.sleep(interval)

    print(f"[*] http flood -> {url} for {duration}s, {threads} threads @ {rate}/s each")
    workers = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(threads)]
    start = time.time()
    for t in workers:
        t.start()
    try:
        while any(t.is_alive() for t in workers):
            time.sleep(0.5)
            print(f"\r[*] {sum(counts):,} requests  {time.time() - start:.0f}s", end="", flush=True)
    except KeyboardInterrupt:
        print("\n[!] interrupted")
    finally:
        for t in workers:
            t.join(timeout=1)
    print(f"\n[+] sent ~{sum(counts):,} requests in {time.time() - start:.1f}s")
    return 0
