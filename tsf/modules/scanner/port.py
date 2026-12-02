import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor

from ... import config
from ...module import Opt, module


def parse_ports(spec):
    ports = set()
    for chunk in str(spec).split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "-" in chunk:
            start, end = chunk.split("-", 1)
            ports.update(range(int(start), int(end) + 1))
        else:
            ports.add(int(chunk))
    return sorted(p for p in ports if 0 < p < 65536)


def _python_scan(host, ports, timeout, workers):
    def probe(port):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            if sock.connect_ex((host, port)) == 0:
                try:
                    service = socket.getservbyport(port)
                except OSError:
                    service = "unknown"
                return port, service
        except OSError:
            return None
        finally:
            sock.close()
        return None

    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for result in pool.map(probe, ports):
            if result:
                results.append(result)
    return sorted(results)


@module(
    path="auxiliary/scan/port",
    name="TCP Port Scanner",
    description="Scan TCP ports on a host using the bundled Go scanner or a Python fallback.",
    options=[
        Opt("RHOSTS", "Target host or IP", required=True),
        Opt("PORTS", "Ports (e.g. 1-1024 or 22,80,443)", default="1-1024"),
        Opt("THREADS", "Worker threads", type="int", default="200"),
        Opt("TIMEOUT", "Connect timeout in seconds", type="float", default="1"),
        Opt("JSON", "Emit JSON output", type="bool", default="false"),
    ],
)
def run(opts):
    host = opts["RHOSTS"]
    ports = opts["PORTS"]
    threads = max(1, opts["THREADS"])
    timeout = max(0.1, opts["TIMEOUT"])

    binary = config.binary("tsfscan")
    if binary:
        command = [
            binary,
            "-host", host,
            "-ports", str(ports),
            "-workers", str(threads),
            "-timeout", str(int(timeout * 1000)),
        ]
        if opts.get("JSON"):
            command.append("-json")
        return subprocess.call(command)

    print(f"[*] python fallback scanner -> {host}")
    try:
        wanted = parse_ports(ports)
    except ValueError:
        print("[-] invalid PORTS value")
        return 2
    results = _python_scan(host, wanted, timeout, threads)
    if not results:
        print("[-] no open ports found")
        return 0
    for port, service in results:
        print(f"[+] {port}/tcp open  {service}")
    print(f"\n[*] {len(results)} open ports")
    return 0
