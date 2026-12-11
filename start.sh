#!/usr/bin/env bash
# Start OpenKatzeAI in the background and open it in your browser. Works completely offline.
#
#   ./start.sh               start (when needed) and open the chat
#   ./start.sh --stop        stop OpenKatzeAI
#   ./start.sh --restart     stop and start again (for example after an update)
#   ./start.sh --foreground  run in this terminal and show its messages (Ctrl+C stops)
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
  xdg-open "$URL" >/dev/null 2>&1 || say "OpenKatzeAI is running. Open $URL in your browser."
}

case "$1" in
  --stop) stop; exit 0 ;;
  --restart) stop ;;
  --foreground|"") ;;
  *) echo "Usage: ./start.sh [--stop | --restart | --foreground]"; exit 1 ;;
esac

if ! command -v ollama >/dev/null 2>&1; then
  say "Ollama is not installed yet. Run install.sh first."
  exit 1
fi

# Start Ollama when it is not running yet (normally the system service already runs it)
if ! curl -s --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  echo "Starting Ollama..."
  OLLAMA_HOST=127.0.0.1:11434 OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 \
  OLLAMA_KEEP_ALIVE=30m OLLAMA_MAX_LOADED_MODELS=1 \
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
