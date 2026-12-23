#!/usr/bin/env bash
# OpenKatzeAI - install (or update) a local image generator.
#
# Choose the engine (all use a local API, so OpenKatzeAI works with any of them, and each can be
# run for you with the "Run an image server for me" switch in Settings):
#   --engine forge    Stable Diffusion WebUI Forge (default; good AMD support, newer)
#   --engine a1111    AUTOMATIC1111 Stable Diffusion WebUI (the original)
#   --engine comfyui  ComfyUI (node-based; OpenKatzeAI drives it with a standard text-to-image workflow)
# Optionally download a small starter model:
#   --download-model  also download an SD 1.5 checkpoint (~4 GB) so you can generate right away
#   --video           also download a Stable Video Diffusion model (~9 GB) for video generation (ComfyUI only)
#
# Environment variable equivalents:
#   OPENKATZEAI_IMAGE_ENGINE=forge|a1111|comfyui
#   OPENKATZEAI_IMAGE_DOWNLOAD_MODEL=1
#   OPENKATZEAI_IMAGE_MODEL_URL=<url to a .safetensors>
#
# It runs only on this computer (127.0.0.1) and, once you turn on "Run an image server for me" in
# Settings, it is started and stopped together with OpenKatzeAI. Everything goes into
# ~/.local/share/openkatzeai/image (no sudo needed, except once for a few system packages).
#
# NOTE: heavy install. The first setup downloads PyTorch (several GB) and, on an AMD card like the
# RX 7900 XTX, the ROCm build of PyTorch.
set -e
cd "$(dirname "$0")"

ENGINE="${OPENKATZEAI_IMAGE_ENGINE:-forge}"
DOWNLOAD_MODEL="${OPENKATZEAI_IMAGE_DOWNLOAD_MODEL:-}"
DO_VIDEO=""
while [ $# -gt 0 ]; do
  case "$1" in
    --engine) ENGINE="$2"; shift 2 ;;
    --engine=*) ENGINE="${1#*=}"; shift ;;
    --download-model) DOWNLOAD_MODEL=1; shift ;;
    --video) DO_VIDEO=1; shift ;;
    -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1"; exit 1 ;;
  esac
done
VIDEO_URL="${OPENKATZEAI_VIDEO_MODEL_URL:-https://huggingface.co/stabilityai/stable-video-diffusion-img2vid-xt/resolve/main/svd_xt.safetensors}"

DATA="${XDG_DATA_HOME:-$HOME/.local/share}/openkatzeai/image"
PORT="${OPENKATZEAI_IMAGE_PORT:-7861}"
MODEL_URL="${OPENKATZEAI_IMAGE_MODEL_URL:-https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/resolve/main/v1-5-pruned-emaonly.safetensors}"

case "$ENGINE" in
  forge) REPO="https://github.com/lllyasviel/stable-diffusion-webui-forge"; DEF_BRANCH="main"; NAME="Stable Diffusion WebUI Forge"; KIND="webui"; MARK="a1111" ;;
  a1111|automatic1111) REPO="https://github.com/AUTOMATIC1111/stable-diffusion-webui"; DEF_BRANCH="master"; NAME="AUTOMATIC1111 Stable Diffusion WebUI"; KIND="webui"; MARK="a1111" ;;
  comfyui|comfy) REPO="https://github.com/comfyanonymous/ComfyUI"; DEF_BRANCH="master"; NAME="ComfyUI"; KIND="comfy"; MARK="comfyui" ;;
  *) echo "Unknown engine '$ENGINE'. Use --engine forge | a1111 | comfyui."; exit 1 ;;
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
    sudo apt-get update && sudo apt-get install -y $NEEDED
  else
    echo "Please install these with your package manager and run this script again:$NEEDED"; exit 1
  fi
else
  echo "[1/4] git and Python are present."
fi

# 2. Download or update the chosen engine. If the folder holds a different engine, start fresh.
mkdir -p "$(dirname "$DATA")"
if [ -d "$DATA/.git" ] && [ "$(git -C "$DATA" remote get-url origin 2>/dev/null)" != "$REPO" ]; then
  echo "[2/4] Switching engine - removing the previous install..."; rm -rf "$DATA"
fi
if [ -d "$DATA/.git" ]; then
  echo "[2/4] Updating $NAME..."
  git -C "$DATA" fetch -q --depth 1 origin "$BRANCH" && git -C "$DATA" reset -q --hard FETCH_HEAD
else
  echo "[2/4] Downloading $NAME..."; rm -rf "$DATA"
  git clone --depth 1 -b "$BRANCH" "$REPO" "$DATA"
fi
echo "$MARK" > "$DATA/.okai-engine"

# 3. Pick the right PyTorch for this computer (AMD/ROCm, NVIDIA/CUDA, or CPU).
echo "[3/4] Detecting your graphics card..."
GPU="cpu"
if command -v rocminfo >/dev/null 2>&1 || [ -d /opt/rocm ]; then GPU="amd"
elif command -v nvidia-smi >/dev/null 2>&1; then GPU="nvidia"; fi
echo "      Using: $GPU"
case "$GPU" in
  amd) TORCH_IDX="https://download.pytorch.org/whl/rocm6.2" ;;
  nvidia) TORCH_IDX="https://download.pytorch.org/whl/cu124" ;;
  *) TORCH_IDX="https://download.pytorch.org/whl/cpu" ;;
esac
# Runtime env OpenKatzeAI applies when it starts the server (helps AMD cards ROCm doesn't yet name).
: > "$DATA/.okai-env"
[ "$GPU" = "amd" ] && echo "HSA_OVERRIDE_GFX_VERSION=11.0.0" > "$DATA/.okai-env"

LOG="$DATA/install.log"
if [ "$KIND" = "webui" ]; then
  USERCFG="$DATA/webui-user.sh"
  {
    echo "#!/bin/bash"
    echo "# Written by OpenKatzeAI's install-image.sh."
    echo "export COMMANDLINE_ARGS=\"--api --nowebui --skip-torch-cuda-test --port $PORT\""
    echo "export TORCH_COMMAND=\"pip install torch torchvision --index-url $TORCH_IDX\""
    [ "$GPU" = "amd" ] && echo "export HSA_OVERRIDE_GFX_VERSION=\${HSA_OVERRIDE_GFX_VERSION:-11.0.0}"
    [ "$GPU" = "cpu" ] && echo "export COMMANDLINE_ARGS=\"\$COMMANDLINE_ARGS --use-cpu all --precision full --no-half\""
  } > "$USERCFG"
  chmod +x "$USERCFG" "$DATA/webui.sh" 2>/dev/null || true
  MODELS="$DATA/models/Stable-diffusion"
else
  MODELS="$DATA/models/checkpoints"
fi
mkdir -p "$MODELS"

# Optional starter model.
have_model() { ls "$MODELS"/*.safetensors "$MODELS"/*.ckpt >/dev/null 2>&1; }
if [ -z "$DOWNLOAD_MODEL" ] && [ -t 0 ] && ! have_model; then
  printf "No model found. Download a small SD 1.5 starter model (~4 GB) now? [y/N] "
  read -r ans; case "$ans" in y|Y|yes) DOWNLOAD_MODEL=1 ;; esac
fi
if [ -n "$DOWNLOAD_MODEL" ] && ! have_model; then
  OUT="$MODELS/$(basename "$MODEL_URL")"
  echo "      Downloading a starter model (several GB)..."
  if curl -L -C - --fail -o "$OUT" "$MODEL_URL" && [ "$(stat -c%s "$OUT" 2>/dev/null || echo 0)" -ge 104857600 ]; then
    echo "      Model saved: $OUT"
  else
    echo "      Could not download the model (link may have changed). Add one by hand instead."; rm -f "$OUT" 2>/dev/null || true
  fi
fi

# Optional video model (Stable Video Diffusion) for ComfyUI video generation.
if [ -n "$DO_VIDEO" ]; then
  if [ "$KIND" != "comfy" ]; then
    echo "      Video generation needs ComfyUI; re-run with --engine comfyui --video. Skipping the video model."
  else
    VOUT="$MODELS/$(basename "$VIDEO_URL")"
    if [ -f "$VOUT" ]; then
      echo "      Video model already present: $VOUT"
    else
      echo "      Downloading the Stable Video Diffusion model (~9 GB)..."
      if curl -L -C - --fail -o "$VOUT" "$VIDEO_URL" && [ "$(stat -c%s "$VOUT" 2>/dev/null || echo 0)" -ge 104857600 ]; then
        echo "      Video model saved: $VOUT"
      else
        echo "      Could not download the video model. Put an SVD checkpoint in $MODELS by hand."; rm -f "$VOUT" 2>/dev/null || true
      fi
    fi
  fi
fi

# 4. Install PyTorch and the engine's packages now, so the first image isn't a long surprise.
echo "[4/4] Installing PyTorch and packages (downloads several GB, can take a while)..."
if [ "$KIND" = "webui" ]; then
  if bash "$DATA/webui.sh" --skip-torch-cuda-test --exit >>"$LOG" 2>&1; then echo "      Done."
  else echo "      First-time setup did not finish cleanly. Last lines of $LOG:"; tail -n 20 "$LOG" || true; fi
else
  # PyTorch (especially the AMD/ROCm wheels) only ships for Python 3.10-3.12, so build the venv with one of those.
  PYBIN=""
  for p in python3.12 python3.11 python3.10 python3; do
    command -v "$p" >/dev/null 2>&1 || continue
    ver="$("$p" -c 'import sys;print(sys.version_info[0]*100+sys.version_info[1])' 2>/dev/null || echo 0)"
    if [ "$ver" -ge 310 ] && [ "$ver" -le 312 ]; then PYBIN="$p"; break; fi
  done
  if [ -z "$PYBIN" ]; then
    echo "      PyTorch needs Python 3.10-3.12, but none was found (your python3 is $(python3 -V 2>&1))."
    if command -v apt-get >/dev/null 2>&1; then
      echo "      Install one and re-run, e.g.:  sudo apt-get install -y python3.12 python3.12-venv"
    else
      echo "      Install Python 3.12 (with venv) and re-run."
    fi
    exit 1
  fi
  echo "      Building the Python environment with $PYBIN ($("$PYBIN" -V 2>&1))..."
  rm -rf "$DATA/venv"
  "$PYBIN" -m venv "$DATA/venv"
  "$DATA/venv/bin/python" -m pip install -q --upgrade pip >>"$LOG" 2>&1 || true
  echo "      Installing PyTorch ($GPU) — several GB..."
  if "$DATA/venv/bin/pip" install torch torchvision --index-url "$TORCH_IDX" >>"$LOG" 2>&1 \
     && "$DATA/venv/bin/pip" install -q -r "$DATA/requirements.txt" >>"$LOG" 2>&1; then
    echo "      Done."
  else
    echo "      Setup did not finish cleanly. Last lines of $LOG:"; tail -n 20 "$LOG" || true
    echo "      Retry by hand:  cd \"$DATA\" && venv/bin/pip install torch torchvision --index-url $TORCH_IDX"
  fi
fi

echo ""
echo "=== Almost done ==="
echo "$NAME is installed. Turn on \"Run an image server for me\" under Settings -> Image generation"
echo "and OpenKatzeAI will start and stop it for you (on 127.0.0.1:$PORT)."
if have_model; then
  echo "A model is present:"; ls -1 "$MODELS" | sed 's/^/  /'
else
  echo "You still need a model. Put a .safetensors checkpoint here (or re-run with --download-model):"
  echo "  $MODELS"
fi
echo ""
echo "If OpenKatzeAI is running now, restart it once:  ./start.sh --restart"
