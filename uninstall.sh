#!/bin/sh
# Removes what install.sh installed. Your settings and history are kept.
set -eu

data="${XDG_DATA_HOME:-$HOME/.local/share}"
rm -f "$HOME/.local/bin/conchiglia" "$HOME/.local/bin/conchiglia-app" "$HOME/.local/bin/conchiglia-mcp"
rm -rf "$HOME/Applications/Conchiglia.app"
id="io.github.lmacchiavelli.Conchiglia"
for size in 32 48 64 128 256 512; do
    rm -f "$data/icons/hicolor/${size}x${size}/apps/$id.png"
done
rm -f "$data/icons/hicolor/scalable/apps/conchiglia.svg"
rm -f "$data/applications/io.github.lmacchiavelli.Conchiglia.desktop"
rm -f "$data/applications/it.local.Conchiglia.desktop"

echo "Conchiglia removed."
echo "Settings (~/.config/conchiglia) and history (~/.local/share/conchiglia) were left in place."
