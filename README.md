# termsploit-framework

A modular penetration-testing console for Termux. Clean, open source, scriptable.
Python core, Go-powered scanner and brute engine, Bash installer.

Docs: <https://anon4you.github.io/termsploit-framework/>

> Use only against systems you own or are authorized to test.

## Install

```bash
curl -sL https://github.com/Anon4You/termsploit-framework/raw/main/install.sh | bash
```

Or from a local checkout:

```bash
./install.sh
```

Requirements are handled by the installer: Python 3, Go, `qpdf`, `dig`, `whois`,
and the Python extras `phonenumbers`, `dnspython`, `pypdf` and `prompt_toolkit`.
Without Go, the scanner and hash cracker fall back to Python. Without `qpdf`, PDF
cracking uses `pypdf`. The installer provides the `tsfconsole` command.

## Launch

```bash
tsfconsole                 # interactive console
tsfconsole -q              # no banner
tsfconsole -m auxiliary/scan/port   # open a module on startup
tsfconsole -x "use auxiliary/scan/port; set RHOSTS example.com; set PORTS 1-200; run"
tsfconsole -r commands.txt # run a resource file
```

## Console

The console follows the familiar `show / use / set / run` flow.

```
Anon4You (tsf) > show modules
Anon4You (tsf) > use auxiliary/scan/port
Anon4You (scan/port) > show options
Anon4You (scan/port) > set RHOSTS 192.168.1.10
Anon4You (scan/port) > set PORTS 1-1024
Anon4You (scan/port) > run
Anon4You (scan/port) > back
Anon4You (tsf) > exit
```

| Command | What it does |
|---|---|
| `show modules` | List every module |
| `show <type>` | List modules of a type (`auxiliary`, `payload`) |
| `show options` | Options of the current module |
| `show missing` | Required options still unset |
| `use <module>` | Select a module (path, prefix or search index) |
| `info [module]` | Module details |
| `search <term>` | Search module names and descriptions |
| `set NAME value` | Set a module option |
| `setg NAME value` | Set a global option for every module |
| `unset NAME` / `unset all` | Clear a module option |
| `run` / `exploit` | Run the current module |
| `back` | Leave the module |
| `banner`, `clear`, `help`, `version`, `exit` | Console utilities |

Quoted values are supported: `set URL "https://example.com/a b"`.

A 3-second startup spinner runs while modules load, and a 3-second shutdown spinner
followed by a goodbye line runs on exit. The banner and `tsfconsole -v` show live
module and submodule counts.
History is saved to `~/.tsf_history` (override with `TSF_HISTORY`). Arrow keys
recall previous commands. With `prompt_toolkit` installed the console shows green
inline suggestions from history and a completion menu while typing; Tab completes
commands, module paths, option names and enum values. Without it, readline still
provides history and Tab completion.

The layout adapts to the terminal width: on narrow mobile screens tables collapse
to compact lists, long descriptions wrap, and banner art is picked or cropped to fit.

## Modules

### auxiliary/brute
- `auxiliary/brute/hash` — crack md5/sha1/sha2/blake2 hashes from a wordlist
- `auxiliary/brute/zip` — crack an encrypted ZIP
- `auxiliary/brute/pdf` — crack an encrypted PDF (qpdf backend, pypdf fallback)

### auxiliary/scan
- `auxiliary/scan/port` — TCP port scan (Go `tsfscan`, Python fallback)
- `auxiliary/scan/adminpanel` — find common admin panels
- `auxiliary/scan/vuln` — exposed files, reflected XSS, error-based SQLi

### auxiliary/osint
- `auxiliary/osint/username` — username presence across sites
- `auxiliary/osint/ipinfo` — IP geolocation and network info
- `auxiliary/osint/phone` — phone validation, carrier, region
- `auxiliary/osint/email` — email validation and MX lookup
- `auxiliary/osint/website` — DNS records and WHOIS
- `auxiliary/osint/dns` — DNS records and subdomain discovery

### auxiliary/dos
- `auxiliary/dos/udp`, `auxiliary/dos/http`, `auxiliary/dos/slowloris`, `auxiliary/dos/l7`

### auxiliary/gather
- `auxiliary/gather/phish` — clone a page and capture submitted form data
- `auxiliary/gather/urlmask` — shorten and mask a URL
- `auxiliary/gather/revshell` — generate reverse-shell one-liners

### auxiliary/crypto
- `auxiliary/crypto/aes` — AES-256-GCM file vault

### auxiliary/analyze
- `auxiliary/analyze/hashid` — identify a hash type
- `auxiliary/analyze/encode` — base64 / hex / URL encode and decode
- `auxiliary/analyze/headers` — HTTP security-header audit

### auxiliary/obfuscate
- `auxiliary/obfuscate/base` — base64/base32/base58/hex/XOR/reverse/compression and the tsf layer
- `auxiliary/obfuscate/script` — auto-detect Bash, Python, Ruby, Lua, JavaScript, PHP and PowerShell and wrap them in a compressed, key-masked numeric loader
  - recover with the same module: `set MODE deobfuscate`, `set FILE script_ob.py`, then `run`

## Build the Go tools

```bash
make build     # produces bin/tsfscan and bin/tsfbrute
make test      # smoke test, compile-check python, vet go
```

`bin/tsfscan` and `bin/tsfbrute` are picked up automatically when present.
The hash cracker uses every CPU core; the port scanner uses a worker pool.

## Layout

```
tsf/            Python package (console, module framework, modules)
  console.py    interactive console and command dispatch
  module.py     option/module model and registry
  modules/      every module, grouped by capability
cmd/            Go binaries (tsfscan, tsfbrute)
banners/        ASCII banners
docs/           GitHub Pages site
.github/        release workflow
install.sh      Termux installer
tsfconsole      launcher
```

## License

MIT. See [LICENSE](LICENSE).
