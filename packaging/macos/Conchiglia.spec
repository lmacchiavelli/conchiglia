# PyInstaller recipe for Conchiglia.app. Use build.sh, which calls it.
import os
import re

root = os.path.abspath(os.path.join(SPECPATH, "..", ".."))
with open(os.path.join(root, "conchiglia.py"), encoding="utf-8") as f:
    version = re.search(r'^VERSION = "([^"]+)"', f.read(), re.M).group(1)

analysis = Analysis(
    [os.path.join(root, "conchiglia_mac.py")],
    pathex=[root],
    datas=[(os.path.join(root, "LICENSE"), ".")],
    hiddenimports=["conchiglia", "conchiglia_app", "conchiglia_mcp", "gi", "gi.repository.Vte",
                   "gi.repository.Gtk", "gi.repository.Gdk", "gi.repository.GdkPixbuf",
                   "gi.repository.Pango", "gi.repository.Gio", "gi.repository.GLib"],
    hookspath=[os.path.join(SPECPATH, "hooks")],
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
        "LSMinimumSystemVersion": os.environ["CONCHIGLIA_MACOS"],
        "NSHighResolutionCapable": True,
        "NSHumanReadableCopyright": "MIT License",
    },
)
