#!/usr/bin/env bash
# Lokale AI - eenmalige installatie voor Debian 13 met een AMD Radeon RX 7900 XTX.
# Hiervoor is één keer internet nodig. Daarna werkt alles offline.
set -e
cd "$(dirname "$0")"
MAP="$(pwd)"
MODEL="hf.co/huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF:Q4_K_M"

echo "=== Lokale AI installeren ==="
echo "Je wordt mogelijk om je wachtwoord gevraagd (voor sudo)."
echo ""

# 1. Basisprogramma's
NODIG=""
command -v python3 >/dev/null 2>&1 || NODIG="$NODIG python3"
command -v curl    >/dev/null 2>&1 || NODIG="$NODIG curl"
command -v lspci   >/dev/null 2>&1 || NODIG="$NODIG pciutils"
command -v zstd    >/dev/null 2>&1 || NODIG="$NODIG zstd"
if [ -n "$NODIG" ]; then
  echo "[1/6] Installeren:$NODIG"
  sudo apt-get update
  sudo apt-get install -y $NODIG
else
  echo "[1/6] Basisprogramma's zijn aanwezig."
fi

# 2. AMD-firmware voor de 7900 XTX (zit in Debian's non-free-firmware)
echo "[2/6] AMD-videokaart controleren..."
if ! dpkg -s firmware-amd-graphics >/dev/null 2>&1; then
  echo "      firmware-amd-graphics ontbreekt."
  if ! grep -rqs "non-free-firmware" /etc/apt/sources.list /etc/apt/sources.list.d/; then
    echo "      'non-free-firmware' wordt aan je pakketbronnen toegevoegd."
    if [ -f /etc/apt/sources.list.d/debian.sources ]; then
      sudo sed -i -E '/^Components:/ { /non-free-firmware/! s/$/ non-free-firmware/ }' /etc/apt/sources.list.d/debian.sources
    else
      sudo sed -i -E '/^deb .*debian/ { /non-free-firmware/! s/$/ non-free-firmware/ }' /etc/apt/sources.list
    fi
  fi
  sudo apt-get update
  sudo apt-get install -y firmware-amd-graphics
  HERSTART_NODIG=1
fi
# Jouw gebruiker mag de videokaart gebruiken
sudo usermod -aG render,video "$USER" || true
if ! lspci | grep -iE "vga|display" | grep -qi "amd\|ati"; then
  echo "      Let op: er is geen AMD-videokaart gevonden. Het model draait dan (traag) op de processor."
fi

# 3. Ollama (installeert automatisch de ROCm-versie voor AMD-kaarten)
if command -v ollama >/dev/null 2>&1; then
  echo "[3/6] Ollama is al geïnstalleerd, wordt bijgewerkt naar de nieuwste versie..."
else
  echo "[3/6] Ollama installeren..."
fi
curl -fsSL https://ollama.com/install.sh | sh

# 4. Ollama-instellingen: alles op de GPU, zuinig met videogeheugen
echo "[4/6] Ollama instellen voor de 7900 XTX..."
if [ -d /etc/systemd/system ] && systemctl list-unit-files 2>/dev/null | grep -q '^ollama.service'; then
  sudo mkdir -p /etc/systemd/system/ollama.service.d
  sudo tee /etc/systemd/system/ollama.service.d/lokale-ai.conf >/dev/null <<'EOF'
[Service]
# Alleen bereikbaar vanaf deze computer
Environment="OLLAMA_HOST=127.0.0.1:11434"
# Minder videogeheugen per woord geheugen, zodat langere gesprekken op de kaart passen
Environment="OLLAMA_FLASH_ATTENTION=1"
Environment="OLLAMA_KV_CACHE_TYPE=q8_0"
# Model 30 minuten in het geheugen houden na het laatste bericht
Environment="OLLAMA_KEEP_ALIVE=30m"
# Eén model tegelijk: het grote model vult de kaart al
Environment="OLLAMA_MAX_LOADED_MODELS=1"
EOF
  sudo systemctl daemon-reload
  sudo systemctl enable ollama >/dev/null 2>&1 || true
  sudo systemctl restart ollama
fi
for i in $(seq 1 30); do
  curl -s http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break
  sleep 1
done
if ! curl -s http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 nohup ollama serve >/tmp/ollama.log 2>&1 &
  sleep 3
fi

# 5. Het model downloaden (16,6 GB)
echo "[5/6] Model downloaden: $MODEL"
echo "      Dit is 16,6 GB en kan even duren. Afbreken en later opnieuw starten mag: hij gaat verder waar hij was."
ollama pull "$MODEL"

# 6. Snelkoppeling in het menu en op het bureaublad
echo "[6/6] Snelkoppeling maken..."
chmod +x "$MAP/start.sh" "$MAP/server.py"
SNELKOPPELING="[Desktop Entry]
Type=Application
Name=Lokale AI
Comment=Chat offline met AI-modellen op je eigen computer
Exec=bash \"$MAP/start.sh\"
Icon=$MAP/web/icoon.svg
Terminal=true
Categories=Utility;"
mkdir -p "$HOME/.local/share/applications"
echo "$SNELKOPPELING" > "$HOME/.local/share/applications/lokale-ai.desktop"
BUREAUBLAD="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
if [ -d "$BUREAUBLAD" ]; then
  echo "$SNELKOPPELING" > "$BUREAUBLAD/lokale-ai.desktop"
  chmod +x "$BUREAUBLAD/lokale-ai.desktop"
  gio set "$BUREAUBLAD/lokale-ai.desktop" metadata::trusted true 2>/dev/null || true
fi

echo ""
echo "=== Klaar! ==="
if [ -n "$HERSTART_NODIG" ]; then
  echo "BELANGRIJK: de AMD-firmware is net geïnstalleerd. Herstart je computer eerst,"
  echo "anders gebruikt het model de videokaart nog niet."
fi
echo "Start Lokale AI via het icoon 'Lokale AI' in je menu of op je bureaublad,"
echo "of in deze map met:  ./start.sh"
echo ""
echo "Controleren of de videokaart gebruikt wordt: stel een vraag en voer dan 'ollama ps' uit."
echo "Daar moet '100% GPU' staan."
