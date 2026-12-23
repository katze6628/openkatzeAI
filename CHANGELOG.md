# Changelog

Every release of OpenKatzeAI. `./start.sh --update` installs the newest
release; the app shows the notes of a new version once, after the update.

## 1.45.1 – 23 December 2026

**AMD install fix (take 2).** The installer now uses the **ROCm 6.3** PyTorch index,
which has wheels for Python 3.13 (ROCm 6.2 stopped at 3.12). This fixes "No matching
distribution found for torch" on Debian 13 / Python 3.13 without needing to install an
older Python. Override with `OPENKATZEAI_TORCH_INDEX` if your card needs a different build.

## 1.45.0 – 23 December 2026

**Longer clips, smoother motion, AnimateDiff — and an AMD install fix.**

- **Longer videos**: SVD runs can be chained (Segments 1–8) — each clip continues
  from the last frame of the one before — into one longer mp4.
- **Smoother motion**: an optional interpolation step (ffmpeg) raises the frame
  rate to a target fps for fluid playback.
- **AnimateDiff text→video**: a second video engine (pick it in Settings) that
  makes a clip straight from a text prompt, no starting image. Needs the ComfyUI
  AnimateDiff-Evolved node and a motion module.
- **Fix**: `install-image.sh` now builds ComfyUI's Python environment with a
  PyTorch-compatible interpreter (3.10–3.12) instead of whatever `python3` is,
  so the AMD/ROCm wheels install instead of failing with "No matching
  distribution found for torch" on Python 3.13.

## 1.44.0 – 23 December 2026

**Video generation (local).**

- Turn a still into a short **video** with Stable Video Diffusion on local ComfyUI
  — built-in nodes only, no extra plug-ins. Frames are assembled into an **mp4**
  with ffmpeg and land in the gallery, which now plays videos inline.
- **Animate** button on every gallery image, and **"Generate video (text →
  animate)"** in the command palette (it makes a still first, then animates it).
- `install-image.sh --video` downloads a Stable Video Diffusion model into ComfyUI
  so it works after one restart. Frames, fps and motion are configurable.

## 1.43.0 – 23 December 2026

**Deep research, agent crews, and a document pipeline.**

- **Deep research** (command palette): a background agent breaks your question into
  sub-questions, searches the web and your knowledge base, reads the best sources,
  and writes a cited `report.md` in the working folder — all local.
- **Agent crew**: a lead agent splits a project into roles and delegates each to a
  specialist sub-agent (researcher, writer, coder, reviewer…), then integrates the
  results. The agents panel now shows this as a **board** — sub-agents nested under
  the agent that started them, with a count and live status.
- **Document pipeline**: in Settings → Documentation, point "Ingest a folder" at a
  folder of mixed files; images and PDFs are OCR'd, audio is transcribed (Whisper),
  text is read, and it all becomes one searchable, cited knowledge source — locally.

## 1.42.0 – 23 December 2026

**Your own tools, hands-free voice, and a context breakdown.**

- **Custom tools (Python)**: a new editor (command palette → "Custom tools") where
  you write a small Python tool — name, description, parameters, code — that the
  model can call as `my_<name>`. It runs in the command sandbox; its arguments
  arrive in a dict `args` and it prints its result. Saving one switches on the
  tools capability so the model can use it.
- **Hands-free voice**: a 📞 button (when speech is set up) starts a continuous
  loop — you speak, it transcribes and sends, answers, reads the answer aloud, and
  listens again. It stops listening on its own after a short silence, so no
  clicking.
- **Context breakdown**: the memory meter's tooltip now shows what is filling the
  context window — conversation history, system prompt, and tool definitions —
  not just the total.

## 1.41.0 – 23 December 2026

**One-command speech setup.**

- New **install-speech.sh** builds whisper.cpp, downloads piper and both models
  (`--whisper-model`, `--voice` to choose), and fills in Settings → Speech for
  you — so local talk-and-listen works after one restart, the same way the image
  server does. Run it with `--no-stt` or `--no-tts` to install just one half.

## 1.40.0 – 23 December 2026

**Scan documents (OCR), and talk & listen — all local.**

- **OCR into the knowledge base**: in Settings → Documentation, add a scanned
  image or PDF; it is read locally with Tesseract (PDFs rendered page by page),
  the text is saved and indexed, and you can then search and ask about it. Nothing
  leaves the machine.
- **Local speech** (Settings → Speech): Whisper turns your voice into text and
  Piper reads answers aloud, both running on your computer. Turn it on and point
  to the programs and models; a **🎤** button appears in the composer and a **🔊**
  button on each answer. If the tools aren't set up, it says what to install.

## 1.39.0 – 23 December 2026

**Project facts, second opinions, and incognito.**

- **Project facts**: give a project a list of facts (one per line) in Settings and
  the model always gets them, as given, in every chat under that project.
- **Second opinion**: every answer has a **⚖ 2nd opinion** button that has another
  installed model review it — shown as a labelled note, kept out of the normal
  back-and-forth so it doesn't skew later replies.
- **Incognito chat**: start one from the command palette; it is never written to
  disk or the search index and disappears when you leave it. And **Forget** (the
  old Delete) now also wipes a conversation from the semantic search index, not
  just from disk.

## 1.38.0 – 23 December 2026

**Image → prompt, style presets, and a compare slider.**

- **Get prompt from image**: in the Generate window, pick a starting image and
  have your local vision model describe it as a ready-to-use prompt — works with
  any image engine, nothing leaves the machine.
- **Style presets**: save prompt fragments (Photo, Anime, Oil painting… and your
  own) in Settings, then click them in the Generate window to add them to a
  prompt.
- **Compare slider**: images made from another (upscale, outpaint) get a
  **Compare** button in the gallery that shows original vs result with a draggable
  before/after divider.

## 1.37.0 – 23 December 2026

**Upscale & outpaint, and a branch tree in the sidebar.**

- **Upscale** any gallery image (2×): an AI upscaler on Forge/A1111
  (extra-single-image), a quality resize on ComfyUI. **Outpaint** extends an image
  beyond its edges on ComfyUI (pad + inpaint the new border); you can describe
  what should appear around it. Results land back in the gallery.
- **Branch tree**: branched chats now appear nested under the chat they came
  from in the sidebar, with a ⑂ marker and indentation, so you can see which
  conversation split from which.

## 1.36.0 – 23 December 2026

**Image gallery, VRAM control, and conversation branches.**

- **Image gallery** (command palette → "Image gallery"): every image you made,
  with its prompt, seed and settings. **Reproduce** repeats one exactly (same
  seed); **Vary** keeps the prompt and rolls a new seed; **Use as start** drops it
  into image-to-image; **Delete** removes it. Seeds are captured from the server
  (Forge/A1111) or set by us (ComfyUI), so results are repeatable.
- **Models & memory (VRAM)** in Settings: choose how long Ollama keeps a model
  loaded (unload at once, 5 min, 30 min, or until you say so), see what's loaded
  now with per-model **Unload** and **Free all VRAM**, and optionally **free the
  chat model before generating an image** — handy when one GPU is shared.
- **Branch a conversation**: every answer has a **⑂ Branch** button that starts a
  new chat copied up to that point, so you can try a different direction without
  losing the original.

## 1.35.0 – 23 December 2026

**Pick from the server's lists, and image-to-image.**

- The **sampler, scheduler and model** fields now offer the real choices your
  image server reports (AUTOMATIC1111/Forge samplers & schedulers & checkpoints,
  ComfyUI's too) as a dropdown — with free typing still allowed. "Test
  connection" refreshes the lists.
- **Image-to-image**: in the Generate dialog you can **start from an image** and
  set how much to change it (denoise strength). Works on Forge/A1111 (img2img API)
  and ComfyUI (the picture is uploaded and run through a load → encode → sample
  workflow). The OpenAI-compatible API doesn't support it and says so.

## 1.34.0 – 23 December 2026

**Tunable image settings, and ComfyUI made easy.**

- **CFG scale, sampler and scheduler** are now settings, applied to AUTOMATIC1111/
  Forge and ComfyUI alike. The Generate dialog has an **Advanced** section to
  override steps, CFG, size and sampler for a single image without changing your
  defaults.
- **ComfyUI can be run for you.** `install-image.sh --engine comfyui` installs
  ComfyUI (its own virtual environment and the right PyTorch for your card), and
  the **"Run an image server for me"** switch now starts and stops ComfyUI too —
  so it's as simple as Forge: no separate terminal, no port to wire up.
  OpenKatzeAI detects which engine is installed and talks to it the right way.

## 1.33.0 – 22 December 2026

**ComfyUI support for image generation.**

- Image generation now has a third API style: **ComfyUI**. Point it at your local
  ComfyUI (default port 8188) and OpenKatzeAI runs a standard text-to-image
  workflow on it — submit, wait, fetch the result — all locally. Set the exact
  checkpoint name as the model, or leave it blank to use the first one ComfyUI
  has. Test connection lists ComfyUI's checkpoints.

(Note: the two other ideas from this round — managing models from the UI, and
searching across all conversations — already exist. Models: Settings shows your
installed models with Use/Delete and a download box with a progress bar, plus the
first-start wizard. Search: the sidebar search box searches titles and message
text, with a toggle for meaning-based search, and Ctrl/⌘+K jumps to it.)

## 1.32.0 – 22 December 2026

**Image installer: pick the engine, optional starter model.**

- `install-image.sh` now takes **`--engine forge`** (default) or **`--engine a1111`**
  (AUTOMATIC1111), switching cleanly between them (and re-installing if you change
  your mind). Both expose the same API, so OpenKatzeAI works with either.
- **`--download-model`** optionally fetches a small SD 1.5 starter checkpoint
  (~4 GB) so you can generate right away; without it the script tells you where to
  drop your own. Interactively it asks first. Override the URL with
  `OPENKATZEAI_IMAGE_MODEL_URL`.

## 1.31.0 – 22 December 2026

**Run the image server for you (like the search engine).**

- New **install-image.sh** sets up Stable Diffusion WebUI Forge in
  ~/.local/share/openkatzeai/image, picking the right PyTorch for your card
  (AMD/ROCm, NVIDIA/CUDA or CPU). You add a model checkpoint yourself.
- New **"Run an image server for me"** switch in Settings → Image generation.
  When it's on, OpenKatzeAI starts and stops Forge together with the app — just
  like SearXNG — and points image generation at it automatically, so there's no
  address to configure. The setting shows whether it's installed and running.
- The managed server listens only on 127.0.0.1, is checked in ./start.sh --check,
  and the first image waits for it to finish loading.

Note: the image server is much heavier than SearXNG (gigabytes of PyTorch plus a
model, and it uses the GPU), so this mode is off by default.

## 1.30.0 – 22 December 2026

**Image generation (local).**

- Generate images from a text prompt using a Stable-Diffusion server you run on
  this computer or local network — the **AUTOMATIC1111 / Forge** API, or any
  **OpenAI-compatible** local image server. Nothing goes to a cloud service: the
  endpoint is restricted to localhost and private addresses.
- Set it up in **Settings → Image generation** (enable, server address, API style,
  steps/size, optional model and default negative prompt) with a **Test
  connection** button that lists the server's models.
- A new **generate_image** tool means you can just ask ("make an image of …") and
  the model creates it; the picture shows in the step and opens full-size on
  click. There's also a **Generate image** entry in the command palette for a
  direct prompt box, with "Add to chat".
- Generated images are stored locally and fetched with your session token (shown
  via blob URLs), so they stay private and work under the strict CSP.

## 1.29.0 – 22 December 2026

**Multi-step undo, and a stop button for run.**

- **Undo now goes back more than one step.** Each file keeps a stack of up to 25
  previous versions, so you can step a file back change by change. The File
  changes panel shows how many undo steps each file has; **Undo** steps back once,
  and **Undo all** reverts every file all the way to how it was before its first
  change this session.
- **Stop a running command.** The ▶ Run button on a code block turns into a
  ■ Stop button while the command runs, so a long or stuck command can be ended
  on the spot.

## 1.28.0 – 22 December 2026

**Change history, run code from chat, and steer a running agent.**

- **File changes panel** (command palette → "File changes (review & undo)"):
  every file the model or an agent wrote, edited or patched and can still be
  reverted, newest first, with Undo per file and **Undo all**. One backup per
  file, kept locally.
- **Run code from the chat.** Bash/shell and Python code blocks in an answer get
  a **▶ Run** button that runs them in your work folder's command sandbox and
  shows the output right under the block. It asks first for anything that looks
  destructive, and needs a work folder set.
- **Steer a running agent.** Each running agent now has a box to send it an extra
  instruction or correction mid-run; the note enters its stream as your message
  and it picks it up on the next step — no need to stop and restart.

## 1.27.0 – 22 December 2026

**Images for background agents.**

- A background agent can now be given images with its goal. Attach an image (+,
  paste or drag) with agent mode on, and the picture is handed to the agent as
  part of its first instruction — it shows in the agent's conversation and is
  passed to a vision-capable model. The agent dialog says how many images are
  attached, and warns if the current model can't see them.
- Images are kept in the agent's conversation (for display and for resuming after
  a restart), not duplicated into the job file, so stored jobs stay small.

## 1.26.0 – 21 December 2026

**Citations, diff review, and smoother image attachments.**

- **Sources under answers now include the knowledge base.** When the model used
  `search_docs` or `semantic_search`, the answer's Sources row lists the exact
  documents and work-folder passages it consulted (📄 source · file), alongside
  any web sources — so you can see where an answer came from, local or online.
- **Diff review for every file change.** `write_file`, `edit_file` and
  `apply_patch` now return a unified diff, shown inline under the step with
  additions and removals coloured. Each change gets an **↩ Undo** button that
  restores the file to the version from just before the change (or removes it if
  it was newly created) — one backup per file, kept locally.
- **Image attachments pick the right model.** Attaching an image (via +, paste or
  drag) while a text-only model is selected now offers to switch to an installed
  vision model instead of just refusing, and says what to do if none is
  installed. (Chat vision itself — attach an image and ask about it — was already
  supported for vision-capable models.)

## 1.25.0 – 21 December 2026

**Documentation knowledge base.**

- New **Documentation** section in Settings. Point it at folders or files of
  docs on this computer (Markdown, text, reStructuredText, HTML) and they are
  embedded locally with the same embedding model used for the work folder — so
  nothing leaves the machine. Sources are listed with how many files are indexed;
  remove or reindex at any time.
- **Built-in references** for **Python**, **C** and **C++**: concise, original
  cheat-sheets shipped with the app. Add any of them with one click. They cover
  the core language, common standard-library calls, idioms and the usual
  gotchas — enough for the model to check itself rather than guess. Add your own
  doc folders for depth (e.g. a local copy of a library's manual).
- New **`search_docs`** tool: searches that knowledge base by meaning. It becomes
  available to the model automatically once at least one source is added, and it
  uses it when it is unsure how something works — before guessing. Indexing is
  incremental (only changed files are re-embedded) and runs in the background.

## 1.24.0 – 21 December 2026

**Auto-format.**

- **`format`** tool: formats a file (via `path`) or the whole project with the
  right formatter — ruff/black for Python, prettier for JS/TS/JSON/CSS/Markdown,
  gofmt for Go, rustfmt/cargo fmt for Rust. It changes files, so it asks first in
  Ask mode and is in the agent approval queue and Tool permissions. Runs in the
  command sandbox.

With this, the coding toolset is complete end to end: navigate (`repo_map`,
`find_files`, `semantic_search`), edit (`apply_patch`), format, check
(`run_checks`), and commit (`git` / `git_commit`).

## 1.23.0 – 21 December 2026

**Codebase map.**

- **`repo_map`** tool: a quick overview of the work folder's code — the classes,
  functions and types in each file (Python, JS/TS, Go, Rust, Ruby), with line
  numbers. The model (and agents) can grasp a project's structure without reading
  every file. Optional `path` to scope and `query` to keep only matching names.

## 1.22.0 – 21 December 2026

**Git tools.**

- **`git`** tool for the work folder's repository: `status`, `diff` (optional path
  or staged), `log`, `show`, `branch` (list or create), `add`. Read-only and
  staging operations, so they don't need confirmation.
- **`git_commit`** tool: stages everything and commits with your message (it
  supplies a fallback identity only when the repo has none). It counts as a change,
  so it asks first in Ask mode and goes through the agent approval queue.
- Both run in the command sandbox, are available in chat and to agents, and show up
  under Tool permissions. Local git only — no push/pull (those need credentials).

## 1.21.0 – 21 December 2026

**Code feedback loop — rood → groen.**

- **`run_checks` tool.** Runs the project's linters and tests in the work folder,
  auto-detected: ruff (or a syntax check) and pytest for Python, `tsc` and eslint
  for JS/TS, `go vet`, `cargo check`. Reports pass/fail per checker. Available in
  chat and to agents, and runs in the command sandbox like other commands.
- **Agents self-correct.** When a background agent says it is done and a work
  folder is set, the checks run automatically; if anything fails the agent is
  sent back with the errors to fix them (up to a few rounds) before the reviewer
  and the finish. So an agent that touches code keeps going until it is green.

## 1.20.0 – 21 December 2026

**Richer answers.**

- **Maths rendering.** `$…$` and `$$…$$` (and `\(…\)`, `\[…\]`) are rendered with
  KaTeX, which ships with the app (no internet needed, no change to the strict
  security policy).
- **Diagrams.** ` ```mermaid ` flowcharts (`graph TD` / `LR`, `A --> B`) are drawn
  as a diagram by a small built-in renderer; anything it can't draw falls back to
  the code block.
- **Nicer tables.** Markdown tables are now **click-to-sort** by any column, and a
  ` ```csv ` (or `tsv`) block is rendered as a sortable table.
- (Pasting/dragging images into the chat and auto-extracting text from PDF/Word
  uploads already worked.)

## 1.19.0 – 21 December 2026

**Privacy & security.**

- **Secret guard.** Anything that looks like a key, token or password is stripped
  out of web-search queries and of calls to MCP plugins before they leave the
  computer, and each removal is noted in the network log.
- **Sandboxed plugins.** An MCP plugin can be run boxed in (bubblewrap): its home
  folder is hidden, it can write only to its own work folder, with network. Turn
  it on per plugin (recommended for network connectors like GitHub, Slack,
  Fetch; leave off for Filesystem/SQLite). Connected sandboxed plugins show a 🔒.
- **Network activity** (which already lists everything that leaves your computer)
  now also shows secret-guard removals, and is reachable from the command palette.

## 1.18.0 – 21 December 2026

**Find, organise and control — three everyday-use upgrades.**

- **Search your conversations by meaning.** Next to the chat search box, the ≈
  button switches to semantic search over all your chats (uses the local
  embedding model), so you can find a conversation even without the exact words.
- **Projects.** Save a work folder + model + persona as a project (Settings →
  Projects or the command palette) and switch to set them all at once for new
  chats.
- **Tool permissions.** Decide per tool whether the model may use it: ask each
  time, always allow, or never (Settings → Tool permissions). "Never" blocks a
  tool outright; "always allow" skips the prompt even in Ask mode.

## 1.17.0 – 21 December 2026

**A prompt library and a plugin directory.**

- **Prompt / persona library** (button in the sidebar, or the command palette):
  save, search, edit and delete reusable prompts. **Use** drops one into the
  message box; **Persona** makes it guide your chats. Starts with a few useful
  ones. Stored privately on this computer (`/app/prompts`).
- **Plugin directory** for MCP connectors: Settings → Experimental → External
  tool servers now shows a catalog — Filesystem, GitHub, Fetch, Time, Memory,
  Slack, Notion, Brave Search, PostgreSQL, GitLab, Google Drive, SQLite. One
  click fills in the command and shows any token fields; the token is stored
  privately and passed to the plugin. Plugins add tools only — your AI model
  stays local.

## 1.16.0 – 21 December 2026

**Comfort, control and resilience.**

- **Themes & accent colour.** Settings → Appearance: Follow system / Dark /
  Light, plus a choice of accent colours. The design updates live.
- **Command palette** (Ctrl/⌘-K): search and run common actions — new chat,
  choose model, folder, theme, activity, and more — by keyboard.
- **Update notice.** A banner appears when a newer version is on GitHub, with the
  one-line update command (checked server-side, only when online; `/app/update/check`).
- **Automatic retry.** A temporary hiccup during an answer (Ollama busy or a
  dropped connection) now retries with backoff (1s, 2s, 4s) instead of failing,
  the same way agents already do.
- **Activity viewer.** See exactly what the model (or an agent) did in a chat —
  each tool action with its target and whether it succeeded, was denied, or
  errored (open it from the command palette).

## 1.15.0 – 21 December 2026

**Lots of small things that make it easier to use.**

- **Example prompts** on the welcome screen — click one to start (they adapt to
  whether a work folder is set).
- **Download any answer as Markdown** (next to Copy); code blocks already had a
  copy button.
- **One-click MCP servers**: quick-add buttons for GitHub, Filesystem, Time and
  Fetch fill in the command — you only add your token.
- **Keyboard shortcuts** with a `?` help list: Ctrl/⌘-K new chat, Ctrl/⌘-L or `/`
  focus the box, Esc stop.
- **Service health light** in the header: shows if Ollama is answering and the
  search engine is up, with a one-click restart for search and re-check.
- **Model button** now also shows the last speed (tokens/s) alongside the
  graphics-memory fit.
- **Drop a folder** on the window to jump straight to the folder chooser.
- **First-start wizard** can also grab the semantic-search and a vision model.
- **README**: a copy-paste one-line install.

## 1.14.0 – 21 December 2026

**A fresh, modern look.** A restyle to a clean, futuristic-business design: a
deep navy dark theme and a crisp light theme, both built on one cyan/indigo
accent with a subtle glow. Gradient primary buttons, active chips and chat
bubbles; glass (blurred, translucent) sidebar, header and dialogs; soft focus
glows; thin modern scrollbars; tighter headings. Purely styling — every control
stays where it was.

## 1.13.0 – 21 December 2026

**Connect external tool servers (MCP).**

- New experiment **External tool servers (MCP)**: connect local MCP servers
  (GitHub, filesystem, time, fetch, …) over stdio and the model can use their
  tools, named `mcp__<server>__<tool>`, in chat and as an agent.
- **No cloud AI involved.** MCP adds *tools and data* only; your chat model
  stays local (Ollama). Servers are plain commands you configure in Settings →
  Experimental, so you decide exactly what connects; tokens/keys go in the
  command's environment.
- Backend: a small JSON-RPC-over-stdio client (initialize, tools/list,
  tools/call) with connect/disconnect, config saved privately, auto-connect on
  start, and a `/app/mcp` API. Switching the experiment off disconnects every
  server. Fake MCP server + tests added.

## 1.12.0 – 21 December 2026

**A graphical installer, vision for agents, and the embedding model out of the box.**

- **Graphical installer** (`python3 install-gui.py`): shows your hardware and the
  recommended model, runs the normal `install.sh` while streaming the log, and
  pops a graphical password box when sudo is needed — no terminal required. The
  terminal `./install.sh` stays the reliable fallback.
- **The installer now also pulls the embedding model** (`nomic-embed-text`) so
  semantic search works right away (skip with `OPENKATZEAI_NO_EMBED=1`).
- **Agents can look at images.** A vision-capable agent can call `view_image` to
  load a picture from the work folder into the conversation and see it. (The chat
  already lets you attach images to vision models.)

## 1.11.0 – 21 December 2026

**Semantic search (RAG) over your folder.**

- New **`semantic_search`** tool: finds passages by *meaning*, not just exact
  words, using a local embedding model through Ollama. It builds an index of the
  work folder (chunked, cached by file mtime, only changed files re-embedded) and
  returns the most relevant passages with file and line.
- The embedding model defaults to `nomic-embed-text` (override with
  `OPENKATZEAI_EMBED_MODEL`); if it is not installed the tool says exactly how to
  pull it. The index is stored privately under the state folder, per work folder.
- Available in chat and to agents, next to the keyword `search_files`.

## 1.10.0 – 21 December 2026

**Easy setup: the right model for your computer, automatically.**

- **First-start wizard.** On the first run (no model yet), OpenKatzeAI looks at
  your graphics card / memory and recommends a model that fits, with the other
  options one dropdown away, and downloads it with a progress bar — no more
  guessing which model to pick.
- **The installer chooses the model too.** `install.sh` now picks a fitting
  model for your hardware instead of always pulling the 16.6 GB default
  (override with `OPENKATZEAI_MODEL=…`).
- **New:** `/app/recommend` and `server.py --recommend-model` expose the same
  hardware-based recommendation (RAM and video memory → a model tier).

## 1.9.0 – 21 December 2026

**The agent controls, in the interface.** The new agent capabilities now have
buttons in Settings → Experimental → Background agents:

- Each agent shows its **checklist/plan**, **token use**, and live status.
- **Answer** an agent that is waiting on an `ask_user` question, right there.
- **Approve / Deny** a risky action an agent queued in *ask* mode.
- **Undo** an agent's file changes after it finishes (with a count of what changed).
- Start dialog: **pick the best model automatically** (`auto`) and **repeat
  every N minutes** to save a recurring agent.
- A **recurring agents** list, with delete.

## 1.8.0 – 21 December 2026

**More control over autonomous agents, and smarter defaults.**

- **Undo an agent's file changes.** Before an agent starts, the work folder is
  snapshotted (folders under ~50 MB); when it finishes you get a list of what it
  added, changed and removed, and `POST /app/agents/<id>/undo` rolls the folder
  back to the snapshot.
- **Approval queue.** An agent set to *ask* mode now pauses on risky actions
  (`run_command`, `write_file`, `apply_patch`, root, model and tool changes, …)
  and waits for your yes/no via `POST /app/agents/<id>/approve` — so you stay in
  control even when the tab is closed, instead of the action being skipped.
- **Automatic model choice.** Start an agent with model `auto` and the best
  installed tool-capable model is picked for the work, with a smaller model used
  for the cheap planning, summarising and reviewing calls.
- **Structured checklist.** Agents get an `update_plan` tool to record their
  subtasks and tick them off, shown through the agent API alongside the plan.
- **`find_files` tool.** Find files by glob (`*.py`, `src/**/*.js`, `test_*`) in
  the work folder — in chat and for agents.
- New tests for all of the above; full backend suite green (89 passed).

## 1.7.0 – 21 December 2026

**Agents that think bigger and keep their state.** A batch of autonomy upgrades
for background agents.

- **Survive a restart.** Agent state is now written to disk and agents that were
  still running when the server stopped are picked up again on startup, from
  where they left off (`agents/` under the state folder).
- **Second-model review.** Before an agent accepts that the goal is done, a
  reviewer model checks the work; if it says "not yet", the agent is sent back
  to keep working (up to a couple of times) instead of finishing on its own say-so.
- **Ask when truly stuck.** An agent can call `ask_user` to pause and wait for
  your answer (bounded by its time limit), for the rare case where it genuinely
  cannot decide — answer via `POST /app/agents/<id>/answer`.
- **Sub-agents.** An agent can `spawn_agent` for a well-defined subtask and
  `check_agent` on its progress, with caps on how many run at once and no
  grandchildren.
- **Recurring agents.** Schedule an agent to run every N minutes (or once at a
  time) via `/app/schedules`; a timer fires the due ones.
- **Token meter.** Each agent now tracks prompt/response token counts, shown
  through the agent API.
- **Reads tool calls written as text.** Models that emit a tool call as plain
  text (``` ```json {…} ``` ``` or `<tool_call>…`) instead of in the tool-calls
  field are now understood.
- **`apply_patch` tool.** Make several edits to one file in one atomic call
  (all-or-nothing); available in chat and to agents, with a diff preview.
- New tests across all of the above; full suite green.

## 1.6.0 – 20 December 2026

**More autonomous.** Autonomous and Fully-free chats now keep working until the
task is really done, instead of stopping after 100 steps.

- **No step wall in the autonomous modes.** *Ask first* keeps its small cap (30
  steps), but *Autonomous* and *Fully free* run without a step limit. A new
  guard stops cleanly if the model repeats the exact same action three times in
  a row, and the Stop button and a one-click *Continue* are always there, so
  "no limit" stays safe.
- **Background agents no longer stop early.** An agent used to finish the moment
  the model answered without calling a tool, even when the goal was not done.
  Now it must confirm completion with a `GOAL COMPLETE` line; otherwise the
  agent nudges it to re-check the goal and carry on (up to a few times before it
  gives up), and it shows a live progress note while it works.
- **Plan, then execute.** A background agent first writes a short numbered plan
  of the subtasks and keeps it pinned in view, so it works through the goal in
  order instead of wandering over many steps. The plan shows in its conversation.
- **Smarter stuck-detection.** Besides the exact-same-action loop, the agent now
  also stops when the *same error* keeps coming back (4×) or when a run makes
  *no progress* (the same result 8× in a row), with near-identical actions
  matched by a whitespace- and case-flattened signature.
- **Effectively unlimited memory.** When a background agent's conversation
  outgrows its context window, the older steps are folded into a running summary
  (what is done, what was learned, what remains) instead of being dropped, so
  the agent keeps the thread over very long runs.
- New tests: `test_carries_on_when_it_stops_early`,
  `test_stops_on_the_same_error_repeating`, `test_plan_and_rolling_summary_helpers`.

## 1.5.0 – 11 December 2026

**Experimental (risky on purpose).** A new part of the settings with proofs of
concept that are off until you tick *I understand the risks*. A red label at
the top shows while one is on, and one click switches all off. Every action is
logged, and the server enforces it all.

- **Browser with your own sign-ins.** The model controls a real Chromium with
  a profile of its own, in which you sign in once. It opens, reads (visible
  text and numbered elements), clicks, types, chooses, presses keys, scrolls
  and goes back, and follows new tabs. It does not ask first. It is controlled
  over a private pipe, not a network port, and the browser's own background
  connections are switched off. A password typed into a page is never shown to
  the model.
- **The model writes its own tools** in Python and uses them right away
  (`my_<name>`), running like commands (in the sandbox outside *Fully free*).
- **Root mode**: commands as root after you unlock with your password, which
  stays only in memory for 15 minutes; it asks before each root command except
  in *Fully free*.
- **The model manages its own models**: list, download, delete, switch.
- **Background agents**: a goal plus a time limit of your choice; the model
  works on the server until done, out of time, stuck or stopped, also with the
  page closed. Its work shows as a conversation, and a desktop notification
  says when it ends.
- New `browser.py` (Chrome DevTools Protocol over a pipe, standard library
  only).
- New tests: `tests/test_experiments.py` (16 tests, including a real headless
  browser) and 10 more browser-test steps.

## 1.4.0 – 11 December 2026

Security, privacy and free software.

- **Security fixes found by the new attack tests:**
  - The model could pass OpenKatzeAI's own internal settings in its actions:
    a search engine address (`_searxng`) that the server would then contact,
    even on your home network, which bypassed the block on local addresses.
    The server now ignores every such setting that comes from the model.
  - A request with an invalid `Content-Length` was read as empty, and saving
    the memory then **emptied the memory**. Invalid, negative or incomplete
    requests are now refused, and the memory is only saved when a memory text
    is sent.
  - Some broken requests (valid JSON that is not an object, or too large)
    dropped the connection instead of answering. Every request now goes
    through one safety net that answers with a clear error.
- **A clear message when the computer blocks the sandbox.** If bubblewrap is
  installed but not allowed to make a sandbox (as on Ubuntu 24.04 and newer, or
  in some containers), commands now explain that and point to
  `./start.sh --check`, instead of showing bubblewrap's own error. Found by the
  new Debian 13 test run.
- **Hidden text on web pages is left out** before the model reads a page:
  elements hidden from visitors (`display:none`, `hidden`, `aria-hidden`,
  zero font size, zero opacity, templates) and invisible characters
  (zero-width, direction and "tag" characters). That is where instructions
  for AI models are usually hidden. Search results are cleaned the same way.
- **`--check` checks that Ollama, OpenKatzeAI and SearXNG can only be reached
  from this computer**, and explains how to fix it if not (for example when
  Ollama listens on `0.0.0.0`).
- **Each model's licence** is shown in the model menu and the model list, and
  models that are not open source are marked *⚠ not open source*.
- **SECURITY.md**: how to report a security problem privately.
- **Tests:**
  - new attack tests (`tests/test_attacks.py`, 17 tests) against the real
    server;
  - a second test run on Debian 13;
  - the GitHub Actions are pinned to exact commits.

## 1.3.0 – 11 December 2026

More stability and a simpler settings window.

- **Restarts itself after a crash.** Where systemd is available, OpenKatzeAI
  now runs as a systemd user service, which `start.sh` writes by itself. A
  crash restarts it within seconds; *Stop OpenKatzeAI* in the app and
  `./start.sh --stop` stop it for real. Its messages go to the journal
  (`journalctl --user -u openkatzeai`), which keeps them small. Without systemd
  it runs as before, with `server.log` kept below 5 MB; `searxng.log` too.
- **Start at login** (optional): *Settings → Program*, or
  `./start.sh --autostart on|off`. OpenKatzeAI then waits in the background;
  the model is only loaded when you open the chat.
- **A simpler settings window.** At the top is what you use every day: models,
  reply language, conversation memory and your instructions. The rest is
  folded: *Download more models*, *The model's memory*, *Privacy and
  internet*, *Your data and backups*, and *Program*. When no model is installed
  yet, the download part opens by itself.
- `uninstall.sh` also removes the service, and `--check` shows whether it is
  used and whether it starts at login.

## 1.2.0 – 11 December 2026

Stability and simplicity.

- **`./start.sh --check --full`**: gives the model you chose in the app (or
  `--model <name>`) a few real tasks, the way the app uses it. It writes a
  file with a tool (in a temporary folder), reads the tool result and answers,
  asks for a web search, thinks before answering, and runs a command in the
  sandbox. This catches problems after an Ollama or model update that the
  automatic tests, which use a fake Ollama, cannot see.
- **Web search only through SearXNG.** The built-in DuckDuckGo and Mojeek
  readers are removed: they read those sites' web pages and broke whenever the
  pages changed or asked for a robot check. SearXNG is installed by
  `install.sh`. Without it, the model says plainly that it cannot search and
  how to install it, and `--check` warns. `--test-search` is removed too (the
  check tests SearXNG).
- **Removed the code for upgrading from the first (Dutch) version**: renaming
  `geheugen.md` and `gesprekken/`, converting the old browser settings and
  conversations, and removing old files and shortcuts. Since 1.0.0 nobody needs
  it, and fewer code paths mean fewer ways to break. (`.gitignore` still lists
  the old names, so old private files can never be committed by accident.)
- About 180 lines of search and upgrade code were removed from `server.py`
  (net 51 lines shorter, because `--check --full` was added) and 40 from
  `web/app.js`.

## 1.1.0 – 11 December 2026

- **The same settings in every browser.** Settings are now stored on disk
  (`~/.local/state/openkatzeai/settings.json`). Every browser you open
  OpenKatzeAI in gets them, and the backups include them. The browser keeps a
  copy for when the server cannot be reached.
- **Sources under answers.** When the model used the web, the pages behind the
  answer are listed under it, numbered: pages it read, and search results it
  links to (or the first results if it links to none). They open in a new tab.
- **Continue.** After an answer that was cut off (conversation memory full),
  that you stopped, or that reached the step limit, a *Continue* button lets
  the model go on where it stopped.
- **Offline mode** (Settings). Nothing is sent to the internet: no web search,
  no web pages, no model downloads, no updates (`./start.sh --update` refuses
  too), and commands get no network. The server enforces it from the settings
  on disk, not only the page. An *Offline* chip shows it; one click switches it
  off. `--check` skips its internet tests.
- **Delete all conversations** (Settings → Your data). It closes and deletes
  every conversation at once, with their previous versions, optionally also
  from the automatic backups, and takes the model out of the graphics card.
- **Delete all my data…** removes conversations, memory, automatic backups, the
  network list and the settings, and optionally all downloaded models. You
  type *delete* to confirm.
- **`./uninstall.sh`** removes OpenKatzeAI step by step and asks before
  everything that touches your data (pressing Enter keeps it). It can also
  delete models and uninstall Ollama itself, with the steps from Ollama's
  documentation.
- Fixed: the confirm colour of *Stop OpenKatzeAI* used a colour variable that
  does not exist.

## 1.0.0 – 11 December 2026

The first numbered release.

- **Stable releases and rollback.** `./start.sh --update` now installs the
  newest *release* (a tested version such as v1.0.0) instead of every new
  change. `./start.sh --rollback` goes back to the version you had before
  (run it again to return). `./start.sh --update --latest` follows the
  development version, and `./start.sh --version` shows which version you
  have. After an update the app shows what is new, once.
- **Automatic backups.** Once a day, all conversations, the memory and the
  settings are saved in `~/.local/state/openkatzeai/backups/` (only you can
  read them; the last 7 are kept). *Settings → Backup* lists them, with a
  *Restore* button and *Make one now*.
- **A previous version of every conversation.** Before a conversation file is
  saved, the old one is kept as `.<id>.json.bak`. If a file is ever damaged,
  the conversation is read from its previous version instead of being lost.
- **Automatic conversation memory** (the new default). OpenKatzeAI works out
  how much conversation fits on your graphics card next to the model, using
  the card's free memory, the model's size and how much memory each token
  needs (it counts only the layers that remember the whole conversation, so
  Gemma's sliding-window and Qwen's linear-attention layers are handled). If
  a model still ends up partly on the processor, the size is halved once and
  the model reloaded. The old default (16K) switches to Automatic once; a size
  you chose yourself is kept.

## Before 1.0.0

### December 2026 – Fixes and licence check

- **Security fix: no more sign-in cookie.** Browsers send a cookie for
  `127.0.0.1` to *every* port. So any other web server on this computer (for
  example one started by another user) could have received it when you
  opened it, and used OpenKatzeAI. Sign-in now works without cookies: the
  private link ends in `#launch=<key>` (the part after `#` is never sent over
  the network). The page trades that key for the secret (`POST /app/session`)
  and keeps it in its own browser storage, which only this exact address and
  port can read. A bookmark keeps working; a browser that is not signed in
  sees "open it with its icon".
- **Redirects are now listed in Network activity.** When a website sends the
  model on to another address, that address is listed too.
- Checked the code with ruff (Python), ESLint (JavaScript, run once from a
  temporary folder; not a dependency) and shellcheck: no undefined names or
  unreachable code. An unused import in a test was removed.
- **Licence check.** See [Licences of everything it uses](README.md#licences-of-everything-it-uses).

### December 2026 – Long files

- **Cut-off actions no longer stop the answer.** When a model writes a file
  that is too long for one step, Ollama reports
  `invalid tool call arguments … unexpected end of JSON input`. OpenKatzeAI now
  tells the model what happened and it writes the file again in parts (at
  most twice per answer; after that a clear explanation is shown).
- **`write_file` can append** (`append: true`), so long files are written in
  parts of about 150 lines. The step is shown as *Adds to …*, and the
  permission question says *May I add this to the file?*
- **The model knows about the sandbox.** It is told that commands have no
  network (so they cannot reach Ollama either) and that this is a limit of the
  sandbox, not of the computer, so it no longer concludes that "Ollama is not
  installed".

### December 2026 – Security round

- **Sign-in for you only.** The icon opens a private link that signs in your
  browser (first with a cookie; replaced by browser storage in the next
  round, see above). Other users of the computer get a page that says to use
  the icon.
  The secret survives restarts, so "Invalid token" after a restart is gone.
- **Private files.** Conversations, memory, the secret, logs and the SearXNG
  settings are readable only by you; older files are fixed at start.
- **Sandbox for commands** in *Ask first* and *Autonomous* (bubblewrap): only
  the chosen folder is writable, home is hidden, the system is read-only, no
  internet unless you allow it in Settings. *Fully free* has no sandbox, now
  asks for confirmation, and explains the risk.
- **Protection against hidden instructions in web pages.** Web content is
  marked as untrusted, the model is told to never follow orders from tool
  output, and after web content *Autonomous* asks before writing, commands and
  memories (*Ask first* also asks before memories).
- **Network activity** in Settings: every outgoing connection, with time,
  reason and destination, stored privately; can be cleared.
- **Stop OpenKatzeAI** button in the sidebar: saves, frees the graphics card,
  stops commands, SearXNG and the server.
- **Strict Content-Security-Policy** (`script-src 'self'`, plus
  `base-uri`/`form-action` `'none'`, `nosniff`, `no-referrer`): the JavaScript
  and CSS moved to `web/app.js` and `web/style.css`.
- **Quieter, pinned SearXNG.** The tracker-URL plugin, which downloaded rules
  from `cdn.jsdelivr.net` and `clearurls.xyz` at every start, is off (also in
  existing installations), and SearXNG is fixed to a tested version.
- Measured whether a faster language than Python would help: the server adds
  about 0.5 ms before the first word and forwards 5,000 chunks in 7 ms. All
  the time goes to the model on the graphics card, so Python stays.

### December 2026 – OpenKatzeAI

**Model switching**
- A model picker with each model's size, quantisation, context length and
  abilities, and whether it is loaded and completely on the graphics card.
- Switching unloads the previous model and loads the new one straight away.
- Every conversation remembers its model; every answer shows which model wrote
  it.
- Regenerate with another model, a *Think* switch for reasoning models, and
  recommended models with one-click download.

**Chat**
- Regenerate with versions, and edit earlier messages.
- Automatic titles, pinning, renaming, export to Markdown and date groups.
- Search across all messages.
- Your own instructions, a reply-language setting and keyboard shortcuts.
- Own Markdown renderer with tables, quotes and nested lists, and own
  black-and-white syntax highlighting.

**Files and autonomy**
- PDF, Word and OpenDocument files as attachments and in the assigned folder,
  converted to text on your own computer (own code for Word and OpenDocument,
  `pdftotext` for PDF).
- New `edit_file` and `search_files` actions.
- Stop really ends running commands.
- Three modes: Ask first, Autonomous and Fully free.

**Web search**
- Your own search engine (SearXNG), installed by `install.sh`, started and
  stopped together with OpenKatzeAI, and used automatically.
- No content filters, safe search off, and Bing removed.

**Speed**
- The model is loaded when the app opens.
- The start of every request stays identical within a conversation, so Ollama
  can reuse its work.
- One request at a time on the graphics card.
- Smoother drawing of long answers, and the time to the first word under every
  answer.

**Reliability**
- The memory meter uses the model's real token count.
- A warning when a model does not fit on the graphics card.
- Saving is retried automatically, and the browser warns before you close the
  page with something unsaved.
- Huge command output no longer fills the memory, and broken or oversized
  requests are refused cleanly.
- The folder picker always uses the folder you typed.

**Tools**
- `./start.sh` starts in the background, without a terminal window, with
  `--stop`, `--restart`, `--foreground`, `--check` and `--update`.
- Backup and restore in Settings.
- `./start.sh --check` gives clear results, improved after the first test on
  real hardware.

**Privacy and storage**
- Conversations are stored as files on disk, and all writes are atomic.
- Nothing is loaded from the internet by the page.
- Stricter protection of the home network.
- `.gitignore` keeps private data out of Git.

**Design and project**
- Everything is in English.
- Plain black and white, with an own cat mascot.
- GPL-3.0 licence.
- Tests on GitHub for every change: 21 server tests, 12 Markdown tests and a
  58-step browser test.

### First version – *Lokale AI*

- Local chat through Ollama, file actions in an assigned folder, web search,
  memory, autonomous mode, automatic summarising, attachments and model
  management, with a Dutch interface.
