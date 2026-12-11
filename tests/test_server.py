"""Unit tests for server.py. Standard library only.

Run from the project folder:   python3 -m unittest discover -s tests -v
"""
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server as s  # noqa: E402


class FileTools(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp())
        with open(os.path.join(self.dir, "a.py"), "wb") as f:
            f.write(b'line one\r\nprint("hi")\r\nprint("hi")\r\n')
        os.chmod(os.path.join(self.dir, "a.py"), 0o755)
        os.makedirs(os.path.join(self.dir, "sub"))
        os.makedirs(os.path.join(self.dir, "node_modules"))
        open(os.path.join(self.dir, "sub", "b.txt"), "w").write("findme here\n")
        open(os.path.join(self.dir, "node_modules", "x.txt"), "w").write("findme\n")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_edit_refuses_ambiguous_text(self):
        with self.assertRaisesRegex(s.ToolError, "occurs 2 times"):
            s.tool_edit_file(self.dir, {"path": "a.py", "old_text": 'print("hi")', "new_text": "x"})

    def test_edit_keeps_line_endings_and_permissions(self):
        out = s.tool_edit_file(self.dir, {"path": "a.py", "old_text": 'line one\nprint("hi")', "new_text": "ONE\nprint(1)"})
        self.assertIn("starting at line 1", out)
        path = os.path.join(self.dir, "a.py")
        self.assertEqual(open(path, "rb").read(), b'ONE\r\nprint(1)\r\nprint("hi")\r\n')
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o755)

    def test_edit_replace_all(self):
        s.tool_edit_file(self.dir, {"path": "a.py", "old_text": "hi", "new_text": "yo", "replace_all": True})
        self.assertEqual(open(os.path.join(self.dir, "a.py"), "rb").read().count(b"yo"), 2)

    def test_edit_missing_text(self):
        with self.assertRaisesRegex(s.ToolError, "was not found"):
            s.tool_edit_file(self.dir, {"path": "a.py", "old_text": "nope", "new_text": "x"})

    def test_paths_cannot_leave_the_folder(self):
        for path in ("../x", "/etc/passwd", "sub/../../x"):
            with self.assertRaisesRegex(s.ToolError, "outside the assigned folder"):
                s.tool_read_file(self.dir, {"path": path})

    def test_search_finds_content_and_skips_node_modules(self):
        out = s.tool_search_files(self.dir, {"pattern": "findme"})
        self.assertIn("sub/b.txt:1: findme here", out)
        self.assertNotIn("node_modules", out)

    def test_search_finds_file_names_and_survives_bad_regex(self):
        self.assertIn("a.py", s.tool_search_files(self.dir, {"pattern": r"a\.py"}))
        self.assertIn("Nothing found", s.tool_search_files(self.dir, {"pattern": "[unclosed"}))

    def test_read_with_bad_start_line(self):
        self.assertTrue(s.tool_read_file(self.dir, {"path": "a.py", "start_line": "abc"}).startswith("line one"))

    def test_write_creates_folders(self):
        out = s.tool_write_file(self.dir, {"path": "new/deep/c.txt", "content": "hello"})
        self.assertIn("Created", out)
        self.assertEqual(open(os.path.join(self.dir, "new", "deep", "c.txt")).read(), "hello")

    def test_stop_ends_a_running_command(self):
        result = {}
        t = threading.Thread(target=lambda: result.update(out=s.tool_run_command(self.dir, {"command": "sleep 30; echo late"})))
        t.start()
        time.sleep(0.5)
        start = time.time()
        self.assertEqual(s.stop_commands(), 1)
        t.join(5)
        self.assertLess(time.time() - start, 3)
        self.assertIn("stopped by the user", result["out"])
        self.assertNotIn("late", result["out"])


class AddressChecks(unittest.TestCase):
    def test_local_addresses_are_refused(self):
        for url in ("http://127.0.0.1:11434/", "http://localhost/", "http://[::1]/", "http://[::ffff:192.168.1.1]/",
                    "http://10.0.0.1/", "http://172.20.0.1/", "http://192.168.178.1/", "http://169.254.169.254/",
                    "http://0.0.0.0/"):
            with self.assertRaises(s.ToolError, msg=url):
                s.tool_fetch_url(None, {"url": url})

    def test_only_http_and_https(self):
        for url in ("ftp://example.com/", "file:///etc/passwd", "javascript:alert(1)"):
            with self.assertRaisesRegex(s.ToolError, "full web address"):
                s.tool_fetch_url(None, {"url": url})


class Storage(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.saved = (s.MEMORY_FILE, s.CONVERSATIONS_DIR)
        s.MEMORY_FILE = os.path.join(self.dir, "memory.md")
        s.CONVERSATIONS_DIR = os.path.join(self.dir, "conversations")

    def tearDown(self):
        s.MEMORY_FILE, s.CONVERSATIONS_DIR = self.saved
        shutil.rmtree(self.dir)

    def test_memory_is_not_duplicated(self):
        self.assertIn("Remembered", s.tool_save_memory(None, {"fact": "the sky is blue"}))
        self.assertIn("already", s.tool_save_memory(None, {"fact": "the  sky is blue"}))
        self.assertEqual(s.memory_read().count("sky"), 1)

    def test_conversations_list_search_and_delete(self):
        s.conversation_write({"id": "abc", "title": "Hello world", "updated": 2,
                              "messages": [{"role": "user", "content": "the secret word is banana split"}]})
        s.conversation_write({"id": "def", "title": "Other", "updated": 3, "pinned": True, "messages": []})
        self.assertEqual([c["id"] for c in s.conversation_list()], ["def", "abc"])
        found = s.conversation_search("BANANA")
        self.assertEqual(found[0]["id"], "abc")
        self.assertIn("banana split", found[0]["snippet"])
        self.assertEqual(s.conversation_search("hello")[0]["snippet"], "Hello world")
        s.conversation_delete("abc")
        self.assertEqual([c["id"] for c in s.conversation_list()], ["def"])

    def test_bad_ids_are_refused(self):
        for cid in ("../x", "a/b", "", "a" * 65, "x.json"):
            with self.assertRaises(s.ToolError, msg=cid):
                s.conversation_read(cid)


class BigOutput(unittest.TestCase):
    def test_huge_command_output_keeps_start_and_end_only(self):
        d = tempfile.mkdtemp()
        try:
            out = s.tool_run_command(d, {"command": "echo FIRST; head -c 50000000 /dev/zero | tr '\\0' x; echo; echo LAST"})
            self.assertIn("FIRST", out)
            self.assertIn("LAST", out)
            self.assertIn("of output left out", out)
            self.assertLess(len(out), s.MAX_OUTPUT + 500)
        finally:
            shutil.rmtree(d)


class Backup(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.saved = (s.MEMORY_FILE, s.CONVERSATIONS_DIR)
        s.MEMORY_FILE = os.path.join(self.dir, "memory.md")
        s.CONVERSATIONS_DIR = os.path.join(self.dir, "conversations")

    def tearDown(self):
        s.MEMORY_FILE, s.CONVERSATIONS_DIR = self.saved
        shutil.rmtree(self.dir)

    def test_round_trip(self):
        s.conversation_write({"id": "a1", "title": "One", "updated": 1, "messages": [{"role": "user", "content": "hi"}]})
        s.memory_write("- fact one\n")
        data = s.backup_create()
        self.assertEqual(data["app"], "OpenKatzeAI")
        shutil.rmtree(s.CONVERSATIONS_DIR)
        os.remove(s.MEMORY_FILE)
        result = s.backup_restore(data)
        self.assertEqual(result["added"], 1)
        self.assertEqual(s.conversation_read("a1")["title"], "One")
        self.assertIn("fact one", s.memory_read())

    def test_restore_only_updates_newer_and_never_deletes(self):
        s.conversation_write({"id": "keep", "title": "Mine", "updated": 5, "messages": []})
        s.conversation_write({"id": "old", "title": "Local newer", "updated": 9, "messages": []})
        r = s.backup_restore({"app": "OpenKatzeAI", "conversations": [
            {"id": "old", "title": "Backup older", "updated": 3, "messages": []},
            {"id": "new", "title": "Only in backup", "updated": 4, "messages": []},
            {"id": "../evil", "title": "x", "messages": []},
            "not a conversation"]})
        self.assertEqual((r["added"], r["updated"], r["skipped"]), (1, 0, 3))
        self.assertEqual(s.conversation_read("old")["title"], "Local newer")
        self.assertEqual(s.conversation_read("keep")["title"], "Mine")

    def test_memory_merge_adds_whole_new_lines_only(self):
        s.memory_write("- a\n")
        r = s.backup_restore({"app": "OpenKatzeAI", "conversations": [], "memory": "- a\n- b\n"})
        self.assertEqual(r["memory_lines"], 1)
        self.assertEqual(s.memory_read(), "- a\n- b\n")

    def test_rejects_other_files(self):
        for bad in ({}, {"app": "Other", "conversations": []}, [], "x"):
            with self.assertRaises(s.ToolError):
                s.backup_restore(bad)


class LocalSearchNotInstalled(unittest.TestCase):
    def test_not_installed_means_not_used(self):
        saved = s.LocalSearch.DIR
        s.LocalSearch.DIR = tempfile.mkdtemp()
        try:
            self.assertFalse(s.LocalSearch.installed())
            self.assertEqual(s.LocalSearch.url(), "")
            s.LocalSearch.start()            # must do nothing
            self.assertIsNone(s.LocalSearch.proc)
        finally:
            shutil.rmtree(s.LocalSearch.DIR)
            s.LocalSearch.DIR = saved


if __name__ == "__main__":
    unittest.main()
