<p align="center"><img src="web/icon.svg" width="120" alt="The OpenKatzeAI cat"></p>

# OpenKatzeAI

**A private, offline AI chat that runs entirely on your own Linux computer.**

OpenKatzeAI isn't trying to reinvent local AI.

It's an ongoing experiment to build the local AI assistant I'd actually want to use.

No subscriptions, no unnecessary cloud dependencies, no compromises on privacy.

Just keep building, improving and learning.

Because there's always room to make things better.

OpenKatzeAI gives you a ChatGPT-style chat in your browser, but the AI model
runs on your own graphics card through [Ollama](https://ollama.com). Your
conversations never leave your computer, nothing is sent to a cloud service,
and after the one-time installation everything works without internet. Only
web search needs a connection, and you can switch it off with one click.

It is small, plain and readable: one Python file for the server, one HTML file
for the interface, no frameworks, no packages, and nothing loaded from the
internet.

---

## Table of contents

1. [Why OpenKatzeAI?](#why-openkatzeai)
2. [What you need](#what-you-need)
3. [Installation](#installation)
4. [Starting and stopping](#starting-and-stopping)
5. [Using it](#using-it)
6. [Models: choosing, switching, downloading](#models-choosing-switching-downloading)
7. [Working with your files](#working-with-your-files)
8. [Privacy and freedom](#privacy-and-freedom)
9. [Where your data lives](#where-your-data-lives)
10. [Upgrading from the earlier version](#upgrading-from-the-earlier-version)
11. [Troubleshooting](#troubleshooting)
12. [How it works](#how-it-works)
13. [Running the tests](#running-the-tests)
14. [Project principles](#project-principles)
15. [Changelog](#changelog)
16. [License](#license)

---

## Why OpenKatzeAI?

| | Cloud AI (ChatGPT, Gemini, …) | OpenKatzeAI |
|---|---|---|
| Where your chats are stored | On the company's servers | In a folder on your own computer |
| Works without internet | No | Yes (after installation) |
| Monthly cost | Often | None. It uses your own hardware |
| Content restrictions | Decided by the company | None in the app. You choose the model and its instructions |
| Switch between AI models | Only the company's own | Any open model, even in the middle of a conversation |
| Can work with files on your computer | Limited | Yes, in a folder you choose |
| Source code | Closed | Free and open source, small and readable |

## What you need

- **Linux.** Developed and tested for **Debian 13**. Other modern
  distributions with `systemd` should work too. Windows and macOS are not
  supported.
- **A graphics card with enough video memory.** Tuned for the
  **AMD Radeon RX 7900 XTX (24 GB)**. Other AMD and NVIDIA cards work with
  smaller models. Without a suitable card it still works, but slowly, because
  the processor then does all the work.
- **20–40 GB of free disk space** for one or two models.
- **Python 3** (already installed on almost every Linux system).
- **Internet once**, for the installation and to download models.

## Installation

Download this project (green **Code** button → *Download ZIP*, or
`git clone https://github.com/katze6628/openkatzeAI`), open a terminal in the
project folder and run:

```bash
bash install.sh
```

The installer will:

1. install a few basic tools if they are missing (`curl`, `zstd`, `pciutils`);
2. on AMD cards, install the graphics firmware (`firmware-amd-graphics`) and
   give your user access to the card (groups `render` and `video`);
3. install or update **Ollama**, which automatically picks the right version
   for your card;
4. set up Ollama so it only listens on your own computer, uses video memory
   efficiently and keeps one model loaded at a time;
5. download the default model (16.6 GB; you can stop and run the installer
   again to continue where it was);
6. add an **OpenKatzeAI** shortcut to your applications menu and desktop.

If the installer asks you to restart the computer, do so. New graphics
firmware and group access only become active after a restart.

## Starting and stopping

Click **OpenKatzeAI** in your applications menu or on your desktop. OpenKatzeAI
starts quietly in the background and the chat opens in your browser at
<http://127.0.0.1:3210>. There is no terminal window to keep open. Clicking the
icon again simply opens the chat again.

From a terminal in the project folder:

| Command | What it does |
|---|---|
| `./start.sh` | Start (when needed) and open the chat |
| `./start.sh --stop` | Stop OpenKatzeAI |
| `./start.sh --restart` | Stop and start again, for example after an update |
| `./start.sh --foreground` | Run in the terminal and show its messages (`Ctrl+C` stops) |

OpenKatzeAI uses almost no memory while you are not chatting, so you can leave
it running. Its log is kept in `~/.local/state/openkatzeai/server.log`.

Want a different port? Use `OPENKATZEAI_PORT=4000 ./start.sh`.

## Using it

The screen has three parts: your conversations on the left, the controls at
the top, and the chat itself.

**The controls at the top**

| Control | What it does |
|---|---|
| **Model name ▾** | Choose which AI model answers. The dot shows its state: filled = loaded and completely on the graphics card, half filled = loaded but partly running on the processor (slow), pulsing = loading, empty = not loaded yet. |
| **Think** | Only shown for models that can reason before answering. On = better answers, a bit slower. Off = faster. Remembered per model. |
| **Folder** | Let the model work with files in a folder you choose. |
| **Web** | Let the model search the web when it needs current information. Filled = on. |
| **Ask first / Autonomous / Fully free** | How much the model may do on its own (see [Working with your files](#working-with-your-files)). |
| **Memory 12%** | How full the model's working memory is for this conversation, using the model's own count of the conversation (hover to see the exact numbers). At 75 % the older part is summarised automatically so you can keep going. Click it to summarise now. |

**Writing and reading**

- Type and press **Enter** to send, **Shift+Enter** for a new line.
- Press **Esc** or the stop button to stop the answer. This also stops any
  command the model is running.
- **+** next to the input adds files. You can also drag files into the window
  or paste a screenshot. Text files are sent as text. Images only work with
  models that support images.
- Answers support tables, lists, quotes and code. Code blocks have a **Copy**
  button and black-and-white syntax highlighting.
- Under every answer you see which model wrote it and how fast it was.

**Under the last answer**

- **Regenerate** writes a new answer to the same question. Use **‹ 1 / 3 ›**
  to switch between the versions.
- **Other model ▾** writes a new answer with a different model, which is handy
  for comparing models.
- Hover over one of your own messages and choose **Edit** to change it.
  Everything after that message is then replaced by a new answer.

**Your conversations (left)**

- **New chat** starts a fresh conversation (`Ctrl+Shift+O`).
- The search box (`Ctrl+K`) searches titles *and* the text of every message.
- Conversations get a short title automatically, and are grouped by date.
- The **⋯** button next to a conversation lets you pin it to the top, rename
  it, export it as a Markdown file, or delete it.

**Settings and models** (bottom left)

- Installed models (use or delete), recommended models with a download
  button, and a field to download any other model.
- **Reply language**: the same as your message, or always English, Dutch,
  German, French or Spanish.
- **Conversation memory**: 8K to 64K. More lets the model see longer
  conversations, but is slower and uses more video memory. It is
  automatically capped at what the model supports.
- **Your instructions**: tell the model who you are and how it should behave.
  These are added to every conversation and take priority over everything
  else.
- **Web search**: optionally the address of your own SearXNG.
- **Memory**: facts the model remembered between conversations. You can
  read, edit or clear them.

## Models: choosing, switching, downloading

**Switching.** Click the model name at the top and pick another model. The
menu shows every installed model with its size, quantisation, maximum
context length and abilities (*tools*, *thinking*, *images*). OpenKatzeAI
then:

1. removes the previous model from the graphics card, so two large models
   never fight over the 24 GB;
2. loads the new model straight away, so your next message does not have to
   wait;
3. remembers the model for this conversation. When you reopen the
   conversation later, the same model is chosen again.

You can switch in the middle of a conversation. The new model sees the whole
conversation so far.

**Does it fit on the graphics card?** After loading, OpenKatzeAI checks how much
of the model is in video memory. If part of it has to run on the processor,
which is many times slower, the dot becomes half filled and you get a warning
with what to do: choose a smaller conversation memory or a smaller model.

**Recommended models for a 24 GB card** (Settings → Recommended models,
one-click download). All are released under the free **Apache 2.0** licence.
*Uncensored* (abliterated) versions have the refusals that were trained into
the original model removed.

| Model | Download | Good for |
|---|---|---|
| Qwen3.8 27B · uncensored *(default)* | 16.6 GB | Best all-rounder: writing, code, reasoning, tools |
| Gemma 4 26B · uncensored | 18 GB | Fast (mixture of experts), long documents |
| Gemma 4 31B · uncensored | 20 GB | Strongest Gemma; little room left for long conversations |
| Gemma 4 E4B · uncensored | 9.6 GB | Small and very fast |
| Qwen3.8 27B · original | 18 GB | The official version |
| Gemma 4 26B · original | 16–19 GB | Fast, official version |
| Gemma 4 12B · original | 8 GB | Light and quick |

The bigger the model, the less video memory is left for the conversation
itself. If answers become slow or the model will not load, choose a smaller
conversation memory or a smaller model.

**Any other model.** Paste a model name from <https://ollama.com/library> or
a Hugging Face link to a GGUF model (for example
`https://huggingface.co/someone/Model-GGUF` or `hf.co/someone/Model-GGUF:Q4_K_M`)
into *Download any model*. A download can be cancelled and resumed later.

## Working with your files

Click **Folder** and choose a folder. The model can then:

| Action | What it does | Needs permission in *Ask first* |
|---|---|---|
| look around | list files and folders | no |
| read | read a text file | no |
| search | search all files for text | no |
| write | create a file or replace it completely | yes |
| edit | change part of an existing file (shown to you as removed and added lines) | yes |
| run commands | run a bash command in that folder | yes |

File actions can never reach outside the chosen folder. A *command* can in
principle do anything on your computer, just like a command you type yourself.

**Three modes** (the button next to *Web*):

- **Ask first** – the model asks before it writes, edits or runs anything.
  You can allow once, allow everything for the rest of the conversation, or
  deny.
- **Autonomous** – the model keeps working until the task is done and only
  asks before risky commands such as `rm`, `sudo`, `systemctl` or `git push`.
- **Fully free** – the model never asks. Everything runs immediately,
  including deleting files and `sudo`. Only use this when you trust what you
  asked for.

## Privacy and freedom

- **No cloud.** The model runs on your graphics card. The page and the server
  only talk to your own computer.
- **No accounts, no tracking, no telemetry.**
- **The page loads nothing from the internet**: no fonts, scripts or images
  from other websites. The server enforces this with a Content-Security-Policy.
  Images inside answers are shown as links instead of being loaded.
- **Web search is optional** and only uses privacy-friendly search engines
  (DuckDuckGo and Mojeek), or your own [SearXNG](https://docs.searxng.org).
  Safe search is off, so results are not filtered on content.
- **No content restrictions in the app.** What the model will and won't do is
  decided by the model you choose and the instructions you give it. The app
  asks the model for direct answers without unnecessary warnings or
  moralising.

A few protections remain. They guard you against *other* programs and websites,
not against yourself:

- the server only accepts connections from your own computer;
- every request needs a secret token that only the OpenKatzeAI page knows, so
  other websites open in your browser cannot control your computer through it;
- requests that claim to come from another web address are refused (this stops
  a trick called DNS rebinding);
- when the model opens web pages, addresses on your own computer or home network
  are refused, also after redirects, so a malicious web page cannot send it to
  your router, printer or Ollama.

## Where your data lives

Everything is stored as ordinary files that you can open, copy and back up:

| What | Where |
|---|---|
| Conversations | `conversations/` next to the program, one `.json` file per conversation |
| The model's memory | `memory.md` next to the program (plain text) |
| Models | Ollama's own folder (`/usr/share/ollama/.ollama/models` for the system service) |
| Settings | Your browser's local storage |

To back up all your conversations, copy the `conversations` folder.

Both `conversations/` and `memory.md` are listed in `.gitignore`, so they can
never end up on GitHub by accident.

## Upgrading from the earlier version

The first version of this project had a Dutch interface and was called
*Lokale AI*. Nothing is lost when you upgrade:

- conversations that were stored in the browser are moved to the
  `conversations/` folder the first time you open the new version;
- settings (model, folder, context size, web search, Dutch replies, autonomy)
  are converted;
- `geheugen.md` is renamed to `memory.md` and `gesprekken/` to `conversations/`;
- running `install.sh` again replaces the old *Lokale AI* shortcuts and the old
  Ollama settings file with the OpenKatzeAI versions.

## Troubleshooting

| Problem | What to do |
|---|---|
| "Ollama is not running" | Start again via the icon, or run `sudo systemctl restart ollama`. |
| Is the graphics card used? | Look at the dot next to the model name: filled means completely on the graphics card. You can also run `ollama ps`; it should say **100% GPU**. If it says CPU, restart the computer after installation and check with `groups` that you are in `render` and `video`. |
| "does not fit completely on the graphics card" | Choose a smaller *Conversation memory* in Settings, or a smaller model. |
| Slow, or the model will not load | Choose a smaller *Conversation memory* in Settings (for example 8K), or a smaller model. |
| "This model cannot use files, the web or memory" | That model has no tool support. It still answers from its own knowledge. Choose a model marked *tools* for files and web search. |
| Images cannot be added | Choose a model marked *images*. |
| Web search does not work | Run `python3 server.py --test-search your question` to see which search engines respond. |
| "OpenKatzeAI could not start" | Another program uses port 3210. Start on another port with `OPENKATZEAI_PORT=4000 ./start.sh`, or look in `~/.local/state/openkatzeai/server.log`. |
| The page says "Invalid token" | OpenKatzeAI was restarted. Reload the page. |
| Ollama's log | `journalctl -u ollama -e` |

## How it works

```
 Browser (web/index.html)
     │  only talks to 127.0.0.1:3210, with a secret token
     ▼
 server.py  ──────────────►  Ollama (127.0.0.1:11434)  ──►  your graphics card
     │
     ├─ file actions inside the folder you assigned
     ├─ web search (DuckDuckGo / Mojeek / your SearXNG)
     └─ conversations/ and memory.md on disk
```

| File | What it is |
|---|---|
| `server.py` | The web server, written with only the Python standard library. It serves the page, forwards model requests to Ollama, carries out the model's actions, searches the web and stores conversations. |
| `web/index.html` | The complete interface in one file: HTML, CSS and JavaScript, including its own Markdown renderer and syntax highlighter. No libraries. |
| `web/icon.svg` | The OpenKatzeAI cat: black in light mode, white in dark mode. Used in the browser tab, the app and this README. |
| `web/icon-app.svg` | The cat in white on a black square, for the applications menu, the desktop and notifications (visible on any background). |
| `install.sh` | One-time installation. |
| `start.sh` | Starts Ollama if needed, then the server in the background, and opens the browser. Also stops and restarts it. |
| `tests/` | Automated tests (see below). |

The server's endpoints, for the curious:

| Endpoint | Purpose |
|---|---|
| `/api/...` | Forwarded unchanged to Ollama |
| `POST /app/tool` | Run one of the model's actions |
| `POST /app/stop` | Stop all running commands |
| `GET/POST /app/memory` | Read or save the memory |
| `GET /app/browse?path=` | List folders for the folder picker |
| `GET /app/conversations[?search=]` | List or search conversations |
| `GET/POST/DELETE /app/conversation/<id>` | Read, save or delete one conversation |

## Running the tests

No graphics card or model is needed for the tests.

```bash
# Server unit tests (Python standard library only)
python3 -m unittest discover -s tests -v

# Markdown renderer and syntax highlighter (plain Node.js)
node tests/markdown_test.js

# The whole app in a real browser, against a fake Ollama (tests/mock_ollama.py).
# Needs Playwright:  pip install playwright && playwright install chromium
python3 tests/e2e_test.py
```

The browser test walks through 52 steps: security checks, moving old data,
the model picker, loading and unloading models, thinking on/off, answers with
tables and code, titles, regenerating and versions, regenerating with another
model, editing, file actions with permission prompts, all three modes,
stopping, models without tools, reopening conversations, search, pin, rename,
export, downloading models, your own instructions, dark mode and a phone-sized
screen.

## Project principles

1. **Private** – nothing leaves your computer unless you ask for it (web search).
2. **Offline** – after installation it works without internet.
3. **Free and open source** – the project itself is GPL-3.0, and everything it
   depends on (Python, Ollama, the recommended models) is free software or
   openly licensed.
4. **Own code** – no frameworks, no npm or pip packages, no CDNs. Everything is
   small enough to read.
5. **Free to use** – no content filters in the app; you are in control.
6. **Plain** – black and white, no decoration, only what is really needed.
7. **Linux only** – one platform, done well.

## Changelog

### OpenKatzeAI (`improvements` branch)

- **Everything in English**: code, interface, messages, scripts and documentation.
- **Model switching**: a model picker with details and abilities, preloading,
  automatic unloading of the previous model, a model per conversation, the
  model shown under every answer, regenerating with another model, a *Think*
  switch for reasoning models, and a list of recommended models with
  one-click download.
- **Chat**: regenerate with versions, edit earlier messages, automatic titles,
  pinning, renaming, export to Markdown, date groups, search across all
  messages, your own instructions, reply-language setting, keyboard shortcuts.
- **Answers on screen**: own Markdown renderer with tables, quotes and nested
  lists, and own black-and-white syntax highlighting.
- **Design**: plain black and white, no emoji or decorative icons, and an own
  cat mascot (a simple silhouette drawn for this project).
- **Files**: new `edit_file` and `search_files` actions; Stop really ends
  running commands; three autonomy modes including *Fully free*.
- **Storage**: conversations stored as files on disk instead of in the browser;
  all writes are atomic.
- **Privacy and freedom**: no content filters, safe search off, Bing removed,
  optional SearXNG, nothing loaded from the internet, stricter protection of
  the home network.
- **Scripts**: `install.sh` and `start.sh` in English, new shortcut name, one
  model on the graphics card at a time.
- **Tests**: server unit tests, Markdown tests, a fake Ollama and a 52-step
  browser test.
- **Basics made more reliable**: the memory meter uses the model's real token
  count; a warning when a model does not fit on the graphics card; no
  terminal window (start, stop and restart from the icon or `start.sh`); the
  folder picker always uses the folder you typed and tells you when it does
  not exist.

### Initial version (*Lokale AI*)

- Local chat through Ollama, file actions in an assigned folder, web search,
  memory, autonomous mode, automatic summarising, attachments and model
  management, with a Dutch interface.

## License

OpenKatzeAI is free software, released under the
[GNU General Public License v3.0](LICENSE).

In plain words: you may use, study, share and change it, also commercially.
If you share a changed version, you must share it under the same licence and
include the source code, so it stays free for everyone. There is no warranty.
See the [LICENSE](LICENSE) file for the exact terms.
