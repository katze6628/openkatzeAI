"""End-to-end browser test of OpenKatzeAI against a fake Ollama (tests/mock_ollama.py).

No graphics card or real model is needed. Requirements: Python 3 and Playwright
(pip install playwright, then: playwright install chromium).

Run from the project folder:   python3 tests/e2e_test.py
It prints PASS/FAIL per check and leaves screenshots in /tmp/okai_test/shots.
Set CHROME=/path/to/chrome to use an installed Chrome/Chromium instead.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_server import DOCX, make_pdf

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
APP = "/tmp/okai_test/app"
WORK = "/tmp/okai_test/work"
SHOTS = "/tmp/okai_test/shots"
PORT, MOCK = 3299, 11555
QWEN = "hf.co/huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF:Q4_K_M"
results = []


def check(name, ok, info=""):
    results.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info and not ok else ""), flush=True)


def log_entries():
    with open("/tmp/mock_log.jsonl") as f:
        return [json.loads(l) for l in f if l.strip()]


for d in (APP, WORK, SHOTS):
    shutil.rmtree(d, ignore_errors=True)
shutil.copytree(REPO, APP, ignore=shutil.ignore_patterns(".git", "tests", "conversations", "memory.md"))
os.makedirs(WORK); os.makedirs(SHOTS)
# Data from before this start: a memory and one conversation (files made readable for others, as old versions did)
open(os.path.join(APP, "memory.md"), "w").write("- [2026-01-01] old memory fact\n")
os.makedirs(os.path.join(APP, "conversations"))
json.dump({"id": "oldchat1", "title": "Oude chat", "titleSet": True, "updated": int(time.time() * 1000) - 86400000 * 3,
           "messages": [{"role": "user", "content": "hallo oud"}, {"role": "assistant", "content": "**oud** antwoord"}]},
          open(os.path.join(APP, "conversations", "oldchat1.json"), "w"))
os.chmod(os.path.join(APP, "conversations", "oldchat1.json"), 0o644)
os.chmod(os.path.join(APP, "memory.md"), 0o644)
open("/tmp/mock_log.jsonl", "w").close()

mock = subprocess.Popen([sys.executable, os.path.join(HERE, "mock_ollama.py"), str(MOCK)])
STATE = "/tmp/okai_e2e_state"
shutil.rmtree(STATE, ignore_errors=True)
# A 24 GB graphics card with 1 GB in use by the desktop (for the automatic conversation memory)
env = dict(os.environ, OPENKATZEAI_PORT=str(PORT), OLLAMA_PROXY_PORT=str(MOCK), XDG_STATE_HOME=STATE,
           OPENKATZEAI_FAKE_VRAM=f"{24 * 1024**3},{1_000_000_000}")
srv = subprocess.Popen([sys.executable, os.path.join(APP, "server.py"), "--no-browser"], env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
time.sleep(1.2)
URL = f"http://127.0.0.1:{PORT}/"
LAUNCH = open(os.path.join(STATE, "openkatzeai", "launch-url")).read().strip()


def open_settings(page):
    """Opens Settings with every folded part open, so the test can reach all controls."""
    page.click("#settingsBtn")
    page.wait_for_selector("#settingsDialog[open]")
    page.evaluate("() => document.querySelectorAll('#settingsDialog details.section').forEach(d => d.open = true)")


def raw(path, headers=None, data=None):
    try:
        r = urllib.request.urlopen(urllib.request.Request(URL + path, headers=headers or {}, data=data))
        return r.status, r.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")

try:
    # security checks on the raw server
    try:
        urllib.request.urlopen(urllib.request.Request(URL + "app/conversations"))
        check("request without token is refused", False)
    except urllib.error.HTTPError as e:
        check("request without token is refused", e.code == 403)
    try:
        urllib.request.urlopen(urllib.request.Request(URL, headers={"Host": "evil.com"}))
        check("foreign Host header is refused", False)
    except urllib.error.HTTPError as e:
        check("foreign Host header is refused", e.code == 403)
    secret = open(os.path.join(STATE, "openkatzeai", "secret")).read().strip()
    check("secret and launch link are private (0600)",
          all(os.stat(os.path.join(STATE, "openkatzeai", n)).st_mode & 0o077 == 0 for n in ("secret", "launch-url")))
    check("state folder is private (0700)", os.stat(os.path.join(STATE, "openkatzeai")).st_mode & 0o077 == 0)
    code, body = raw("")
    check("page holds no secret", code == 200 and secret not in body)
    check("launch key is after '#' (never sent to a server)", "/#launch=" in LAUNCH)
    check("no token is refused", raw("app/conversations")[0] == 403)
    check("wrong token is refused", raw("app/conversations", {"X-Token": "x" * 43})[0] == 403)
    check("right token is accepted", raw("app/conversations", {"X-Token": secret})[0] == 200)
    code, body = raw("app/session", {"Content-Type": "application/json"}, b'{"key": "wrong"}')
    check("wrong launch key gets no secret", code == 403 and secret not in body)
    code, body = raw("app/session", {"Content-Type": "application/json"}, json.dumps({"key": LAUNCH.split("#launch=")[1]}).encode())
    check("launch key is traded for the secret", code == 200 and json.loads(body).get("token") == secret)
    check("no cookie is set (cookies are shared with every port)", "Set-Cookie" not in str(urllib.request.urlopen(URL).headers))
    code, body = raw("app.js")
    check("script file is public but holds no secret", code == 200 and secret not in body)
    check("memory.md made private (0600)", os.stat(os.path.join(APP, "memory.md")).st_mode & 0o077 == 0)

    with sync_playwright() as p:
        chrome = os.environ.get("CHROME")
        browser = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 860}, accept_downloads=True)
        page = ctx.new_page()
        if os.environ.get("THROTTLE"):     # simulate a slower computer, e.g. THROTTLE=6
            ctx.new_cdp_session(page).send("Emulation.setCPUThrottlingRate", {"rate": float(os.environ["THROTTLE"])})
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(f"HTTP {r.status} {r.url}") if r.status >= 400 and "favicon.ico" not in r.url else None)

        # Settings this browser had before (no settings on disk yet)
        page.goto(URL + "icon.svg")   # same origin, but the app does not run here
        page.evaluate("""() => {
          localStorage.setItem('okai.settings', JSON.stringify({model:'gemma4:12b', lang:'Dutch', mode:'ask', ctx:16384, internet:true, folder:''}));
          localStorage.setItem('okai.seenVersion', JSON.stringify('0.9.0'));   // as if just updated from 0.9.0
        }""")
        page.goto(LAUNCH)
        page.wait_for_function("() => !!localStorage.getItem('okai.token')", timeout=5000)
        check("launch link signs in and removes the key from the address", page.url == URL, page.url)
        check("no cookies are used", ctx.cookies() == [])
        other = browser.new_page()
        other.goto(URL)
        other.wait_for_selector("text=opens a private link", timeout=5000)
        check("a browser that is not signed in sees 'open it with its icon'", "./start.sh" in other.inner_text("body"))
        other.close()
        page.wait_for_selector("#chatList .chat")
        page.wait_for_selector("#newsDialog[open]", timeout=8000)
        version = open(os.path.join(REPO, "VERSION")).read().strip()
        check("after an update the app shows what is new, once", version in page.inner_text("#newsTitle")
              and "rollback" in page.inner_text("#newsDialog"), page.inner_text("#newsDialog")[:200])
        page.screenshot(path=f"{SHOTS}/00_whats_new.png")
        page.click("#newsDialog [data-close]")
        check("the version is remembered", page.evaluate("() => JSON.parse(localStorage.getItem('okai.seenVersion'))") == version)
        page.wait_for_timeout(600)
        check("conversation from disk is listed", "Oude chat" in page.inner_text("#chatList"))
        cf = os.path.join(APP, "conversations", "oldchat1.json")
        check("files from before are made private at start", os.stat(cf).st_mode & 0o077 == 0 and os.stat(os.path.dirname(cf)).st_mode & 0o077 == 0)
        page.wait_for_timeout(500)
        disk = json.load(open(os.path.join(STATE, "openkatzeai", "settings.json")))
        check("this browser's settings become the settings on disk", disk.get("model") == "gemma4:12b" and disk.get("lang") == "Dutch", str(disk)[:200])
        check("model button shows short name", page.inner_text("#modelBtn .name") == "gemma4:12b", page.inner_text("#modelBtn .name"))
        for _ in range(50):
            if any(e.get("path") == "/api/generate" and e["body"].get("model") == "gemma4:12b" for e in log_entries()):
                break
            time.sleep(0.1)
        check("model is loaded as soon as the app opens (warm-up)",
              any(e.get("path") == "/api/generate" and e["body"].get("model") == "gemma4:12b" for e in log_entries()))
        page.wait_for_function("() => document.querySelector('#toast').textContent.includes('does not fit completely')", timeout=5000)
        check("warning when a model does not fit on the graphics card", "70%" in page.inner_text("#toast"))
        check("automatic size is halved once when the model did not fit",
              page.evaluate("() => JSON.parse(localStorage.getItem('okai.ctxCap') || '{}')['gemma4:12b']") == 8192)
        check("the model is reloaded with the smaller size",
              any(e.get("path") == "/api/generate" and e["body"].get("model") == "gemma4:12b"
                  and (e["body"].get("options") or {}).get("num_ctx") == 8192 for e in log_entries()))
        page.screenshot(path=f"{SHOTS}/01_start.png")

        # Model picker
        page.click("#modelBtn")
        page.wait_for_selector("#popup .item")
        txt = page.inner_text("#popup")
        check("model menu lists all models with details", "Huihui-Qwen3.8-27B-abliterated:Q4_K_M" in txt and "27.8B" in txt and "thinking" in txt and "tiny:1b" in txt, txt[:200])
        check("model licences are shown, with a warning for a non-free one",
              txt.count("Apache-2.0") == 2 and "not open source: Llama Community License" in txt, txt[:400])
        lic = page.evaluate("""() => [
          modelLicence({model_info: {"general.license": "MIT"}}),
          modelLicence({model_info: {"general.license": "cc-by-nc-4.0"}}),
          modelLicence({license: "Gemma Terms of Use\\nLast modified: 2024"}),
          modelLicence({license: "Tongyi Qianwen LICENSE AGREEMENT"}),
          modelLicence({model_info: {"general.license": "other"}}),
          modelLicence({})].map(l => [l.name, l.free])""")
        check("licences are recognised (free, restricted, unknown)", lic == [["MIT", True], ["non-commercial (CC BY-NC)", False],
              ["Gemma Terms of Use", False], ["Qwen licence", False], ["other", None], ["", None]], str(lic))
        page.screenshot(path=f"{SHOTS}/02_model_menu.png")
        page.click("#popup .item:has-text('Huihui-Qwen3.8')")
        page.wait_for_function("() => document.querySelector('#modelBtn .dot').classList.contains('on')", timeout=5000)
        check("switching loads the model (dot on)", True)
        gens = [e for e in log_entries() if e.get("path") == "/api/generate"]
        auto = page.evaluate(f"() => numCtx({json.dumps(QWEN)})")
        check("old 16K default became Automatic", page.evaluate("() => settings.ctx") == 0)
        # 24 GB card, 16.6 GB model, ~140 KB per token -> about 36K-44K, in steps of 4K
        check("automatic size fits the graphics card", 32768 <= auto <= 49152 and auto % 4096 == 0, str(auto))
        kv = page.evaluate("""() => [
          kvBytesPerToken({"a.block_count": 4, "a.attention.head_count": 8, "a.attention.head_count_kv": 2, "a.attention.key_length": 128}),
          kvBytesPerToken({"a.block_count": 4, "a.attention.head_count_kv": 2, "a.attention.key_length": 128, "a.full_attention_interval": 4}),
          kvBytesPerToken({"a.block_count": 4, "a.attention.head_count_kv": 2, "a.attention.key_length": 128,
                           "a.attention.sliding_window_pattern": [true, true, true, false]}),
          kvBytesPerToken({"a.block_count": 6, "a.attention.head_count_kv": 2, "a.attention.key_length": 128, "a.attention.sliding_window_pattern": 6}),
          kvBytesPerToken({"a.block_count": 4, "a.attention.head_count": 8, "a.embedding_length": 1024}),
          kvBytesPerToken({})]""")
        # 4 layers x 2 heads x (128+128) x 1.07 = 2191; only 1 of 4 layers full = 548; no key_length or kv heads: 1024/8 = 128 per head, all 8 heads cache = 8765
        check("memory per token: all layers, linear-attention and sliding-window models", kv == [2191, 548, 548, 548, 8765, 0], str(kv))
        check("preload sends the automatic num_ctx", any(e["body"].get("model") == QWEN and (e["body"].get("options") or {}).get("num_ctx") == auto for e in gens), str(gens)[:300])
        check("think toggle visible for thinking model", page.is_visible("#thinkBtn"))

        # Send a message
        page.fill("#input", "Hello there")
        page.keyboard.press("Enter")
        page.wait_for_selector(".msg.ai .content table", timeout=10000)
        page.wait_for_selector(".turnbar", timeout=10000)
        check("answer renders a table", page.locator(".msg.ai .content table").count() == 1)
        check("code block has keyword in bold class", page.locator(".code .hk").count() > 0)
        check("thinking shown", page.locator("details.think").count() == 1)
        meta = page.inner_text(".msg.ai .meta")
        check("message shows model and speed", "Huihui-Qwen3.8" in meta and "tokens/s" in meta, meta)
        check("message shows time to the first word", "first word after" in meta, meta)
        check("memory is fixed per conversation (cache-friendly)", page.evaluate("() => typeof current.memory === 'string'"))
        chats = [e for e in log_entries() if e.get("path") == "/api/chat" and e["body"].get("stream", True)]
        last = chats[-1]["body"]
        check("chat uses same num_ctx as preload", last["options"]["num_ctx"] == auto)
        check("chat sends think=true", last.get("think") is True)
        check("system prompt asks for Dutch (from the settings)", "Always reply in Dutch" in last["messages"][0]["content"])
        page.wait_for_function("() => document.querySelector('#chatList .chat.active div').textContent === 'Test title'", timeout=5000)
        check("automatic title", True)
        check("memory meter uses the model's real token count", "(counted by the model)" in page.get_attribute("#meter", "title"),
              page.get_attribute("#meter", "title"))
        page.screenshot(path=f"{SHOTS}/03_answer.png")

        # Regenerate and versions
        page.click(".turnbar [data-a=again]")
        page.wait_for_selector(".turnbar span", timeout=10000)
        check("regenerate makes version 2 / 2", page.inner_text(".turnbar span") == "2 / 2")
        page.click(".turnbar [data-a=prev]")
        check("switch back to version 1 / 2", page.inner_text(".turnbar span") == "1 / 2")
        # Regenerate with another model
        page.click(".turnbar [data-a=with]")
        page.click("#popup .item:has-text('gemma4:12b')")
        page.wait_for_selector(".turnbar span:text('3 / 3')", timeout=10000)
        check("regenerate with another model", "[gemma4:12b]" in page.inner_text(".msg.ai .content"))
        check("model switched in header", page.inner_text("#modelBtn .name") == "gemma4:12b")
        unloads = [e for e in log_entries() if e.get("path") == "/api/generate" and e["body"].get("keep_alive") == 0]
        check("previous model unloaded on switch", any(e["body"]["model"] == QWEN for e in unloads))
        check("think toggle hidden for non-thinking model", not page.is_visible("#thinkBtn"))
        page.wait_for_function("() => !document.querySelector('#modelBtn .dot').classList.contains('loading')", timeout=5000)
        check("half-filled dot for a model partly on the processor", "partial" in page.get_attribute("#modelBtn .dot", "class"),
              page.get_attribute("#modelBtn .dot", "class") + " | " + page.evaluate("() => JSON.stringify(loaded) + ' model=' + settings.model"))
        page.screenshot(path=f"{SHOTS}/04_versions.png")

        # Edit the first message
        page.hover(".msg.user")
        page.click(".msg.user [data-a=edit]")
        check("edit bar shown", page.is_visible("#editBar"))
        page.fill("#input", "Hello edited")
        page.keyboard.press("Enter")
        page.wait_for_selector(".turnbar", timeout=10000)
        users = page.locator(".msg.user .bubble").all_inner_texts()
        check("edit replaces the conversation from there", users == ["Hello edited"], str(users))

        # Folder + tools. The first folder list is answered slowly on purpose: typing while it loads
        # must not be overwritten by it (this happened on GitHub's slower test computers).
        page.evaluate("""() => {
          const real = window.fetch; let first = true;
          window.fetch = (url, opts) => {
            if(first && String(url).includes("/app/browse")){
              first = false; window.__slowBrowse = true;
              return new Promise(r => setTimeout(r, 1000)).then(() => real(url, opts));
            }
            return real(url, opts);
          };
        }""")
        page.click("#folderBtn")
        page.fill("#folderPath", "/does/not/exist")
        page.wait_for_timeout(1500)          # the slow first list arrives while the typed path is in the field
        page.click("#folderPick")
        page.wait_for_function("() => document.querySelector('#toast').textContent.includes('does not exist')", timeout=5000)
        check("a folder that does not exist is not chosen", page.is_visible("#folderDialog") and page.inner_text("#folderBtn") == "Folder")
        check("the slow folder list really was slow (test works)", page.evaluate("() => window.__slowBrowse === true"))
        page.fill("#folderPath", WORK)
        page.click("#folderPick")          # immediately, without pressing Go and without waiting
        page.wait_for_selector("#folderDialog", state="hidden", timeout=5000)
        check("folder chip shows folder", page.inner_text("#folderBtn") == "Folder: " + os.path.basename(WORK), page.inner_text("#folderBtn") + " | path field: " + page.input_value("#folderPath"))
        page.fill("#input", "please list files")
        page.keyboard.press("Enter")
        page.wait_for_selector(".step", timeout=10000)
        page.wait_for_selector(".turnbar", timeout=10000)
        check("list_files ran without asking", "Looks at the folder" in page.inner_text(".step summary") and page.locator(".ask").count() == 0)

        page.fill("#input", "write file please")
        page.keyboard.press("Enter")
        page.wait_for_selector(".ask", timeout=10000)
        check("write asks permission in Ask-first mode", "May I write this file?" in page.inner_text(".ask"))
        page.screenshot(path=f"{SHOTS}/05_permission.png")
        page.click(".ask [data-a=yes]")
        page.wait_for_selector(".turnbar", timeout=10000)
        check("file written after Allow", open(os.path.join(WORK, "hello.txt")).read() == "hello from the model\n")

        page.fill("#input", "edit file please")
        page.keyboard.press("Enter")
        page.wait_for_selector(".ask .del", timeout=10000)
        check("edit permission shows a diff", "goodbye" in page.inner_text(".ask"))
        page.click(".ask [data-a=no]")
        page.wait_for_selector(".turnbar", timeout=10000)
        check("Deny leaves file unchanged", open(os.path.join(WORK, "hello.txt")).read() == "hello from the model\n")

        # Fully free mode: no question even for rm
        page.click("#modeBtn")
        page.click("#popup .item:has-text('Fully free')")
        check("Fully free first asks for confirmation", page.is_visible("#freeDialog") and page.inner_text("#modeBtn") != "Fully free")
        page.screenshot(path=f"{SHOTS}/05b_fully_free.png")
        page.click("#freeYes")
        check("mode chip shows Fully free", page.inner_text("#modeBtn") == "Fully free")
        page.fill("#input", "delete it now")
        page.keyboard.press("Enter")
        page.wait_for_selector(".turnbar", timeout=10000)
        check("free mode runs rm without asking", not os.path.exists(os.path.join(WORK, "hello.txt")))

        # Stop a running command with Esc
        page.fill("#input", "run slow command")
        page.keyboard.press("Enter")
        page.wait_for_function("() => document.querySelector('#status').textContent.startsWith('Runs')", timeout=10000)
        t0 = time.time()
        page.keyboard.press("Escape")
        page.wait_for_selector(".turnbar", timeout=10000)
        check("Esc stops a running command quickly", time.time() - t0 < 3 and page.inner_text("#status") == "Stopped", page.inner_text("#status"))
        page.screenshot(path=f"{SHOTS}/06_tools.png")

        # Stop while streaming text
        page.click("#modeBtn"); page.click("#popup .item:has-text('Ask first')")
        page.fill("#input", "slow answer please")
        page.keyboard.press("Enter")
        page.wait_for_function("() => document.querySelectorAll('.msg.ai .content').length && document.querySelector('#status').textContent === 'Writing…'", timeout=10000)
        page.click("#send")
        page.wait_for_selector(".turnbar", timeout=5000)
        check("stop button stops streaming", page.inner_text("#status") == "Stopped")

        # A file too long for one step: Ollama reports a cut-off action; the app recovers and the model writes in parts
        page.click("#modeBtn"); page.click("#popup .item:has-text('Fully free')")
        if page.is_visible("#freeDialog"): page.click("#freeYes")
        errors_before = page.locator(".msg .error").count()
        page.fill("#input", "write a big file please")
        page.keyboard.press("Enter")
        page.wait_for_selector("text=Done in two parts.", timeout=15000)
        check("cut-off action is recovered instead of an error", page.locator(".msg .error").count() == errors_before
              and "cut off" in page.inner_text("#column"), page.inner_text("#column")[-400:])
        check("the file is written in two parts (append)", open(os.path.join(WORK, "big.py")).read() == "part one\npart two\n")
        check("the append step is labelled 'Adds to'", "Adds to big.py" in page.inner_text("#column"))
        page.click("#modeBtn"); page.click("#popup .item:has-text('Ask first')")

        # Ask first: a command shows that it runs in the sandbox
        page.fill("#input", "delete it again")
        page.keyboard.press("Enter")
        page.wait_for_selector(".ask", timeout=10000)
        check("command permission says it runs in the sandbox, without internet",
              "Runs in the sandbox" in page.inner_text(".ask") and "without internet" in page.inner_text(".ask"), page.inner_text(".ask"))
        page.click(".ask [data-a=no]")
        page.wait_for_selector(".turnbar", timeout=10000)

        # Autonomous: after web content, a write needs your OK (protection against hidden instructions)
        page.click("#newChat")
        page.click("#modeBtn"); page.click("#popup .item:has-text('Autonomous')")
        page.fill("#input", "write file please")
        page.keyboard.press("Enter")
        page.wait_for_selector(".turnbar", timeout=10000)
        check("autonomous writes without asking before any web content", page.locator(".ask").count() == 0)
        page.fill("#input", "read the web please")
        page.keyboard.press("Enter")
        page.wait_for_selector(".step >> text=127.0.0.1", timeout=10000)
        page.wait_for_selector(".turnbar", timeout=10000)
        page.fill("#input", "write file please")
        page.keyboard.press("Enter")
        page.wait_for_selector(".ask", timeout=10000)
        check("after web content autonomous asks first, with a warning", "web pages" in page.inner_text(".ask"), page.inner_text(".ask"))
        page.click(".ask [data-a=no]")
        page.wait_for_selector(".ask", state="hidden", timeout=5000)
        page.click("#modeBtn"); page.click("#popup .item:has-text('Ask first')")

        # Sources under an answer (the fake Ollama also plays a SearXNG search engine)
        page.click("#newChat")
        page.evaluate(f"() => {{ settings.searxng = 'http://127.0.0.1:{MOCK}'; settings.internet = true; saveSettings(); drawChips(); }}")
        page.fill("#input", "search the web please")
        page.keyboard.press("Enter")
        page.wait_for_selector("text=Debian 13 is trixie", timeout=10000)
        page.wait_for_selector(".turnbar", timeout=10000)
        src = page.locator(".msg.ai .sources a")
        check("sources are shown under the answer (only the linked result)", src.count() == 1 and "debian.org" in src.first.inner_text(),
              page.inner_text(".msg.ai .sources") if page.locator(".msg.ai .sources").count() else "none")
        check("source links open safely in a new tab", src.first.get_attribute("rel") == "noopener noreferrer" and src.first.get_attribute("target") == "_blank")
        page.screenshot(path=f"{SHOTS}/06b_sources.png")

        # Continue: an answer that ran out of room offers one click to go on
        page.fill("#input", "long answer please")
        page.keyboard.press("Enter")
        page.wait_for_selector(".turnbar [data-a=continue]", timeout=10000)
        check("Continue appears after a cut-off answer", True)
        page.click(".turnbar [data-a=continue]")
        page.wait_for_selector(".msg.user >> text=Continue where you stopped.", timeout=10000)
        page.wait_for_selector(".turnbar", timeout=10000)
        check("Continue sends a follow-up and the button goes away", page.locator(".turnbar [data-a=continue]").count() == 0)

        # Offline mode: enforced by the server
        page.click("#settingsBtn")
        page.wait_for_selector("#settingsDialog[open]")
        check("settings show the everyday options; the rest is folded",
              page.is_visible("#optLang") and page.is_visible("#optInstructions") and not page.is_visible("#optOffline")
              and not page.is_visible("#deleteChatsBtn") and page.evaluate("() => [...document.querySelectorAll('details.section')].every(d => !d.open)"))
        page.screenshot(path=f"{SHOTS}/07b_settings_folded.png")
        page.evaluate("() => document.querySelectorAll('#settingsDialog details.section').forEach(d => d.open = true)")
        page.check("#optOffline")
        page.wait_for_timeout(500)
        saved = json.load(open(os.path.join(STATE, "openkatzeai", "settings.json")))
        check("offline mode is saved on disk at once", saved.get("offline") is True)
        page.keyboard.press("Escape")
        check("Offline chip shown and Web hidden", page.is_visible("#offlineBtn") and not page.is_visible("#webBtn"))
        code, body = raw("api/pull", {"X-Token": secret, "Content-Type": "application/json"}, b'{"model": "x"}')
        check("the server refuses model downloads while offline", code == 403 and "offline mode" in body, body[:120])
        check("no web tools are offered to the model while offline", page.evaluate("() => !toolList().some(t => t.function.name === 'web_search')"))
        page.click("#offlineBtn")
        page.wait_for_timeout(500)
        check("one click on the chip switches offline mode off",
              json.load(open(os.path.join(STATE, "openkatzeai", "settings.json"))).get("offline") is False and page.is_visible("#webBtn"))

        # The same settings in another browser (read from disk)
        ctx2 = browser.new_context()
        p2 = ctx2.new_page()
        p2.goto(LAUNCH)
        p2.wait_for_selector("#chatList .chat", timeout=10000)
        same = p2.evaluate("() => [settings.lang, settings.searxng]")
        check("another browser gets the same settings from disk", same == ["Dutch", f"http://127.0.0.1:{MOCK}"], str(same))
        ctx2.close()

        # No-tools model fallback
        page.click("#modelBtn"); page.click("#popup .item:has-text('tiny:1b')")
        page.fill("#input", "hi tiny")
        page.keyboard.press("Enter")
        page.wait_for_selector(".turnbar", timeout=10000)
        check("model without tools still answers", "[tiny:1b]" in page.locator(".msg.ai .content").last.inner_text())

        # Documents as attachments: Word and PDF are converted to text on this computer
        page.set_input_files("#fileInput", files=[
            {"name": "report.docx", "mimeType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "buffer": DOCX},
            {"name": "paper.pdf", "mimeType": "application/pdf", "buffer": make_pdf(["Results on page one", "Conclusion on page two"])},
        ])
        page.wait_for_function("() => document.querySelectorAll('#pending .attachment').length === 2", timeout=10000)
        check("Word and PDF files can be attached", True)
        page.fill("#input", "summarise these documents")
        page.keyboard.press("Enter")
        page.wait_for_selector(".turnbar", timeout=10000)
        sent = [e for e in log_entries() if e.get("path") == "/api/chat" and e["body"].get("stream", True)][-1]["body"]["messages"]
        user = [m for m in sent if m["role"] == "user"][-1]["content"]
        check("the document text reaches the model", "| Qwen | 27B |" in user and "--- Page 2 ---" in user and "Conclusion on page two" in user,
              user[-300:])

        # Persistence after reload + search
        cid = page.evaluate("() => current.id")
        page.reload()
        page.wait_for_selector("#chatList .chat")
        n_before = page.locator("#chatList .chat").count()
        page.click("#chatList .chat:has-text('Test title')")
        page.wait_for_selector(".msg.user")
        check("conversation reopens after reload", page.evaluate("() => current.id") == cid and page.locator(".msg").count() > 5)
        check("reopening restores its model", page.inner_text("#modelBtn .name") == "tiny:1b")
        page.fill("#searchChats", "antwoord")
        page.wait_for_function("() => document.querySelector('#chatList .group') && document.querySelector('#chatList .group').textContent === 'Results'")
        check("search finds text inside messages", page.locator("#chatList .chat").count() == 1 and "Oude chat" in page.inner_text("#chatList"))
        page.fill("#searchChats", "")
        page.wait_for_timeout(300)

        # Row menu: pin, rename, export
        row = page.locator("#chatList .chat:has-text('Oude chat')")
        row.hover(); row.locator("button").click()
        page.click("#popup .item:has-text('Pin to the top')")
        page.wait_for_function("() => document.querySelector('#chatList .group').textContent === 'Pinned'")
        check("pin puts conversation on top", page.inner_text("#chatList .chat >> nth=0").startswith("Oude chat"))
        row = page.locator("#chatList .chat:has-text('Oude chat')")
        row.hover(); row.locator("button").click()
        with page.expect_download() as dl:
            page.click("#popup .item:has-text('Export')")
        path = dl.value.path()
        md = open(path).read()
        check("export produces Markdown", md.startswith("# Oude chat") and "## You" in md, md[:80])
        page.once("dialog", lambda d: d.accept("Renamed chat"))
        row = page.locator("#chatList .chat:has-text('Oude chat')")
        row.hover(); row.locator("button").click()
        page.click("#popup .item:has-text('Rename')")
        page.wait_for_selector("#chatList .chat:has-text('Renamed chat')")
        check("rename works", True)
        page.screenshot(path=f"{SHOTS}/07_sidebar.png")

        # Settings: catalog + download
        open_settings(page)
        page.wait_for_selector("#catalog .item")
        check("catalog lists recommended models", page.locator("#catalog .item").count() == 7)
        check("installed default shows Installed", "Installed" in page.inner_text("#catalog .item >> nth=0"))
        page.fill("#pullName", "https://huggingface.co/someone/Small-GGUF")
        page.click("#pullBtn")
        page.wait_for_function("() => document.querySelector('#pullText').textContent.startsWith('Done!')", timeout=10000)
        ml = page.inner_text("#modelList")
        check("download via Hugging Face link", "Small" in ml, ml.replace("\n", " | ")[:400] + " || " + page.inner_text("#pullText"))
        # Backup and restore
        with page.expect_download() as dl:
            page.click("#backupBtn")
        backup_path = dl.value.path()
        backup = json.load(open(backup_path))
        check("backup contains conversations, memory and settings",
              backup.get("app") == "OpenKatzeAI" and len(backup["conversations"]) >= 2 and "settings" in backup and "memory" in backup)
        page.keyboard.press("Escape")
        page.once("dialog", lambda d: d.accept())
        row = page.locator("#chatList .chat:has-text('Renamed chat')")
        row.hover(); row.locator("button").click()
        page.click("#popup .item:has-text('Delete')")
        page.wait_for_function("() => ![...document.querySelectorAll('#chatList .chat')].some(c => c.textContent.includes('Renamed chat'))")
        open_settings(page)
        page.once("dialog", lambda d: d.dismiss())          # do not restore settings
        page.set_input_files("#restoreFile", backup_path)
        page.wait_for_function("() => document.querySelector('#backupStatus').textContent.startsWith('Restored')", timeout=10000)
        check("restore brings a deleted conversation back", "1 added" in page.inner_text("#backupStatus"), page.inner_text("#backupStatus"))
        page.keyboard.press("Escape")
        page.wait_for_selector("#chatList .chat:has-text('Renamed chat')", timeout=5000)
        open_settings(page)
        page.fill("#optInstructions", "Always call me Katze.")
        page.wait_for_timeout(600)
        page.screenshot(path=f"{SHOTS}/08_settings.png", full_page=True)
        page.keyboard.press("Escape")
        page.click("#newChat")
        page.fill("#input", "hi")
        page.keyboard.press("Enter")
        page.wait_for_selector(".turnbar", timeout=10000)
        chats = [e for e in log_entries() if e.get("path") == "/api/chat" and e["body"].get("stream", True)]
        check("own instructions reach the model", "Always call me Katze." in chats[-1]["body"]["messages"][0]["content"])

        # Dark mode + mobile screenshots
        page.emulate_media(color_scheme="dark")
        page.click("#chatList .chat:has-text('Test title')")
        page.wait_for_timeout(400)
        page.screenshot(path=f"{SHOTS}/09_dark.png")
        m = ctx.new_page(); m.set_viewport_size({"width": 390, "height": 800})
        m.goto(URL); m.wait_for_timeout(800)
        m.screenshot(path=f"{SHOTS}/10_mobile.png")

        errors[:] = [e for e in errors if not e.startswith("Failed to load resource")] if all(not e.startswith("HTTP") for e in errors) else errors
        check("no JavaScript errors in the console", not errors, "; ".join(errors)[:400])

        # Settings > Backup: automatic backups can be made and restored
        open_settings(page)
        check("settings show the version", version in page.inner_text("#appVersion"))
        bdir = os.path.join(STATE, "openkatzeai", "backups")
        before = len(os.listdir(bdir)) if os.path.isdir(bdir) else 0      # one may already exist (made at start)
        page.click("#autoBackupNow")
        page.wait_for_function("() => document.querySelector('#autoBackupStatus').textContent.includes('Saved')", timeout=8000)
        page.wait_for_function(f"() => document.querySelectorAll('#autoBackupList .bk').length === {before + 1}", timeout=5000)
        backups = os.listdir(bdir)
        check("an automatic backup is made and listed", len(backups) == before + 1 and page.locator("#autoBackupList .bk").count() == before + 1, str(backups))
        settings_copy = json.load(open(os.path.join(STATE, "openkatzeai", "settings.json")))
        check("the settings are copied to disk for the backups", settings_copy.get("lang") == "Dutch")
        page.once("dialog", lambda d: d.dismiss())          # "also restore the settings?" -> no
        page.click("#autoBackupList .bk button")
        page.wait_for_function("() => document.querySelector('#autoBackupStatus').textContent.includes('Restored from')", timeout=8000)
        check("an automatic backup can be restored", "unchanged" in page.inner_text("#autoBackupStatus"), page.inner_text("#autoBackupStatus"))

        # Settings > Network activity lists what left the computer
        page.click("#netShow")
        page.wait_for_selector("#netList:not([hidden])", timeout=5000)
        net = page.inner_text("#netList")
        check("network activity lists the model download", "Model download by Ollama" in net, net[:300])
        check("a blocked local address is not listed (nothing was sent)", "127.0.0.1:9" not in net)
        check("network log file is private", os.stat(os.path.join(STATE, "openkatzeai", "network.log")).st_mode & 0o077 == 0)
        page.click("#netClear")
        page.wait_for_function("() => document.querySelector('#netStatus').textContent.includes('Cleared')", timeout=5000)
        check("network list can be cleared", not os.path.exists(os.path.join(STATE, "openkatzeai", "network.log")))
        page.keyboard.press("Escape")

        # Experiments: only after "I understand", with a red label and a kill switch
        open_settings(page)
        check("experiments are all off at first", page.locator("#expList .exprow.on").count() == 0 and not page.is_visible("#expChip"))
        page.click("#expList .exprow:has-text('writes its own tools') button")
        page.wait_for_selector("#riskDialog[open]")
        check("switching on needs the 'I understand' tick", page.is_disabled("#riskYes") and "What can go wrong" in page.inner_text("#riskDialog"))
        page.screenshot(path=f"{SHOTS}/08_risk_dialog.png")
        page.check("#riskOk")
        page.click("#riskYes")
        page.wait_for_selector("#expChip:not([hidden])", timeout=5000)
        check("a red label shows while an experiment is on", "1 on" in page.inner_text("#expChip"))
        check("its actions are offered to the model", page.evaluate("() => toolList().some(t => t.function.name === 'create_tool')"))
        for name in ("Background agents", "Root mode"):
            page.click(f"#expList .exprow:has-text('{name}') button")
            page.check("#riskOk"); page.click("#riskYes")
            page.wait_for_function(f"() => document.querySelector('#expChip').textContent.includes('on') && [...document.querySelectorAll('#expList .exprow.on')].some(r => r.textContent.includes('{name}'))", timeout=5000)
        check("root mode asks for the password to unlock", page.is_visible("#rootPw"))
        page.screenshot(path=f"{SHOTS}/09_experiments_on.png")
        log = json.loads(raw("app/experiments/log", {"X-Token": secret})[1])["entries"]
        check("switching on is logged", sum("Switched ON" in e["what"] for e in log) == 3, str(log)[:200])
        code, body = raw("app/settings", {"X-Token": secret, "Content-Type": "application/json"}, b'{"experiments": {"browser": true}}')
        check("the settings route cannot switch experiments on (only after 'I understand')",
              not json.load(open(os.path.join(STATE, "openkatzeai", "settings.json")))["experiments"].get("browser"))
        page.keyboard.press("Escape")

        # A background agent, started from the chat
        page.click("#modelBtn"); page.click("#popup .item:has-text('Huihui-Qwen3.8')")
        page.click("#newChat")
        page.click("#agentBtn")
        page.fill("#input", "agent test: write agent.txt please")
        page.keyboard.press("Enter")
        page.wait_for_selector("#agentDialog[open]")
        page.fill("#agentTime", "5"); page.select_option("#agentUnit", "1")
        page.click("#agentStart")
        page.wait_for_selector("text=Done: agent.txt is written.", timeout=20000)
        check("the background agent reaches its goal and its work shows as a conversation",
              open(os.path.join(WORK, "agent.txt")).read() == "made by the agent\n" and page.evaluate("() => current.agent === true"))
        check("the agent conversation is in the list", "Agent: agent test" in page.inner_text("#chatList"))

        # Kill switch
        page.click("#expChip")
        page.click("#popup .item:has-text('Switch all off')")
        page.wait_for_selector("#expChip", state="hidden", timeout=5000)
        check("'Switch all off' switches everything off", not any(json.loads(raw("app/experiments", {"X-Token": secret})[1])["experiments"].values())
              and page.evaluate("() => !toolList().some(t => t.function.name === 'create_tool')"))

        # Delete all conversations at once
        open_settings(page)
        n_before = page.evaluate("() => chatIndex.length")
        page.click("#deleteChatsBtn")
        check("first click only asks to confirm, with the number", f"delete {n_before} conversation" in page.inner_text("#deleteChatsBtn"))
        page.click("#deleteChatsBtn")
        page.wait_for_function("() => document.querySelector('#deleteChatsStatus').textContent.startsWith('Deleted')", timeout=8000)
        left = [n for n in os.listdir(os.path.join(APP, "conversations")) if n.endswith((".json", ".bak"))]
        check("all conversations and their previous versions are deleted", n_before > 0 and left == [] and page.evaluate("() => chatIndex.length") == 0, str(left))
        check("the model is taken out of the graphics card too",
              any(e.get("path") == "/api/generate" and e["body"].get("keep_alive") == 0 for e in log_entries()[-20:]))
        page.keyboard.press("Escape")
        page.wait_for_timeout(1500)
        check("a deleted conversation does not come back (no late save)", [n for n in os.listdir(os.path.join(APP, "conversations")) if n.endswith(".json")] == [])

        # Delete all my data
        page.fill("#input", "Hello there")
        page.keyboard.press("Enter")
        page.wait_for_selector(".turnbar", timeout=10000)
        open_settings(page)
        page.click("#wipeBtn")
        check("delete everything needs 'delete' typed", page.is_disabled("#wipeYes"))
        page.fill("#wipeConfirm", "delete")
        page.click("#wipeYes")
        page.wait_for_function("() => !document.querySelector('#wipeDialog[open]')", timeout=10000)
        page.wait_for_selector("#chatList", timeout=10000)
        page.wait_for_timeout(1000)
        st = os.path.join(STATE, "openkatzeai")
        check("all data is deleted", [n for n in os.listdir(os.path.join(APP, "conversations")) if n.endswith(".json")] == []
              and not os.path.exists(os.path.join(APP, "memory.md")) and not os.listdir(os.path.join(st, "backups"))
              and not os.path.exists(os.path.join(st, "network.log")))
        check("after deleting, the app starts fresh with default settings", page.evaluate("() => settings.lang") == "auto")
        check("models are kept unless asked", not any(e.get("path") == "/api/delete" for e in log_entries()))

        # "Stop OpenKatzeAI": two clicks, frees the graphics card, stops the server
        m.close()
        page.set_viewport_size({"width": 1280, "height": 860})
        page.evaluate("() => warmUp && warmUp()") if page.evaluate("() => typeof warmUp === 'function'") else None
        page.wait_for_timeout(800)
        before = len(log_entries())
        page.click("#quitBtn")
        page.wait_for_timeout(300)
        check("first click on Stop only asks to confirm", srv.poll() is None and "again" in page.inner_text("#quitBtn"))
        page.click("#quitBtn")
        page.wait_for_selector("text=OpenKatzeAI has stopped", timeout=8000)
        for _ in range(50):
            if srv.poll() is not None: break
            time.sleep(0.1)
        check("second click stops the server process", srv.poll() is not None)
        unloads = [e for e in log_entries()[before:] if e["path"] == "/api/generate" and e["body"].get("keep_alive") == 0]
        check("stopping unloads the model from the graphics card", len(unloads) >= 1, str(unloads))
        browser.close()
finally:
    srv.terminate(); mock.terminate()
    out = srv.stdout.read().decode() if srv.stdout else ""

failed = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
if failed:
    print("FAILED:", failed)
    sys.exit(1)
