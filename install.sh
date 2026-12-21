#!/usr/bin/env bash
# OpenKatzeAI - one-time installation for Linux (developed on Debian 13 with an
# AMD Radeon RX 7900 XTX). Needs internet once; afterwards everything works offline.
set -e
cd "$(dirname "$0")"
DIR="$(pwd)"
DEFAULT_MODEL="hf.co/huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF:Q4_K_M"
# The model is chosen to fit this computer's memory just before the download (step 5).
# Force a specific one with:  OPENKATZEAI_MODEL="qwen2.5:7b" bash install.sh

if [ "$(uname -s)" != "Linux" ]; then
  echo "OpenKatzeAI only supports Linux."
  exit 1
fi

echo "=== Installing OpenKatzeAI ==="
echo "You may be asked for your password (for sudo)."
echo ""

# 1. Basic tools
NEEDED=""
command -v python3 >/dev/null 2>&1 || NEEDED="$NEEDED python3"
command -v curl    >/dev/null 2>&1 || NEEDED="$NEEDED curl"
command -v lspci   >/dev/null 2>&1 || NEEDED="$NEEDED pciutils"
command -v zstd    >/dev/null 2>&1 || NEEDED="$NEEDED zstd"
command -v git     >/dev/null 2>&1 || NEEDED="$NEEDED git"
command -v pdftotext >/dev/null 2>&1 || NEEDED="$NEEDED poppler-utils"
command -v bwrap   >/dev/null 2>&1 || NEEDED="$NEEDED bubblewrap"   # the sandbox for commands
if [ -n "$NEEDED" ]; then
  echo "[1/7] Installing:$NEEDED"
  if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y $NEEDED
  else
    echo "      Please install these with your package manager and run this script again:$NEEDED"
    exit 1
  fi
else
  echo "[1/7] Basic tools are present."
fi

# 2. AMD graphics firmware (Debian keeps it in non-free-firmware)
echo "[2/7] Checking the graphics card..."
if lspci | grep -iE "vga|display|3d" | grep -qiE "amd|ati"; then
  if command -v dpkg >/dev/null 2>&1 && ! dpkg -s firmware-amd-graphics >/dev/null 2>&1; then
    echo "      firmware-amd-graphics is missing."
    if ! grep -rqs "non-free-firmware" /etc/apt/sources.list /etc/apt/sources.list.d/; then
      echo "      Adding 'non-free-firmware' to your package sources."
      if [ -f /etc/apt/sources.list.d/debian.sources ]; then
        sudo sed -i -E '/^Components:/ { /non-free-firmware/! s/$/ non-free-firmware/ }' /etc/apt/sources.list.d/debian.sources
      else
        sudo sed -i -E '/^deb .*debian/ { /non-free-firmware/! s/$/ non-free-firmware/ }' /etc/apt/sources.list
      fi
    fi
    sudo apt-get update
    sudo apt-get install -y firmware-amd-graphics
    RESTART_NEEDED=1
  fi
  # Allow your user to use the graphics card
  if ! id -nG "$USER" | grep -qw render || ! id -nG "$USER" | grep -qw video; then
    sudo usermod -aG render,video "$USER" || true
    RESTART_NEEDED=1
  fi
else
  echo "      Note: no AMD graphics card found. NVIDIA cards are supported by Ollama too;"
  echo "      without a suitable card the model runs (slowly) on the processor."
fi

# 3. Ollama (automatically installs the ROCm build for AMD cards)
if command -v ollama >/dev/null 2>&1; then
  echo "[3/7] Ollama is installed; updating it to the latest version..."
else
  echo "[3/7] Installing Ollama..."
fi
curl -fsSL https://ollama.com/install.sh | sh

# 4. Ollama settings: only reachable from this computer, efficient with video memory
echo "[4/7] Configuring Ollama..."
if [ -d /etc/systemd/system ] && systemctl list-unit-files 2>/dev/null | grep -q '^ollama.service'; then
  sudo mkdir -p /etc/systemd/system/ollama.service.d
  sudo tee /etc/systemd/system/ollama.service.d/openkatzeai.conf >/dev/null <<'EOF'
[Service]
# Only reachable from this computer
Environment="OLLAMA_HOST=127.0.0.1:11434"
# Less video memory per token of conversation, so longer conversations fit on the card
Environment="OLLAMA_FLASH_ATTENTION=1"
Environment="OLLAMA_KV_CACHE_TYPE=q8_0"
# Keep the model in memory for 30 minutes after the last message
Environment="OLLAMA_KEEP_ALIVE=30m"
# One model at a time: a big model fills the card on its own
Environment="OLLAMA_MAX_LOADED_MODELS=1"
# One request at a time: every extra parallel slot needs its own memory for the conversation
Environment="OLLAMA_NUM_PARALLEL=1"
EOF
  sudo systemctl daemon-reload
  sudo systemctl enable ollama >/dev/null 2>&1 || true
  sudo systemctl restart ollama
fi
for _ in $(seq 1 30); do
  curl -s http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break
  sleep 1
done
if ! curl -s http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  OLLAMA_HOST=127.0.0.1:11434 OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NUM_PARALLEL=1 \
    nohup ollama serve >/tmp/ollama.log 2>&1 &
  sleep 3
fi

# 5. Choose a model that fits this computer, then download it
MODEL="${OPENKATZEAI_MODEL:-}"
if [ -z "$MODEL" ]; then
  MODEL="$(python3 "$DIR/server.py" --recommend-model 2>/dev/null || true)"
fi
[ -z "$MODEL" ] && MODEL="$DEFAULT_MODEL"
echo "[5/7] Chosen model for this computer: $MODEL"
echo "      Downloading it; this can take a while. You may stop and run the script again: it continues where it was."
echo "      (A different model can be picked later in OpenKatzeAI, or set OPENKATZEAI_MODEL to override.)"
ollama pull "$MODEL"

# Embedding model for semantic search (small). Skip with: OPENKATZEAI_NO_EMBED=1
if [ -z "$OPENKATZEAI_NO_EMBED" ]; then
  EMBED_MODEL="${OPENKATZEAI_EMBED_MODEL:-nomic-embed-text}"
  echo "      Downloading the embedding model for semantic search: $EMBED_MODEL"
  ollama pull "$EMBED_MODEL" || echo "      (Could not download $EMBED_MODEL now; semantic search will ask for it later.)"
fi

# 6. Shortcut in the applications menu and on the desktop
echo "[6/7] Creating a shortcut..."
chmod +x "$DIR/start.sh" "$DIR/server.py"
SHORTCUT="[Desktop Entry]
Type=Application
Name=OpenKatzeAI
Comment=Private, offline AI chat on your own computer
Exec=bash \"$DIR/start.sh\"
Icon=$DIR/web/icon-app.svg
Terminal=false
Categories=Utility;"
mkdir -p "$HOME/.local/share/applications"
echo "$SHORTCUT" > "$HOME/.local/share/applications/openkatzeai.desktop"
DESKTOP="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
if [ -d "$DESKTOP" ]; then
  echo "$SHORTCUT" > "$DESKTOP/openkatzeai.desktop"
  chmod +x "$DESKTOP/openkatzeai.desktop"
  gio set "$DESKTOP/openkatzeai.desktop" metadata::trusted true 2>/dev/null || true
fi

# 7. The local search engine (SearXNG): web search goes through it.
#    Skip it with:  OPENKATZEAI_NO_SEARCH=1 bash install.sh
if [ -z "$OPENKATZEAI_NO_SEARCH" ]; then
  echo "[7/7] Installing the local search engine (SearXNG)..."
  bash "$DIR/install-search.sh" || echo "      The local search engine could not be installed; OpenKatzeAI works, but without web search. Try again later: bash install-search.sh"
else
  echo "[7/7] Skipping the local search engine."
fi
chmod +x "$DIR/install-search.sh" 2>/dev/null || true

echo ""
echo "=== Done! ==="
if [ -n "$RESTART_NEEDED" ]; then
  echo "IMPORTANT: restart your computer first. The graphics firmware or your access to the"
  echo "graphics card only becomes active after a restart."
fi
echo "Start OpenKatzeAI with the 'OpenKatzeAI' icon in your menu or on your desktop,"
echo "or in this folder with:  ./start.sh"
echo ""
echo "To check that everything works (graphics card, model, search):  ./start.sh --check"
