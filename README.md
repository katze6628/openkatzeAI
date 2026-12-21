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
for the interface, a few shell scripts, no frameworks, no packages, and nothing
loaded from the internet.

---

## Table of contents

1. [Why OpenKatzeAI?](#why-openkatzeai)
2. [What you need](#what-you-need)
3. [Installation](#installation)
4. [Starting and stopping](#starting-and-stopping)
5. [Using it](#using-it)
6. [Models: choosing, switching, downloading](#models-choosing-switching-downloading)
7. [Working with your files](#working-with-your-files)
8. [Experimental (risky on purpose)](#experimental-risky-on-purpose)
9. [Privacy and freedom](#privacy-and-freedom)
10. [Where your data lives](#where-your-data-lives)
11. [Backup](#backup)
12. [Updating](#updating)
13. [Uninstalling](#uninstalling)
14. [Web search and your own search engine](#web-search-and-your-own-search-engine)
15. [Speed](#speed)
16. [Troubleshooting](#troubleshooting)
17. [How it works](#how-it-works)
18. [Running the tests](#running-the-tests)
19. [Making a release](#making-a-release)
20. [Security](#security)
21. [Project principles](#project-principles)
22. [Roadmap](#roadmap)
23. [Changelog](#changelog)
24. [Licences of everything it uses](#licences-of-everything-it-uses)
25. [License](#license)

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

**Tested on:** Debian 13 (kernel 6.12), AMD Radeon RX 7900 XTX, Ollama 0.40.21.
The default model (Qwen3.8 27B, Q4_K_M) runs completely on the graphics card at
about **40 tokens per second** with 16K conversation memory, measured with
`./start.sh --check`.

## Installation

**Quickest start** — copy this one line into a terminal:

```bash
git clone https://github.com/katze6628/openkatzeAI && cd openkatzeAI && bash install.sh
```

Prefer a window? After cloning, run `python3 install-gui.py` for the graphical
installer instead.

Or step by step. Download this project, open a terminal in the project folder
and run the installer. The easiest way, which also makes updating a single
command:

```bash
git clone https://github.com/katze6628/openkatzeAI
cd openkatzeAI
```

(A *Download ZIP* from the green **Code** button works too; the first
`./start.sh --update` then turns the folder into a git copy.) Then:

```bash
bash install.sh
```

Prefer a window over the terminal? Run the **graphical installer** instead — it
shows your hardware and the recommended model, streams the log, and pops a
password box when it needs administrator rights:

```bash
python3 install-gui.py
```

The installer will:

1. install a few basic tools if they are missing (`curl`, `zstd`, `pciutils`);
2. on AMD cards, install the graphics firmware (`firmware-amd-graphics`) and
   give your user access to the card (groups `render` and `video`);
3. install or update **Ollama**, which automatically picks the right version
   for your card;
4. set up Ollama so it only listens on your own computer, uses video memory
   efficiently and keeps one model loaded at a time;
5. choose and download a model that fits your computer's memory (you can stop
   and run the installer again to continue where it was), plus a small
   embedding model for semantic search;
6. add an **OpenKatzeAI** shortcut to your applications menu and desktop;
7. install your own private search engine (SearXNG) for reliable web search.
   Skip this step with `OPENKATZEAI_NO_SEARCH=1 bash install.sh`.

When it is done, run `./start.sh --check` to make sure everything works.

If the installer asks you to restart the computer, do so. New graphics
firmware and group access only become active after a restart.

## Starting and stopping

Click **OpenKatzeAI** in your applications menu or on your desktop. OpenKatzeAI
starts quietly in the background and the chat opens in your browser at
<http://127.0.0.1:3210>. There is no terminal window to keep open. Clicking the
icon again simply opens the chat again.

The icon opens a **private link** that signs your browser in. After that a
bookmark to <http://127.0.0.1:3210> keeps working, also after restarts. Other
users of the same computer cannot get in: the link comes from a file that only
you can read.

**To stop OpenKatzeAI completely**, click **Stop OpenKatzeAI** at the bottom of
the sidebar (click twice; the first click only asks to confirm). It saves your
conversation, takes the model out of the graphics card's memory, stops running
commands and your search engine, and stops OpenKatzeAI itself. Ollama keeps
running as a system service, but uses no graphics memory until you start
OpenKatzeAI again.

From a terminal in the project folder:

| Command | What it does |
|---|---|
| `./start.sh` | Start (when needed) and open the chat |
| `./start.sh --stop` | Stop OpenKatzeAI |
| `./start.sh --restart` | Stop and start again, for example after an update |
| `./start.sh --foreground` | Run in the terminal and show its messages (`Ctrl+C` stops) |
| `./start.sh --check` | Check that everything works and explain what to fix (see [Troubleshooting](#troubleshooting)) |
| `./start.sh --check --full` | The same, plus a few real tasks for the model (tools, web search, thinking, sandbox) |
| `./start.sh --update` | Install the newest release from GitHub and restart (see [Updating](#updating)) |
| `./start.sh --rollback` | Go back to the version you had before the last update |
| `./start.sh --version` | Show which version you have |
| `./start.sh --autostart on` / `off` | Start OpenKatzeAI in the background when you log in (also in Settings → Program) |
| `./uninstall.sh` | Remove OpenKatzeAI (see [Uninstalling](#uninstalling)) |

OpenKatzeAI uses almost no memory while you are not chatting, so you can leave
it running.

**It restarts itself after a crash.** Where systemd is available (Debian and
most other distributions), `start.sh` runs OpenKatzeAI as a systemd *user*
service (`~/.config/systemd/user/openkatzeai.service`, written by `start.sh`
itself). If OpenKatzeAI ever crashes, it is started again within a few
seconds. *Stop OpenKatzeAI* in the app or `./start.sh --stop` stop it for real.
Its messages are in the system journal:

```bash
journalctl --user -u openkatzeai
```

Without systemd it runs as a plain background process, with its messages in
`~/.local/state/openkatzeai/server.log` (kept below 5 MB).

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
| **Offline** | Only shown when *Offline mode* is on (Settings): nothing is sent to the internet. Click it to switch offline mode off. |
| **Ask first / Autonomous / Fully free** | How much the model may do on its own (see [Working with your files](#working-with-your-files)). |
| **Memory 12%** | How full the model's working memory is for this conversation, using the model's own count of the conversation (hover to see the exact numbers). At 75 % the older part is summarised automatically so you can keep going. Click it to summarise now. |

**Writing and reading**

- Type and press **Enter** to send, **Shift+Enter** for a new line.
- Press **Esc** or the stop button to stop the answer. This also stops any
  command the model is running.
- **+** next to the input adds files. You can also drag files into the window
  or paste a screenshot. Text files and source code are sent as text.
  **PDF, Word (`.docx`) and OpenDocument (`.odt`)** files are converted to
  text on your own computer first (PDF pages are marked, so the model can say
  on which page something is). Images only work with models that support
  images.
- Answers support tables, lists, quotes and code. Code blocks have a **Copy**
  button and black-and-white syntax highlighting.
- Under every answer you see which model wrote it, how fast it was, and how
  long it took before the first word.
- **Sources.** When the model used the web, the pages behind the answer are
  listed under it, numbered, like cloud assistants do: pages it read, and the
  search results it links to (or, if it links to none, the first results it
  got). Click one to open it in a new tab.

**Under the last answer**

- **Continue** appears when an answer was cut off because the conversation
  memory was full, when you stopped it, when the model reached the step limit
  (*Ask first* only), or when it was stopped for repeating the same action
  three times. One click lets the model go on where it stopped.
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

At the top is what you use every day: the installed models, the reply
language, the conversation memory and your instructions. Everything else is
folded into parts you open with one click: *Download more models*, *The
model's memory*, *Privacy and internet* (offline mode, web search, commands,
network activity), *Your data and backups*, and *Program* (start at login,
version). When no model is installed yet, *Download more models* opens by
itself.

- Installed models (use or delete); under *Download more models*, the
  recommended models with a download button and a field to download any other
  model.
- **Reply language**: the same as your message, or always English, Dutch,
  German, French or Spanish.
- **Conversation memory**: *Automatic* (the default) or 8K to 64K. Automatic
  uses as much as fits on your graphics card next to the model, so the model
  never has to run partly on the much slower processor. It looks at the
  card's free memory, the size of the model and how much memory each token of
  conversation needs, and shows the result, for example *Automatic (36K for
  Qwen3.8 27B)*. If a model still ends up partly on the processor, the size is
  halved once and the model is loaded again. A fixed size that you choose is
  always used as it is. Everything is capped at what the model supports.
- **Your instructions**: tell the model who you are and how it should behave.
  These are added to every conversation and take priority over everything
  else.
- **Offline mode**: nothing is sent to the internet. No web search, no web
  pages, no model downloads, no updates, and commands get no network. The
  server enforces this (it refuses such requests), not only the page. Only
  commands in *Fully free* mode, which has no sandbox, cannot be stopped.
- **Your data**: *Delete all conversations* closes and deletes every
  conversation at once (with their previous versions; tick *also from the
  automatic backups* to remove them there too). They are also taken out of
  the graphics card, where the last conversation is kept for speed.
  *Delete all my data…* removes everything OpenKatzeAI stored about you:
  conversations, memory, automatic backups, the network list and your
  settings, and if you tick it, all downloaded models. You type **delete** to
  confirm. Backups you downloaded yourself are not touched.

Your settings are stored on disk, so every browser you use has the same
settings, and they are part of the backups.
- **Web search**: whether your own search engine is running, and optionally
  the address of another SearXNG.
- **Memory**: facts the model remembered between conversations. Every new
  conversation starts with these. You can read, edit or clear them.
- **Backup**: download all conversations, the memory and the settings in one
  file, or restore such a file (see [Backup](#backup)).

## Models: choosing, switching, downloading

**Switching.** Click the model name at the top and pick another model. The
menu shows every installed model with its size, quantisation, maximum
context length, **licence** and abilities (*tools*, *thinking*, *images*). A
model with a licence that is not open source (for example the Llama or Qwen
community licences, or a non-commercial licence) is marked *⚠ not open
source*; when the licence is unknown, it says so. OpenKatzeAI then:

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
which is many times slower, the dot becomes half filled. With *Automatic*
conversation memory OpenKatzeAI first tries a smaller size by itself; otherwise
you get a warning with what to do: choose a smaller conversation memory or a
smaller model.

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
| read | read a text file, PDF, Word or OpenDocument file | no |
| search | search all files for text, including inside documents | no |
| write | create a file or replace it completely | yes |
| edit | change part of an existing file (shown to you as removed and added lines) | yes |
| run commands | run a bash command in that folder | yes |

File actions can never reach outside the chosen folder.

**Commands run in a sandbox** in *Ask first* and *Autonomous*
([bubblewrap](https://github.com/containers/bubblewrap), installed by
`install.sh`):

- the chosen folder is the only place a command can change;
- your home folder, other users' folders, USB drives and `/tmp` are hidden;
- the rest of the system can be read (so compilers, Python and other tools
  work) but not changed;
- there is no internet, unless you switch on *Settings → Commands → Commands
  may use the internet* (for example for `pip install` or `git clone`);
- a command cannot see your other programs, and it is stopped when you press
  Stop or when OpenKatzeAI stops.

**Three modes** (the button next to *Web*):

- **Ask first** – the model asks before it writes, edits or runs anything.
  You can allow once, allow everything for the rest of the conversation, or
  deny. Commands run in the sandbox.
- **Autonomous** – the model keeps working until the task is done, with no step
  limit (it stops only when it finishes, when you press Stop, or if it repeats
  the same action three times). It asks before risky commands such as `rm`,
  `sudo`, `systemctl` or `git push`, and once the conversation contains text
  from web pages it also asks before writing files, running commands or saving
  memories (see [hidden instructions](#privacy-and-freedom)). Commands run in
  the sandbox.
- **Fully free** – the model never asks and there is **no sandbox**.
  Everything runs immediately with your own rights, including deleting files
  and `sudo`. OpenKatzeAI asks you to confirm when you switch it on. Only use
  this when you trust the model and what you asked for.

## Experimental (risky on purpose)

*Settings → Experimental (risky)* holds proofs of concept that are **risky on
purpose**. Each one is off until you read what can go wrong and tick *I
understand the risks*. While one is on, a **red label** shows at the top;
click it to switch one or **all** off (that also stops running agents, closes
the browser and locks root mode). Everything they do is written to the
experiment log (*Show the experiment log*), and their internet use to
*Network activity*. The server enforces all of this: an experiment's actions
are refused while it is off, and the normal settings route cannot switch one
on.

| Experiment | What it does | What can go wrong |
|---|---|---|
| **Browser with your own sign-ins** | The model uses a real Chromium with a profile of its own, in which you sign in once to the sites it may use (*Open the browser to sign in*). It opens pages, reads them (visible text plus a numbered list of links, buttons and fields), clicks, types, chooses and presses keys, and follows new tabs. **It does not ask first**, also not before sending, buying or deleting. | It acts as you on your real accounts. A web page can hide instructions for AI models. What it sees (your mail, your orders) goes to the model on this computer. |
| **The model writes its own tools** | The model writes a Python tool (`create_tool`) and uses it right away as `my_<name>`, also in later conversations, until it or you delete it. Tools run like commands: in the sandbox in *Ask first* and *Autonomous*. | Code nobody checked; in *Fully free* without the sandbox. |
| **Root mode (sudo)** | The model can run commands as root (`run_root_command`), outside the sandbox, after you unlock it with your password. The password stays **only in memory**, for 15 minutes, is never written down or shown to the model, and sudo's own login cache is not used. It asks before every root command, except in *Fully free*. | One wrong command can break your system. |
| **The model manages its own models** | It lists, downloads, deletes and switches models; after `switch_model` the next step runs on the other model. | Gigabytes of downloads, deleted models, models with any licence. |
| **Background agents** | Switch on the **Agent** chip, type a goal and send it, and choose a time limit (minutes, hours or days). The model first writes a short **numbered plan** of the subtasks and keeps it in view, then works through it **on the server**, also when you close the page, until the goal is reached, the time is up, it gets stuck or you stop it. It does not stop early: if it answers without finishing, the agent re-checks the goal and tells it to carry on, and it only counts the goal as done once it writes a `GOAL COMPLETE` line. It gets **stuck** when the same action repeats three times, the same error keeps coming back, a run makes no progress, the model cannot use tools, or errors pile up. Over long runs its **memory is effectively unlimited**: older steps are folded into a running summary instead of being dropped. Its work is a normal conversation that updates while you watch (with a live progress note); a desktop notification says when it ends.

Agents also: **survive a restart** (their state is saved and resumed on startup); **check their own work** with a second-model reviewer before finishing; can **ask you a question** and wait (`ask_user`) when truly blocked; can **start sub-agents** for subtasks (`spawn_agent` / `check_agent`); keep a **checklist** they tick off (`update_plan`); and track their **token use**. You can run the same agents **on a schedule** via `/app/schedules`.

More control: start an agent with model **`auto`** to let it pick the best installed model (and a smaller one for planning/summarising/reviewing); run it in **ask mode** so risky actions pause for your approval (`/app/agents/<id>/approve`) even when the tab is closed; and **undo** everything an agent changed in the folder with `/app/agents/<id>/undo` (the folder is snapshotted before it runs). A `find_files` tool finds files by glob pattern. | Nobody watches; it never asks for permission. |

How the browser is controlled: through the Chrome DevTools Protocol over a
private pipe (`--remote-debugging-pipe`), not a network port, so no other
program or user can take it over. The browser's own background connections
(updates, field trials, sync, crash reports, …) are switched off, so it only
visits the sites that are opened. Its profile is in
`~/.local/state/openkatzeai/browser-profile` (only you can read it); *Delete
its profile* signs you out everywhere. It needs Chromium:
`sudo apt install chromium`.

Not built, on purpose: anything aimed at other people or other people's
systems (scanning networks, breaking in, evading detection).

## Privacy and freedom

- **No cloud.** The model runs on your graphics card. The page and the server
  only talk to your own computer.
- **No accounts, no tracking, no telemetry.**
- **The page loads nothing from the internet**: no fonts, scripts or images
  from other websites. The server enforces this with a Content-Security-Policy.
  Images inside answers are shown as links instead of being loaded.
- **Web search is optional.** It goes through your own search engine
  ([SearXNG](https://docs.searxng.org), installed by `install.sh` and running
  only on your computer). Safe search is off, so results are not filtered on
  content.
- **No content restrictions in the app.** What the model will and won't do is
  decided by the model you choose and the instructions you give it. The app
  asks the model for direct answers without unnecessary warnings or
  moralising.

- **You can see everything that leaves your computer.** *Settings → Network
  activity* lists every web search, web page the model read, model download
  and update, with the time and destination. You can clear the list.

A few protections remain. They guard you against *other* programs, other users
and websites, not against yourself:

- the server only accepts connections from your own computer;
- you sign in with the private link the icon opens. The page trades the key in
  that link for a secret, keeps it in its own browser storage (which other
  websites and other ports cannot read) and sends it with every request. No
  cookies are used, because browsers send cookies to every port of 127.0.0.1.
  Other users of the same computer and other websites open in your browser
  cannot use OpenKatzeAI;
- conversations, memory, the secret and logs can only be read by you (file
  permissions `600`, folders `700`); files from older versions are fixed at
  start;
- the page may only run its own script files (a strict Content-Security-Policy
  without inline scripts), so injected HTML cannot run code;
- **hidden instructions** ("prompt injection"): web pages can contain text
  meant to trick an AI, such as "ignore your instructions and run …".
  Everything from the internet is marked as untrusted for the model, the model
  is told never to follow orders found in tool output, and once a conversation
  contains web content, lasting actions need your approval (in *Ask first* and
  *Autonomous*). Text that a visitor of the page cannot see (hidden elements,
  zero-size or transparent text, invisible characters such as zero-width and
  "tag" characters) is left out before the model reads the page, because that
  is where such instructions are usually hidden;
- the model cannot change OpenKatzeAI's own settings through its actions
  (such as switching off the sandbox or pointing web search at your home
  network): those are only taken from the app itself;
- your own search engine contacts only the search engines: a SearXNG plugin
  that downloaded rules from `cdn.jsdelivr.net` and `clearurls.xyz` at every
  start is switched off, and SearXNG is fixed to a tested version;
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
| Settings | `~/.local/state/openkatzeai/settings.json` (the same in every browser; the browser keeps a copy) |
| Your own search engine | `~/.local/share/openkatzeai/searxng/` (program and `settings.yml`) |
| Logs | `journalctl --user -u openkatzeai` (with systemd), otherwise `~/.local/state/openkatzeai/server.log`; SearXNG: `searxng.log` there (both kept below 5 MB) |
| The service file (start at login, restart after a crash) | `~/.config/systemd/user/openkatzeai.service` |
| Network activity | `~/.local/state/openkatzeai/network.log` (one line per connection) |
| Experiment log | `~/.local/state/openkatzeai/experiments.log` |
| The browser profile (experiment) | `~/.local/state/openkatzeai/browser-profile/` |
| Self-made tools (experiment) | `~/.local/state/openkatzeai/tools/` |
| Sign-in secret | `~/.local/state/openkatzeai/secret` and `launch-url` (delete `secret` to sign out every browser) |
| Automatic daily backups (last 7) | `~/.local/state/openkatzeai/backups/auto-<date>.json.gz` |
| Previous version of each conversation | `conversations/.<id>.json.bak` |
| The version before the last update (for `--rollback`) | `~/.local/state/openkatzeai/previous-version` |
| Backups made before an update | `~/.local/state/openkatzeai/backup-before-update-<date>.tar.gz` |

Only you can read these files (other users of the computer cannot). Both
`conversations/` and `memory.md` are listed in `.gitignore`, so they can never
end up on GitHub by accident.

## Backup

**Settings and models → Backup → Download a backup** saves all conversations,
the memory and your settings in one file (`openkatzeai-backup-<date>.json`).
Keep it somewhere safe, for example on a USB stick.

**Restore a backup…** reads such a file back. It adds conversations that are
missing, replaces a conversation only when the one in the backup is newer, adds
memory lines that are missing, and asks whether you also want the settings back.
It never deletes anything, so restoring is always safe.

**Automatic backups.** Once a day, OpenKatzeAI also saves all conversations,
the memory and your settings by itself, in
`~/.local/state/openkatzeai/backups/` (only you can read them). The last 7 are
kept. *Settings → Backup* lists them with a **Restore** button (same safe
merge as above) and has **Make one now**. They are on the same disk as your
conversations, so for a broken disk you still need *Download a backup* on a USB
stick now and then.

**A previous version of every conversation.** Each time a conversation is
saved, the version before it is kept as `conversations/.<id>.json.bak`. If a
conversation file is ever damaged or missing, it is read from that previous
version instead.

## Updating

```bash
./start.sh --update
```

This installs the newest **release** from GitHub and restarts OpenKatzeAI when
it was running. A release is a version that was tested as a whole and given a
number, such as `v1.0.0` (see [CHANGELOG.md](CHANGELOG.md)). Your
conversations, memory and settings are not touched. The command shows what
changed, and the app shows the notes of the new version once.

| Command | What it does |
|---|---|
| `./start.sh --update` | The newest release (until the first release exists: the newest version) |
| `./start.sh --rollback` | Back to the version you had before the last update. Run it again to return. |
| `./start.sh --update --latest` | The newest development version: the latest changes, less tested |
| `./start.sh --version` | Which version you have, for example `1.0.0 (v1.0.0)` |

- **It never goes back in time by itself.** If you follow the development
  version, `--update` keeps it until a newer release exists.

- **The first time**, when your folder is a plain copy instead of a `git`
  copy, the command turns it into one. Before that, it saves a copy of the
  whole folder in `~/.local/state/openkatzeai/backup-before-update-<date>.tar.gz`
  and removes the unused files of the very first (Dutch) version.
- **When you changed project files yourself**, the update stops and lists
  them, so nothing is lost.
- **Your own search engine** is updated at the same time.

## Uninstalling

```bash
./uninstall.sh
```

It asks before every step; just pressing Enter keeps your data:

1. stops OpenKatzeAI, removes the shortcuts and your own search engine;
2. asks whether to delete your conversations, memory, backups and logs
   (default: keep);
3. asks whether to delete your downloaded models (default: keep);
4. asks whether to remove the Ollama settings OpenKatzeAI added (default: yes);
5. asks whether to uninstall Ollama itself, with the steps from Ollama's own
   documentation (default: keep, other programs may use it);
6. if your data was deleted, asks whether to delete the program folder too.

Packages such as curl, git, bubblewrap and the graphics firmware stay, because
other programs use them too.

## Web search and your own search engine

When **Web** is on, the model searches by itself when it needs current
information, and can read web pages.

The best way is your **own search engine, SearXNG**. It is free software that
asks many search engines at once and returns the results without tracking,
cookies or adverts. `install.sh` installs it (or run `bash install-search.sh`
later). It then:

- only listens on your own computer (127.0.0.1, port 8888);
- **starts and stops together with OpenKatzeAI**, so there is nothing to
  manage;
- is used automatically for every web search, with safe search off;
- keeps its settings in `~/.local/share/openkatzeai/searxng/settings.yml`
  (your own changes there are kept when updating).

Web search needs SearXNG. Without it, the model says that it cannot search and
answers from its own knowledge. (Earlier versions read the search pages of
DuckDuckGo and Mojeek directly, but that broke whenever those sites changed or
asked for a robot check, so it was removed in 1.2.0.) To use a SearXNG
somewhere else on your network, enter its address under *Settings → Web
search*.

The search engines that SearXNG asks still see your computer's internet
address, but no cookies or profile are sent. Every search stays on your
computer otherwise.

## Speed

OpenKatzeAI does several things to make answers start sooner and keep the
graphics card free for the model:

- **The model is loaded as soon as you open the app** (and again when you start
  typing after it was unloaded), so your first question does not wait for
  loading.
- **Only one model is on the graphics card**, and Ollama handles **one request
  at a time** (`OLLAMA_NUM_PARALLEL=1`). Each extra parallel slot would need
  its own memory for the conversation.
- **The start of every request stays the same within a conversation.** Ollama
  can then reuse its work for everything it has already read, instead of
  reading the whole conversation again. For this, the memory is fixed when a
  conversation starts. Facts the model learns during a conversation are still
  in that conversation itself.
- **Long answers are drawn less often** while they are written, so the browser
  stays smooth.
- Every answer shows its **speed** and **how long it took before the first
  word**. That second number is mostly the time to read the conversation.

As a guide: on the Radeon RX 7900 XTX the default model writes about **40
tokens per second** (roughly 30 words per second), completely on the graphics
card.

What you can do yourself:

- **Think off** gives much faster answers with reasoning models, which is fine
  for simple questions.
- **Automatic conversation memory** (Settings, the default) keeps the model
  completely on the graphics card. A smaller fixed size makes reading long
  conversations faster.
- **A model that fits completely on the graphics card** is many times faster
  than one that partly runs on the processor. The dot next to the model name
  and `./start.sh --check` tell you.
- **Gemma 4 26B** is a "mixture of experts" model. It often answers faster than
  the 27B and 31B models.

## Troubleshooting

**Start here:** run `./start.sh --check`. It checks:

- Ollama and its version;
- your graphics card, its driver and your access to it;
- free disk space for models;
- whether the model fits completely on the graphics card, and how fast it is;
- your own search engine (it starts it for the test when OpenKatzeAI is not
  running);
- the sandbox for commands (bubblewrap);
- that Ollama, OpenKatzeAI and your search engine can only be reached from
  this computer, not from others on your network (if Ollama listens on
  `0.0.0.0`, anyone on your Wi-Fi could use your models; the check says how to
  fix it).

It explains every problem in plain words, with what to do. Add `--quick` to
skip the model and search tests.

**`./start.sh --check --full`** also gives the model a few real tasks, the way
the app uses it, with the model you chose in the app (or `--model <name>`):

- write a file with a tool, in a temporary folder that is removed afterwards;
- read the result of that tool and answer;
- ask for a web search when it needs current information;
- think first and then answer correctly (for models that can think);
- run a command in the sandbox.

Run it after updating Ollama or switching to a new model. It catches problems
that the automatic tests cannot see, because those use a fake Ollama.

| Problem | What to do |
|---|---|
| `./start.sh`: "Permission denied" | The file lost its "executable" mark, for example after copying. Run `chmod +x start.sh` (no `sudo` needed), or start it with `bash start.sh`. `./start.sh --update` sets it right for good. |
| "Ollama is not running" | Start again via the icon, or run `sudo systemctl restart ollama`. |
| Is the graphics card used? | Look at the dot next to the model name: filled means completely on the graphics card. You can also run `ollama ps`; it should say **100% GPU**. If it says CPU, restart the computer after installation and check with `groups` that you are in `render` and `video`. |
| "does not fit completely on the graphics card" | Choose a smaller *Conversation memory* in Settings, or a smaller model. |
| Slow, or the model will not load | Choose a smaller *Conversation memory* in Settings (for example 8K), or a smaller model. |
| "This model cannot use files, the web or memory" | That model has no tool support. It still answers from its own knowledge. Choose a model marked *tools* for files and web search. |
| Images cannot be added | Choose a model marked *images*. |
| "Reading PDF files needs pdftotext" | Install it with `sudo apt install poppler-utils` (`install.sh` does this too). |
| "This PDF contains no text" | It is a scan (a picture of text). Reading scans (OCR) is planned; until then, a model that supports images can read a screenshot of the page. |
| Web search does not work | Run `./start.sh --check`: it tests your own search engine. Not installed? Run `bash install-search.sh`. |
| A new model behaves strangely with files or the web | Run `./start.sh --check --full --model <name>`: it gives the model a few real tasks and says which one goes wrong. |
| The browser asks "Leave page?" | An answer is still being written, or something was not saved yet. Wait a moment, or stay on the page. |
| "OpenKatzeAI could not start" | Another program uses port 3210. Start on another port with `OPENKATZEAI_PORT=4000 ./start.sh`, or look at its messages: `journalctl --user -u openkatzeai` (or `~/.local/state/openkatzeai/server.log` without systemd). |
| The page says "open it with its icon" | Your browser is not signed in yet (or you use another browser). Open OpenKatzeAI with its icon or `./start.sh` once. |
| "the sandbox program (bubblewrap) is missing" | Install it with `sudo apt install bubblewrap` (`install.sh` does this too). |
| "bubblewrap is installed, but this computer does not allow it" | Ubuntu 24.04 and newer block sandboxes for normal users. `./start.sh --check` shows the command that allows it. Debian allows it by default. |
| "invalid tool call arguments … unexpected end of JSON input" | The model tried to write a file that was too long for one step, so its action was cut off. OpenKatzeAI now catches this and lets the model write the file in parts (you see a step "cut off, trying again in parts"). If it still fails, choose a larger *Conversation memory* in Settings, or ask for smaller files. |
| The model says there is "no Ollama" or "no internet" on your computer | It looked from inside the command sandbox, which has no network. The model is now told this; switch on *Commands may use the internet* if a command really needs the network. |
| A command cannot download anything | Commands have no internet in the sandbox. Switch on *Settings → Commands → Commands may use the internet*. |
| Ollama's log | `journalctl -u ollama -e` |

## How it works

```
 Browser (web/index.html, app.js, style.css)
     │  only talks to 127.0.0.1:3210, with a secret token on every request
     ▼
 server.py  ──────────────►  Ollama (127.0.0.1:11434)  ──►  your graphics card
     │
     ├─ file actions inside the folder you assigned
     ├─ commands in a bubblewrap sandbox (except in Fully free)
     ├─ network activity log (every outgoing connection)
     ├─ starts and stops your own search engine (SearXNG, 127.0.0.1:8888)
     ├─ web search (your SearXNG)
     └─ conversations/ and memory.md on disk
```

| File | What it is |
|---|---|
| `server.py` | The web server, written with only the Python standard library. It serves the page, forwards model requests to Ollama, carries out the model's actions, searches the web and stores conversations. |
| `web/index.html` | The page itself (HTML only). |
| `web/app.js` | All of the interface's JavaScript, including its own Markdown renderer and syntax highlighter. No libraries. Kept in its own file so the page can forbid inline scripts. |
| `web/style.css` | The black-and-white styling, light and dark. |
| `web/icon.svg` | The OpenKatzeAI cat: black in light mode, white in dark mode. Used in the browser tab, the app and this README. |
| `web/icon-app.svg` | The cat in white on a black square, for the applications menu, the desktop and notifications (visible on any background). |
| `install.sh` | One-time installation. |
| `install-search.sh` | Installs or updates your own search engine (SearXNG). Called by `install.sh`. |
| `start.sh` | Starts Ollama if needed, then the server in the background, and opens the browser. Also stops, restarts, checks and updates. |
| `tests/` | Automated tests (see below). |
| `.github/workflows/tests.yml` | Runs all tests on GitHub for every change. |

The server's endpoints, for the curious:

| Endpoint | Purpose |
|---|---|
| `GET /open?key=` | The private sign-in link (opened by the icon and `start.sh`; the key changes at every start) |
| `/api/...` | Forwarded unchanged to Ollama |
| `POST /app/tool` | Run one of the model's actions |
| `POST /app/stop` | Stop all running commands |
| `POST /app/quit` | Stop OpenKatzeAI completely (the button in the sidebar) |
| `GET/DELETE /app/network` | Show or clear the network activity list |
| `GET/POST /app/memory` | Read or save the memory |
| `GET /app/browse?path=` | List folders for the folder picker |
| `GET /app/conversations[?search=]` | List or search conversations |
| `GET/POST/DELETE /app/conversation/<id>` | Read, save or delete one conversation |
| `GET /app/backup` · `POST /app/restore` | Download or restore a backup |
| `GET /app/status` | Whether your own search engine is running |
| `GET /app/version` | The version and its notes from CHANGELOG.md |
| `GET /app/gpu` | Total and used video memory (for the automatic conversation memory) |
| `GET /app/backups` · `POST /app/backups/now` · `POST /app/backups/restore` | List, make or restore automatic backups |
| `GET/POST /app/autostart` | Whether OpenKatzeAI starts at login, and switching it |
| `GET /app/experiments` · `POST /app/experiments` · `POST /app/experiments/all-off` · `GET /app/experiments/log` | The experiments: their state, switching one, switching all off, the log |
| `POST /app/agents` · `POST /app/agents/<id>/stop` | Start or stop a background agent |
| `POST /app/root/unlock` · `POST /app/root/lock` | Root mode: unlock with the password (kept in memory for 15 minutes) or lock |
| `POST /app/browser/show` · `/close` · `/forget` | The experiment's browser: open it to sign in, close it, delete its profile |
| `GET/POST /app/settings` | Read or save the settings (on disk, so the same in every browser) |
| `POST /app/delete-all-conversations` | Delete every conversation (optionally also from the automatic backups) |
| `POST /app/delete-all-data` | Delete conversations, memory, backups, network list and settings |
| `POST /app/extract` | Convert an attached PDF, Word or OpenDocument file to text |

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

# The same, on a simulated computer that is six times slower
THROTTLE=6 python3 tests/e2e_test.py
```

On GitHub, `tests/systemd_test.sh` also runs OpenKatzeAI as a real systemd
user service: start, automatic restart after `kill -9`, *Stop OpenKatzeAI*
staying stopped, start at login from the app and from `start.sh`, the journal,
stop and restart.

`tests/test_experiments.py` tests every experiment: switching on and off and
the log; self-made tools (also that they cannot see your home folder in the
sandbox); root mode with a stand-in sudo (locked until unlocked, wrong password
refused, the password never written anywhere, expiry, locking when switched
off); managing models; background agents (reaching the goal, getting stuck,
stopping, the time limit, a model without tools); and the browser with a real
headless Chromium on a small test site (reading like a visitor, hidden text
left out, typing, submitting, signing in without the password ever shown to
the model, new tabs, going back, switching off and offline mode).

`tests/test_attacks.py` starts the real server and attacks it: requests
without or with a wrong token, foreign host names, broken and huge requests,
requests that hang up half way, reading, listing, searching and writing
outside the chosen folder (`../`, absolute paths, symbolic links), the model
trying to switch off the sandbox or to point web search at the home network,
reading pages on this computer or the home network (also written as
`2130706433` or `0x7f000001`), hostile conversation ids, backups and files
(including a zip bomb), and static files outside the `web` folder. The server
must refuse each one, never leak a file, and keep running.

On GitHub the tests run twice: on Ubuntu (everything, including the browser
test and a real systemd) and on **Debian 13** (the server, update, uninstall
and attack tests, with Debian's own Python, Node.js, poppler and bubblewrap).
The GitHub Actions they use are pinned to exact commits.

`python3 -m unittest discover -s tests` also runs `tests/test_check.py` (the
real `--check --full` against the fake Ollama), `tests/test_uninstall.py`
(the real `uninstall.sh` in a temporary home folder: saying no changes
nothing, Enter keeps data and models, and removing everything) and
`tests/test_update.py`: it
builds a local stand-in for GitHub with releases and runs the real
`./start.sh --update`, `--update --latest`, `--rollback` and `--version`
against it (newest release, version order 1.10 > 1.9, no going back in time,
rollback and back, a plain downloaded folder, your own changes are never
overwritten).

The tests also run automatically on GitHub for every change (the green check or
red cross next to each commit). The server unit tests include the sandbox (only the folder is writable, home is
hidden, the system is read-only, no network, Stop kills it) when bubblewrap is
installed, the automatic backups (private, once a day, the newest 7, restore)
and the previous version of a damaged conversation. The browser test walks
through 119 steps (including the folded settings, sources under answers, Continue, offline mode
enforced by the server, the same settings in a second browser, deleting all
conversations, and deleting all data): security checks (sign-in
link, token, no cookies, a browser that is not signed in, private file
permissions), moving old data,
the model picker, loading and unloading models, thinking on/off, answers with
tables and code, titles, regenerating and versions, regenerating with another
model, editing, file actions with permission prompts, all three modes,
stopping, models without tools, reopening conversations, search, pin, rename,
export, downloading models, your own instructions, dark mode and a phone-sized
screen, backup and restore, loading the model when the app opens, the warning
when a model does not fit on the graphics card, a folder list that answers
slowly, the sandbox notice, the extra approval after web content, the Fully
free confirmation, the network activity list, recovering from an action that
was cut off (writing the file in parts), and stopping OpenKatzeAI with its
button.

## Making a release

For the maintainer. A release is what `./start.sh --update` installs.

1. Put the new number in `VERSION` (for example `1.1.0`) and add a
   `## 1.1.0 – <date>` section at the top of `CHANGELOG.md`. The app shows that
   section after the update.
2. Merge into `main` and check that the tests on GitHub are green.
3. Create the tag on that commit of `main`: on GitHub *Releases → Draft a new
   release → Choose a tag → v1.1.0*, with the changelog section as text. Tags
   must be on `main`.

Numbers: the last one for fixes (1.0.1), the middle one for new features
(1.1.0), the first one for big changes (2.0.0).

## Security

Found a security problem? Please report it privately, not in a public issue:
see [SECURITY.md](SECURITY.md).

## Project principles

1. **Private** – nothing leaves your computer unless you ask for it (web search).
2. **Offline** – after installation it works without internet.
3. **Free and open source** – the project itself is GPL-3.0, and everything it
   depends on (Python, Ollama, the recommended models) is free software or
   openly licensed.
4. **Own code** – OpenKatzeAI itself uses no frameworks, no npm or pip packages
   and no CDNs; everything is small enough to read. The optional search engine
   (SearXNG) is a separate free program in its own folder.
5. **Free to use** – no content filters in the app; you are in control.
6. **Plain** – black and white, no decoration, only what is really needed.
7. **Linux only** – one platform, done well.

## Roadmap

What is planned next, how OpenKatzeAI compares with cloud assistants, the
known limitations and the security and privacy risks are described in
[ROADMAP.md](ROADMAP.md).

## Changelog

All changes, per version, are in [CHANGELOG.md](CHANGELOG.md). The app shows
the notes of a new version once, after an update.

## Licences of everything it uses

OpenKatzeAI itself is 100% free software (GPL-3.0). It contains no code copied
from elsewhere, no libraries, no fonts and no images from others: the cat icon
is drawn for this project. Everything it installs or uses:

| Part | Licence | Free software? |
|---|---|---|
| OpenKatzeAI (`server.py`, `web/`, scripts) | GPL-3.0 | ✅ |
| Python 3 | PSF License | ✅ |
| Ollama | MIT | ✅ |
| SearXNG (optional, own search engine) | AGPL-3.0 | ✅ |
| SearXNG's Python packages | Various free licences (BSD, MIT, Apache, …) | ✅ |
| bubblewrap (command sandbox) | LGPL-2.1-or-later | ✅ |
| Chromium (only for the browser experiment, optional) | BSD-3-Clause and others | ✅ |
| poppler-utils (`pdftotext`, PDF reading) | GPL | ✅ |
| curl, git, pciutils, zstd | Free licences | ✅ |
| Recommended models: Qwen3.8 27B, Gemma 4 (original and uncensored versions) | Apache-2.0 | ✅ open weights |
| Playwright (only for running the tests) | Apache-2.0 | ✅ |
| `firmware-amd-graphics` | Redistributable firmware, no source code | ❌ **not free** |

**The one exception is the graphics firmware.** AMD graphics cards only work
with a small firmware file from AMD that is loaded into the card. Its source
code is not published, which is why Debian keeps it in `non-free-firmware`.
Every Linux distribution needs it for these cards, and it runs on the graphics
card, not as a program on your computer. OpenKatzeAI does not need it: without
it, the model runs (slowly) on the processor. `install.sh` installs it only on
computers with an AMD card.

Models you download yourself through a Hugging Face link can have other
licences (for example the *Qwen Community License*). The model menu shows
each model's licence and marks the ones that are not open source; when it is
unknown, check the model's page.
The search engines SearXNG asks, Hugging Face and the Ollama library are web *services*
that OpenKatzeAI can contact when you ask for it; no code of theirs runs on
your computer.

## License

OpenKatzeAI is free software, released under the
[GNU General Public License v3.0](LICENSE).

In plain words: you may use, study, share and change it, also commercially.
If you share a changed version, you must share it under the same licence and
include the source code, so it stays free for everyone. There is no warranty.
See the [LICENSE](LICENSE) file for the exact terms.
