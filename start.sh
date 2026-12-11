#!/usr/bin/env bash
# Start OpenKatzeAI in the background and open it in your browser. Works completely offline.
#
#   ./start.sh               start (when needed) and open the chat
#   ./start.sh --stop        stop OpenKatzeAI
#   ./start.sh --restart     stop and start again (for example after an update)
#   ./start.sh --foreground  run in this terminal and show its messages (Ctrl+C stops)
#   ./start.sh --check       check that everything works, and explain what to fix
#   ./start.sh --update      download the newest release from GitHub and restart
#   ./start.sh --update --latest   follow the development version instead (newest changes, less tested)
#   ./start.sh --rollback    go back to the version you had before the last update
#   ./start.sh --version     show which version you have
cd "$(dirname "$0")" || exit 1
DIR="$(pwd)"
PORT="${OPENKATZEAI_PORT:-3210}"
URL="http://127.0.0.1:$PORT"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/openkatzeai"
LOG="$STATE/server.log"
PIDFILE="$STATE/server.pid"
mkdir -p "$STATE"

# Messages go to the terminal, or to a desktop notification when there is no terminal.
say() {
  echo "$1"
  if [ ! -t 1 ] && command -v notify-send >/dev/null 2>&1; then
    notify-send -i "$DIR/web/icon-app.svg" "OpenKatzeAI" "$1" 2>/dev/null || true
  fi
}

# True when OpenKatzeAI (not some other program) answers on our port.
running() { curl -s --max-time 2 "$URL/icon.svg" 2>/dev/null | grep -q "<svg"; }

our_pid() {
  local pid
  pid="$(cat "$PIDFILE" 2>/dev/null)" || return 1
  [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null && grep -q "server.py" "/proc/$pid/cmdline" 2>/dev/null && echo "$pid"
}

stop() {
  local pid
  if pid="$(our_pid)"; then
    kill "$pid" 2>/dev/null
    for _ in $(seq 1 20); do kill -0 "$pid" 2>/dev/null || break; sleep 0.2; done
    kill -9 "$pid" 2>/dev/null || true
    echo "OpenKatzeAI stopped."
  else
    echo "OpenKatzeAI was not running in the background (if it runs in a terminal, close that terminal)."
  fi
  rm -f "$PIDFILE"
}

open_browser() {
  [ -n "$OPENKATZEAI_NO_BROWSER" ] && return
  # The private link signs you in (only you can read the file it comes from).
  link="$(cat "$STATE/launch-url" 2>/dev/null)"
  link="${link:-$URL}"
  xdg-open "$link" >/dev/null 2>&1 || say "OpenKatzeAI is running. Open this private link in your browser: $link"
}

REPO_URL="${OPENKATZEAI_REPO:-https://github.com/katze6628/openkatzeAI.git}"
# Same list as Settings > Network activity in the app.
netlog() {
  mkdir -p "$STATE" && chmod 700 "$STATE"
  (umask 077; printf '{"time": "%s", "what": "%s", "to": "%s"}\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$1" "$2" >>"$STATE/network.log")
}
BRANCH="main"

# The version you have: the release tag (v1.2.0), or the commit when it is not a release.
version() {
  local v
  v="$(cat VERSION 2>/dev/null)"
  if [ -d .git ]; then
    echo "${v:-unknown} ($(git describe --tags --always 2>/dev/null))"
  else
    echo "${v:-unknown}"
  fi
}

no_own_changes() {
  if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "You changed these project files yourself:"
    git status --short --untracked-files=no
    echo "Nothing was changed, so nothing is lost. Keep a copy of your changes, then undo them with"
    echo "  git checkout -- <file>     and try again."
    exit 1
  fi
}

after_switch() {
  # $1 = the commit before the switch
  chmod +x start.sh install.sh install-search.sh server.py 2>/dev/null || true
  if [ "$1" != "$(git rev-parse HEAD)" ]; then
    (umask 077; echo "$1" >"$STATE/previous-version")
  fi
  # Keep the local search engine matching this version, when it is installed.
  if [ -d "${XDG_DATA_HOME:-$HOME/.local/share}/openkatzeai/searxng/src/.git" ]; then
    bash "$DIR/install-search.sh" >/dev/null 2>&1 && echo "The local search engine is up to date." || echo "Updating the local search engine failed; run: bash install-search.sh"
  fi
}

restart_if_needed() {
  if [ -n "$1" ]; then
    exec bash "$DIR/start.sh" --restart        # continue with the new version of this script
  fi
  exit 0
}

# Downloads the newest release (a version tag such as v1.2.0, tested before it was published), or with
# --latest the newest development version. Conversations, memory and settings are not touched: they are
# not part of the project files (see .gitignore).
update() {
  local latest="$1" was_running="" before target newest fresh=""
  if ! command -v git >/dev/null 2>&1; then
    say "git is needed to update. Install it with: sudo apt install git"; exit 1
  fi
  if grep -qs '"offline": true' "$STATE/settings.json"; then
    say "OpenKatzeAI is in offline mode, so it does not go on the internet to update. Switch off Offline mode in Settings first."; exit 1
  fi
  running && was_running=1
  if [ -d .git ]; then
    no_own_changes
  else
    # The first time: turn this folder into a git copy, so later updates are one command.
    echo "This folder is not a git copy yet. Turning it into one (your conversations, memory and settings stay)."
    local backup tmp
    backup="$STATE/backup-before-update-$(date +%Y%m%d-%H%M%S).tar.gz"
    tar -czf "$backup" -C "$DIR" . && echo "A copy of the old folder is saved in: $backup"
    tmp="$(mktemp -d)"
    netlog "Download of OpenKatzeAI (update)" "$REPO_URL"
    git clone -q --branch "$BRANCH" "$REPO_URL" "$tmp/repo" || { rm -rf "$tmp"; say "Downloading failed. Is there an internet connection?"; exit 1; }
    mv "$tmp/repo/.git" "$DIR/.git"
    rm -rf "$tmp"
    git reset -q --hard HEAD
    fresh=1          # just converted: go straight to the release below
    # Files of the very first (Dutch) version that are no longer used; they are in the backup above.
    for old in installeer.sh LEESMIJ.md web/icoon.svg; do
      [ -f "$old" ] && rm -f "$old" && echo "Removed the old file $old"
    done
  fi
  before="$(git rev-parse HEAD)"
  echo "Looking for a new version..."
  netlog "Update check for OpenKatzeAI" "$REPO_URL"
  git fetch -q --tags origin "+refs/heads/$BRANCH:refs/remotes/origin/$BRANCH" || { say "Downloading failed. Is there an internet connection?"; exit 1; }
  if ! git merge-base --is-ancestor HEAD "origin/$BRANCH"; then
    echo "Your copy has commits of its own, so it cannot be updated automatically."
    echo "Use git to combine them, for example: git pull --rebase"
    exit 1
  fi
  newest="$(git tag -l 'v[0-9]*' --sort=-v:refname | head -n 1)"
  if [ -n "$latest" ] || [ -z "$newest" ]; then
    target="origin/$BRANCH"
    [ -z "$latest" ] && echo "There is no release yet, so you get the newest development version."
  else
    target="$newest"
    if [ -z "$fresh" ] && [ "$(git rev-parse "$target^{commit}")" != "$before" ] && git merge-base --is-ancestor "$target" HEAD; then
      echo "You have a development version that is newer than the newest release ($newest). Nothing changed."
      echo "To get the newest development version: ./start.sh --update --latest"
      target=""
    fi
  fi
  if [ -n "$target" ]; then
    if [ "$target" = "origin/$BRANCH" ]; then
      git checkout -q "$BRANCH" 2>/dev/null || git checkout -q -b "$BRANCH" "origin/$BRANCH"
      git merge -q --ff-only "origin/$BRANCH"
    else
      git checkout -q --detach "$target"
    fi
  fi
  if [ "$before" = "$(git rev-parse HEAD)" ]; then
    echo "You already have the newest version: $(version)."
  else
    echo "Updated to version $(version). What changed:"
    git log --format="  - %s" "$before..HEAD" | head -n 15
    echo "Not happy with it? ./start.sh --rollback goes back to the version you had."
  fi
  after_switch "$before"
  restart_if_needed "$was_running"
}

# Back to the version before the last update (run it again to undo the rollback).
rollback() {
  local prev before was_running=""
  [ -d .git ] || { echo "This folder is not a git copy yet; there is nothing to go back to."; exit 1; }
  prev="$(cat "$STATE/previous-version" 2>/dev/null)"
  if [ -z "$prev" ] || ! git cat-file -e "$prev^{commit}" 2>/dev/null; then
    echo "There is no earlier version to go back to (it is remembered after an update)."; exit 1
  fi
  no_own_changes
  running && was_running=1
  before="$(git rev-parse HEAD)"
  git checkout -q --detach "$prev"
  echo "Back to version $(version). Run ./start.sh --rollback again to return, or ./start.sh --update for the newest release."
  after_switch "$before"
  restart_if_needed "$was_running"
}

case "$1" in
  --stop) stop; exit 0 ;;
  --restart) stop ;;
  --check) shift; exec python3 server.py --check "$@" ;;
  --update) [ "$2" = "--latest" ] && update latest || update "" ;;
  --rollback) rollback ;;
  --version) version; exit 0 ;;
  --foreground|"") ;;
  *) echo "Usage: ./start.sh [--stop | --restart | --foreground | --check | --update [--latest] | --rollback | --version]"; exit 1 ;;
esac

if ! command -v ollama >/dev/null 2>&1; then
  say "Ollama is not installed yet. Run install.sh first."
  exit 1
fi

# Start Ollama when it is not running yet (normally the system service already runs it)
if ! curl -s --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  echo "Starting Ollama..."
  OLLAMA_HOST=127.0.0.1:11434 OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 \
  OLLAMA_KEEP_ALIVE=30m OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NUM_PARALLEL=1 \
    nohup ollama serve >>"$STATE/ollama.log" 2>&1 &
  for _ in $(seq 1 30); do
    curl -s --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break
    sleep 1
  done
fi

if [ "$1" = "--foreground" ]; then
  if running; then say "OpenKatzeAI is already running in the background. Stop it first with: ./start.sh --stop"; exit 1; fi
  exec python3 server.py
fi

if running; then
  open_browser
  exit 0
fi

nohup python3 "$DIR/server.py" --no-browser >>"$LOG" 2>&1 </dev/null &
echo $! >"$PIDFILE"
for _ in $(seq 1 50); do
  running && break
  sleep 0.2
done
if running; then
  echo "OpenKatzeAI is running at $URL"
  open_browser
else
  say "OpenKatzeAI could not start. Is port $PORT used by another program? Details: $LOG"
  exit 1
fi
