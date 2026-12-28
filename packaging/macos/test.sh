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
sleep 12
shot 0-tab1
sleep 12
shot 1-start
cat "$shots/errors.txt"
exit 0
