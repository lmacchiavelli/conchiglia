#!/usr/bin/env python3
"""What Conchiglia needs to feel at home on macOS, and the entry point of Conchiglia.app.

    Conchiglia                 the window
    Conchiglia --shell [...]   the shell (what a new tab runs)
    Conchiglia --mcp           the MCP server
    Conchiglia --check         tries a secure connection, as the AI on the prompt does

Standard library only; the window (GTK) is imported only when it is needed.
"""

import ctypes
import os
import re
import subprocess
import sys

BUNDLE_ID = "io.github.lmacchiavelli.Conchiglia"
FROZEN = bool(getattr(sys, "frozen", False))
# Set by the app bundle for its own GTK: the programs run in the tabs must not see them.
PRIVATE_ENV = ("GI_TYPELIB_PATH", "GTK_DATA_PREFIX", "GTK_EXE_PREFIX", "GTK_PATH",
               "GTK_IM_MODULE_FILE", "GDK_PIXBUF_MODULE_FILE", "GDK_PIXBUF_MODULEDIR",
               "PANGO_LIBDIR", "PANGO_SYSCONFDIR", "FONTCONFIG_FILE", "FONTCONFIG_PATH",
               "GIO_MODULE_DIR", "GSETTINGS_SCHEMA_DIR", "XDG_DATA_DIRS")
EXTRA_PATH = ("/opt/homebrew/bin", "/opt/homebrew/sbin", "/usr/local/bin", "/usr/local/sbin",
              "~/.local/bin")


def output_of(command, timeout=3):
    try:
        return subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=timeout,
                              start_new_session=True).stdout
    except (OSError, subprocess.SubprocessError):
        return b""


def clean_env(env=None):
    """The environment without what belongs to the app bundle only."""
    env = dict(os.environ if env is None else env)
    if FROZEN:
        for name in PRIVATE_ENV:
            env.pop(name, None)
    return env


def outside(argv):
    """The command line that runs argv without the bundle's private variables."""
    if not FROZEN:
        return list(argv)
    drop = [part for name in PRIVATE_ENV if name in os.environ for part in ("-u", name)]
    return ["/usr/bin/env", *drop, *argv] if drop else list(argv)


def locale_name(languages, region="", exists=None):
    """The locale for the system language, picking one that macOS really has.

    Some pairs do not exist: Italian in San Marino, for one, has no it_SM.UTF-8.
    """
    exists = exists or (lambda name: os.path.isdir("/usr/share/locale/" + name))
    match = re.search(r"[A-Za-z]{2,3}(?:-[A-Za-z]{4})?(?:-[A-Z]{2})?", languages)
    parts = match.group(0).split("-") if match else ["en"]
    language = parts[0].lower()
    countries = [parts[-1] if len(parts) > 1 and len(parts[-1]) == 2 else "",
                 region, language.upper(), "US"]
    for country in countries:
        name = f"{language}_{country}.UTF-8"
        if country and exists(name):
            return name
    return "en_US.UTF-8"


def set_locale():
    """A program started from the Finder has no LANG: take it from the system settings."""
    if any(os.environ.get(name) for name in ("LC_ALL", "LC_CTYPE", "LANG")):
        return
    languages = output_of(["/usr/bin/defaults", "read", "-g", "AppleLanguages"]).decode("utf-8", "replace")
    system = output_of(["/usr/bin/defaults", "read", "-g", "AppleLocale"]).decode("utf-8", "replace")
    region = re.search(r"_([A-Z]{2})", system)
    os.environ["LANG"] = locale_name(languages, region.group(1) if region else "")


def merge_path(*paths):
    seen = []
    for path in paths:
        for folder in path.split(":"):
            if folder and folder not in seen:
                seen.append(folder)
    return ":".join(seen)


def login_env():
    """What the user's login shell exports (a program started from the Finder gets almost nothing)."""
    shell = os.environ.get("SHELL") or "/bin/zsh"
    if os.path.basename(shell) not in ("zsh", "bash", "sh"):
        return {}
    mark = b"__CONCHIGLIA_ENV__"
    data = output_of([shell, "-lic", f"printf {mark.decode()}; /usr/bin/env -0; printf {mark.decode()}"], 6)
    pieces = data.split(mark)
    if len(pieces) < 3:
        return {}
    found = {}
    for item in pieces[1].split(b"\0"):
        name, separator, value = item.partition(b"=")
        if separator and re.fullmatch(rb"[A-Za-z_][A-Za-z0-9_]*", name):
            found[name.decode()] = os.fsdecode(value)
    return found


def set_environment():
    """PATH and the rest, when the window was not started from a terminal."""
    if os.environ.get("TERM") or os.environ.get("CONCHIGLIA_ENV") == "keep":
        return
    skip = {"PWD", "OLDPWD", "SHLVL", "_", "TERM", *PRIVATE_ENV}
    found = login_env()
    for name, value in found.items():
        if name not in skip and name != "PATH":
            os.environ.setdefault(name, value)
    extra = [os.path.expanduser(folder) for folder in EXTRA_PATH]
    os.environ["PATH"] = merge_path(found.get("PATH", ""), os.environ.get("PATH", ""),
                                    ":".join(folder for folder in extra if os.path.isdir(folder)))


def process_directory(pid):
    """The current directory of a process: macOS has no /proc, it has proc_pidinfo."""
    try:
        library = ctypes.CDLL("/usr/lib/libproc.dylib")
        size = 2352                         # struct proc_vnodepathinfo
        data = ctypes.create_string_buffer(size)
        got = library.proc_pidinfo(int(pid), 9, ctypes.c_uint64(0), data, size)
    except (OSError, AttributeError, TypeError, ValueError):
        return None
    if got < size:
        return None
    path = data.raw[152:152 + 1024].split(b"\0", 1)[0]      # pvi_cdir.vip_path
    return os.fsdecode(path) or None


def shortcuts(text):
    """The same text with the keys of a Mac: Ctrl+Shift+T is ⌘T, Ctrl+S is ⌘S."""
    text = re.sub(r"Ctrl\+(?:Shift|Maiusc)\+(?=[CVTWN]\b)", "⌘", text)
    text = re.sub(r"Ctrl\+(?=(?:Enter|Invio|click|clic)\b)", "⌘+", text)
    return text.replace("Ctrl+", "⌘")


def open_with_system(path):
    """Opens a file, folder or address with the program macOS uses for it."""
    if path.startswith("-"):
        path = "./" + path
    try:
        return subprocess.run(["/usr/bin/open", path], env=clean_env(), stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def write_module_list(name, text):
    folder = os.path.expanduser("~/.cache/conchiglia")
    path = os.path.join(folder, name)
    try:
        os.makedirs(folder, mode=0o700, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    except OSError:
        return None
    return path


def set_modules():
    """GTK finds its modules from lists of full paths, which depend on where the app is now."""
    if not FROZEN:
        return
    # The one that understands Mac keyboards (accents, the Option key).
    module = os.path.join(sys._MEIPASS, "immodules", "im-quartz.so")
    if os.path.isfile(module):
        path = write_module_list("immodules.cache",
                                 f'"{module}"\n"quartz" "Mac OS X Quartz" "gtk30" "" "ja:ko:zh:*"\n\n')
        if path:
            os.environ["GTK_IM_MODULE_FILE"] = path
    # The ones that read images, icons included.
    folder = os.path.join(sys._MEIPASS, "lib", "gdk-pixbuf")
    try:
        with open(os.path.join(folder, "loaders.cache"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return
    text = re.sub(r'^"[^"\n]*/(libpixbufloader[^/"\n]+)"$',
                  lambda match: '"' + os.path.join(folder, "loaders", match.group(1)) + '"', text, flags=re.M)
    path = write_module_list("loaders.cache", text)
    if path:
        os.environ["GDK_PIXBUF_MODULE_FILE"] = path


def https_context():
    """The authorities to trust on secure connections: the ones macOS keeps in a file.

    The Python inside the app would look for them where it was built.
    """
    import ssl
    system = "/etc/ssl/cert.pem"
    context = ssl.create_default_context()
    if os.path.isfile(system):
        context.load_verify_locations(cafile=system)
    return context


def check():
    import urllib.error
    import urllib.request
    failed = 0
    for address in ("https://api.anthropic.com/v1/models", "https://api.openai.com/v1/models"):
        try:
            with urllib.request.urlopen(address, timeout=20, context=https_context()) as answer:
                result = f"ok ({answer.status})"
        except urllib.error.HTTPError as error:     # it answered: without a key it refuses, and that is fine
            result = f"ok ({error.code})"
        except OSError as error:
            result, failed = f"FAILED: {error}", 1
        print(address, result)
    return failed


def main():
    arguments = sys.argv[1:]
    if arguments[:1] == ["--shell"]:
        # The bundle sets its variables again each time it starts: out of the shell they go.
        for name in PRIVATE_ENV if FROZEN else ():
            os.environ.pop(name, None)
        import conchiglia
        return conchiglia.main(arguments[1:])
    if arguments[:1] == ["--mcp"]:
        import conchiglia_mcp
        return conchiglia_mcp.main()
    if arguments[:1] == ["--check"]:
        return check()
    set_locale()
    set_environment()
    set_modules()
    # Holding a key repeats it, as in every terminal, instead of offering accented letters.
    output_of(["/usr/bin/defaults", "write", BUNDLE_ID, "ApplePressAndHoldEnabled", "-bool", "false"])
    os.chdir(os.path.expanduser("~"))
    import conchiglia_app
    return conchiglia_app.main()


if __name__ == "__main__":
    sys.exit(main())
