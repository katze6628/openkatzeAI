#!/usr/bin/env bash
# OpenKatzeAI - install (or update) a local image generator: Stable Diffusion WebUI Forge.
#
# Forge is a free Stable-Diffusion interface (AGPL-3.0) with the same API as AUTOMATIC1111.
# It runs only on this computer (127.0.0.1) and, once you turn on "Run an image server for me"
# in Settings, it is started and stopped together with OpenKatzeAI.
#
# Everything goes into ~/.local/share/openkatzeai/image (no sudo needed, except once for a few
# system packages). Run this script again to update it.
#
# NOTE: this is a heavy install. The first run downloads PyTorch (several GB) and, on an AMD card
# like the RX 7900 XTX, the ROCm build of PyTorch. You also need at least one model file (a
# ".safetensors" checkpoint) in models/Stable-diffusion. This script does not download a model for
# you, because model licences differ - it tells you where to put one at the end.
set -e
cd "$(dirname "$0")"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/openkatzeai/image"
PORT="${OPENKATZEAI_IMAGE_PORT:-7861}"
REPO="${OPENKATZEAI_IMAGE_REPO:-https://github.com/lllyasviel/stable-diffusion-webui-forge}"
BRANCH="${OPENKATZEAI_IMAGE_VERSION:-main}"

echo "=== Installing the local image server (Stable Diffusion WebUI Forge) ==="

# 1. System packages: git and Python's venv module.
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

# 2. Download or update Forge
mkdir -p "$DATA"
if [ -d "$DATA/.git" ]; then
  echo "[2/4] Updating Forge..."
else
  echo "[2/4] Downloading Forge..."
  rm -rf "$DATA"
  git clone --depth 1 -b "$BRANCH" "$REPO" "$DATA"
fi
git -C "$DATA" fetch -q --depth 1 origin "$BRANCH"
git -C "$DATA" reset -q --hard FETCH_HEAD

# 3. Pick the right PyTorch for this computer (AMD/ROCm, NVIDIA/CUDA, or CPU) and write webui-user.sh.
#    Forge's own webui.sh builds the private virtual environment and installs these on first start.
echo "[3/4] Detecting your graphics card..."
GPU="cpu"
if command -v rocminfo >/dev/null 2>&1 || [ -d /opt/rocm ]; then
  GPU="amd"
elif command -v nvidia-smi >/dev/null 2>&1; then
  GPU="nvidia"
fi
echo "      Using: $GPU"

USERCFG="$DATA/webui-user.sh"
{
  echo "#!/bin/bash"
  echo "# Written by OpenKatzeAI's install-image.sh. Edit if you know what you are doing."
  echo "export COMMANDLINE_ARGS=\"--api --nowebui --skip-torch-cuda-test --port $PORT\""
  if [ "$GPU" = "amd" ]; then
    # ROCm build of PyTorch. gfx1100 (RX 7900 XT/XTX) is supported by ROCm 5.7+; the override below
    # helps on cards that ROCm does not yet recognise and is harmless on ones it does.
    echo "export TORCH_COMMAND=\"pip install torch torchvision --index-url https://download.pytorch.org/whl/rocm6.2\""
    echo "export HSA_OVERRIDE_GFX_VERSION=\${HSA_OVERRIDE_GFX_VERSION:-11.0.0}"
  elif [ "$GPU" = "nvidia" ]; then
    echo "export TORCH_COMMAND=\"pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124\""
  else
    echo "export TORCH_COMMAND=\"pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu\""
    echo "export COMMANDLINE_ARGS=\"\$COMMANDLINE_ARGS --use-cpu all --precision full --no-half\""
  fi
} > "$USERCFG"
chmod +x "$USERCFG" "$DATA/webui.sh" 2>/dev/null || true

# Do the heavy first-time install now (PyTorch etc.), so the first image is not a long surprise.
echo "[4/4] Installing PyTorch and Forge's packages (this downloads several GB and can take a while)..."
LOG="$DATA/install.log"
if bash "$DATA/webui.sh" --skip-torch-cuda-test --exit >>"$LOG" 2>&1; then
  echo "      Done."
else
  echo "      The first-time setup did not finish cleanly. The last lines of $LOG:"
  tail -n 20 "$LOG" || true
  echo "      You can try starting it by hand to see the full error:"
  echo "        cd \"$DATA\" && bash webui.sh"
fi

MODELS="$DATA/models/Stable-diffusion"
mkdir -p "$MODELS"
echo ""
echo "=== Almost done ==="
echo "Forge is installed. It starts and stops together with OpenKatzeAI once you turn on"
echo "\"Run an image server for me\" under Settings -> Image generation."
echo ""
if ls "$MODELS"/*.safetensors "$MODELS"/*.ckpt >/dev/null 2>&1; then
  echo "A model is present:"
  ls -1 "$MODELS" | sed 's/^/  /'
else
  echo "You still need a model (a checkpoint). Put a .safetensors file here:"
  echo "  $MODELS"
  echo "For example an SDXL or SD 1.5 model from a site like civitai.com or huggingface.co."
  echo "Image generation will not work until at least one model is in that folder."
fi
echo ""
echo "If OpenKatzeAI is running now, restart it once:  ./start.sh --restart"
