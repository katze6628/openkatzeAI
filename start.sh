#!/usr/bin/env bash
# Start OpenKatzeAI. Works completely offline.
cd "$(dirname "$0")" || exit 1

if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama is not installed yet. Run ./install.sh first."
  read -r -p "Press Enter to close..."
  exit 1
fi

# Start Ollama when it is not running yet (normally the system service already runs it)
if ! curl -s http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  echo "Starting Ollama..."
  OLLAMA_HOST=127.0.0.1:11434 OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 \
  OLLAMA_KEEP_ALIVE=30m OLLAMA_MAX_LOADED_MODELS=1 \
    nohup ollama serve >/tmp/ollama.log 2>&1 &
  for _ in $(seq 1 30); do
    curl -s http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break
    sleep 1
  done
fi

exec python3 server.py "$@"
