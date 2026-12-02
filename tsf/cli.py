import argparse
import sys

from . import ui
from .console import Console
from .modules import load_all


def build_parser():
    p = argparse.ArgumentParser(
        prog="tsfconsole",
        description="Termsploit Framework - modular pentest console for Termux.",
        add_help=False,
    )
    p.add_argument("-q", "--quiet", action="store_true", help="do not print the banner")
    p.add_argument("-x", "--execute", metavar="CMD", help="run console commands and exit")
    p.add_argument("-r", "--resource", metavar="FILE", help="run console commands from a file and exit")
    p.add_argument("-m", "--module", metavar="PATH", help="select a module on startup")
    p.add_argument("-v", "--version", action="store_true", help="print version and exit")
    p.add_argument("-h", "--help", action="store_true", help="show this help and exit")
    return p


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    args, extra = parser.parse_known_args(argv)

    if args.help:
        parser.print_help()
        print("\nExamples:")
        print("  tsfconsole")
        print("  tsfconsole -q -x \"use auxiliary/scan/port; set RHOSTS example.com; set PORTS 1-100; run\"")
        print("  tsfconsole -m auxiliary/osint/ipinfo")
        return 0

    if args.version:
        load_all()
        ui.version_info()
        return 0

    if sys.stdout.isatty():
        with ui.spinner("termsploit-framework starting", 3.0, "cyan"):
            load_all()
    else:
        load_all()
    console = Console(show_banner=not args.quiet)

    if args.module:
        console.handle(f"use {args.module}")
    if extra:
        console.handle(f"use {extra[0]}")

    if args.execute:
        console.run_script(args.execute)
        return 0

    if args.resource:
        try:
            script = open(args.resource, "r", errors="replace").read()
        except OSError as exc:
            ui.bad(f"cannot read resource file: {exc}")
            return 1
        console.run_script(script)
        return 0

    return console.start()


if __name__ == "__main__":
    raise SystemExit(main())
