# OpenKatzeAI

**A private, offline AI chat that runs entirely on your own Linux computer.**
    OpenKatzeAI isn't trying to reinvent local AI.

    It's an ongoing experiment to build the local AI assistant I'd actually want to use.

    No subscriptions, no unnecessary cloud dependencies, no compromises on privacy.

    Just keep building, improving and learning.

    Because there's always room to make things better.

OpenKatzeAI gives you a ChatGPT-style chat in your browser. The AI model runs
on your own graphics card through [Ollama](https://ollama.com). Your
conversations never leave your computer, nothing is sent to a cloud service,
and after the one-time installation everything works without internet (only
web search needs a connection, and you can switch it off).

> **Status:** this project is being actively improved. The sections marked
> 🚧 describe work that is in progress on the `improvements` branch. This
> README is updated after every meaningful change.

---

## Table of contents

1. [Why OpenKatzeAI?](#why-openkatzeai)
2. [What you need](#what-you-need)
3. [Installation](#installation)
4. [Starting and stopping](#starting-and-stopping)
5. [What it can do](#what-it-can-do)
6. [Choosing a model](#choosing-a-model)
7. [Privacy and freedom](#privacy-and-freedom)
8. [Where your data lives](#where-your-data-lives)
9. [Troubleshooting](#troubleshooting)
10. [How it works (for the curious)](#how-it-works-for-the-curious)
11. [Project principles](#project-principles)
12. [Changelog](#changelog)
13. [License](#license)

---

## Why OpenKatzeAI?

| | Cloud AI (ChatGPT, Gemini, …) | OpenKatzeAI |
|---|---|---|
| Where your chats are stored | On the company's servers | In a folder on your own computer |
| Works without internet | No | Yes (after installation) |
| Monthly cost | Often | None – it uses your own hardware |
| Content restrictions | Decided by the company | None – you choose the model and its instructions |
| Can work with files on your computer | Limited | Yes, in a folder you choose |
| Source code | Closed | Free and open source, small and readable |

## What you need

- **Linux.** It is developed and tested for **Debian 13**. Other modern
  distributions with `systemd` should work too. Windows and macOS are not
  supported.
- **A graphics card with enough video memory.** It is tuned for the
  **AMD Radeon RX 7900 XTX (24 GB)**. Other AMD or NVIDIA cards work with
  smaller models. Without a suitable card it still works, but it will be slow
  because the processor does all the work.
- **About 20–40 GB of free disk space** for one or two models.
- **Python 3** (already installed on almost every Linux system).
- Internet **once**, for the installation and to download models.

## Installation

Open a terminal in the project folder and run:

```bash
bash installeer.sh
```

The installer:

1. installs a few basic tools if they are missing (`curl`, `zstd`, `pciutils`);
2. installs the AMD graphics firmware (`firmware-amd-graphics`) and gives
   your user access to the graphics card (groups `render` and `video`);
3. installs or updates **Ollama** (it automatically picks the ROCm build for
   AMD cards);
4. configures Ollama to listen only on your own computer and to use the
   video memory efficiently;
5. downloads the default model (about 16.6 GB – you can pause and resume);
6. adds an OpenKatzeAI shortcut to your applications menu and desktop.

If the installer asks you to restart the computer, do so – the new graphics
firmware only becomes active after a restart.

## Starting and stopping

- Click the **OpenKatzeAI** icon in your menu or on your desktop, **or**
- run `./start.sh` in the project folder.

The chat opens in your browser at <http://127.0.0.1:3210>. Keep the terminal
window open while you use it; close it (or press `Ctrl+C`) to stop.

## What it can do

- **Chat** – type a question and press Enter (Shift+Enter for a new line).
  Answers appear word by word. Press the stop button to interrupt.
- **Work with your files (📁)** – assign a folder and the model can look
  around, read, search, write and edit files and run commands there. File
  actions cannot leave that folder.
- **Search the web (🌐)** – the model searches by itself when it needs
  current information and can read web pages. Click to switch it off.
- **Memory (🧠)** – the model can remember important facts between
  conversations. You can view, edit or clear this memory in Settings.
- **Autonomy levels** – choose how much the model may do without asking:
  it can ask before every change, ask only for risky commands, or do
  everything by itself.
- **Long conversations** – a meter in the top right shows how full the
  model's working memory is. At 75 % the older part of the conversation is
  summarised automatically so you can keep going.
- **Attachments (📎)** – drag files into the chat, use the paperclip or paste
  a screenshot. Text files go along as text; images only if the model can
  see images.
- **Models** – download and remove models from inside the app.

🚧 Being added right now:

- A model picker that shows every installed model with its size,
  abilities (tools, thinking, vision) and whether it is loaded on the
  graphics card – and switches models smoothly, even in the middle of a
  conversation.
- Regenerate an answer (also with a different model) and flip between the
  versions, and edit a message you sent earlier.
- Nicer answers: tables, quotes, nested lists and coloured code – all with
  our own code, no external libraries.
- Automatic conversation titles, pinning, renaming, grouping by date,
  searching all conversations and exporting to Markdown.
- Conversations stored as files on disk instead of in the browser.
- Your own instructions for the model, a "think before answering" switch
  and a reply-language setting.

## Choosing a model

The default model is **Huihui-Qwen3.8-27B-abliterated** (Q4_K_M, 16.6 GB). It is
an *abliterated* (uncensored) version of Qwen3.8-27B: the base model's built-in
refusals have been removed. Qwen3.8 is released under the Apache 2.0 licence.

Rough guide for a 24 GB card:

| Model | Size | Good for |
|---|---|---|
| Qwen3.8 27B (abliterated or original) | 16.6–18 GB | All-round: writing, code, reasoning |
| Gemma 4 26B (MoE) | 16–19 GB | Fast answers, long documents |
| Gemma 4 31B | 19–20 GB | Strong, but leaves little room for long conversations |
| Gemma 4 12B / E4B | 8–10 GB | Light and very fast |

All of these are released under the Apache 2.0 licence. The bigger the model,
the less video memory is left for the conversation itself.

## Privacy and freedom

- **No cloud.** The model runs on your graphics card. The web page and the
  server only talk to your own computer.
- **No tracking, no accounts, no telemetry.**
- **The page loads nothing from the internet.** No fonts, scripts or images
  from other websites.
- **Web search is optional** and only uses privacy-friendly search engines
  (DuckDuckGo and Mojeek), or your own [SearXNG](https://docs.searxng.org)
  instance. Safe search is off: results are not filtered on content.
- **No content restrictions in the app.** What the model will and won't do is
  decided by the model you choose and the instructions you give it.

The app does keep a few protections that guard you against *other* programs
and websites. They do not limit what you can do yourself:

- the server only accepts connections from your own computer;
- every request needs a secret token that only the OpenKatzeAI page knows, so
  other websites open in your browser cannot control your computer through it;
- when the model opens web pages, addresses on your own computer or home
  network are refused, so a malicious web page cannot send it to your router
  or printer.

## Where your data lives

Everything is stored as ordinary files next to the program:

| What | Where |
|---|---|
| Conversations 🚧 | `conversations/` (one `.json` file per conversation) |
| The model's memory | `memory.md` (plain text you can edit) |
| Models | Ollama's own folder (`/usr/share/ollama/.ollama/models` for the system service) |
| Settings | Your browser's local storage |

Both `conversations/` and `memory.md` are listed in `.gitignore`, so they can
never be uploaded to GitHub by accident. Older versions used the Dutch names
`gesprekken/` and `geheugen.md`; these are renamed automatically on first start.

## Troubleshooting

| Problem | What to do |
|---|---|
| "Ollama is not running" | Start again via the icon, or run `sudo systemctl restart ollama`. |
| Is the graphics card used? | Ask a question, then run `ollama ps`. It should say **100% GPU**. If it says CPU: restart the computer after installation and check with `groups` that you are in `render` and `video`. |
| Slow, or out of memory | Choose a smaller conversation memory in Settings (for example 8K), or a smaller model. |
| Web search does not work | Run `python3 server.py --test-search your question` to see which search engines respond. |
| Ollama's log | `journalctl -u ollama -e` |

## How it works (for the curious)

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

- `server.py` – a small web server written with only the Python standard
  library. It serves the page, forwards model requests to Ollama, and carries
  out the actions the model asks for.
- `web/index.html` – the complete chat interface in a single file: HTML, CSS
  and JavaScript, without frameworks or libraries.
- `installeer.sh` / `start.sh` – installation and start scripts.

## Project principles

1. **Private** – nothing leaves your computer unless you ask for it (web search).
2. **Offline** – after installation it works without internet.
3. **Free and open source** – the project and everything it depends on
   (Python, Ollama, the recommended models) are free software or openly
   licensed.
4. **Own code** – no frameworks, no npm or pip packages, no CDNs. Everything is
   small enough to read.
5. **Free to use** – no content filters in the app; you are in control.
6. **Linux only** – one platform, done well.

## Changelog

### In progress (`improvements` branch)
- Server rewritten in English, with new file actions (`edit_file`,
  `search_files`), a Stop button that really ends running commands,
  conversations stored on disk, safe atomic file writing, safer web page
  fetching, privacy-friendly search without content filters, and optional
  SearXNG support.
- New English chat page with a model picker and the features listed above.

### Initial version
- Local chat through Ollama, file actions in an assigned folder, web search,
  memory, autonomous mode, automatic summarising, attachments and model
  management (interface in Dutch).

## License

No licence file has been chosen yet. Until one is added, the code is "all
rights reserved" by default. If you want others to be able to use and change
it freely, a common choice is the [MIT License](https://choosealicense.com/licenses/mit/)
or the [GNU GPL v3](https://choosealicense.com/licenses/gpl-3.0/).
