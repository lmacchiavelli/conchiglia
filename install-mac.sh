#!/bin/bash
# Installs Conchiglia.app on a Mac, from the latest release. No sudo needed.
#   ./install-mac.sh              download and install the latest release
#   ./install-mac.sh FILE.zip     install a zip you already have
set -euo pipefail

[ "$(uname -s)" = Darwin ] || { echo "This is for macOS. On Linux use ./install.sh"; exit 1; }
major=$(sw_vers -productVersion | cut -d. -f1)
[ "$major" -ge 12 ] || { echo "Conchiglia needs macOS 12 or later."; exit 1; }

apps="$HOME/Applications"
bin="$HOME/.local/bin"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# uname says x86_64 also in a terminal running under Rosetta.
machine=$(uname -m)
[ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = 1 ] && machine=arm64

if [ $# -ge 1 ]; then
    zip=$1
else
    name="Conchiglia-macos-$machine.zip"
    from="https://github.com/lmacchiavelli/conchiglia/releases/latest/download"
    zip="$work/$name"
    echo "Downloading $name…"
    curl -fL --progress-bar -o "$zip" "$from/$name"
    curl -fsSL -o "$zip.sha256" "$from/$name.sha256"
    (cd "$work" && shasum -a 256 -c "$name.sha256" >/dev/null) || { echo "The download is damaged."; exit 1; }
fi

if pgrep -f "$apps/Conchiglia.app/Contents/MacOS/Conchiglia" >/dev/null; then
    echo "Conchiglia is open: quit it first, then run this again."
    exit 1
fi
ditto -x -k "$zip" "$work/new"
mkdir -p "$apps" "$bin"
rm -rf "$apps/Conchiglia.app"
mv "$work/new/Conchiglia.app" "$apps/Conchiglia.app"

# The shell and the MCP server as commands, for other terminals and AI assistants.
for pair in "conchiglia --shell" "conchiglia-mcp --mcp"; do
    set -- $pair
    printf '#!/bin/sh\nexec "$HOME/Applications/Conchiglia.app/Contents/MacOS/Conchiglia" %s "$@"\n' "$2" > "$bin/$1"
    chmod 755 "$bin/$1"
done

echo "Installed: $apps/Conchiglia.app"
echo "and the commands conchiglia and conchiglia-mcp in $bin"
echo "Open it with:  open ~/Applications/Conchiglia.app"
