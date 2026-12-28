<p align="center"><img src="icons/conchiglia-256.png" width="128" height="128" alt="The Conchiglia icon: a seashell on a dark terminal"></p>

# Conchiglia 🐚

**The terminal where you can just say what you want.** Write *go to the work folder on my desktop*, press Enter, and the command appears on your prompt, ready to run — with your own AI key, and nothing runs until you press Enter again.

![A Conchiglia window: a sentence typed on the prompt turns into a command, twice](docs/demo.gif)

<sub>Recorded in a real Conchiglia window. For the recording the AI's answers came from a local stand-in, not from a provider.</sub>

**[Install](#install)** · **[AI on the prompt](#ai-on-the-prompt--bring-your-own-key)** · **[Use it with bash or zsh](#using-bash-or-zsh-in-the-window)** · **[Let an AI assistant use it (MCP)](#let-an-ai-assistant-use-the-shell-mcp)**

Conchiglia is a small, friendly shell for **Linux and macOS** with its own window: tabs, terminals side by side, a folder tree, a simple text editor, a side panel of commands, soft animations, and an optional AI that turns plain words into commands right on the prompt — with **your own API key from any provider**. It also has an MCP server, so an AI assistant can use the shell with your consent for every command. If you already have a shell you like, the window can host bash or zsh instead.

*Conchiglia* is Italian for "seashell".

Conchiglia is a few Python files with no third-party Python packages:

| File | What it is |
|---|---|
| `conchiglia.py` | The shell itself. Runs in any terminal. Standard library only. |
| `conchiglia_app.py` | The window: a standalone program (GTK 3 + VTE) that runs the shell directly, so you never open another terminal first. |
| `conchiglia_mcp.py` | An MCP server that connects an AI assistant to the open window. Standard library only. |
| `conchiglia_mac.py` | What the window needs on macOS, and the entry point of `Conchiglia.app`. Standard library only. |

> **Status:** early (0.4) and built for fun. It is a comfortable interactive shell, not a replacement for bash scripts — see [Limitations](#limitations).
>
> **How it was made:** Conchiglia was created entirely by an AI agent (Claude) under human supervision — see [How it was made](#how-it-was-made).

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
- **AI on the prompt**: switch on the ✦ AI button, write "go to the work folder on my desktop" and press Enter — the command appears on your prompt, ready to run. See [below](#ai-on-the-prompt--bring-your-own-key).
- **Folder tree** on the left (F6): it follows the shell and shows the folder you are in, refreshed after every command. Double-click a folder to `cd` into it, double-click a file to open it; right-click to write its name on the prompt or copy its path. Off by default.
- **A text editor of its own**: open a file and it appears above the terminal, one tab per file, in the colours of the theme. Save, find, undo and redo, automatic indentation, a warning before you lose unsaved changes or overwrite a file another program changed. It is deliberately simple — no syntax colours — so in the settings you can choose another program instead: the system's usual one, a graphical editor such as VS Code, or a terminal editor such as nano, which then runs inside a tab. Whatever you choose is used by a double click in the tree, by Ctrl+click on a path and by the shell's `edit file` command. Files that are not text (images, PDFs) always open with the system's program.
- **Clickable paths**: Ctrl+click a line that is a file path — such as the ones `find` prints — to open the file.
- **Translucent or frosted window**: in the settings the window background can be solid, translucent or frosted glass, with a slider for how much shows through (up to 60%).
  - *Translucent* is real transparency: you see what is behind the window. Only the background changes — it is drawn once, through the window's alpha channel — so text stays solid and readable.
  - *Frosted glass* shows a heavily blurred copy of your desktop wallpaper, tinted with the theme colour and a fine grain. Nothing behind the window shows through, so it stays calm to read on.
- **Your own shell, if you prefer**: in the settings, *Shell in new tabs* lets the window host **bash** or **zsh** instead of Conchiglia's shell. Your prompt, aliases, history and start-up files stay exactly as they are, and the window keeps working around it: AI on the prompt, folder tree, editor (`edit file`), the command panel, the animations and the MCP server. See [Using bash or zsh in the window](#using-bash-or-zsh-in-the-window).
- **Settings** in one place (the gear, or Ctrl+,): colours, window background, animations, side panels, hidden files, shell, editor, AI.
- **Command panel** on the right, with three pages:
  - *Recent* — commands appear live as you run them, with a spinner, then ✔ or ✘, the exit status and the duration.
  - *Favourites* — star a command to keep it, or type one in.
  - *Shell* — the shell's own commands with a one-line explanation.
- *Recent*, *Favourites* and *Shell* are the names you see in English; with an Italian system they read *Recenti*, *Preferiti* and *Shell*.
- One click on a command **writes it on the prompt** so you can read or edit it first; ▶ runs it straight away.
- Animations in the terminal itself: when you run a command, the background of the line you just typed fills from left to right — fast at first, then braking exponentially — in green, turning red if the command fails. The output and the next prompt fade in, and a thin light runs along the top while a command is working.
- Animations around it: panel rows slide and fade in, new commands flash briefly, tabs cross-fade, the panel slides.
- All of them follow your desktop's "reduce animations" setting, and the terminal ones can be switched off from the right-click menu (*Animations*).
- The window colours follow the shell theme, and change live when you type `theme bosco` or pick one in the settings; other tabs adopt it at their next prompt.

**Languages:** English, and Italian when your system language is Italian. Set `CONCHIGLIA_LANG=en` or `CONCHIGLIA_LANG=it` to choose by hand.

## AI on the prompt — bring your own key

There is no separate chat box. With the **✦ AI** button in the title bar switched on (or F7), you write on the shell prompt as usual:

```
❯ go to the work folder on my desktop        ⏎
❯ cd ~/Desktop/Work                           ← written for you; press Enter to run it
```

- **A real command runs at once.** `ls -la`, `git status`, `cd /tmp` never go to the AI: the shell recognises them and runs them as always.
- **Plain words are translated.** A line whose first word is not a command, or that reads like a sentence ("find the biggest files here"), is sent to the AI. The command replaces what you wrote, a short note at the bottom of the terminal says what it does, and **nothing runs until you press Enter**. You can edit the command first.
- **Typos are fixed** the same way: `gti status` comes back as `git status`.
- **Ctrl+Enter does the opposite of the button**: with the AI on it runs the line exactly as written; with the AI off it asks the AI just this once.
- **Esc** cancels while the AI is thinking.
- Folder names are corrected on your computer, not by the AI: it never sees your files, so it writes `lavori` and Conchiglia turns it into `Lavori` if that is what the folder is called, and gives your desktop and documents folders their real, localised names.

Right-click the ✦ AI button (or open *Settings*) to choose a provider and paste your key. Two API styles cover almost every provider:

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
- **Only the line you typed is sent**, together with a short fixed instruction. No history, no file names, no directory listing, no current directory, no environment variables.
- While the ✦ AI button is on, any line that does not look like a command is sent when you press Enter — including a mistyped command. Do not type secrets on the prompt with the AI on, or use Ctrl+Enter to run a line without the AI.
- Requests go straight from your computer to the provider you chose. There is no Conchiglia server and no telemetry.
- A key is never sent over plain `http://` unless the address is on your own machine.
- The key file lives outside this repository, so it cannot be committed by accident.

The AI can be wrong. Read the command before you press Enter.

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

### macOS

macOS 12 or later, Intel or Apple Silicon. Nothing else to install: Python, GTK and VTE are inside the app.

```bash
git clone https://github.com/lmacchiavelli/conchiglia.git
cd conchiglia
./install-mac.sh
```

It downloads the latest release, checks it, and puts `Conchiglia.app` in the `Applications` folder of your home, plus the commands `conchiglia` and `conchiglia-mcp` in `~/.local/bin`. No `sudo`. To remove it, run `./uninstall.sh`.

You can also download the zip for your Mac from the [releases](https://github.com/lmacchiavelli/conchiglia/releases/latest) (`x86_64` is Intel, `arm64` is Apple Silicon). The app is not notarised by Apple, so a copy downloaded with a browser is blocked the first time: open *System Settings → Privacy & Security* and choose *Open Anyway*. The script above avoids that step.

See [On a Mac](#on-a-mac) for the keys and what is different. To build the app yourself: `./packaging/macos/build.sh`.

### Linux

Requirements: Python 3 (developed on 3.12), and for the window GTK 3, VTE and PyGObject. On Debian or Ubuntu:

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

- **As a program:** open your applications menu (on a Mac, the `Applications` folder of your home) and start *Conchiglia*.
- **Inside a terminal you already have open:** run `conchiglia`.
- **Without installing:** `python3 conchiglia.py` for the shell, `python3 conchiglia_app.py` for the window.

Type `help` in the shell for the built-in help.

### Keyboard shortcuts in the window

| Keys | Action |
|---|---|
| Ctrl+Shift+T / Ctrl+Shift+W | New tab / close tab |
| Ctrl+PageUp / Ctrl+PageDown | Previous / next tab (or terminal, when side by side) |
| Alt+1 … Alt+9 | Go to tab or terminal 1–9 |
| F4 | Jump between the editor and the terminal |
| F6 | Show or hide the folder tree |
| F7 | AI on the prompt on / off |
| Ctrl+Enter | Run the line without the AI (AI on) / ask the AI once (AI off) |
| F8 | Terminals side by side / back to tabs |
| F9 | Show or hide the command panel |
| Ctrl+Shift+C / Ctrl+Shift+V | Copy / paste |
| Ctrl + / Ctrl − / Ctrl 0 | Bigger / smaller / normal text |
| Ctrl+Shift+N | New window |
| F11 | Full screen |
| Ctrl+click on a link or a file path | Open it |
| Ctrl+, | Settings |

In the editor: Ctrl+S save, Ctrl+F find (Enter next, Shift+Enter previous), Ctrl+Z undo, Ctrl+Shift+Z or Ctrl+Y redo, Ctrl+W close the file, Esc back to the terminal.

### On a Mac

The window uses the ⌘ key, and leaves Ctrl to the shell (Ctrl+C stops a command, as in every terminal):

| Keys | Action |
|---|---|
| ⌘T / ⌘W / ⌘N | New tab / close tab / new window |
| ⌘1 … ⌘9, Ctrl+Tab, Ctrl+Shift+Tab | Go to a tab, next, previous |
| ⌘C / ⌘V | Copy / paste |
| ⌘+ / ⌘− / ⌘0 | Bigger / smaller / normal text |
| ⌘B or F6 | Folder tree |
| ⌘I or F7 | AI on the prompt on / off |
| ⌘Enter or Ctrl+Enter | Run the line without the AI (AI on) / ask the AI once (AI off) |
| ⌘D or F8 | Terminals side by side |
| ⌘P or F9 | Command panel |
| ⌘E or F4 | Jump between the editor and the terminal |
| ⌘-click on a link or a file path | Open it |
| ⌘, | Settings |
| Ctrl+⌘F | Full screen |
| ⌘Q | Quit |

In the editor ⌘S, ⌘F, ⌘Z, ⌘Shift+Z and ⌘W do what they say. The Option key writes its characters (`@ # [ ] { } ~` on an Italian keyboard).

What is different from Linux:

- Started from the Finder, the app asks your login shell for `PATH` and the other variables, so your tools are found. The language is the system's one.
- *Frosted glass* does not use your wallpaper: it is a blend of the theme's colours.
- The bash that comes with macOS (3.2) is too old to be hosted; zsh works, and so does a newer bash such as Homebrew's.
- For an MCP client that needs a full path, the server is `~/.local/bin/conchiglia-mcp`.
- If the AI does not connect, `~/Applications/Conchiglia.app/Contents/MacOS/Conchiglia --check` tells whether the secure connection to the providers works.
- The AI is told that it is writing for macOS, so it uses the options of the macOS tools.

### Shell built-ins

`cd`, `exit`, `export`, `unset`, `alias`, `unalias`, `history`, `jobs`, `fg`, `bg`, `source` (or `.`), `type`, `edit`, `theme` and `help`. The last three also answer to their Italian names, `modifica`, `tema` and `aiuto`.

`edit file` opens a file in the editor chosen in the window's settings — Conchiglia's own, unless you picked another; a file that does not exist yet is created when you save. In a plain terminal it uses `$VISUAL`, `$EDITOR`, then nano.

### Files

| Path | Content |
|---|---|
| `~/.config/conchiglia/rc` | Commands run at start-up (aliases, exports) |
| `~/.config/conchiglia/tema` | The chosen theme |
| `~/.config/conchiglia/preferiti` | Favourite commands, one per line |
| `~/.config/conchiglia/ai.json` | AI provider, model and key (mode `0600`) |
| `~/.config/conchiglia/finestra.json` | Which panels are open, the shell for new tabs, the editor and other window choices |
| `~/.local/share/conchiglia/history` | Command history |
| `~/.cache/conchiglia/` | The blurred wallpaper copy and grain for the frosted background (safe to delete) |

`XDG_CONFIG_HOME` and `XDG_DATA_HOME` are respected.

## Using bash or zsh in the window

Choose *Bash* or *Zsh* under *Shell in new tabs* in the settings (each is listed only if it is installed). Tabs you open from then on run that shell; tabs that are already open keep theirs, so you can have several kinds side by side.

The window starts the shell with a small set of hooks. They load your own start-up files first and then add four things, all with names starting with `__conchiglia_`:

- two functions that tell the window when a command starts and ends and with which exit status (`PROMPT_COMMAND` and `PS0` in bash, `precmd` and `preexec` in zsh);
- a key binding for a private key the window sends in place of Enter when the AI is on;
- the commands `edit` and `modifica`, which open files in the editor chosen in the settings (skipped if you already have a function or alias called `edit`).

How they get loaded:

- **bash** is started with `bash --rcfile <hooks>`; the hooks begin by loading your `~/.bashrc`.
- **zsh** is started with `ZDOTDIR` pointing at the hooks. They load your `.zshenv` and `.zshrc` from where you keep them (your own `ZDOTDIR`, or your home directory) and put `ZDOTDIR` back as it was, so anything you start from that shell sees your usual setup.

Nothing is written to your home directory: the hooks live in the runtime directory (`$XDG_RUNTIME_DIR/conchiglia/`) and are removed when the window closes.

Good to know:

- In bash the window learns the text of a command from the history. A command that history does not record (for example one typed with a leading space when `HISTCONTROL=ignorespace`) still runs normally, but is not listed under *Recent*. zsh reports the command itself, and a line typed with a leading space while `HIST_IGNORE_SPACE` is set is kept out of *Recent* on purpose.
- Tested with bash 5.2 and zsh 5.9 with small configurations. Heavily customised set-ups (frameworks, elaborate prompts) have not been tried yet: if something misbehaves, please open an issue.
- fish is not supported yet.

## How the window and the shell talk

The window starts each shell with two extra environment variables: the path of a private Unix socket and the number of the tab. When a command starts and ends, the shell sends one small JSON message to that socket (the command line, then its exit status and duration). That is how the panel and the tab spinners stay live. With the AI on, Enter reaches the shell as a private key: the shell runs the line if it is a command, or hands it to the window to be translated. In an ordinary terminal those variables are absent and the shell sends nothing.

A hosted bash or zsh cannot write to a Unix socket, so it gets the path of a private named pipe instead (`CONCHIGLIA_FIFO`) and writes short records there: `start`, `end`, `enter` (what is on the prompt, when Enter is pressed with the AI on) and `edit`. The window turns them into the same messages its own shell sends, and decides itself whether a line is a command or a sentence.

## Limitations

- No `if`, `for`, `while`, functions or `( )` subshells yet: it is an interactive shell, not a scripting language. Run scripts with `bash script.sh`.
- Not a login shell; your default shell stays what it was.
- The window can host bash and zsh, but not yet fish. In such a tab the *Shell* page of the command panel still lists the commands of Conchiglia's own shell.
- Linux and macOS. On Linux the window needs GTK 3 and VTE; on macOS they are inside the app, which takes about 120 MB (45 to download).
- The macOS version is new: it is tried automatically on test machines at every change, but few people have used it yet.
- A window cannot blur what is behind it: only the desktop can, and GNOME gives applications no way to ask for it. So *Translucent* shows what is behind unblurred, and *Frosted glass* is an imitation made from the wallpaper: it does not show other windows, and it does not follow the window as you move it. The fade-in of new output is switched off in both modes.
- The built-in editor is plain: no syntax colours, no line numbers in the margin (the status line shows line and column), UTF-8 files up to 5 MB.
- Two languages so far, English and Italian. A new one is a dictionary next to the `IT` table at the top of each file. Code comments are still mostly in Italian.
- The MCP server was tested with a scripted MCP client, not yet with every real one.
- The AI helper was developed against a local mock of both API styles; if a provider behaves differently, please open an issue with the error text shown at the bottom of the terminal.
- With the AI on, the shell guesses whether a line is a command or a sentence. The guess is simple (is the first word a command? does the rest read like a sentence?) and can be wrong either way; Ctrl+Enter overrides it.

## How it was made

Conchiglia was created entirely by an AI agent ([Claude](https://claude.com/claude-code), by Anthropic) under the supervision of the repository's owner. The owner decided what it should do, tried each version and asked for changes and fixes; the agent wrote all of the code, the tests it ran along the way, this README and the demo recording. The commits say so too: each carries a `Co-Authored-By: Claude` line.

What that means for you: the code is all here, in a few files meant to be read, and it has been tried mostly in test windows with simulated input rather than by many people over a long time. If you find something wrong, an issue is the most useful thing you can send.

## Contributing

Issues and pull requests are welcome. The project aims to stay small: a few readable files, no Python dependencies beyond the standard library and PyGObject. Please keep new code in that spirit.

## License

[MIT](LICENSE)

`Conchiglia.app` for macOS also contains free software by others, unmodified, under their own licences: Python (PSF), GTK, GLib, Pango and VTE (LGPL), and the libraries they need. They come from [conda-forge](https://conda-forge.org) and, for VTE, from [GNOME](https://download.gnome.org/sources/vte/); [build.sh](packaging/macos/build.sh) shows exactly which and how.
