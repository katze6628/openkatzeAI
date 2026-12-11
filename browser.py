"""OpenKatzeAI experiment: the model uses a real browser, with your own sign-ins.

Chromium (free software, from Debian: sudo apt install chromium) runs with its own profile folder, separate
from your normal browser. You sign in there once to the sites the model may use. The model then reads pages,
clicks, types and fills in forms, the way you would.

How it talks to the browser: the Chrome DevTools Protocol over a private pipe (--remote-debugging-pipe, file
descriptors 3 and 4), not over a network port, so no other program or user on this computer can take over the
browser. Since Chrome 136 this only works with a profile folder of its own (--user-data-dir), which is what is
used here. Python standard library only.
"""
import fcntl
import itertools
import json
import os
import shutil
import subprocess
import threading
import time


class BrowserError(Exception):
    """A readable problem, reported to the model."""


CANDIDATES = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable")

# Reads the page like a visitor sees it: its visible text, and every link, button and field, numbered, so the
# model can say "click 3" or "type in 5". The numbers are stored on the elements (data-okai).
SNAPSHOT_JS = r"""(() => {
  const visible = e => {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && parseFloat(s.opacity) > 0;
  };
  document.querySelectorAll("[data-okai]").forEach(e => e.removeAttribute("data-okai"));
  const sel = 'a[href],button,input:not([type=hidden]),textarea,select,summary,[role=button],[role=link],[role=tab],' +
              '[role=menuitem],[role=checkbox],[role=option],[contenteditable=""],[contenteditable=true]';
  const items = []; let n = 0, more = false;
  for (const e of document.querySelectorAll(sel)) {
    if (!visible(e)) continue;
    if (n >= 150) { more = true; break; }
    e.setAttribute("data-okai", ++n);
    const tag = e.tagName.toLowerCase(), type = (e.getAttribute("type") || "").toLowerCase();
    const label = (e.getAttribute("aria-label") || (e.labels && e.labels[0] && e.labels[0].innerText) || e.innerText ||
                   (type !== "password" ? e.value : "") || e.placeholder || e.title || e.alt || e.name || "")
                  .trim().replace(/\s+/g, " ").slice(0, 80);
    let kind = tag === "a" ? "link" : tag === "select" ? "dropdown" : tag === "textarea" ? "text field"
             : tag === "input" ? (["checkbox", "radio", "submit", "button", "file"].includes(type) ? type : (type === "password" ? "password field" : "text field"))
             : tag === "summary" ? "expander" : (e.getAttribute("role") || (e.isContentEditable ? "text field" : "button"));
    let extra = "";
    if (kind === "text field" && e.value) extra = ` (contains "${String(e.value).slice(0, 40)}")`;
    if (kind === "password field") extra = e.value ? " (filled in)" : " (empty)";
    if (kind === "checkbox" || kind === "radio") extra = e.checked ? " (checked)" : " (not checked)";
    if (tag === "select") extra = " options: " + [...e.options].slice(0, 12).map(o => o.text.trim()).join(" | ");
    if (tag === "a") extra = " -> " + (e.getAttribute("href") || "").slice(0, 100);
    if (e.disabled) extra += " (disabled)";
    items.push(`[${n}] ${kind} "${label}"${extra}`);
  }
  const text = (document.body ? document.body.innerText : "").replace(/\n{3,}/g, "\n\n");
  return {title: document.title, url: location.href, text: text.slice(0, 12000), cut: text.length > 12000, items, more};
})()"""

KEYS = {"Enter": 13, "Tab": 9, "Escape": 27, "Backspace": 8, "Delete": 46, "ArrowDown": 40, "ArrowUp": 38,
        "ArrowLeft": 37, "ArrowRight": 39, "PageDown": 34, "PageUp": 33, "Home": 36, "End": 35, "Space": 32}


def find_browser():
    """The browser program: OPENKATZEAI_BROWSER, or Chromium / Chrome on the PATH."""
    if os.environ.get("OPENKATZEAI_BROWSER"):
        return os.environ["OPENKATZEAI_BROWSER"]
    for name in CANDIDATES:
        path = shutil.which(name)
        if path:
            return path
    return None


class Browser:
    """One browser with one profile, controlled over the DevTools pipe. Thread-safe for one caller at a time."""

    def __init__(self, profile, log=None):
        self.profile = profile
        self.log = log or (lambda what, to: None)
        self.proc = None
        self.wfd = self.rfd = None
        self.ids = itertools.count(1)
        self.waiting = {}            # id -> [threading.Event, response]
        self.targets_created = []    # new tabs, from Target.targetCreated
        self.session = None          # the tab we work in
        self.target = None
        self.lock = threading.RLock()
        self.write_lock = threading.Lock()

    # ---- process and pipe -------------------------------------------------
    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def start(self, headless=None):
        with self.lock:
            if self.running():
                return
            program = find_browser()
            if not program:
                raise BrowserError("No Chromium found. Install it with:  sudo apt install chromium")
            if headless is None:
                headless = os.environ.get("OPENKATZEAI_BROWSER_HEADLESS") == "1"
            os.makedirs(self.profile, mode=0o700, exist_ok=True)
            os.chmod(self.profile, 0o700)
            to_browser_r, to_browser_w = os.pipe()        # we write commands, the browser reads them on fd 3
            from_browser_r, from_browser_w = os.pipe()    # the browser writes answers on fd 4, we read them
            # Give the browser's ends numbers of 10 or more, so moving them to 3 and 4 never overwrites one of them.
            moved = [fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, 10) for fd in (to_browser_r, from_browser_w)]
            os.close(to_browser_r)
            os.close(from_browser_w)
            to_browser_r, from_browser_w = moved
            args = [program, f"--user-data-dir={self.profile}", "--remote-debugging-pipe", "--no-first-run",
                    "--no-default-browser-check",
                    # Privacy: no background connections of the browser itself (component and safe-browsing updates,
                    # field trials, sync, crash reports, optimisation hints, media router, default apps). Only the
                    # sites the model (or you) open are contacted.
                    "--disable-background-networking", "--disable-component-update", "--disable-sync",
                    "--disable-default-apps", "--disable-breakpad", "--disable-domain-reliability", "--no-pings",
                    "--metrics-recording-only", "--no-service-autorun",
                    "--disable-client-side-phishing-detection", "--disable-component-extensions-with-background-pages",
                    "--disable-search-engine-choice-screen",
                    "--disable-features=Translate,OptimizationHints,OptimizationGuideModelDownloading,MediaRouter,"
                    "DialMediaRouteProvider,AutofillServerCommunication,CertificateTransparencyComponentUpdater,"
                    "InterestFeedContentSuggestions,CalculateNativeWinOcclusion",
                    "about:blank"]
            if headless:
                args.insert(1, "--password-store=basic")  # tests: no desktop keyring (your own use keeps the keyring)
            if headless:
                args.insert(1, "--headless=new")
            if os.geteuid() == 0:                          # Chromium refuses to run as root with its own sandbox
                args.insert(1, "--no-sandbox")
            # The child gets the two pipe ends as fd 3 and 4 (what --remote-debugging-pipe expects).
            shell = (f'exec 3<&{to_browser_r} 4>&{from_browser_w} {to_browser_r}<&- {from_browser_w}>&-; '
                     'exec "$0" "$@"')
            try:
                self.proc = subprocess.Popen(["bash", "-c", shell, *args], pass_fds=(to_browser_r, from_browser_w),
                                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                             stderr=subprocess.DEVNULL, start_new_session=True)
            finally:
                os.close(to_browser_r)
                os.close(from_browser_w)
            self.wfd, self.rfd = to_browser_w, from_browser_r
            self.session = self.target = None
            threading.Thread(target=self._reader, daemon=True).start()
            self.call("Target.setDiscoverTargets", {"discover": True}, timeout=30)
            self.log("Browser (experiment) started", program)

    def stop(self):
        with self.lock:
            if not self.running():
                return
            try:
                self.call("Browser.close", timeout=5)
            except BrowserError:
                pass
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
            for fd in (self.wfd, self.rfd):
                try:
                    os.close(fd)
                except OSError:
                    pass
            self.proc = self.session = self.target = None

    def _reader(self):
        buf = b""
        fd = self.rfd
        while True:
            try:
                chunk = os.read(fd, 65536)
            except OSError:
                break
            if not chunk:
                break
            buf += chunk
            while b"\0" in buf:
                raw, buf = buf.split(b"\0", 1)
                try:
                    msg = json.loads(raw)
                except ValueError:
                    continue
                if "id" in msg and msg["id"] in self.waiting:
                    slot = self.waiting[msg["id"]]
                    slot[1] = msg
                    slot[0].set()
                elif msg.get("method") == "Target.targetCreated":
                    info = msg.get("params", {}).get("targetInfo", {})
                    if info.get("type") == "page":
                        self.targets_created.append(info.get("targetId"))
        for slot in list(self.waiting.values()):      # the browser was closed: wake everyone up
            slot[0].set()

    def call(self, method, params=None, session=None, timeout=30):
        if not self.running():
            raise BrowserError("The browser is not running.")
        i = next(self.ids)
        slot = [threading.Event(), None]
        self.waiting[i] = slot
        msg = {"id": i, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        try:
            with self.write_lock:
                os.write(self.wfd, json.dumps(msg).encode() + b"\0")
            if not slot[0].wait(timeout):
                raise BrowserError(f"The browser did not answer ({method}).")
        except OSError:
            raise BrowserError("The browser was closed.")
        finally:
            self.waiting.pop(i, None)
        answer = slot[1]
        if answer is None:
            raise BrowserError("The browser was closed.")
        if "error" in answer:
            raise BrowserError(f"{method}: {answer['error'].get('message', answer['error'])}")
        return answer.get("result", {})

    # ---- the tab we work in -----------------------------------------------
    def _attach(self, target_id):
        self.session = self.call("Target.attachToTarget", {"targetId": target_id, "flatten": True})["sessionId"]
        self.target = target_id
        self.call("Target.activateTarget", {"targetId": target_id})

    def page(self):
        """The session of the current tab; follows a tab that a click just opened."""
        self.start()
        while self.targets_created:
            new = self.targets_created.pop(0)
            if new != self.target and self.session:   # a link opened a new tab: continue there
                try:
                    self._attach(new)
                except BrowserError:
                    pass
        if not self.session:
            pages = [t for t in self.call("Target.getTargets")["targetInfos"] if t.get("type") == "page"]
            target = pages[0]["targetId"] if pages else self.call("Target.createTarget", {"url": "about:blank"})["targetId"]
            self.targets_created.clear()
            self._attach(target)
        return self.session

    def js(self, expression, timeout=30):
        r = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True},
                      session=self.page(), timeout=timeout)
        if r.get("exceptionDetails"):
            raise BrowserError("The page refused this: " + str(r["exceptionDetails"].get("text", ""))[:200])
        return r.get("result", {}).get("value")

    def settle(self, before_url=None, seconds=15):
        """Waits until the page has loaded (after a click or navigation)."""
        time.sleep(0.3)
        end = time.time() + seconds
        while time.time() < end:
            try:
                if self.targets_created:
                    self.page()
                if self.js("document.readyState", timeout=5) == "complete":
                    break
            except BrowserError:
                pass
            time.sleep(0.25)
        time.sleep(0.3)
        url = self.url()
        if before_url is not None and url != before_url:
            self.log("Browser (experiment) went to", url)

    def url(self):
        try:
            return self.js("location.href", timeout=5) or ""
        except BrowserError:
            return ""

    # ---- what the model can do ---------------------------------------------
    def snapshot(self):
        s = self.js(SNAPSHOT_JS)
        lines = [f"Page: {s['title']}", f"Address: {s['url']}", "", s["text"]]
        if s["cut"]:
            lines.append("[The rest of the page text was left out; scroll or open a more specific page.]")
        lines += ["", "Things you can use on this page (refer to them by number):"]
        lines += s["items"] or ["(none)"]
        if s["more"]:
            lines.append("[More elements below; scroll down to see them.]")
        return "\n".join(lines)

    def open(self, url):
        with self.lock:
            if not url.startswith(("http://", "https://", "about:")):
                url = "https://" + url
            self.page()
            self.log("Browser (experiment) opened", url)
            r = self.call("Page.navigate", {"url": url}, session=self.session)
            if r.get("errorText"):
                raise BrowserError(f"Could not open {url}: {r['errorText']}")
            self.settle()
            return self.snapshot()

    def _element(self, number):
        box = self.js(f"""(() => {{
            const e = document.querySelector('[data-okai="{int(number)}"]');
            if (!e) return null;
            e.scrollIntoView({{block: "center", inline: "center"}});
            const r = e.getBoundingClientRect();
            return {{x: r.left + r.width / 2, y: r.top + r.height / 2}};
        }})()""")
        if not box:
            raise BrowserError(f"There is no element [{number}] on this page (any more). Read the page again.")
        return box

    def click(self, number):
        with self.lock:
            before = self.url()
            box = self._element(number)
            for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
                self.call("Input.dispatchMouseEvent", {"type": kind, "x": box["x"], "y": box["y"], "button": "left",
                                                       "clickCount": 1}, session=self.session)
            self.settle(before)
            return self.snapshot()

    def type(self, number, text, submit=False):
        with self.lock:
            before = self.url()
            self._element(number)
            self.js(f"""(() => {{
                const e = document.querySelector('[data-okai="{int(number)}"]');
                e.focus();
                if ("value" in e) {{ e.value = ""; e.dispatchEvent(new Event("input", {{bubbles: true}})); }}
                else if (e.isContentEditable) e.textContent = "";
            }})()""")
            self.call("Input.insertText", {"text": str(text)}, session=self.session)
            if submit:
                self._key("Enter")
            self.settle(before if submit else None)
            return self.snapshot()

    def select(self, number, option):
        with self.lock:
            self._element(number)
            ok = self.js(f"""(() => {{
                const e = document.querySelector('[data-okai="{int(number)}"]');
                if (!e || e.tagName !== "SELECT") return "not a dropdown";
                const want = {json.dumps(str(option))}.trim().toLowerCase();
                const o = [...e.options].find(o => o.text.trim().toLowerCase() === want || o.value.toLowerCase() === want)
                       || [...e.options].find(o => o.text.trim().toLowerCase().includes(want));
                if (!o) return "no such option";
                e.value = o.value;
                e.dispatchEvent(new Event("input", {{bubbles: true}}));
                e.dispatchEvent(new Event("change", {{bubbles: true}}));
                return "ok";
            }})()""")
            if ok != "ok":
                raise BrowserError(f"[{number}]: {ok}.")
            self.settle()
            return self.snapshot()

    def _key(self, name):
        code = KEYS.get(name)
        if code is None:
            raise BrowserError(f"Unknown key {name}. Known keys: {', '.join(KEYS)}")
        key = " " if name == "Space" else name
        base = {"key": key, "code": name if name != "Space" else "Space", "windowsVirtualKeyCode": code, "nativeVirtualKeyCode": code}
        down = dict(base, type="keyDown")
        if name == "Enter":
            down["text"] = "\r"
        self.call("Input.dispatchKeyEvent", down, session=self.session)
        self.call("Input.dispatchKeyEvent", dict(base, type="keyUp"), session=self.session)

    def key(self, name):
        with self.lock:
            before = self.url()
            self.page()
            self._key(name)
            self.settle(before)
            return self.snapshot()

    def scroll(self, direction="down"):
        with self.lock:
            sign = -1 if str(direction).lower().startswith("up") else 1
            self.js(f"window.scrollBy(0, {sign} * window.innerHeight * 0.8)")
            time.sleep(0.3)
            return self.snapshot()

    def back(self):
        with self.lock:
            before = self.url()
            self.js("history.back()")
            self.settle(before)
            return self.snapshot()
