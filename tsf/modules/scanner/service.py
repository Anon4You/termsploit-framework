import socket
import sys
from concurrent.futures import ThreadPoolExecutor

from ...module import Opt, module
from .port import parse_ports

HTTP_PORTS = {80, 8000, 8008, 8080, 8081, 8888}
SERVICES = {
    21: "ftp",
    22: "ssh",
    23: "telnet",
    25: "smtp",
    53: "dns",
    80: "http",
    110: "pop3",
    143: "imap",
    443: "https",
    445: "smb",
    3306: "mysql",
    3389: "rdp",
    5432: "postgresql",
    6379: "redis",
    8080: "http-proxy",
}


def _service(port):
    try:
        return socket.getservbyport(port)
    except OSError:
        return SERVICES.get(port, "unknown")


def _banner(host, port, timeout):
    sock = socket.create_connection((host, port), timeout=timeout)
    try:
        sock.settimeout(timeout)
        if port in HTTP_PORTS:
            sock.sendall(f"HEAD / HTTP/1.0\r\nHost: {host}\r\n\r\n".encode())
        data = sock.recv(512)
    except OSError:
        data = b""
    finally:
        sock.close()
    if not data:
        return ""
    return data.decode("utf-8", "replace").splitlines()[0].strip()


def _probe(host, port, timeout, grab):
    try:
        banner = _banner(host, port, timeout) if grab else ""
    except OSError:
        return None
    return port, _service(port), banner


@module(
    path="module/scanner/service",
    name="Service Fingerprint",
    description="Connect to TCP ports and identify services with optional banner grabbing.",
    options=[
        Opt("RHOSTS", "Target host or IP", required=True),
        Opt("PORTS", "Ports (e.g. 22,80,443 or 1-1024)", default="21,22,25,53,80,110,143,443,445,3306,3389,5432,6379,8080"),
        Opt("BANNER", "Grab service banners", type="bool", default="true"),
        Opt("THREADS", "Worker threads", type="int", default="50"),
        Opt("TIMEOUT", "Connect and read timeout in seconds", type="float", default="2"),
    ],
)
def run(opts):
    try:
        ports = parse_ports(opts["PORTS"])
    except ValueError:
        sys.stderr.write("[-] invalid PORTS value\n")
        return 2
    if not ports:
        sys.stderr.write("[-] no ports to scan\n")
        return 2

    host = opts["RHOSTS"]
    threads = max(1, opts["THREADS"])
    timeout = max(0.2, opts["TIMEOUT"])
    print(f"[*] probing {len(ports)} ports on {host} with {threads} threads")

    results = []
    with ThreadPoolExecutor(max_workers=threads) as pool:
        for result in pool.map(lambda port: _probe(host, port, timeout, opts["BANNER"]), ports):
            if result:
                results.append(result)

    for port, service, banner in sorted(results):
        suffix = f"  {banner}" if banner else ""
        print(f"[+] {port}/tcp open  {service}{suffix}")
    print(f"\n[*] {len(results)} open ports")
    return 0
