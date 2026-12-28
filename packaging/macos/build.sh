#!/bin/bash
# Builds dist/Conchiglia.app and a zip of it, on a Mac with Homebrew.
# Everything the program needs goes into the app: whoever uses it needs neither Homebrew nor Python.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
cd "$root"

brew install --quiet gtk+3 vte3 pygobject3 adwaita-icon-theme python@3.14
python="$(brew --prefix python@3.14)/bin/python3.14"
rm -rf build dist
mkdir -p build
"$python" -m venv --system-site-packages build/venv
build/venv/bin/pip install --quiet "pyinstaller>=6.16"

set=build/Conchiglia.iconset
mkdir -p "$set"
for size in 16 32 128 256 512; do
    double=$((size * 2))
    sips -z $size $size icons/conchiglia-512.png --out "$set/icon_${size}x${size}.png" >/dev/null
    [ $double -gt 512 ] || sips -z $double $double icons/conchiglia-512.png --out "$set/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns "$set" -o build/Conchiglia.icns

export CONCHIGLIA_ICON="$root/build/Conchiglia.icns"
CONCHIGLIA_MACOS="$(sw_vers -productVersion | cut -d. -f1).0"
export CONCHIGLIA_MACOS
build/venv/bin/pyinstaller --noconfirm --log-level WARN "$here/Conchiglia.spec"

codesign --force --deep --sign - dist/Conchiglia.app
codesign --verify --deep --strict dist/Conchiglia.app
name="Conchiglia-macos-$(uname -m).zip"
(cd dist && ditto -c -k --keepParent Conchiglia.app "$name" && shasum -a 256 "$name" > "$name.sha256")
ls -lh "dist/$name"
