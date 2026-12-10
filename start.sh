#!/usr/bin/env bash
# Lokale AI starten. Werkt volledig offline.
cd "$(dirname "$0")"

if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama is nog niet geïnstalleerd. Voer eerst ./installeer.sh uit."
  read -r -p "Druk op Enter om te sluiten..."
  exit 1
fi

# Ollama starten als het nog niet draait
if ! curl -s http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  echo "Ollama wordt gestart..."
  OLLAMA_HOST=127.0.0.1:11434 OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 OLLAMA_KEEP_ALIVE=30m \
    nohup ollama serve >/tmp/ollama.log 2>&1 &
  for i in $(seq 1 30); do
    curl -s http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break
    sleep 1
  done
fi

python3 server.py
