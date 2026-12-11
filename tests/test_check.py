"""Runs ./start.sh --check --full (server.py --check --full) against the fake Ollama.

The fake Ollama answers the real-task questions the way a good model would, so this tests the check itself:
the tool call, writing the file, the follow-up answer, the web search request, thinking and the sandbox.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
QWEN = "hf.co/huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF:Q4_K_M"


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class FullCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = free_port()
        cls.mock = subprocess.Popen([sys.executable, os.path.join(HERE, "mock_ollama.py"), str(cls.port)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", cls.port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        cls.state = tempfile.mkdtemp()
        os.makedirs(os.path.join(cls.state, "openkatzeai"))
        with open(os.path.join(cls.state, "openkatzeai", "settings.json"), "w") as f:
            json.dump({"model": QWEN, "offline": True}, f)      # offline: skip the internet part of the check
        env = dict(os.environ, OLLAMA_PROXY_PORT=str(cls.port), XDG_STATE_HOME=cls.state, OPENKATZEAI_PORT=str(free_port()))
        cls.out = subprocess.run([sys.executable, os.path.join(REPO, "server.py"), "--check", "--full"], env=env,
                                 capture_output=True, text=True, timeout=120).stdout

    @classmethod
    def tearDownClass(cls):
        cls.mock.terminate()
        cls.mock.wait(5)
        shutil.rmtree(cls.state)

    def line(self, text):
        return next((l for l in self.out.splitlines() if text in l), "")

    def test_uses_the_model_chosen_in_the_app(self):
        self.assertIn(f"Testing {QWEN}", self.out)

    def test_tool_call_writes_a_file(self):
        self.assertTrue(self.line("writes a file with a tool").startswith("[ OK ]"), self.out)

    def test_reads_the_tool_result(self):
        self.assertTrue(self.line("reads the result of a tool").startswith("[ OK ]"), self.out)

    def test_asks_for_a_web_search(self):
        self.assertTrue(self.line("asks for a web search").startswith("[ OK ]"), self.out)

    def test_thinking(self):
        self.assertTrue(self.line("Thinking works").startswith("[ OK ]"), self.out)

    def test_sandbox(self):
        if "Sandbox for commands (bubblewrap) works" not in self.out:
            self.skipTest("no bubblewrap sandbox here")
        self.assertTrue(self.line("A command in the sandbox").startswith("[ OK ]"), self.out)

    def test_no_files_left_behind(self):
        self.assertEqual([d for d in os.listdir(tempfile.gettempdir()) if d.startswith("openkatzeai-check-")], [])


if __name__ == "__main__":
    unittest.main()
