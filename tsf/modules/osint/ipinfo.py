import sys

from ...module import Opt, module
from .common import fetch_json

FIELDS = "status,message,country,regionName,city,zip,lat,lon,timezone,isp,org,as,query"


@module(
    path="auxiliary/osint/ipinfo",
    name="IP Address Lookup",
    description="Resolve geolocation and network information for an IP address.",
    options=[
        Opt("IP", "IPv4/IPv6 address (blank = your public IP)", default=""),
    ],
)
def run(opts):
    target = opts.get("IP") or ""
    url = f"http://ip-api.com/json/{target}?fields={FIELDS}"
    data = fetch_json(url)
    if not data:
        sys.stderr.write("[-] lookup failed (offline or rate limited)\n")
        return 2
    if data.get("status") != "success":
        sys.stderr.write(f"[-] {data.get('message', 'lookup failed')}\n")
        return 2

    rows = [
        ["IP", data.get("query")],
        ["Country", data.get("country")],
        ["Region", data.get("regionName")],
        ["City", data.get("city")],
        ["ZIP", data.get("zip")],
        ["Coordinates", f"{data.get('lat')}, {data.get('lon')}"],
        ["Timezone", data.get("timezone")],
        ["ISP", data.get("isp")],
        ["Org", data.get("org")],
        ["ASN", data.get("as")],
    ]
    for key, value in rows:
        if value:
            print(f"  {key:<12} {value}")
    return 0
