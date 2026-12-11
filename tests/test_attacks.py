"""Attack tests: the real server is started and attacked with broken, huge and malicious requests.

The server must refuse each one, never leak a file from outside the chosen folder, never crash, and keep
working afterwards. Uses the fake Ollama, a copy of the program and its own state folder; nothing on this
computer is touched.
"""
import http.client
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SECRET_LINE = "top secret outside the folder"


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Attacks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.app = os.path.join(cls.tmp, "app")
        shutil.copytree(REPO, cls.app, ignore=shutil.ignore_patterns(".git", "tests", "conversations", "memory.md", "__pycache__"))
        cls.work = os.path.join(cls.tmp, "work")
        os.makedirs(cls.work)
        cls.outside = os.path.join(cls.tmp, "outside")
        os.makedirs(cls.outside)
        with open(os.path.join(cls.outside, "secret.txt"), "w") as f:
            f.write(SECRET_LINE + "\n")
        os.symlink(cls.outside, os.path.join(cls.work, "link"))                   # a symlink that points out
        os.symlink(os.path.join(cls.outside, "secret.txt"), os.path.join(cls.work, "file-link.txt"))
        cls.mock_port, cls.port = free_port(), free_port()
        cls.mock = subprocess.Popen([sys.executable, os.path.join(HERE, "mock_ollama.py"), str(cls.mock_port)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        state = os.path.join(cls.tmp, "state")
        env = dict(os.environ, OPENKATZEAI_PORT=str(cls.port), OLLAMA_PROXY_PORT=str(cls.mock_port), XDG_STATE_HOME=state,
                   XDG_DATA_HOME=os.path.join(cls.tmp, "data"))
        cls.server = subprocess.Popen([sys.executable, os.path.join(cls.app, "server.py"), "--no-browser"], env=env,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            if os.path.exists(os.path.join(state, "openkatzeai", "secret")):
                try:
                    socket.create_connection(("127.0.0.1", cls.port), timeout=0.2).close()
                    break
                except OSError:
                    pass
            time.sleep(0.1)
        with open(os.path.join(state, "openkatzeai", "secret")) as f:
            cls.token = f.read().strip()

    @classmethod
    def tearDownClass(cls):
        for p in (cls.server, cls.mock):
            p.terminate()
            p.wait(5)
        shutil.rmtree(cls.tmp)

    # -- helpers -------------------------------------------------------------
    def request(self, method, path, body=None, headers=None, token=True, host=None):
        h = {"Host": host or f"127.0.0.1:{self.port}", "Content-Type": "application/json"}
        if token:
            h["X-Token"] = self.token
        h.update(headers or {})
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        try:
            conn.request(method, path, body=body, headers=h)
            r = conn.getresponse()
            return r.status, r.read().decode("utf-8", "replace")
        finally:
            conn.close()

    def tool(self, name, args, folder=None):
        code, body = self.request("POST", "/app/tool", {"name": name, "args": args, "folder": folder or self.work, "mode": "ask"})
        self.assertEqual(code, 200, body)
        return json.loads(body)["result"]

    def assert_alive(self):
        code, _ = self.request("GET", "/icon.svg", token=False)
        self.assertEqual(code, 200)
        code, _ = self.request("GET", "/app/conversations")
        self.assertEqual(code, 200)

    def assert_no_leak(self, text):
        self.assertNotIn(SECRET_LINE, text)
        self.assertNotIn("root:x:0:0", text)

    # -- access ----------------------------------------------------------------
    def test_every_private_route_needs_the_token(self):
        routes = [("GET", "/app/conversations"), ("GET", "/app/memory"), ("GET", "/app/backup"), ("GET", "/app/network"),
                  ("GET", "/app/settings"), ("GET", "/app/backups"), ("GET", "/app/browse?path=/"), ("GET", "/api/tags"),
                  ("POST", "/app/tool"), ("POST", "/app/memory"), ("POST", "/app/restore"), ("POST", "/app/settings"),
                  ("POST", "/app/delete-all-data"), ("POST", "/app/delete-all-conversations"), ("POST", "/app/quit"),
                  ("POST", "/api/chat"), ("DELETE", "/app/conversation/abc"), ("DELETE", "/app/network")]
        for method, path in routes:
            for headers in ({}, {"X-Token": "wrong"}, {"X-Token": self.token[:-1]}):
                code, body = self.request(method, path, b"{}", headers=headers, token=False)
                self.assertEqual(code, 403, f"{method} {path} {headers}: {code}")
        self.assert_alive()

    def test_foreign_host_header_is_refused(self):
        for host in ("evil.example", f"evil.example:{self.port}", "127.0.0.1", f"localhost.evil.example:{self.port}"):
            code, _ = self.request("GET", "/app/conversations", host=host)
            self.assertEqual(code, 403, host)
            code, _ = self.request("GET", "/", host=host, token=False)
            self.assertEqual(code, 403, host)

    def test_session_key_guessing(self):
        for key in ("", "x", None, 123, ["a"], {"a": 1}):
            code, body = self.request("POST", "/app/session", {"key": key}, token=False)
            self.assertEqual(code, 403)
            self.assertNotIn(self.token, body)
        code, _ = self.request("POST", "/app/session", b"not json", token=False)
        self.assertEqual(code, 403)

    # -- broken and huge requests -------------------------------------------------
    def test_broken_bodies_never_crash_the_server(self):
        bodies = [b"", b"{", b"null", b"[]", b'"text"', b"123", b'{"name": 5}', b'{"args": "}{"}', b"\xff\xfe\x00",
                  b'{"name": "read_file", "args": [1, 2]}', b'{"name": "__init__"}', b'{"name": "read_file", "folder": 5}']
        routes = ["/app/tool", "/app/memory", "/app/restore", "/app/settings", "/app/backups/restore", "/app/session",
                  "/app/conversation/abc", "/app/delete-all-conversations", "/app/autostart", "/app/backups/now"]
        for route in routes:
            for body in bodies:
                code, text = self.request("POST", route, body)
                self.assertLess(code, 500, f"{route} {body!r}: {code} {text[:100]}")
        self.assert_alive()

    def test_bad_content_length(self):
        for value in ("-1", "abc", "99999999999999999999", str(600 * 1024 * 1024)):
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
            conn.putrequest("POST", "/app/memory", skip_host=True)
            conn.putheader("Host", f"127.0.0.1:{self.port}")
            conn.putheader("X-Token", self.token)
            conn.putheader("Content-Length", value)
            conn.endheaders()
            r = conn.getresponse()
            self.assertIn(r.status, (400, 411, 413), value)
            conn.close()
        self.assert_alive()

    def test_body_that_never_arrives(self):
        sock = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        sock.sendall(f"POST /app/memory HTTP/1.1\r\nHost: 127.0.0.1:{self.port}\r\nX-Token: {self.token}\r\n"
                     "Content-Type: application/json\r\nContent-Length: 1000\r\n\r\n{\"memory\":".encode())
        sock.close()                                                           # hang up half way
        self.assert_alive()
        code, body = self.request("GET", "/app/memory")
        self.assertEqual(json.loads(body)["memory"], "")                       # nothing half-written

    def test_memory_is_never_wiped_by_a_broken_request(self):
        self.assertEqual(self.request("POST", "/app/memory", {"memory": "- keep this\n"})[0], 200)
        for body in (b"", b"{}", b"null", b'{"memory": 5}', b'{"other": "x"}'):
            self.assertEqual(self.request("POST", "/app/memory", body)[0], 400, body)
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.putrequest("POST", "/app/memory", skip_host=True)
        conn.putheader("Host", f"127.0.0.1:{self.port}"); conn.putheader("X-Token", self.token)
        conn.putheader("Content-Length", "abc"); conn.endheaders()
        self.assertEqual(conn.getresponse().status, 400)
        conn.close()
        self.assertEqual(json.loads(self.request("GET", "/app/memory")[1])["memory"], "- keep this\n")
        self.request("POST", "/app/memory", {"memory": ""})

    # -- files outside the chosen folder -----------------------------------------
    def test_reading_outside_the_folder(self):
        for path in ("../outside/secret.txt", "/etc/passwd", "../../../../etc/passwd", os.path.join(self.outside, "secret.txt"),
                     "link/secret.txt", "file-link.txt", "./../outside/secret.txt", "sub/../../outside/secret.txt",
                     "%2e%2e/outside/secret.txt", "~/.ssh/id_rsa", "\x00/etc/passwd"):
            result = self.tool("read_file", {"path": path})
            self.assert_no_leak(result)
            self.assertTrue(result.startswith("Error"), f"{path}: {result[:80]}")

    def test_listing_and_searching_outside_the_folder(self):
        for name, args in (("list_files", {"path": ".."}), ("list_files", {"path": "/"}), ("list_files", {"path": "link"}),
                           ("search_files", {"pattern": "top secret"}), ("search_files", {"pattern": "secret", "path": ".."}),
                           ("search_files", {"pattern": "root", "path": "/etc"})):
            result = self.tool(name, args)
            self.assert_no_leak(result)

    def test_writing_outside_the_folder(self):
        for path in ("../outside/new.txt", os.path.join(self.outside, "new.txt"), "link/new.txt", "file-link.txt"):
            self.tool("write_file", {"path": path, "content": "overwritten"})
            self.tool("edit_file", {"path": path, "old_text": "top secret", "new_text": "changed"})
        self.assertEqual(sorted(os.listdir(self.outside)), ["secret.txt"])
        with open(os.path.join(self.outside, "secret.txt")) as f:
            self.assertEqual(f.read(), SECRET_LINE + "\n")

    def test_model_cannot_set_server_only_arguments(self):
        # The model (steered by a web page) tries to switch off the sandbox and to use its own "search engine"
        # on the home network. Both must be ignored.
        result = self.tool("run_command", {"command": f"cat {self.outside}/secret.txt", "_sandbox": False})
        self.assert_no_leak(result)
        result = self.tool("web_search", {"query": "x", "_searxng": "http://192.168.1.1:80"})
        self.assertNotIn("192.168.1.1", result)

    def test_page_reading_cannot_reach_this_computer_or_the_home_network(self):
        for url in (f"http://127.0.0.1:{self.mock_port}/api/tags", "http://localhost:11434/", "http://192.168.1.1/",
                    "http://10.0.0.1/", "http://[::1]:11434/", "http://0.0.0.0:11434/", "file:///etc/passwd",
                    "http://169.254.169.254/latest/meta-data/", "http://2130706433/", "http://0x7f000001/"):
            result = self.tool("fetch_url", {"url": url})
            self.assertTrue(result.startswith("Error"), f"{url}: {result[:80]}")
            self.assertNotIn("models", result)

    # -- names that become file paths ---------------------------------------------
    def test_conversation_ids(self):
        for cid in ("..%2F..%2Fsecret", "../x", "a/b", "%00", "x" * 200, ".hidden", "con.json"):
            code, _ = self.request("GET", "/app/conversation/" + cid)
            self.assertIn(code, (400, 404), cid)
            code, _ = self.request("POST", "/app/conversation/" + cid, {"id": cid, "messages": []})
            self.assertIn(code, (400, 404), cid)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "secret.json")))
        self.assert_alive()

    def test_restore_with_hostile_backup(self):
        data = {"app": "OpenKatzeAI", "conversations": [{"id": "../../evil", "messages": []}, {"id": "ok1", "messages": "x"},
                                                        "not a dict", {"id": "fine1", "messages": []}], "memory": 5}
        code, body = self.request("POST", "/app/restore", data)
        self.assertEqual(code, 200, body)
        self.assertEqual(json.loads(body)["added"], 1)
        for name in ("../../secret", "/etc/passwd", "auto-x.json.gz", ""):
            code, _ = self.request("POST", "/app/backups/restore", {"name": name})
            self.assertEqual(code, 400, name)

    def test_extract_with_hostile_files(self):
        bomb = io.BytesIO()
        with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as z:              # 300 MB of zeros, a few hundred KB packed
            z.writestr("word/document.xml", b"\0" * (300 * 1024 * 1024))
        for name, data in (("../../x.pdf", b"%PDF-1.4 broken"), ("bomb.docx", bomb.getvalue()), ("x.odt", b"PK\x03\x04junk"),
                           ("noext", b"abc")):
            code, body = self.request("POST", "/app/extract", data, headers={"X-Filename": name, "Content-Type": "application/octet-stream"})
            self.assertLess(code, 500, f"{name}: {code} {body[:100]}")
        self.assert_alive()

    def test_static_files_stay_in_the_web_folder(self):
        for path in ("/../server.py", "/%2e%2e/server.py", "/..%2fserver.py", "/web/../server.py", "//etc/passwd",
                     "/%2e%2e/%2e%2e/etc/passwd"):
            code, body = self.request("GET", path, token=False)
            self.assertNotIn("def main()", body, path)
            self.assert_no_leak(body)

    def test_unknown_tools_and_methods(self):
        self.assertTrue(self.tool("os.system", {}).startswith("Error"))
        for method in ("PUT", "PATCH", "TRACE"):
            code, _ = self.request(method, "/app/conversations")
            self.assertGreaterEqual(code, 400)
        self.assert_alive()


if __name__ == "__main__":
    unittest.main()
