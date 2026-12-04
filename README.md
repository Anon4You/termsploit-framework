# Termsploit Framework

**A modular security testing console built for Termux.**

Termsploit Framework brings reconnaissance, scanning, brute force, OSINT, and
payload tooling into a single terminal workflow. The core is pure Python, the Go
tools are optional accelerators, and every module follows the same
`show / use / set / run` interface.

<p align="center">
  <a href="https://github.com/Anon4You/termsploit-framework/releases">
    <img src="https://img.shields.io/github/v/tag/Anon4You/termsploit-framework?label=release&sort=semver" alt="Latest release">
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/github/license/Anon4You/termsploit-framework" alt="License">
  </a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/platform-Termux-000000?logo=android&logoColor=3DDC84" alt="Termux">
  <a href="https://anon4you.github.io/termsploit-framework/">
    <img src="https://img.shields.io/badge/docs-online-2ea44f" alt="Documentation">
  </a>
</p>

<p align="center">
  <img src="docs/assets/termsploit-console.jpg" alt="Termsploit console with module completion, grouped paths, and live module counts" width="760">
</p>

<p align="center">
  <sub>Interactive module selection with live counts, grouped paths, and completion.</sub>
</p>

> **Authorised testing only.** Use Termsploit against systems you own or have
> explicit permission to assess. You are responsible for how you use these tools.

## Contents

- [Why Termsploit](#why-termsploit)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Console workflow](#console-workflow)
- [Module catalog](#module-catalog)
- [Configuration](#configuration)
- [Build and test](#build-and-test)
- [Project layout](#project-layout)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [License](#license)

## Why Termsploit

- **One console, one workflow.** Every module uses the same option, validation,
  and execution model.
- **Termux-native.** No desktop environment, browser, or external service is
  required for the core console.
- **Fast where it matters.** Optional Go binaries accelerate port scanning and
  hash cracking, with Python fallbacks when Go is unavailable.
- **Built to extend.** Modules are small Python files registered with a decorator;
  documentation pages and CLI help follow the same structure.
- **Comfortable on mobile.** Tables collapse, descriptions wrap, banners fit the
  terminal, and history is preserved between sessions.

## Requirements

| Component | Required | Purpose |
|---|---|---|
| [Termux](https://termux.dev/) | Yes | Android terminal environment |
| Python 3.10+ | Yes | Console and module runtime |
| Go 1.21+ | Optional | `tsfscan` and `tsfbrute` binaries |
| `qpdf` | Optional | Faster encrypted-PDF checks |
| `dnsutils`, `whois` | Optional | DNS and domain reconnaissance |
| Python extras | Optional | Completion UI, phone, DNS, PDF, and SSH helpers |

The installer handles the system packages, Python extras, and optional Go build.
The core console has no mandatory third-party Python dependencies.

## Installation

Install from Termux:

```bash
curl -fsSL https://github.com/Anon4You/termsploit-framework/raw/main/install.sh | bash
```

Or install from a local checkout:

```bash
git clone https://github.com/Anon4You/termsploit-framework.git
cd termsploit-framework
./install.sh
```

The installer writes the `tsfconsole` launcher and builds the Go tools when Go is
available. To install as a Python package instead:

```bash
python3 -m pip install .
# with optional helpers
python3 -m pip install '.[full]'
```

Verify the installation:

```bash
tsfconsole -v
```

## Quick start

```bash
tsfconsole
```

```text
Anon4You (tsf) > show modules
Anon4You (tsf) > use module/scanner/port
Anon4You (scanner/port) > show options
Anon4You (scanner/port) > set RHOSTS 192.168.1.10
Anon4You (scanner/port) > set PORTS 1-1024
Anon4You (scanner/port) > run
Anon4You (scanner/port) > back
Anon4You (tsf) > exit
```

Non-interactive usage is supported for scripts and repeatable checks:

```bash
tsfconsole -q -x "use module/scanner/port; set RHOSTS example.com; set PORTS 1-200; run"
tsfconsole -m module/osint/ipinfo
tsfconsole -r commands.txt
```

## Console workflow

The console follows a familiar module workflow:

1. Select a module with `use`.
2. Inspect and edit its options with `show options` and `set`.
3. Run it with `run`.
4. Leave it with `back`, or keep chaining commands with `;`.

Command chaining works with or without spaces:

```text
Anon4You (tsf) > clear; banner
Anon4You (tsf) > clear;banner
Anon4You (tsf) > cd /sdcard; ls
```

### Command reference

| Command | Description |
|---|---|
| `show modules` | List every registered module |
| `show <type or group>` | List modules by group, such as `show scanner` |
| `show options` | Show the current module’s options |
| `show missing` | Show required options that are still unset |
| `use <module>` | Select a module by path, fragment, or search index |
| `info [module]` | Show module details and options |
| `search <term>` | Search module paths, names, and descriptions |
| `set NAME value` | Set a module option |
| `setg NAME value` | Set a global option for every module |
| `unset NAME` / `unset all` | Clear a module option |
| `run` | Run the current module |
| `back` | Leave the current module |
| `ls [directory]` | List directory contents |
| `cat <file>` | Print a file |
| `cd [directory]` | Change the working directory |
| `banner` | Print a random fitting banner |
| `clear` | Clear the screen and scrollback |
| `help` / `?` | Show the command list |
| `sessions` / `jobs` | Show sessions or jobs |
| `version` | Show version and live module counts |
| `exit` / `quit` | Leave the console |

Quoted option values are supported:

```bash
set URL "https://example.com/a b"
```

Tab completion covers commands, module paths, option names, and enum values.
History is stored in `~/.tsf_history`.

## Module catalog

**31 modules in 8 groups.** Run `show modules` in the console, or open the
[module reference](https://anon4you.github.io/termsploit-framework/modules.html)
for options and examples.

| Group | Focus | Modules |
|---|---|---|
| [Analyze](https://anon4you.github.io/termsploit-framework/modules-analyze.html) | Token, CORS, hash, and header inspection | `cors`, `hashid`, `headers`, `jwt` |
| [Brute](https://anon4you.github.io/termsploit-framework/modules-brute.html) | Credential and archive cracking | `dir`, `ftp`, `hash`, `http`, `pdf`, `ssh`, `zip` |
| [Crypto](https://anon4you.github.io/termsploit-framework/modules-crypto.html) | File encryption | `aes` |
| [DDoS](https://anon4you.github.io/termsploit-framework/modules-ddos.html) | Authorised stress testing | `http`, `l7`, `slowloris`, `udp` |
| [Gather](https://anon4you.github.io/termsploit-framework/modules-gather.html) | Payloads and capture pages | `phish`, `revshell`, `urlmask` |
| [Obfuscate](https://anon4you.github.io/termsploit-framework/modules-obfuscate.html) | Encoding and script wrappers | `base`, `script` |
| [OSINT](https://anon4you.github.io/termsploit-framework/modules-osint.html) | DNS, WHOIS, phone, email, IP, and username | `dns`, `email`, `ipinfo`, `phone`, `username`, `website` |
| [Scanner](https://anon4you.github.io/termsploit-framework/modules-scanner.html) | Ports, services, panels, and web checks | `adminpanel`, `port`, `service`, `vuln` |

All module paths use the form `module/<group>/<name>`, for example
`module/scanner/service` or `module/analyze/jwt`.

## Configuration

| Variable | Description |
|---|---|
| `TSF_ROOT` | Override the project root used for banners and Go binaries |
| `TSF_HISTORY` | Override the history file path |
| `TSF_NO_PT` | Disable `prompt_toolkit` and use readline instead |

The console adapts to narrow terminals by collapsing tables and wrapping long
descriptions. Startup and shutdown use short status spinners when attached to a
terminal.

## Build and test

```bash
make build   # build bin/tsfscan and bin/tsfbrute
make test    # compile Python, run smoke tests, vet Go
make fmt     # format the Go command tree
```

The Python fallbacks keep the scanner and hash cracker usable when the Go binaries
are absent. `make test` exercises module registration, command dispatch, local
HTTP/TCP services, and the obfuscation round-trips.

## Project layout

```text
tsf/                 Python package
  console.py         interactive console and command dispatch
  module.py          module model, options, and registry
  modules/           modules grouped by capability
cmd/                 Go tools for scanning and hash cracking
banners/             terminal banner art
docs/                GitHub Pages documentation and assets
tests/               smoke and integration checks
install.sh           Termux installer
tsfconsole           local launcher
```

## Documentation

Full usage, module options, and development notes:

- [Documentation](https://anon4you.github.io/termsploit-framework/)
- [Installation](https://anon4you.github.io/termsploit-framework/installation.html)
- [Console guide](https://anon4you.github.io/termsploit-framework/console.html)
- [Module reference](https://anon4you.github.io/termsploit-framework/modules.html)
- [Development](https://anon4you.github.io/termsploit-framework/development.html)

## Contributing

1. Keep modules focused and use the existing `Opt` and `@module` patterns.
2. Add the module to its group’s `__init__.py` and documentation page.
3. Run `make test` and check the console at a narrow terminal width.
4. Open a pull request with a short description and test notes.

Bug reports and feature requests are welcome in the
[issue tracker](https://github.com/Anon4You/termsploit-framework/issues).

## License

MIT. See [LICENSE](LICENSE).
