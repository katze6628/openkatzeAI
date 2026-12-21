#!/usr/bin/env python3
"""A fake Ollama for testing OpenKatzeAI without a graphics card or model.

It answers like Ollama's /api/tags, /api/show, /api/ps, /api/generate, /api/chat
(streaming, thinking and tool calls), /api/pull and /api/delete, and logs every
request to /tmp/mock_log.jsonl so tests can check exactly what was sent.

Usage: python3 tests/mock_ollama.py PORT
"""
import json, re, sys, time, threading


def hash_word(word):
    """A stable hash (Python's hash() is salted per run; this must be deterministic)."""
    h = 0
    for ch in word:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

QWEN = "hf.co/huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF:Q4_K_M"
MODELS = {
    QWEN: {"size": 16_600_000_000, "caps": ["completion", "tools", "thinking", "vision"], "ctx": 262144, "params": "27.8B", "quant": "Q4_K_M",
           "info": {"x.block_count": 64, "x.attention.head_count": 24, "x.attention.head_count_kv": 4,
                    "x.attention.key_length": 256, "x.attention.value_length": 256, "x.embedding_length": 5120,
                    "general.license": "apache-2.0"}},
    # gemma4:12b pretends not to fit completely on the graphics card (70 % in video memory)
    "gemma4:12b": {"size": 8_000_000_000, "caps": ["completion", "tools", "vision"], "ctx": 262144, "params": "12B", "quant": "Q4_K_M", "vram": 0.7,
                   "license": "                                 Apache License\n                           Version 2.0, January 2004"},
    "tiny:1b": {"size": 1_000_000_000, "caps": ["completion"], "ctx": 8192, "params": "1B", "quant": "Q8_0",
                "license": "LLAMA 3.2 COMMUNITY LICENSE AGREEMENT\nLlama 3.2 Version Release Date: September 25, 2024"},
}
LOADED = {}   # name -> num_ctx
VERSION = __import__("os").environ.get("MOCK_OLLAMA_VERSION", "0.40.19")
LOG = open("/tmp/mock_log.jsonl", "a")
lock = threading.Lock()

ANSWER = """Here is a **test answer** with *style*.

| Model | Speed |
|---|---:|
| Qwen | 23 |

```python
def hello(name):
    return f"Hi {name}"  # greet
```

1. First
2. Second
   - nested
"""


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, code, obj):
        d = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)

    def _stream(self, parts, delay=0.01, first=0.0):
        self.send_response(200); self.send_header("Content-Type", "application/x-ndjson"); self.end_headers()
        time.sleep(first)   # like a real model: processing the prompt takes a moment before the first word
        try:
            for p in parts:
                self.wfile.write((json.dumps(p) + "\n").encode()); self.wfile.flush(); time.sleep(delay)
        except (BrokenPipeError, ConnectionResetError):
            with lock: LOG.write(json.dumps({"event": "client_aborted"}) + "\n"); LOG.flush()

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def do_GET(self):
        if self.path.startswith("/search?"):          # also plays a SearXNG instance (format=json)
            return self._send(200, {"results": [
                {"title": "Debian 13 release notes", "url": "https://www.debian.org/releases/trixie/", "content": "Debian 13 trixie"},
                {"title": "Trixie on Wikipedia", "url": "https://en.wikipedia.org/wiki/Debian_version_history", "content": "History"},
                {"title": "Unused result", "url": "https://example.org/unused", "content": "Not linked"}]})
        if self.path == "/api/version":
            return self._send(200, {"version": VERSION})
        if self.path == "/api/tags":
            return self._send(200, {"models": [{"name": n, "model": n, "size": m["size"]} for n, m in MODELS.items()]})
        if self.path == "/api/ps":
            return self._send(200, {"models": [{"name": n, "model": n, "size": MODELS[n]["size"],
                                                "size_vram": int(MODELS[n]["size"] * MODELS[n].get("vram", 1)),
                                                "context_length": c} for n, c in LOADED.items()]})
        self._send(404, {"error": "not found"})

    def do_DELETE(self):
        b = self._body()
        MODELS.pop(b.get("model"), None)
        self._send(200, {})

    def do_POST(self):
        b = self._body()
        with lock: LOG.write(json.dumps({"path": self.path, "body": b}) + "\n"); LOG.flush()
        name = b.get("model")
        if self.path == "/api/embed":
            # Deterministic bag-of-words vectors (dim 32): texts that share words get a high cosine.
            inputs = b.get("input")
            if isinstance(inputs, str):
                inputs = [inputs]
            vecs = []
            for text in inputs or []:
                v = [0.0] * 32
                for word in re.findall(r"[a-z0-9]+", str(text).lower()):
                    v[hash_word(word) % 32] += 1.0
                vecs.append(v)
            return self._send(200, {"embeddings": vecs})
        if self.path == "/api/show":
            m = MODELS.get(name)
            if not m: return self._send(404, {"error": f"model '{name}' not found"})
            return self._send(200, {"capabilities": m["caps"], "license": m.get("license", ""),
                                    "details": {"parameter_size": m["params"], "quantization_level": m["quant"]},
                                    "model_info": dict({"general.architecture": "x", "x.context_length": m["ctx"]}, **m.get("info", {}))})
        if self.path == "/api/generate":
            if b.get("keep_alive") == 0:
                LOADED.pop(name, None)
                return self._send(200, {"model": name, "done": True, "done_reason": "unload"})
            time.sleep(0.4)
            LOADED.clear(); LOADED[name] = (b.get("options") or {}).get("num_ctx")
            return self._send(200, {"model": name, "response": "1 2 3" if b.get("prompt") else "", "done": True,
                                    "done_reason": "stop" if b.get("prompt") else "load",
                                    "load_duration": 400_000_000, "eval_count": 64, "eval_duration": 2_000_000_000})
        if self.path == "/api/pull":
            if "fail" in name: return self._send(500, {"error": "pull model manifest: file does not exist"})
            MODELS[name] = {"size": 5_000_000_000, "caps": ["completion", "tools"], "ctx": 32768, "params": "7B", "quant": "Q4_K_M"}
            if b.get("stream") is False:
                return self._send(200, {"status": "success"})
            return self._stream([{"status": "pulling manifest"}] + [{"status": "pulling abc", "total": 100, "completed": c} for c in (10, 50, 100)] + [{"status": "success"}], 0.05)
        if self.path == "/api/chat":
            if name not in MODELS: return self._send(404, {"error": f"model '{name}' not found"})
            if b.get("tools") and "tools" not in MODELS[name]["caps"]:
                return self._send(400, {"error": f"registry.ollama.ai/library/{name} does not support tools"})
            ctx = (b.get("options") or {}).get("num_ctx")
            LOADED.clear(); LOADED[name] = ctx
            msgs = b.get("messages") or []
            if not b.get("stream", True):
                # ./start.sh --check --full: a few real tasks, without streaming
                first_user = next((m["content"] for m in msgs if m["role"] == "user"), "")
                last_user = next((m["content"] for m in reversed(msgs) if m["role"] == "user"), "")
                if "numbered plan" in last_user:         # a background agent planning its subtasks
                    return self._send(200, {"message": {"role": "assistant",
                        "content": "1. First subtask\n2. Second subtask"}, "done": True})
                if "Summarise the steps" in last_user:   # folding older steps into a running summary
                    return self._send(200, {"message": {"role": "assistant",
                        "content": "Progress so far: did some work."}, "done": True})
                if "fully and correctly achieved" in last_user:   # the reviewer checking the agent's claim
                    verdict = "NO: it is not finished." if "rejectme" in last_user.lower() else "YES. The goal is met."
                    return self._send(200, {"message": {"role": "assistant", "content": verdict}, "done": True})
                if "agent asks" in first_user:           # human-in-the-loop: ask, then act on the answer
                    n = len([m for m in msgs if m["role"] == "tool"])
                    if n == 0:
                        return self._send(200, {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {
                            "name": "ask_user", "arguments": {"question": "Shall I proceed?"}}}]}, "done": True})
                    if n == 1:
                        return self._send(200, {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {
                            "name": "write_file", "arguments": {"path": "asked.txt", "content": "after the answer\n"}}}]}, "done": True})
                    return self._send(200, {"message": {"role": "assistant", "content": "Done.\nGOAL COMPLETE"}, "done": True})
                if "agent text tools" in first_user:     # a tool call written as plain text, not in tool_calls
                    if not [m for m in msgs if m["role"] == "tool"]:
                        return self._send(200, {"message": {"role": "assistant", "content":
                            'Let me do that.\n```json\n{"name": "write_file", "arguments": {"path": "text.txt", '
                            '"content": "from text\\n"}}\n```'}, "done": True})
                    return self._send(200, {"message": {"role": "assistant", "content": "Done.\nGOAL COMPLETE"}, "done": True})
                if "agent sees" in first_user:           # a vision agent looking at an image file
                    if not [m for m in msgs if m["role"] == "tool"]:
                        return self._send(200, {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {
                            "name": "view_image", "arguments": {"path": "pic.png"}}}]}, "done": True})
                    return self._send(200, {"message": {"role": "assistant", "content": "I can see it.\nGOAL COMPLETE"}, "done": True})
                if "okai-check.txt" in first_user:
                    if msgs[-1]["role"] == "tool":
                        return self._send(200, {"message": {"role": "assistant", "content": "The file is created."}, "done": True})
                    return self._send(200, {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {
                        "name": "write_file", "arguments": {"path": "okai-check.txt", "content": "OpenKatzeAI check\n"}}}]}, "done": True})
                if "Use web_search" in first_user:
                    return self._send(200, {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {
                        "name": "web_search", "arguments": {"query": "newest Debian release"}}}]}, "done": True})
                if "agent test" in first_user:          # a background agent: write a file, then report
                    tools_done = [m for m in msgs if m["role"] == "tool"]
                    if not tools_done:
                        return self._send(200, {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {
                            "name": "write_file", "arguments": {"path": "agent.txt", "content": "made by the agent\n"}}}]},
                            "done": True, "prompt_eval_count": 10, "eval_count": 20})
                    return self._send(200, {"message": {"role": "assistant",
                        "content": "Done: agent.txt is written.\nGOAL COMPLETE"},
                        "done": True, "prompt_eval_count": 10, "eval_count": 20})
                if "agent persist" in first_user:        # stops early once, then carries on after the nudge
                    tools_done = [m for m in msgs if m["role"] == "tool"]
                    if tools_done:                       # the tool ran: now it is genuinely finished
                        return self._send(200, {"message": {"role": "assistant",
                            "content": "All finished.\nGOAL COMPLETE"}, "done": True})
                    nudged = any(m.get("role") == "user" and "without calling a tool" in (m.get("content") or "")
                                 for m in msgs)
                    if not nudged:                       # first turn: stop early without a tool or the done-mark
                        return self._send(200, {"message": {"role": "assistant",
                            "content": "I think there is nothing left to do."}, "done": True})
                    return self._send(200, {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {
                        "name": "write_file", "arguments": {"path": "persist.txt", "content": "kept going\n"}}}]}, "done": True})
                if "agent keeps erroring" in first_user:  # a different failing action each step, same error text
                    n = len([m for m in msgs if m["role"] == "tool"])
                    return self._send(200, {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {
                        "name": "my_try%d" % n, "arguments": {"x": n}}}]}, "done": True})
                if "agent loop" in first_user:          # never finishes: keeps listing files
                    time.sleep(0.2)
                    return self._send(200, {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {
                        "name": "list_files", "arguments": {"path": "."}}}]}, "done": True})
                if "17*3" in first_user:
                    return self._send(200, {"message": {"role": "assistant", "content": "51",
                                                        "thinking": "17 times 3 is 51." if b.get("think") else ""}, "done": True})
                sys_ = msgs[0]["content"] if msgs else ""
                text = "Test title" if "titles" in sys_ else "- summary point"
                return self._send(200, {"message": {"role": "assistant", "content": text}, "done": True})
            last_user = next((m["content"] for m in reversed(msgs) if m["role"] == "user"), "")
            after_tool = msgs and msgs[-1]["role"] == "tool"
            prompt_tokens = sum(len(m.get("content") or "") for m in msgs) // 4 + 50
            done = {"done": True, "eval_count": 120, "eval_duration": 5_000_000_000,
                    "prompt_eval_count": min(prompt_tokens, (ctx or 2048) - 120)}
            if "big file" in last_user.lower() and b.get("tools"):
                # A long write_file that gets cut off (as Ollama reports it), then the model writes it in two parts.
                tool_msgs = [m for m in msgs if m["role"] == "tool"]
                last = tool_msgs[-1]["content"] if tool_msgs and after_tool else ""
                if not after_tool:
                    return self._stream([{"message": {"content": "Writing it now."}},
                                         {"error": 'llama-server returned invalid tool call arguments for "write_file": unexpected end of JSON input'}])
                if "cut off" in last:
                    return self._stream([{"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "write_file",
                                          "arguments": {"path": "big.py", "content": "part one\n"}}}]}}, done])
                if last.startswith("Created"):
                    return self._stream([{"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "write_file",
                                          "arguments": {"path": "big.py", "content": "part two\n", "append": True}}}]}}, done])
                return self._stream([{"message": {"content": "Done in two parts."}}, done])
            if not after_tool and b.get("tools"):
                for key, tool, args in (("list files", "list_files", {"path": "."}),
                                        ("write file", "write_file", {"path": "hello.txt", "content": "hello from the model\n"}),
                                        ("edit file", "edit_file", {"path": "hello.txt", "old_text": "hello", "new_text": "goodbye"}),
                                        ("run slow", "run_command", {"command": "sleep 20; echo late"}),
                                        ("delete it", "run_command", {"command": "rm hello.txt"}),
                                        ("read the web", "fetch_url", {"url": "http://127.0.0.1:9/"}),
                                        ("search the web", "web_search", {"query": "debian trixie"})):
                    if key in last_user.lower():
                        return self._stream([{"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": tool, "arguments": args}}]}}, done])
            if after_tool and "search the web" in last_user.lower():
                return self._stream([{"message": {"content": "Debian 13 is trixie, see https://www.debian.org/releases/trixie/ for details."}}, done])
            if after_tool:
                return self._stream([{"message": {"content": "Done. Result was: " + msgs[-1]["content"][:60]}}, done])
            if "long answer" in last_user.lower():         # runs out of room: Ollama ends with done_reason "length"
                return self._stream([{"message": {"content": "This answer is cut off in the mid"}}, dict(done, done_reason="length")])
            if "slow" in last_user.lower():
                return self._stream([{"message": {"content": "word "}} for _ in range(400)], 0.05)
            parts = []
            if b.get("think"):
                parts += [{"message": {"thinking": "Let me think "}}, {"message": {"thinking": "about this."}}]
            tag = f"[{name.split('/')[-1]}] "
            parts += [{"message": {"content": tag}}] + [{"message": {"content": ANSWER[i:i + 12]}} for i in range(0, len(ANSWER), 12)]
            return self._stream(parts + [done], first=0.3)
        self._send(404, {"error": "not found"})


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
