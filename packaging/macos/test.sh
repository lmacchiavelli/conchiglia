#!/bin/bash
# Tries Conchiglia.app as a person would: opens it, types in it, looks at what happened.
# It types on the real keyboard focus, so run it on a test machine, not on your own.
set -uo pipefail
app=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
shots=${2:-shots}
mkdir -p "$shots"
bin="$app/Contents/MacOS/Conchiglia"
failed=0
check() { if eval "$2"; then echo "ok    $1"; else echo "FAIL  $1"; failed=1; fi; }
keys() { osascript -e "tell application \"System Events\" to $1"; sleep "${2:-1}"; }
type_line() { keys "keystroke \"$1\"" 0.5; keys "key code 36" "${2:-2}"; }
shot() { screencapture -x "$shots/$1.png"; }

check "the shell runs a command" '[ "$("$bin" --shell -c "echo ciao | tr a-z A-Z")" = CIAO ]'
check "the MCP server answers" 'echo "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"initialize\",\"params\":{}}" | "$bin" --mcp | grep -q serverInfo'

check "secure connections work" '"$bin" --check'

rm -f /tmp/conchiglia-*.txt
env -i HOME="$HOME" USER="$USER" SHELL=/bin/zsh PATH=/usr/bin:/bin:/usr/sbin:/sbin \
    open --stdout "$shots/output.txt" --stderr "$shots/errors.txt" "$app"
for _ in $(seq 40); do ls ~/.cache/conchiglia/eventi-*.sock >/dev/null 2>&1 && break; sleep 1; done
sleep 8
check "the window is running" 'pgrep -f "Conchiglia.app/Contents/MacOS/Conchiglia$" >/dev/null'
if [ $failed = 1 ]; then
    tail -50 "$shots/errors.txt" "$shots/output.txt"
    cp ~/Library/Logs/DiagnosticReports/Conchiglia* "$shots/" 2>/dev/null
    exit 1
fi
osascript -e "tell application \"System Events\" to set frontmost of (first process whose unix id is $(pgrep -f 'Conchiglia.app/Contents/MacOS/Conchiglia$' | head -1)) to true"
sleep 2
# Nobody has touched a key yet: the shell must be waiting for one, with its prompt already read.
# (The title of the window comes from the shell, together with the prompt.)
title() { osascript -e 'tell application "System Events" to get name of window 1 of (first process whose name is "Conchiglia")'; }
idle() { title | tee /dev/stderr | grep -q "· conchiglia" && ! sample "$(pgrep -n -f -- "Conchiglia --shell")" 1 2>/dev/null | grep -q tcsetattr; }
sleep 3
shot 1-start
check "the prompt appears by itself" idle
type_line "echo uno > /tmp/conchiglia-1.txt"
check "typing a command runs it" 'grep -q uno /tmp/conchiglia-1.txt'
type_line "env > /tmp/conchiglia-env.txt"
check "PATH has Homebrew" 'grep -E "^PATH=.*(/usr/local/bin|/opt/homebrew/bin)" /tmp/conchiglia-env.txt >/dev/null'
check "LANG is set" 'grep -E "^LANG=.._...UTF-8" /tmp/conchiglia-env.txt'
check "the bundle's variables do not leak" '! grep -E "^(GTK_|GDK_|GI_TYPELIB|PANGO_)" /tmp/conchiglia-env.txt'
type_line "cd /usr/share"
keys 'keystroke "t" using command down' 3
type_line "pwd > /tmp/conchiglia-2.txt"
check "Cmd+T opens a tab in the same folder" 'grep -qx /usr/share /tmp/conchiglia-2.txt'
printf 'incollato' | pbcopy
keys 'keystroke "echo "' 0.5
keys 'keystroke "v" using command down' 1
type_line " > /tmp/conchiglia-3.txt"
check "Cmd+V pastes" 'grep -q incollato /tmp/conchiglia-3.txt'
keys 'keystroke "echo a"' 0.5
keys 'key code 5 using option down' 0.5        # Option+G: © on a US keyboard
type_line " > /tmp/conchiglia-4.txt"
check "Option writes its characters" 'grep -q "a©" /tmp/conchiglia-4.txt'
type_line "ls /"
type_line "sleep 4 && echo da solo" 7
shot 1b-alone
check "output appears by itself after a while" idle
type_line "sleep 30" 1
keys 'keystroke "c" using control down' 2
type_line "echo dopo > /tmp/conchiglia-5.txt"
check "Ctrl+C stops a command" 'grep -q dopo /tmp/conchiglia-5.txt'
keys 'keystroke "b" using command down' 2
osascript -e 'tell application "System Events" to set position of window 1 of (first process whose frontmost is true) to {-180, 30}' >/dev/null 2>&1
keys 'keystroke "d" using command down' 3
shot 2-tree-and-tiles
keys 'keystroke "d" using command down' 2
shot 2b-one-tab
printf 'riga\n' > /tmp/conchiglia-6.txt
type_line "edit /tmp/conchiglia-6.txt" 3
keys 'keystroke "prova "' 1
keys 'keystroke "s" using command down' 1
shot 3-editor
check "the editor saves with Cmd+S" 'grep -q "prova riga" /tmp/conchiglia-6.txt'
keys 'keystroke "w" using command down' 1
keys 'keystroke "," using command down' 3
shot 4-settings
keys 'key code 53' 1
osascript -e "tell application \"System Events\" to get name of every menu bar item of menu bar 1 of (first process whose frontmost is true)"
keys 'keystroke "q" using command down' 4
shot 5-end
check "Cmd+Q closes it" '! pgrep -f "Conchiglia.app/Contents/MacOS/Conchiglia$" >/dev/null'

mkdir -p ~/.config/conchiglia
echo '{"shell": "zsh"}' > ~/.config/conchiglia/finestra.json
open "$app"
sleep 9
shot 6-zsh
type_line "echo \$ZSH_VERSION > /tmp/conchiglia-7.txt" 3
check "the window hosts zsh" 'grep -q "^5" /tmp/conchiglia-7.txt'
shot 7-zsh
keys 'keystroke "q" using command down' 3
tail -40 "$shots/errors.txt"
exit $failed
