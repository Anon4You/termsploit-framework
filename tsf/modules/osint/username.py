from concurrent.futures import ThreadPoolExecutor

from ...module import Opt, module
from .common import fetch

SITES = [
    ("GitHub", "https://github.com/{u}"),
    ("GitLab", "https://gitlab.com/{u}"),
    ("Reddit", "https://www.reddit.com/user/{u}"),
    ("Pinterest", "https://www.pinterest.com/{u}/"),
    ("Dev.to", "https://dev.to/{u}"),
    ("Medium", "https://medium.com/@{u}"),
    ("Keybase", "https://keybase.io/{u}"),
    ("DockerHub", "https://hub.docker.com/u/{u}"),
    ("npm", "https://www.npmjs.com/~{u}"),
    ("PyPI", "https://pypi.org/user/{u}/"),
    ("SoundCloud", "https://soundcloud.com/{u}"),
    ("Twitch", "https://www.twitch.tv/{u}"),
    ("Telegram", "https://t.me/{u}"),
    ("Kaggle", "https://www.kaggle.com/{u}"),
    ("Codeberg", "https://codeberg.org/{u}"),
    ("Bitbucket", "https://bitbucket.org/{u}/"),
    ("GitHub Gist", "https://gist.github.com/{u}"),
    ("Replit", "https://replit.com/@{u}"),
    ("HackerOne", "https://hackerone.com/{u}"),
    ("Bugcrowd", "https://bugcrowd.com/{u}"),
]


def _probe(entry, username, timeout):
    name, template = entry
    url = template.format(u=username)
    status, _, final = fetch(url, timeout=timeout)
    exists = status == 200
    return name, url, status, exists


@module(
    path="auxiliary/osint/username",
    name="Username Enumeration",
    description="Check where a username is registered across public sites.",
    options=[
        Opt("USERNAME", "Username to enumerate", required=True),
        Opt("THREADS", "Concurrent probes", type="int", default="12"),
        Opt("TIMEOUT", "Per-request timeout in seconds", type="float", default="8"),
    ],
)
def run(opts):
    username = opts["USERNAME"]
    threads = max(1, opts["THREADS"])
    timeout = max(1.0, opts["TIMEOUT"])

    print(f"[*] checking username '{username}' across {len(SITES)} sites")
    found = []
    with ThreadPoolExecutor(max_workers=threads) as pool:
        futures = [pool.submit(_probe, site, username, timeout) for site in SITES]
        for future in futures:
            name, url, status, exists = future.result()
            if exists:
                found.append((name, url))
                print(f"[+] {name}: {url}")

    print(f"\n[*] checked {len(SITES)} sites, found {len(found)}")
    return 0
