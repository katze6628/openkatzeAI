#!/usr/bin/env python3
"""
Lokale AI - kleine webserver.

- Serveert de webpagina uit de map 'web'.
- Stuurt /api/... door naar Ollama (127.0.0.1:11434).
- /werk/... laat het model werken in een map die jij toewijst:
  bestanden bekijken, lezen, schrijven en commando's uitvoeren.

Veiligheid:
- Alleen bereikbaar vanaf deze computer (127.0.0.1).
- Elke aanvraag heeft een geheime sleutel nodig die alleen de eigen pagina kent,
  zodat andere websites in je browser niets kunnen uitvoeren.
- Bestandspaden kunnen niet buiten de toegewezen map komen.

Gebruikt alleen de standaard Python-bibliotheek.
"""
import base64
import html
import http.client
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = int(os.environ.get("LOCALAI_PORT", "3210"))
OLLAMA_HOST = "127.0.0.1"
OLLAMA_PORT = int(os.environ.get("OLLAMA_PROXY_PORT", "11434"))
WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
TOKEN = secrets.token_urlsafe(32)
HOME = os.path.expanduser("~")

MAX_LEZEN = 40_000        # tekens per gelezen bestand
MAX_UITVOER = 20_000      # tekens uitvoer per commando
MAX_LIJST = 400           # items per maplijst
COMMANDO_TIMEOUT = 300    # seconden


# ---------------------------------------------------------------------------
# Werkmap-hulpmiddelen
# ---------------------------------------------------------------------------
class Fout(Exception):
    pass


class _Geblokkeerd(Fout):
    pass


def werkmap(map_):
    if not map_:
        raise Fout("Er is geen map toegewezen.")
    basis = os.path.realpath(os.path.expanduser(map_))
    if not os.path.isdir(basis):
        raise Fout(f"De map bestaat niet: {map_}")
    return basis


def binnen(basis, pad):
    doel = os.path.realpath(os.path.join(basis, os.path.expanduser(pad or ".")))
    if doel != basis and not doel.startswith(basis.rstrip(os.sep) + os.sep):
        raise Fout("Dat pad ligt buiten de toegewezen map. Gebruik paden binnen de map.")
    return doel


def grootte(n):
    for eenheid in ("B", "KB", "MB", "GB"):
        if n < 1024 or eenheid == "GB":
            return f"{n:.0f} {eenheid}" if eenheid == "B" else f"{n:.1f} {eenheid}"
        n /= 1024


def tool_list_files(basis, args):
    doel = binnen(basis, args.get("path", "."))
    if not os.path.isdir(doel):
        raise Fout(f"Geen map: {args.get('path')}")
    items = []
    with os.scandir(doel) as it:
        for e in sorted(it, key=lambda e: (not e.is_dir(follow_symlinks=False), e.name.lower())):
            if e.is_dir(follow_symlinks=False):
                items.append(e.name + "/")
            else:
                try:
                    items.append(f"{e.name}  ({grootte(e.stat().st_size)})")
                except OSError:
                    items.append(e.name)
    rel = os.path.relpath(doel, basis)
    kop = f"Inhoud van {'de werkmap' if rel == '.' else rel}:"
    if not items:
        return kop + "\n(leeg)"
    meer = f"\n... en nog {len(items) - MAX_LIJST} items" if len(items) > MAX_LIJST else ""
    return kop + "\n" + "\n".join(items[:MAX_LIJST]) + meer


def tool_read_file(basis, args):
    doel = binnen(basis, args.get("path"))
    if not os.path.isfile(doel):
        raise Fout(f"Bestand niet gevonden: {args.get('path')}")
    with open(doel, "rb") as f:
        data = f.read(5_000_000)
    if b"\x00" in data[:8192]:
        return f"{args.get('path')} is een binair bestand ({grootte(os.path.getsize(doel))}) en kan niet als tekst gelezen worden."
    tekst = data.decode("utf-8", errors="replace")
    regels = tekst.splitlines()
    start = max(int(args.get("start_line") or 1), 1)
    stuk = "\n".join(regels[start - 1:])
    if len(stuk) > MAX_LEZEN:
        afgekapt = stuk[:MAX_LEZEN]
        laatste = start + afgekapt.count("\n")
        return (afgekapt + f"\n\n[Afgekapt bij regel {laatste} van {len(regels)}. "
                f"Lees verder met start_line={laatste + 1}.]")
    return stuk if stuk else "(leeg bestand)"


def tool_write_file(basis, args):
    pad = args.get("path")
    if not pad:
        raise Fout("Geen bestandsnaam opgegeven.")
    doel = binnen(basis, pad)
    if os.path.isdir(doel):
        raise Fout(f"{pad} is een map, geen bestand.")
    inhoud = args.get("content", "")
    if not isinstance(inhoud, str):
        inhoud = json.dumps(inhoud, ensure_ascii=False, indent=2)
    bestond = os.path.exists(doel)
    os.makedirs(os.path.dirname(doel), exist_ok=True)
    with open(doel, "w", encoding="utf-8") as f:
        f.write(inhoud)
    return f"{'Overschreven' if bestond else 'Aangemaakt'}: {pad} ({len(inhoud)} tekens)"


def tool_run_command(basis, args):
    cmd = args.get("command")
    if not cmd:
        raise Fout("Geen commando opgegeven.")
    try:
        p = subprocess.Popen(["bash", "-lc", cmd], cwd=basis, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             start_new_session=True)
        try:
            uit, _ = p.communicate(timeout=COMMANDO_TIMEOUT)
            code = p.returncode
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            uit, _ = p.communicate()
            code = f"gestopt na {COMMANDO_TIMEOUT} seconden"
    except OSError as e:
        raise Fout(f"Kon het commando niet starten: {e}")
    tekst = uit.decode("utf-8", errors="replace")
    if len(tekst) > MAX_UITVOER:
        tekst = tekst[:MAX_UITVOER // 2] + "\n\n[... uitvoer ingekort ...]\n\n" + tekst[-MAX_UITVOER // 2:]
    return f"Exitcode: {code}\n{tekst if tekst.strip() else '(geen uitvoer)'}"


# ---------------------------------------------------------------------------
# Internet: zoeken en pagina's lezen (werkt alleen als er internet is)
# ---------------------------------------------------------------------------
BROWSER_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
MAX_PAGINA = 15_000


class _Tekst(HTMLParser):
    """Haalt leesbare tekst uit een HTML-pagina."""
    OVERSLAAN = {"script", "style", "noscript", "svg", "head", "nav", "footer", "form", "iframe"}
    BLOK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "pre"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.diepte = 0
        self.delen = []
        self.titel = ""
        self._in_titel = False

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_titel = True
        if tag in self.OVERSLAAN:
            self.diepte += 1
        elif tag in self.BLOK:
            self.delen.append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_titel = False
        if tag in self.OVERSLAAN and self.diepte:
            self.diepte -= 1
        elif tag in self.BLOK:
            self.delen.append("\n")

    def handle_data(self, data):
        if self._in_titel:
            self.titel += data
        if not self.diepte:
            self.delen.append(data)

    def tekst(self):
        t = "".join(self.delen)
        t = re.sub(r"[ \t\r\f\v]+", " ", t)
        t = re.sub(r"\n\s*\n+", "\n\n", t)
        return t.strip()


def _ophalen(url, data=None, timeout=20, extra=None):
    koppen = {
        "User-Agent": BROWSER_UA,
        "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8",
        "Accept-Language": "nl-NL,nl;q=0.9,en;q=0.8",
    }
    koppen.update(extra or {})
    req = urllib.request.Request(url, data=data, headers=koppen)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            ruw = r.read(3_000_000)
            charset = r.headers.get_content_charset() or "utf-8"
            return ruw.decode(charset, errors="replace"), r.headers.get_content_type()
    except urllib.error.HTTPError as e:
        if e.code in (202, 403, 429, 503):
            raise _Geblokkeerd(f"geblokkeerd (foutcode {e.code})")
        raise Fout(f"De website gaf foutcode {e.code}.")
    except (urllib.error.URLError, OSError):
        raise Fout("Geen internetverbinding (of de website reageert niet). Antwoord met wat je al weet "
                   "en zeg erbij dat je het niet online kon controleren.")


def _ddg_link(href):
    href = html.unescape(href)
    if "uddg=" in href:
        q = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
        return q.get("uddg", [href])[0]
    return "https:" + href if href.startswith("//") else href


def _schoon(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def _zoek_ddg(vraag):
    data = urllib.parse.urlencode({"q": vraag, "kl": "nl-nl", "kp": "1"}).encode()
    pagina, _t = _ophalen("https://html.duckduckgo.com/html/", data=data,
                          extra={"Referer": "https://html.duckduckgo.com/",
                                 "Content-Type": "application/x-www-form-urlencoded"})
    if "anomaly" in pagina or "challenge-form" in pagina:
        raise _Geblokkeerd("DuckDuckGo vraagt om een robotcontrole")
    res = []
    for blok in re.split(r'<div[^>]+class="[^"]*\bresult\b', pagina)[1:]:
        a = re.search(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', blok, re.S)
        if not a:
            continue
        s = re.search(r'class="result__snippet"[^>]*>(.*?)</(?:a|div|td)>', blok, re.S)
        link = _ddg_link(a.group(1))
        if "duckduckgo.com/y.js" in link:  # advertentie
            continue
        res.append((_schoon(a.group(2)), link, _schoon(s.group(1)) if s else ""))
    return res


def _zoek_mojeek(vraag):
    pagina, _t = _ophalen("https://www.mojeek.com/search?" + urllib.parse.urlencode({"q": vraag, "safe": "1"}))
    if "/captcha" in pagina or "automated queries" in pagina.lower():
        raise _Geblokkeerd("Mojeek vraagt om een robotcontrole")
    res = []
    for blok in re.split(r"<li[ >]", pagina)[1:]:
        a = re.search(r'<a[^>]+class="[^"]*\btitle\b[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', blok, re.S) \
            or re.search(r'<h2>\s*<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', blok, re.S)
        if not a:
            continue
        s = re.search(r'<p[^>]+class="[^"]*\bs\b[^"]*"[^>]*>(.*?)</p>', blok, re.S)
        res.append((_schoon(a.group(2)), html.unescape(a.group(1)), _schoon(s.group(1)) if s else ""))
    return res


def _bing_link(href):
    href = html.unescape(href)
    if "bing.com/ck/a" in href:
        u = urllib.parse.parse_qs(urllib.parse.urlparse(href).query).get("u", [""])[0]
        if u.startswith("a1"):
            try:
                b = u[2:]
                return base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)).decode("utf-8", "replace")
            except Exception:
                pass
    return href


def _zoek_bing(vraag):
    pagina, _t = _ophalen("https://www.bing.com/search?" + urllib.parse.urlencode(
        {"q": vraag, "setlang": "nl", "cc": "NL", "adlt": "strict"}), extra={"Cookie": "SRCHHPGUSR=ADLT=STRICT"})
    res = []
    for blok in re.split(r'<li[^>]+class="b_algo', pagina)[1:]:
        a = re.search(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', blok, re.S)
        if not a:
            continue
        s = re.search(r'<p[^>]*>(.*?)</p>', blok, re.S)
        res.append((_schoon(a.group(2)), _bing_link(a.group(1)), _schoon(s.group(1)) if s else ""))
    return res


def _zoek_ddg_lite(vraag):
    data = urllib.parse.urlencode({"q": vraag, "kl": "nl-nl", "kp": "1"}).encode()
    pagina, _t = _ophalen("https://lite.duckduckgo.com/lite/", data=data,
                          extra={"Referer": "https://lite.duckduckgo.com/",
                                 "Content-Type": "application/x-www-form-urlencoded"})
    if "anomaly" in pagina or "challenge-form" in pagina:
        raise _Geblokkeerd("DuckDuckGo Lite vraagt om een robotcontrole")
    links = re.findall(r'<a[^>]+href="([^"]+)"[^>]*class=.result-link.[^>]*>(.*?)</a>', pagina, re.S)
    snippets = re.findall(r'class=.result-snippet.[^>]*>(.*?)</td>', pagina, re.S)
    return [(_schoon(t), _ddg_link(h), _schoon(snippets[i]) if i < len(snippets) else "")
            for i, (h, t) in enumerate(links)]


ZOEKMACHINES = [("DuckDuckGo", _zoek_ddg), ("Mojeek", _zoek_mojeek), ("Bing", _zoek_bing),
                ("DuckDuckGo Lite", _zoek_ddg_lite)]
_werkende = None  # onthoudt welke zoekmachine het laatst werkte


VOLWASSEN = re.compile(r"onlyfans|fansly|\bporn|xhamster|pornhub|xvideos|\bnude|naakt|\bxxx\b|\bsex\b|leaked", re.I)
STOPWOORDEN = {"the", "and", "for", "with", "van", "het", "een", "voor", "met", "wat", "hoe", "is", "de", "op", "in", "en"}


def _relevant(vraag, res):
    """Houdt alleen resultaten die echt over de zoekopdracht gaan en geen volwassen inhoud zijn."""
    woorden = [w for w in re.findall(r"\w{3,}", vraag.lower()) if w not in STOPWOORDEN]
    vraag_volwassen = bool(VOLWASSEN.search(vraag))
    goed = []
    for t, u, s in res:
        tekst = f"{t} {u} {s}".lower()
        if not vraag_volwassen and VOLWASSEN.search(tekst):
            continue
        if woorden and not any(w in tekst for w in woorden):
            continue
        goed.append((t, u, s))
    return goed


def zoek(vraag):
    """Probeert de zoekmachines na elkaar. Geeft (naam, resultaten, problemen) terug."""
    global _werkende
    volgorde = sorted(ZOEKMACHINES, key=lambda z: z[0] != _werkende)
    problemen = []
    for naam, functie in volgorde:
        try:
            res = [r for r in functie(vraag) if r[1].startswith("http")]
        except Fout as e:
            problemen.append(f"{naam}: {e}")
            if "Geen internetverbinding" in str(e) and not isinstance(e, _Geblokkeerd):
                continue
            continue
        except Exception as e:
            problemen.append(f"{naam}: {type(e).__name__}: {e}")
            continue
        ruw = len(res)
        res = _relevant(vraag, res)
        if res and len(res) >= min(3, ruw) * 0.5:
            _werkende = naam
            return naam, res, problemen
        problemen.append(f"{naam}: geen bruikbare resultaten" if ruw else f"{naam}: geen resultaten herkend")
        if _werkende == naam:
            _werkende = None
    return None, [], problemen


def tool_web_search(_, args):
    vraag = (args.get("query") or "").strip()
    if not vraag:
        raise Fout("Geen zoekopdracht opgegeven.")
    naam, res, problemen = zoek(vraag)
    if not res:
        if problemen and all("Geen internetverbinding" in p for p in problemen):
            raise Fout("Geen internetverbinding. Antwoord met wat je al weet en zeg erbij dat je het niet online kon controleren.")
        raise Fout("Zoeken lukte niet. " + " | ".join(problemen))
    gezien, uniek = set(), []
    for t, u, s in res:
        if u not in gezien:
            gezien.add(u)
            uniek.append((t, u, s))
    regels = [f"{i}. {t}\n   {u}\n   {s}" for i, (t, u, s) in enumerate(uniek[:8], 1)]
    return (f"Zoekresultaten voor '{vraag}' (via {naam}):\n\n" + "\n\n".join(regels) +
            "\n\nOpen een pagina met fetch_url om de volledige inhoud te lezen.")


def tool_fetch_url(_, args):
    url = (args.get("url") or "").strip()
    if not re.match(r"^https?://", url):
        raise Fout("Geef een volledige webadres op, beginnend met http:// of https://")
    host = urllib.parse.urlparse(url).hostname or ""
    if host in ("localhost", "127.0.0.1", "::1") or host.startswith(("192.168.", "10.")):
        raise Fout("Adressen op je eigen netwerk worden niet geopend.")
    inhoud, soort = _ophalen(url)
    if "html" in soort:
        p = _Tekst()
        p.feed(inhoud)
        titel = p.titel.strip()
        inhoud = (f"Titel: {titel}\n\n" if titel else "") + p.tekst()
    elif not (soort.startswith("text/") or "json" in soort or "xml" in soort):
        return f"Dit is geen tekstpagina ({soort}) en kan niet gelezen worden."
    if len(inhoud) > MAX_PAGINA:
        inhoud = inhoud[:MAX_PAGINA] + "\n\n[Pagina ingekort.]"
    return f"Inhoud van {url}:\n\n{inhoud}"


# ---------------------------------------------------------------------------
# Geheugen: feiten die het model onthoudt tussen gesprekken
# ---------------------------------------------------------------------------
GEHEUGEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "geheugen.md")
MAX_GEHEUGEN = 12_000


def geheugen_lezen():
    try:
        with open(GEHEUGEN, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def geheugen_schrijven(tekst):
    with open(GEHEUGEN, "w", encoding="utf-8") as f:
        f.write(tekst)


def tool_save_memory(_, args):
    feit = " ".join((args.get("fact") or "").split())
    if not feit:
        raise Fout("Niets om te onthouden.")
    huidig = geheugen_lezen()
    if feit in huidig:
        return "Dit stond al in het geheugen."
    nieuw = (huidig.rstrip() + "\n" if huidig.strip() else "") + f"- [{time.strftime('%Y-%m-%d')}] {feit}\n"
    if len(nieuw) > MAX_GEHEUGEN:
        return ("Het geheugen is vol. Vraag de gebruiker om oude notities op te ruimen "
                "via Instellingen > Geheugen.")
    geheugen_schrijven(nieuw)
    return f"Onthouden: {feit}"


TOOLS = {
    "list_files": tool_list_files,
    "read_file": tool_read_file,
    "write_file": tool_write_file,
    "run_command": tool_run_command,
    "web_search": tool_web_search,
    "fetch_url": tool_fetch_url,
    "save_memory": tool_save_memory,
}
MAP_TOOLS = {"list_files", "read_file", "write_file", "run_command"}


def bladeren(pad):
    pad = os.path.realpath(os.path.expanduser(pad or HOME))
    if not os.path.isdir(pad):
        pad = HOME
    mappen = []
    try:
        with os.scandir(pad) as it:
            for e in it:
                if not e.name.startswith(".") and e.is_dir():
                    mappen.append(e.name)
    except PermissionError:
        pass
    mappen.sort(key=str.lower)
    ouder = os.path.dirname(pad) if pad != os.sep else None
    return {"pad": pad, "ouder": ouder, "mappen": mappen, "thuis": HOME}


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
        return self.headers.get("Host", "") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def _toegestaan(self):
        if not self._host_ok():
            self.send_error(403)
            return False
        if not secrets.compare_digest(self.headers.get("X-Token", ""), TOKEN):
            self._json(403, {"error": "Ongeldige sleutel. Herlaad de pagina."})
            return False
        return True

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    # ---- doorsturen naar Ollama -------------------------------------------
    def _proxy(self):
        body = self._body() or None
        try:
            conn = http.client.HTTPConnection(OLLAMA_HOST, OLLAMA_PORT, timeout=1800)
            conn.request(self.command, self.path, body=body,
                         headers={"Content-Type": "application/json"})
            resp = conn.getresponse()
        except OSError:
            return self._json(502, {"error": "Ollama draait niet. Sluit dit venster en start Lokale AI opnieuw."})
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
                html = f.read().replace(b"__TOKEN__", TOKEN.encode())
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(html)
            return
        if url.path.startswith("/api/"):
            return self._toegestaan() and self._proxy()
        if url.path == "/werk/bladeren":
            if not self._toegestaan():
                return
            q = urllib.parse.parse_qs(url.query)
            return self._json(200, bladeren(q.get("pad", [""])[0]))
        if url.path == "/werk/geheugen":
            return self._toegestaan() and self._json(200, {"geheugen": geheugen_lezen()})
        return super().do_GET()

    def do_POST(self):
        if self.path.startswith("/api/"):
            return self._toegestaan() and self._proxy()
        if self.path == "/werk/tool":
            if not self._toegestaan():
                return
            try:
                req = json.loads(self._body() or b"{}")
                naam = req.get("naam")
                args = req.get("args") or {}
                if isinstance(args, str):
                    args = json.loads(args or "{}")
                if naam not in TOOLS:
                    raise Fout(f"Onbekende actie: {naam}")
                basis = werkmap(req.get("map")) if naam in MAP_TOOLS else None
                resultaat = TOOLS[naam](basis, args)
                return self._json(200, {"resultaat": resultaat})
            except Fout as e:
                return self._json(200, {"resultaat": f"Fout: {e}"})
            except Exception as e:  # onverwacht: toch netjes terugmelden aan het model
                return self._json(200, {"resultaat": f"Fout: {type(e).__name__}: {e}"})
        if self.path == "/werk/geheugen":
            if not self._toegestaan():
                return
            try:
                tekst = json.loads(self._body() or b"{}").get("geheugen", "")
                geheugen_schrijven(str(tekst)[:MAX_GEHEUGEN])
                return self._json(200, {"ok": True})
            except Exception as e:
                return self._json(400, {"error": str(e)})
        self.send_error(404)

    def do_DELETE(self):
        if self.path.startswith("/api/"):
            return self._toegestaan() and self._proxy()
        self.send_error(404)


def test_zoeken(vraag):
    print(f"Zoeken naar: {vraag}\n")
    for naam, functie in ZOEKMACHINES:
        try:
            alles = functie(vraag)
            res = _relevant(vraag, alles)
            print(f"[{'OK ' if res else '-- '}] {naam}: {len(res)} bruikbare van {len(alles)} resultaten")
            for t, u, _s in res[:3]:
                print(f"       {t[:70]}  ->  {u[:80]}")
        except Exception as e:
            print(f"[FOUT] {naam}: {e}")
    print("\nStuur deze uitvoer naar Claude als zoeken niet werkt.")


def main():
    if "--test-zoeken" in sys.argv:
        i = sys.argv.index("--test-zoeken")
        return test_zoeken(" ".join(sys.argv[i + 1:]) or "nieuws vandaag")
    url = f"http://127.0.0.1:{PORT}"
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError:
        print(f"Poort {PORT} is al in gebruik. Draait Lokale AI misschien al? Open {url}")
        if "--no-browser" not in sys.argv:
            webbrowser.open(url)
        return
    print(f"Lokale AI draait op {url}")
    print("Laat dit venster open. Druk op Ctrl+C om te stoppen.")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nGestopt.")


if __name__ == "__main__":
    main()
