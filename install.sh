#!/data/data/com.termux/files/usr/bin/bash
# Termsploit Framework installer for Termux
set -euo pipefail

PREFIX="${PREFIX:-/data/data/com.termux/files/usr}"
REPO_URL="https://github.com/Anon4You/termsploit-framework.git"
CYAN='\033[36m'
GREEN='\033[32m'
YELLOW='\033[33m'
RESET='\033[0m'

say() { printf "${CYAN}[*]${RESET} %s\n" "$1"; }
ok()  { printf "${GREEN}[+]${RESET} %s\n" "$1"; }
warn(){ printf "${YELLOW}[!]${RESET} %s\n" "$1"; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
if [[ -f "$SCRIPT_DIR/tsf/__main__.py" ]]; then
    ROOT="$SCRIPT_DIR"
    say "installing from local checkout: $ROOT"
elif [[ -f "$SCRIPT_DIR/../tsf/__main__.py" ]]; then
    ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
    say "installing from local checkout: $ROOT"
else
    ROOT="$PREFIX/opt/termsploit"
    say "cloning into $ROOT"
    rm -rf "$ROOT"
    git clone --depth 1 "$REPO_URL" "$ROOT"
fi

say "installing system packages"
pkg update -y || true
pkg install -y python python-pip python-cryptography git curl dnsutils whois qpdf golang \
    || warn "some packages failed to install; continuing"

say "installing python extras"
pip install phonenumbers dnspython pypdf paramiko prompt_toolkit \
    || warn "some python extras failed; core still works"

if command -v go >/dev/null 2>&1; then
    say "building go tools"
    mkdir -p "$ROOT/bin"
    if ( cd "$ROOT" && go build -trimpath -ldflags "-s -w" -o bin/tsfscan ./cmd/tsfscan \
        && go build -trimpath -ldflags "-s -w" -o bin/tsfbrute ./cmd/tsfbrute ); then
        ok "built bin/tsfscan and bin/tsfbrute"
    else
        warn "go build failed; python fallbacks will be used"
    fi
else
    warn "go not installed; scanner and brute will use python fallbacks"
fi

mkdir -p "$PREFIX/bin"
if [ -f "$PREFIX/bin/tsf" ] && grep -q "python3 -m tsf" "$PREFIX/bin/tsf" 2>/dev/null; then
    rm -f "$PREFIX/bin/tsf"
fi
rm -f "$PREFIX/bin/tsfconsole"
cat > "$PREFIX/bin/tsfconsole" <<EOF
#!$PREFIX/bin/bash
export TSF_ROOT="$ROOT"
export PYTHONPATH="$ROOT\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m tsf "\$@"
EOF
chmod +x "$PREFIX/bin/tsfconsole"
chmod +x "$ROOT/tsfconsole"

ok "installed. launch with: tsfconsole"
