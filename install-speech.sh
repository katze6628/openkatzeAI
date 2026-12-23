#!/usr/bin/env bash
# OpenKatzeAI - install local speech: whisper.cpp (speak -> text) and piper (read answers aloud).
#
# Everything runs on this computer; no audio ever leaves it. Files go into
# ~/.local/share/openkatzeai/speech, and this script fills in Settings -> Speech for you.
#
# Options:
#   --whisper-model base    which Whisper model to download (tiny, base, small, medium, large-v3; default base)
#   --voice NAME            which Piper voice (default en_US-lessac-medium)
#   --no-stt               skip speech-to-text (whisper)
#   --no-tts               skip text-to-speech (piper)
set -e
cd "$(dirname "$0")"

WHISPER_MODEL="${OPENKATZEAI_WHISPER_MODEL:-base}"
VOICE="${OPENKATZEAI_PIPER_VOICE:-en_US-lessac-medium}"
DO_STT=1; DO_TTS=1
while [ $# -gt 0 ]; do
  case "$1" in
    --whisper-model) WHISPER_MODEL="$2"; shift 2 ;;
    --whisper-model=*) WHISPER_MODEL="${1#*=}"; shift ;;
    --voice) VOICE="$2"; shift 2 ;;
    --voice=*) VOICE="${1#*=}"; shift ;;
    --no-stt) DO_STT=0; shift ;;
    --no-tts) DO_TTS=0; shift ;;
    -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1"; exit 1 ;;
  esac
done

DATA="${XDG_DATA_HOME:-$HOME/.local/share}/openkatzeai/speech"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/openkatzeai"
CFG="$STATE/speech.json"
ARCH="$(uname -m)"
mkdir -p "$DATA"

echo "=== Installing local speech (whisper.cpp + piper) ==="

# System packages
NEEDED=""
command -v git >/dev/null 2>&1 || NEEDED="$NEEDED git"
command -v cmake >/dev/null 2>&1 || NEEDED="$NEEDED cmake"
command -v g++ >/dev/null 2>&1 || NEEDED="$NEEDED build-essential"
command -v curl >/dev/null 2>&1 || NEEDED="$NEEDED curl"
command -v ffmpeg >/dev/null 2>&1 || NEEDED="$NEEDED ffmpeg"
if [ -n "$NEEDED" ]; then
  if command -v apt-get >/dev/null 2>&1; then
    echo "Installing:$NEEDED (you may be asked for your password)"
    sudo apt-get update && sudo apt-get install -y $NEEDED
  else
    echo "Please install these with your package manager and run again:$NEEDED"; exit 1
  fi
fi

STT_BIN=""; STT_MODEL=""; TTS_BIN=""; TTS_MODEL=""

# --- Whisper (speech -> text) -------------------------------------------------
if [ "$DO_STT" = 1 ]; then
  echo "[whisper] Downloading and building whisper.cpp..."
  WDIR="$DATA/whisper.cpp"
  if [ -d "$WDIR/.git" ]; then
    git -C "$WDIR" pull -q || true
  else
    git clone --depth 1 https://github.com/ggml-org/whisper.cpp "$WDIR"
  fi
  cmake -S "$WDIR" -B "$WDIR/build" -DCMAKE_BUILD_TYPE=Release >/dev/null
  cmake --build "$WDIR/build" -j --config Release --target whisper-cli >/dev/null
  STT_BIN="$WDIR/build/bin/whisper-cli"
  [ -x "$STT_BIN" ] || STT_BIN="$WDIR/build/bin/main"      # older whisper.cpp
  echo "[whisper] Downloading the '$WHISPER_MODEL' model..."
  bash "$WDIR/models/download-ggml-model.sh" "$WHISPER_MODEL" >/dev/null
  STT_MODEL="$WDIR/models/ggml-$WHISPER_MODEL.bin"
  [ -f "$STT_MODEL" ] && echo "[whisper] Ready: $STT_BIN" || { echo "[whisper] Model download failed."; STT_MODEL=""; }
fi

# --- Piper (text -> speech) ---------------------------------------------------
if [ "$DO_TTS" = 1 ]; then
  echo "[piper] Downloading piper..."
  case "$ARCH" in
    x86_64|amd64) PTAR="piper_linux_x86_64.tar.gz" ;;
    aarch64|arm64) PTAR="piper_linux_aarch64.tar.gz" ;;
    *) PTAR="" ;;
  esac
  if [ -z "$PTAR" ]; then
    echo "[piper] No prebuilt piper for $ARCH. Skipping text-to-speech."
  else
    PURL="https://github.com/rhasspy/piper/releases/download/2023.11.14-2/$PTAR"
    if curl -fL "$PURL" -o "$DATA/piper.tgz"; then
      tar -xzf "$DATA/piper.tgz" -C "$DATA" && rm -f "$DATA/piper.tgz"
      TTS_BIN="$DATA/piper/piper"
      chmod +x "$TTS_BIN" 2>/dev/null || true
      echo "[piper] Downloading voice '$VOICE'..."
      # Voice name like en_US-lessac-medium -> en/en_US/lessac/medium/<file>
      LANG2="${VOICE%%_*}"; REST="${VOICE#*-}"; SPK="${REST%-*}"; QUAL="${VOICE##*-}"; REGION="${VOICE%%-*}"
      VBASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/${LANG2}/${REGION}/${SPK}/${QUAL}/${VOICE}"
      mkdir -p "$DATA/voices"
      if curl -fL "$VBASE.onnx" -o "$DATA/voices/$VOICE.onnx" && curl -fL "$VBASE.onnx.json" -o "$DATA/voices/$VOICE.onnx.json"; then
        TTS_MODEL="$DATA/voices/$VOICE.onnx"
        echo "[piper] Ready: $TTS_BIN"
      else
        echo "[piper] Could not download the voice. Put a .onnx voice in $DATA/voices and set it in Settings -> Speech."
        TTS_MODEL=""
      fi
    else
      echo "[piper] Download failed. Skipping text-to-speech."
    fi
  fi
fi

# --- Write Settings -> Speech -------------------------------------------------
mkdir -p "$STATE"
python3 - "$CFG" "$STT_BIN" "$STT_MODEL" "$TTS_BIN" "$TTS_MODEL" <<'PY'
import json, os, sys
cfg_path, stt_bin, stt_model, tts_bin, tts_model = sys.argv[1:6]
try:
    cfg = json.load(open(cfg_path))
    if not isinstance(cfg, dict): cfg = {}
except Exception:
    cfg = {}
cfg["enabled"] = True
if stt_bin: cfg["stt_bin"] = stt_bin
if stt_model: cfg["stt_model"] = stt_model
if tts_bin: cfg["tts_bin"] = tts_bin
if tts_model: cfg["tts_model"] = tts_model
os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
json.dump(cfg, open(cfg_path, "w"))
PY

echo ""
echo "=== Done ==="
[ -n "$STT_MODEL" ] && echo "Speak  (Whisper): $STT_BIN  +  $STT_MODEL" || echo "Speak  (Whisper): not installed"
[ -n "$TTS_MODEL" ] && echo "Listen (Piper):   $TTS_BIN  +  $TTS_MODEL" || echo "Listen (Piper):   not installed"
echo ""
echo "Settings -> Speech has been filled in. Restart OpenKatzeAI once:  ./start.sh --restart"
echo "Then enable speech there if it is not already on; a mic button and a read-aloud button appear."
