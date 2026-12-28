# PyInstaller recipe for Conchiglia.app. Use build.sh, which calls it.
import os
import re
import sys

root = os.path.abspath(os.path.join(SPECPATH, "..", ".."))
with open(os.path.join(root, "conchiglia.py"), encoding="utf-8") as f:
    version = re.search(r'^VERSION = "([^"]+)"', f.read(), re.M).group(1)

# Where PyInstaller has to look for the GTK libraries.
libraries = os.path.join(sys.prefix, "lib")
os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = libraries + ":/usr/local/lib:/usr/lib"

# PyInstaller has no recipe for VTE: collect its description and its library here.
from PyInstaller.utils.hooks.gi import GiModuleInfo  # noqa: E402

vte = GiModuleInfo("Vte", "2.91")
_, vte_datas, _ = vte.collect_typelib_data()

analysis = Analysis(
    [os.path.join(root, "conchiglia_mac.py")],
    pathex=[root],
    binaries=[(os.path.join(libraries, "libvte-2.91.0.dylib"), "."),
              (os.path.join(libraries, "gtk-3.0", "3.0.0", "immodules", "im-quartz.so"), "immodules")],
    datas=[(os.path.join(root, "LICENSE"), "."), *vte_datas],
    hiddenimports=["conchiglia", "conchiglia_app", "conchiglia_mcp", "gi",
                   "gi.repository.Gtk", "gi.repository.Gdk", "gi.repository.GdkPixbuf",
                   "gi.repository.Pango", "gi.repository.Gio", "gi.repository.GLib"],
    hooksconfig={"gi": {"icons": ["Adwaita", "hicolor"], "themes": ["Adwaita", "Default", "Mac"],
                        "languages": ["it"],
                        "module-versions": {"Gtk": "3.0", "Gdk": "3.0", "Vte": "2.91"}}},
    excludes=["tkinter"],
)
pyz = PYZ(analysis.pure)
exe = EXE(pyz, analysis.scripts, [], exclude_binaries=True, name="Conchiglia", console=False)
files = COLLECT(exe, analysis.binaries, analysis.datas, name="Conchiglia")
app = BUNDLE(
    files, name="Conchiglia.app", icon=os.environ["CONCHIGLIA_ICON"],
    bundle_identifier="io.github.lmacchiavelli.Conchiglia", version=version,
    info_plist={
        "CFBundleDisplayName": "Conchiglia",
        "CFBundleLocalizations": ["en", "it"],
        "LSApplicationCategoryType": "public.app-category.developer-tools",
        "LSMinimumSystemVersion": "12.0",
        "NSHighResolutionCapable": True,
        "NSHumanReadableCopyright": "MIT License",
    },
)
