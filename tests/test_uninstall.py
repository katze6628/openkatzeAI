"""Tests for ./uninstall.sh, run in a temporary home folder with the answers typed in.

Ollama is replaced by a stand-in command, so nothing on this computer is touched and sudo is never needed
(the Ollama questions are answered with "no").
"""
import os
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Uninstall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")
        self.app = os.path.join(self.tmp, "app")
        shutil.copytree(REPO, self.app, ignore=shutil.ignore_patterns(".git", "conversations", "memory.md", "__pycache__"))
        for d in (".local/share/applications", "Desktop", ".local/share/openkatzeai/searxng", ".local/state/openkatzeai"):
            os.makedirs(os.path.join(self.home, d))
        for f in (".local/share/applications/openkatzeai.desktop", "Desktop/openkatzeai.desktop",
                  ".local/state/openkatzeai/network.log"):
            open(os.path.join(self.home, f), "w").close()
        os.makedirs(os.path.join(self.app, "conversations"))
        with open(os.path.join(self.app, "conversations", "a.json"), "w") as f:
            f.write("{}")
        with open(os.path.join(self.app, "memory.md"), "w") as f:
            f.write("- a fact\n")
        fakebin = os.path.join(self.tmp, "bin")
        os.makedirs(fakebin)
        with open(os.path.join(fakebin, "ollama"), "w") as f:       # "ollama list" shows one model
            f.write('#!/bin/sh\n[ "$1" = list ] && printf "NAME ID SIZE MODIFIED\\nqwen:1b abc 1.0 GB now\\n"\n'
                    '[ "$1" = rm ] && echo "$2" >> "$(dirname "$0")/removed"\nexit 0\n')
        os.chmod(os.path.join(fakebin, "ollama"), 0o755)
        self.removed = os.path.join(fakebin, "removed")
        self.env = dict(os.environ, HOME=self.home, PATH=fakebin + ":" + os.environ["PATH"],
                        XDG_STATE_HOME=os.path.join(self.home, ".local/state"), XDG_DATA_HOME=os.path.join(self.home, ".local/share"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_with(self, answers):
        p = subprocess.run(["bash", os.path.join(self.app, "uninstall.sh")], input=answers, env=self.env,
                           capture_output=True, text=True, timeout=60)
        return p.stdout + p.stderr

    def exists(self, *parts):
        return os.path.exists(os.path.join(*parts))

    def test_saying_no_changes_nothing(self):
        out = self.run_with("\n")
        self.assertIn("Nothing was changed", out)
        self.assertTrue(self.exists(self.home, "Desktop/openkatzeai.desktop"))

    def test_keeps_data_and_models_by_default(self):
        out = self.run_with("y\n\n\n\n")          # yes, then Enter for every question
        self.assertFalse(self.exists(self.home, ".local/share/applications/openkatzeai.desktop"))
        self.assertFalse(self.exists(self.home, "Desktop/openkatzeai.desktop"))
        self.assertFalse(self.exists(self.home, ".local/share/openkatzeai"))        # SearXNG
        self.assertTrue(self.exists(self.app, "conversations", "a.json"))
        self.assertTrue(self.exists(self.app, "memory.md"))
        self.assertTrue(self.exists(self.home, ".local/state/openkatzeai/network.log"))
        self.assertFalse(self.exists(self.removed))                                 # models kept
        self.assertTrue(self.exists(self.app, "start.sh"))
        self.assertIn("still here", out)

    def test_everything_removed(self):
        out = self.run_with("y\ny\ny\nn\ny\n")    # remove, data, models, (not Ollama itself), program folder
        self.assertFalse(self.exists(self.app))
        self.assertFalse(self.exists(self.home, ".local/state/openkatzeai"))
        with open(self.removed) as f:
            self.assertEqual(f.read().split(), ["qwen:1b"])
        self.assertIn("completely removed", out)


if __name__ == "__main__":
    unittest.main()
