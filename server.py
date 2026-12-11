#!/usr/bin/env python3
"""
OpenKatzeAI - small local web server.

What it does:
- Serves the chat page from the 'web' folder.
- Forwards /api/... to Ollama (127.0.0.1:11434).
- /app/... lets the model work in a folder you assign:
  list, read, search, write and edit files, and run commands.
- Searches the web through privacy-friendly search engines
  (or your own SearXNG) and reads web pages.
- Stores conversations and the model's memory as plain files next to this
  script (conversations/ and memory.md). Nothing leaves your computer
  except web searches you allow.

Security (protects you against *other* programs and websites; it does not
limit what you yourself can do):
- Only reachable from this computer (127.0.0.1).
- Every request needs a secret token that only the page served by this
  server knows, so other websites open in your browser cannot use it.
- File actions cannot leave the assigned folder.
- fetch_url refuses addresses on your own computer or home network, so a
  malicious web page cannot send the model to your router or to Ollama.

Linux only. Uses only the Python standard library.
"""
import html
import http.client
import ipaddress
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

APP_DIR = os.path.dirname(os.path.abspath(__file__))
HOST = "127.0.0.1"
PORT = int(os.environ.get("OPENKATZEAI_PORT", os.environ.get("LOCALAI_PORT", "3210")))
OLLAMA_HOST = "127.0.0.1"
OLLAMA_PORT = int(os.environ.get("OLLAMA_PROXY_PORT", "11434"))
WEB_DIR = os.path.join(APP_DIR, "web")
TOKEN = secrets.token_urlsafe(32)
HOME = os.path.expanduser("~")

MAX_READ = 40_000          # characters per file read
MAX_OUTPUT = 20_000        # characters of command output
MAX_LISTING = 400          # entries per folder listing
COMMAND_TIMEOUT = 300      # seconds
MAX_PAGE = 15_000          # characters per fetched web page
MAX_MEMORY = 12_000        # characters in memory.md
MAX_HITS = 150             # lines returned by search_files


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------
class ToolError(Exception):
    """An error that is reported back to the model as a readable message."""


class Blocked(ToolError):
    """A search engine refused us (captcha, rate limit)."""


# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------
def workdir(folder):
    if not folder:
        raise ToolError("No folder has been assigned.")
    base = os.path.realpath(os.path.expanduser(folder))
    if not os.path.isdir(base):
        raise ToolError(f"The folder does not exist: {folder}")
    return base


def inside(base, path):
    """Resolves a path relative to the work folder and refuses anything outside it."""
    target = os.path.realpath(os.path.join(base, os.path.expanduser(path or ".")))
    if target != base and not target.startswith(base.rstrip(os.sep) + os.sep):
        raise ToolError("That path is outside the assigned folder. Use paths inside the folder.")
    return target


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def _umask():
    mask = os.umask(0)
    os.umask(mask)
    return mask


def safe_write(target, content):
    """Writes to a temporary file first and then moves it into place in one step,
    so a file is never left half-written. Existing permissions (such as executable) are kept."""
    fd, tmp = tempfile.mkstemp(prefix=".okai-", dir=os.path.dirname(target))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(content)
        if os.path.exists(target):
            shutil.copymode(target, tmp)
        else:
            os.chmod(tmp, 0o666 & ~_umask())
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def tool_list_files(base, args):
    target = inside(base, args.get("path", "."))
    if not os.path.isdir(target):
        raise ToolError(f"Not a folder: {args.get('path')}")
    items = []
    with os.scandir(target) as it:
        for e in sorted(it, key=lambda e: (not e.is_dir(follow_symlinks=False), e.name.lower())):
            if e.is_dir(follow_symlinks=False):
                items.append(e.name + "/")
            else:
                try:
                    items.append(f"{e.name}  ({human_size(e.stat().st_size)})")
                except OSError:
                    items.append(e.name)
    rel = os.path.relpath(target, base)
    head = f"Contents of {'the work folder' if rel == '.' else rel}:"
    if not items:
        return head + "\n(empty)"
    more = f"\n... and {len(items) - MAX_LISTING} more" if len(items) > MAX_LISTING else ""
    return head + "\n" + "\n".join(items[:MAX_LISTING]) + more


def tool_read_file(base, args):
    target = inside(base, args.get("path"))
    if not os.path.isfile(target):
        raise ToolError(f"File not found: {args.get('path')}")
    with open(target, "rb") as f:
        data = f.read(5_000_000)
    if b"\x00" in data[:8192]:
        return (f"{args.get('path')} is a binary file ({human_size(os.path.getsize(target))}) "
                "and cannot be read as text.")
    lines = data.decode("utf-8", errors="replace").splitlines()
    try:
        start = max(int(args.get("start_line") or 1), 1)
    except (TypeError, ValueError):
        start = 1
    part = "\n".join(lines[start - 1:])
    if len(part) > MAX_READ:
        cut = part[:MAX_READ]
        last = start + cut.count("\n")
        return (cut + f"\n\n[Cut off at line {last} of {len(lines)}. "
                f"Continue with start_line={last + 1}.]")
    return part if part else "(empty file)"


def tool_write_file(base, args):
    path = args.get("path")
    if not path:
        raise ToolError("No file name given.")
    target = inside(base, path)
    if os.path.isdir(target):
        raise ToolError(f"{path} is a folder, not a file.")
    content = args.get("content", "")
    if not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False, indent=2)
    existed = os.path.exists(target)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    safe_write(target, content)
    return f"{'Overwritten' if existed else 'Created'}: {path} ({len(content)} characters)"


def tool_edit_file(base, args):
    path = args.get("path")
    if not path:
        raise ToolError("No file name given.")
    target = inside(base, path)
    if not os.path.isfile(target):
        raise ToolError(f"File not found: {path}. Use write_file to create a new file.")
    old = args.get("old_text") or ""
    new = args.get("new_text") or ""
    if not old:
        raise ToolError("old_text is empty. Give the exact text that should be replaced.")
    replace_all = str(args.get("replace_all", "")).lower() in ("true", "1", "yes")
    with open(target, encoding="utf-8", errors="replace", newline="") as f:
        text = f.read()
    # Windows line endings in the file: the model's text usually only uses \n
    if "\r\n" in text and "\r\n" not in old:
        old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
    count = text.count(old)
    if count == 0:
        raise ToolError("old_text was not found in the file. Read the file again with read_file "
                        "and copy the text exactly, including spaces and indentation.")
    if count > 1 and not replace_all:
        raise ToolError(f"old_text occurs {count} times. Include a few surrounding lines so it is "
                        "unique, or set replace_all to true to replace every occurrence.")
    line = text[:text.index(old)].count("\n") + 1
    safe_write(target, text.replace(old, new) if replace_all else text.replace(old, new, 1))
    return f"Edited: {path} ({count if replace_all else 1} replacement(s), starting at line {line})."


SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".cache", ".mypy_cache",
             ".pytest_cache", "dist", "build", ".next", ".idea", ".vscode"}


def tool_search_files(base, args):
    pattern = (args.get("pattern") or "").strip()
    if not pattern:
        raise ToolError("No search text given.")
    start = inside(base, args.get("path", "."))
    try:
        rx = re.compile(pattern, re.I)
    except re.error:
        rx = re.compile(re.escape(pattern), re.I)
    hits, names, scanned, deadline = [], [], 0, time.time() + 20
    for folder, subdirs, files in os.walk(start):
        subdirs[:] = sorted(d for d in subdirs if d not in SKIP_DIRS)
        for name in sorted(files):
            if len(hits) >= MAX_HITS or time.time() > deadline:
                break
            full = os.path.join(folder, name)
            rel = os.path.relpath(full, base)
            if rx.search(name):
                names.append(rel)
            try:
                if os.path.islink(full) or os.path.getsize(full) > 2_000_000:
                    continue
                with open(full, "rb") as f:
                    data = f.read()
            except OSError:
                continue
            scanned += 1
            if b"\x00" in data[:8192]:
                continue
            for number, line in enumerate(data.decode("utf-8", errors="replace").splitlines(), 1):
                if rx.search(line):
                    line = line.strip()
                    hits.append(f"{rel}:{number}: {line[:200] + '…' if len(line) > 200 else line}")
                    if len(hits) >= MAX_HITS:
                        break
    parts = []
    if names:
        parts.append("Matching file names:\n" + "\n".join(names[:50]))
    if hits:
        parts.append(f"Found in file contents ({len(hits)}{'+' if len(hits) >= MAX_HITS else ''} lines):\n"
                     + "\n".join(hits))
    if not parts:
        return f"Nothing found for '{pattern}' ({scanned} files searched)."
    if time.time() > deadline:
        parts.append("[Search stopped after 20 seconds; search a smaller subfolder.]")
    return "\n\n".join(parts)


# Commands that are running right now, so the Stop button can end them.
_running = set()
_running_lock = threading.Lock()


def stop_commands():
    """Ends every running command, including everything it started (the whole process group)."""
    with _running_lock:
        procs = list(_running)
    for p in procs:
        p.stopped_by_user = True
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
    return len(procs)


def tool_run_command(base, args):
    cmd = args.get("command")
    if not cmd:
        raise ToolError("No command given.")
    try:
        p = subprocess.Popen(["bash", "-lc", cmd], cwd=base, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             start_new_session=True)
    except OSError as e:
        raise ToolError(f"Could not start the command: {e}")
    with _running_lock:
        _running.add(p)
    try:
        out, _ = p.communicate(timeout=COMMAND_TIMEOUT)
        code = "stopped by the user" if getattr(p, "stopped_by_user", False) else p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
        code = f"stopped after {COMMAND_TIMEOUT} seconds"
    finally:
        with _running_lock:
            _running.discard(p)
    text = out.decode("utf-8", errors="replace")
    if len(text) > MAX_OUTPUT:
        text = text[:MAX_OUTPUT // 2] + "\n\n[... output shortened ...]\n\n" + text[-MAX_OUTPUT // 2:]
    return f"Exit code: {code}\n{text if text.strip() else '(no output)'}"


# ---------------------------------------------------------------------------
# Web: searching and reading pages (only works when there is internet)
# ---------------------------------------------------------------------------
BROWSER_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
NO_INTERNET = ("No internet connection (or the website does not respond). Answer with what you "
               "already know and say that you could not check it online.")


class TextExtractor(HTMLParser):
    """Pulls readable text out of an HTML page."""
    SKIP = {"script", "style", "noscript", "svg", "head", "nav", "footer", "form", "iframe"}
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "pre"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.parts = []
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True
        if tag in self.SKIP:
            self.depth += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in self.SKIP and self.depth:
            self.depth -= 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if not self.depth:
            self.parts.append(data)

    def text(self):
        t = "".join(self.parts)
        t = re.sub(r"[ \t\r\f\v]+", " ", t)
        t = re.sub(r"\n\s*\n+", "\n\n", t)
        return t.strip()


def check_address(url):
    """Refuses addresses on this computer or the home network (router, printer, Ollama, ...)."""
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ToolError("Give a full web address, starting with http:// or https://")
    try:
        port = p.port or (443 if p.scheme == "https" else 80)
        addresses = {info[4][0] for info in socket.getaddrinfo(p.hostname, port, proto=socket.IPPROTO_TCP)}
    except (socket.gaierror, UnicodeError, ValueError):
        raise ToolError("No internet connection, or this web address does not exist.")
    for a in addresses:
        ip = ipaddress.ip_address(a.split("%")[0])
        if getattr(ip, "ipv4_mapped", None):
            ip = ip.ipv4_mapped
        if not ip.is_global or ip.is_multicast:
            raise ToolError("Addresses on your own computer or network are not opened.")


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    """Checks every redirect target too, so a website cannot bounce us to a local address."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_address(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(SafeRedirect)


def fetch(url, data=None, timeout=20, extra=None):
    headers = {
        "User-Agent": BROWSER_UA,
        "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8",
        "Accept-Language": "en;q=0.9,nl;q=0.8",
    }
    headers.update(extra or {})
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with _opener.open(req, timeout=timeout) as r:
            raw = r.read(3_000_000)
            charset = r.headers.get_content_charset() or "utf-8"
            return raw.decode(charset, errors="replace"), r.headers.get_content_type()
    except urllib.error.HTTPError as e:
        if e.code in (202, 403, 429, 503):
            raise Blocked(f"blocked (status {e.code})")
        raise ToolError(f"The website returned status {e.code}.")
    except (urllib.error.URLError, OSError):
        raise ToolError(NO_INTERNET)


def _ddg_link(href):
    href = html.unescape(href)
    if "uddg=" in href:
        q = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
        return q.get("uddg", [href])[0]
    return "https:" + href if href.startswith("//") else href


def _clean(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


# Safe search is switched off everywhere: results are not filtered on content.
def search_ddg(query):
    data = urllib.parse.urlencode({"q": query, "kp": "-2"}).encode()
    page, _ = fetch("https://html.duckduckgo.com/html/", data=data,
                    extra={"Referer": "https://html.duckduckgo.com/",
                           "Content-Type": "application/x-www-form-urlencoded"})
    if "anomaly" in page or "challenge-form" in page:
        raise Blocked("DuckDuckGo asks for a robot check")
    results = []
    for block in re.split(r'<div[^>]+class="[^"]*\bresult\b', page)[1:]:
        a = re.search(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not a:
            continue
        s = re.search(r'class="result__snippet"[^>]*>(.*?)</(?:a|div|td)>', block, re.S)
        link = _ddg_link(a.group(1))
        if "duckduckgo.com/y.js" in link:  # advertisement
            continue
        results.append((_clean(a.group(2)), link, _clean(s.group(1)) if s else ""))
    return results


def search_mojeek(query):
    page, _ = fetch("https://www.mojeek.com/search?" + urllib.parse.urlencode({"q": query, "safe": "0"}))
    if "/captcha" in page or "automated queries" in page.lower():
        raise Blocked("Mojeek asks for a robot check")
    results = []
    for block in re.split(r"<li[ >]", page)[1:]:
        a = re.search(r'<a[^>]+class="[^"]*\btitle\b[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.S) \
            or re.search(r'<h2>\s*<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not a:
            continue
        s = re.search(r'<p[^>]+class="[^"]*\bs\b[^"]*"[^>]*>(.*?)</p>', block, re.S)
        results.append((_clean(a.group(2)), html.unescape(a.group(1)), _clean(s.group(1)) if s else ""))
    return results


def search_ddg_lite(query):
    data = urllib.parse.urlencode({"q": query, "kp": "-2"}).encode()
    page, _ = fetch("https://lite.duckduckgo.com/lite/", data=data,
                    extra={"Referer": "https://lite.duckduckgo.com/",
                           "Content-Type": "application/x-www-form-urlencoded"})
    if "anomaly" in page or "challenge-form" in page:
        raise Blocked("DuckDuckGo Lite asks for a robot check")
    links = re.findall(r'<a[^>]+href="([^"]+)"[^>]*class=.result-link.[^>]*>(.*?)</a>', page, re.S)
    snippets = re.findall(r'class=.result-snippet.[^>]*>(.*?)</td>', page, re.S)
    return [(_clean(t), _ddg_link(h), _clean(snippets[i]) if i < len(snippets) else "")
            for i, (h, t) in enumerate(links)]


def search_searxng(query, address):
    """Your own SearXNG (a free, self-hostable meta search engine).
    'json' must be enabled under search.formats in its settings.yml."""
    url = address.rstrip("/") + "/search?" + urllib.parse.urlencode(
        {"q": query, "format": "json", "safesearch": "0"})
    req = urllib.request.Request(url, headers={"User-Agent": "OpenKatzeAI", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read(3_000_000).decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        hint = " (enable 'json' under search.formats)" if e.code == 403 else ""
        raise ToolError(f"SearXNG returned status {e.code}{hint}")
    except (urllib.error.URLError, OSError, ValueError):
        raise ToolError(f"SearXNG at {address} does not respond")
    return [(r.get("title", ""), r.get("url", ""), r.get("content", "")) for r in data.get("results", [])]


# Only privacy-friendly search engines.
ENGINES = [("DuckDuckGo", search_ddg), ("Mojeek", search_mojeek), ("DuckDuckGo Lite", search_ddg_lite)]
_last_working = None  # remembers which engine worked last time

STOPWORDS = {"the", "and", "for", "with", "what", "how", "is", "are", "van", "het", "een", "voor",
             "met", "wat", "hoe", "de", "op", "in", "en"}


def relevant(query, results):
    """Keeps only results that are actually about the query (drops ads and junk).
    This is not a content filter."""
    words = [w for w in re.findall(r"\w{3,}", query.lower()) if w not in STOPWORDS]
    kept = []
    for t, u, s in results:
        text = f"{t} {u} {s}".lower()
        if words and not any(w in text for w in words):
            continue
        kept.append((t, u, s))
    return kept


def search(query, searxng=""):
    """Tries the search engines one after another. Returns (engine, results, problems)."""
    global _last_working
    order = sorted(ENGINES, key=lambda e: e[0] != _last_working)
    if searxng:
        order.insert(0, ("SearXNG", lambda q: search_searxng(q, searxng)))
    problems = []
    for name, function in order:
        try:
            results = [r for r in function(query) if r[1].startswith("http")]
        except ToolError as e:
            problems.append(f"{name}: {e}")
            continue
        except Exception as e:
            problems.append(f"{name}: {type(e).__name__}: {e}")
            continue
        raw = len(results)
        results = relevant(query, results)
        if results and len(results) >= min(3, raw) * 0.5:
            _last_working = name
            return name, results, problems
        problems.append(f"{name}: no useful results" if raw else f"{name}: no results recognised")
        if _last_working == name:
            _last_working = None
    return None, [], problems


def tool_web_search(_, args):
    query = (args.get("query") or "").strip()
    if not query:
        raise ToolError("No search query given.")
    name, results, problems = search(query, (args.get("_searxng") or "").strip())
    if not results:
        if problems and all("No internet connection" in p for p in problems):
            raise ToolError(NO_INTERNET)
        raise ToolError("Searching failed. " + " | ".join(problems))
    seen, unique = set(), []
    for t, u, s in results:
        if u not in seen:
            seen.add(u)
            unique.append((t, u, s))
    lines = [f"{i}. {t}\n   {u}\n   {s}" for i, (t, u, s) in enumerate(unique[:8], 1)]
    return (f"Search results for '{query}' (via {name}):\n\n" + "\n\n".join(lines) +
            "\n\nOpen a page with fetch_url to read its full content.")


def tool_fetch_url(_, args):
    url = (args.get("url") or "").strip()
    if not re.match(r"^https?://", url, re.I):
        raise ToolError("Give a full web address, starting with http:// or https://")
    check_address(url)
    content, kind = fetch(url)
    if "html" in kind:
        p = TextExtractor()
        p.feed(content)
        title = p.title.strip()
        content = (f"Title: {title}\n\n" if title else "") + p.text()
    elif not (kind.startswith("text/") or "json" in kind or "xml" in kind):
        return f"This is not a text page ({kind}) and cannot be read."
    if len(content) > MAX_PAGE:
        content = content[:MAX_PAGE] + "\n\n[Page shortened.]"
    return f"Content of {url}:\n\n{content}"


# ---------------------------------------------------------------------------
# Memory: facts the model keeps between conversations (memory.md)
# ---------------------------------------------------------------------------
MEMORY_FILE = os.path.join(APP_DIR, "memory.md")
CONVERSATIONS_DIR = os.path.join(APP_DIR, "conversations")


def migrate_old_names():
    """Older versions used Dutch names for these files. Rename them once, keeping the data."""
    for old, new in ((os.path.join(APP_DIR, "geheugen.md"), MEMORY_FILE),
                     (os.path.join(APP_DIR, "gesprekken"), CONVERSATIONS_DIR)):
        if os.path.exists(old) and not os.path.exists(new):
            try:
                os.rename(old, new)
            except OSError:
                pass


def memory_read():
    try:
        with open(MEMORY_FILE, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def memory_write(text):
    safe_write(MEMORY_FILE, text)


def tool_save_memory(_, args):
    fact = " ".join((args.get("fact") or "").split())
    if not fact:
        raise ToolError("Nothing to remember.")
    current = memory_read()
    if fact in current:
        return "This was already in memory."
    new = (current.rstrip() + "\n" if current.strip() else "") + f"- [{time.strftime('%Y-%m-%d')}] {fact}\n"
    if len(new) > MAX_MEMORY:
        return "Memory is full. Ask the user to clean up old notes under Settings > Memory."
    memory_write(new)
    return f"Remembered: {fact}"


# ---------------------------------------------------------------------------
# Conversations: one JSON file per conversation in conversations/
# ---------------------------------------------------------------------------
VALID_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_store_lock = threading.Lock()


def _conversation_path(cid):
    if not VALID_ID.match(cid or ""):  # also stops paths like ../../something
        raise ToolError("Invalid conversation id.")
    return os.path.join(CONVERSATIONS_DIR, cid + ".json")


def _all_conversations():
    if not os.path.isdir(CONVERSATIONS_DIR):
        return
    for name in os.listdir(CONVERSATIONS_DIR):
        if name.endswith(".json"):
            try:
                with open(os.path.join(CONVERSATIONS_DIR, name), encoding="utf-8") as f:
                    yield json.load(f)
            except (OSError, ValueError):
                continue


def conversation_list():
    out = [{k: c.get(k) for k in ("id", "title", "updated", "pinned", "model")} for c in _all_conversations()]
    out.sort(key=lambda c: c.get("updated") or 0, reverse=True)
    return out


def conversation_search(query):
    """Searches titles and all messages. Returns ids with a snippet around the match."""
    query = query.strip().lower()
    if not query:
        return []
    out = []
    for c in _all_conversations():
        snippet = ""
        if query in (c.get("title") or "").lower():
            snippet = c.get("title")
        else:
            for m in c.get("messages") or []:
                text = m.get("content") or ""
                i = text.lower().find(query)
                if i >= 0 and m.get("role") in ("user", "assistant"):
                    snippet = ("…" if i > 40 else "") + " ".join(text[max(0, i - 40):i + 80].split()) + "…"
                    break
        if snippet:
            out.append({"id": c.get("id"), "title": c.get("title"), "updated": c.get("updated"),
                        "pinned": c.get("pinned"), "snippet": snippet})
    out.sort(key=lambda c: c.get("updated") or 0, reverse=True)
    return out


def conversation_read(cid):
    try:
        with open(_conversation_path(cid), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise ToolError("Conversation not found.")


def conversation_write(c):
    path = _conversation_path(str(c.get("id", "")))
    with _store_lock:
        os.makedirs(CONVERSATIONS_DIR, exist_ok=True)
        safe_write(path, json.dumps(c, ensure_ascii=False))


def conversation_delete(cid):
    try:
        os.unlink(_conversation_path(cid))
    except FileNotFoundError:
        pass


# ---------------------------------------------------------------------------
# Tools the model can call
# ---------------------------------------------------------------------------
TOOLS = {
    "list_files": tool_list_files,
    "read_file": tool_read_file,
    "search_files": tool_search_files,
    "write_file": tool_write_file,
    "edit_file": tool_edit_file,
    "run_command": tool_run_command,
    "web_search": tool_web_search,
    "fetch_url": tool_fetch_url,
    "save_memory": tool_save_memory,
}
FOLDER_TOOLS = {"list_files", "read_file", "search_files", "write_file", "edit_file", "run_command"}


def browse(path):
    """Lists sub-folders for the folder picker in the page."""
    path = os.path.realpath(os.path.expanduser(path or HOME))
    found = os.path.isdir(path)
    if not found:
        path = HOME
    folders = []
    try:
        with os.scandir(path) as it:
            for e in it:
                if not e.name.startswith(".") and e.is_dir():
                    folders.append(e.name)
    except PermissionError:
        pass
    folders.sort(key=str.lower)
    parent = os.path.dirname(path) if path != os.sep else None
    return {"path": path, "parent": parent, "folders": folders, "home": HOME, "found": found}


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB_DIR, **kwargs)

    def log_message(self, fmt, *args):
        pass

    def _json(self, status, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _host_ok(self):
        # Blocks DNS-rebinding attacks: only our own address is accepted.
        return self.headers.get("Host", "") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def _allowed(self):
        if not self._host_ok():
            self.send_error(403)
            return False
        if not secrets.compare_digest(self.headers.get("X-Token", ""), TOKEN):
            self._json(403, {"error": "Invalid token. Reload the page."})
            return False
        return True

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    # ---- forward to Ollama ------------------------------------------------
    def _proxy(self):
        body = self._body() or None
        try:
            conn = http.client.HTTPConnection(OLLAMA_HOST, OLLAMA_PORT, timeout=1800)
            conn.request(self.command, self.path, body=body, headers={"Content-Type": "application/json"})
            resp = conn.getresponse()
        except OSError:
            return self._json(502, {"error": "Ollama is not running. Close this window and start OpenKatzeAI again."})
        self.send_response(resp.status)
        self.send_header("Content-Type", resp.getheader("Content-Type", "application/json"))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            while True:
                chunk = resp.read1(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            conn.close()
        self.close_connection = True

    # ---- routes -----------------------------------------------------------
    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if url.path in ("/", "/index.html"):
            if not self._host_ok():
                return self.send_error(403)
            with open(os.path.join(WEB_DIR, "index.html"), "rb") as f:
                page = f.read().replace(b"__TOKEN__", TOKEN.encode())
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.send_header("Cache-Control", "no-store")
            # The page may not load anything from other websites (privacy).
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; "
                             "script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(page)
            return
        if url.path.startswith("/api/"):
            return self._allowed() and self._proxy()
        if not url.path.startswith("/app/"):
            return super().do_GET()
        if not self._allowed():
            return
        q = urllib.parse.parse_qs(url.query)
        if url.path == "/app/browse":
            return self._json(200, browse(q.get("path", [""])[0]))
        if url.path == "/app/memory":
            return self._json(200, {"memory": memory_read()})
        if url.path == "/app/conversations":
            query = q.get("search", [""])[0]
            return self._json(200, {"conversations": conversation_search(query) if query else conversation_list()})
        if url.path.startswith("/app/conversation/"):
            try:
                return self._json(200, conversation_read(url.path.rsplit("/", 1)[1]))
            except ToolError as e:
                return self._json(404, {"error": str(e)})
        self.send_error(404)

    def do_POST(self):
        if self.path.startswith("/api/"):
            return self._allowed() and self._proxy()
        if not self.path.startswith("/app/") or not self._allowed():
            return None if self.path.startswith("/app/") else self.send_error(404)
        if self.path == "/app/tool":
            try:
                req = json.loads(self._body() or b"{}")
                name = req.get("name")
                args = req.get("args") or {}
                if isinstance(args, str):
                    args = json.loads(args or "{}")
                if not isinstance(args, dict):
                    args = {}
                if name not in TOOLS:
                    raise ToolError(f"Unknown action: {name}")
                if name == "web_search" and req.get("searxng"):
                    args["_searxng"] = str(req.get("searxng"))
                base = workdir(req.get("folder")) if name in FOLDER_TOOLS else None
                return self._json(200, {"result": TOOLS[name](base, args)})
            except ToolError as e:
                return self._json(200, {"result": f"Error: {e}"})
            except Exception as e:  # unexpected: still report it to the model in a readable way
                return self._json(200, {"result": f"Error: {type(e).__name__}: {e}"})
        if self.path == "/app/stop":
            return self._json(200, {"stopped": stop_commands()})
        if self.path == "/app/memory":
            try:
                text = json.loads(self._body() or b"{}").get("memory", "")
                memory_write(str(text)[:MAX_MEMORY])
                return self._json(200, {"ok": True})
            except (ValueError, OSError) as e:
                return self._json(400, {"error": str(e)})
        if self.path.startswith("/app/conversation/"):
            try:
                c = json.loads(self._body() or b"{}")
                if not isinstance(c, dict) or c.get("id") != self.path.rsplit("/", 1)[1]:
                    raise ToolError("The conversation id does not match.")
                conversation_write(c)
                return self._json(200, {"ok": True})
            except (ToolError, ValueError, OSError) as e:
                return self._json(400, {"error": str(e)})
        self.send_error(404)

    def do_DELETE(self):
        if self.path.startswith("/api/"):
            return self._allowed() and self._proxy()
        if self.path.startswith("/app/conversation/"):
            if not self._allowed():
                return
            try:
                conversation_delete(self.path.rsplit("/", 1)[1])
                return self._json(200, {"ok": True})
            except ToolError as e:
                return self._json(400, {"error": str(e)})
        self.send_error(404)


def test_search(query):
    print(f"Searching for: {query}\n")
    for name, function in ENGINES:
        try:
            everything = function(query)
            useful = relevant(query, everything)
            print(f"[{'OK ' if useful else '-- '}] {name}: {len(useful)} useful of {len(everything)} results")
            for t, u, _ in useful[:3]:
                print(f"       {t[:70]}  ->  {u[:80]}")
        except Exception as e:
            print(f"[ERROR] {name}: {e}")


def main():
    if "--test-search" in sys.argv:
        i = sys.argv.index("--test-search")
        return test_search(" ".join(sys.argv[i + 1:]) or "news today")
    migrate_old_names()
    url = f"http://127.0.0.1:{PORT}"
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError:
        print(f"Port {PORT} is already in use. Is OpenKatzeAI already running? Open {url}")
        if "--no-browser" not in sys.argv:
            webbrowser.open(url)
        return
    print(f"OpenKatzeAI is running at {url}")
    print("Keep this window open. Press Ctrl+C to stop.")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
