import base64
import sys
import time
import urllib.error
import urllib.request

from ...module import Opt, module
from .common import load_users, read_lines


def _attempt(url, user, password, timeout):
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    request = urllib.request.Request(url, headers={"Authorization": f"Basic {token}"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (OSError, ValueError):
        return None


@module(
    path="module/brute/http",
    name="HTTP Basic Password Cracker",
    description="Try HTTP Basic authentication usernames and passwords from wordlists.",
    options=[
        Opt("URL", "Protected URL", required=True),
        Opt("USERNAME", "Single username; omit when using USERLIST", default=""),
        Opt("USERLIST", "File of usernames", type="path"),
        Opt("WORDLIST", "Password wordlist", required=True, type="path"),
        Opt("TIMEOUT", "Request timeout in seconds", type="float", default="5"),
    ],
)
def run(opts):
    try:
        users = load_users(opts.get("USERNAME"), opts.get("USERLIST"))
        passwords = list(read_lines(opts["WORDLIST"]))
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"[-] {exc}\n")
        return 2
    if not passwords:
        sys.stderr.write("[-] wordlist is empty\n")
        return 2

    print(f"[*] target   : {opts['URL']}")
    print(f"[*] users    : {len(users)}")
    print(f"[*] passwords: {len(passwords)}")
    count = 0
    start = time.time()
    for user in users:
        for password in passwords:
            count += 1
            status = _attempt(opts["URL"], user, password, opts["TIMEOUT"])
            if status is not None and 200 <= status < 400:
                print(f"[+] login after {count} tries: {user}:{password} ({status})")
                return 0
            if count % 100 == 0:
                rate = count / max(time.time() - start, 1e-6)
                sys.stderr.write(f"\r[*] {count} tried ({rate:,.0f}/s)")
                sys.stderr.flush()
    print(f"\n[-] no match after {count} tries")
    return 1
