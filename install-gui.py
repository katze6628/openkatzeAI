#!/usr/bin/env python3
"""A simple graphical installer for OpenKatzeAI.

It runs the normal install.sh, but in a window: it shows the detected hardware and the
recommended model, streams the installation log, and pops a graphical password box when
install.sh needs sudo (so you do not need a terminal).

If something here does not work on your system, the reliable path is always the terminal:
    ./install.sh

Only the Python standard library is used. Tkinter must be available (package python3-tk on
Debian/Ubuntu); if it is missing, this script says so and points you to ./install.sh.
"""
import json
import os
import queue
import shutil
import stat
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))

try:
    import tkinter as tk
    from tkinter import scrolledtext, ttk
except Exception:
    sys.stderr.write("The graphical installer needs Tkinter (install 'python3-tk'), "
                     "or just run ./install.sh in a terminal.\n")
    sys.exit(1)


def recommendation():
    """Ask server.py what model fits this computer; returns a short human description or ''."""
    try:
        out = subprocess.run([sys.executable, os.path.join(HERE, "server.py"), "--recommend"],
                             capture_output=True, text=True, timeout=30).stdout
        rec = json.loads(out)
        hw, r = rec.get("hardware", {}), rec.get("recommended", {})
        where = (f"graphics card with {hw.get('vram_gb')} GB video memory"
                 if (hw.get("vram_gb") or 0) >= 1 else f"{hw.get('ram_gb')} GB system memory (no usable GPU)")
        return f"Found: {where}.\nRecommended model: {r.get('label')} — {r.get('note')}"
    except Exception:
        return ""


def make_sudo_helpers():
    """Create a temporary 'sudo' shim and an askpass helper so install.sh's sudo calls pop a
    graphical password box. Returns (env, tempdir) or (None, None) if sudo is not available."""
    real_sudo = shutil.which("sudo")
    if not real_sudo:
        return None, None
    d = tempfile.mkdtemp(prefix="okai-install-")
    askpass = os.path.join(d, "askpass.py")
    with open(askpass, "w") as f:
        f.write("import sys, tkinter as tk\n"
                "r = tk.Tk(); r.title('OpenKatzeAI installer')\n"
                "tk.Label(r, text='Enter your password (for sudo):').pack(padx=16, pady=(14, 4))\n"
                "e = tk.Entry(r, show='*', width=32); e.pack(padx=16, pady=4); e.focus_set()\n"
                "out = {}\n"
                "def ok(*_):\n"
                "    out['pw'] = e.get(); r.destroy()\n"
                "e.bind('<Return>', ok)\n"
                "tk.Button(r, text='OK', command=ok).pack(pady=(4, 14))\n"
                "r.mainloop()\n"
                "sys.stdout.write(out.get('pw', ''))\n")
    shim = os.path.join(d, "sudo")
    with open(shim, "w") as f:
        f.write(f'#!/bin/sh\nexec "{real_sudo}" -A "$@"\n')
    os.chmod(shim, os.stat(shim).st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    env = dict(os.environ)
    env["PATH"] = d + os.pathsep + env.get("PATH", "")
    # sudo -A runs SUDO_ASKPASS as a single program, so wrap python+script in a tiny launcher.
    launcher = os.path.join(d, "askpass.sh")
    with open(launcher, "w") as f:
        f.write(f'#!/bin/sh\nexec "{sys.executable}" "{askpass}"\n')
    os.chmod(launcher, os.stat(launcher).st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    env["SUDO_ASKPASS"] = launcher
    return env, d


class Installer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Install OpenKatzeAI")
        self.geometry("760x560")
        self.q = queue.Queue()
        self.proc = None
        self.tempdir = None

        tk.Label(self, text="OpenKatzeAI — private, offline AI on your own computer",
                 font=("", 13, "bold")).pack(anchor="w", padx=14, pady=(14, 2))
        self.hw = tk.Label(self, text="Looking at your computer…", justify="left", fg="#555")
        self.hw.pack(anchor="w", padx=14)

        bar = tk.Frame(self)
        bar.pack(fill="x", padx=14, pady=10)
        self.btn = tk.Button(bar, text="Install", width=14, command=self.start)
        self.btn.pack(side="left")
        self.start_btn = tk.Button(bar, text="Start OpenKatzeAI", width=18, command=self.launch, state="disabled")
        self.start_btn.pack(side="left", padx=8)
        self.prog = ttk.Progressbar(bar, mode="indeterminate")
        self.prog.pack(side="left", fill="x", expand=True, padx=8)

        self.log = scrolledtext.ScrolledText(self, height=24, font=("monospace", 10))
        self.log.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        threading.Thread(target=self._load_reco, daemon=True).start()
        self.after(120, self._drain)

    def _load_reco(self):
        text = recommendation() or "Could not detect the hardware; the installer will still choose a fitting model."
        self.q.put(("hw", text))

    def write(self, text):
        self.log.insert("end", text)
        self.log.see("end")

    def start(self):
        if self.proc:
            return
        self.btn.config(state="disabled")
        self.prog.start(12)
        env, self.tempdir = make_sudo_helpers()
        if env is None:
            self.write("Note: 'sudo' was not found; steps that need administrator rights may fail.\n")
            env = dict(os.environ)
        self.write("Starting installation…\n\n")
        threading.Thread(target=self._run, args=(env,), daemon=True).start()

    def _run(self, env):
        try:
            self.proc = subprocess.Popen(["bash", os.path.join(HERE, "install.sh")], cwd=HERE, env=env,
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
            for line in self.proc.stdout:
                self.q.put(("log", line))
            code = self.proc.wait()
            self.q.put(("done", code))
        except Exception as e:
            self.q.put(("log", f"\nThe installer could not run: {e}\nTry ./install.sh in a terminal.\n"))
            self.q.put(("done", 1))

    def _drain(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "hw":
                    self.hw.config(text=payload)
                elif kind == "log":
                    self.write(payload)
                elif kind == "done":
                    self.prog.stop()
                    self.proc = None
                    if self.tempdir:
                        shutil.rmtree(self.tempdir, ignore_errors=True)
                    if payload == 0:
                        self.write("\n=== Done! You can start OpenKatzeAI now. ===\n")
                        self.start_btn.config(state="normal")
                    else:
                        self.write(f"\nInstallation ended with an error (code {payload}). "
                                   "You can try again, or run ./install.sh in a terminal.\n")
                        self.btn.config(state="normal")
        except queue.Empty:
            pass
        self.after(120, self._drain)

    def launch(self):
        try:
            subprocess.Popen(["bash", os.path.join(HERE, "start.sh")], cwd=HERE)
            self.after(800, self.destroy)
        except Exception as e:
            self.write(f"Could not start: {e}\n")


if __name__ == "__main__":
    Installer().mainloop()
