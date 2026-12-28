#!/bin/sh
# Installs Conchiglia into your home directory. No sudo needed.
set -eu

if [ "$(uname -s)" = Darwin ]; then
    exec "$(dirname "$0")/install-mac.sh" "$@"
fi

here=$(cd "$(dirname "$0")" && pwd)
data="${XDG_DATA_HOME:-$HOME/.local/share}"
bin="$HOME/.local/bin"
apps="$data/applications"
icons="$data/icons/hicolor"
id="io.github.lmacchiavelli.Conchiglia"

mkdir -p "$bin" "$apps"
install -m 755 "$here/conchiglia.py" "$bin/conchiglia"
install -m 755 "$here/conchiglia_app.py" "$bin/conchiglia-app"
install -m 755 "$here/conchiglia_mcp.py" "$bin/conchiglia-mcp"
for size in 32 48 64 128 256 512; do
    mkdir -p "$icons/${size}x${size}/apps"
    install -m 644 "$here/icons/conchiglia-$size.png" "$icons/${size}x${size}/apps/$id.png"
done

# The icon of earlier versions.
rm -f "$icons/scalable/apps/conchiglia.svg"

# A menu entry from an earlier version used another name.
rm -f "$apps/it.local.Conchiglia.desktop"

cat > "$apps/$id.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Conchiglia
GenericName=Shell
Comment=A friendly shell in a window of its own
Comment[it]=La nostra shell, in una finestra tutta sua
Exec=$bin/conchiglia-app
Icon=$icons/512x512/apps/$id.png
Terminal=false
Categories=System;TerminalEmulator;
Keywords=shell;terminal;terminale;command;comandi;
StartupWMClass=$id
StartupNotify=true
DESKTOP

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$apps" >/dev/null 2>&1 || true
fi

echo "Installed: $bin/conchiglia (shell), $bin/conchiglia-app (window)"
echo "and $bin/conchiglia-mcp (lets an AI assistant use the window; see the README)."

case ":$PATH:" in
    *":$bin:"*) ;;
    *) echo "Note: $bin is not in your PATH. Add it to run 'conchiglia' from a terminal." ;;
esac

if ! python3 -c "import gi; gi.require_version('Gtk', '3.0'); gi.require_version('Vte', '2.91')" >/dev/null 2>&1; then
    echo "Note: the window needs GTK 3, VTE and PyGObject. On Debian or Ubuntu:"
    echo "  sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-vte-2.91"
fi
