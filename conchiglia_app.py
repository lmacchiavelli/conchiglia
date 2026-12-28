#!/usr/bin/env python3
"""Conchiglia come programma a sé: una finestra propria con dentro la shell.

Non serve aprire un terminale: questo programma apre la sua finestra e ci
fa girare direttamente Conchiglia (non bash). La finestra ha le schede e un
pannello laterale con i comandi: recenti, preferiti, quelli della shell e
quelli suggeriti da un'AI a scelta (con la propria chiave).
"""

import hashlib
import json
import math
import os
import re
import select
import shlex
import shutil
import socket
import subprocess
import sys
import threading
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

import gi

MAC = sys.platform == "darwin"
if MAC:
    import conchiglia_mac as mac

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Vte", "2.91")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango, Vte  # noqa: E402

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
    "View":
        "Vista",
    "Commands":
        "Comandi",
    "Folder tree":
        "Albero delle cartelle",
    "An AI program wants to connect":
        "Un programma AI vuole collegarsi",
    "{} will be able to read your tabs and write on the prompt. Every command it wants to run will ask you first.":
        "{} potrà leggere le tue schede e scrivere nella riga. Per ogni comando che vuole eseguire ti verrà chiesto il permesso.",
    "{} wants to run this command":
        "{} vuole eseguire questo comando",
    "Allow":
        "Consenti",
    "Refuse":
        "Rifiuta",
    "Run":
        "Esegui",
    "AI connected: {}":
        "AI collegata: {}",
    "AI connected: {} — runs commands without asking":
        "AI collegata: {} — esegue i comandi senza chiedere",
    "Don't ask again":
        "Non chiedere più",
    "Animations":
        "Animazioni",
    "Run this AI's commands without asking, until it disconnects. Commands that look risky (sudo, rm, dd, piping into a shell and a few more) still ask.":
        "Esegue i comandi di questa AI senza chiedere, finché resta collegata. I comandi che sembrano rischiosi (sudo, rm, dd, passaggio a una shell e pochi altri) chiedono comunque.",
    "Run commands without asking":
        "Esegui i comandi senza chiedere",
    "Disconnect":
        "Scollega",
    "Error {}: {}":
        "Errore {}: {}",
    "Cannot connect: {}":
        "Non riesco a collegarmi: {}",
    "Commands appear here\nas you run them.":
        "Qui compaiono i comandi\nman mano che li esegui.",
    "No favourites yet.\nType one below, or press\nthe star next to a command.":
        "Nessun preferito.\nScrivine uno qui sotto, oppure\npremi la stella accanto a un comando.",
    "Unexpected error: {}":
        "Errore inatteso: {}",
    "Cannot find the «conchiglia» command.\r\nIt should be in ~/.local/bin/conchiglia.\r\n":
        "Non trovo il comando «conchiglia».\r\nDovrebbe stare in ~/.local/bin/conchiglia.\r\n",
    "Cannot start the shell: {}":
        "Non riesco ad avviare la shell: {}",
    "The key stays on this computer, in the file ~/.config/conchiglia/ai.json that only you can read. Only the question you type is sent to the AI: no history, no file names. Suggested commands never run by themselves.":
        "La chiave resta su questo computer, nel file ~/.config/conchiglia/ai.json che puoi leggere solo tu. All'AI viene mandata soltanto la domanda che scrivi: né la cronologia, né i nomi dei tuoi file. I comandi proposti non partono mai da soli.",
    "If you leave it empty, the variable {} is used: it is already set.":
        "Se la lasci vuota uso la variabile {}, che è già impostata.",
    "Paste the key here, or leave it empty and set the variable {}.":
        "Incolla qui la chiave, oppure lasciala vuota e imposta la variabile {}.",
    "The key works: {} models available.":
        "La chiave funziona: {} modelli disponibili.",
    "help":
        "aiuto",
    "theme":
        "tema",
    "theme mare":
        "tema mare",
    "theme tramonto":
        "tema tramonto",
    "theme bosco":
        "tema bosco",
    "everything the shell can do":
        "tutto quello che la shell sa fare",
    "show the colour themes":
        "mostra i temi di colore",
    "the blue theme":
        "il tema azzurro",
    "the orange and pink theme":
        "il tema arancio e rosa",
    "the green theme":
        "il tema verde",
    "enter a directory":
        "entra in una cartella",
    "open a file in your editor":
        "apre un file nel tuo editor",
    "go up one directory":
        "sale di una cartella",
    "list files with details":
        "elenco dei file con i dettagli",
    "list files, hidden ones too":
        "elenco con anche i file nascosti",
    "the command history":
        "la cronologia dei comandi",
    "commands running in the background":
        "i comandi in sottofondo",
    "bring a suspended command back to the foreground":
        "riporta in primo piano un comando sospeso",
    "let a suspended command continue in the background":
        "fa proseguire in sottofondo un comando sospeso",
    "give a command a short name: alias name='command'":
        "dà un nome corto a un comando: alias nome='comando'",
    "set a variable: export NAME=value":
        "imposta una variabile: export NOME=valore",
    "say what a command is":
        "dice che cos'è un comando",
    "close the tab":
        "chiude la scheda",
    "Ollama (on your computer, no key)":
        "Ollama (sul tuo computer, senza chiave)",
    "Other (OpenAI-compatible)":
        "Altro (compatibile OpenAI)",
    "The service address must start with https://":
        "L'indirizzo del servizio deve cominciare con https://",
    "Over http:// the key would travel unprotected: use https://":
        "Con http:// la chiave viaggerebbe in chiaro: usa https://",
    "invalid key":
        "chiave non valida",
    "key without permission":
        "chiave senza permesso",
    "address or model not found":
        "indirizzo o modello non trovato",
    "too many requests, or out of credit":
        "troppe richieste o credito finito",
    "the service has a problem":
        "il servizio ha un problema",
    "request rejected":
        "richiesta rifiutata",
    "The service did not answer in time":
        "Il servizio non ha risposto in tempo",
    "The service answered in a way I cannot read":
        "Il servizio ha risposto in un modo che non capisco",
    "The model declined to answer this request":
        "Il modello ha preferito non rispondere a questa richiesta",
    "Run now":
        "Esegui subito",
    "Remove from favourites":
        "Togli dai preferiti",
    "Add to favourites":
        "Aggiungi ai preferiti",
    "Search commands…":
        "Cerca un comando…",
    "Recent":
        "Recenti",
    "Favourites":
        "Preferiti",
    "Add a command and press Enter":
        "Aggiungi un comando e premi Invio",
    "No answer.":
        "Nessuna risposta.",
    "Close tab (Ctrl+Shift+W)":
        "Chiudi la scheda (Ctrl+Maiusc+W)",
    "unknown error":
        "errore sconosciuto",
    "New tab (Ctrl+Shift+T)":
        "Nuova scheda (Ctrl+Maiusc+T)",
    "Command panel (F9)":
        "Pannello dei comandi (F9)",
    "Side by side: all the terminals at once (F8)":
        "Affiancati: tutti i terminali insieme (F8)",
    "Side by side":
        "Affianca i terminali",
    "AI on the prompt (F7): write what you want in plain words and press Enter, the command is written for you. Right-click for the settings.":
        "AI sul prompt (F7): scrivi a parole quello che vuoi e premi Invio, il comando viene scritto per te. Clic destro per le impostazioni.",
    "✦ The AI is writing the command…":
        "✦ L'AI sta scrivendo il comando…",
    "✦ AI on: write what you want in plain words and press Enter. Ctrl+Enter runs the line exactly as written.":
        "✦ AI accesa: scrivi a parole quello che vuoi e premi Invio. Ctrl+Invio esegue la riga così com'è.",
    "AI off: Enter runs what you write. Ctrl+Enter asks the AI once.":
        "AI spenta: Invio esegue quello che scrivi. Ctrl+Invio chiede all'AI una volta sola.",
    "The AI is not set up yet: right-click the ✦ AI button.":
        "L'AI non è ancora impostata: clic destro sul pulsante ✦ AI.",
    "Press Enter to run it.":
        "Premi Invio per eseguirlo.",
    "Settings…":
        "Impostazioni…",
    "Settings":
        "Impostazioni",
    "Settings (Ctrl+,)":
        "Impostazioni (Ctrl+,)",
    "Close":
        "Chiudi",
    "Look":
        "Aspetto",
    "Colours":
        "Colori",
    "Window background":
        "Sfondo della finestra",
    "Solid":
        "Opaco",
    "Translucent":
        "Traslucido",
    "Frosted glass":
        "Vetro smerigliato",
    "Translucent shows what is behind the window. Frosted glass shows a blurred copy of your desktop wallpaper instead.":
        "Traslucido lascia vedere quello che c'è dietro la finestra. Vetro smerigliato mostra invece una copia sfocata dello sfondo del tuo desktop.",
    "How much shows through":
        "Quanto si vede attraverso",
    "Sea (blue)":
        "Mare (azzurro)",
    "Sunset (orange and pink)":
        "Tramonto (arancio e rosa)",
    "Forest (green)":
        "Bosco (verde)",
    "The line that fills when a command runs, the fades, the light at the top.":
        "La riga che si riempie quando parte un comando, le dissolvenze, la luce in alto.",
    "Side panels":
        "Pannelli laterali",
    "Folder tree on the left":
        "Albero delle cartelle a sinistra",
    "Follows the shell: it shows the folder you are in.":
        "Segue la shell: mostra la cartella in cui ti trovi.",
    "Show hidden files in the tree":
        "Mostra i file nascosti nell'albero",
    "Those whose name starts with a dot.":
        "Quelli il cui nome comincia con un punto.",
    "Command panel on the right":
        "Pannello dei comandi a destra",
    "AI on the prompt":
        "AI sul prompt",
    "Write what you want in plain words and press Enter.":
        "Scrivi a parole quello che vuoi e premi Invio.",
    "Choose…":
        "Scegli…",
    "Provider, model and key":
        "Fornitore, modello e chiave",
    "Folder tree (F6)":
        "Albero delle cartelle (F6)",
    "Go up one folder":
        "Sali di una cartella",
    "Double click: enter a folder · open a file":
        "Doppio clic: entra in una cartella · apre un file",
    "Text Editor":
        "Editor di testo",
    "Conchiglia's own editor":
        "L'editor di Conchiglia",
    "Close the file (Ctrl+W)":
        "Chiudi il file (Ctrl+W)",
    "Find in the file…  (Enter: next, Shift+Enter: previous)":
        "Cerca nel file…  (Invio: successivo, Maiusc+Invio: precedente)",
    "Ctrl+S save · Ctrl+F find · Ctrl+Z undo · Ctrl+W close · Esc terminal":
        "Ctrl+S salva · Ctrl+F cerca · Ctrl+Z annulla · Ctrl+W chiudi · Esc terminale",
    "Read only: you cannot save this file.":
        "Sola lettura: questo file non si può salvare.",
    "New file: it is created when you save.":
        "File nuovo: viene creato quando salvi.",
    "{} was changed by another program":
        "{} è stato cambiato da un altro programma",
    "Saving will replace those changes with yours.":
        "Salvando, quelle modifiche vengono sostituite dalle tue.",
    "Save anyway":
        "Salva comunque",
    "Cannot save: {}":
        "Non riesco a salvare: {}",
    "Saved.":
        "Salvato.",
    "{} found":
        "{} trovati",
    "Not found":
        "Non trovato",
    "Ln {}, Col {}":
        "Riga {}, Col {}",
    "Save the changes to {}?":
        "Salvare le modifiche a {}?",
    "If you do not save, the changes are lost.":
        "Se non salvi, le modifiche vanno perse.",
    "Do not save":
        "Non salvare",
    "Files":
        "File",
    "Shell in new tabs":
        "Shell delle schede nuove",
    "Conchiglia's own shell, or one you already use. Tabs that are already open keep theirs.":
        "La shell di Conchiglia, oppure una che usi già. Le schede già aperte tengono la loro.",
    "Open text files with":
        "Apri i file di testo con",
    "Used by a double click in the folder tree, by Ctrl+click on a path and by the edit command.":
        "Vale per il doppio clic nell'albero delle cartelle, per Ctrl+clic su un percorso e per il comando edit.",
    "The system's usual program":
        "Il programma solito del sistema",
    "{} (inside the terminal)":
        "{} (dentro il terminale)",
    "Another program…":
        "Un altro programma…",
    "The command that starts it":
        "Il comando che lo avvia",
    "Cannot start {}":
        "Non riesco ad avviare {}",
    "(cannot read this folder)":
        "(non posso leggere questa cartella)",
    "(empty)":
        "(vuota)",
    "… and {} more":
        "… e altri {}",
    "Go here":
        "Vai qui",
    "Write the name on the prompt":
        "Scrivi il nome nella riga",
    "Open":
        "Apri",
    "Copy the path":
        "Copia il percorso",
    "Hide the folder tree":
        "Nascondi l'albero delle cartelle",
    "Show the folder tree":
        "Mostra l'albero delle cartelle",
    "exit {}":
        "uscita {}",
    "Click writes the command on the prompt · ▶ runs it":
        "Un clic scrive il comando nella riga · ▶ lo esegue",
    "Back to tabs":
        "Torna alle schede",
    "A command is still running in this tab":
        "In questa scheda c'è un comando ancora in esecuzione",
    "Closing the tab will stop it.":
        "Chiudendo la scheda il comando viene interrotto.",
    "Cancel":
        "Annulla",
    "Close anyway":
        "Chiudi lo stesso",
    "A command is still running":
        "C'è un comando ancora in esecuzione",
    "Closing the window will stop it.":
        "Chiudendo la finestra il comando viene interrotto.",
    "Copy":
        "Copia",
    "Paste":
        "Incolla",
    "New tab":
        "Nuova scheda",
    "New window":
        "Nuova finestra",
    "Hide commands":
        "Nascondi i comandi",
    "Show commands":
        "Mostra i comandi",
    "AI helper":
        "Assistente AI",
    "Save":
        "Salva",
    "Provider":
        "Fornitore",
    "Address":
        "Indirizzo",
    "Show or hide the key":
        "Mostra o nascondi la chiave",
    "Key":
        "Chiave",
    "model name":
        "nome del modello",
    "List":
        "Elenco",
    "Ask the provider for its models: this also checks the key":
        "Chiede al fornitore l'elenco dei modelli: serve anche a provare la chiave",
    "Model":
        "Modello",
    "For services on your own computer the key can stay empty.":
        "Per i servizi sul tuo computer la chiave può restare vuota.",
    "Asking for the list of models…":
        "Chiedo l'elenco dei modelli…",
    "The list of models is empty.":
        "Nessun modello in elenco.",
    "Cannot save the AI settings":
        "Non riesco a salvare le impostazioni dell'AI",
}


def tr(text):
    """The text in the user's language."""
    text = IT.get(text, text) if LANG == "it" else text
    return mac.shortcuts(text) if MAC else text


APP_ID = "io.github.lmacchiavelli.Conchiglia"
TITLE = "Conchiglia"
MONOSPACE = "Menlo, monospace" if MAC else "monospace"
DEFAULT_THEME = "mare"
PANEL_WIDTH = 310
TREE_WIDTH = 250
TREE_LIMIT = 400      # quante voci mostrare al massimo per cartella
RECENT_SEED = 40      # quanti comandi della cronologia mostrare all'apertura
RECENT_LIMIT = 150    # quanti comandi recenti tenere nel pannello

# Sfondo, testo e i 16 colori di base per ciascun tema della shell.
THEMES = {
    "mare": dict(
        bg="#0f1420", fg="#d5dcec", cursor="#5ac8ff", accent="#6eb4ff",
        select="#26344f", panel="#141a2a",
        palette=["#1b2233", "#ff6b6b", "#5adcaa", "#f0c878",
                 "#6eb4ff", "#be8cff", "#50c8e6", "#c5cde0",
                 "#4a5570", "#ff8f8f", "#7eeac2", "#ffdc9a",
                 "#93c8ff", "#d2b0ff", "#86dcf0", "#f2f5fb"],
    ),
    "tramonto": dict(
        bg="#1c1216", fg="#eedfd6", cursor="#ffb950", accent="#ffaa64",
        select="#472b33", panel="#24181d",
        palette=["#2b1c22", "#ff5a5a", "#bedc8c", "#ffc85a",
                 "#8fa8ff", "#ff78aa", "#7fd0c8", "#e3d2c8",
                 "#6b5560", "#ff8080", "#d4eba8", "#ffdc82",
                 "#adc0ff", "#ff9cc2", "#a3e3dc", "#fff6ef"],
    ),
    "bosco": dict(
        bg="#0f1712", fg="#d6e2d2", cursor="#82dc82", accent="#96d278",
        select="#263c2c", panel="#141e18",
        palette=["#1a251d", "#f06e64", "#82dc82", "#e6c882",
                 "#6fb6d6", "#d0a0c8", "#8cd2c8", "#c8d6c4",
                 "#4f6253", "#f59088", "#a6eba6", "#f0d9a0",
                 "#94cce6", "#e0b8dc", "#aee3da", "#f3f8f0"],
    ),
}

# I comandi propri della shell, con una riga di spiegazione ciascuno.
GUIDE = (
    (tr("help"), tr("everything the shell can do")),
    (tr("theme"), tr("show the colour themes")),
    (tr("theme mare"), tr("the blue theme")),
    (tr("theme tramonto"), tr("the orange and pink theme")),
    (tr("theme bosco"), tr("the green theme")),
    ("edit ", tr("open a file in your editor")),
    ("cd ", tr("enter a directory")),
    ("..", tr("go up one directory")),
    ("ll", tr("list files with details")),
    ("la", tr("list files, hidden ones too")),
    ("history", tr("the command history")),
    ("jobs", tr("commands running in the background")),
    ("fg", tr("bring a suspended command back to the foreground")),
    ("bg", tr("let a suspended command continue in the background")),
    ("alias ", tr("give a command a short name: alias name='command'")),
    ("export ", tr("set a variable: export NAME=value")),
    ("type ", tr("say what a command is")),
    ("exit", tr("close the tab")),
)

URL_PATTERN = r"(?:https?|ftp)://[^\s\"'<>()\[\]{}]+[^\s\"'<>()\[\]{}.,;:!?]"
# Una riga che è tutta un percorso, come quelle che scrive «find»: Ctrl+clic lo apre.
PATH_PATTERN = r"^(?:/|~/)[^\n]*\S"
PCRE2_MULTILINE = 0x00000400


# --------------------------------------------------------------------------
# File e cartelle
# --------------------------------------------------------------------------


def config_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "conchiglia")


def data_dir():
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "conchiglia")


def runtime_dir():
    """La cartella dei canali con le shell e con le AI (la stessa che cerca conchiglia_mcp.py)."""
    base = os.environ.get("XDG_RUNTIME_DIR") or os.path.expanduser("~/.cache")
    return os.path.join(base, "conchiglia")


def process_alive(pid):
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass
    return True


def theme_file():
    return os.path.join(config_dir(), "tema")


def current_theme():
    try:
        with open(theme_file(), encoding="utf-8") as f:
            name = f.read().strip()
    except OSError:
        return DEFAULT_THEME
    return name if name in THEMES else DEFAULT_THEME


def encode_line(text):
    """Un comando su una riga sola, come nella cronologia della shell."""
    return text.replace("\\", "\\\\").replace("\n", "\\n")


def decode_line(line):
    return re.sub(r"\\(.)", lambda m: "\n" if m.group(1) == "n" else m.group(1),
                  line)


def read_commands(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return [decode_line(line.rstrip("\n")) for line in f if line.strip()]
    except OSError:
        return []


def write_commands(path, commands):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.writelines(encode_line(c) + "\n" for c in commands)
    except OSError:
        pass


def recent_from_history():
    """Gli ultimi comandi della cronologia, dal più vecchio al più nuovo, senza doppioni."""
    seen, result = set(), []
    for command in reversed(read_commands(os.path.join(data_dir(), "history"))):
        if command not in seen:
            seen.add(command)
            result.append(command)
            if len(result) >= RECENT_SEED:
                break
    return result[::-1]


def load_state():
    try:
        with open(os.path.join(config_dir(), "finestra.json"), encoding="utf-8") as f:
            state = json.load(f)
        return state if isinstance(state, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(state):
    try:
        os.makedirs(config_dir(), exist_ok=True)
        with open(os.path.join(config_dir(), "finestra.json"), "w",
                  encoding="utf-8") as f:
            json.dump(state, f)
    except OSError:
        pass


def find_shell():
    """Il comando che avvia la shell: la copia accanto a questo file, o quella installata."""
    if MAC and mac.FROZEN:                  # dentro Conchiglia.app la shell è lo stesso programma
        return [sys.executable, "--shell"]
    here = os.path.dirname(os.path.realpath(__file__))
    beside = os.path.join(here, "conchiglia")
    if os.path.isfile(beside) and os.access(beside, os.X_OK):
        return [beside]
    source = os.path.join(here, "conchiglia.py")
    if os.path.isfile(source):
        return [sys.executable or "python3", source]
    found = shutil.which("conchiglia")
    return [found] if found else None


# --------------------------------------------------------------------------
# Le altre shell
# --------------------------------------------------------------------------
# La finestra può ospitare anche una shell che non è la sua. Quella di
# Conchiglia le racconta da sola che cosa succede; alle altre lo fa dire un
# piccolo file di agganci, caricato quando partono, che scrive su una fifo:
# campi separati da \x1f, messaggi chiusi da \x1e.
#
#   start  scheda  comando          il comando sta per partire
#   end    scheda  esito            è tornato il prompt
#   enter  scheda  noto  riga       Invio con l'AI accesa: che cosa c'è sul prompt
#   edit   scheda  cartella  file…  il comando «edit»

HOSTED_SHELLS = (("conchiglia", "Conchiglia"), ("bash", "Bash"), ("zsh", "Zsh"))
# Quelle che dicono il comando esatto; bash lo prende dalla cronologia, che può sbagliare.
EXACT_SHELLS = frozenset(["zsh"])

BASH_HOOKS = r"""# Conchiglia: what lets its window follow a bash it hosts.
# Written again each time the window starts; changes made here are lost.
[ -r ~/.bashrc ] && . ~/.bashrc

__conchiglia_send() {
    [[ -p $CONCHIGLIA_FIFO ]] || return 0
    local IFS=$'\x1f'
    { printf '%s\x1e' "$*" 1<>"$CONCHIGLIA_FIFO"; } 2>/dev/null
    return 0
}

# Before each prompt: the command, if there was one, is over.
__conchiglia_precmd() {
    local status=$?
    __conchiglia_send end "$CONCHIGLIA_SCHEDA" "$status"
    return $status
}

# From PS0, in a subshell: a command is about to run.
__conchiglia_preexec() {
    local line
    line=$(HISTTIMEFORMAT='' builtin history 1 2>/dev/null)
    if [[ $line =~ ^[[:space:]]*[0-9]+\*?[[:space:]]+(.*)$ ]]; then
        line=${BASH_REMATCH[1]}
    else
        line=
    fi
    __conchiglia_send start "$CONCHIGLIA_SCHEDA" "${line:0:900}"
}

# Enter with the AI on: the window sends this key instead, reads the line and
# decides whether to run it as it is or to ask the AI for the command.
__conchiglia_enter() {
    local line=$READLINE_LINE word known=0
    word=${line#"${line%%[![:space:]]*}"}
    word=${word%%[[:space:]]*}
    if (( ${#line} > 900 )); then
        known=2
    elif [[ -n $word ]] && { type -t -- "$word" >/dev/null 2>&1 || [[ -d ${word/#\~/$HOME} ]]; }; then
        known=1
    fi
    __conchiglia_send enter "$CONCHIGLIA_SCHEDA" "$known" "${line:0:900}"
}

# edit FILE…: opens files with the editor chosen in the window's settings.
if ! declare -F edit >/dev/null && ! alias edit >/dev/null 2>&1; then
    edit() {
        if (( $# == 0 )); then
            echo "edit: which file?" >&2
            return 2
        fi
        __conchiglia_send edit "$CONCHIGLIA_SCHEDA" "$PWD" "$@"
    }
    modifica() { edit "$@"; }
fi

if [[ $(declare -p PROMPT_COMMAND 2>/dev/null) == "declare -a"* ]]; then
    PROMPT_COMMAND=(__conchiglia_precmd "${PROMPT_COMMAND[@]}")
else
    PROMPT_COMMAND="__conchiglia_precmd${PROMPT_COMMAND:+; $PROMPT_COMMAND}"
fi
PS0=${PS0}'$(__conchiglia_preexec)'
for __conchiglia_map in emacs vi-insert vi-command; do
    bind -m "$__conchiglia_map" -x '"\e[990~": __conchiglia_enter' 2>/dev/null
done
unset __conchiglia_map
"""

# Per zsh i file sono due, in una cartella che fa da ZDOTDIR: il primo carica il
# .zshenv dell'utente, il secondo il suo .zshrc e poi aggiunge gli agganci.
ZSH_ENV = r"""# Conchiglia: read in place of your own .zshenv, which is loaded right here.
__conchiglia_hooks=$ZDOTDIR
if (( ${+CONCHIGLIA_ZDOTDIR} )); then ZDOTDIR=$CONCHIGLIA_ZDOTDIR; else unset ZDOTDIR; fi
unset CONCHIGLIA_ZDOTDIR
[[ -r ${ZDOTDIR:-$HOME}/.zshenv ]] && source "${ZDOTDIR:-$HOME}/.zshenv"
if [[ -o interactive && -r $__conchiglia_hooks/.zshrc ]]; then
    # Come back here for .zshrc; it puts ZDOTDIR back before loading yours.
    (( ${+ZDOTDIR} )) && __conchiglia_zdotdir=$ZDOTDIR
    ZDOTDIR=$__conchiglia_hooks
else
    unset __conchiglia_hooks
fi
"""

ZSH_RC = r"""# Conchiglia: what lets its window follow a zsh it hosts.
# Written again each time the window starts; changes made here are lost.
if (( ${+__conchiglia_zdotdir} )); then ZDOTDIR=$__conchiglia_zdotdir; else unset ZDOTDIR; fi
unset __conchiglia_zdotdir __conchiglia_hooks
[[ -r ${ZDOTDIR:-$HOME}/.zshrc ]] && source "${ZDOTDIR:-$HOME}/.zshrc"

__conchiglia_send() {
    [[ -p $CONCHIGLIA_FIFO ]] || return 0
    { print -rn -- "${(pj:\x1f:)@}"$'\x1e' 1<>"$CONCHIGLIA_FIFO" } 2>/dev/null
    return 0
}

__conchiglia_precmd() {
    __conchiglia_send end "$CONCHIGLIA_SCHEDA" "$?"
}

# A line typed with a leading space to keep it out of history stays out of the panel too.
__conchiglia_preexec() {
    local line=${1:-$3}
    [[ -o histignorespace && $line == ' '* ]] && line=
    __conchiglia_send start "$CONCHIGLIA_SCHEDA" "${line[1,900]}"
}

__conchiglia_enter() {
    local line=$BUFFER known=0
    local -a words
    words=(${=line})
    if (( $#line > 900 )); then
        known=2
    elif (( $#words )) && { whence -- "$words[1]" >/dev/null 2>&1 || [[ -d ${words[1]/#\~/$HOME} ]] }; then
        known=1
    fi
    __conchiglia_send enter "$CONCHIGLIA_SCHEDA" "$known" "${line[1,900]}"
}

if (( ! ${+functions[edit]} && ! ${+aliases[edit]} )); then
    edit() {
        if (( $# == 0 )); then
            print -u2 "edit: which file?"
            return 2
        fi
        __conchiglia_send edit "$CONCHIGLIA_SCHEDA" "$PWD" "$@"
    }
    modifica() { edit "$@" }
fi

typeset -ga precmd_functions preexec_functions
precmd_functions=(__conchiglia_precmd $precmd_functions)
preexec_functions+=(__conchiglia_preexec)
zle -N __conchiglia_enter
for __conchiglia_map in emacs viins vicmd; do
    bindkey -M $__conchiglia_map '\e[990~' __conchiglia_enter
done
unset __conchiglia_map
"""

# Parole che si trovano in una frase e quasi mai tra gli argomenti di un comando
# (le stesse che usa la shell di Conchiglia).
SENTENCE_WORDS = frozenset(
    "the a an all my this that these those in on of to for with from into and or how what "
    "which where is are every "
    "il lo la i gli le un una uno di da del della dei delle nel nella nei sul sulla sui per "
    "con che tutti tutte tutto più e o come dove quale quali mio mia miei mie questo questa "
    "der die das ein eine und mit für le les des dans pour avec "
    "el los las con para".split())


def looks_like_command(text, known):
    """Vero se la riga ha l'aria di un comando, falso se sembra una richiesta scritta a parole.

    `known` dice se la prima parola è un comando che la shell conosce. È la
    stessa regola della shell di Conchiglia, qui per le shell ospitate.
    """
    words = text.split()
    if not words:
        return True
    first, rest = words[0], words[1:]
    if "/" in first or "=" in first or first[0] in "~.$(\"'":
        return True
    if not known:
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


def discard(path):
    """Toglie un file, o una cartella con quello che contiene; se non c'è, pazienza."""
    try:
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path, ignore_errors=True)
        else:
            os.unlink(path)
    except (OSError, TypeError):
        pass


def hosted_shells():
    """Le shell tra cui scegliere: quella di Conchiglia, più quelle installate che la finestra sa seguire."""
    return [(kind, name) for kind, name in HOSTED_SHELLS
            if kind == "conchiglia" or (shutil.which(kind) and (kind != "bash" or bash_is_recent()))]


BASH_VERSIONS = {}


def bash_is_recent():
    """Gli agganci vogliono PS0, che c'è da bash 4.4: quella di macOS è ferma alla 3.2."""
    program = shutil.which("bash")
    if not MAC or not program:
        return bool(program)
    if program not in BASH_VERSIONS:
        text = mac.output_of([program, "-c", 'echo "${BASH_VERSINFO[0]} ${BASH_VERSINFO[1]}"'])
        try:
            BASH_VERSIONS[program] = tuple(int(part) for part in text.split()) >= (4, 4)
        except ValueError:
            BASH_VERSIONS[program] = False
    return BASH_VERSIONS[program]


# Anche con «non chiedere più», per questi comandi si chiede sempre. È una rete
# di sicurezza in più, non un elenco completo di ciò che può fare danni.
RISKY = re.compile(
    r"(?:^|[\s;&|(`])(?:sudo|su|doas|pkexec|rm|rmdir|dd|shred|mkfs\S*|fdisk|parted"
    r"|wipefs|truncate|reboot|shutdown|poweroff)(?:\s|$)"
    r"|\|\s*(?:ba|z|da|k)?sh\b"
    r"|\bgit\s+(?:push|clean|reset\s+--hard)"
    r"|>\s*/dev/(?:sd|nvme|vd|mmcblk)")


# Gli effetti disegnati sopra il terminale (tempi in millisecondi).
SWEEP_FILL = 1400       # lo sfondo che riempie la riga del comando, da sinistra a destra
SWEEP_HOLD = 1500       # quanto resta pieno
SWEEP_FADE = 1400       # quanto ci mette a sparire
VEIL_OUTPUT = 600       # l'output del comando che compare in dissolvenza
VEIL_PROMPT = 450       # il prompt nuovo che compare in dissolvenza
RUNLINE_DELAY = 350     # la linea «sto lavorando» parte solo per i comandi non istantanei


def ease_out_expo(t):
    """Parte veloce e frena in modo esponenziale: 0 → 1."""
    return 1.0 if t >= 1 else 1 - 2 ** (-10 * max(0.0, t))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def cell_width(text):
    """Quante colonne del terminale occupa il testo."""
    return sum(0 if unicodedata.combining(ch) else
               2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def clean_input(text):
    """Toglie i caratteri di controllo: da fuori può arrivare solo testo, non tasti."""
    return "".join(ch for ch in text if ch == "\n"
                   or (ord(ch) >= 32 and ord(ch) != 127 and not 128 <= ord(ch) < 160))


def command_key(state):
    """Vero se è premuto il tasto Comando (⌘) di un Mac."""
    return MAC and bool(state & (Gdk.ModifierType.MOD2_MASK | Gdk.ModifierType.META_MASK))


# Su un Mac molti tasti F sono del sistema: gli stessi pulsanti hanno anche una lettera con ⌘.
MAC_KEYS = {"b": "F6", "i": "F7", "d": "F8", "p": "F9", "e": "F4"}


def rgba(text):
    color = Gdk.RGBA()
    color.parse(text)
    return color


def terminal_font():
    if MAC:
        return Pango.FontDescription.from_string("Menlo 13")
    # Senza lo schema di GNOME, Gio.Settings.new chiuderebbe il programma: prima si guarda se c'è.
    source = Gio.SettingsSchemaSource.get_default()
    schema = source.lookup("org.gnome.desktop.interface", True) if source is not None else None
    name = ""
    if schema is not None and schema.has_key("monospace-font-name"):
        name = Gio.Settings.new("org.gnome.desktop.interface").get_string("monospace-font-name")
    font = Pango.FontDescription.from_string(name or "Monospace 12")
    if font.get_size() < 12 * Pango.SCALE:
        font.set_size(12 * Pango.SCALE)
    return font


def format_duration(seconds):
    if seconds < 60:
        text = f"{seconds:.1f}"
        return (text.replace(".", ",") if LANG == "it" else text) + " s"
    minutes, rest = divmod(int(seconds), 60)
    if minutes < 60:
        return f"{minutes} min {rest} s"
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes} min"


def icon_button(icon, tooltip):
    button = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
    button.set_relief(Gtk.ReliefStyle.NONE)
    button.set_tooltip_text(tooltip)
    button.set_focus_on_click(False)
    return button


def play_class(widget, name, milliseconds):
    """Fa partire un'animazione definita nel foglio di stile, poi la toglie."""
    context = widget.get_style_context()
    context.remove_class(name)
    context.add_class(name)

    def stop():
        context.remove_class(name)
        return False

    GLib.timeout_add(milliseconds, stop)


# --------------------------------------------------------------------------
# Assistente AI: una chiave propria, di qualunque fornitore
# --------------------------------------------------------------------------

# id, nome, tipo di API, indirizzo, variabile d'ambiente con la chiave, modello proposto.
# Due tipi di API bastano per quasi tutti: quella di Anthropic e quella
# «compatibile OpenAI» (chat/completions), che usano tutti gli altri.
PROVIDERS = (
    ("anthropic", "Anthropic (Claude)", "anthropic",
     "https://api.anthropic.com", "ANTHROPIC_API_KEY", "claude-opus-5-5"),
    ("openai", "OpenAI", "openai",
     "https://api.openai.com/v1", "OPENAI_API_KEY", ""),
    ("gemini", "Google Gemini", "openai",
     "https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", ""),
    ("mistral", "Mistral", "openai",
     "https://api.mistral.ai/v1", "MISTRAL_API_KEY", ""),
    ("groq", "Groq", "openai",
     "https://api.groq.com/openai/v1", "GROQ_API_KEY", ""),
    ("openrouter", "OpenRouter", "openai",
     "https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", ""),
    ("deepseek", "DeepSeek", "openai",
     "https://api.deepseek.com/v1", "DEEPSEEK_API_KEY", ""),
    ("xai", "xAI", "openai",
     "https://api.x.ai/v1", "XAI_API_KEY", ""),
    ("ollama", tr("Ollama (on your computer, no key)"), "openai",
     "http://localhost:11434/v1", "", ""),
    ("custom", tr("Other (OpenAI-compatible)"), "openai", "", "", ""),
)
ANTHROPIC_VERSION = "2026-10-21"

AI_SYSTEM = """You turn what the user typed on the prompt of "Conchiglia", an interactive shell on
SYSTEM_NAME, into the command they meant.

Reply with exactly two lines and nothing else (no introduction, no code fences):
CMD: <one single-line command>
WHY: <one short sentence saying what it does, in the same language the user wrote in>

If the text is already a valid command, return it unchanged. If it is a command with a typo,
return it corrected. If you cannot turn it into a command, leave CMD: empty and say why in WHY:.

You see only this one line: you do not know the current directory or which files exist. Use the
names the user gave. For the user's standard folders do not guess a name: write
$(xdg-user-dir DESKTOP), $(xdg-user-dir DOCUMENTS), $(xdg-user-dir DOWNLOAD), $(xdg-user-dir MUSIC),
$(xdg-user-dir PICTURES) or $(xdg-user-dir VIDEOS), for example: cd "$(xdg-user-dir DESKTOP)/work"

When the user wants to find, list or count their files "on the computer" without naming a place,
search their home directory (~), not /: the rest of the disk holds system files they did not
ask about. Search / only when they ask for the whole disk or for system files.

To open a file for editing write: edit <file>  (it starts the editor the user chose).

The shell supports pipes, redirections, && || ;, $VAR, $(command), $((arithmetic)),
globbing and aliases. It does NOT support if/for/while, functions or ( ) subshells:
use external tools such as find, xargs or awk instead.

The command is written on the user's prompt and they decide whether to run it. Do not write
commands that delete or overwrite data unless the request asks for exactly that, do not add sudo
unless it is needed, and when a command changes or removes something, say so plainly in WHY."""
AI_SYSTEM = AI_SYSTEM.replace("SYSTEM_NAME", "Linux" if not MAC else
                              "macOS (use the BSD options of the macOS tools, not the GNU ones)")


class AIError(Exception):
    """Un errore da mostrare così com'è a chi sta usando il pannello."""


def provider_info(provider_id):
    for provider in PROVIDERS:
        if provider[0] == provider_id:
            return provider
    return PROVIDERS[-1]


def ai_file():
    return os.path.join(config_dir(), "ai.json")


def load_ai_config():
    try:
        with open(ai_file(), encoding="utf-8") as f:
            config = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(config, dict):
        return {}
    return {key: str(config.get(key, "")) for key in
            ("provider", "base_url", "model", "key")}


def save_ai_config(config):
    """La chiave resta in un file che può leggere solo il proprietario."""
    os.makedirs(config_dir(), exist_ok=True)
    fd = os.open(ai_file(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=1)
    os.chmod(ai_file(), 0o600)


def ai_key(config):
    """La chiave salvata oppure, se manca, quella nella variabile d'ambiente del fornitore."""
    if config.get("key"):
        return config["key"]
    variable = provider_info(config.get("provider", ""))[4]
    return os.environ.get(variable, "") if variable else ""


def ai_ready(config):
    return bool(config.get("base_url") and config.get("model"))


def ai_base(config):
    kind = provider_info(config.get("provider", ""))[2]
    base = config.get("base_url", "").strip().rstrip("/")
    if kind == "anthropic" and base.endswith("/v1"):
        base = base[:-3]
    parts = urllib.parse.urlsplit(base)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise AIError(tr("The service address must start with https://"))
    local = parts.hostname in ("localhost", "127.0.0.1", "::1")
    if parts.scheme == "http" and not local and ai_key(config):
        raise AIError(tr("Over http:// the key would travel unprotected: use https://"))
    return kind, base


def ai_headers(kind, key):
    if kind == "anthropic":
        return {"x-api-key": key, "anthropic-version": ANTHROPIC_VERSION}
    return {"Authorization": f"Bearer {key}"} if key else {}


def http_json(url, headers, payload=None, timeout=60):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url, data=data, method="POST" if data else "GET",
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "User-Agent": "conchiglia", **headers})
    try:
        with urllib.request.urlopen(request, timeout=timeout,
                                    context=mac.https_context() if MAC else None) as response:
            return json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as error:
        detail = ""
        try:
            body = json.loads(error.read().decode("utf-8", "replace"))
            inner = body.get("error") if isinstance(body, dict) else None
            detail = inner.get("message", "") if isinstance(inner, dict) else str(inner or "")
        except (ValueError, OSError):
            pass
        meaning = {401: tr("invalid key"), 403: tr("key without permission"),
                   404: tr("address or model not found"),
                   429: tr("too many requests, or out of credit")}.get(error.code)
        if meaning is None:
            meaning = tr("the service has a problem") if error.code >= 500 else tr("request rejected")
        text = tr("Error {}: {}").format(error.code, meaning)
        raise AIError(f"{text} — {detail[:300]}" if detail else text) from None
    except urllib.error.URLError as error:
        raise AIError(tr("Cannot connect: {}").format(error.reason)) from None
    except (TimeoutError, socket.timeout):
        raise AIError(tr("The service did not answer in time")) from None
    except ValueError:
        raise AIError(tr("The service answered in a way I cannot read")) from None


def ai_models(config):
    """I nomi dei modelli che il fornitore mette a disposizione con questa chiave."""
    kind, base = ai_base(config)
    path = "/v1/models?limit=1000" if kind == "anthropic" else "/models"
    data = http_json(base + path, ai_headers(kind, ai_key(config)), timeout=30)
    items = data.get("data") if isinstance(data, dict) else data
    names = [str(item.get("id")) for item in items or []
             if isinstance(item, dict) and item.get("id")]
    return names if kind == "anthropic" else sorted(names)


def ai_ask(config, question):
    """Manda la riga scritta (e nient'altro) al fornitore scelto; restituisce il testo della risposta."""
    kind, base = ai_base(config)
    headers = ai_headers(kind, ai_key(config))
    if kind == "anthropic":
        data = http_json(base + "/v1/messages", headers, {
            "model": config["model"],
            "max_tokens": 16000,
            "system": AI_SYSTEM,
            "messages": [{"role": "user", "content": question}],
        }, timeout=180)
        if data.get("stop_reason") == "refusal":
            raise AIError(tr("The model declined to answer this request"))
        return "".join(block.get("text", "") for block in data.get("content") or []
                       if isinstance(block, dict) and block.get("type") == "text")
    data = http_json(base + "/chat/completions", headers, {
        "model": config["model"],
        "messages": [{"role": "system", "content": AI_SYSTEM},
                     {"role": "user", "content": question}],
    }, timeout=180)
    try:
        content = data["choices"][0]["message"].get("content") or ""
    except (KeyError, IndexError, TypeError, AttributeError):
        raise AIError(tr("The service answered in a way I cannot read")) from None
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content
                          if isinstance(part, dict))
    return str(content)


def parse_suggestions(text):
    """Le coppie (comando, spiegazione) scritte dall'AI come righe CMD: e WHY:."""
    found = []
    for line in text.splitlines():
        line = line.strip().strip("`").strip()
        match = re.match(r"(?i)^(?:[-*]\s*|\d+[.)]\s*)?CMD:\s*(.+)$", line)
        if match:
            found.append([match.group(1).strip().strip("`").strip(), ""])
            continue
        match = re.match(r"(?i)^WHY:\s*(.+)$", line)
        if match and found and not found[-1][1]:
            found[-1][1] = match.group(1).strip()
    return [(command, why) for command, why in found if command][:3]


# --------------------------------------------------------------------------
# Una riga del pannello: un comando
# --------------------------------------------------------------------------


class CommandRow(Gtk.ListBoxRow):
    """Un comando nel pannello: un clic lo scrive nella riga della shell."""

    def __init__(self, panel, command, kind, note=""):
        super().__init__()
        self.panel = panel
        self.command = command
        self.kind = kind          # "recent", "favorite" oppure "guide"
        self.event_id = None
        self.tab_id = None
        self.search_text = (command + " " + note).lower()
        self.set_tooltip_text(f"{command.strip()} — {note}" if note
                              else command.strip())

        self.revealer = Gtk.Revealer()
        self.revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        self.revealer.set_transition_duration(380)
        self.add(self.revealer)

        self.box = Gtk.Box(spacing=8)
        self.box.set_border_width(6)
        self.revealer.add(self.box)

        # Lo stato: in attesa, in corso, riuscito, fallito (con dissolvenza).
        self.status_stack = Gtk.Stack()
        self.status_stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.status_stack.set_transition_duration(500)
        self.status_stack.set_valign(Gtk.Align.CENTER)
        self.status_stack.set_size_request(18, -1)
        self.spinner = Gtk.Spinner()
        for name, text in (("idle", "›"), ("ok", "✔"), ("bad", "✘")):
            label = Gtk.Label(label=text)
            label.get_style_context().add_class(name)
            self.status_stack.add_named(label, name)
        self.status_stack.add_named(self.spinner, "run")
        self.box.pack_start(self.status_stack, False, False, 0)

        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        texts.set_valign(Gtk.Align.CENTER)
        shown = " ⏎ ".join(part.strip() for part in command.strip().split("\n"))
        label = Gtk.Label(label=shown, xalign=0)
        label.set_ellipsize(Pango.EllipsizeMode.END)
        label.get_style_context().add_class("comando")
        texts.pack_start(label, False, False, 0)
        self.note = Gtk.Label(label=note, xalign=0)
        self.note.set_ellipsize(Pango.EllipsizeMode.END)
        self.note.get_style_context().add_class("nota")
        self.note.set_no_show_all(True)
        self.note.set_visible(bool(note))
        texts.pack_start(self.note, False, False, 0)
        self.box.pack_start(texts, True, True, 0)

        actions = Gtk.Box(spacing=0)
        actions.set_valign(Gtk.Align.CENTER)
        actions.get_style_context().add_class("azioni")
        if kind != "guide":
            self.star = icon_button("non-starred-symbolic", "")
            self.star.connect("clicked", lambda *_: panel.app.toggle_favorite(command))
            actions.pack_start(self.star, False, False, 0)
            self.update_star()
        else:
            self.star = None
        run = icon_button("media-playback-start-symbolic", tr("Run now"))
        run.connect("clicked", lambda *_: panel.owner.run_command(command))
        actions.pack_start(run, False, False, 0)
        self.box.pack_start(actions, False, False, 0)
        self.show_all()   # la riga resta chiusa finché non la si fa comparire

    def update_star(self):
        if self.star is None:
            return
        favorite = self.panel.app.is_favorite(self.command)
        self.star.set_image(Gtk.Image.new_from_icon_name(
            "starred-symbolic" if favorite else "non-starred-symbolic",
            Gtk.IconSize.BUTTON))
        self.star.set_tooltip_text(tr("Remove from favourites") if favorite
                                   else tr("Add to favourites"))

    def set_state(self, name, note=None, tooltip=None):
        if name == "run":
            self.spinner.start()
        else:
            self.spinner.stop()
        self.status_stack.set_visible_child_name(name)
        if note is not None:
            self.note.set_text(note)
            self.note.set_visible(bool(note))
        if tooltip:
            self.set_tooltip_text(tooltip)

    def appear(self, delay=0, flash=False):
        """La riga si apre scorrendo e compare in dissolvenza."""
        self.show_all()

        def reveal():
            self.revealer.set_reveal_child(True)
            play_class(self.box, "entra", 1000)
            if flash:
                play_class(self, "nuovo", 2400)
            return False

        if delay:
            GLib.timeout_add(delay, reveal)
        else:
            GLib.idle_add(reveal)

    def vanish(self):
        """La riga si richiude e poi sparisce."""
        self.revealer.set_reveal_child(False)
        GLib.timeout_add(self.revealer.get_transition_duration() + 30,
                         lambda: self.destroy() or False)


SPECIAL_DIRS = {
    "DESKTOP": GLib.UserDirectory.DIRECTORY_DESKTOP,
    "DOCUMENTS": GLib.UserDirectory.DIRECTORY_DOCUMENTS,
    "DOWNLOAD": GLib.UserDirectory.DIRECTORY_DOWNLOAD,
    "MUSIC": GLib.UserDirectory.DIRECTORY_MUSIC,
    "PICTURES": GLib.UserDirectory.DIRECTORY_PICTURES,
    "VIDEOS": GLib.UserDirectory.DIRECTORY_VIDEOS,
    "TEMPLATES": GLib.UserDirectory.DIRECTORY_TEMPLATES,
    "PUBLICSHARE": GLib.UserDirectory.DIRECTORY_PUBLIC_SHARE,
}
PLAIN_PATH = r"[\w.+/-]+"


def real_spelling(path):
    """Lo stesso percorso con maiuscole e minuscole come sono sul disco (lavori → Lavori).

    Si ferma al primo nome che non esiste o che non è chiaro quale sia.
    """
    if os.path.lexists(path):
        return path
    parts = path.strip("/").split("/")
    done = "/"
    for index, name in enumerate(parts):
        if not os.path.lexists(os.path.join(done, name)):
            try:
                same = [entry for entry in os.listdir(done) if entry.casefold() == name.casefold()]
            except OSError:
                same = []
            if len(same) != 1:
                return os.path.join(done, *parts[index:])
            name = same[0]
        done = os.path.join(done, name)
    return done


def localize_command(command, directory):
    """Adatta a questo computer il comando scritto dall'AI, che i nomi veri non li conosce.

    Mette il nome vero delle cartelle standard al posto di $(xdg-user-dir …) e
    corregge maiuscole e minuscole dei percorsi che esistono. Tutto qui sul
    computer: all'AI non viene mandato nessun nome di file.
    """
    home = os.path.expanduser("~")
    directory = directory or home

    def special(match):
        folder = SPECIAL_DIRS.get(match.group(1).upper())
        path = GLib.get_user_special_dir(folder) if folder is not None else None
        return path if path and re.fullmatch(PLAIN_PATH, path) else match.group(0)

    command = re.sub(r"\$\(\s*xdg-user-dir\s+(\w+)\s*\)", special, command)
    # Le virgolette attorno a un percorso semplice non servono più.
    command = re.sub(r'(?<!\S)"(/%s)"(?!\S)' % PLAIN_PATH, r"\1", command)

    def fix(word):
        tilde = word.startswith("~")
        absolute = tilde or word.startswith("/")
        path = os.path.normpath(home + word[1:] if tilde else os.path.join(directory, word))
        fixed = real_spelling(path)
        in_home = fixed == home or fixed.startswith(home + "/")
        if fixed == path and (tilde or not absolute or not in_home):
            return word                 # niente da correggere né da accorciare
        if not re.fullmatch(PLAIN_PATH, fixed):
            return word
        if in_home:
            result = "~" + fixed[len(home):]
        else:
            result = fixed if absolute else os.path.relpath(fixed, directory)
        return result + ("/" if word.endswith("/") and not result.endswith("/") else "")

    # Le parole che sono percorsi: cominciano con / o ~ oppure hanno una / dentro.
    command = re.sub(r"(?<!\S)(?:~(?=/|\s|$)|[\w.+-]+(?=/))?(?:/[\w.+-]*)*(?!\S)",
                     lambda match: fix(match.group(0)) if match.group(0) else "", command)
    # «cd nome»: anche un nome solo è una cartella.
    alone = re.fullmatch(r"(cd\s+)([\w.+][\w.+-]*)", command.strip())
    if alone:
        command = alone.group(1) + fix(alone.group(2))
    return command


# Gli editor che lavorano dentro il terminale; gli altri aprono una finestra loro.
TERMINAL_EDITORS = frozenset("nano pico micro vi vim nvim hx helix kak joe ne mcedit".split())
# Quelli che le impostazioni propongono, se sono installati: comando e nome da mostrare.
EDITORS = (
    ("gnome-text-editor", tr("Text Editor")), ("gedit", "gedit"), ("code", "Visual Studio Code"),
    ("codium", "VSCodium"), ("cursor", "Cursor"), ("zed", "Zed"), ("subl", "Sublime Text"),
    ("kate", "Kate"), ("mousepad", "Mousepad"), ("xed", "Xed"), ("pluma", "Pluma"),
    ("bbedit", "BBEdit"), ("nano", "nano"), ("micro", "micro"), ("vim", "Vim"), ("nvim", "Neovim"), ("hx", "Helix"),
)


def is_text_file(path):
    """Vero se il file si può aprire in un editor di testo (non è un'immagine, un PDF, un programma)."""
    try:
        with open(path, "rb") as f:
            data = f.read(4096)
    except OSError:
        return False
    if not data:
        return True
    if b"\0" in data:
        return False
    kind, _unsure = Gio.content_type_guess(path, data)
    if Gio.content_type_is_a(kind, "text/plain"):
        return True
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        return error.start >= len(data) - 4      # solo un carattere tagliato a metà in fondo
    return True


# --------------------------------------------------------------------------
# Il fondo «smerigliato»
# --------------------------------------------------------------------------
# Una finestra non può sfocare quello che ha dietro: lo può fare solo il
# desktop, e GNOME non lo offre. Il vetro smerigliato si imita allora con una
# copia molto sfocata dello sfondo del desktop, più una grana leggera.


def cache_dir():
    return os.path.join(GLib.get_user_cache_dir(), "conchiglia")


def wallpaper_path():
    """Il file che fa da sfondo al desktop, se c'è e si può leggere."""
    try:
        source = Gio.SettingsSchemaSource.get_default()
        if source is None or source.lookup("org.gnome.desktop.background", True) is None:
            return None
        settings = Gio.Settings.new("org.gnome.desktop.background")
        keys = ["picture-uri"]
        if source.lookup("org.gnome.desktop.interface", True) is not None and Gio.Settings.new(
                "org.gnome.desktop.interface").get_string("color-scheme") == "prefer-dark":
            keys.insert(0, "picture-uri-dark")
        for key in keys:
            path = Gio.File.new_for_uri(settings.get_string(key)).get_path()
            if path and os.path.isfile(path):
                return path
    except Exception:
        pass
    return None


def blur_line(values, radius):
    """La media mobile di una riga di numeri (ai bordi ripete l'ultimo valore)."""
    count = len(values)
    last = count - 1
    total = sum(values[min(last, max(0, i))] for i in range(-radius, radius + 1))
    width = 2 * radius + 1
    result = [0] * count
    for i in range(count):
        result[i] = total // width
        total += values[min(last, i + radius + 1)] - values[max(0, i - radius)]
    return result


def frosted_image():
    """Il percorso di una copia piccola e molto sfocata dello sfondo del desktop (None se non si può)."""
    path = wallpaper_path()
    if path is None:
        return None
    try:
        stamp = f"{path}:{os.stat(path).st_mtime_ns}".encode()
        target = os.path.join(cache_dir(), "vetro-" + hashlib.sha1(stamp).hexdigest()[:12] + ".png")
        if os.path.exists(target):
            return target
        picture = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 160, 160, True)
        width, height = picture.get_width(), picture.get_height()
        channels, stride = picture.get_n_channels(), picture.get_rowstride()
        data = picture.get_pixels()
        # Un piano per colore; tre passate di media, in orizzontale e in verticale,
        # danno una sfocatura morbida come quella di un vetro.
        planes = [[[data[y * stride + x * channels + c] for x in range(width)]
                   for y in range(height)] for c in range(3)]
        radius = max(4, width // 14)
        for _ in range(3):
            for plane in planes:
                for y in range(height):
                    plane[y] = blur_line(plane[y], radius)
                for x in range(width):
                    column = blur_line([plane[y][x] for y in range(height)], radius)
                    for y in range(height):
                        plane[y][x] = column[y]
        pixels = bytes(planes[c][y][x] for y in range(height) for x in range(width) for c in range(3))
        blurred = GdkPixbuf.Pixbuf.new_from_bytes(
            GLib.Bytes.new(pixels), GdkPixbuf.Colorspace.RGB, False, 8, width, height, width * 3)
        os.makedirs(cache_dir(), exist_ok=True)
        for name in os.listdir(cache_dir()):          # le copie di sfondi che non ci sono più
            if name.startswith("vetro-"):
                os.unlink(os.path.join(cache_dir(), name))
        blurred.savev(target, "png", [], [])
        return target
    except Exception:
        return None


def grain_image():
    """Il percorso di una piccola trama di puntini quasi trasparenti: la grana del vetro."""
    target = os.path.join(cache_dir(), "grana.png")
    if os.path.exists(target):
        return target
    try:
        size = 128
        noise = os.urandom(size * size)
        pixels = bytearray()
        for value in noise:
            shade = 255 if value & 1 else 0             # puntini chiari e scuri
            pixels += bytes((shade, shade, shade, (value >> 1) % 16))
        grain = GdkPixbuf.Pixbuf.new_from_bytes(
            GLib.Bytes.new(bytes(pixels)), GdkPixbuf.Colorspace.RGB, True, 8, size, size, size * 4)
        os.makedirs(cache_dir(), exist_ok=True)
        grain.savev(target, "png", [], [])
        return target
    except Exception:
        return None


def prompt_path(path, base=None):
    """Un percorso scritto come va scritto sul prompt: breve, e tra apici se serve."""
    home = os.path.expanduser("~")
    if base and (path == base or path.startswith(base.rstrip("/") + "/")):
        shown = os.path.relpath(path, base)
        if shown.startswith("-"):
            shown = "./" + shown
    elif path == home or path.startswith(home + "/"):
        shown = "~" + path[len(home):]
    else:
        shown = path
    if re.fullmatch(PLAIN_PATH, shown.lstrip("~")):
        return shown
    return shlex.quote(os.path.relpath(path, base) if shown != path and base and not shown.startswith("~")
                       else path)


def open_path(window, path, time=0):
    """Apre un file o una cartella con il programma che il sistema usa di solito."""
    if MAC:
        return mac.open_with_system(path)
    try:
        Gtk.show_uri_on_window(window, GLib.filename_to_uri(path, None), time or Gdk.CURRENT_TIME)
        return True
    except GLib.Error:
        return False


# --------------------------------------------------------------------------
# L'albero delle cartelle, a sinistra
# --------------------------------------------------------------------------


class FileTree(Gtk.Box):
    """Le cartelle e i file del posto in cui si trova la shell: la segue a ogni «cd»."""

    NAME, PATH, ICON, IS_DIR, LOADED, WEIGHT = range(6)

    def __init__(self, window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.owner = window
        self.app = window.get_application()
        self.root = None
        self.set_size_request(TREE_WIDTH, -1)
        self.get_style_context().add_class("albero")

        top = Gtk.Box(spacing=2)
        top.set_margin_top(8)
        top.set_margin_bottom(4)
        top.set_margin_start(6)
        top.set_margin_end(10)
        up = icon_button("go-up-symbolic", tr("Go up one folder"))
        up.connect("clicked", lambda *_: self.root and self.root != "/"
                   and self.go(os.path.dirname(self.root)))
        top.pack_start(up, False, False, 0)
        self.title = Gtk.Label(xalign=0)
        self.title.set_ellipsize(Pango.EllipsizeMode.START)
        self.title.set_max_width_chars(18)
        self.title.get_style_context().add_class("titolo")
        top.pack_start(self.title, True, True, 0)
        self.pack_start(top, False, False, 0)

        self.store = Gtk.TreeStore(str, str, str, bool, bool, int)
        self.view = Gtk.TreeView(model=self.store)
        self.view.set_headers_visible(False)
        self.view.set_search_column(self.NAME)
        self.view.set_level_indentation(4)
        column = Gtk.TreeViewColumn()
        icon = Gtk.CellRendererPixbuf()
        column.pack_start(icon, False)
        column.add_attribute(icon, "icon-name", self.ICON)
        text = Gtk.CellRendererText()
        text.set_property("ellipsize", Pango.EllipsizeMode.END)
        column.pack_start(text, True)
        column.add_attribute(text, "text", self.NAME)
        column.add_attribute(text, "weight", self.WEIGHT)
        self.view.append_column(column)
        self.view.connect("row-expanded", self.on_expanded)
        self.view.connect("row-activated", self.on_activated)
        self.view.connect("button-press-event", self.on_button)
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.add(self.view)
        self.scroller = scroller
        self.pack_start(scroller, True, True, 0)

        hint = Gtk.Label(label=tr("Double click: enter a folder · open a file"))
        hint.get_style_context().add_class("nota")
        hint.set_margin_bottom(8)
        hint.set_margin_start(8)
        hint.set_margin_end(8)
        hint.set_line_wrap(True)
        hint.set_max_width_chars(26)
        hint.set_justify(Gtk.Justification.CENTER)
        self.pack_start(hint, False, False, 0)

    # ---- riempire -------------------------------------------------------------

    def entries(self, path):
        hidden = self.app.state.get("nascosti", False)
        items = []
        try:
            with os.scandir(path) as found:
                for entry in found:
                    if not hidden and entry.name.startswith("."):
                        continue
                    try:
                        is_dir = entry.is_dir()
                    except OSError:
                        is_dir = False
                    items.append((entry.name, is_dir))
        except OSError:
            return None
        items.sort(key=lambda item: (not item[1], item[0].casefold()))
        return items

    def note(self, parent, text):
        self.store.append(parent, [text, "", "", False, True, 400])

    def fill(self, parent, path):
        items = self.entries(path)
        if items is None:
            self.note(parent, tr("(cannot read this folder)"))
            return
        if not items:
            self.note(parent, tr("(empty)"))
            return
        for name, is_dir in items[:TREE_LIMIT]:
            row = self.store.append(parent, [
                name, os.path.join(path, name),
                "folder-symbolic" if is_dir else "text-x-generic-symbolic",
                is_dir, not is_dir, 600 if is_dir else 400])
            if is_dir:
                self.note(row, "")        # segnaposto: la cartella si legge quando la si apre
        if len(items) > TREE_LIMIT:
            self.note(parent, tr("… and {} more").format(len(items) - TREE_LIMIT))

    def on_expanded(self, _view, row, _path):
        if self.store[row][self.LOADED]:
            return
        self.store[row][self.LOADED] = True
        placeholder = self.store.iter_children(row)
        self.fill(row, self.store[row][self.PATH])
        if placeholder is not None:
            self.store.remove(placeholder)

    def show_folder(self, path, refresh=False):
        """Mostra la cartella; `refresh` la rilegge anche se è la stessa (un comando può averla cambiata)."""
        if not path or (path == self.root and not refresh):
            return
        same = path == self.root
        opened = set()
        if same:
            self.view.map_expanded_rows(
                lambda _view, tree_path: opened.add(self.store[tree_path][self.PATH]))
        position = self.scroller.get_vadjustment().get_value()
        self.root = path
        home = os.path.expanduser("~")
        short = "~" + path[len(home):] if path == home or path.startswith(home + "/") else path
        self.title.set_text(short)
        self.title.set_tooltip_text(path)
        self.store.clear()
        self.fill(None, path)

        def reopen(parent):
            row = self.store.iter_children(parent)
            while row is not None:
                if self.store[row][self.IS_DIR] and self.store[row][self.PATH] in opened:
                    self.view.expand_row(self.store.get_path(row), False)
                    reopen(row)
                row = self.store.iter_next(row)

        if same:
            reopen(None)
            GLib.idle_add(lambda: self.scroller.get_vadjustment().set_value(position) or False)
        else:
            play_class(self.view, "appare", 450)

    # ---- usare ----------------------------------------------------------------

    def go(self, path):
        """Porta la shell in quella cartella: è lei a spostarsi, l'albero la segue."""
        tab = self.owner.current_tab()
        base = tab.directory() if tab is not None else None
        self.owner.run_command("cd " + prompt_path(path, base))

    def on_activated(self, _view, tree_path, _column):
        row = self.store[tree_path]
        if not row[self.PATH]:
            return
        if row[self.IS_DIR]:
            self.go(row[self.PATH])
        else:
            self.owner.edit_file(row[self.PATH])

    def on_button(self, view, event):
        if event.type != Gdk.EventType.BUTTON_PRESS or event.button != 3:
            return False
        found = view.get_path_at_pos(int(event.x), int(event.y))
        if not found:
            return False
        view.get_selection().select_path(found[0])
        row = self.store[found[0]]
        path, is_dir = row[self.PATH], row[self.IS_DIR]
        if not path:
            return True
        menu = Gtk.Menu()
        entries = []
        if is_dir:
            entries.append((tr("Go here"), lambda *_: self.go(path)))
        entries += [
            (tr("Open"), lambda *_: self.owner.edit_file(path)),
            (tr("Write the name on the prompt"),
             lambda *_: self.owner.insert_command(prompt_path(path, self.root) + " ")),
            (tr("Copy the path"), lambda *_: Gtk.Clipboard.get(
                Gdk.SELECTION_CLIPBOARD).set_text(path, -1)),
        ]
        for label, action in entries:
            item = Gtk.MenuItem(label=label)
            item.connect("activate", action)
            menu.append(item)
        menu.attach_to_widget(view)
        menu.show_all()
        menu.popup_at_pointer(event)
        return True


# --------------------------------------------------------------------------
# L'editor di testo, sopra il terminale
# --------------------------------------------------------------------------

EDITOR_LIMIT = 5 * 1024 * 1024     # oltre questa misura il file si apre con un altro programma
EDITOR_HEIGHT = 380                # di quanto la finestra si alza per fargli posto


class Document(Gtk.ScrolledWindow):
    """Un file aperto nell'editor."""

    def __init__(self, area, path, text, writable):
        super().__init__()
        self.area = area
        self.path = path
        self.writable = writable
        self.mtime = self.disk_time()
        self.undo, self.redo = [], []
        self.replaying = False
        self.last_edit = 0
        self.use_tabs = os.path.basename(path).lower() in ("makefile", "gnumakefile") \
            or bool(re.search(r"(?m)^\t", text))

        self.buffer = Gtk.TextBuffer()
        self.found = self.buffer.create_tag("trovato", background_rgba=area.found_color)
        self.view = Gtk.TextView(buffer=self.buffer)
        self.view.set_monospace(True)
        self.view.override_font(terminal_font())
        self.view.set_left_margin(14)
        self.view.set_right_margin(14)
        self.view.set_top_margin(8)
        self.view.set_bottom_margin(8)
        self.view.set_editable(writable)
        self.view.connect("key-press-event", self.on_key)
        self.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.add(self.view)

        self.replaying = True
        self.buffer.set_text(text)
        self.replaying = False
        self.buffer.set_modified(False)
        self.buffer.place_cursor(self.buffer.get_start_iter())
        self.buffer.connect("insert-text", self.on_insert)
        self.buffer.connect("delete-range", self.on_delete)
        self.buffer.connect("modified-changed", lambda *_: self.update_label())
        self.buffer.connect("notify::cursor-position", lambda *_: area.update_status())

        # L'etichetta della linguetta: nome (con un pallino se ci sono modifiche) e chiusura.
        self.header = Gtk.Box(spacing=6)
        self.label = Gtk.Label()
        self.header.pack_start(self.label, True, True, 0)
        close = icon_button("window-close-symbolic", tr("Close the file (Ctrl+W)"))
        close.connect("clicked", lambda *_: area.close(self))
        self.header.pack_start(close, False, False, 0)
        self.header.set_tooltip_text(path)
        self.header.show_all()
        self.update_label()
        self.show_all()

    def disk_time(self):
        try:
            return os.stat(self.path).st_mtime_ns
        except OSError:
            return None

    def modified(self):
        return self.buffer.get_modified()

    def update_label(self):
        name = os.path.basename(self.path)
        self.label.set_text(("● " if self.modified() else "") + name)

    def text(self):
        return self.buffer.get_text(self.buffer.get_start_iter(), self.buffer.get_end_iter(), True)

    # ---- annulla e ripeti ---------------------------------------------------------
    # GTK 3 non lo fa da solo: si tiene l'elenco di quello che è stato scritto e tolto.

    def on_insert(self, _buffer, where, text, _length):
        if not self.replaying:
            self.record("i", where.get_offset(), text)

    def on_delete(self, buffer, start, end):
        if not self.replaying:
            self.record("d", start.get_offset(), buffer.get_text(start, end, True))

    def record(self, kind, offset, text):
        self.redo.clear()
        now = GLib.get_monotonic_time()
        last = self.undo[-1] if self.undo else None
        # Le lettere scritte di fila si annullano insieme, una parola alla volta.
        if (last and kind == "i" and last[0] == "i" and len(text) == 1 and not text.isspace()
                and last[1] + len(last[2]) == offset and not last[2][-1].isspace()
                and now - self.last_edit < 2_000_000):
            last[2] += text
        else:
            self.undo.append([kind, offset, text])
            del self.undo[:-3000]
        self.last_edit = now

    def step(self, back):
        source, target = (self.undo, self.redo) if back else (self.redo, self.undo)
        if not source:
            return
        action = source.pop()
        kind, offset, text = action
        self.replaying = True
        start = self.buffer.get_iter_at_offset(offset)
        if (kind == "i") == back:        # annullare una scrittura, o ripetere una cancellazione
            self.buffer.delete(start, self.buffer.get_iter_at_offset(offset + len(text)))
            self.buffer.place_cursor(self.buffer.get_iter_at_offset(offset))
        else:
            self.buffer.insert(start, text)
            self.buffer.place_cursor(self.buffer.get_iter_at_offset(offset + len(text)))
        self.replaying = False
        target.append(action)
        self.view.scroll_mark_onscreen(self.buffer.get_insert())

    # ---- tasti ----------------------------------------------------------------------

    def on_key(self, view, event):
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        alt = bool(event.state & Gdk.ModifierType.MOD1_MASK)
        key = Gdk.keyval_name(Gdk.keyval_to_lower(event.keyval)) or ""
        area = self.area
        if command_key(event.state):
            if key in MAC_KEYS or key in ("comma", "q", "t", "n") or (ctrl and key == "f"):
                return area.owner.on_key(None, event)
            signal = {"c": "copy-clipboard", "x": "cut-clipboard", "v": "paste-clipboard"}.get(key)
            if signal:
                view.emit(signal)
                return True
            if key == "a":
                self.buffer.select_range(self.buffer.get_start_iter(), self.buffer.get_end_iter())
                return True
            ctrl = True                 # ⌘S, ⌘F, ⌘Z… come Ctrl sugli altri sistemi
        if key in ("F4", "F6", "F7", "F8", "F9", "F11") or (ctrl and key == "comma"):
            return area.owner.on_key(None, event)        # i tasti della finestra valgono anche qui
        if key == "Escape":
            area.owner.focus_terminal()
            return True
        if ctrl and not alt:
            if key == "s":
                area.save(self)
            elif key == "w":
                area.close(self)
            elif key == "f":
                area.start_search()
            elif key == "z":
                self.step(back=not shift)
            elif key == "y":
                self.step(back=False)
            else:
                return False
            return True
        if alt or not self.writable:
            return False
        if key in ("Return", "KP_Enter"):
            # A capo con lo stesso rientro della riga in cui si è.
            cursor = self.buffer.get_iter_at_mark(self.buffer.get_insert())
            line = self.buffer.get_iter_at_line(cursor.get_line())
            indent = re.match(r"[ \t]*", self.buffer.get_text(line, cursor, True)).group()
            self.buffer.begin_user_action()
            self.buffer.delete_selection(True, True)
            self.buffer.insert_at_cursor("\n" + indent)
            self.buffer.end_user_action()
            view.scroll_mark_onscreen(self.buffer.get_insert())
            return True
        if key == "Tab" and not shift and not self.use_tabs:
            self.buffer.begin_user_action()
            self.buffer.delete_selection(True, True)
            cursor = self.buffer.get_iter_at_mark(self.buffer.get_insert())
            self.buffer.insert_at_cursor(" " * (4 - cursor.get_line_offset() % 4))
            self.buffer.end_user_action()
            return True
        return False


class EditorArea(Gtk.Box):
    """I file aperti, uno per linguetta, con la riga per cercare e quella di stato."""

    def __init__(self, window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.owner = window
        self.get_style_context().add_class("editore")
        self.set_size_request(-1, 150)
        self.status_timer = 0

        self.notebook = Gtk.Notebook()
        self.notebook.set_show_border(False)
        self.notebook.set_scrollable(True)
        self.notebook.get_style_context().add_class("schede")
        self.notebook.connect("switch-page", lambda *_: GLib.idle_add(
            lambda: (self.update_status(), self.search_changed()) and False))
        self.pack_start(self.notebook, True, True, 0)

        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text(tr("Find in the file…  (Enter: next, Shift+Enter: previous)"))
        self.search.connect("search-changed", lambda *_: self.search_changed(jump=True))
        self.search.connect("key-press-event", self.on_search_key)
        self.search_revealer = Gtk.Revealer()
        self.search_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_UP)
        self.search_revealer.set_transition_duration(300)
        self.search.set_margin_start(10)
        self.search.set_margin_end(10)
        self.search.set_margin_top(4)
        self.search.set_margin_bottom(4)
        self.search_revealer.add(self.search)
        self.pack_start(self.search_revealer, False, False, 0)

        bar = Gtk.Box(spacing=12)
        bar.get_style_context().add_class("stato")
        self.status = Gtk.Label(xalign=0)
        self.status.set_ellipsize(Pango.EllipsizeMode.START)
        bar.pack_start(self.status, True, True, 0)
        self.hint = Gtk.Label(label=tr("Ctrl+S save · Ctrl+F find · Ctrl+Z undo · Ctrl+W close · Esc terminal"))
        self.hint.set_ellipsize(Pango.EllipsizeMode.END)
        bar.pack_start(self.hint, False, True, 0)
        self.position = Gtk.Label()
        bar.pack_start(self.position, False, False, 0)
        self.pack_start(bar, False, False, 0)
        self.apply_theme(current_theme())
        self.connect("destroy", self.on_destroyed)

    def on_destroyed(self, *_):
        if self.status_timer:
            GLib.source_remove(self.status_timer)
            self.status_timer = 0

    # ---- quali file -----------------------------------------------------------------

    def documents(self):
        return [self.notebook.get_nth_page(i) for i in range(self.notebook.get_n_pages())]

    def current(self):
        index = self.notebook.get_current_page()
        return self.notebook.get_nth_page(index) if index >= 0 else None

    def unsaved(self):
        return [doc for doc in self.documents() if doc.modified()]

    def open_file(self, path):
        """Apre il file (o lo crea al primo salvataggio). Falso se non è un file per questo editor."""
        path = os.path.abspath(path)
        for doc in self.documents():
            if doc.path == path:
                self.show_document(doc)
                return True
        text, writable = "", True
        if os.path.exists(path):
            try:
                if os.path.getsize(path) > EDITOR_LIMIT:
                    return False
                with open(path, encoding="utf-8", newline="") as f:
                    text = f.read()
            except (OSError, UnicodeDecodeError):
                return False
            writable = os.access(path, os.W_OK)
        doc = Document(self, path, text, writable)
        self.notebook.append_page(doc, doc.header)
        self.notebook.set_tab_reorderable(doc, True)
        self.show_document(doc)
        if not writable:
            self.say(tr("Read only: you cannot save this file."))
        elif not os.path.exists(path):
            self.say(tr("New file: it is created when you save."))
        return True

    def show_document(self, doc):
        self.owner.show_editor(True)
        self.notebook.set_current_page(self.notebook.page_num(doc))
        self.update_status()
        GLib.idle_add(lambda: doc.view.grab_focus() and False)

    def focus(self):
        doc = self.current()
        if doc is not None:
            doc.view.grab_focus()
        return doc is not None

    # ---- salvare e chiudere -----------------------------------------------------------

    def save(self, doc):
        if not doc.writable:
            self.say(tr("Read only: you cannot save this file."), error=True)
            return False
        on_disk = doc.disk_time()
        if doc.mtime is not None and on_disk is not None and on_disk != doc.mtime \
                and not self.owner.confirm(
                    tr("{} was changed by another program").format(os.path.basename(doc.path)),
                    tr("Saving will replace those changes with yours."), tr("Save anyway")):
            return False
        try:
            os.makedirs(os.path.dirname(doc.path), exist_ok=True)
            with open(doc.path, "w", encoding="utf-8", newline="") as f:
                f.write(doc.text())
        except OSError as error:
            self.say(tr("Cannot save: {}").format(error.strerror or error), error=True)
            return False
        doc.mtime = doc.disk_time()
        doc.buffer.set_modified(False)
        self.say(tr("Saved."))
        self.owner.sync_tree(refresh=True)
        return True

    def close(self, doc):
        """Chiude il file, chiedendo prima se ci sono modifiche. Falso se si è rinunciato."""
        if doc.modified():
            self.show_document(doc)
            answer = self.owner.ask_save([doc])
            if answer == "cancel" or (answer == "save" and not self.save(doc)):
                return False
        self.notebook.remove_page(self.notebook.page_num(doc))
        doc.destroy()
        if not self.documents():
            self.owner.show_editor(False)
        return True

    # ---- cercare ----------------------------------------------------------------------

    def start_search(self):
        doc = self.current()
        if doc is None:
            return
        bounds = doc.buffer.get_selection_bounds()
        if bounds and bounds[0].get_line() == bounds[1].get_line():
            self.search.set_text(doc.buffer.get_text(bounds[0], bounds[1], True))
        self.search_revealer.set_reveal_child(True)
        self.search.grab_focus()
        self.search_changed()

    def stop_search(self):
        self.search_revealer.set_reveal_child(False)
        doc = self.current()
        if doc is not None:
            doc.buffer.remove_tag(doc.found, doc.buffer.get_start_iter(), doc.buffer.get_end_iter())
            doc.view.grab_focus()

    def search_changed(self, jump=False):
        doc = self.current()
        if doc is None:
            return
        buffer = doc.buffer
        buffer.remove_tag(doc.found, buffer.get_start_iter(), buffer.get_end_iter())
        needle = self.search.get_text()
        if not needle or not self.search_revealer.get_reveal_child():
            return
        where, count = buffer.get_start_iter(), 0
        while count < 2000:
            match = where.forward_search(needle, Gtk.TextSearchFlags.CASE_INSENSITIVE, None)
            if match is None:
                break
            buffer.apply_tag(doc.found, match[0], match[1])
            where, count = match[1], count + 1
        self.say(tr("{} found").format(count) if count else tr("Not found"), error=not count)
        if jump and count:
            self.find_next(forward=True, from_start_of_selection=True)

    def find_next(self, forward=True, from_start_of_selection=False):
        doc = self.current()
        needle = self.search.get_text()
        if doc is None or not needle:
            return
        buffer = doc.buffer
        bounds = buffer.get_selection_bounds()
        cursor = buffer.get_iter_at_mark(buffer.get_insert())
        flags = Gtk.TextSearchFlags.CASE_INSENSITIVE
        if forward:
            start = bounds[0] if bounds and from_start_of_selection else (bounds[1] if bounds else cursor)
            match = start.forward_search(needle, flags, None) \
                or buffer.get_start_iter().forward_search(needle, flags, None)
        else:
            start = bounds[0] if bounds else cursor
            match = start.backward_search(needle, flags, None) \
                or buffer.get_end_iter().backward_search(needle, flags, None)
        if match:
            buffer.select_range(match[0], match[1])
            doc.view.scroll_to_mark(buffer.get_insert(), 0.15, False, 0, 0)

    def on_search_key(self, _entry, event):
        key = Gdk.keyval_name(event.keyval) or ""
        if key == "Escape":
            self.stop_search()
            return True
        if key in ("Return", "KP_Enter"):
            self.find_next(forward=not event.state & Gdk.ModifierType.SHIFT_MASK)
            return True
        return False

    # ---- riga di stato ------------------------------------------------------------------

    def update_status(self):
        doc = self.current()
        if doc is None:
            return
        if not self.status_timer:
            self.status.set_text(prompt_path(doc.path))
            self.status.get_style_context().remove_class("errore")
        cursor = doc.buffer.get_iter_at_mark(doc.buffer.get_insert())
        self.position.set_text(tr("Ln {}, Col {}").format(
            cursor.get_line() + 1, cursor.get_line_offset() + 1))

    def say(self, text, error=False):
        """Un messaggio breve nella riga di stato, al posto del nome del file."""
        if self.status_timer:
            GLib.source_remove(self.status_timer)
        self.status.set_text(text)
        context = self.status.get_style_context()
        if error:
            context.add_class("errore")
        else:
            context.remove_class("errore")
        self.status_timer = GLib.timeout_add(4000, self.say_done)

    def say_done(self):
        self.status_timer = 0
        self.update_status()
        return False

    def apply_theme(self, name):
        theme = THEMES.get(name, THEMES[DEFAULT_THEME])
        color = rgba(theme["accent"])
        color.alpha = 0.32
        for doc in self.documents():
            doc.found.set_property("background-rgba", color)
        self.found_color = color


# --------------------------------------------------------------------------
# Il pannello laterale dei comandi
# --------------------------------------------------------------------------


class Panel(Gtk.Box):
    def __init__(self, window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.owner = window
        self.app = window.get_application()
        self.rows_by_event = {}
        self.recent_rows = {}       # comando → riga
        self.seeded = False
        self.set_size_request(PANEL_WIDTH, -1)
        self.get_style_context().add_class("pannello")

        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text(tr("Search commands…"))
        self.search.set_margin_top(10)
        self.search.set_margin_start(10)
        self.search.set_margin_end(10)
        self.search.connect("search-changed", self.on_search)
        self.search.connect("stop-search", lambda *_: window.focus_terminal())
        self.pack_start(self.search, False, False, 0)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(360)
        switcher = Gtk.StackSwitcher()
        switcher.set_stack(self.stack)
        switcher.set_homogeneous(True)
        switcher.set_margin_top(8)
        switcher.set_margin_bottom(6)
        switcher.set_margin_start(10)
        switcher.set_margin_end(10)
        self.pack_start(switcher, False, False, 0)
        self.pack_start(self.stack, True, True, 0)

        self.recent = self.make_list(
            tr("Commands appear here\nas you run them."))
        self.stack.add_titled(self.scrolled(self.recent), "recenti", tr("Recent"))

        self.favorites = self.make_list(
            tr("No favourites yet.\nType one below, or press\nthe star next to a command."))
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        page.pack_start(self.scrolled(self.favorites), True, True, 0)
        self.new_favorite = Gtk.Entry()
        self.new_favorite.set_placeholder_text(tr("Add a command and press Enter"))
        self.new_favorite.set_icon_from_icon_name(
            Gtk.EntryIconPosition.SECONDARY, "list-add-symbolic")
        self.new_favorite.set_margin_top(6)
        self.new_favorite.set_margin_bottom(10)
        self.new_favorite.set_margin_start(10)
        self.new_favorite.set_margin_end(10)
        self.new_favorite.connect("activate", self.on_new_favorite)
        self.new_favorite.connect("icon-press", self.on_new_favorite)
        page.pack_start(self.new_favorite, False, False, 0)
        self.stack.add_titled(page, "preferiti", tr("Favourites"))

        self.guide = self.make_list("")
        self.stack.add_titled(self.scrolled(self.guide), "shell", "Shell")

        self.guide_shown = False
        self.stack.connect("notify::visible-child-name", self.on_page)

        hint = Gtk.Label(label=tr("Click writes the command on the prompt · ▶ runs it"))
        hint.get_style_context().add_class("nota")
        hint.set_margin_bottom(8)
        hint.set_line_wrap(True)
        hint.set_justify(Gtk.Justification.CENTER)
        self.pack_start(hint, False, False, 0)

        for command in self.app.favorites:
            row = CommandRow(self, command, "favorite")
            self.favorites.add(row)
            row.revealer.set_reveal_child(True)
        for command, note in GUIDE:
            self.guide.add(CommandRow(self, command, "guide", note))

    def make_list(self, placeholder):
        box = Gtk.ListBox()
        box.set_selection_mode(Gtk.SelectionMode.NONE)
        box.set_activate_on_single_click(True)
        box.set_filter_func(self.filter_row)
        box.connect("row-activated", lambda _box, row: row.command
                    and self.owner.insert_command(row.command))
        if placeholder:
            label = Gtk.Label(label=placeholder)
            label.set_justify(Gtk.Justification.CENTER)
            label.get_style_context().add_class("nota")
            label.set_margin_top(28)
            label.show()
            box.set_placeholder(label)
        return box

    @staticmethod
    def scrolled(child):
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.add(child)
        return scroller

    # ---- ricerca -----------------------------------------------------------

    def filter_row(self, row):
        needle = self.search.get_text().strip().lower()
        return not needle or needle in row.search_text

    def on_search(self, *_):
        for box in (self.recent, self.favorites, self.guide):
            box.invalidate_filter()

    # ---- comparsa a cascata -------------------------------------------------

    def cascade(self, box):
        for index, row in enumerate(box.get_children()):
            row.appear(delay=60 + 45 * min(index, 14))

    def seed(self):
        """La prima volta che il pannello si vede, i comandi recenti entrano uno dopo l'altro."""
        if self.seeded:
            return
        self.seeded = True
        # Dal più nuovo al più vecchio, sotto a quelli eseguiti nel frattempo.
        for command in reversed(recent_from_history()):
            if command not in self.recent_rows:
                row = CommandRow(self, command, "recent")
                self.recent_rows[command] = row
                self.recent.add(row)
        self.cascade(self.recent)

    def on_page(self, *_):
        if self.stack.get_visible_child_name() == "shell" and not self.guide_shown:
            self.guide_shown = True
            self.cascade(self.guide)

    # ---- comandi recenti, in diretta ----------------------------------------

    def command_started(self, tab, event_id, command):
        old = self.recent_rows.pop(command, None)
        if old is not None:
            self.forget(old)
            old.destroy()
        row = CommandRow(self, command, "recent")
        row.event_id = event_id
        row.tab_id = tab.tab_id
        row.set_state("run")
        self.recent_rows[command] = row
        self.rows_by_event[event_id] = row
        self.recent.prepend(row)
        row.appear(flash=True)
        rows = self.recent.get_children()
        for extra in rows[RECENT_LIMIT:]:
            self.recent_rows.pop(extra.command, None)
            self.forget(extra)
            extra.destroy()

    def command_finished(self, event_id, status, duration):
        row = self.rows_by_event.pop(event_id, None)
        if row is None:
            return
        note = format_duration(duration) if duration >= 1 else ""
        if status == 0:
            row.set_state("ok", note, row.command.strip())
        else:
            text = tr("exit {}").format(status) + (f" · {note}" if note else "")
            row.set_state("bad", text, f"{row.command.strip()} — {text}")

    def tab_closed(self, tab):
        """I comandi rimasti a metà in una scheda chiusa smettono di girare."""
        for event_id, row in list(self.rows_by_event.items()):
            if row.tab_id == tab.tab_id:
                row.set_state("idle")
                del self.rows_by_event[event_id]

    def forget(self, row):
        if row.event_id is not None:
            self.rows_by_event.pop(row.event_id, None)

    # ---- preferiti ----------------------------------------------------------

    def on_new_favorite(self, *_):
        command = self.new_favorite.get_text().strip()
        if not command:
            return
        self.new_favorite.set_text("")
        if self.app.is_favorite(command):
            for row in self.favorites.get_children():
                if row.command == command:
                    play_class(row, "nuovo", 2400)
        else:
            self.app.toggle_favorite(command)

    def favorites_changed(self, command, added):
        if added:
            row = CommandRow(self, command, "favorite")
            self.favorites.add(row)
            row.appear(flash=True)
        else:
            for row in self.favorites.get_children():
                if row.command == command:
                    row.vanish()
        for row in self.recent.get_children():
            if row.command == command:
                row.update_star()

# --------------------------------------------------------------------------
# Una scheda: un terminale con dentro la shell
# --------------------------------------------------------------------------


class Tab(Gtk.Overlay):
    def __init__(self, window, tab_id, directory=None):
        super().__init__()
        self.owner = window
        self.tab_id = tab_id
        self.child_pid = None
        self.title = TITLE
        self.theme = THEMES[DEFAULT_THEME]
        self.effects = []           # gli effetti in corso, appoggiati sopra il terminale
        self.rects = {}             # riquadro di un effetto → dove va (x, y, larghezza, altezza)
        self.ticking = 0
        self.sweep = None           # lo sfondo della riga dell'ultimo comando
        self.runline = None         # la linea che scorre mentre un comando lavora
        self.tile = None            # il riquadro che la contiene nella vista affiancata
        self.ai_waiting = None      # la richiesta all'AI in corso, se c'è
        self.ai_line = None         # la linea che scorre mentre l'AI pensa
        self.toast_timer = 0
        self.shell = "conchiglia"   # quale shell c'è dentro: quella di Conchiglia o una ospitata
        self.running = False        # shell ospitata: tra «start» ed «end»
        self.started = 0            # … e quando è arrivato «start»
        self.event_seq = 0
        self.held = []              # … messaggi in attesa che lo schermo mostri il comando
        self.held_timer = 0
        self.ai_text = None         # … la proposta dell'AI rimasta sul prompt
        self.spot = None            # … dove sta sullo schermo il comando che parte
        self.get_style_context().add_class("scheda")

        term = self.term = Vte.Terminal()
        term.set_size(100, 30)
        term.set_font(terminal_font())
        term.set_scrollback_lines(10000)
        term.set_scroll_on_keystroke(True)
        term.set_scroll_on_output(False)
        term.set_mouse_autohide(True)
        term.set_audible_bell(False)
        term.set_bold_is_bright(False)
        term.set_allow_hyperlink(True)
        term.set_cursor_shape(Vte.CursorShape.IBEAM)
        try:
            for pattern in (URL_PATTERN, PATH_PATTERN):
                regex = Vte.Regex.new_for_match(pattern, -1, PCRE2_MULTILINE)
                tag = term.match_add_regex(regex, 0)
                term.match_set_cursor_name(tag, "pointer")
        except Exception:
            pass
        term.connect("window-title-changed", self.on_title)
        term.connect("child-exited", self.on_child_exited)
        term.connect("key-press-event", window.on_key)
        term.connect("button-press-event", window.on_button)
        term.connect("focus-in-event", lambda *_: window.tab_focused(self))
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_propagate_natural_width(True)
        scroller.set_propagate_natural_height(True)
        scroller.add(term)
        self.add(scroller)
        self.connect("get-child-position", self.on_child_position)

        # Il biglietto in basso: quello che l'AI ha da dire, senza un'altra finestra.
        self.toast = Gtk.Label()
        self.toast.set_line_wrap(True)
        self.toast.set_max_width_chars(70)
        self.toast.set_justify(Gtk.Justification.CENTER)
        self.toast.get_style_context().add_class("biglietto")
        self.toast_revealer = Gtk.Revealer()
        self.toast_revealer.set_transition_type(Gtk.RevealerTransitionType.CROSSFADE)
        self.toast_revealer.set_transition_duration(450)
        self.toast_revealer.set_halign(Gtk.Align.CENTER)
        self.toast_revealer.set_valign(Gtk.Align.END)
        self.toast_revealer.set_margin_bottom(18)
        self.toast_revealer.add(self.toast)
        self.add_overlay(self.toast_revealer)
        self.set_overlay_pass_through(self.toast_revealer, True)
        self.connect("destroy", lambda *_: self.hush())

        # L'etichetta della scheda: rotellina mentre gira un comando, nome, chiusura.
        self.header = Gtk.Box(spacing=6)
        self.spinner = Gtk.Spinner()
        self.spinner.set_no_show_all(True)
        self.header.pack_start(self.spinner, False, False, 0)
        self.label = Gtk.Label(label="~")
        self.label.set_ellipsize(Pango.EllipsizeMode.START)
        self.label.set_width_chars(8)
        self.label.set_max_width_chars(22)
        self.header.pack_start(self.label, True, True, 0)
        close = icon_button("window-close-symbolic", tr("Close tab (Ctrl+Shift+W)"))
        close.connect("clicked", lambda *_: window.close_tab(self, ask=True))
        self.header.pack_start(close, False, False, 0)
        self.header.show_all()

        self.apply_theme(current_theme())
        self.start_shell(directory)

    # ---- la shell dentro la scheda -------------------------------------------

    def start_shell(self, directory):
        app = self.owner.get_application()
        env = [f"CONCHIGLIA_SCHEDA={self.tab_id}"]
        kind = app.shell_kind()
        argv, extra = app.hosted_command(kind)
        if argv:                # una shell ospitata: parla attraverso la fifo
            self.shell = kind
            env += [f"CONCHIGLIA_FIFO={app.fifo_path}", "CONCHIGLIA_EVENTI=", *extra]
        else:
            argv = find_shell()
            if not argv:
                self.term.feed(
                    tr("Cannot find the «conchiglia» command.\r\nIt should be in ~/.local/bin/conchiglia.\r\n").encode())
                return
            if app.socket_path:
                env.append(f"CONCHIGLIA_EVENTI={app.socket_path}")
        if not directory or not os.path.isdir(directory):
            directory = os.path.expanduser("~")
        try:
            self.term.spawn_async(
                Vte.PtyFlags.DEFAULT, directory, mac.outside(argv) if MAC else argv, env,
                GLib.SpawnFlags.DEFAULT, None, None, -1, None,
                self.on_spawned)
        except Exception as error:
            self.term.feed((tr("Cannot start the shell: {}").format(error) + "\r\n").encode())

    def on_spawned(self, term, pid, error, *_):
        if error is not None or pid in (None, -1):
            message = error.message if error is not None else tr("unknown error")
            self.term.feed((tr("Cannot start the shell: {}").format(message) + "\r\n").encode())
            return
        self.child_pid = pid
        import fcntl, struct, termios, time
        t0 = time.monotonic()
        fd = term.get_pty().get_fd()
        def log(*what):
            print(f"{time.monotonic() - t0:6.2f}", self.tab_id, *what, file=sys.stderr, flush=True)
        def state():
            out = []
            for name, code in (("OUTQ", 0x40047473), ("NREAD", 0x4004667f)):
                try:
                    out.append((name, struct.unpack("i", fcntl.ioctl(fd, code, b"\0" * 4))[0]))
                except OSError as e:
                    out.append((name, str(e)))
            p = select.poll(); p.register(fd, 0x1 | 0x2 | 0x10 | 0x8)
            try:
                a = termios.tcgetattr(fd)[:4]
            except Exception as e:
                a = e
            log("select", bool(select.select([fd], [], [], 0)[0]), "poll", p.poll(0), out, "attr", a)
            return False
        def step(name, run):
            def go():
                state()
                try:
                    log("==", name, run())
                except Exception as e:
                    log("==", name, "error", e)
                GLib.timeout_add(700, state)
                return False
            return go
        term.connect("contents-changed", lambda *_: log("contents-changed"))
        log("spawned", fd)
        if self.tab_id == 1:
            GLib.timeout_add(16500, lambda: self.owner.new_tab() and False)
        self.connect("map", lambda *_: log("map"))
        term.connect("realize", lambda *_: log("realize"))
        state()
        for ms in (100, 300, 1000, 2000):
            GLib.timeout_add(ms, state)
        for ms, name, run in (
                (4000, "tcflow on", lambda: termios.tcflow(fd, termios.TCOON)),
                (6000, "resize", lambda: fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 29, 99, 0, 0))),
                (8000, "watch", lambda: term.watch_child(pid)),
                (10000, "TIOCSTART", lambda: fcntl.ioctl(fd, 0x2000746e)),
                (12000, "read", lambda: os.read(fd, 4000)),
                (14000, "write", lambda: term.feed_child(b" "))):
            GLib.timeout_add(ms, step(name, run))

    def on_child_exited(self, term, status):
        self.child_pid = None
        GLib.idle_add(lambda: self.owner.close_tab(self) or False)

    def command_running(self):
        """Vero se in primo piano c'è un comando e non la shell in attesa."""
        if not self.child_pid:
            return False
        try:
            return os.tcgetpgrp(self.term.get_pty().get_fd()) != self.child_pid
        except Exception:
            return False

    def directory(self):
        """La cartella in cui si trova adesso la shell di questa scheda."""
        if MAC:
            return mac.process_directory(self.child_pid) if self.child_pid else None
        try:
            return os.readlink(f"/proc/{self.child_pid}/cwd")
        except (OSError, TypeError):
            return None

    def cursor_row(self):
        return self.term.get_cursor_position()[1]

    def text_from(self, first_row):
        """Il testo della scheda dalla riga indicata fino al cursore."""
        last = self.cursor_row()
        result = self.term.get_text_range_format(
            Vte.Format.TEXT, max(0, first_row), 0, last,
            self.term.get_column_count())
        text = result[0] if isinstance(result, tuple) else result
        lines = [line.rstrip() for line in (text or "").splitlines()]
        while lines and not lines[-1]:
            lines.pop()
        return "\n".join(lines)[-30000:]

    def row_text(self, row):
        result = self.term.get_text_range_format(
            Vte.Format.TEXT, row, 0, row, self.term.get_column_count())
        text = result[0] if isinstance(result, tuple) else result
        return (text or "").rstrip("\n")

    def find_command(self, command, lowest=None, anywhere=False):
        """Dove si legge sullo schermo il comando appena dato: (prima riga, ultima riga, celle), o None.

        Serve con le shell ospitate: non si sa quanto è lungo il loro prompt, e
        il testo del comando arriva dalla cronologia, che non sempre lo registra.
        """
        needle = command.strip()
        if not needle or "\n" in needle:
            return None
        newest = self.command_row()
        # Di solito è la riga sopra il cursore; se si guarda in ritardo (lowest)
        # il comando può avere già scritto, e lo si cerca a partire da più su.
        oldest = newest if lowest is None else max(0, lowest, newest - 40)
        for last in range(oldest, newest + 1):
            text = ""
            for first in range(last, max(-1, last - 12), -1):
                text = self.row_text(first) + text
                shown = text.rstrip()
                if anywhere:            # un prompt può scrivere anche a destra del comando
                    at = shown.rfind(needle)
                elif shown == needle or shown.endswith(" " + needle):    # dopo il prompt, in fondo
                    at = len(shown) - len(needle)
                else:
                    at = -1
                if at >= 0:
                    cells = cell_width(shown[:at + len(needle)]) if first == last \
                        else self.term.get_column_count()
                    return first, last, cells
        return None

    def command_row(self):
        """La riga su cui finisce il comando appena dato: quella del cursore, o quella sopra se è già andato a capo."""
        column, row = self.term.get_cursor_position()
        return row - (0 if column > 0 else 1)

    def title_from_directory(self):
        """Per una shell ospitata che non dà un titolo alla scheda: il nome della cartella."""
        if self.term.get_window_title():
            return
        folder = self.directory() or ""
        home = os.path.expanduser("~")
        if folder == home or folder.startswith(home + "/"):
            folder = "~" + folder[len(home):]
        title = folder or TITLE
        if title == self.title:
            return
        self.title = title
        self.label.set_text(os.path.basename(folder) or folder or "~")
        self.header.set_tooltip_text(title)
        self.owner.tab_title_changed(self)

    def set_busy(self, busy):
        self.spinner.set_visible(busy)
        if busy:
            self.spinner.start()
        else:
            self.spinner.stop()

    # ---- l'AI sul prompt ---------------------------------------------------------

    def say(self, text, error=False, seconds=7):
        """Mostra un biglietto in basso; sparisce da solo (seconds=0: resta finché non lo si toglie)."""
        if self.toast_timer:
            GLib.source_remove(self.toast_timer)
            self.toast_timer = 0
        self.toast.set_text(text)
        context = self.toast.get_style_context()
        if error:
            context.add_class("errore")
        else:
            context.remove_class("errore")
        self.toast_revealer.set_reveal_child(True)
        if seconds:
            self.toast_timer = GLib.timeout_add(int(seconds * 1000), self.hush)

    def hush(self):
        if self.toast_timer:
            GLib.source_remove(self.toast_timer)
            self.toast_timer = 0
        self.toast_revealer.set_reveal_child(False)
        return False

    def think(self, thinking):
        """Accende o spegne la linea che scorre in alto mentre l'AI prepara il comando."""
        if thinking:
            self.say(tr("✦ The AI is writing the command…"), seconds=0)
            self.ai_line = self.add_effect("runline", stop=None)
            if self.ai_line is not None:
                for box in self.ai_line["parts"]:
                    box.get_style_context().add_class("pensa")
            return
        self.hush()
        if self.alive(self.ai_line):
            self.ai_line["stop"] = GLib.get_monotonic_time() / 1000
        self.ai_line = None

    # ---- aspetto ---------------------------------------------------------------

    def apply_theme(self, name):
        theme = THEMES.get(name, THEMES[DEFAULT_THEME])
        changed = theme is not self.theme
        self.theme = theme
        if changed and self.get_realized():
            self.add_effect("veil", row=None, duration=650)   # i colori nuovi entrano in dissolvenza
        term = self.term
        term.set_colors(rgba(theme["fg"]), rgba(theme["bg"]),
                        [rgba(c) for c in theme["palette"]])
        term.set_color_cursor(rgba(theme["cursor"]))
        term.set_color_cursor_foreground(rgba(theme["bg"]))
        term.set_color_highlight(rgba(theme["select"]))
        term.set_color_highlight_foreground(rgba(theme["palette"][15]))
        # Con la finestra traslucida il terminale non dipinge il suo sfondo:
        # lo fa la finestra, una volta sola, e il testo resta pieno.
        try:
            term.set_clear_background(self.owner.get_application().opacity() >= 0.995)
        except AttributeError:
            pass


    # ---- effetti sopra il terminale ------------------------------------------------------
    # Ogni effetto è fatto di riquadri colorati appoggiati sopra il terminale, che
    # lasciano passare mouse e tastiera: a ogni fotogramma se ne cambiano
    # posizione, larghezza e trasparenza. I colori stanno nel foglio di stile.

    PARTS = {"veil": ("velo",), "sweep": ("riempimento",), "runline": ("linea", "bagliore")}

    def effects_on(self):
        return self.owner.get_application().effects_on()

    def alive(self, effect):
        return effect is not None and any(e is effect for e in self.effects)

    def add_effect(self, kind, **fields):
        if not self.effects_on():
            return None
        if kind == "veil" and self.owner.get_application().opacity() < 0.995:
            return None     # il velo è opaco: su uno sfondo traslucido si vedrebbe come una macchia
        now = GLib.get_monotonic_time() / 1000
        effect = dict(fields, kind=kind, t0=now, parts=[])
        for name in self.PARTS[kind]:
            box = Gtk.Box()
            box.get_style_context().add_class(name)
            box.set_opacity(0)
            self.add_overlay(box)
            self.set_overlay_pass_through(box, True)
            box.show()
            effect["parts"].append(box)
        self.effects.append(effect)
        while len(self.effects) > 12:
            self.drop_effect(self.effects[0])
        self.update_effect(effect, now)
        self.queue_allocate()
        if not self.ticking:
            self.ticking = self.add_tick_callback(self.on_tick)
        return effect

    def drop_effect(self, effect):
        self.effects = [e for e in self.effects if e is not effect]
        for box in effect["parts"]:
            self.rects.pop(box, None)
            box.destroy()
        effect["parts"] = []

    def place(self, box, x, y, width, height, opacity):
        shown = width >= 1 and height >= 1 and opacity > 0.003
        self.rects[box] = (int(x), int(y), max(1, int(width)), max(1, int(height)))
        box.set_opacity(min(1.0, opacity) if shown else 0)

    def on_child_position(self, _overlay, widget, allocation):
        rect = self.rects.get(widget)
        if rect is None:
            return False
        allocation.x, allocation.y, allocation.width, allocation.height = rect
        return True

    def row_y(self, row):
        """La posizione verticale, dentro la scheda, di una riga del terminale."""
        first = int(self.term.get_vadjustment().get_value())
        padding = self.term.get_style_context().get_padding(Gtk.StateFlags.NORMAL)
        origin = self.term.translate_coordinates(self, 0, 0) or (0, 0)
        return origin[-1] + padding.top + (row - first) * self.term.get_char_height()

    def command_started(self, command):
        """Il comando parte: la sua riga si riempie di colore e l'output arriva in dissolvenza."""
        if not self.effects_on():
            return
        column, row = self.term.get_cursor_position()
        first_output = row + (1 if column > 0 else 0)     # la riga su cui scriverà il comando
        columns = max(1, self.term.get_column_count())
        lines = command.split("\n") or [""]
        widths = [cell_width(line) + 2 for line in lines]  # il «❯ » davanti
        rows = sum(max(1, math.ceil(width / columns)) for width in widths)
        first, cells = first_output - rows, min(columns, max(widths)) if rows == len(lines) else columns
        if self.shell != "conchiglia":      # il prompt non è il nostro: lo si è cercato sullo schermo
            spot, self.spot = self.spot, None
            first, last, cells = spot or (first_output - len(lines), first_output - 1, columns)
            first_output = last + 1
        if self.alive(self.sweep) and self.sweep["release"] is None:
            self.sweep["release"] = GLib.get_monotonic_time() / 1000   # quello di prima lascia il posto
        self.sweep = self.add_effect(
            "sweep", first=first, last=first_output - 1, cells=cells,
            release=None, failed=None, flash=False)
        self.add_effect("veil", row=first_output, duration=VEIL_OUTPUT)
        self.runline = self.add_effect("runline", stop=None)

    def command_finished(self, status):
        """Il comando è finito: il prompt nuovo entra in dissolvenza; se è fallito, il colore diventa rosso."""
        now = GLib.get_monotonic_time() / 1000
        if self.alive(self.runline):
            self.runline["stop"] = now
            self.runline["parts"][0].get_style_context().add_class(
                "fallita" if status else "riuscita")
        self.runline = None
        if not self.effects_on():
            return
        if status != 0 and self.sweep is not None:
            if not self.alive(self.sweep):      # era già sparito: la riga lampeggia di rosso
                self.sweep = self.add_effect(
                    "sweep", first=self.sweep["first"], last=self.sweep["last"],
                    cells=self.sweep["cells"], release=None, failed=None, flash=True)
            if self.sweep is not None:
                self.sweep["failed"] = now
                self.sweep["parts"][0].get_style_context().add_class("fallito")
        column, row = self.term.get_cursor_position()
        self.add_effect("veil", row=row + (1 if column > 0 else 0), duration=VEIL_PROMPT)

    def effect_over(self, effect, now):
        age = now - effect["t0"]
        kind = effect["kind"]
        if kind == "veil":
            return age >= effect["duration"]
        if kind == "sweep":
            if effect["failed"] is not None:
                return now - effect["failed"] >= 1300
            start = effect["release"] if effect["release"] is not None \
                else effect["t0"] + SWEEP_FILL + SWEEP_HOLD
            return now - start >= SWEEP_FADE
        return effect["stop"] is not None and now - effect["stop"] >= 900

    def update_effect(self, effect, now):
        age = now - effect["t0"]
        kind = effect["kind"]
        width, height = self.get_allocated_width(), self.get_allocated_height()
        origin = self.term.translate_coordinates(self, 0, 0) or (0, 0)
        if kind == "veil":
            top = 0 if effect["row"] is None else max(0, self.row_y(effect["row"]))
            self.place(effect["parts"][0], 0, top, width, height - top,
                       1 - smooth(age / effect["duration"]))
        elif kind == "sweep":
            top, bottom = self.row_y(effect["first"]), self.row_y(effect["last"] + 1)
            padding = self.term.get_style_context().get_padding(Gtk.StateFlags.NORMAL)
            cell = self.term.get_char_width()
            left = origin[0] + max(0, padding.left - 8)
            full = min(width - left - 6, (effect["cells"] + 1) * cell + 16)
            # Parte veloce e frena in modo esponenziale.
            reach = full * (1.0 if effect["flash"] else ease_out_expo(age / SWEEP_FILL))
            if effect["failed"] is not None:
                opacity = 1 - smooth((now - effect["failed"] - 350) / 950)
            else:
                start = effect["release"] if effect["release"] is not None \
                    else effect["t0"] + SWEEP_FILL + SWEEP_HOLD
                opacity = 1 - smooth((now - start) / SWEEP_FADE)
            if bottom <= 0 or top >= height:
                opacity = 0
            self.place(effect["parts"][0], left, top, reach, bottom - top, opacity)
        else:
            line, glow = effect["parts"]
            shown = smooth((age - RUNLINE_DELAY) / 400)
            top = origin[-1]
            if effect["stop"] is not None:
                # Un comando istantaneo non fa in tempo a mostrare la linea.
                seen = effect["stop"] - effect["t0"] > RUNLINE_DELAY + 120
                shown = (1 - smooth((now - effect["stop"]) / 900)) if seen else 0
                self.place(glow, 0, top, 1, 2, 0)
            else:
                span = width * 0.3
                head = ((age / 2400) % 1.0) * (width + span) - span
                self.place(glow, head, top, span, 2, shown)
            self.place(line, 0, top, width, 2, shown)

    def on_tick(self, _widget, clock):
        now = clock.get_frame_time() / 1000
        for effect in list(self.effects):
            if self.effect_over(effect, now):
                self.drop_effect(effect)
            else:
                self.update_effect(effect, now)
        self.queue_allocate()
        if not self.effects:
            self.ticking = 0
            return False
        return True

    def on_title(self, term):
        self.title = term.get_window_title() or TITLE
        short = self.title
        if short.endswith(" · conchiglia"):
            short = short[:-len(" · conchiglia")]
        if self.shell != "conchiglia":      # «utente@computer: cartella»: sulla scheda basta la cartella
            short = re.sub(r"^[^\s@:]+@[^\s@:]+:\s*(?=\S)", "", short)
        self.label.set_text(short or "~")
        self.header.set_tooltip_text(self.title)
        self.owner.tab_title_changed(self)

    def zoom(self, factor):
        scale = 1.0 if factor is None else self.term.get_font_scale() * factor
        self.term.set_font_scale(min(3.0, max(0.5, scale)))


# --------------------------------------------------------------------------
# La finestra: barra, schede e pannello
# --------------------------------------------------------------------------


class Window(Gtk.ApplicationWindow):
    def __init__(self, app, directory=None):
        super().__init__(application=app, title=TITLE)
        self.get_style_context().add_class("conchiglia")
        # Serve un canale alfa per poter rendere traslucido lo sfondo.
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None and screen.is_composited():
            self.set_visual(visual)
        self.panel_widened = 0     # di quanti punti il pannello ha allargato la finestra
        self.tree_widened = 0      # e di quanti l'albero delle cartelle
        self.editor_grown = 0      # di quanti punti l'editor ha alzato la finestra
        # La vista affiancata: tutte le schede insieme, una accanto all'altra.
        self.side_by_side = False
        self.tiled = []            # le schede affiancate, nell'ordine in cui si vedono
        self.active = None         # quella che ha la tastiera
        self.moving = False        # vero mentre le schede passano da una vista all'altra
        self.tile_unit = (0, 0)    # quanto era grande il terminale prima di affiancare
        self.tile_base = None      # (larghezza, altezza, pannelli, editor) prima di affiancare

        self.bar = Gtk.HeaderBar(show_close_button=True, title=TITLE)
        self.bar.get_style_context().add_class("conchiglia")
        if MAC:
            self.bar.set_decoration_layout("close,minimize,maximize:")
        new_tab = icon_button("tab-new-symbolic", tr("New tab (Ctrl+Shift+T)"))
        new_tab.connect("clicked", lambda *_: self.new_tab())
        self.bar.pack_start(new_tab)
        self.tile_button = Gtk.ToggleButton()
        self.tile_button.set_image(Gtk.Image.new_from_icon_name(
            "view-dual-symbolic", Gtk.IconSize.BUTTON))
        self.tile_button.set_relief(Gtk.ReliefStyle.NONE)
        self.tile_button.set_tooltip_text(tr("Side by side: all the terminals at once (F8)"))
        self.tile_button.set_focus_on_click(False)
        self.bar.pack_start(self.tile_button)
        self.tree_button = Gtk.ToggleButton()
        self.tree_button.set_image(Gtk.Image.new_from_icon_name(
            "folder-symbolic", Gtk.IconSize.BUTTON))
        self.tree_button.set_relief(Gtk.ReliefStyle.NONE)
        self.tree_button.set_tooltip_text(tr("Folder tree (F6)"))
        self.tree_button.set_focus_on_click(False)
        self.bar.pack_start(self.tree_button)
        self.panel_button = Gtk.ToggleButton()
        self.panel_button.set_image(Gtk.Image.new_from_icon_name(
            "view-list-symbolic", Gtk.IconSize.BUTTON))
        self.panel_button.set_relief(Gtk.ReliefStyle.NONE)
        self.panel_button.set_tooltip_text(tr("Command panel (F9)"))
        self.panel_button.set_focus_on_click(False)
        self.bar.pack_end(self.panel_button)
        settings = icon_button("emblem-system-symbolic", tr("Settings (Ctrl+,)"))
        settings.connect("clicked", lambda *_: self.open_settings())
        self.bar.pack_end(settings)
        # L'AI sul prompt: accesa, quello che si scrive a parole diventa un comando.
        self.ai_button = Gtk.ToggleButton(label="✦ AI")
        self.ai_button.set_relief(Gtk.ReliefStyle.NONE)
        self.ai_button.set_focus_on_click(False)
        self.ai_button.get_style_context().add_class("assistente")
        self.ai_button.set_tooltip_text(tr(
            "AI on the prompt (F7): write what you want in plain words and press Enter, "
            "the command is written for you. Right-click for the settings."))
        self.ai_button.set_active(bool(app.state.get("ai")) and ai_ready(app.ai_config))
        self.ai_button.connect("toggled", self.on_ai_toggled)
        self.ai_button.connect("button-press-event", lambda _button, event:
                               event.button == 3 and (app.open_ai_settings(self) or True))
        self.bar.pack_end(self.ai_button)
        self.ai_badge = Gtk.Button(label="⇄ AI")
        self.ai_badge.set_relief(Gtk.ReliefStyle.NONE)
        self.ai_badge.set_focus_on_click(False)
        self.ai_badge.get_style_context().add_class("collegata")
        self.ai_badge.set_no_show_all(True)
        self.ai_badge.connect("clicked", self.on_ai_badge)
        self.bar.pack_end(self.ai_badge)
        self.set_titlebar(self.bar)

        # La barra con cui si dà o si nega un permesso a un'AI collegata.
        # I pulsanti non prendono la tastiera: un Invio scritto nel terminale
        # non può dare un consenso per sbaglio.
        self.requests = []
        self.ask_title = Gtk.Label(xalign=0)
        self.ask_title.set_line_wrap(True)
        self.ask_title.get_style_context().add_class("titolo")
        self.ask_detail = Gtk.Label(xalign=0)
        self.ask_detail.set_line_wrap(True)
        self.ask_detail.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.ask_detail.set_selectable(True)
        self.ask_detail.set_can_focus(False)
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        texts.pack_start(self.ask_title, False, False, 0)
        texts.pack_start(self.ask_detail, False, False, 0)
        self.ask_allow = Gtk.Button(label=tr("Allow"))
        self.ask_allow.get_style_context().add_class("suggested-action")
        refuse = Gtk.Button(label=tr("Refuse"))
        for button, allowed in ((self.ask_allow, True), (refuse, False)):
            button.set_can_focus(False)
            button.set_valign(Gtk.Align.CENTER)
            button.connect("clicked", lambda _button, allowed=allowed: self.requests
                           and self.settle(self.requests[0], allowed, "refused"))
        # La levetta «non chiedere più»: vale per l'AI che ha fatto la richiesta.
        self.ask_updating = False
        self.ask_switch = Gtk.Switch()
        self.ask_switch.set_can_focus(False)
        self.ask_switch.set_valign(Gtk.Align.CENTER)
        self.ask_switch.connect("notify::active", self.on_ask_switch)
        self.ask_auto = Gtk.Box(spacing=8)
        self.ask_auto.set_valign(Gtk.Align.CENTER)
        self.ask_auto.set_margin_end(8)
        self.ask_auto.set_tooltip_text(tr(
            "Run this AI's commands without asking, until it disconnects. "
            "Commands that look risky (sudo, rm, dd, piping into a shell and a few more) still ask."))
        self.ask_auto.pack_start(Gtk.Label(label=tr("Don't ask again")), False, False, 0)
        self.ask_auto.pack_start(self.ask_switch, False, False, 0)
        ask_box = Gtk.Box(spacing=10)
        ask_box.get_style_context().add_class("richiesta")
        ask_box.pack_start(texts, True, True, 0)
        ask_box.pack_start(self.ask_auto, False, False, 0)
        ask_box.pack_start(refuse, False, False, 0)
        ask_box.pack_start(self.ask_allow, False, False, 0)
        self.ask_revealer = Gtk.Revealer()
        self.ask_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        self.ask_revealer.set_transition_duration(380)
        self.ask_revealer.add(ask_box)

        self.notebook = Gtk.Notebook()
        self.notebook.set_show_border(False)
        self.notebook.set_scrollable(True)
        self.notebook.set_show_tabs(False)
        self.notebook.get_style_context().add_class("schede")
        self.notebook.connect("switch-page", self.on_switch_page)
        self.notebook.connect("page-removed", self.on_page_count)
        self.notebook.connect("page-added", self.on_page_count)

        self.tiles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        self.tiles.set_homogeneous(True)
        self.tiles.get_style_context().add_class("affiancati")
        self.views = Gtk.Stack()
        self.views.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.views.set_transition_duration(360)
        self.views.add_named(self.notebook, "schede")
        self.views.add_named(self.tiles, "affiancati")

        self.panel = Panel(self)
        self.panel_revealer = Gtk.Revealer()
        self.panel_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_LEFT)
        self.panel_revealer.set_transition_duration(420)
        self.panel_revealer.add(self.panel)

        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        left.pack_start(self.ask_revealer, False, False, 0)
        # In mezzo: l'editor sopra (quando c'è un file aperto) e i terminali sotto.
        self.editor = EditorArea(self)
        self.editor.show_all()
        self.editor.set_no_show_all(True)
        self.editor.hide()
        self.center = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL)
        self.center.get_style_context().add_class("centro")
        self.center.pack1(self.editor, True, False)
        self.center.pack2(self.views, True, False)
        left.pack_start(self.center, True, True, 0)
        self.tree = FileTree(self)
        self.tree_revealer = Gtk.Revealer()
        self.tree_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_RIGHT)
        self.tree_revealer.set_transition_duration(420)
        self.tree_revealer.add(self.tree)

        body = Gtk.Box()
        body.pack_start(self.tree_revealer, False, False, 0)
        body.pack_start(left, True, True, 0)
        body.pack_start(self.panel_revealer, False, False, 0)
        self.add(body)

        self.panel_button.connect("toggled", self.on_panel_toggled)
        self.tile_button.connect("toggled", self.on_tile_toggled)
        self.tree_button.connect("toggled", self.on_tree_toggled)
        self.connect("delete-event", self.on_delete)
        self.new_tab(directory or os.path.expanduser("~"))
        if app.state.get("pannello", True):
            # Si apre un attimo dopo la finestra, così si vede entrare.
            GLib.timeout_add(350, lambda: self.panel_button.set_active(True) or False)
        if app.state.get("albero", False):
            GLib.timeout_add(350, lambda: self.tree_button.set_active(True) or False)

    # ---- schede --------------------------------------------------------------

    def tabs(self):
        if self.side_by_side:
            return list(self.tiled)
        return [self.notebook.get_nth_page(i)
                for i in range(self.notebook.get_n_pages())]

    def current_tab(self):
        if self.side_by_side:
            if self.active in self.tiled:
                return self.active
            return self.tiled[0] if self.tiled else None
        index = self.notebook.get_current_page()
        return self.notebook.get_nth_page(index) if index >= 0 else None

    def add_page(self, tab):
        index = self.notebook.append_page(tab, tab.header)
        self.notebook.set_tab_reorderable(tab, True)
        self.notebook.child_set_property(tab, "tab-expand", True)
        return index

    def new_tab(self, directory=None):
        app = self.get_application()
        current = self.current_tab()
        if directory is None and current is not None:
            directory = current.directory()
        tab = Tab(self, app.register_tab(), directory)
        app.tabs[tab.tab_id] = tab
        tab.show_all()
        if self.side_by_side:
            self.make_tile(tab)
            where = self.tiled.index(current) + 1 if current in self.tiled else len(self.tiled)
            self.tiled.insert(where, tab)
            self.active = tab
            self.lay_out_tiles()
            play_class(tab, "appare", 450)
        else:
            self.notebook.set_current_page(self.add_page(tab))
        tab.term.grab_focus()
        return tab

    def close_tab(self, tab, ask=False):
        if tab not in self.tabs():
            return
        if ask and tab.command_running() and not self.confirm(
                tr("A command is still running in this tab"),
                tr("Closing the tab will stop it.")):
            return
        self.get_application().tabs.pop(tab.tab_id, None)
        self.get_application().control.tab_closed(tab)
        self.panel.tab_closed(tab)
        if self.side_by_side:
            index = self.tiled.index(tab)
            self.tiled.remove(tab)
            if self.active is tab:
                self.active = self.tiled[min(index, len(self.tiled) - 1)] if self.tiled else None
            row = tab.tile.get_parent()
            if row is not None:
                row.remove(tab.tile)
            tab.tile.destroy()
            tab.tile = None
            if len(self.tiled) == 1:
                self.tile_button.set_active(False)   # ne resta una: si torna alle schede
            elif self.tiled:
                self.lay_out_tiles()
                self.focus_terminal()
        else:
            self.notebook.remove_page(self.notebook.page_num(tab))
        tab.destroy()
        if not self.tabs():
            self.destroy()

    def on_page_count(self, *_):
        self.notebook.set_show_tabs(self.notebook.get_n_pages() > 1)

    def on_switch_page(self, notebook, tab, index):
        if self.moving:
            return
        self.set_window_title(tab.title)
        GLib.idle_add(lambda: self.sync_tree() or False)
        # La scheda che arriva compare in dissolvenza.
        play_class(tab, "appare", 450)
        GLib.idle_add(lambda: tab.term.grab_focus() or False)

    def tab_title_changed(self, tab):
        if tab is self.current_tab():
            self.set_window_title(tab.title)
            self.sync_tree()

    def set_window_title(self, title):
        self.bar.set_title(title)
        self.set_title(title)

    def select_tab(self, tab):
        if self.side_by_side:
            tab.term.grab_focus()
        else:
            self.notebook.set_current_page(self.notebook.page_num(tab))

    def step_tab(self, step):
        tabs = self.tabs()
        current = self.current_tab()
        if len(tabs) > 1 and current in tabs:
            self.select_tab(tabs[(tabs.index(current) + step) % len(tabs)])

    # ---- terminali affiancati ---------------------------------------------------
    # Le stesse schede, tutte insieme: ognuna in un riquadro con la sua testata.
    # Fino a tre stanno in una riga, poi vanno a capo in una griglia.

    def make_tile(self, tab):
        tile = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        tile.get_style_context().add_class("riquadro")
        strip = Gtk.EventBox()
        strip.get_style_context().add_class("testata")
        strip.add(tab.header)
        strip.connect("button-press-event", self.on_tile_title, tab)
        tile.pack_start(strip, False, False, 0)
        tile.pack_start(tab, True, True, 0)
        tile.show_all()
        tab.tile = tile
        return tile

    @staticmethod
    def tile_columns(count):
        return count if count <= 3 else math.ceil(math.sqrt(count))

    def lay_out_tiles(self):
        for row in self.tiles.get_children():
            for tile in row.get_children():
                row.remove(tile)
            row.destroy()
        columns = self.tile_columns(len(self.tiled))
        for start in range(0, len(self.tiled), columns):
            row = Gtk.Box(spacing=1)
            row.set_homogeneous(True)
            for tab in self.tiled[start:start + columns]:
                row.pack_start(tab.tile, True, True, 0)
            self.tiles.pack_start(row, True, True, 0)
            row.show()
        self.mark_active()
        self.fit_window_to_tiles()

    def mark_active(self):
        for tab in self.tiled:
            context = tab.tile.get_style_context()
            if tab is self.active:
                context.add_class("attivo")
            else:
                context.remove_class("attivo")
        if self.active is not None:
            self.set_window_title(self.active.title)
            self.sync_tree()

    def tab_focused(self, tab):
        if self.side_by_side and not self.moving and tab in self.tiled and tab is not self.active:
            self.active = tab
            self.mark_active()
        return False

    def on_tile_title(self, _strip, event, tab):
        """Un clic sulla testata sceglie quel terminale, due lo riportano a tutta finestra."""
        if event.button != 1:
            return False
        tab.term.grab_focus()
        if event.type == Gdk.EventType.DOUBLE_BUTTON_PRESS:
            self.active = tab
            self.tile_button.set_active(False)
        return True

    def size_without_tiles(self):
        """Quanto sarebbe grande la finestra con una scheda sola (il pannello può essere cambiato)."""
        width, height, panel, editor = self.tile_base
        return (width + self.panel_widened + self.tree_widened - panel,
                height + self.editor_grown - editor)

    def fit_window_to_tiles(self):
        """Allarga la finestra perché ogni terminale resti comodo, finché c'è schermo."""
        surface = self.get_window()
        if surface is None or self.tile_base is None or not self.free_size():
            return
        count = len(self.tiled)
        columns = self.tile_columns(count) if count else 1
        rows = math.ceil(count / columns) if count else 1
        width, height = self.size_without_tiles()
        area = surface.get_display().get_monitor_at_window(surface).get_workarea()
        width += min(self.tile_unit[0] * (columns - 1), max(0, area.width - 48 - width))
        height += min(self.tile_unit[1] * (rows - 1), max(0, area.height - 48 - height))
        self.resize(width, height)

    def on_tile_toggled(self, button):
        if button.get_active() == self.side_by_side:
            return
        if button.get_active():
            self.tile_all()
        else:
            self.untile()

    def tile_all(self):
        self.tile_unit = (self.views.get_allocated_width(), self.views.get_allocated_height())
        self.tile_base = ((*self.get_size(), self.panel_widened + self.tree_widened,
                           self.editor_grown) if self.free_size() else None)
        if self.notebook.get_n_pages() == 1:
            self.new_tab()      # con una scheda sola non c'è niente da affiancare: ne apre un'altra
        current = self.current_tab()
        tabs = self.tabs()
        self.moving = True
        for tab in tabs:
            self.notebook.remove_page(self.notebook.page_num(tab))
            self.make_tile(tab)
        self.side_by_side = True
        self.tiled = tabs
        self.active = current
        self.lay_out_tiles()
        self.moving = False
        self.views.set_visible_child_name("affiancati")
        self.focus_terminal()

    def untile(self):
        current = self.current_tab()
        tabs = list(self.tiled)
        self.moving = True
        for row in self.tiles.get_children():
            for tile in row.get_children():
                row.remove(tile)
            row.destroy()
        for tab in tabs:
            tab.header.get_parent().remove(tab.header)
            tab.tile.remove(tab)
            tab.tile.destroy()
            tab.tile = None
            self.add_page(tab)
        self.side_by_side = False
        self.tiled = []
        self.active = None
        if current is not None:
            self.notebook.set_current_page(self.notebook.page_num(current))
        self.moving = False
        self.views.set_visible_child_name("schede")
        if self.tile_base is not None and self.free_size():
            self.resize(*self.size_without_tiles())
        self.tile_base = None
        if current is not None:
            self.set_window_title(current.title)
        self.focus_terminal()

    def focus_terminal(self):
        tab = self.current_tab()
        if tab is not None:
            tab.term.grab_focus()

    # ---- comandi dal pannello --------------------------------------------------

    def insert_command(self, command, tab=None):
        """Scrive il comando nella riga della shell, senza eseguirlo."""
        tab = tab or self.current_tab()
        if tab is None or not tab.child_pid:
            return False
        if tab.command_running():
            self.refuse()
            return False
        tab.term.paste_text(command)
        tab.term.grab_focus()
        return True

    def run_command(self, command, tab=None):
        """Svuota la riga, scrive il comando e lo esegue."""
        tab = tab or self.current_tab()
        if tab is None or not tab.child_pid:
            return False
        if tab.command_running():
            self.refuse()
            return False
        tab.term.feed_child(b"\x05\x15")   # fine riga, poi cancella tutto
        tab.term.paste_text(command.strip("\n"))
        tab.term.feed_child(b"\r")
        tab.term.grab_focus()
        return True

    def refuse(self):
        """Sta girando un comando: la riga della shell non è libera."""
        play_class(self.panel, "occupato", 500)
        self.get_window().beep()

    def on_shell_event(self, tab, message):
        kind = message.get("t")
        event_id = str(message.get("id", ""))
        if kind == "start":
            tab.hush()
            tab.set_busy(True)
            tab.command_started(str(message.get("cmd", "")))
            if str(message.get("cmd", "")).strip():     # una shell ospitata non sempre sa dirlo
                self.panel.command_started(tab, event_id, str(message.get("cmd", "")))
        elif kind == "end":
            tab.set_busy(False)
            try:
                status = int(message.get("status", 0))
                duration = float(message.get("dur", 0))
            except (TypeError, ValueError):
                status, duration = 0, 0.0
            tab.command_finished(status)
            if tab is self.current_tab():
                self.sync_tree(refresh=True)
            self.panel.command_finished(event_id, status, duration)
            self.get_application().control.command_finished(tab, status, duration)
        elif kind == "ai":
            self.ai_request(tab, str(message.get("line", "")))
        elif kind == "edit":            # il comando «edit» della shell
            paths = message.get("paths")
            for path in paths[:20] if isinstance(paths, list) else []:
                if isinstance(path, str) and os.path.isabs(path):
                    self.edit_file(path)

    # ---- le shell ospitate -----------------------------------------------------------
    # Dicono meno cose della shell di Conchiglia, e in un altro modo: qui diventano
    # gli stessi messaggi, così il resto della finestra non vede la differenza.

    def on_hosted_event(self, tab, kind, fields):
        if tab.held:                    # c'è un comando in attesa di conferma: in fila
            tab.held.append((kind, fields, GLib.get_monotonic_time()))
            return
        if kind == "start" and not tab.running:
            command = fields[0] if fields else ""
            tab.spot = tab.find_command(command, anywhere=tab.shell in EXACT_SHELLS)
            if tab.spot is None and command.strip() and "\n" not in command.strip():
                # Sullo schermo non c'è (ancora?): un attimo, poi si decide.
                row = tab.command_row()
                tab.held = [(kind, fields, GLib.get_monotonic_time())]
                tab.held_timer = GLib.timeout_add(45, self.release_held, tab, row)
                return
        self.hosted_event(tab, kind, fields, GLib.get_monotonic_time())

    def release_held(self, tab, row):
        tab.held_timer = 0
        held, tab.held = tab.held, []
        if tab not in self.tabs():
            return False
        for index, (kind, fields, when) in enumerate(held):
            if index == 0:
                exact = tab.shell in EXACT_SHELLS
                tab.spot = tab.find_command(fields[0], lowest=row, anywhere=exact)
                if tab.spot is None:
                    tab.spot = (row, row, tab.term.get_column_count())
                    if not exact:       # la cronologia parlava di un altro comando
                        fields = [""]
            self.hosted_event(tab, kind, fields, when)
        return False

    def hosted_event(self, tab, kind, fields, when):
        event_id = f"h{tab.tab_id}-{tab.event_seq}"
        if kind == "start":
            if tab.running:
                return
            tab.running, tab.started, tab.ai_text = True, when, None
            tab.event_seq += 1
            self.on_shell_event(tab, {"t": "start", "id": f"h{tab.tab_id}-{tab.event_seq}",
                                      "cmd": fields[0] if fields else ""})
        elif kind == "end":
            status = fields[0] if fields else 0
            if tab.running:
                tab.running = False
                self.on_shell_event(tab, {"t": "end", "id": event_id, "status": status,
                                          "dur": round((when - tab.started) / 1e6, 3)})
            else:
                # Un prompt nuovo senza comando: il primo, un Invio a vuoto, un commento.
                if tab is self.current_tab():
                    self.sync_tree(refresh=True)
                try:
                    self.get_application().control.command_finished(tab, int(status), 0.0)
                except (TypeError, ValueError):
                    pass
            tab.title_from_directory()
        elif kind == "enter" and len(fields) >= 2:
            self.hosted_enter(tab, fields[0], fields[1])
        elif kind == "edit" and len(fields) >= 2:
            paths = [os.path.normpath(os.path.join(fields[0], os.path.expanduser(name)))
                     for name in fields[1:21] if name]
            self.on_shell_event(tab, {"t": "edit", "paths": paths})

    def hosted_enter(self, tab, known, line):
        """Invio con l'AI accesa in una shell ospitata: la riga si esegue, o va tradotta?"""
        if not tab.child_pid or tab.running or tab.command_running() or tab.ai_waiting is not None:
            return
        proposal = tab.ai_text is not None and line == tab.ai_text[:len(line)] and len(line) in (
            len(tab.ai_text), 900)
        if (known == "2" or proposal or looks_like_command(line, known == "1")
                or not ai_ready(self.get_application().ai_config)):
            tab.term.feed_child(b"\r")
        else:
            self.ai_request(tab, line)

    # ---- l'AI sul prompt -----------------------------------------------------------
    # Con il pulsante acceso, Invio non va dritto alla shell: la finestra le manda
    # un tasto suo. La shell esegue la riga se è un comando; se sembra una richiesta
    # scritta a parole la passa qui, l'AI la traduce e il comando torna sul prompt.

    def on_ai_toggled(self, button):
        app = self.get_application()
        if button.get_active() and not ai_ready(app.ai_config):
            app.open_ai_settings(self)
            if not ai_ready(app.ai_config):
                button.set_active(False)
                return
        active = button.get_active()
        if app.state.get("ai", False) != active:
            app.state["ai"] = active
            save_state(app.state)
        tab = self.current_tab()
        if tab is not None:
            if active:
                tab.say(tr("✦ AI on: write what you want in plain words and press Enter. "
                           "Ctrl+Enter runs the line exactly as written."), seconds=9)
            else:
                self.ai_cancel(tab)
                tab.say(tr("AI off: Enter runs what you write. Ctrl+Enter asks the AI once."))
        self.focus_terminal()

    def on_enter(self, tab, ctrl):
        """Invio nel terminale. Vero se il tasto è stato gestito qui."""
        if tab is None:
            return False
        if tab.ai_waiting is not None:
            return True                       # l'AI sta già rispondendo
        app = self.get_application()
        wanted = self.ai_button.get_active() != ctrl     # Ctrl+Invio fa il contrario del pulsante
        if wanted and tab.child_pid and not tab.command_running() and not tab.running:
            if ai_ready(app.ai_config):
                tab.hush()
                tab.term.feed_child(b"\x1b[990~")
                return True
            tab.say(tr("The AI is not set up yet: right-click the ✦ AI button."), error=True)
        if ctrl:
            tab.term.feed_child(b"\r")
            return True
        return False

    def ai_request(self, tab, line):
        app = self.get_application()
        line = line.strip()
        if not line or tab.ai_waiting is not None or tab not in self.tabs():
            return
        ticket = tab.ai_waiting = object()
        tab.think(True)
        config = dict(app.ai_config)

        def work():
            try:
                result = (True, ai_ask(config, line))
            except AIError as error:
                result = (False, str(error))
            except Exception as error:   # niente deve far cadere la finestra
                result = (False, tr("Unexpected error: {}").format(error))
            GLib.idle_add(self.ai_answer, tab, ticket, line, *result)

        threading.Thread(target=work, daemon=True).start()

    def ai_cancel(self, tab):
        if tab.ai_waiting is None:
            return False
        tab.ai_waiting = None
        tab.think(False)
        return True

    def ai_answer(self, tab, ticket, line, ok, text):
        if tab.ai_waiting is not ticket:      # annullata, o la scheda non c'è più
            return False
        tab.ai_waiting = None
        tab.think(False)
        if tab not in self.tabs() or not tab.child_pid or tab.command_running():
            return False
        if not ok:
            tab.say(text, error=True, seconds=10)
            return False
        suggestions = parse_suggestions(text)
        if not suggestions:
            why = re.search(r"(?im)^\s*WHY:\s*(.+)$", text)
            tab.say((why.group(1) if why else text).strip()[:400] or tr("No answer."),
                    error=True, seconds=10)
            return False
        command, why = suggestions[0]
        command = clean_input(command).replace("\n", " ").strip()[:4000]
        if not command:
            tab.say(why or tr("No answer."), error=True, seconds=10)
            return False
        same = command == line
        if not same:
            command = localize_command(command, tab.directory())
        tab.term.feed_child(b"\x05\x15")      # fine riga, poi cancella tutto
        tab.term.paste_text(command)
        if same:
            tab.term.feed_child(b"\r")        # era già un comando: si esegue com'è
        else:                                   # è la proposta dell'AI: Invio la esegue
            if tab.shell == "conchiglia":
                tab.term.feed_child(b"\x1b[991~")
            else:
                tab.ai_text = command
            tab.say("✦ " + (why or tr("Press Enter to run it.")), seconds=9)
        return False

    # ---- permessi chiesti da un'AI collegata -----------------------------------------

    def ask(self, title, detail, accept_label, answer, timeout=120, code=False, link=None):
        """Mostra una richiesta; `answer(consentito, motivo)` arriva al clic o allo scadere."""
        request = {"title": title, "detail": detail, "label": accept_label,
                   "answer": answer, "timer": None, "code": code, "link": link}
        request["timer"] = GLib.timeout_add_seconds(
            timeout, lambda: self.expire(request))
        self.requests.append(request)
        self.show_request()
        self.set_urgency_hint(True)
        self.present()
        return request

    def expire(self, request):
        request["timer"] = None
        self.settle(request, False, "timeout")
        return False

    def show_request(self):
        if not self.requests:
            self.ask_revealer.set_reveal_child(False)
            self.set_urgency_hint(False)
            return
        request = self.requests[0]
        self.ask_title.set_text(request["title"])
        self.ask_detail.set_text(request["detail"])
        context = self.ask_detail.get_style_context()
        if request["code"]:
            context.add_class("comando")
        else:
            context.remove_class("comando")
        self.ask_allow.set_label(request["label"])
        self.ask_auto.set_visible(request["link"] is not None)
        self.ask_updating = True
        self.ask_switch.set_active(bool(request["link"] and request["link"].auto))
        self.ask_updating = False
        self.ask_revealer.set_reveal_child(True)

    def on_ask_switch(self, switch, _property):
        if self.ask_updating or not self.requests or self.requests[0]["link"] is None:
            return
        self.get_application().control.set_auto(self.requests[0]["link"], switch.get_active())

    def on_ai_badge(self, button):
        """Il menu della spia: per ogni AI collegata, la levetta e il pulsante per scollegarla."""
        control = self.get_application().control
        popover = Gtk.Popover.new(button)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_border_width(14)
        for link in control.links:
            if not link.allowed:
                continue
            name = Gtk.Label(xalign=0)
            name.set_markup(f"<b>{GLib.markup_escape_text(link.name)}</b>")
            box.pack_start(name, False, False, 0)
            row = Gtk.Box(spacing=12)
            row.pack_start(Gtk.Label(label=tr("Run commands without asking"), xalign=0),
                           True, True, 0)
            switch = Gtk.Switch()
            switch.set_active(link.auto)
            switch.connect("notify::active", lambda sw, _p, link=link:
                           control.set_auto(link, sw.get_active()))
            row.pack_start(switch, False, False, 0)
            box.pack_start(row, False, False, 0)
            leave = Gtk.Button(label=tr("Disconnect"))
            leave.connect("clicked", lambda _b, link=link:
                          (popover.popdown(), control.drop(link)))
            box.pack_start(leave, False, False, 0)
        popover.add(box)
        box.show_all()
        self.ai_popover = popover
        popover.popup()

    def settle(self, request, allowed, reason=""):
        if self.cancel_request(request):
            request["answer"](allowed, reason)

    def cancel_request(self, request):
        """Toglie una richiesta senza rispondere (chi l'aveva fatta se n'è andato)."""
        if request not in self.requests:
            return False
        self.requests.remove(request)
        if request["timer"]:
            GLib.source_remove(request["timer"])
            request["timer"] = None
        self.show_request()
        return True

    # ---- pannello ---------------------------------------------------------------

    def free_size(self):
        """Vero se la finestra può cambiare larghezza da sola (non è a tutto schermo o affiancata)."""
        surface = self.get_window()
        if surface is None:
            return False
        fixed = (Gdk.WindowState.MAXIMIZED | Gdk.WindowState.FULLSCREEN
                 | Gdk.WindowState.TILED)
        return not surface.get_state() & fixed

    def on_panel_toggled(self, button):
        shown = button.get_active()
        if shown:
            # La finestra si allarga, così il terminale non si restringe.
            if not self.panel_widened and self.free_size():
                extra = max(PANEL_WIDTH, self.panel.get_preferred_width()[1])
                width, height = self.get_size()
                self.resize(width + extra, height)
                self.panel_widened = extra
            self.panel_revealer.set_reveal_child(True)
            self.panel.seed()
        else:
            self.panel_revealer.set_reveal_child(False)
            self.focus_terminal()
            GLib.timeout_add(self.panel_revealer.get_transition_duration() + 40,
                             self.narrow_after_hide)
        app = self.get_application()
        if app.state.get("pannello", True) != shown:
            app.state["pannello"] = shown
            save_state(app.state)

    def sync_tree(self, refresh=False):
        """L'albero mostra la cartella in cui si trova la shell della scheda in uso."""
        if not self.tree_button.get_active():
            return
        tab = self.current_tab()
        directory = tab.directory() if tab is not None else None
        if directory:
            self.tree.show_folder(directory, refresh)

    def on_tree_toggled(self, button):
        shown = button.get_active()
        if shown:
            if not self.tree_widened and self.free_size():
                extra = max(TREE_WIDTH, self.tree.get_preferred_width()[1])
                width, height = self.get_size()
                self.resize(width + extra, height)
                self.tree_widened = extra
            self.sync_tree(refresh=True)
            self.tree_revealer.set_reveal_child(True)
        else:
            self.tree_revealer.set_reveal_child(False)
            self.focus_terminal()
            GLib.timeout_add(self.tree_revealer.get_transition_duration() + 40,
                             self.narrow_after_tree)
        app = self.get_application()
        if app.state.get("albero", False) != shown:
            app.state["albero"] = shown
            save_state(app.state)

    def narrow_after_tree(self):
        if (self.tree_widened and not self.tree_button.get_active()
                and self.free_size()):
            width, height = self.get_size()
            self.resize(max(300, width - self.tree_widened), height)
        if not self.tree_button.get_active():
            self.tree_widened = 0
        return False

    def edit_file(self, path, time=0):
        """Apre un file: quelli di testo con l'editor scelto nelle impostazioni, gli altri come fa il sistema."""
        chosen = str(self.get_application().state.get("editor", "conchiglia") or "")
        if os.path.isdir(path) or (os.path.exists(path) and not is_text_file(path)):
            return open_path(self, path, time)
        if chosen == "conchiglia":
            return self.editor.open_file(path) or open_path(self, path, time)
        editor = chosen.split()
        if not editor:
            return open_path(self, path, time)
        if os.path.basename(editor[0]) in TERMINAL_EDITORS:
            # Un editor da terminale lavora in una scheda: questa se è libera, sennò una nuova.
            tab = self.current_tab()
            if tab is None or not tab.child_pid or tab.command_running():
                tab = self.new_tab(os.path.dirname(path))
            self.run_when_ready(tab, " ".join(editor) + " " + prompt_path(path, tab.directory()
                                                                          or os.path.dirname(path)))
            return True
        try:
            subprocess.Popen(editor + [path], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True,
                             env=mac.clean_env() if MAC else None)
        except OSError:
            tab = self.current_tab()
            if tab is not None:
                tab.say(tr("Cannot start {}").format(editor[0]), error=True)
            return open_path(self, path, time)
        return True

    def run_when_ready(self, tab, command, tries=20):
        """Esegue il comando appena la shell della scheda è partita (una scheda nuova ci mette un attimo)."""
        if tab not in self.tabs():
            return False
        if tab.child_pid and not tab.command_running():
            self.run_command(command, tab)
        elif tries > 0:
            GLib.timeout_add(150, lambda: self.run_when_ready(tab, command, tries - 1) and False)
        return False

    # ---- l'editor sopra il terminale ----------------------------------------------------

    def show_editor(self, shown):
        if shown == self.editor.get_visible():
            return
        if shown:
            self.editor.show()
            if not self.editor_grown and self.free_size():
                # La finestra si alza, così il terminale non si schiaccia.
                surface = self.get_window()
                area = surface.get_display().get_monitor_at_window(surface).get_workarea()
                width, height = self.get_size()
                extra = max(0, min(EDITOR_HEIGHT, area.height - 48 - height))
                if extra:
                    self.resize(width, height + extra)
                    self.editor_grown = extra
            GLib.timeout_add(120, self.balance_editor)
        else:
            self.editor.stop_search()
            self.editor.hide()
            if self.editor_grown and self.free_size():
                width, height = self.get_size()
                self.resize(width, max(200, height - self.editor_grown))
            self.editor_grown = 0
            self.focus_terminal()

    def balance_editor(self):
        """Divide lo spazio: un po' più di metà all'editor, il resto ai terminali."""
        height = self.center.get_allocated_height()
        if self.editor.get_visible() and height > 300:
            self.center.set_position(int(height * 0.56))
        return False

    def ask_save(self, documents):
        """Chiede che fare delle modifiche non salvate: "save", "discard" oppure "cancel"."""
        names = ", ".join(os.path.basename(doc.path) for doc in documents)
        dialog = Gtk.MessageDialog(
            transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.NONE, text=tr("Save the changes to {}?").format(names))
        dialog.format_secondary_text(tr("If you do not save, the changes are lost."))
        dialog.add_button(tr("Do not save"), Gtk.ResponseType.NO)
        dialog.add_button(tr("Cancel"), Gtk.ResponseType.CANCEL)
        dialog.add_button(tr("Save"), Gtk.ResponseType.YES)
        dialog.set_default_response(Gtk.ResponseType.YES)
        answer = dialog.run()
        dialog.destroy()
        return {Gtk.ResponseType.YES: "save", Gtk.ResponseType.NO: "discard"}.get(answer, "cancel")

    def open_settings(self):
        dialog = Settings(self)
        dialog.run()
        dialog.destroy()
        self.focus_terminal()

    def narrow_after_hide(self):
        if (self.panel_widened and not self.panel_button.get_active()
                and self.free_size()):
            width, height = self.get_size()
            self.resize(max(300, width - self.panel_widened), height)
        if not self.panel_button.get_active():
            self.panel_widened = 0
        return False

    # ---- chiusura -----------------------------------------------------------------

    def confirm(self, text, detail, accept=None):
        dialog = Gtk.MessageDialog(
            transient_for=self, modal=True,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.NONE, text=text)
        dialog.format_secondary_text(detail)
        dialog.add_button(tr("Cancel"), Gtk.ResponseType.CANCEL)
        dialog.add_button(accept or tr("Close anyway"), Gtk.ResponseType.OK)
        dialog.set_default_response(Gtk.ResponseType.CANCEL)
        answer = dialog.run()
        dialog.destroy()
        return answer == Gtk.ResponseType.OK

    def on_delete(self, *_):
        unsaved = self.editor.unsaved()
        if unsaved:
            answer = self.ask_save(unsaved)
            if answer == "cancel" or (answer == "save" and not all(
                    self.editor.save(doc) for doc in unsaved)):
                return True
        busy = [tab for tab in self.tabs() if tab.command_running()]
        if busy and not self.confirm(
                tr("A command is still running"),
                tr("Closing the window will stop it.")):
            return True
        app = self.get_application()
        for request in list(self.requests):
            self.settle(request, False, "refused")
        for tab in self.tabs():
            app.tabs.pop(tab.tab_id, None)
            app.control.tab_closed(tab)
        return False

    # ---- tastiera e mouse -----------------------------------------------------------

    def on_key(self, term, event):
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        alt = bool(event.state & Gdk.ModifierType.MOD1_MASK)
        key = Gdk.keyval_name(Gdk.keyval_to_lower(event.keyval)) or ""
        tab = next((t for t in self.tabs() if t.term is term), None) or self.current_tab()
        if MAC:
            if command_key(event.state):
                if ctrl and key == "f":
                    key = "F11"
                elif key == "q":
                    self.get_application().quit_politely()
                    return True
                elif key in MAC_KEYS:
                    key = MAC_KEYS[key]
                elif key in "123456789" and len(key) == 1:
                    ctrl, alt = False, True             # ⌘1…⌘9: la scheda con quel numero
                elif key in ("c", "v", "t", "w", "n"):
                    ctrl = shift = True
                    if tab is not None and tab.ai_waiting is not None and key == "c":
                        term.copy_clipboard_format(Vte.Format.TEXT)     # ⌘C copia, non annulla
                        return True
                elif key in ("comma", "plus", "equal", "minus", "0", "KP_Add", "KP_Subtract", "KP_0",
                             "Page_Up", "Page_Down", "Return", "KP_Enter", "ISO_Enter"):
                    ctrl = True
                else:
                    return True         # le altre combinazioni con ⌘ non sono testo per la shell
            elif alt and not ctrl:
                # Opzione serve a scrivere: su una tastiera italiana ci sono @ # [ ] { } ~
                typed = Gdk.keyval_to_unicode(event.keyval)
                if typed > 0x20 and typed != 0x7f and term is not None:
                    term.feed_child(chr(typed).encode())
                    return True
            elif ctrl and key in ("Tab", "ISO_Left_Tab"):
                self.step_tab(-1 if shift else 1)
                return True
        if key == "F11":
            if self.get_window().get_state() & Gdk.WindowState.FULLSCREEN:
                self.unfullscreen()
            else:
                self.fullscreen()
            return True
        if key == "F9":
            self.panel_button.set_active(not self.panel_button.get_active())
            return True
        if key == "F8":
            self.tile_button.set_active(not self.tile_button.get_active())
            return True
        if key == "F7":
            self.ai_button.set_active(not self.ai_button.get_active())
            return True
        if key == "F6":
            self.tree_button.set_active(not self.tree_button.get_active())
            return True
        if key == "F4":                 # dal terminale all'editor e ritorno
            if term is None or not self.editor.get_visible() or not self.editor.focus():
                self.focus_terminal()
            return True
        if ctrl and key == "comma":
            self.open_settings()
            return True
        if key in ("Return", "KP_Enter", "ISO_Enter") and not alt and not shift:
            return self.on_enter(tab, ctrl)
        if tab is not None and tab.ai_waiting is not None and (
                key == "Escape" or (ctrl and key == "c")):
            self.ai_cancel(tab)             # si è cambiato idea mentre l'AI pensava
            return key == "Escape"
        if alt and not ctrl and key in "123456789" and len(key) == 1:
            tabs = self.tabs()
            if int(key) <= len(tabs):
                self.select_tab(tabs[int(key) - 1])
            return True
        if not ctrl:
            return False
        if key in ("Page_Up", "Page_Down"):
            self.step_tab(-1 if key == "Page_Up" else 1)
            return True
        if shift and key == "c":
            term.copy_clipboard_format(Vte.Format.TEXT)
            return True
        if shift and key == "v":
            term.paste_clipboard()
            return True
        if shift and key == "t":
            self.new_tab()
            return True
        if shift and key == "w":
            self.close_tab(tab, ask=True)
            return True
        if shift and key == "n":
            self.get_application().new_window()
            return True
        if key in ("plus", "equal", "KP_Add"):
            tab.zoom(1.1)
            return True
        if key in ("minus", "KP_Subtract"):
            tab.zoom(1 / 1.1)
            return True
        if key in ("0", "KP_0"):
            tab.zoom(None)
            return True
        return False

    def on_button(self, term, event):
        if event.type != Gdk.EventType.BUTTON_PRESS:
            return False
        if event.button == 1 and (command_key(event.state) if MAC else
                                  event.state & Gdk.ModifierType.CONTROL_MASK):
            link = term.hyperlink_check_event(event)
            if not link:
                link, _tag = term.match_check_event(event)
            if link and link.startswith(("/", "~/")):
                # Una riga che comincia come un percorso: si apre se il file c'è davvero
                # (dopo il nome può esserci altro testo, che si toglie un pezzo alla volta).
                path = os.path.expanduser(link)
                while path and not os.path.lexists(path) and " " in path:
                    path = path.rsplit(" ", 1)[0].rstrip()
                if path and os.path.lexists(path):
                    self.edit_file(path, event.time)
                    return True
                return False
            if link:
                if MAC:
                    mac.open_with_system(link)
                    return True
                try:
                    Gtk.show_uri_on_window(self, link, event.time)
                except GLib.Error:
                    pass
                return True
            return False
        if event.button != 3 and not (MAC and event.button == 1
                                      and event.state & Gdk.ModifierType.CONTROL_MASK):
            return False
        menu = Gtk.Menu()
        panel_shown = self.panel_button.get_active()
        entries = (
            (tr("Copy"), term.get_has_selection(),
             lambda *_: term.copy_clipboard_format(Vte.Format.TEXT)),
            (tr("Paste"), True, lambda *_: term.paste_clipboard()),
            None,
            (tr("New tab"), True, lambda *_: self.new_tab()),
            (tr("New window"), True,
             lambda *_: self.get_application().new_window()),
            (tr("Back to tabs") if self.side_by_side else tr("Side by side"), True,
             lambda *_: self.tile_button.set_active(not self.side_by_side)),
            None,
            (tr("Hide commands") if panel_shown else tr("Show commands"), True,
             lambda *_: self.panel_button.set_active(not panel_shown)),
            (tr("Hide the folder tree") if self.tree_button.get_active()
             else tr("Show the folder tree"), True,
             lambda *_: self.tree_button.set_active(not self.tree_button.get_active())),
        )
        for entry in entries:
            if entry is None:
                menu.append(Gtk.SeparatorMenuItem())
                continue
            label, enabled, action = entry
            item = Gtk.MenuItem(label=label)
            item.set_sensitive(enabled)
            item.connect("activate", action)
            menu.append(item)
        app = self.get_application()
        settings = Gtk.MenuItem(label=tr("Settings…"))
        settings.connect("activate", lambda *_: self.open_settings())
        menu.append(settings)
        animations = Gtk.CheckMenuItem(label=tr("Animations"))
        animations.set_active(app.state.get("animazioni", True))
        animations.connect("toggled", lambda item: app.set_effects(item.get_active()))
        menu.append(animations)
        menu.attach_to_widget(term)
        menu.show_all()
        menu.popup_at_pointer(event)
        return True


# --------------------------------------------------------------------------
# Le impostazioni dell'assistente AI
# --------------------------------------------------------------------------


class Settings(Gtk.Dialog):
    """Tutte le scelte in un posto solo. Ogni cambiamento vale subito."""

    def __init__(self, window):
        super().__init__(title=tr("Settings"), transient_for=window, modal=True)
        self.owner = window
        app = self.app = window.get_application()
        self.add_button(tr("Close"), Gtk.ResponseType.CLOSE)
        self.set_default_size(460, -1)
        self.set_resizable(False)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_border_width(18)
        self.get_content_area().add(box)

        def section(text):
            label = Gtk.Label(xalign=0)
            label.set_markup(f"<b>{GLib.markup_escape_text(text)}</b>")
            label.set_margin_top(12 if box.get_children() else 0)
            label.set_margin_bottom(4)
            box.pack_start(label, False, False, 0)

        def row(text, widget, hint=""):
            line = Gtk.Box(spacing=16)
            texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            texts.set_valign(Gtk.Align.CENTER)
            texts.pack_start(Gtk.Label(label=text, xalign=0), False, False, 0)
            if hint:
                small = Gtk.Label(label=hint, xalign=0)
                small.set_line_wrap(True)
                small.set_max_width_chars(44)
                small.get_style_context().add_class("dim-label")
                small.get_style_context().add_class("nota")
                texts.pack_start(small, False, False, 0)
            line.pack_start(texts, True, True, 0)
            widget.set_valign(Gtk.Align.CENTER)
            line.pack_start(widget, False, False, 0)
            line.set_margin_top(5)
            line.set_margin_bottom(5)
            box.pack_start(line, False, False, 0)

        def switch(active, changed):
            control = Gtk.Switch()
            control.set_active(bool(active))
            control.connect("notify::active", lambda sw, _p: changed(sw.get_active()))
            return control

        section(tr("Look"))
        themes = Gtk.ComboBoxText()
        for name, label in (("mare", tr("Sea (blue)")), ("tramonto", tr("Sunset (orange and pink)")),
                            ("bosco", tr("Forest (green)"))):
            themes.append(name, label)
        themes.set_active_id(current_theme())
        themes.connect("changed", lambda combo: self.set_theme(combo.get_active_id()))
        row(tr("Colours"), themes)
        row(tr("Animations"), switch(app.state.get("animazioni", True), app.set_effects),
            tr("The line that fills when a command runs, the fades, the light at the top."))
        self.glass = Gtk.ComboBoxText()
        for mode, label in (("opaco", tr("Solid")), ("traslucido", tr("Translucent")),
                            ("smerigliato", tr("Frosted glass"))):
            self.glass.append(mode, label)
        self.glass.set_active_id(app.background_mode())
        self.glass.connect("changed", lambda combo: self.set_glass(combo.get_active_id()))
        row(tr("Window background"), self.glass,
            tr("Translucent shows what is behind the window. Frosted glass shows a blurred "
               "copy of your desktop wallpaper instead."))
        self.clearness = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 60, 1)
        self.clearness.set_value(round((1 - app.opacity_setting()) * 100))
        self.clearness.set_size_request(220, -1)
        self.clearness.set_value_pos(Gtk.PositionType.RIGHT)
        self.clearness.connect("format-value", lambda _scale, value: f"{int(value)}%")
        self.clearness.connect("value-changed", lambda scale: app.set_background(
            opacity=1 - scale.get_value() / 100))
        self.clearness.set_sensitive(app.background_mode() != "opaco")
        row(tr("How much shows through"), self.clearness)

        section(tr("Side panels"))
        row(tr("Folder tree on the left"),
            switch(window.tree_button.get_active(), window.tree_button.set_active),
            tr("Follows the shell: it shows the folder you are in."))
        row(tr("Show hidden files in the tree"),
            switch(app.state.get("nascosti", False), self.set_hidden),
            tr("Those whose name starts with a dot."))
        row(tr("Command panel on the right"),
            switch(window.panel_button.get_active(), window.panel_button.set_active))

        shells = hosted_shells()
        if len(shells) > 1:
            section("Shell")
            self.shells = Gtk.ComboBoxText()
            for kind, name in shells:
                self.shells.append(kind, name)
            self.shells.set_active_id(app.shell_kind())
            self.shells.connect("changed", lambda combo: app.set_shell(combo.get_active_id()))
            row(tr("Shell in new tabs"), self.shells,
                tr("Conchiglia's own shell, or one you already use. "
                   "Tabs that are already open keep theirs."))

        section(tr("Files"))
        chosen = str(app.state.get("editor", "conchiglia") or "")
        self.editors = Gtk.ComboBoxText()
        self.editors.append("conchiglia", tr("Conchiglia's own editor"))
        self.editors.append("", tr("The system's usual program"))
        known = {"", "conchiglia"}
        for command, name in EDITORS:
            if shutil.which(command):
                known.add(command)
                self.editors.append(command, tr("{} (inside the terminal)").format(name)
                                    if command in TERMINAL_EDITORS else name)
        self.editors.append("*", tr("Another program…"))
        self.editor_entry = Gtk.Entry()
        self.editor_entry.set_placeholder_text(tr("The command that starts it"))
        self.editor_entry.set_text("" if chosen in known else chosen)
        self.editor_entry.set_no_show_all(True)
        self.editor_entry.set_visible(chosen not in known)
        self.editors.set_active_id(chosen if chosen in known else "*")
        self.editors.connect("changed", self.on_editor)
        self.editor_entry.connect("changed", self.on_editor)
        row(tr("Open text files with"), self.editors,
            tr("Used by a double click in the folder tree, by Ctrl+click on a path and by the edit command."))
        box.pack_start(self.editor_entry, False, False, 0)

        section(tr("AI"))
        self.ai_switch = switch(window.ai_button.get_active(), self.set_ai)
        row(tr("AI on the prompt"), self.ai_switch,
            tr("Write what you want in plain words and press Enter."))
        provider = Gtk.Button(label=tr("Choose…"))
        provider.connect("clicked", lambda *_: app.open_ai_settings(self))
        row(tr("Provider, model and key"), provider)
        self.show_all()

    def set_theme(self, name):
        if name not in THEMES or name == current_theme():
            return
        try:
            os.makedirs(config_dir(), exist_ok=True)
            with open(theme_file(), "w", encoding="utf-8") as f:
                f.write(name + "\n")
        except OSError:
            return
        self.app.on_theme_changed()

    def on_editor(self, *_):
        other = self.editors.get_active_id() == "*"
        self.editor_entry.set_visible(other)
        chosen = clean_input(self.editor_entry.get_text()).strip() if other \
            else (self.editors.get_active_id() or "")
        if self.app.state.get("editor", "conchiglia") != chosen:
            self.app.state["editor"] = chosen
            save_state(self.app.state)

    def set_glass(self, mode):
        self.clearness.set_sensitive(mode != "opaco")
        self.app.set_background(mode=mode)

    def set_hidden(self, shown):
        self.app.state["nascosti"] = bool(shown)
        save_state(self.app.state)
        self.owner.sync_tree(refresh=True)

    def set_ai(self, active):
        button = self.owner.ai_button
        if button.get_active() != active:
            button.set_active(active)
        if self.ai_switch.get_active() != button.get_active():   # senza chiave non si accende
            self.ai_switch.set_active(button.get_active())


class AISettings(Gtk.Dialog):
    def __init__(self, parent, config):
        super().__init__(title=tr("AI helper"), transient_for=parent, modal=True)
        self.add_button(tr("Cancel"), Gtk.ResponseType.CANCEL)
        self.add_button(tr("Save"), Gtk.ResponseType.OK)
        self.set_default_response(Gtk.ResponseType.OK)
        self.set_default_size(520, -1)
        self.loading = False

        grid = Gtk.Grid(column_spacing=12, row_spacing=10)
        grid.set_border_width(16)
        self.get_content_area().add(grid)

        def field(row, text, widget):
            label = Gtk.Label(label=text, xalign=1)
            label.get_style_context().add_class("dim-label")
            grid.attach(label, 0, row, 1, 1)
            widget.set_hexpand(True)
            grid.attach(widget, 1, row, 1, 1)

        self.provider = Gtk.ComboBoxText()
        for provider in PROVIDERS:
            self.provider.append(provider[0], provider[1])
        field(0, tr("Provider"), self.provider)

        self.base_url = Gtk.Entry()
        self.base_url.set_placeholder_text("https://…/v1")
        field(1, tr("Address"), self.base_url)

        self.key = Gtk.Entry()
        self.key.set_visibility(False)
        self.key.set_input_purpose(Gtk.InputPurpose.PASSWORD)
        self.key.set_icon_from_icon_name(Gtk.EntryIconPosition.SECONDARY,
                                         "view-reveal-symbolic")
        self.key.set_icon_tooltip_text(Gtk.EntryIconPosition.SECONDARY,
                                       tr("Show or hide the key"))
        self.key.connect("icon-press", lambda entry, *_: entry.set_visibility(
            not entry.get_visibility()))
        field(2, tr("Key"), self.key)
        self.key_hint = Gtk.Label(xalign=0)
        self.key_hint.get_style_context().add_class("dim-label")
        self.key_hint.set_line_wrap(True)
        grid.attach(self.key_hint, 1, 3, 1, 1)

        models = Gtk.Box(spacing=6)
        self.model = Gtk.ComboBoxText.new_with_entry()
        self.model.get_child().set_placeholder_text(tr("model name"))
        self.model.get_child().set_activates_default(True)
        models.pack_start(self.model, True, True, 0)
        self.load_button = Gtk.Button(label=tr("List"))
        self.load_button.set_tooltip_text(
            tr("Ask the provider for its models: this also checks the key"))
        self.load_button.connect("clicked", self.on_load_models)
        models.pack_start(self.load_button, False, False, 0)
        field(4, tr("Model"), models)

        self.status = Gtk.Label(xalign=0)
        self.status.set_line_wrap(True)
        self.status.set_max_width_chars(48)
        grid.attach(self.status, 1, 5, 1, 1)

        note = Gtk.Label(xalign=0)
        note.set_line_wrap(True)
        note.set_max_width_chars(60)
        note.get_style_context().add_class("dim-label")
        note.set_text(
            tr("The key stays on this computer, in the file ~/.config/conchiglia/ai.json that only you can read. Only the question you type is sent to the AI: no history, no file names. Suggested commands never run by themselves."))
        grid.attach(note, 0, 6, 2, 1)

        self.provider.connect("changed", self.on_provider)
        self.provider.set_active_id(
            provider_info(config.get("provider") or "anthropic")[0])
        if config.get("base_url"):
            self.base_url.set_text(config["base_url"])
        if config.get("model"):
            self.model.get_child().set_text(config["model"])
        self.key.set_text(config.get("key", ""))
        self.show_all()

    def on_provider(self, *_):
        _id, _name, _kind, base, variable, model = provider_info(
            self.provider.get_active_id())
        self.base_url.set_text(base)
        self.model.remove_all()
        self.model.get_child().set_text(model)
        self.status.set_text("")
        if not variable:
            self.key_hint.set_text(tr("For services on your own computer the key can stay empty."))
        elif os.environ.get(variable):
            self.key_hint.set_text(
                tr("If you leave it empty, the variable {} is used: it is already set.").format(variable))
        else:
            self.key_hint.set_text(
                tr("Paste the key here, or leave it empty and set the variable {}.").format(variable))

    def result(self):
        return {
            "provider": self.provider.get_active_id() or "custom",
            "base_url": self.base_url.get_text().strip(),
            "model": self.model.get_child().get_text().strip(),
            "key": self.key.get_text().strip(),
        }

    def on_load_models(self, *_):
        if self.loading:
            return
        self.loading = True
        self.load_button.set_sensitive(False)
        self.status.set_text(tr("Asking for the list of models…"))
        config = self.result()

        def work():
            try:
                outcome = (True, ai_models(config))
            except AIError as error:
                outcome = (False, str(error))
            except Exception as error:
                outcome = (False, tr("Unexpected error: {}").format(error))
            GLib.idle_add(self.on_models, *outcome)

        threading.Thread(target=work, daemon=True).start()

    def on_models(self, ok, value):
        self.loading = False
        if not self.get_visible():
            return False
        self.load_button.set_sensitive(True)
        if not ok:
            self.status.set_text(value)
            return False
        current = self.model.get_child().get_text().strip()
        self.model.remove_all()
        for name in value:
            self.model.append_text(name)
        if not current and value:
            current = value[0]
        self.model.get_child().set_text(current)
        self.status.set_text(tr("The key works: {} models available.").format(len(value))
                             if value else tr("The list of models is empty."))
        return False


# --------------------------------------------------------------------------
# Il collegamento con un'AI esterna (attraverso conchiglia_mcp.py)
# --------------------------------------------------------------------------


class Link:
    """Un programma AI collegato. Finché non c'è il consenso non può fare niente."""

    def __init__(self, control, sock):
        self.control = control
        self.sock = sock
        self.buffer = b""
        self.name = "AI"
        self.allowed = False
        self.auto = False           # esegue i comandi senza chiedere (lo decide l'utente)
        self.asking = None          # (finestra, richiesta) in attesa di risposta
        sock.settimeout(2)
        self.watch = GLib.io_add_watch(
            sock.fileno(), GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, self.on_data)

    def on_data(self, *_):
        try:
            data = self.sock.recv(65536)
        except (BlockingIOError, InterruptedError, socket.timeout):
            return True
        except OSError:
            data = b""
        self.buffer += data
        if not data or len(self.buffer) > 1_000_000:
            self.watch = None           # restituendo False la sorveglianza si toglie da sola
            self.control.drop(self)
            return False
        while b"\n" in self.buffer:
            line, self.buffer = self.buffer.split(b"\n", 1)
            try:
                message = json.loads(line.decode("utf-8", "replace"))
            except ValueError:
                continue
            if not isinstance(message, dict):
                continue
            try:
                self.control.handle(self, message)
            except Exception as error:      # una richiesta sbagliata non deve far cadere la finestra
                self.reply(message.get("id"), False, error=f"Internal error: {error}")
        return True

    def reply(self, request_id, ok=True, **data):
        data.update(id=request_id, ok=ok)
        try:
            self.sock.sendall(json.dumps(data).encode("utf-8") + b"\n")
        except OSError:
            pass

    def close(self):
        if self.watch:
            GLib.source_remove(self.watch)
            self.watch = None
        try:
            self.sock.close()
        except OSError:
            pass


class Control:
    """Riceve le richieste delle AI collegate e le esegue solo con il consenso dato nella finestra."""

    def __init__(self, app):
        self.app = app
        self.links = []
        self.runs = {}              # numero della scheda → comando di un'AI in corso
        self.server = None
        self.path = None
        folder = runtime_dir()
        path = os.path.join(folder, f"controllo-{os.getpid()}.sock")
        try:
            os.makedirs(folder, mode=0o700, exist_ok=True)
            if os.path.exists(path):
                os.unlink(path)
            server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            server.bind(path)
            os.chmod(path, 0o600)
            server.listen(4)
            server.setblocking(False)
        except OSError:
            return
        self.server, self.path = server, path
        GLib.io_add_watch(server.fileno(), GLib.IO_IN, self.on_connect)

    def on_connect(self, *_):
        try:
            connection, _address = self.server.accept()
        except OSError:
            return True
        self.links.append(Link(self, connection))
        return True

    def close(self):
        self.disconnect_all()
        if self.server is not None:
            self.server.close()
            try:
                os.unlink(self.path)
            except OSError:
                pass
            self.server = None

    def disconnect_all(self):
        for link in list(self.links):
            self.drop(link)

    def drop(self, link):
        if link not in self.links:
            return
        self.links.remove(link)
        if link.asking:
            window, request = link.asking
            link.asking = None
            window.cancel_request(request)
        for tab_id, run in list(self.runs.items()):
            if run["link"] is link:
                self.forget_run(run)
        link.close()
        self.app.links_changed()

    def names(self):
        return [link.name for link in self.links if link.allowed]

    def set_auto(self, link, value):
        link.auto = bool(value)
        self.app.links_changed()

    # ---- a chi si riferisce una richiesta ------------------------------------------

    def window(self):
        active = self.app.get_active_window()
        if isinstance(active, Window):
            return active
        return next((w for w in self.app.get_windows() if isinstance(w, Window)), None)

    def find_tab(self, number):
        if number is None:
            window = self.window()
            return window.current_tab() if window else None
        try:
            return self.app.tabs.get(int(number))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def describe(tab):
        return {"tab": tab.tab_id, "title": tab.title, "directory": tab.directory(),
                "shell": tab.shell, "busy": tab.command_running(),
                "active": tab is tab.owner.current_tab() and tab.owner.is_active()}

    # ---- le richieste -----------------------------------------------------------------

    def handle(self, link, message):
        op, number = message.get("op"), message.get("id")
        if op == "hello":
            return self.hello(link, number, message)
        if not link.allowed:
            return link.reply(number, False, error="The user has not allowed this connection.")
        if op == "tabs":
            return link.reply(number, tabs=[self.describe(tab) for tab in self.app.tabs.values()])
        if op == "new_tab":
            window = self.window()
            if window is None:
                return link.reply(number, False, error="Conchiglia has no open window.")
            return link.reply(number, **self.describe(window.new_tab()))
        tab = self.find_tab(message.get("tab"))
        if tab is None:
            return link.reply(number, False, error="There is no such tab. Use list_tabs.")
        if op == "read":
            try:
                lines = max(1, min(2000, int(message.get("lines") or 200)))
            except (TypeError, ValueError):
                lines = 200
            return link.reply(number, text=tab.text_from(tab.cursor_row() - lines + 1),
                              **self.describe(tab))
        if op == "interrupt":
            tab.term.feed_child(b"\x03")
            return link.reply(number)
        if op == "write":
            if tab.command_running():
                return link.reply(number, False, error="The tab is busy with a running command.")
            text = clean_input(str(message.get("text") or ""))
            if not tab.owner.insert_command(text, tab):
                return link.reply(number, False, error="Could not write to the tab.")
            return link.reply(number)
        if op == "run":
            return self.run(link, number, tab, message)
        return link.reply(number, False, error=f"Unknown request: {op}")

    @staticmethod
    def refusal(reason):
        return ("The user did not answer in time." if reason == "timeout"
                else "The user refused.")

    def hello(self, link, number, message):
        link.name = clean_input(str(message.get("client") or "AI")).strip()[:40] or "AI"
        if link.allowed:
            return link.reply(number)
        window = self.window()
        if window is None:
            return link.reply(number, False, error="Conchiglia has no open window.")

        def answered(allowed, reason=""):
            link.asking = None
            if link not in self.links:
                return
            link.allowed = allowed
            self.app.links_changed()
            if allowed:
                link.reply(number)
            else:
                link.reply(number, False, error=self.refusal(reason))

        request = window.ask(
            tr("An AI program wants to connect"),
            tr("{} will be able to read your tabs and write on the prompt. "
               "Every command it wants to run will ask you first.").format(link.name),
            tr("Allow"), answered, link=link)
        link.asking = (window, request)

    def run(self, link, number, tab, message):
        command = clean_input(str(message.get("command") or "")).strip("\n")
        if not command.strip():
            return link.reply(number, False, error="The command is empty.")
        if len(command) > 4000:     # deve poter essere letto per intero prima di dire sì
            return link.reply(number, False, error="The command is too long (over 4000 characters).")
        if tab.tab_id in self.runs:
            return link.reply(number, False,
                              error="Another command from an AI is still running in this tab.")
        try:
            timeout = max(1, min(600, int(message.get("timeout") or 60)))
        except (TypeError, ValueError):
            timeout = 60
        window = tab.owner

        def answered(allowed, reason=""):
            link.asking = None
            if link not in self.links:
                return
            if not allowed:
                return link.reply(number, False, error=self.refusal(reason))
            if tab.tab_id not in self.app.tabs:
                return link.reply(number, False, error="The tab was closed.")
            if tab.command_running() or tab.tab_id in self.runs:
                return link.reply(number, False, error="The tab is busy with a running command.")
            run = {"link": link, "id": number, "tab": tab, "row": tab.cursor_row(),
                   "timer": None}
            self.runs[tab.tab_id] = run
            if not window.run_command(command, tab):
                del self.runs[tab.tab_id]
                return link.reply(number, False, error="Could not write to the tab.")
            run["timer"] = GLib.timeout_add_seconds(timeout, self.run_expired, run)

        if link.auto and not RISKY.search(command):
            return answered(True)       # l'utente ha scelto di non farsi chiedere
        request = window.ask(tr("{} wants to run this command").format(link.name),
                             command, tr("Run"), answered, code=True, link=link)
        link.asking = (window, request)

    # ---- come finisce un comando lanciato da un'AI -------------------------------------

    def forget_run(self, run):
        if self.runs.get(run["tab"].tab_id) is not run:
            return False
        del self.runs[run["tab"].tab_id]
        if run["timer"]:
            GLib.source_remove(run["timer"])
            run["timer"] = None
        return True

    def command_finished(self, tab, status, duration):
        run = self.runs.get(tab.tab_id)
        if run is None:
            return

        def answer():
            if self.forget_run(run):
                run["link"].reply(run["id"], status=status, seconds=round(duration, 2),
                                  output=tab.text_from(run["row"]))
            return False

        # Un attimo, perché il terminale finisca di disegnare l'ultimo testo.
        GLib.timeout_add(150, answer)

    def run_expired(self, run):
        run["timer"] = None
        if self.forget_run(run):
            run["link"].reply(run["id"], running=True,
                              output=run["tab"].text_from(run["row"]))
        return False

    def tab_closed(self, tab):
        run = self.runs.get(tab.tab_id)
        if run is not None and self.forget_run(run):
            run["link"].reply(run["id"], closed=True, output="")


# --------------------------------------------------------------------------
# Il programma
# --------------------------------------------------------------------------


class App(Gtk.Application):
    def __init__(self):
        flags = getattr(Gio.ApplicationFlags, "DEFAULT_FLAGS",
                        Gio.ApplicationFlags.FLAGS_NONE)
        super().__init__(application_id=APP_ID, flags=flags)
        self.css = Gtk.CssProvider()
        self.monitor = None
        self.state = {}
        self.favorites = []
        self.ai_config = {}
        self.tabs = {}              # numero della scheda → scheda
        self.last_tab_id = 0
        self.socket = None
        self.socket_path = None
        self.fifo = None            # il canale delle shell ospitate
        self.fifo_path = None
        self.fifo_data = b""
        self.hooks = {}             # shell ospitata → il file con i suoi agganci
        self.control = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        settings = Gtk.Settings.get_default()
        if settings is not None:
            settings.set_property("gtk-application-prefer-dark-theme", True)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), self.css,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)  # sopra lo stile proprio di VTE
        self.load_css(current_theme())
        self.state = load_state()
        self.favorites = read_commands(os.path.join(config_dir(), "preferiti"))
        self.ai_config = load_ai_config()
        self.open_socket()
        self.open_fifo()
        self.control = Control(self)
        # Quando nella shell si scrive «tema nome», la finestra cambia colore con lei.
        try:
            os.makedirs(config_dir(), exist_ok=True)
            self.monitor = Gio.File.new_for_path(theme_file()).monitor_file(
                Gio.FileMonitorFlags.NONE, None)
            self.monitor.connect("changed", self.on_theme_changed)
        except (OSError, GLib.Error):
            self.monitor = None

        if MAC:
            self.mac_menu()

            self.nudge_pipe = os.pipe()
            self.nudge_watch = 0
            GLib.timeout_add(60, self.mac_nudge)

    def mac_nudge(self):
        """Sveglia la finestra quando una shell ha scritto e nessuno ha ancora letto.

        Su macOS GTK aspetta i dati in un thread a parte, con un poll che riusa
        finché i descrittori sono gli stessi, e quel poll a volte non si accorge
        di ciò che arriva: il testo resterebbe fermo fino al primo tasto premuto.
        Aggiungere o togliere un descrittore qualunque lo fa ripartire.
        """
        waiting = False
        for tab in list(self.tabs.values()):
            try:
                fd = tab.term.get_pty().get_fd()
                waiting = waiting or bool(select.select([fd], [], [], 0)[0])
            except (AttributeError, OSError, ValueError):
                continue
        if waiting:
            if self.nudge_watch:
                GLib.source_remove(self.nudge_watch)
                self.nudge_watch = 0
            else:
                self.nudge_watch = GLib.io_add_watch(self.nudge_pipe[0], GLib.IO_IN, lambda *_: True)
        return True

    def mac_menu(self):
        """La barra dei menu in cima allo schermo, e «Esci» dal Dock."""
        def act(run):
            return lambda *_: run()

        def in_window(run):
            def go(*_):
                window = self.get_active_window()
                if isinstance(window, Window):
                    run(window)
            return go

        actions = {
            "quit": act(self.quit_politely),
            "preferences": in_window(lambda w: w.open_settings()),
            "new-window": act(self.new_window),
            "new-tab": in_window(lambda w: w.new_tab()),
            "tree": in_window(lambda w: w.tree_button.set_active(not w.tree_button.get_active())),
            "ai": in_window(lambda w: w.ai_button.set_active(not w.ai_button.get_active())),
            "tiles": in_window(lambda w: w.tile_button.set_active(not w.tile_button.get_active())),
            "panel": in_window(lambda w: w.panel_button.set_active(not w.panel_button.get_active())),
        }
        for name, run in actions.items():
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", run)
            self.add_action(action)
        bar = Gio.Menu()
        for title, entries in (
                ("Shell", ((tr("New tab"), "new-tab"), (tr("New window"), "new-window"),
                           (tr("Settings…"), "preferences"))),
                (tr("View"), ((tr("Folder tree") + " (⌘B)", "tree"), (tr("Side by side") + " (⌘D)", "tiles"),
                              (tr("Commands") + " (⌘P)", "panel"), ("✦ AI (⌘I)", "ai")))):
            menu = Gio.Menu()
            for label, name in entries:
                menu.append(label, "app." + name)
            bar.append_submenu(title, menu)
        self.set_menubar(bar)

    def quit_politely(self):
        """Chiude le finestre una alla volta: ognuna chiede dei file non salvati e dei comandi in corso."""
        for window in list(self.get_windows()):
            if isinstance(window, Window):
                window.present()
                if window.on_delete():
                    return
                window.destroy()

    def do_activate(self):
        window = self.get_active_window()
        if MAC and window is not None:      # un clic sull'icona nel Dock torna alla finestra
            window.present()
            return
        self.new_window()

    def do_shutdown(self):
        if self.control is not None:
            self.control.close()
        if self.socket is not None:
            self.socket.close()
            try:
                os.unlink(self.socket_path)
            except OSError:
                pass
        if self.fifo is not None:
            os.close(self.fifo)
        for path in [self.fifo_path, *self.hooks.values()]:
            discard(path)
        Gtk.Application.do_shutdown(self)

    def new_window(self):
        window = Window(self)
        window.show_all()
        window.present()

    def effects_on(self):
        """Gli effetti nel terminale: accesi, a meno che l'utente o il sistema li abbiano spenti."""
        if not self.state.get("animazioni", True):
            return False
        settings = Gtk.Settings.get_default()
        return settings is None or settings.get_property("gtk-enable-animations")

    def set_effects(self, enabled):
        self.state["animazioni"] = bool(enabled)
        save_state(self.state)

    def background_mode(self):
        """Com'è lo sfondo delle finestre: "opaco", "traslucido" oppure "smerigliato"."""
        mode = self.state.get("sfondo")
        if mode not in ("opaco", "traslucido", "smerigliato"):
            mode = "traslucido" if self.state.get("traslucida") else "opaco"
        return mode

    def opacity_setting(self):
        """Il valore scelto con la barra: quanto resta pieno il colore dello sfondo."""
        try:
            return min(1.0, max(0.4, float(self.state.get("opacita", 0.85))))
        except (TypeError, ValueError):
            return 0.85

    def opacity(self):
        """Quanto è pieno il colore dello sfondo: 1 è opaco, meno lascia vedere quello che c'è sotto."""
        return 1.0 if self.background_mode() == "opaco" else self.opacity_setting()

    def set_background(self, mode=None, opacity=None):
        if mode in ("opaco", "traslucido", "smerigliato"):
            self.state["sfondo"] = mode
            self.state.pop("traslucida", None)
        if opacity is not None:
            self.state["opacita"] = round(min(1.0, max(0.4, float(opacity))), 3)
        save_state(self.state)
        self.on_theme_changed()

    def links_changed(self):
        """Mostra o nasconde, in ogni finestra, la spia dell'AI collegata."""
        links = [link for link in self.control.links if link.allowed] if self.control else []
        names = ", ".join(link.name for link in links)
        auto = any(link.auto for link in links)
        for window in self.get_windows():
            if isinstance(window, Window):
                badge = window.ai_badge
                badge.set_visible(bool(links))
                badge.set_label("⇄ AI ⚡" if auto else "⇄ AI")
                context = badge.get_style_context()
                if auto:
                    context.add_class("automatica")
                else:
                    context.remove_class("automatica")
                badge.set_tooltip_text(
                    (tr("AI connected: {} — runs commands without asking") if auto
                     else tr("AI connected: {}")).format(names))

    def register_tab(self):
        self.last_tab_id += 1
        return self.last_tab_id

    # ---- quello che le shell raccontano ---------------------------------------

    def open_socket(self):
        """L'indirizzo a cui le shell delle schede dicono che cosa stanno eseguendo."""
        folder = runtime_dir()
        try:
            os.makedirs(folder, mode=0o700, exist_ok=True)
            for name in os.listdir(folder):   # avanzi di finestre chiuse male
                match = re.fullmatch(r"(?:eventi|controllo|agganci)-(\d+)\.(?:sock|fifo|bash|zsh)", name)
                if match and not process_alive(match.group(1)):
                    discard(os.path.join(folder, name))
            path = os.path.join(folder, f"eventi-{os.getpid()}.sock")
            if os.path.exists(path):
                os.unlink(path)
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
            sock.bind(path)
            os.chmod(path, 0o600)
            if MAC:                     # di suo un messaggio non potrebbe superare 2 KB
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)
            sock.setblocking(False)
        except OSError:
            return
        self.socket, self.socket_path = sock, path
        GLib.io_add_watch(sock.fileno(), GLib.IO_IN, self.on_socket)

    def on_socket(self, *_):
        while True:
            try:
                data = self.socket.recv(65536)
            except (BlockingIOError, InterruptedError):
                break
            except OSError:
                return False
            try:
                message = json.loads(data.decode("utf-8", "replace"))
                tab = self.tabs.get(int(message.get("tab", 0)))
            except (ValueError, TypeError, AttributeError):
                continue
            if tab is not None and isinstance(tab.owner, Window):
                tab.owner.on_shell_event(tab, message)
        return True

    # ---- le shell ospitate ------------------------------------------------------

    def open_fifo(self):
        """Il canale su cui scrivono le shell ospitate: bash non sa usare l'indirizzo qui sopra."""
        folder = runtime_dir()
        path = os.path.join(folder, f"eventi-{os.getpid()}.fifo")
        try:
            os.makedirs(folder, mode=0o700, exist_ok=True)
            if os.path.lexists(path):
                os.unlink(path)
            os.mkfifo(path, 0o600)
            fifo = os.open(path, os.O_RDWR | os.O_NONBLOCK)
        except OSError:
            return
        self.fifo, self.fifo_path = fifo, path
        GLib.io_add_watch(fifo, GLib.IO_IN, self.on_fifo)

    def on_fifo(self, *_):
        while True:
            try:
                data = os.read(self.fifo, 65536)
            except (BlockingIOError, InterruptedError):
                break
            except OSError:
                return False
            if not data:
                break
            self.fifo_data += data
        *records, self.fifo_data = self.fifo_data.split(b"\x1e")
        if len(self.fifo_data) > 65536:     # un messaggio che non finisce mai non è un messaggio
            self.fifo_data = b""
        for record in records:
            fields = record.decode("utf-8", "replace").split("\x1f")
            try:
                tab = self.tabs.get(int(fields[1]))
            except (ValueError, IndexError):
                continue
            if tab is not None and tab.shell != "conchiglia" and isinstance(tab.owner, Window):
                tab.owner.on_hosted_event(tab, fields[0], fields[2:])
        return True

    def shell_kind(self):
        """La shell delle schede nuove: quella di Conchiglia, o una ospitata scelta nelle impostazioni."""
        kind = self.state.get("shell", "conchiglia")
        return kind if kind in dict(hosted_shells()) else "conchiglia"

    def set_shell(self, kind):
        if kind in dict(HOSTED_SHELLS) and self.state.get("shell", "conchiglia") != kind:
            self.state["shell"] = kind
            save_state(self.state)

    def hosted_command(self, kind):
        """Come si avvia una shell ospitata con i suoi agganci: (comando, variabili); (None, []) se non si può."""
        program = shutil.which(kind) if kind in ("bash", "zsh") else None
        if not program or not self.fifo_path:
            return None, []
        path = self.hooks.get(kind)
        if path is None:
            path = os.path.join(os.path.dirname(self.fifo_path), f"agganci-{os.getpid()}.{kind}")
            files = {path: BASH_HOOKS} if kind == "bash" else {
                os.path.join(path, ".zshenv"): ZSH_ENV, os.path.join(path, ".zshrc"): ZSH_RC}
            try:
                if kind == "zsh":
                    os.makedirs(path, mode=0o700, exist_ok=True)
                for name, text in files.items():
                    with open(name, "w", encoding="utf-8") as f:
                        f.write(text)
                    os.chmod(name, 0o600)
            except OSError:
                discard(path)
                return None, []
            self.hooks[kind] = path
        if kind == "bash":
            return [program, "--rcfile", path], []
        # zsh legge i suoi file da ZDOTDIR: gli si dà la cartella degli agganci,
        # che rimettono a posto quella dell'utente prima di caricare i suoi.
        extra = [f"ZDOTDIR={path}"]
        if "ZDOTDIR" in os.environ:
            extra.append(f"CONCHIGLIA_ZDOTDIR={os.environ['ZDOTDIR']}")
        return [program], extra

    # ---- preferiti ---------------------------------------------------------------

    def is_favorite(self, command):
        return command in self.favorites

    def toggle_favorite(self, command):
        added = command not in self.favorites
        if added:
            self.favorites.append(command)
        else:
            self.favorites.remove(command)
        write_commands(os.path.join(config_dir(), "preferiti"), self.favorites)
        for window in self.get_windows():
            if isinstance(window, Window):
                window.panel.favorites_changed(command, added)

    # ---- assistente AI ---------------------------------------------------------------

    def open_ai_settings(self, parent):
        dialog = AISettings(parent, self.ai_config)
        if dialog.run() == Gtk.ResponseType.OK:
            self.ai_config = dialog.result()
            try:
                save_ai_config(self.ai_config)
            except OSError as error:
                message = Gtk.MessageDialog(
                    transient_for=parent, modal=True,
                    message_type=Gtk.MessageType.ERROR,
                    buttons=Gtk.ButtonsType.CLOSE,
                    text=tr("Cannot save the AI settings"))
                message.format_secondary_text(str(error))
                message.run()
                message.destroy()
        dialog.destroy()

    # ---- aspetto -------------------------------------------------------------------

    def load_css(self, name):
        theme = THEMES.get(name, THEMES[DEFAULT_THEME])
        bg, fg, accent, panel = (theme[k] for k in ("bg", "fg", "accent", "panel"))
        cursor, select = theme["cursor"], theme["select"]
        # Con la finestra traslucida lo sfondo lo dipinge solo la finestra, con il
        # suo canale alfa; quello che le sta sopra è trasparente, sennò gli strati
        # si sommerebbero e ogni zona avrebbe una trasparenza diversa.
        opacity = self.opacity()
        solid = opacity >= 0.995
        back = bg if solid else f"alpha({bg}, {opacity:.3f})"
        layer = bg if solid else "transparent"
        side = panel if solid else f"alpha({panel}, 0.45)"
        gaps = f"alpha({fg}, 0.12)" if solid else "transparent"
        frame = "none" if solid else f"inset 0 0 0 1px alpha({fg}, 0.10)"
        glass = ""
        if self.background_mode() == "smerigliato":
            # Niente di trasparente davvero: sotto a tutto c'è la copia sfocata dello
            # sfondo del desktop, velata dal colore del tema e da una grana leggera.
            tint = f"alpha({bg}, {opacity:.3f})"
            layers = [(f"linear-gradient({tint}, {tint})", "auto", "no-repeat")]
            grain = grain_image()
            if grain:
                layers.append((f'url("{GLib.filename_to_uri(grain, None)}")', "auto", "repeat"))
            image = frosted_image()
            if image:
                layers.append((f'url("{GLib.filename_to_uri(image, None)}")', "cover", "no-repeat"))
            else:
                layers.append((f"linear-gradient(135deg, {accent}, {theme['palette'][5]})",
                               "auto", "no-repeat"))
            back = "transparent"
            paint = f"""
            background-color: {bg};
            background-image: {", ".join(layer[0] for layer in layers)};
            background-size: {", ".join(layer[1] for layer in layers)};
            background-repeat: {", ".join(layer[2] for layer in layers)};"""
            # Di solito lo dipinge la cornice della finestra, che sta sotto a tutto, barra
            # del titolo compresa. Ingrandita o a tutto schermo la cornice non c'è: lo
            # dipingono la finestra e la barra, allineati in alto perché combacino.
            glass = f"""
        window.conchiglia decoration {{{paint}
            background-position: center;
        }}
        window.conchiglia.maximized, window.conchiglia.fullscreen,
        window.conchiglia.maximized headerbar.conchiglia,
        window.conchiglia.fullscreen headerbar.conchiglia {{{paint}
            background-position: center top;
        }}
            """
        green, red, amber, violet = (theme["palette"][i] for i in (2, 1, 3, 5))
        css = f"""
        @keyframes dissolvenza {{
            from {{ opacity: 0; }}
            to   {{ opacity: 1; }}
        }}
        @keyframes arrivo {{
            from {{ background-color: alpha({accent}, 0.45); }}
            to   {{ background-color: alpha({accent}, 0); }}
        }}
        @keyframes rifiuto {{
            from {{ background-color: alpha({red}, 0.30); }}
            to   {{ background-color: {side}; }}
        }}

        window.conchiglia {{
            background-color: {back};
        }}
        window.conchiglia .scheda {{
            background-color: {layer};
        }}
        headerbar.conchiglia {{
            background: {back};
            border: none;
            box-shadow: none;
            min-height: 38px;
        }}
        headerbar.conchiglia .title {{
            color: {accent};
            font-weight: bold;
        }}
        headerbar.conchiglia button {{
            color: {fg};
        }}
        headerbar.conchiglia button:checked {{
            color: {accent};
            background: alpha({accent}, 0.14);
            box-shadow: none;
            border-color: transparent;
        }}
        window.conchiglia vte-terminal {{
            padding: 4px 14px 12px 14px;
        }}
        headerbar.conchiglia button.assistente {{
            color: alpha({fg}, 0.6);
            font-weight: bold;
            transition: color 300ms ease, background-color 300ms ease, box-shadow 300ms ease;
        }}
        headerbar.conchiglia button.assistente:checked {{
            color: {violet};
            background: alpha({violet}, 0.18);
            box-shadow: inset 0 0 0 1px alpha({violet}, 0.55);
        }}
        .biglietto {{
            color: {fg};
            background-color: alpha({panel}, 0.96);
            border: 1px solid alpha({violet}, 0.55);
            border-radius: 10px;
            padding: 8px 14px;
        }}
        .biglietto.errore {{
            border-color: alpha({red}, 0.7);
        }}
        .linea.pensa {{ background-color: alpha({violet}, 0.35); }}
        .bagliore.pensa {{
            background-image: linear-gradient(to right, alpha({violet}, 0),
                                              {violet}, alpha({violet}, 0));
        }}
        headerbar.conchiglia button.collegata {{
            color: {green};
            font-weight: bold;
        }}
        headerbar.conchiglia button.collegata.automatica {{
            color: {amber};
            background: alpha({amber}, 0.14);
        }}
        .richiesta {{
            background-color: alpha({accent}, 0.16);
            border-bottom: 1px solid alpha({accent}, 0.45);
            padding: 10px 14px;
        }}
        .richiesta .titolo {{
            font-weight: bold;
            color: {fg};
        }}
        .richiesta label {{
            color: {fg};
        }}
        .richiesta .comando {{
            font-family: {MONOSPACE};
        }}
        .velo {{
            background-color: {bg};
        }}
        .riempimento {{
            border-radius: 7px;
            background-image: linear-gradient(to right, alpha({green}, 0.26),
                                              alpha({green}, 0.24) 72%, alpha({green}, 0.08));
            transition: background-image 350ms ease;
        }}
        .riempimento.fallito {{
            background-image: linear-gradient(to right, alpha({red}, 0.30),
                                              alpha({red}, 0.28) 72%, alpha({red}, 0.10));
        }}
        .linea {{
            background-color: alpha({accent}, 0.25);
            transition: background-color 350ms ease;
        }}
        .linea.riuscita {{ background-color: alpha({green}, 0.9); }}
        .linea.fallita {{ background-color: alpha({red}, 0.9); }}
        .bagliore {{
            background-image: linear-gradient(to right, alpha({accent}, 0),
                                              {accent}, alpha({accent}, 0));
        }}
        .scheda.appare {{
            animation: dissolvenza 450ms ease-out;
        }}

        .affiancati {{
            background-color: {gaps};
        }}
        .riquadro {{
            background-color: {layer};
            box-shadow: {frame};
        }}
        .riquadro .testata {{
            color: alpha({fg}, 0.55);
            background-color: alpha({fg}, 0.04);
            padding: 2px 6px 2px 12px;
            min-height: 26px;
            box-shadow: inset 0 2px alpha({accent}, 0);
            transition: background-color 300ms ease, color 300ms ease, box-shadow 300ms ease;
        }}
        .riquadro.attivo .testata {{
            color: {accent};
            background-color: alpha({accent}, 0.14);
            box-shadow: inset 0 2px {accent};
        }}
        .riquadro .testata button {{
            min-height: 20px;
            min-width: 20px;
            padding: 0;
            color: alpha({fg}, 0.6);
        }}

        notebook.schede, notebook.schede > stack {{
            background: {layer};
        }}
        notebook.schede > header {{
            background: {layer};
            border: none;
            box-shadow: none;
            padding: 0 8px 4px 8px;
        }}
        notebook.schede > header tabs {{
            margin: 0;
        }}
        notebook.schede > header tab {{
            color: alpha({fg}, 0.55);
            background: none;
            border: none;
            box-shadow: none;
            border-radius: 8px;
            margin: 0 2px;
            padding: 2px 6px 2px 12px;
            min-height: 26px;
            transition: background-color 220ms ease, color 220ms ease;
        }}
        notebook.schede > header tab:hover {{
            background: alpha({fg}, 0.07);
        }}
        notebook.schede > header tab:checked {{
            color: {accent};
            background: alpha({accent}, 0.14);
        }}
        notebook.schede > header tab button {{
            min-height: 20px;
            min-width: 20px;
            padding: 0;
            color: alpha({fg}, 0.6);
        }}

        .pannello {{
            background-color: {side};
            border-left: 1px solid alpha({fg}, 0.08);
        }}
        .editore, .editore textview, .editore textview text {{
            background-color: {layer};
            color: {fg};
            caret-color: {cursor};
        }}
        .editore textview text selection {{
            background-color: {select};
            color: {fg};
        }}
        .editore .stato {{
            background-color: alpha({fg}, 0.05);
            color: alpha({fg}, 0.55);
            font-size: smaller;
            padding: 3px 12px;
        }}
        .editore .stato .errore {{ color: {red}; }}
        paned.centro > separator {{
            background-image: none;
            background-color: alpha({fg}, 0.14);
            min-height: 4px;
        }}
        .albero {{
            background-color: {side};
            border-right: 1px solid alpha({fg}, 0.08);
        }}
        .albero .titolo {{
            color: {accent};
            font-weight: bold;
        }}
        .albero .nota {{
            color: alpha({fg}, 0.5);
            font-size: smaller;
        }}
        .albero scrolledwindow, .albero treeview.view {{
            background-color: transparent;
            color: alpha({fg}, 0.85);
        }}
        .albero treeview.view:hover {{
            background-color: alpha({fg}, 0.06);
        }}
        .albero treeview.view:selected {{
            background-color: alpha({accent}, 0.20);
            color: {fg};
        }}
        .albero treeview.appare {{
            animation: dissolvenza 450ms ease-out;
        }}
        .pannello.occupato {{
            animation: rifiuto 500ms ease-out;
        }}
        .pannello list {{
            background: transparent;
        }}
        .pannello row {{
            padding: 0;
            margin: 1px 6px;
            border-radius: 8px;
            transition: background-color 160ms ease;
        }}
        .pannello row:hover {{
            background-color: alpha({fg}, 0.07);
        }}
        .pannello row.nuovo {{
            animation: arrivo 2400ms ease-out;
        }}
        .pannello .entra {{
            animation: dissolvenza 1000ms ease-out;
        }}
        .pannello .comando {{
            font-family: {MONOSPACE};
            color: {fg};
        }}
        .pannello .nota {{
            color: alpha({fg}, 0.5);
            font-size: smaller;
        }}
        .pannello .idle {{ color: alpha({fg}, 0.35); }}
        .pannello .ok   {{ color: {green}; }}
        .pannello .bad  {{ color: {red}; }}
        .pannello spinner {{ color: {accent}; }}
        .pannello .azioni {{
            opacity: 0;
            transition: opacity 200ms ease;
        }}
        .pannello row:hover .azioni {{
            opacity: 1;
        }}
        .pannello .azioni button {{
            min-height: 24px;
            min-width: 24px;
            padding: 2px;
            color: alpha({fg}, 0.75);
        }}
        .pannello .azioni button:hover {{
            color: {accent};
        }}
        .pannello stackswitcher button {{
            min-height: 26px;
            min-width: 0;
            padding: 2px 4px;
        }}
        .pannello stackswitcher button:checked {{
            color: {accent};
        }}
        {glass}
        """
        self.css.load_from_data(css.encode())

    def on_theme_changed(self, *_):
        name = current_theme()
        self.load_css(name)
        for tab in self.tabs.values():
            tab.apply_theme(name)
        for window in self.get_windows():
            if isinstance(window, Window):
                window.editor.apply_theme(name)


def main():
    # Lo stesso nome per programma e finestra: così il desktop sa che icona mostrare.
    GLib.set_prgname(APP_ID)
    GLib.set_application_name(TITLE)
    Gtk.Window.set_default_icon_name(APP_ID)
    return App().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
