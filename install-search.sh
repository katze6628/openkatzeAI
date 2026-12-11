#!/usr/bin/env bash
# OpenKatzeAI - install (or update) your own private search engine: SearXNG.
#
# SearXNG is free software (AGPL-3.0) that asks many search engines at once and
# gives you the results without tracking, cookies or adverts. It runs only on
# this computer (127.0.0.1) and is started and stopped together with OpenKatzeAI.
#
# Everything goes into ~/.local/share/openkatzeai/searxng (no sudo needed, except
# once to install a few system packages). Run this script again to update it.
set -e
cd "$(dirname "$0")"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/openkatzeai/searxng"
PORT="${OPENKATZEAI_SEARXNG_PORT:-8888}"
REPO="https://github.com/searxng/searxng"
# The SearXNG version tested with OpenKatzeAI (6 Dec 2026). A fixed version means an update can never
# bring in untested changes. Set OPENKATZEAI_SEARXNG_VERSION=master to get the newest one anyway.
VERSION="${OPENKATZEAI_SEARXNG_VERSION:-41017942909eb759cf3f0ed820d7b8001582ef0a}"

echo "=== Installing the local search engine (SearXNG) ==="

# 1. System packages: git and Python's venv module. Build tools only when they are needed (see below).
NEEDED=""
command -v git >/dev/null 2>&1 || NEEDED="$NEEDED git"
python3 -c "import venv, ensurepip" >/dev/null 2>&1 || NEEDED="$NEEDED python3-venv"
if [ -n "$NEEDED" ]; then
  if command -v apt-get >/dev/null 2>&1; then
    echo "[1/4] Installing:$NEEDED (you may be asked for your password)"
    sudo apt-get update
    sudo apt-get install -y $NEEDED
  else
    echo "Please install these with your package manager and run this script again:$NEEDED"
    exit 1
  fi
else
  echo "[1/4] git and Python are present."
fi

# 2. Download or update SearXNG
mkdir -p "$DATA"
if [ -d "$DATA/src/.git" ]; then
  echo "[2/4] Updating SearXNG..."
else
  echo "[2/4] Downloading SearXNG..."
  rm -rf "$DATA/src"
  git init -q "$DATA/src"
  git -C "$DATA/src" remote add origin "$REPO"
fi
git -C "$DATA/src" fetch -q --depth 1 origin "$VERSION"
git -C "$DATA/src" reset -q --hard FETCH_HEAD

# 3. Python packages in a private environment (does not touch the rest of your system)
echo "[3/4] Installing SearXNG's Python packages (this can take a few minutes)..."
[ -x "$DATA/venv/bin/python" ] || python3 -m venv "$DATA/venv"
PIP="$DATA/venv/bin/pip"
LOG="$DATA/install.log"
pip_install() {
  { "$PIP" install -q -U pip setuptools wheel pyyaml &&
    # SearXNG's own setup needs its requirements to be present first
    "$PIP" install -q -r "$DATA/src/requirements.txt" &&
    (cd "$DATA/src" && "$PIP" install -q --use-pep517 --no-build-isolation -e .)
  } >>"$LOG" 2>&1
}
if ! pip_install; then
  echo "      Some packages need to be built; installing build tools and trying again."
  if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get install -y python3-dev build-essential libxslt-dev zlib1g-dev libffi-dev libssl-dev
  fi
  if ! pip_install; then
    echo "Installing the Python packages failed. The last lines of $LOG:"
    tail -n 20 "$LOG"
    exit 1
  fi
fi

# 4. Settings: only reachable from this computer, JSON for OpenKatzeAI, safe search off.
#    An existing settings file is kept, so your own changes survive an update.
if [ ! -f "$DATA/settings.yml" ]; then
  echo "[4/4] Writing settings..."
  SECRET="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
  cat >"$DATA/settings.yml" <<EOF
# Settings for the SearXNG used by OpenKatzeAI. Everything not listed here uses SearXNG's defaults.
# Documentation: https://docs.searxng.org/admin/settings/
use_default_settings: true
general:
  instance_name: "OpenKatzeAI search"
server:
  port: $PORT
  bind_address: "127.0.0.1"
  secret_key: "$SECRET"
  limiter: false
  image_proxy: false
search:
  safe_search: 0
  formats:
    - html
    - json
# This plugin downloads its rules from cdn.jsdelivr.net and clearurls.xyz at every start.
# Off, so SearXNG only contacts the search engines you search with.
plugins:
  searx.plugins.tracker_url_remover.SXNGPlugin:
    active: false
EOF
else
  echo "[4/4] Keeping your existing settings ($DATA/settings.yml)."
  # Settings written by an older OpenKatzeAI: switch off the plugin that contacts third parties.
  if grep -q '^  instance_name: "OpenKatzeAI search"' "$DATA/settings.yml" && ! grep -q "tracker_url_remover" "$DATA/settings.yml"; then
    printf '%s\n' "# This plugin downloads its rules from cdn.jsdelivr.net and clearurls.xyz at every start." \
      "# Off, so SearXNG only contacts the search engines you search with." \
      "plugins:" "  searx.plugins.tracker_url_remover.SXNGPlugin:" "    active: false" >>"$DATA/settings.yml"
    echo "      Switched off a plugin that contacted cdn.jsdelivr.net and clearurls.xyz."
  fi
fi
chmod 600 "$DATA/settings.yml"

# Quick test: start it, ask for one page, stop it again.
echo ""
echo "Testing..."
(cd "$DATA/src" && SEARXNG_SETTINGS_PATH="$DATA/settings.yml" "$DATA/venv/bin/python" -m searx.webapp >/dev/null 2>&1) &
TEST_PID=$!
OK=""
for _ in $(seq 1 60); do
  if curl -s --max-time 2 "http://127.0.0.1:$PORT/healthz" 2>/dev/null | grep -q OK; then OK=1; break; fi
  sleep 0.5
done
kill "$TEST_PID" 2>/dev/null || true
pkill -f "$DATA/venv/bin/python -m searx.webapp" 2>/dev/null || true

if [ -n "$OK" ]; then
  echo "=== Done! ==="
  echo "The local search engine is installed. It starts and stops together with OpenKatzeAI,"
  echo "and OpenKatzeAI uses it automatically for web searches."
  echo "If OpenKatzeAI is running now, restart it once:  ./start.sh --restart"
else
  echo "SearXNG was installed, but it did not answer in the test."
  echo "OpenKatzeAI keeps working, but without web search until this works."
  echo "To see the error, run:  cd \"$DATA/src\" && SEARXNG_SETTINGS_PATH=\"$DATA/settings.yml\" \"$DATA/venv/bin/python\" -m searx.webapp"
  exit 1
fi
