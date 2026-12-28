#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Conchiglia: una piccola shell interattiva, curata nell'aspetto.

Usa solo la libreria standard di Python 3 (Linux / macOS).

    python3 conchiglia.py              avvia la shell
    python3 conchiglia.py -c 'comando' esegue un comando ed esce
    python3 conchiglia.py file         esegue un file di comandi
"""

import codecs
import collections
import errno
import glob
import os
import re
import select
import signal
import sys
import termios
import time
import unicodedata

NAME = "conchiglia"
VERSION = "0.4"


# --------------------------------------------------------------------------
# Language: English, or Italian when the system language is Italian.
# Set CONCHIGLIA_LANG=en (or it) to choose by hand.
# --------------------------------------------------------------------------


def detect_language():
    for name in ("CONCHIGLIA_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(name)
        if value:
            return re.split(r"[_.@-]", value, maxsplit=1)[0].lower()
    return "en"


LANG = detect_language()

# English text -> Italian text. A missing entry simply stays in English.
IT = {
    'the command continues':
        'il comando continua',
    'end of line':
        'fine riga',
    'missing ))':
        'manca ))',
    'missing closing )':
        'manca la parentesi )',
    'missing closing }':
        'manca la parentesi }',
    'missing closing "':
        'mancano le virgolette "',
    "missing closing '":
        "manca l'apice '",
    'line ends with \\':
        'riga interrotta da \\',
    'unexpected `{}`':
        'non mi aspettavo `{}`',
    'missing file name after {}':
        'manca il file dopo {}',
    '… and {} more':
        '… e altri {}',
    '(command chain)':
        '(catena di comandi)',
    'stopped':
        'sospeso',
    'done':
        'finito',
    'running':
        'in corso',
    '{} is an alias for: {}':
        '{} è un alias di: {}',
    '{} is a {} builtin':
        '{} è un comando interno di {}',
    '{} is {}':
        '{} è {}',
    'type: {}: not found':
        'type: {}: non trovato',
    'command':
        'comando',
    '--option':
        '--opzione',
    'text':
        'testo',
    'suggestion':
        'suggerimento',
    'theme: {}: no such theme (choose from: {})':
        'tema: {}: non esiste (scegli tra: {})',
    'edit: which file?':
        'edit: quale file?',
    'edit: no editor found':
        'edit: nessun editor trovato',
    'invalid expression: {}':
        'espressione non valida: {}',
    'incomplete command: {}':
        'comando incompleto: {}',
    'syntax error: {}':
        'errore di sintassi: {}',
    '{}: ambiguous redirect':
        '{}: redirezione ambigua',
    'command not found: {}':
        'comando non trovato: {}',
    'terminated by {}':
        'terminato da {}',
    'cd: too many arguments':
        'cd: troppi argomenti',
    'cd: no previous directory':
        'cd: nessuna cartella precedente',
    'exit: a number is required':
        'exit: serve un numero',
    'export: invalid name: {}':
        'export: nome non valido: {}',
    'alias: {}: not found':
        'alias: {}: non esiste',
    'unalias: {}: not found':
        'unalias: {}: non esiste',
    'history: a number is required':
        'history: serve un numero',
    '{}: only available in the interactive shell':
        '{}: disponibile solo nella shell interattiva',
    '{}: no jobs':
        '{}: nessun job',
    '{}: {}: no such job':
        '{}: {}: job inesistente',
    'source: a file name is required':
        'source: serve il nome di un file',
    '-c: a command is required':
        '-c: serve un comando',
    'type {}help{} to see what it can do':
        'scrivi {}aiuto{} per vedere cosa sa fare',
}


def tr(text):
    """The message in the user's language."""
    return IT.get(text, text) if LANG == "it" else text

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
UNDERLINE = "\x1b[4m"

# --------------------------------------------------------------------------
# Temi
# --------------------------------------------------------------------------

THEMES = {
    "mare": dict(
        path=(110, 180, 255), git=(190, 140, 255), ok=(90, 220, 170),
        err=(255, 107, 107), cmd=(90, 220, 170), str=(240, 200, 120),
        var=(255, 150, 200), op=(130, 170, 255), opt=(150, 210, 230),
        ghost=(105, 114, 132), dim=(130, 140, 160), time=(240, 200, 120),
        grad=((80, 200, 255), (160, 120, 255)),
    ),
    "tramonto": dict(
        path=(255, 170, 100), git=(255, 120, 170), ok=(255, 200, 90),
        err=(255, 90, 90), cmd=(255, 190, 110), str=(190, 220, 140),
        var=(200, 150, 255), op=(255, 130, 130), opt=(255, 215, 170),
        ghost=(125, 110, 110), dim=(150, 135, 135), time=(255, 220, 130),
        grad=((255, 185, 80), (255, 90, 150)),
    ),
    "bosco": dict(
        path=(150, 210, 120), git=(220, 190, 110), ok=(130, 220, 130),
        err=(240, 110, 100), cmd=(130, 220, 130), str=(230, 200, 130),
        var=(140, 210, 200), op=(120, 190, 160), opt=(190, 220, 170),
        ghost=(105, 120, 105), dim=(130, 145, 130), time=(230, 200, 130),
        grad=((130, 225, 140), (60, 170, 175)),
    ),
}
DEFAULT_THEME = "mare"


def _ansi(rgb, truecolor):
    r, g, b = rgb
    if truecolor:
        return f"\x1b[38;2;{r};{g};{b}m"

    def q(v):
        return 0 if v < 48 else 1 if v < 115 else (v - 35) // 40

    return f"\x1b[38;5;{16 + 36 * q(r) + 6 * q(g) + q(b)}m"


class Style:
    """Le sequenze di colore del tema in uso."""

    def __init__(self, name):
        term = os.environ.get("TERM", "")
        self.truecolor = (
            os.environ.get("COLORTERM", "") in ("truecolor", "24bit")
            or "direct" in term
            or "kitty" in term
        )
        self.use(name)

    def use(self, name):
        self.name = name
        c = THEMES[name]

        def f(key):
            return _ansi(c[key], self.truecolor)

        self.path = f("path")
        self.path_b = BOLD + f("path")
        self.git = f("git")
        self.ok = BOLD + f("ok")
        self.err = f("err")
        self.err_b = BOLD + f("err")
        self.cmd = BOLD + f("cmd")
        self.bad = f("err")
        self.str = f("str")
        self.var = f("var")
        self.op = f("op")
        self.opt = f("opt")
        self.ghost = f("ghost")
        self.dim = f("dim")
        self.time = f("time")
        self.comment = "\x1b[3m" + f("ghost")
        self.grad = c["grad"]

    def gradient(self, text):
        a, b = self.grad
        n = max(1, len(text) - 1)
        out = []
        for i, ch in enumerate(text):
            rgb = tuple(round(a[k] + (b[k] - a[k]) * i / n) for k in range(3))
            out.append(_ansi(rgb, self.truecolor) + ch)
        return BOLD + "".join(out) + RESET


# --------------------------------------------------------------------------
# Analisi del testo: parole, operatori, comandi
# --------------------------------------------------------------------------


class Incomplete(Exception):
    """Il comando non è finito (apice aperto, `|` in fondo, ...)."""


class ShellSyntaxError(Exception):
    pass


class ExitShell(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


CTRL_OPS = {"|", "&&", "||", ";", "&"}
REDIR_OPS = {">", ">>", "<", "2>", "2>>", "&>", "&>>"}
DUP_OPS = {"2>&1", ">&2", "1>&2"}
# Dal più lungo al più corto: vince la prima corrispondenza.
OPS = ["2>&1", "1>&2", "&>>", ">&2", "2>>", "&>", "2>", ">>", "&&", "||",
       "|", ";", "&", ">", "<"]
SYM_OPS = [o for o in OPS if not o[0].isdigit()]
NUM_OPS = [o for o in OPS if o[0].isdigit()]

NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
ASSIGN_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)=")
GLOB_RE = re.compile(r"[*?\[]")
TILDE_RE = re.compile(r"~([A-Za-z0-9_.-]*)(?=/|$)")


class Tok:
    """Una parola, un operatore o un commento, con la posizione nel testo.

    Per le parole: `parts` serve a espanderle, `segs` a colorarle.
      parts: ("lit", testo) | ("q", testo) | ("var", nome, tra_apici)
             | ("sub", comando, tra_apici) | ("arith", espressione, tra_apici)
      segs:  ("str" | "var", inizio, fine)
    """

    __slots__ = ("kind", "text", "start", "end", "parts", "segs", "nl")

    def __init__(self, kind, text, start, end, nl=False):
        self.kind = kind
        self.text = text
        self.start = start
        self.end = end
        self.parts = []
        self.segs = []
        self.nl = nl


def _find_close(text, i):
    """Indice della `)` che chiude un `$(` aperto prima di i, o -1."""
    depth = 1
    n = len(text)
    while i < n:
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == "'":
            j = text.find("'", i + 1)
            if j < 0:
                return -1
            i = j + 1
            continue
        if c == '"':
            i += 1
            while i < n and text[i] != '"':
                i += 2 if text[i] == "\\" else 1
            i += 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _parse_dollar(text, i, tolerant):
    """Legge `$NOME`, `${NOME}`, `$(comando)` a partire da text[i] == '$'."""
    n = len(text)
    if i + 1 >= n:
        return None
    c = text[i + 1]
    if text.startswith("((", i + 1):
        j = _find_close(text, i + 2)
        if j < 0:
            if not tolerant:
                raise Incomplete(tr("missing ))"))
            return ("arith", text[i + 3:]), n
        if text[j - 1] == ")":
            return ("arith", text[i + 3:j - 1]), j + 1
    if c == "(":
        j = _find_close(text, i + 2)
        if j < 0:
            if not tolerant:
                raise Incomplete(tr("missing closing )"))
            return ("sub", text[i + 2:]), n
        return ("sub", text[i + 2:j]), j + 1
    if c == "{":
        j = text.find("}", i + 2)
        if j < 0:
            if not tolerant:
                raise Incomplete(tr("missing closing }"))
            return ("var", text[i + 2:]), n
        return ("var", text[i + 2:j]), j + 1
    if c in "?$@*#" or c.isdigit():
        return ("var", c), i + 2
    m = NAME_RE.match(text, i + 1)
    if m:
        return ("var", m.group()), m.end()
    return None


def tokenize(text, tolerant=False):
    """Divide il testo in parole e operatori.

    Con tolerant=True non solleva errori sugli apici aperti e conserva i
    commenti: serve per colorare e completare mentre si scrive.
    """
    toks = []
    n = len(text)
    i = 0
    cur = None

    def flush():
        nonlocal cur
        if cur is not None:
            cur.end = i
            cur.text = text[cur.start:i]
            toks.append(cur)
            cur = None

    def word():
        nonlocal cur
        if cur is None:
            cur = Tok("word", "", i, i)
        return cur

    def add(s, quoted):
        w = word()
        kind = "q" if quoted else "lit"
        if w.parts and w.parts[-1][0] == kind:
            w.parts[-1] = (kind, w.parts[-1][1] + s)
        else:
            w.parts.append((kind, s))

    while i < n:
        c = text[i]
        if c in " \t":
            flush()
            i += 1
            continue
        if c == "\n":
            flush()
            toks.append(Tok("op", ";", i, i + 1, nl=True))
            i += 1
            continue
        if c == "#" and cur is None:
            j = text.find("\n", i)
            j = n if j < 0 else j
            if tolerant:
                toks.append(Tok("comment", text[i:j], i, j))
            i = j
            continue
        op = None
        if c in "|&;<>":
            op = next(o for o in SYM_OPS if text.startswith(o, i))
        elif c in "12" and cur is None:
            op = next((o for o in NUM_OPS if text.startswith(o, i)), None)
        if op:
            flush()
            toks.append(Tok("op", op, i, i + len(op)))
            i += len(op)
            continue
        if c == "'":
            w = word()
            j = text.find("'", i + 1)
            if j < 0:
                if not tolerant:
                    raise Incomplete(tr("missing closing '"))
                val, end = text[i + 1:], n
            else:
                val, end = text[i + 1:j], j + 1
            add(val, True)
            w.segs.append(("str", i, end))
            i = end
            continue
        if c == '"':
            w = word()
            add("", True)
            seg = i
            i += 1
            closed = False
            while i < n:
                c = text[i]
                if c == '"':
                    i += 1
                    closed = True
                    break
                if c == "\\" and i + 1 < n and text[i + 1] in '"\\$`\n':
                    if text[i + 1] != "\n":
                        add(text[i + 1], True)
                    i += 2
                    continue
                if c == "$":
                    r = _parse_dollar(text, i, tolerant)
                    if r:
                        part, j = r
                        if seg < i:
                            w.segs.append(("str", seg, i))
                        w.segs.append(("var", i, j))
                        seg = j
                        w.parts.append(part + (True,))
                        i = j
                        continue
                add(c, True)
                i += 1
            if seg < i:
                w.segs.append(("str", seg, i))
            if not closed and not tolerant:
                raise Incomplete(tr('missing closing "'))
            continue
        if c == "\\":
            if i + 1 >= n:
                if not tolerant:
                    raise Incomplete(tr("line ends with \\"))
                word()
                i += 1
                continue
            if text[i + 1] == "\n":
                i += 2
                continue
            add(text[i + 1], True)
            i += 2
            continue
        if c == "$":
            r = _parse_dollar(text, i, tolerant)
            if r:
                part, j = r
                w = word()
                w.segs.append(("var", i, j))
                w.parts.append(part + (False,))
                i = j
                continue
        add(c, False)
        i += 1
    flush()
    return toks


def is_assign(tok):
    p = tok.parts
    return bool(p) and p[0][0] == "lit" and ASSIGN_RE.match(p[0][1]) is not None


def static_value(tok):
    """Il valore di una parola senza variabili, o None se ne contiene."""
    out = []
    for p in tok.parts:
        if p[0] not in ("lit", "q"):
            return None
        out.append(p[1])
    return "".join(out)


def expand_aliases(toks, aliases):
    out = []
    queue = [(t, frozenset()) for t in reversed(toks)]
    cmdpos = True
    after_redir = False
    while queue:
        t, seen = queue.pop()
        if t.kind == "op":
            if t.text in CTRL_OPS:
                cmdpos = True
            after_redir = t.text in REDIR_OPS
            out.append(t)
            continue
        if after_redir:
            after_redir = False
            out.append(t)
            continue
        if cmdpos and not is_assign(t):
            name = t.text
            if (name in aliases and name not in seen
                    and t.parts == [("lit", name)]):
                for s in reversed(tokenize(aliases[name])):
                    queue.append((s, seen | {name}))
                continue
            cmdpos = False
        out.append(t)
    return out


def split_statements(toks):
    """Divide i token a ogni `;`, `&` o a capo, tenendo unite le righe che
    continuano dopo `|`, `&&` o `||`."""
    out, cur = [], []
    continues = False
    for t in toks:
        cur.append(t)
        if t.kind != "op":
            continues = False
        elif t.text in ("|", "&&", "||"):
            continues = True
        elif t.text in (";", "&"):
            if t.nl and continues:
                continue
            continues = False
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


class Cmd:
    __slots__ = ("words", "assigns", "redirs")

    def __init__(self):
        self.words = []
        self.assigns = []
        self.redirs = []

    def empty(self):
        return not (self.words or self.assigns or self.redirs)


def parse(toks):
    """Restituisce una lista di (catena, in_background).

    catena = [(None, pipeline), ("&&" | "||", pipeline), ...]
    pipeline = [Cmd, Cmd, ...]
    """
    entries = []
    n = len(toks)
    i = 0

    def is_op(k, *texts):
        return k < n and toks[k].kind == "op" and toks[k].text in texts

    def skip_newlines():
        nonlocal i
        while i < n and toks[i].kind == "op" and toks[i].nl:
            i += 1
        if i >= n:
            raise Incomplete(tr("the command continues"))

    def command():
        nonlocal i
        cmd = Cmd()
        while i < n:
            t = toks[i]
            if t.kind == "op":
                if t.text in CTRL_OPS:
                    break
                if t.text in DUP_OPS:
                    cmd.redirs.append((t.text, None))
                    i += 1
                    continue
                if i + 1 >= n or toks[i + 1].kind != "word":
                    raise ShellSyntaxError(tr("missing file name after {}").format(t.text))
                cmd.redirs.append((t.text, toks[i + 1]))
                i += 2
                continue
            if not cmd.words and is_assign(t):
                cmd.assigns.append(t)
            else:
                cmd.words.append(t)
            i += 1
        if cmd.empty():
            what = toks[i].text if i < n else tr("end of line")
            raise ShellSyntaxError(tr("unexpected `{}`").format(what))
        return cmd

    def pipeline():
        nonlocal i
        cmds = [command()]
        while is_op(i, "|"):
            i += 1
            skip_newlines()
            cmds.append(command())
        return cmds

    while i < n:
        if is_op(i, ";"):
            i += 1
            continue
        chain = [(None, pipeline())]
        while is_op(i, "&&", "||"):
            op = toks[i].text
            i += 1
            skip_newlines()
            chain.append((op, pipeline()))
        background = False
        if is_op(i, "&"):
            background = True
            i += 1
        elif is_op(i, ";"):
            i += 1
        elif i < n:
            raise ShellSyntaxError(tr("unexpected `{}`").format(toks[i].text))
        entries.append((chain, background))
    return entries


# --------------------------------------------------------------------------
# Utilità
# --------------------------------------------------------------------------

_ESCAPE_CHARS = set(" \t'\"\\$&|;<>()*?[]`!")


def escape(s, keep_tilde=False):
    """Protegge con `\\` i caratteri che la shell interpreterebbe."""
    out = []
    for k, ch in enumerate(s):
        if ch in _ESCAPE_CHARS:
            out.append("\\")
        elif k == 0 and (ch == "#" or (ch == "~" and not keep_tilde)):
            out.append("\\")
        out.append(ch)
    return "".join(out)


def char_width(ch):
    if ch < " " or ch == "\x7f":
        return 0
    if ch < "\x7f":
        return 1
    if unicodedata.combining(ch) or unicodedata.category(ch) in ("Cf", "Mn", "Me"):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def text_width(s):
    return sum(char_width(ch) for ch in s)


def term_cols(fd=1):
    try:
        return max(20, os.get_terminal_size(fd).columns)
    except OSError:
        return 80


def git_branch(path):
    """Nome del ramo git della cartella, letto dai file (senza lanciare git)."""
    while True:
        dot = os.path.join(path, ".git")
        try:
            if os.path.isfile(dot):
                with open(dot, encoding="utf-8", errors="replace") as f:
                    line = f.readline().strip()
                if line.startswith("gitdir:"):
                    dot = os.path.join(path, line[7:].strip())
            if os.path.isdir(dot):
                with open(os.path.join(dot, "HEAD"), encoding="utf-8",
                          errors="replace") as f:
                    head = f.readline().strip()
                if head.startswith("ref:"):
                    return head.rsplit("refs/heads/", 1)[-1]
                return head[:7]
        except OSError:
            return None
        parent = os.path.dirname(path)
        if parent == path:
            return None
        path = parent


def shorten_path(show, max_width):
    """Se il percorso è troppo largo riduce le cartelle iniziali a una lettera."""
    parts = show.split("/")
    for k in range(len(parts) - 1):
        if text_width("/".join(parts)) <= max_width:
            break
        keep = 2 if parts[k].startswith(".") else 1
        parts[k] = parts[k][:keep]
    return "/".join(parts)


def format_duration(sec):
    if sec < 60:
        return f"{sec:.1f}s"
    m, s = divmod(int(sec), 60)
    if m < 60:
        return f"{m}m{s:02d}s"
    h, m = divmod(m, 60)
    return f"{h}h{m:02d}m"


def exit_code(st):
    if os.WIFSIGNALED(st):
        return 128 + os.WTERMSIG(st)
    return os.WEXITSTATUS(st)


def data_dir():
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, NAME)


def config_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, NAME)


# --------------------------------------------------------------------------
# Cronologia
# --------------------------------------------------------------------------


class History:
    def __init__(self, path, limit=5000):
        self.path = path
        self.items = []
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.rstrip("\n")
                    if line:
                        self.items.append(self._decode(line))
        except OSError:
            pass
        if len(self.items) > limit:
            self.items = self.items[-limit:]
            self._write("w", self.items)

    @staticmethod
    def _encode(text):
        return text.replace("\\", "\\\\").replace("\n", "\\n")

    @staticmethod
    def _decode(line):
        return re.sub(r"\\(.)", lambda m: "\n" if m.group(1) == "n" else m.group(1),
                      line)

    def _write(self, mode, items):
        if not self.path:
            return
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            flags = os.O_WRONLY | os.O_CREAT
            flags |= os.O_TRUNC if mode == "w" else os.O_APPEND
            fd = os.open(self.path, flags, 0o600)
            try:
                data = "".join(self._encode(t) + "\n" for t in items)
                os.write(fd, data.encode("utf-8", "replace"))
            finally:
                os.close(fd)
        except OSError:
            pass

    def add(self, text):
        if text.startswith(" ") or (self.items and self.items[-1] == text):
            return
        self.items.append(text)
        self._write("a", [text])

    def clear(self):
        self.items = []
        self._write("w", [])

    def suggest(self, prefix):
        """Il resto del comando più recente che comincia con `prefix`."""
        for item in reversed(self.items):
            if len(item) > len(prefix) and item.startswith(prefix):
                return item[len(prefix):].split("\n", 1)[0]
        return ""


# --------------------------------------------------------------------------
# Editor della riga di comando
# --------------------------------------------------------------------------

CSI_KEYS = {
    "A": "up", "B": "down", "C": "right", "D": "left", "H": "home", "F": "end",
    "1~": "home", "4~": "end", "7~": "home", "8~": "end", "3~": "delete",
    "1;5C": "word-right", "1;5D": "word-left", "1;3C": "word-right",
    "1;3D": "word-left", "3;5~": "kill-word-right", "200~": "paste",
    # Due tasti che esistono solo nella finestra di Conchiglia, per l'AI sul prompt.
    "990~": "ai-enter", "991~": "ai-mark",
}

# Gli editor che lavorano dentro il terminale; gli altri aprono una finestra loro.
TERMINAL_EDITORS = frozenset("nano pico micro vi vim nvim hx helix kak joe ne mcedit".split())

# Parole che si trovano in una frase e quasi mai tra gli argomenti di un comando.
SENTENCE_WORDS = frozenset(
    "the a an all my this that these those in on of to for with from into and or how what "
    "which where is are every "
    "il lo la i gli le un una uno di da del della dei delle nel nella nei sul sulla sui per "
    "con che tutti tutte tutto più e o come dove quale quali mio mia miei mie questo questa "
    "der die das ein eine und mit für le les des dans pour avec "
    "el los las con para".split())
SS3_KEYS = {"A": "up", "B": "down", "C": "right", "D": "left", "H": "home",
            "F": "end"}


class Editor:
    """Legge una riga con colori, suggerimenti e completamento."""

    def __init__(self, shell, fd=0):
        self.sh = shell
        self.fd = fd
        self.decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self.pending = collections.deque()
        self.killed = ""
        self.buf = []
        self.pos = 0
        self.cur_row = 0
        self.ghost = ""
        self.hist_idx = None
        self.hist_prefix = ""
        self.hist_saved = ""
        self.from_ai = False       # la riga l'ha proposta l'AI: Invio la esegue

    # --- tasti ---

    def _next(self, timeout=None):
        while not self.pending:
            if timeout is not None:
                ready, _, _ = select.select([self.fd], [], [], timeout)
                if not ready:
                    return None
            data = os.read(self.fd, 4096)
            if not data:
                raise EOFError
            self.pending.extend(self.decoder.decode(data))
        return self.pending.popleft()

    def _key(self):
        c = self._next()
        if c != "\x1b":
            return c
        c = self._next(0.03)
        if c is None:
            return "esc"
        if c == "[":
            seq = ""
            while True:
                ch = self._next(0.03)
                if ch is None:
                    break
                seq += ch
                if "@" <= ch <= "~":
                    break
            return CSI_KEYS.get(seq, "csi")
        if c == "O":
            return SS3_KEYS.get(self._next(0.03) or "", "csi")
        return "alt-" + c

    def _read_paste(self):
        text = ""
        while not text.endswith("\x1b[201~"):
            ch = self._next(1.0)
            if ch is None:
                break
            text += ch
        text = text.replace("\x1b[201~", "")
        text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")
        text = "".join(ch for ch in text if ch == "\n" or ch >= " ")
        return text.rstrip("\n")

    # --- disegno ---

    def _write(self, s):
        sys.stdout.write(s)
        sys.stdout.flush()

    def refresh(self, final=False):
        sh = self.sh
        st = sh.style
        cols = term_cols(self.fd)
        text = "".join(self.buf)
        styles = sh.highlight(text)
        ghost = ""
        if (not final and text and self.pos == len(self.buf)
                and self.hist_idx is None and "\n" not in text):
            ghost = sh.history.suggest(text)
        self.ghost = ghost
        mark = st.err_b if sh.status else st.ok
        out = ["\x1b[?25l"]
        if self.cur_row:
            out.append(f"\x1b[{self.cur_row}A")
        out.append(f"\r\x1b[J{mark}❯{RESET} ")
        indent = 2
        row, col = 0, indent
        seq = self.buf + list(ghost)
        nbuf = len(self.buf)
        target = len(seq) if final else self.pos
        cursor = (0, indent)
        last = ""
        for i in range(len(seq) + 1):
            if i == target:
                cursor = (row + 1, 0) if col >= cols else (row, col)
            if i == len(seq):
                break
            ch = seq[i]
            sty = styles[i] if i < nbuf else st.ghost
            if ch == "\n":
                out.append(f"{RESET}\r\n{st.dim}·{RESET} ")
                last = ""
                row += 1
                col = indent
                continue
            if sty != last:
                out.append(RESET + sty)
                last = sty
            w = char_width(ch)
            if col + w > cols:
                row += 1
                col = 0
            out.append(ch)
            col += w
        out.append(RESET)
        if final:
            out.append("\r\n\x1b[?25h")
            self.cur_row = 0
            self._write("".join(out))
            return
        if col >= cols:
            # Il cursore è "in sospeso" a fine riga: lo porto a capo davvero.
            out.append(" \r")
            row += 1
            col = 0
        up = row - cursor[0]
        if up:
            out.append(f"\x1b[{up}A")
        out.append("\r")
        if cursor[1]:
            out.append(f"\x1b[{cursor[1]}C")
        out.append("\x1b[?25h")
        self.cur_row = cursor[0]
        self._write("".join(out))

    def _show_list(self, items):
        """Stampa le possibilità in colonne sotto la riga, poi la ridisegna."""
        self.refresh(final=True)
        cols = term_cols(self.fd)
        limit = 120
        shown = items[:limit]
        width = max(text_width(plain) for plain, _ in shown) + 2
        ncols = max(1, cols // width)
        nrows = -(-len(shown) // ncols)
        lines = []
        for r in range(nrows):
            cells = []
            for c in range(ncols):
                k = c * nrows + r
                if k < len(shown):
                    plain, colored = shown[k]
                    cells.append(colored + " " * (width - text_width(plain)))
            lines.append("".join(cells).rstrip())
        if len(items) > limit:
            lines.append(self.sh.style.dim
                         + tr("… and {} more").format(len(items) - limit) + RESET)
        self._write("\r\n".join(lines) + "\r\n")
        self.cur_row = 0

    # --- modifica ---

    def _insert(self, s):
        self.buf[self.pos:self.pos] = list(s)
        self.pos += len(s)

    def _word_left(self):
        i = self.pos
        while i > 0 and self.buf[i - 1].isspace():
            i -= 1
        while i > 0 and not self.buf[i - 1].isspace():
            i -= 1
        return i

    def _word_right(self):
        i, n = self.pos, len(self.buf)
        while i < n and self.buf[i].isspace():
            i += 1
        while i < n and not self.buf[i].isspace():
            i += 1
        return i

    def _history(self, step):
        items = self.sh.history.items
        text = "".join(self.buf)
        if self.hist_idx is None:
            if step > 0:
                return
            self.hist_prefix = text
            self.hist_saved = text
            idx = len(items)
        else:
            idx = self.hist_idx
        while True:
            idx += step
            if idx < 0:
                return
            if idx >= len(items):
                self.hist_idx = None
                self.buf = list(self.hist_saved)
                self.pos = len(self.buf)
                return
            if items[idx].startswith(self.hist_prefix) and items[idx] != text:
                break
        self.hist_idx = idx
        self.buf = list(items[idx])
        self.pos = len(self.buf)

    def _complete(self):
        sh = self.sh
        st = sh.style
        before = "".join(self.buf[:self.pos])
        toks = tokenize(before, tolerant=True)
        cur = None
        if toks and toks[-1].kind == "word" and toks[-1].end == len(before):
            cur = toks.pop()
        elif toks and toks[-1].kind == "comment":
            return
        cmdpos, cmdname, after_redir = True, None, False
        for t in toks:
            if t.kind == "op":
                if t.text in CTRL_OPS:
                    cmdpos, cmdname = True, None
                after_redir = t.text in REDIR_OPS
            elif t.kind == "word":
                if after_redir:
                    after_redir = False
                elif cmdpos and not is_assign(t):
                    cmdpos, cmdname = False, static_value(t)
        start = cur.start if cur else self.pos
        raw = cur.text if cur else ""

        # $VARIABILE
        m = re.fullmatch(r"\$\{?([A-Za-z0-9_]*)", raw)
        if m:
            names = sorted(k for k in os.environ if k.startswith(m.group(1)))
            self._apply(start, m.group(1), names, lambda s: "$" + s,
                        [(n, st.var + n + RESET) for n in names], " ")
            return

        typed = ""
        if cur:
            for p in cur.parts:
                if p[0] in ("lit", "q"):
                    typed += p[1]
                elif p[0] == "var":
                    typed += sh.getvar(p[1])
        keep_tilde = bool(cur and cur.parts and cur.parts[0][0] == "lit"
                          and cur.parts[0][1].startswith("~"))

        if cmdpos and not after_redir and "/" not in typed and not keep_tilde:
            names = sorted(n for n in sh.command_names() if n.startswith(typed))
            self._apply(start, typed, names, escape,
                        [(n, st.cmd + n + RESET) for n in names], " ")
            return

        head, sep, base = typed.rpartition("/")
        dir_typed = head + sep
        dir_real = os.path.expanduser(dir_typed) if keep_tilde else dir_typed
        try:
            entries = os.listdir(dir_real or ".")
        except OSError:
            return
        only_dirs = cmdname == "cd" and not after_redir

        def pick(test):
            found = []
            for name in entries:
                if not test(name) or (name.startswith(".") and not base.startswith(".")):
                    continue
                is_dir = os.path.isdir(os.path.join(dir_real, name))
                if only_dirs and not is_dir:
                    continue
                found.append(name + "/" if is_dir else name)
            return sorted(found)

        names = pick(lambda s: s.startswith(base))
        if not names and base:
            names = pick(lambda s: s.lower().startswith(base.lower()))
        prefix = escape(dir_typed, keep_tilde)
        shown = [(n, (st.path_b + n + RESET) if n.endswith("/") else n)
                 for n in names]
        self._apply(start, base, names, lambda s: prefix + escape(s), shown, " ")

    def _apply(self, start, base, names, render, shown, suffix):
        if not names:
            return
        if len(names) == 1:
            new = render(names[0])
            if not names[0].endswith("/"):
                new += suffix
        else:
            common = os.path.commonprefix(names)
            if len(common) <= len(base):
                self._show_list(shown)
                return
            new = render(common)
        self.buf[start:self.pos] = list(new)
        self.pos = start + len(new)

    # --- ciclo principale ---

    def read(self):
        """Restituisce la riga scritta, None dopo Ctrl-C; EOFError su Ctrl-D."""
        self.buf = []
        self.pos = 0
        self.cur_row = 0
        self.hist_idx = None
        self.from_ai = False
        old = termios.tcgetattr(self.fd)
        new = termios.tcgetattr(self.fd)
        new[0] &= ~(termios.IXON | termios.ICRNL | termios.INLCR | termios.IGNCR
                    | termios.ISTRIP)
        new[3] &= ~(termios.ICANON | termios.ECHO | termios.ISIG | termios.IEXTEN)
        new[6][termios.VMIN] = 1
        new[6][termios.VTIME] = 0
        # Su macOS aspettare che l'output sia letto (TCSADRAIN) può non finire mai.
        when = termios.TCSANOW if sys.platform == "darwin" else termios.TCSADRAIN
        termios.tcsetattr(self.fd, when, new)
        self._write("\x1b[?2004h")
        try:
            return self._loop()
        finally:
            self._write("\x1b[?2004l\x1b[?25h")
            termios.tcsetattr(self.fd, when, old)

    def _loop(self):
        sh = self.sh
        self.refresh()
        while True:
            key = self._key()
            buf = self.buf
            n = len(buf)
            if key not in ("up", "down", "\x10", "\x0e"):
                self.hist_idx = None

            if key == "ai-mark":      # la finestra ha appena scritto qui il comando dell'AI
                self.from_ai = bool(buf)
                continue
            if key == "ai-enter":     # Invio con l'AI accesa: è un comando o una richiesta a parole?
                text = "".join(buf)
                if text.strip() and not self.from_ai and not sh.looks_like_command(text):
                    sh._notify("ai", line=text[:2000])
                    continue
                key = "\r"

            if key in ("\r", "\n"):
                text = "".join(buf)
                try:
                    parse(tokenize(text))
                except Incomplete:
                    self._insert("\n")
                    self.refresh()
                    continue
                except ShellSyntaxError:
                    pass
                self.refresh(final=True)
                return text
            if key == "\x03":  # Ctrl-C
                self.refresh(final=True)
                return None
            if key == "\x04":  # Ctrl-D
                if not buf:
                    self._write("\r\n")
                    raise EOFError
                del buf[self.pos:self.pos + 1]
            elif key in ("\x7f", "\x08"):
                if self.pos > 0:
                    del buf[self.pos - 1]
                    self.pos -= 1
            elif key == "delete":
                del buf[self.pos:self.pos + 1]
            elif key == "\t":
                self._complete()
            elif key in ("left", "\x02"):
                self.pos = max(0, self.pos - 1)
            elif key in ("right", "\x06"):
                if self.pos < n:
                    self.pos += 1
                elif self.ghost:
                    self._insert(self.ghost)
            elif key in ("home", "\x01"):
                self.pos = 0
            elif key in ("end", "\x05"):
                if self.pos < n:
                    self.pos = n
                elif self.ghost:
                    self._insert(self.ghost)
            elif key in ("word-left", "alt-b"):
                self.pos = self._word_left()
            elif key in ("word-right", "alt-f"):
                if self.pos < n:
                    self.pos = self._word_right()
                elif self.ghost:
                    self._insert(re.match(r"\s*\S*", self.ghost).group())
            elif key in ("up", "\x10"):
                self._history(-1)
            elif key in ("down", "\x0e"):
                self._history(1)
            elif key in ("\x17", "alt-\x7f"):  # Ctrl-W
                i = self._word_left()
                self.killed = "".join(buf[i:self.pos])
                del buf[i:self.pos]
                self.pos = i
            elif key in ("alt-d", "kill-word-right"):
                i = self._word_right()
                self.killed = "".join(buf[self.pos:i])
                del buf[self.pos:i]
            elif key == "\x15":  # Ctrl-U
                self.killed = "".join(buf[:self.pos])
                del buf[:self.pos]
                self.pos = 0
            elif key == "\x0b":  # Ctrl-K
                self.killed = "".join(buf[self.pos:])
                del buf[self.pos:]
            elif key == "\x19":  # Ctrl-Y
                self._insert(self.killed)
            elif key == "\x0c":  # Ctrl-L
                self._write("\x1b[H\x1b[2J" + sh.header() + "\r\n")
                self.cur_row = 0
            elif key == "paste":
                self._insert(self._read_paste())
            elif len(key) == 1 and key >= " ":
                self._insert(key)
            else:
                continue
            if not self.buf:
                self.from_ai = False
            self.refresh()


# --------------------------------------------------------------------------
# La shell
# --------------------------------------------------------------------------


class Job:
    def __init__(self, pgid, pids, text):
        self.id = 0
        self.pgid = pgid
        self.pids = list(pids)
        self.last = pids[-1]
        self.text = text
        self.stopped = False


HELP = """\
{title}  version {version}

{h}Keys{r}
  Tab              complete commands, files, directories and $VARIABLES
  →  or End        accept the grey suggestion (Ctrl-→ one word only)
  ↑ ↓              history; if you already typed something, search for it
  Ctrl-A  Ctrl-E   start and end of line
  Ctrl-W  Ctrl-U   delete the word, or everything before the cursor
  Ctrl-K  Ctrl-Y   cut to the end of the line, paste what was cut
  Ctrl-L           clear the screen
  Ctrl-C           cancel the line       Ctrl-D   quit
  Ctrl-Z           suspend the running program (then fg or bg)

{h}Syntax{r}
  cmd | cmd        pipe                  cmd > file   >> file   < file   2> file
  a && b   a || b  on success / on failure            cmd &   in background
  $NAME  ${{NAME}}   variables             $(cmd)       output of a command
  $((2 + 3 * 4))   integer arithmetic
  NAME=value       set a variable        *.txt  **/*.py  ~   wildcards
  'text'  "text $NAME"                   # comment
  A directory name on its own enters it.

{h}Builtins{r}
  cd [dir | -]           alias [name=value]      unalias name
  export NAME=value      unset NAME              type name
  history [n | -c]       jobs   fg [n]   bg [n]  source file
  theme [name]           help                    exit [code]
  edit file              open a file in your editor (chosen in the window's settings)

{h}Files{r}
  {rc}
      commands run at every start (aliases, variables, theme)
  {hist}
      history
"""

HELP_IT = """\
{title}  versione {version}

{h}Tasti{r}
  Tab              completa comandi, file, cartelle e $VARIABILI
  →  oppure Fine   accetta il suggerimento grigio (Ctrl-→ una parola sola)
  ↑ ↓              cronologia; se hai già scritto qualcosa cerca quello
  Ctrl-A  Ctrl-E   inizio e fine riga
  Ctrl-W  Ctrl-U   cancella la parola o tutto quello che precede
  Ctrl-K  Ctrl-Y   taglia fino in fondo, incolla il taglio
  Ctrl-L           pulisce lo schermo
  Ctrl-C           annulla la riga       Ctrl-D   esce
  Ctrl-Z           sospende il programma in corso (poi fg o bg)

{h}Sintassi{r}
  cmd | cmd        pipe                  cmd > file   >> file   < file   2> file
  a && b   a || b  se riesce / se fallisce            cmd &   in background
  $NOME  ${{NOME}}   variabili             $(cmd)       risultato di un comando
  $((2 + 3 * 4))   calcoli con numeri interi
  NOME=valore      imposta una variabile  *.txt  **/*.py  ~   caratteri jolly
  'testo'  "testo $NOME"                 # commento
  Il nome di una cartella, da solo, ci entra.

{h}Comandi interni{r}
  cd [cartella | -]      alias [nome=valore]     unalias nome
  export NOME=valore     unset NOME              type nome
  history [n | -c]       jobs   fg [n]   bg [n]  source file
  tema [nome]            aiuto                   exit [codice]
  edit file              apre un file nel tuo editor (si sceglie nelle impostazioni della finestra)

{h}File{r}
  {rc}
      comandi eseguiti a ogni avvio (alias, variabili, tema)
  {hist}
      cronologia
"""


class Shell:
    def __init__(self):
        self.status = 0
        self.args = []
        self.jobs = []
        self.interactive = False
        self.job_control = False
        self.tty = 0
        self.pgid = os.getpgrp()
        self.tmodes = None
        self.last_duration = 0.0
        self.path_cache = {}
        self._commands = None
        self.aliases = {
            "ls": "ls --color=auto",
            "ll": "ls -lh",
            "la": "ls -A",
            "grep": "grep --color=auto",
            "..": "cd ..",
        }
        theme = DEFAULT_THEME
        try:
            with open(os.path.join(config_dir(), "tema"), encoding="utf-8") as f:
                saved = f.read().strip()
            if saved in THEMES:
                theme = saved
        except OSError:
            pass
        self.style = Style(theme)
        self.history = History("")
        self.editor = None
        self.builtins = {
            "cd": self.b_cd, "exit": self.b_exit, "export": self.b_export,
            "unset": self.b_unset, "alias": self.b_alias,
            "unalias": self.b_unalias, "history": self.b_history,
            "jobs": self.b_jobs, "fg": self.b_fg, "bg": self.b_bg,
            "source": self.b_source, ".": self.b_source, "type": self.b_type,
            "tema": self.b_theme, "theme": self.b_theme,
            "edit": self.b_edit, "modifica": self.b_edit,
            "aiuto": self.b_help, "help": self.b_help,
        }

    # --- messaggi ---

    def err(self, msg):
        sys.stdout.flush()
        if sys.stderr.isatty():
            sys.stderr.write(f"{self.style.err}{NAME}: {msg}{RESET}\n")
        else:
            sys.stderr.write(f"{NAME}: {msg}\n")
        sys.stderr.flush()

    @staticmethod
    def _oserror(e):
        where = f"{e.filename}: " if e.filename else ""
        return f"{where}{e.strerror or e}"

    # --- variabili ed espansioni ---

    def getvar(self, name):
        if name == "?":
            return str(self.status)
        if name == "$":
            return str(os.getpid())
        if name == "#":
            return str(len(self.args))
        if name == "*":
            return " ".join(self.args)
        if name.isdigit():
            k = int(name)
            if k == 0:
                return NAME
            return self.args[k - 1] if k <= len(self.args) else ""
        return os.environ.get(name, "")

    def arith(self, expr):
        """Calcola `$(( ... ))`: numeri interi, variabili e operatori."""
        expr = re.sub(r"\$?\{?([A-Za-z_][A-Za-z0-9_]*)\}?",
                      lambda m: self.getvar(m.group(1)) or "0", expr)
        try:
            if not re.fullmatch(r"[0-9+\-*/%()<>=!&|^~ \t]*", expr):
                raise ValueError(expr)
            expr = re.sub(r"(?<!/)/(?!/)", "//", expr)
            return str(int(eval(expr, {"__builtins__": {}}, {})))
        except Exception:
            self.err(tr("invalid expression: {}").format(expr.strip()))
            return "0"

    @staticmethod
    def _tilde(s):
        m = TILDE_RE.match(s)
        if not m:
            return "", s
        home = os.path.expanduser("~" + m.group(1))
        if home.startswith("~"):
            return "", s
        return home, s[m.end():]

    def expand_word(self, tok):
        """Espande una parola in zero, uno o più argomenti."""
        fields = []   # [(pezzi, aveva_apici)]; pezzi = [(testo, jolly_attivi)]
        cur = []
        quoted = False

        def cut():
            nonlocal cur, quoted
            fields.append((cur, quoted))
            cur = []
            quoted = False

        for idx, p in enumerate(tok.parts):
            kind = p[0]
            if kind == "lit":
                s = p[1]
                if idx == 0 and s.startswith("~"):
                    home, s = self._tilde(s)
                    if home:
                        cur.append((home, False))
                cur.append((s, True))
            elif kind == "q":
                cur.append((p[1], False))
                quoted = True
            elif kind == "var":
                if p[1] == "@":
                    for k, a in enumerate(self.args):
                        if k:
                            cut()
                        cur.append((a, False))
                        quoted = True
                else:
                    cur.append((self.getvar(p[1]), False))
                    quoted = quoted or p[2]
            elif kind == "arith":
                cur.append((self.arith(p[1]), False))
            else:  # sub
                out = self.capture(p[1])
                if p[2]:
                    cur.append((out, False))
                    quoted = True
                else:
                    for k, piece in enumerate(out.split()):
                        if k:
                            cut()
                        cur.append((piece, False))
        cut()
        result = []
        for pieces, was_quoted in fields:
            text = "".join(s for s, _ in pieces)
            if not text and not was_quoted:
                continue
            if any(g and GLOB_RE.search(s) for s, g in pieces):
                pattern = "".join(s if g else glob.escape(s) for s, g in pieces)
                try:
                    found = sorted(glob.glob(pattern, recursive=True))
                except (OSError, re.error):
                    found = []
                if found:
                    result.extend(found)
                    continue
            result.append(text)
        return result

    def expand_assign(self, tok):
        m = ASSIGN_RE.match(tok.parts[0][1])
        value = Tok("word", "", 0, 0)
        rest = tok.parts[0][1][m.end():]
        value.parts = ([("lit", rest)] if rest else []) + list(tok.parts[1:])
        return m.group(1), " ".join(self.expand_word(value))

    def capture(self, text):
        """Esegue `text` in un processo figlio e ne restituisce l'output."""
        sys.stdout.flush()
        sys.stderr.flush()
        r, w = os.pipe()
        pid = os.fork()
        if pid == 0:
            code = 1
            try:
                os.close(r)
                os.dup2(w, 1)
                os.close(w)
                signal.signal(signal.SIGINT, signal.SIG_DFL)
                self.job_control = False
                self.interactive = False
                self.jobs = []
                self.run_line(text)
                code = self.status
            except ExitShell as e:
                code = e.code
            except BaseException:
                pass
            finally:
                try:
                    sys.stdout.flush()
                    sys.stderr.flush()
                except Exception:
                    pass
                os._exit(code & 255)
        os.close(w)
        chunks = []
        try:
            while True:
                data = os.read(r, 65536)
                if not data:
                    break
                chunks.append(data)
        finally:
            os.close(r)
            os.waitpid(pid, 0)
        return b"".join(chunks).decode("utf-8", "replace").rstrip("\n")

    # --- ricerca dei comandi ---

    def which(self, name):
        if "/" in name:
            ok = os.path.isfile(name) and os.access(name, os.X_OK)
            return name if ok else None
        if name in self.path_cache:
            return self.path_cache[name]
        found = None
        for d in os.environ.get("PATH", "").split(":"):
            p = os.path.join(d or ".", name)
            if os.path.isfile(p) and os.access(p, os.X_OK):
                found = p
                break
        self.path_cache[name] = found
        return found

    def is_command(self, name):
        if not name:
            return False
        if name in self.builtins or name in self.aliases:
            return True
        name = os.path.expanduser(name)
        return self.which(name) is not None or os.path.isdir(name)

    def looks_like_command(self, text):
        """Vero se la riga ha l'aria di un comando, falso se sembra una richiesta scritta a parole.

        Serve solo nella finestra, con l'AI accesa: decide se Invio esegue la
        riga o la passa all'AI perché la traduca in un comando.
        """
        words = text.split()
        if not words:
            return True
        first, rest = words[0], words[1:]
        if "/" in first or "=" in first or first[0] in "~.$(\"'":
            return True
        if not self.is_command(first):
            return False
        if len(rest) < 2:
            return True
        for word in rest:
            if word in (".", "..") or word.isdigit():
                return True
            if len(word) > 1 and word[0] in "-~$.":
                return True
            if any(ch in word for ch in "/|<>;&=*\"`"):
                return True
        return not any(word.lower().strip(",.?!:") in SENTENCE_WORDS for word in rest)

    def command_names(self):
        if self._commands is None:
            names = set(self.builtins) | set(self.aliases)
            for d in os.environ.get("PATH", "").split(":"):
                try:
                    with os.scandir(d or ".") as it:
                        for e in it:
                            try:
                                if e.is_file() and os.access(e.path, os.X_OK):
                                    names.add(e.name)
                            except OSError:
                                pass
                except OSError:
                    pass
            self._commands = names
        return self._commands

    def forget_commands(self):
        self.path_cache.clear()
        self._commands = None

    # --- colori mentre si scrive ---

    def highlight(self, text):
        n = len(text)
        styles = [""] * n
        if n > 4000:
            return styles
        st = self.style
        try:
            toks = tokenize(text, tolerant=True)
        except Exception:
            return styles

        def paint(a, b, s):
            for k in range(a, min(b, n)):
                styles[k] = s

        cmdpos, after_redir = True, False
        for t in toks:
            if t.kind == "comment":
                paint(t.start, t.end, st.comment)
                continue
            if t.kind == "op":
                paint(t.start, t.end, st.op)
                if t.text in CTRL_OPS:
                    cmdpos = True
                after_redir = t.text in REDIR_OPS
                continue
            value = static_value(t)
            base = ""
            if after_redir:
                after_redir = False
            elif cmdpos and is_assign(t):
                eq = t.start + t.text.index("=")
                paint(t.start, eq, st.var)
                paint(eq, eq + 1, st.op)
                for kind, a, b in t.segs:
                    paint(a, b, st.str if kind == "str" else st.var)
                continue
            elif cmdpos:
                cmdpos = False
                base = st.cmd if value is None or self.is_command(value) else st.bad
            elif t.text.startswith("-"):
                base = st.opt
            if not base and value and os.path.lexists(os.path.expanduser(value)):
                base = UNDERLINE
            paint(t.start, t.end, base)
            for kind, a, b in t.segs:
                paint(a, b, st.str if kind == "str" else st.var)
        return styles

    # --- esecuzione ---

    def run_line(self, text):
        """Esegue un testo completo, mostrando gli eventuali errori."""
        try:
            toks = tokenize(text)
            parse(toks)  # gli errori di sintassi escono prima di eseguire
            for part in split_statements(toks):
                # Gli alias si applicano qui, così uno appena definito vale
                # già per l'istruzione successiva.
                for chain, background in parse(expand_aliases(part, self.aliases)):
                    self.run_chain(chain, background)
        except Incomplete as e:
            self.err(tr("incomplete command: {}").format(e))
            self.status = 2
        except ShellSyntaxError as e:
            self.err(tr("syntax error: {}").format(e))
            self.status = 2
        except KeyboardInterrupt:
            sys.stderr.write("\n")
            self.status = 130
            if not self.interactive:
                raise
        except OSError as e:
            self.err(e.strerror or str(e))
            self.status = 1

    def run_script(self, text):
        """Esegue più righe, una istruzione completa alla volta."""
        pending = ""
        for line in text.split("\n"):
            pending = f"{pending}\n{line}" if pending else line
            try:
                parse(tokenize(pending))
            except Incomplete:
                continue
            except ShellSyntaxError:
                pass
            self.run_line(pending)
            pending = ""
        if pending.strip():
            self.run_line(pending)

    def run_chain(self, chain, background):
        if background and len(chain) > 1:
            sys.stdout.flush()
            sys.stderr.flush()
            pid = os.fork()
            if pid == 0:
                code = 1
                try:
                    if self.job_control:
                        os.setpgid(0, 0)
                    self.job_control = False
                    self.interactive = False
                    self.jobs = []
                    self.run_chain(chain, False)
                    code = self.status
                except ExitShell as e:
                    code = e.code
                except BaseException:
                    pass
                finally:
                    os._exit(code & 255)
            if self.job_control:
                try:
                    os.setpgid(pid, pid)
                except OSError:
                    pass
            self._add_background(Job(pid if self.job_control else 0, [pid],
                                     tr("(command chain)")))
            self.status = 0
            return
        for op, pipeline in chain:
            if op == "&&" and self.status != 0:
                continue
            if op == "||" and self.status == 0:
                continue
            self.status = self.run_pipeline(pipeline, background)

    def run_pipeline(self, cmds, background):
        stages = []
        for cmd in cmds:
            argv = []
            for w in cmd.words:
                argv.extend(self.expand_word(w))
            assigns = [self.expand_assign(a) for a in cmd.assigns]
            redirs = []
            for op, target in cmd.redirs:
                if target is None:
                    redirs.append((op, None))
                    continue
                fields = self.expand_word(target)
                if len(fields) != 1:
                    self.err(tr("{}: ambiguous redirect").format(target.text))
                    return 1
                redirs.append((op, fields[0]))
            stages.append((argv, assigns, redirs))

        if len(stages) == 1 and not background:
            argv, assigns, redirs = stages[0]
            if not argv:
                if assigns:
                    for k, v in assigns:
                        os.environ[k] = v
                    self.forget_commands()
                if redirs:
                    return self.run_builtin(None, [], redirs)
                return 0
            if argv[0] in self.builtins:
                return self.run_builtin(argv, assigns, redirs)
            if self.which(argv[0]) is None:
                if len(argv) == 1 and not redirs and os.path.isdir(argv[0]):
                    return self.b_cd([argv[0]])
                self.err(tr("command not found: {}").format(argv[0]))
                return 127
        text = " | ".join(" ".join(s[0]) for s in stages)
        return self.launch(stages, background, text)

    def apply_redirs(self, redirs):
        for op, target in redirs:
            if op == "2>&1":
                os.dup2(1, 2)
                continue
            if op in (">&2", "1>&2"):
                os.dup2(2, 1)
                continue
            if op == "<":
                fd = os.open(target, os.O_RDONLY)
                dests = (0,)
            else:
                mode = os.O_APPEND if op.endswith(">>") else os.O_TRUNC
                fd = os.open(target, os.O_WRONLY | os.O_CREAT | mode, 0o666)
                dests = (1, 2) if op[0] == "&" else (2,) if op[0] == "2" else (1,)
            for d in dests:
                os.dup2(fd, d)
            os.close(fd)

    def run_builtin(self, argv, assigns, redirs):
        """Esegue un comando interno dentro la shell stessa."""
        sys.stdout.flush()
        sys.stderr.flush()
        saved = {}
        old_env = {}
        try:
            if redirs:
                for fd in (0, 1, 2):
                    saved[fd] = os.dup(fd)
                self.apply_redirs(redirs)
            for k, v in assigns:
                old_env[k] = os.environ.get(k)
                os.environ[k] = v
            if argv is None:
                return 0
            return self.builtins[argv[0]](argv[1:]) or 0
        except OSError as e:
            self.err(self._oserror(e))
            return 1
        finally:
            try:
                sys.stdout.flush()
                sys.stderr.flush()
            except OSError:
                pass
            for fd, copy in saved.items():
                os.dup2(copy, fd)
                os.close(copy)
            for k, v in old_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def launch(self, stages, background, text):
        """Avvia una pipeline di processi e, se serve, la aspetta."""
        sys.stdout.flush()
        sys.stderr.flush()
        n = len(stages)
        pids = []
        pgid = 0
        prev = -1
        for k, stage in enumerate(stages):
            r = w = -1
            if k < n - 1:
                r, w = os.pipe()
            pid = os.fork()
            if pid == 0:
                self._child(stage, prev, r, w, pgid, background)
            if k == 0:
                pgid = pid
            if self.job_control:
                try:
                    os.setpgid(pid, pgid)
                except OSError:
                    pass
            pids.append(pid)
            if prev >= 0:
                os.close(prev)
            if w >= 0:
                os.close(w)
            prev = r
        job = Job(pgid if self.job_control else 0, pids, text)
        if background:
            self._add_background(job)
            return 0
        return self.wait_job(job)

    def _child(self, stage, stdin_fd, r, w, pgid, background):
        """Codice del processo figlio: non ritorna mai."""
        argv, assigns, redirs = stage
        code = 1
        try:
            if self.job_control:
                os.setpgid(0, pgid)
                if not background:
                    os.tcsetpgrp(self.tty, os.getpgrp())
            for s in (signal.SIGINT, signal.SIGQUIT, signal.SIGTSTP,
                      signal.SIGTTOU, signal.SIGTTIN, signal.SIGPIPE):
                signal.signal(s, signal.SIG_DFL)
            if stdin_fd >= 0:
                os.dup2(stdin_fd, 0)
                os.close(stdin_fd)
            if w >= 0:
                os.dup2(w, 1)
                os.close(w)
            if r >= 0:
                os.close(r)
            try:
                self.apply_redirs(redirs)
            except OSError as e:
                self.err(self._oserror(e))
                code = 1
                return
            for k, v in assigns:
                os.environ[k] = v
            if not argv:
                code = 0
            elif argv[0] in self.builtins:
                self.job_control = False
                self.interactive = False
                self.jobs = []
                code = self.builtins[argv[0]](argv[1:]) or 0
            else:
                path = self.which(argv[0])
                if path is None:
                    self.err(tr("command not found: {}").format(argv[0]))
                    code = 127
                else:
                    try:
                        os.execv(path, argv)
                    except OSError as e:
                        if e.errno != errno.ENOEXEC:
                            raise
                        os.execv("/bin/sh", ["sh", path] + argv[1:])
        except ExitShell as e:
            code = e.code
        except OSError as e:
            self.err(self._oserror(e))
            code = 126
        except BaseException:
            code = 1
        finally:
            try:
                sys.stdout.flush()
                sys.stderr.flush()
            except Exception:
                pass
            os._exit(code & 255)

    def _add_background(self, job):
        job.id = max((j.id for j in self.jobs), default=0) + 1
        self.jobs.append(job)
        if self.interactive:
            sys.stderr.write(f"{self.style.dim}[{job.id}] {job.last}{RESET}\n")

    def wait_job(self, job):
        """Aspetta un job in primo piano; restituisce il suo codice di uscita."""
        jc = self.job_control and job.pgid
        if jc:
            try:
                os.tcsetpgrp(self.tty, job.pgid)
            except OSError:
                pass
        status = 0
        sig = 0
        stopped = False
        interrupted = False
        try:
            for pid in list(job.pids):
                while True:
                    try:
                        _, st = os.waitpid(pid, os.WUNTRACED)
                    except ChildProcessError:
                        job.pids.remove(pid)
                        break
                    except KeyboardInterrupt:
                        interrupted = True
                        continue
                    if os.WIFSTOPPED(st):
                        stopped = True
                        break
                    job.pids.remove(pid)
                    if pid == job.last:
                        status = exit_code(st)
                        sig = os.WTERMSIG(st) if os.WIFSIGNALED(st) else 0
                    break
                if stopped:
                    break
        finally:
            if jc:
                try:
                    os.tcsetpgrp(self.tty, self.pgid)
                    termios.tcsetattr(self.tty, termios.TCSANOW if sys.platform == "darwin" else termios.TCSADRAIN, self.tmodes)
                except (OSError, termios.error):
                    pass
        if stopped:
            job.stopped = True
            if job not in self.jobs:
                job.id = max((j.id for j in self.jobs), default=0) + 1
                self.jobs.append(job)
            sys.stderr.write(f"\n{self.style.dim}[{job.id}] {tr('stopped')}  "
                             f"{job.text}{RESET}\n")
            return 128 + signal.SIGTSTP
        if job in self.jobs:
            self.jobs.remove(job)
        if interrupted:
            raise KeyboardInterrupt
        if sig == signal.SIGINT:
            sys.stderr.write("\n")
        elif sig and sig != signal.SIGPIPE:
            try:
                signame = signal.Signals(sig).name
            except ValueError:
                signame = f"segnale {sig}"
            self.err(tr("terminated by {}").format(signame))
        return status

    def reap(self):
        """Raccoglie i job in background finiti e lo segnala."""
        for job in list(self.jobs):
            for pid in list(job.pids):
                try:
                    p, st = os.waitpid(
                        pid, os.WNOHANG | os.WUNTRACED | os.WCONTINUED)
                except ChildProcessError:
                    job.pids.remove(pid)
                    continue
                if p == 0:
                    continue
                if os.WIFSTOPPED(st):
                    job.stopped = True
                elif os.WIFCONTINUED(st):
                    job.stopped = False
                else:
                    job.pids.remove(pid)
            if not job.pids:
                self.jobs.remove(job)
                if self.interactive:
                    sys.stderr.write(f"{self.style.dim}[{job.id}] {tr('done')}  "
                                     f"{job.text}{RESET}\n")

    # --- comandi interni ---

    def b_cd(self, args):
        if len(args) > 1:
            self.err(tr("cd: too many arguments"))
            return 1
        target = args[0] if args else os.path.expanduser("~")
        if target == "-":
            target = os.environ.get("OLDPWD", "")
            if not target:
                self.err(tr("cd: no previous directory"))
                return 1
            print(target)
        try:
            old = os.getcwd()
        except OSError:
            old = os.environ.get("PWD", "")
        try:
            os.chdir(target)
        except OSError as e:
            self.err(f"cd: {target}: {e.strerror}")
            return 1
        os.environ["OLDPWD"] = old
        os.environ["PWD"] = os.getcwd()
        return 0

    def b_exit(self, args):
        code = self.status
        if args:
            try:
                code = int(args[0])
            except ValueError:
                self.err(tr("exit: a number is required"))
                code = 2
        raise ExitShell(code)

    def b_export(self, args):
        if not args:
            for k in sorted(os.environ):
                print(f"{k}={os.environ[k]}")
            return 0
        for a in args:
            name, eq, value = a.partition("=")
            if not NAME_RE.fullmatch(name):
                self.err(tr("export: invalid name: {}").format(name))
                return 1
            if eq:
                os.environ[name] = value
        self.forget_commands()
        return 0

    def b_unset(self, args):
        for a in args:
            os.environ.pop(a, None)
        self.forget_commands()
        return 0

    def b_alias(self, args):
        if not args:
            for k in sorted(self.aliases):
                print(f"alias {k}={escape(self.aliases[k])}")
            return 0
        code = 0
        for a in args:
            name, eq, value = a.partition("=")
            if eq:
                self.aliases[name] = value
            elif name in self.aliases:
                print(f"alias {name}={escape(self.aliases[name])}")
            else:
                self.err(tr("alias: {}: not found").format(name))
                code = 1
        return code

    def b_unalias(self, args):
        code = 0
        for a in args:
            if self.aliases.pop(a, None) is None:
                self.err(tr("unalias: {}: not found").format(a))
                code = 1
        return code

    def b_history(self, args):
        items = self.history.items
        if args and args[0] == "-c":
            self.history.clear()
            return 0
        first = 0
        if args:
            try:
                first = max(0, len(items) - int(args[0]))
            except ValueError:
                self.err(tr("history: a number is required"))
                return 1
        for k in range(first, len(items)):
            print(f"{k + 1:5}  {items[k]}")
        return 0

    def _pick_job(self, args, what):
        if not self.job_control:
            self.err(tr("{}: only available in the interactive shell").format(what))
            return None
        if not self.jobs:
            self.err(tr("{}: no jobs").format(what))
            return None
        if not args:
            return self.jobs[-1]
        try:
            wanted = int(args[0].lstrip("%"))
        except ValueError:
            wanted = -1
        for job in self.jobs:
            if job.id == wanted:
                return job
        self.err(tr("{}: {}: no such job").format(what, args[0]))
        return None

    def b_jobs(self, args):
        self.reap()
        for job in self.jobs:
            state = tr("stopped") if job.stopped else tr("running")
            print(f"[{job.id}] {state:9} {job.text}")
        return 0

    def b_fg(self, args):
        job = self._pick_job(args, "fg")
        if job is None:
            return 1
        print(job.text)
        sys.stdout.flush()
        job.stopped = False
        try:
            os.tcsetpgrp(self.tty, job.pgid)
            os.killpg(job.pgid, signal.SIGCONT)
        except OSError:
            pass
        return self.wait_job(job)

    def b_bg(self, args):
        job = self._pick_job(args, "bg")
        if job is None:
            return 1
        job.stopped = False
        try:
            os.killpg(job.pgid, signal.SIGCONT)
        except OSError as e:
            self.err(f"bg: {e.strerror}")
            return 1
        print(f"[{job.id}] {job.text} &")
        return 0

    def b_source(self, args):
        if not args:
            self.err(tr("source: a file name is required"))
            return 1
        try:
            with open(args[0], encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError as e:
            self.err(f"source: {args[0]}: {e.strerror}")
            return 1
        old_args = self.args
        if len(args) > 1:
            self.args = args[1:]
        try:
            self.run_script(text)
        finally:
            self.args = old_args
        return self.status

    def b_type(self, args):
        code = 0
        for a in args:
            if a in self.aliases:
                print(tr("{} is an alias for: {}").format(a, self.aliases[a]))
            elif a in self.builtins:
                print(tr("{} is a {} builtin").format(a, NAME))
            elif self.which(a):
                print(tr("{} is {}").format(a, self.which(a)))
            else:
                self.err(tr("type: {}: not found").format(a))
                code = 1
        return code

    def b_theme(self, args):
        if not args:
            for name in THEMES:
                s = Style(name)
                here = "●" if name == self.style.name else " "
                print(f" {here} {s.path_b}{name:<10}{RESET} {s.ok}❯{RESET} "
                      f"{s.cmd}{tr('command')}{RESET} {s.opt}{tr('--option')}{RESET} "
                      f"{s.str}\"{tr('text')}\"{RESET} {s.var}$VAR{RESET} "
                      f"{s.op}|{RESET} {s.ghost}{tr('suggestion')}{RESET}")
            return 0
        if args[0] not in THEMES:
            self.err(tr("theme: {}: no such theme (choose from: {})").format(
                args[0], ", ".join(THEMES)))
            return 1
        self.style.use(args[0])
        try:
            os.makedirs(config_dir(), exist_ok=True)
            with open(os.path.join(config_dir(), "tema"), "w",
                      encoding="utf-8") as f:
                f.write(args[0] + "\n")
        except OSError:
            pass
        return 0

    def editor_command(self):
        """L'editor con cui aprire i file: quello scelto nella finestra, poi $VISUAL, $EDITOR, nano.

        Restituisce "conchiglia" per l'editor della finestra, la lista delle
        parole del comando per gli altri, None se non ce n'è nessuno.
        """
        in_window = bool(os.environ.get("CONCHIGLIA_EVENTI"))
        chosen = "conchiglia" if in_window else ""
        try:
            import json
            with open(os.path.join(config_dir(), "finestra.json"), encoding="utf-8") as f:
                chosen = str(json.load(f).get("editor", chosen) or "")
        except (OSError, ValueError, AttributeError):
            pass
        if chosen == "conchiglia":
            if in_window:
                return chosen
            chosen = ""
        candidates = [chosen]
        if in_window:
            candidates.append("xdg-open")     # nella finestra: il programma solito del sistema
        candidates += [os.environ.get("VISUAL"), os.environ.get("EDITOR"), "nano", "vi", "xdg-open"]
        for candidate in candidates:
            words = str(candidate or "").split()
            if words and self.which(os.path.expanduser(words[0])):
                return words
        return None

    def b_edit(self, args):
        if not args:
            self.err(tr("edit: which file?"))
            return 1
        editor = self.editor_command()
        if editor is None:
            self.err(tr("edit: no editor found"))
            return 1
        if editor == "conchiglia":            # l'editor della finestra: gli si dice quali file aprire
            self._notify("edit", paths=[os.path.abspath(name) for name in args][:20])
            return 0
        if os.path.basename(editor[0]) in TERMINAL_EDITORS:
            # Un editor che vive nel terminale: parte come un comando qualunque.
            argv = editor + list(args)
            return self.launch([(argv, [], [])], False, " ".join(argv))
        # Un programma con la sua finestra: parte staccato, e il prompt torna subito.
        import subprocess
        groups = [[name] for name in args] if os.path.basename(editor[0]) == "xdg-open" else [list(args)]
        for names in groups:
            try:
                subprocess.Popen(editor + names, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 start_new_session=True)
            except OSError as e:
                self.err(f"edit: {self._oserror(e)}")
                return 1
        return 0

    def b_help(self, args):
        st = self.style
        print((HELP_IT if LANG == "it" else HELP).format(
            title=st.gradient(NAME), version=VERSION, h=st.path_b, r=RESET,
            rc=os.path.join(config_dir(), "rc"),
            hist=os.path.join(data_dir(), "history")), end="")
        return 0

    # --- uso interattivo ---

    def header(self):
        """La riga di informazioni sopra il prompt."""
        st = self.style
        try:
            cwd = os.getcwd()
        except OSError:
            cwd = os.environ.get("PWD", "?")
        home = os.path.expanduser("~").rstrip("/")
        show = cwd
        if home and cwd == home:
            show = "~"
        elif home and cwd.startswith(home + "/"):
            show = "~" + cwd[len(home):]
        title = show
        show = shorten_path(show, max(24, term_cols(self.tty) // 2))
        head, sep, tail = show.rpartition("/")
        segs = []
        if os.environ.get("SSH_CONNECTION"):
            user = os.environ.get("USER", "")
            segs.append(f"{st.dim}{user}@{os.uname().nodename}{RESET}")
        segs.append(f"{st.path}{head}{sep}{st.path_b}{tail}{RESET}")
        branch = git_branch(cwd)
        if branch:
            segs.append(f"{st.git}⎇ {branch}{RESET}")
        venv = os.environ.get("VIRTUAL_ENV")
        if venv:
            segs.append(f"{st.dim}({os.path.basename(venv)}){RESET}")
        if self.jobs:
            segs.append(f"{st.dim}job: {len(self.jobs)}{RESET}")
        if self.status:
            segs.append(f"{st.err}✘ {self.status}{RESET}")
        if self.last_duration >= 2:
            segs.append(f"{st.time}{format_duration(self.last_duration)}{RESET}")
        return f"\x1b]0;{title} · {NAME}\x07" + "  ".join(segs)

    def interact(self):
        self.interactive = True
        self.job_control = True
        self.tty = 0
        self.pgid = os.getpgrp()
        self.tmodes = termios.tcgetattr(self.tty)
        for s in (signal.SIGTSTP, signal.SIGTTOU, signal.SIGTTIN, signal.SIGQUIT):
            signal.signal(s, signal.SIG_IGN)
        self.history = History(os.path.join(data_dir(), "history"))
        self.editor = Editor(self, self.tty)
        self._load_rc()
        st = self.style
        out = sys.stdout
        hint = tr("type {}help{} to see what it can do").format(RESET, st.dim)
        out.write(f"🐚 {st.gradient(NAME)} {st.dim}{VERSION} · {hint}{RESET}\n")
        show_header = True
        while True:
            self.reap()
            self.forget_commands()
            self._sync_theme()
            if show_header:
                # Se l'ultimo output non finiva con un a capo, lo segnalo e vado
                # a capo; altrimenti questa riga si cancella da sola.
                cols = term_cols(self.tty)
                out.write(f"{st.dim}⏎{RESET}" + " " * (cols - 1) + "\r\x1b[K")
                out.write("\n" + self.header() + "\n")
                out.flush()
            try:
                line = self.editor.read()
            except EOFError:
                break
            show_header = False
            if line is None or not line.strip():
                continue
            self.history.add(line)
            self._notify("start", cmd=line[:4000])
            started = time.monotonic()
            self.run_line(line)
            self.last_duration = time.monotonic() - started
            self._notify("end", status=self.status,
                         dur=round(self.last_duration, 3))
            show_header = True

    def _sync_theme(self):
        """Se il tema è stato cambiato altrove (un'altra scheda, le impostazioni), lo adotta."""
        try:
            with open(os.path.join(config_dir(), "tema"), encoding="utf-8") as f:
                name = f.read().strip()
        except OSError:
            return
        if name in THEMES and name != self.style.name:
            self.style.use(name)

    def _notify(self, kind, **data):
        """Dice alla finestra di Conchiglia (se c'è) che cosa sta succedendo.

        La finestra passa alla shell l'indirizzo a cui scrivere e il numero
        della scheda; in un terminale qualunque non succede niente.
        """
        path = os.environ.get("CONCHIGLIA_EVENTI")
        if not path:
            return
        if kind == "start":
            self._event_seq = getattr(self, "_event_seq", 0) + 1
        data.update(t=kind, tab=os.environ.get("CONCHIGLIA_SCHEDA", ""),
                    id=f"{os.getpid()}-{getattr(self, '_event_seq', 0)}")
        try:
            import json
            import socket
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
                s.setblocking(False)
                if sys.platform == "darwin":
                    s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
                s.sendto(json.dumps(data).encode("utf-8", "replace"), path)
        except (OSError, ValueError):
            pass

    def _load_rc(self):
        rc = os.path.join(config_dir(), "rc")
        if os.path.isfile(rc):
            self.b_source([rc])
            self.status = 0


def main(argv):
    try:
        sys.stdout.reconfigure(errors="replace")
        sys.stderr.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    sh = Shell()
    try:
        if argv and argv[0] in ("-h", "--help"):
            sh.b_help([])
        elif argv and argv[0] == "--version":
            print(f"{NAME} {VERSION}")
        elif argv and argv[0] == "-c":
            if len(argv) < 2:
                sh.err(tr("-c: a command is required"))
                return 2
            sh.args = argv[2:]
            sh.run_script(argv[1])
        elif argv:
            try:
                with open(argv[0], encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except OSError as e:
                sh.err(f"{argv[0]}: {e.strerror}")
                return 127
            sh.args = argv[1:]
            sh.run_script(text)
        elif sys.stdin.isatty() and sys.stdout.isatty():
            sh.interact()
        else:
            sh.run_script(sys.stdin.read())
    except ExitShell as e:
        return e.code & 255
    except KeyboardInterrupt:
        return 130
    finally:
        try:
            sys.stdout.flush()
        except OSError:
            pass
    return sh.status & 255


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
