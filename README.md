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
and the Python extras `phonenumbers`, `dnspython`, `pypdf`, `paramiko` and `prompt_toolkit`.
Without Go, the scanner and hash cracker fall back to Python. Without `qpdf`, PDF
cracking uses `pypdf`. SSH brute force uses `paramiko`. The installer provides the
`tsfconsole` command.

## Launch

```bash
tsfconsole                 # interactive console
tsfconsole -q              # no banner
tsfconsole -m module/scanner/port   # open a module on startup
tsfconsole -x "use module/scanner/port; set RHOSTS example.com; set PORTS 1-200; run"
tsfconsole -r commands.txt # run a resource file
```

## Console

The console follows the familiar `show / use / set / run` flow.

```
Anon4You (tsf) > show modules
Anon4You (tsf) > use module/scanner/port
Anon4You (scanner/port) > show options
Anon4You (scanner/port) > set RHOSTS 192.168.1.10
Anon4You (scanner/port) > set PORTS 1-1024
Anon4You (scanner/port) > run
Anon4You (scanner/port) > back
Anon4You (tsf) > exit
```

| Command | What it does |
|---|---|
| `show modules` | List every module |
| `show <type or group>` | List modules by type or group (`module`, `brute`, `scanner`) |
| `show options` | Options of the current module |
| `show missing` | Required options still unset |
| `use <module>` | Select a module (path, prefix or search index) |
| `info [module]` | Module details |
| `search <term>` | Search module names and descriptions |
| `set NAME value` | Set a module option |
| `setg NAME value` | Set a global option for every module |
| `unset NAME` / `unset all` | Clear a module option |
| `run` | Run the current module |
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

### module/brute
- `module/brute/hash` — crack md5/sha1/sha2/blake2 hashes from a wordlist
- `module/brute/zip` — crack an encrypted ZIP
- `module/brute/pdf` — crack an encrypted PDF (qpdf backend, pypdf fallback)
- `module/brute/ssh` — try SSH usernames and passwords with Paramiko
- `module/brute/ftp` — try FTP usernames and passwords
- `module/brute/http` — try HTTP Basic authentication
- `module/brute/dir` — discover web paths with status and extension filters

### module/scanner
- `module/scanner/port` — TCP port scan (Go `tsfscan`, Python fallback)
- `module/scanner/service` — TCP service fingerprinting with banners
- `module/scanner/adminpanel` — find common admin panels
- `module/scanner/vuln` — exposed files, reflected XSS, error-based SQLi

### module/osint
- `module/osint/username` — username presence across sites
- `module/osint/ipinfo` — IP geolocation and network info
- `module/osint/phone` — phone validation, carrier, region
- `module/osint/email` — email validation and MX lookup
- `module/osint/website` — DNS records and WHOIS
- `module/osint/dns` — DNS records and subdomain discovery

### module/ddos
- `module/ddos/udp`, `module/ddos/http`, `module/ddos/slowloris`, `module/ddos/l7`

### module/gather
- `module/gather/phish` — clone a page and capture submitted form data
- `module/gather/urlmask` — shorten and mask a URL
- `module/gather/revshell` — generate reverse-shell one-liners

### module/crypto
- `module/crypto/aes` — AES-256-GCM file vault

### module/analyze
- `module/analyze/hashid` — identify a hash type
- `module/analyze/headers` — HTTP security-header audit
- `module/analyze/jwt` — decode JWTs and verify HMAC signatures
- `module/analyze/cors` — check CORS origin reflection and credentials

### module/obfuscate
- `module/obfuscate/base` — base64/base32/base58/hex/URL/XOR/reverse/compression and the tsf layer
- `module/obfuscate/script` — auto-detect Bash, Python, Ruby, Lua, JavaScript, PHP and PowerShell and wrap them in a compressed, key-masked numeric loader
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
