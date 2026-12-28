#!/bin/bash
# Builds dist/Conchiglia.app and a zip of it, on a Mac with the Xcode command line tools.
# GTK, Python and the rest come ready-made from conda-forge, into build/; VTE, which it does not
# have, is compiled here. Everything goes into the app: whoever uses it needs nothing else.
set -euo pipefail

VTE=0.84.3
VTE_SHA256=eb3cfccf16d394956ab3f339115aa20b0c736ffbd279daf980a660deb70f985d

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
cd "$root"
case "$(uname -m)" in
    x86_64) platform=osx-64 ;;
    *) platform=osx-arm64 ;;
esac
rm -rf dist build/Conchiglia
mkdir -p build

# The tools and libraries, in a folder of their own.
export MAMBA_ROOT_PREFIX="$root/build/mamba"
env="$root/build/env"
if [ ! -x build/micromamba ]; then
    curl -fsSL --retry 5 --retry-all-errors -o build/micromamba \
        "https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-$platform"
    chmod +x build/micromamba
fi
SDKROOT=$(xcrun --show-sdk-path)
export MACOSX_DEPLOYMENT_TARGET=12.0
export SDKROOT CONDA_BUILD_SYSROOT="$SDKROOT"
[ -d "$env/conda-meta" ] || build/micromamba create -y -p "$env" -c conda-forge --override-channels \
    python=3.13 gtk3 pygobject pycairo adwaita-icon-theme hicolor-icon-theme gobject-introspection \
    pyinstaller cxx-compiler c-compiler meson ninja pkg-config gettext glib simdutf fast_float \
    gnutls icu lz4-c pcre2 fribidi pango atk-1.0 zlib expat fmt librsvg=2.58
# (librsvg reads the icons: PyInstaller does not see the way newer versions name that part.)
run() { build/micromamba run -p "$env" "$@"; }

if [ ! -f "$env/lib/girepository-1.0/Vte-2.91.typelib" ]; then
    for from in https://download.gnome.org https://ftp.acc.umu.se/pub/gnome https://download.gnome.org; do
        curl -fsSL --retry 5 --retry-all-errors --retry-delay 5 -o build/vte.tar.xz \
            "$from/sources/vte/${VTE%.*}/vte-$VTE.tar.xz" && break
    done
    echo "$VTE_SHA256  build/vte.tar.xz" | shasum -a 256 -c -
    rm -rf "build/vte-$VTE"
    tar -xf build/vte.tar.xz -C build
    # conda-forge describes fast_float (headers only) to CMake but not to pkg-config.
    [ -f "$env/lib/pkgconfig/fast_float.pc" ] || printf '%s\n' "Name: fast_float" "Description: fast_float" \
        "Version: 8.0.0" "Cflags: -I$env/include" > "$env/lib/pkgconfig/fast_float.pc"
    # The app carries its own libc++, so what the oldest macOS lacks is not a problem.
    run env CPPFLAGS="-D_LIBCPP_DISABLE_AVAILABILITY -isystem $env/include" \
        meson setup "build/vte-$VTE/_build" "build/vte-$VTE" --prefix="$env" --libdir=lib \
        --buildtype=release --wrap-mode=nofallback \
        -Dgir=true -Dgtk3=true -Dgtk4=false -Dgnutls=true -Dvapi=false -Dglade=false -Dapp=false -Dterminfo=false \
        -Ddocs=false -D_b_symbolic_functions=false \
        || { tail -60 "build/vte-$VTE/_build/meson-logs/meson-log.txt"; exit 1; }
    run meson compile -C "build/vte-$VTE/_build"
    run meson install -C "build/vte-$VTE/_build" --quiet
fi

set=build/Conchiglia.iconset
mkdir -p "$set"
for size in 16 32 128 256 512; do
    double=$((size * 2))
    sips -z $size $size icons/conchiglia-512.png --out "$set/icon_${size}x${size}.png" >/dev/null
    [ $double -gt 512 ] || sips -z $double $double icons/conchiglia-512.png \
        --out "$set/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns "$set" -o build/Conchiglia.icns

export CONCHIGLIA_ICON="$root/build/Conchiglia.icns"
run pyinstaller --noconfirm --log-level WARN "$here/Conchiglia.spec"

codesign --force --deep --sign - dist/Conchiglia.app
codesign --verify --deep --strict dist/Conchiglia.app
echo "Minimum macOS of the libraries inside:"
find dist/Conchiglia.app -name '*.dylib' -exec otool -l {} + 2>/dev/null \
    | awk '$1 == "minos" || ($1 == "version" && NF == 2) {print $2}' | sort | uniq -c
name="Conchiglia-macos-$(uname -m).zip"
(cd dist && ditto -c -k --keepParent Conchiglia.app "$name" && shasum -a 256 "$name" > "$name.sha256")
ls -lh "dist/$name"
