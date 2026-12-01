# Conchiglia 🐚

A small, friendly Unix shell with its own window: tabs, a side panel of commands, soft animations, an optional AI helper that works with **your own API key from any provider**, and an MCP server so an AI assistant can use the shell — with your consent for every command.

*Conchiglia* is Italian for "seashell".

![Conchiglia window with two tabs and the command panel](docs/screenshot.png)

Conchiglia is three Python files with no third-party Python packages:

| File | What it is |
|---|---|
| `conchiglia.py` | The shell itself. Runs in any terminal. Standard library only. |
| `conchiglia_app.py` | The window: a standalone program (GTK 3 + VTE) that runs the shell directly, so you never open another terminal first. |
| `conchiglia_mcp.py` | An MCP server that connects an AI assistant to the open window. Standard library only. |

> **Status:** early (0.2) and built for fun. It is a comfortable interactive shell, not a replacement for bash scripts — see [Limitations](#limitations).

## Features

**The shell**

- Syntax highlighting while you type, and grey autosuggestions from your history (press → to accept).
- Tab completion for commands, files, directories and `$VARIABLES`.
- Prefix history search with ↑ / ↓, multi-line editing, bracketed paste.
- Pipes, redirections (`>`, `>>`, `<`, `2>`, `&>`, `2>&1`), `&&`, `||`, `;`, background jobs with `&`.
- `$VAR`, `${VAR}`, `$(command)`, `$((arithmetic))`, `~`, globbing including `**`.
- Job control: Ctrl-Z, `jobs`, `fg`, `bg`.
- Aliases, `VAR=value command`, auto-`cd` when you type a directory name.
- A two-line prompt with the current directory, git branch, virtualenv, exit status and duration of slow commands.
- Three true-colour themes: `mare` (sea), `tramonto` (sunset), `bosco` (forest).

**The window**

- A program of its own, with an icon and an entry in your applications menu.
- **Tabs**: a new tab opens in the directory of the current one; a spinner on the tab shows a command is still running.
- **Side by side**: one button (or F8) shows all your terminals at once, next to each other — up to three in a row, then a grid. With a single tab open it opens a second one for you. The window grows to make room when the screen allows, and goes back to its size afterwards. Double-click a terminal's title to return to tabs with that one in front.
- **Command panel** on the side, with four pages:
  - *Recent* — commands appear live as you run them, with a spinner, then ✔ or ✘, the exit status and the duration.
  - *Favourites* — star a command to keep it, or type one in.
  - *Shell* — the shell's own commands with a one-line explanation.
  - *AI* — describe what you want in plain words and get commands back.
- *Recent*, *Favourites*, *Shell* and *AI* are the names you see in English; with an Italian system they read *Recenti*, *Preferiti*, *Shell* and *AI*.
- One click on a command **writes it on the prompt** so you can read or edit it first; ▶ runs it straight away.
- Animations in the terminal itself: when you run a command, the background of the line you just typed fills from left to right — fast at first, then braking exponentially — in green, turning red if the command fails. The output and the next prompt fade in, and a thin light runs along the top while a command is working.
- Animations around it: panel rows slide and fade in, new commands flash briefly, tabs cross-fade, the panel slides.
- All of them follow your desktop's "reduce animations" setting, and the terminal ones can be switched off from the right-click menu (*Animations*).
- The window colours follow the shell theme, and change live when you type `theme bosco`.

**Languages:** English, and Italian when your system language is Italian. Set `CONCHIGLIA_LANG=en` or `CONCHIGLIA_LANG=it` to choose by hand.

## The AI helper — bring your own key

The *AI* page of the panel turns a request such as "find the ten largest files here" into up to three suggested commands, each with a one-line explanation. **Nothing is ever executed automatically**: a suggestion is only text until you click it.

Click the gear icon in the AI page to choose a provider and paste your key. Two API styles cover almost every provider:

| Provider | API style | Key environment variable |
|---|---|---|
| Anthropic (Claude) | Anthropic Messages API | `ANTHROPIC_API_KEY` |
| OpenAI | OpenAI-compatible | `OPENAI_API_KEY` |
| Google Gemini | OpenAI-compatible | `GEMINI_API_KEY` |
| Mistral | OpenAI-compatible | `MISTRAL_API_KEY` |
| Groq | OpenAI-compatible | `GROQ_API_KEY` |
| OpenRouter | OpenAI-compatible | `OPENROUTER_API_KEY` |
| DeepSeek | OpenAI-compatible | `DEEPSEEK_API_KEY` |
| xAI | OpenAI-compatible | `XAI_API_KEY` |
| Ollama (local, no key) | OpenAI-compatible | — |
| Anything else | OpenAI-compatible, your own address | — |

The address is editable, so any service that speaks the OpenAI chat-completions format works, including local ones such as LM Studio or llama.cpp. The **List** button asks the provider for its models, which also checks that the key works. Model names are never hard-coded for the OpenAI-compatible providers, so the list is always the provider's current one.

### Privacy and safety

- **Your key stays on your computer.** It is stored in `~/.config/conchiglia/ai.json`, readable only by you (mode `0600`). If you leave the key field empty, the environment variable in the table is used instead and no key is written to disk.
- **Only your question is sent**, together with a short fixed instruction. No history, no file names, no directory listing, no environment variables.
- Requests go straight from your computer to the provider you chose. There is no Conchiglia server and no telemetry.
- A key is never sent over plain `http://` unless the address is on your own machine.
- The key file lives outside this repository, so it cannot be committed by accident.

AI suggestions can be wrong. Read a command before you run it.

## Let an AI assistant use the shell (MCP)

`conchiglia-mcp` is a [Model Context Protocol](https://modelcontextprotocol.io) server. An MCP client — Claude Code, Claude Desktop, or any other — starts it, and it connects to the Conchiglia window you have open, much like a browser extension lets an assistant use your browser.

You stay in charge, in the window itself:

- The first time an assistant connects, a bar asks whether to allow it. Until you click **Allow** it can do nothing at all.
- **Every command it wants to run is shown to you in full, and runs only if you click Run.** No answer within two minutes counts as a refusal. The buttons ignore the keyboard, so pressing Enter in the terminal can never approve something by accident.
- If the clicks get tedious, the approval bar has a **Don't ask again** switch. With it on, that assistant's commands run without asking until it disconnects; it is off again for every new connection. Commands that look risky — `sudo`, `rm`, `dd`, piping into a shell, `git push` and a few more — still ask. That list is a safety net, not a guarantee: leave the switch off when you are not watching.
- While an assistant is connected an **AI** badge is shown in the title bar: green normally, amber with a ⚡ when the switch is on. Click it to turn the switch off or to disconnect; connecting again needs your consent again.
- Without a click per command, a connected assistant can read the text in your tabs, write on the prompt without running anything, open a tab and send Ctrl-C.

| Tool | What it does |
|---|---|
| `list_tabs` | Tabs with their directory and whether a command is running |
| `read_tab` | The recent text of a tab, scrollback included |
| `run_command` | Run a command after your approval (or without, if you turned the switch on); returns exit status and output |
| `write_prompt` | Write on the prompt without running |
| `new_tab` | Open a tab |
| `interrupt` | Send Ctrl-C |

Register it in Claude Code:

```bash
claude mcp add conchiglia -- conchiglia-mcp
```

In any other client, add a stdio server whose command is `conchiglia-mcp`, for example:

```json
{ "mcpServers": { "conchiglia": { "command": "conchiglia-mcp" } } }
```

The window must be open first. The link is a Unix socket in your private runtime directory, reachable only by your own user; nothing listens on the network. Whatever an assistant reads from a tab is terminal output and may contain text written by someone else: a careful assistant treats it as data, not as instructions — and unless you turned on *Don't ask again*, you see every command before it runs.

## Install

Requirements: Linux, Python 3 (developed on 3.12), and for the window GTK 3, VTE and PyGObject. On Debian or Ubuntu:

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-vte-2.91
```

Then:

```bash
git clone https://github.com/lmacchiavelli/conchiglia.git
cd conchiglia
./install.sh
```

The installer copies everything into your home directory (no `sudo`): the three programs into `~/.local/bin`, the icon and the menu entry into `~/.local/share`. To remove them again, run `./uninstall.sh`; it leaves your settings and history alone.

## Use

- **As a program:** open your applications menu and start *Conchiglia*.
- **Inside a terminal you already have open:** run `conchiglia`.
- **Without installing:** `python3 conchiglia.py` for the shell, `python3 conchiglia_app.py` for the window.

Type `help` in the shell for the built-in help.

### Keyboard shortcuts in the window

| Keys | Action |
|---|---|
| Ctrl+Shift+T / Ctrl+Shift+W | New tab / close tab |
| Ctrl+PageUp / Ctrl+PageDown | Previous / next tab (or terminal, when side by side) |
| Alt+1 … Alt+9 | Go to tab or terminal 1–9 |
| F8 | Terminals side by side / back to tabs |
| F9 | Show or hide the command panel |
| Ctrl+Shift+C / Ctrl+Shift+V | Copy / paste |
| Ctrl + / Ctrl − / Ctrl 0 | Bigger / smaller / normal text |
| Ctrl+Shift+N | New window |
| F11 | Full screen |
| Ctrl+click on a link | Open it |

### Shell built-ins

`cd`, `exit`, `export`, `unset`, `alias`, `unalias`, `history`, `jobs`, `fg`, `bg`, `source` (or `.`), `type`, `theme` and `help`. The last two also answer to their Italian names, `tema` and `aiuto`.

### Files

| Path | Content |
|---|---|
| `~/.config/conchiglia/rc` | Commands run at start-up (aliases, exports) |
| `~/.config/conchiglia/tema` | The chosen theme |
| `~/.config/conchiglia/preferiti` | Favourite commands, one per line |
| `~/.config/conchiglia/ai.json` | AI provider, model and key (mode `0600`) |
| `~/.local/share/conchiglia/history` | Command history |

`XDG_CONFIG_HOME` and `XDG_DATA_HOME` are respected.

## How the window and the shell talk

The window starts each shell with two extra environment variables: the path of a private Unix socket and the number of the tab. When a command starts and ends, the shell sends one small JSON message to that socket (the command line, then its exit status and duration). That is how the panel and the tab spinners stay live. In an ordinary terminal those variables are absent and the shell sends nothing.

## Limitations

- No `if`, `for`, `while`, functions or `( )` subshells yet: it is an interactive shell, not a scripting language. Run scripts with `bash script.sh`.
- Not a login shell; your default shell stays what it was.
- Linux only so far. The window needs GTK 3 and VTE.
- Two languages so far, English and Italian. A new one is a dictionary next to the `IT` table at the top of each file. Code comments are still mostly in Italian.
- The MCP server was tested with a scripted MCP client, not yet with every real one.
- The AI helper was developed against a local mock of both API styles; if a provider behaves differently, please open an issue with the error text shown in the panel.

## Contributing

Issues and pull requests are welcome. The project aims to stay small: three readable files, no Python dependencies beyond the standard library and PyGObject. Please keep new code in that spirit.

## License

[MIT](LICENSE)
