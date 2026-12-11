# Security policy

OpenKatzeAI runs an AI model that can read and write files, run commands and
read web pages on your computer. Security problems therefore matter, and we
are glad to hear about them.

## Reporting a vulnerability

**Please do not open a public issue for a security problem.** Report it
privately instead, so it can be fixed before others can misuse it:

1. Go to the repository's **Security** tab →
   **[Report a vulnerability](https://github.com/katze6628/openkatzeAI/security/advisories/new)**.
2. Describe what an attacker can do, and how to reproduce it (the steps, the
   request or the web page that triggers it). Say which version you use
   (`./start.sh --version`).

You will get an answer as soon as possible. When the problem is fixed, a new
release is published and the report can be made public, with credit to you if
you want.

## Supported versions

Only the newest release gets security fixes. Update with
`./start.sh --update`.

## What counts as a security problem

Examples of what we want to hear about:

- another user of the same computer, another program, or a website open in
  your browser can use OpenKatzeAI, read your conversations or reach its API;
- a web page, search result or document can make the model do something you
  did not ask for, beyond what the app already warns about;
- a command in *Ask first* or *Autonomous* mode can get out of the sandbox
  (change files outside the chosen folder, see your home folder, use the
  network when that is off);
- a file action can reach outside the chosen folder (for example through
  `../` or a symbolic link);
- OpenKatzeAI, Ollama or SearXNG can be reached from other computers, or data
  leaves your computer without being listed under *Network activity*;
- a request makes the server crash or lose data.

Not a security problem, but by design:

- **Fully free** mode gives the model your own rights, without the sandbox.
  It is an explicit choice, with a warning.
- The **experiments** (Settings → Experimental) are risky on purpose: a browser
  with your sign-ins that does not ask first, self-made tools, root mode,
  managing models, background agents. Each needs an explicit "I understand".
  What they are *allowed* to do is not a vulnerability; but an experiment
  that can be switched on without that confirmation, keeps running after it
  is switched off, leaks the root password, or lets the browser be controlled
  by another program, is.
- Programs that already run as *you* can read your files, as with any program.
- What a model says or refuses is decided by the model, not by OpenKatzeAI.

## How OpenKatzeAI protects you

The protections and their limits are described in the README, under
[Privacy and freedom](README.md#privacy-and-freedom), and the remaining risks in
[ROADMAP.md](ROADMAP.md#5-security-and-privacy-risks). They are tested
automatically on every change, including `tests/test_attacks.py`, which
attacks the real server with broken, huge and malicious requests.
