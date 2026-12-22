#!/usr/bin/env bash
# OpenKatzeAI - install (or update) a local image generator.
#
# Choose the engine (both use the same AUTOMATIC1111 API, so OpenKatzeAI works with either):
#   --engine forge   Stable Diffusion WebUI Forge (default; good AMD support, newer)
#   --engine a1111   AUTOMATIC1111 Stable Diffusion WebUI (the original)
# Optionally download a small starter model:
#   --download-model     also download an SD 1.5 checkpoint (~4 GB) so you can generate right away
#
# You can also set these with environment variables:
#   OPENKATZEAI_IMAGE_ENGINE=forge|a1111
#   OPENKATZEAI_IMAGE_DOWNLOAD_MODEL=1
#   OPENKATZEAI_IMAGE_MODEL_URL=<url to a .safetensors>
#
# It runs only on this computer (127.0.0.1) and, once you turn on "Run an image server for me" in
# Settings, it is started and stopped together with OpenKatzeAI. Everything goes into
# ~/.local/share/openkatzeai/image (no sudo needed, except once for a few system packages).
#
# NOTE: this is a heavy install. The first run downloads PyTorch (several GB) and, on an AMD card
# like the RX 7900 XTX, the ROCm build of PyTorch.
set -e
cd "$(dirname "$0")"

ENGINE="${OPENKATZEAI_IMAGE_ENGINE:-forge}"
DOWNLOAD_MODEL="${OPENKATZEAI_IMAGE_DOWNLOAD_MODEL:-}"
while [ $# -gt 0 ]; do
  case "$1" in
    --engine) ENGINE="$2"; shift 2 ;;
    --engine=*) ENGINE="${1#*=}"; shift ;;
    --download-model) DOWNLOAD_MODEL=1; shift ;;
    -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1"; exit 1 ;;
  esac
done

DATA="${XDG_DATA_HOME:-$HOME/.local/share}/openkatzeai/image"
PORT="${OPENKATZEAI_IMAGE_PORT:-7861}"
MODEL_URL="${OPENKATZEAI_IMAGE_MODEL_URL:-https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/resolve/main/v1-5-pruned-emaonly.safetensors}"

case "$ENGINE" in
  forge) REPO="https://github.com/lllyasviel/stable-diffusion-webui-forge"; DEF_BRANCH="main"; NAME="Stable Diffusion WebUI Forge" ;;
  a1111|automatic1111) ENGINE="a1111"; REPO="https://github.com/AUTOMATIC1111/stable-diffusion-webui"; DEF_BRANCH="master"; NAME="AUTOMATIC1111 Stable Diffusion WebUI" ;;
  *) echo "Unknown engine '$ENGINE'. Use --engine forge  or  --engine a1111."; exit 1 ;;
esac
BRANCH="${OPENKATZEAI_IMAGE_VERSION:-$DEF_BRANCH}"

echo "=== Installing the local image server ($NAME) ==="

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

# 2. Download or update the chosen engine. If the folder holds a different engine, start fresh.
mkdir -p "$(dirname "$DATA")"
if [ -d "$DATA/.git" ] && [ "$(git -C "$DATA" remote get-url origin 2>/dev/null)" != "$REPO" ]; then
  echo "[2/4] Switching engine - removing the previous install..."
  rm -rf "$DATA"
fi
if [ -d "$DATA/.git" ]; then
  echo "[2/4] Updating $NAME..."
  git -C "$DATA" fetch -q --depth 1 origin "$BRANCH"
  git -C "$DATA" reset -q --hard FETCH_HEAD
else
  echo "[2/4] Downloading $NAME..."
  rm -rf "$DATA"
  git clone --depth 1 -b "$BRANCH" "$REPO" "$DATA"
fi

# 3. Pick the right PyTorch for this computer (AMD/ROCm, NVIDIA/CUDA, or CPU) and write webui-user.sh.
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

# Optional: download a small starter model so there is something to generate with.
MODELS="$DATA/models/Stable-diffusion"
mkdir -p "$MODELS"
have_model() { ls "$MODELS"/*.safetensors "$MODELS"/*.ckpt >/dev/null 2>&1; }
if [ -z "$DOWNLOAD_MODEL" ] && [ -t 0 ] && ! have_model; then
  printf "No model found. Download a small SD 1.5 starter model (~4 GB) now? [y/N] "
  read -r ans; case "$ans" in y|Y|yes) DOWNLOAD_MODEL=1 ;; esac
fi
if [ -n "$DOWNLOAD_MODEL" ] && ! have_model; then
  OUT="$MODELS/$(basename "$MODEL_URL")"
  echo "      Downloading a starter model (this is several GB)..."
  if curl -L -C - --fail -o "$OUT" "$MODEL_URL"; then
    if [ "$(stat -c%s "$OUT" 2>/dev/null || echo 0)" -lt 104857600 ]; then
      echo "      The downloaded file is suspiciously small; removing it. Add a model by hand instead."
      rm -f "$OUT"
    else
      echo "      Model saved: $OUT"
    fi
  else
    echo "      Could not download the model (the link may have changed). Add one by hand instead."
    rm -f "$OUT" 2>/dev/null || true
  fi
fi

# 4. Do the heavy first-time install now (PyTorch etc.), so the first image is not a long surprise.
echo "[4/4] Installing PyTorch and the engine's packages (downloads several GB, can take a while)..."
LOG="$DATA/install.log"
if bash "$DATA/webui.sh" --skip-torch-cuda-test --exit >>"$LOG" 2>&1; then
  echo "      Done."
else
  echo "      The first-time setup did not finish cleanly. The last lines of $LOG:"
  tail -n 20 "$LOG" || true
  echo "      You can try starting it by hand to see the full error:  cd \"$DATA\" && bash webui.sh"
fi

echo ""
echo "=== Almost done ==="
echo "$NAME is installed. It starts and stops together with OpenKatzeAI once you turn on"
echo "\"Run an image server for me\" under Settings -> Image generation."
echo ""
if have_model; then
  echo "A model is present:"
  ls -1 "$MODELS" | sed 's/^/  /'
else
  echo "You still need a model (a checkpoint). Put a .safetensors file here, or re-run with --download-model:"
  echo "  $MODELS"
  echo "Image generation will not work until at least one model is in that folder."
fi
echo ""
echo "If OpenKatzeAI is running now, restart it once:  ./start.sh --restart"
