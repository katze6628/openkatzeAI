#!/usr/bin/env bash
# Removes OpenKatzeAI from this computer, step by step. It asks before everything that touches your data;
# the answer in [brackets] is what happens when you just press Enter.
#
#   ./uninstall.sh
#
# What install.sh added, and what this script can remove:
#   - the shortcut in the applications menu and on the desktop
#   - the systemd user service (and starting at login), which start.sh creates
#   - your own search engine (SearXNG) in ~/.local/share/openkatzeai
#   - the Ollama settings for OpenKatzeAI (/etc/systemd/system/ollama.service.d/openkatzeai.conf)
#   - your data: conversations, memory, backups, logs (asked, default: keep)
#   - downloaded models (asked, default: keep)
#   - Ollama itself (asked, default: keep; other programs may use it)
# Not removed: packages such as curl, git, bubblewrap or the graphics firmware (other programs use them too),
# and your membership of the 'render' and 'video' groups.
cd "$(dirname "$0")" || exit 1
DIR="$(pwd)"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/openkatzeai"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/openkatzeai"

# ask "question" default(y/n)  ->  returns 0 for yes
ask() {
  local answer hint="[y/N]"
  [ "$2" = "y" ] && hint="[Y/n]"
  read -r -p "$1 $hint " answer || answer=""
  answer="${answer:-$2}"
  case "$answer" in [yY]|[yY][eE][sS]|[jJ]|[jJ][aA]) return 0 ;; *) return 1 ;; esac
}

echo "OpenKatzeAI uninstaller"
echo
if ! ask "Remove OpenKatzeAI from this computer?" n; then
  echo "Nothing was changed."; exit 0
fi

echo
echo "[1] Stopping OpenKatzeAI..."
bash "$DIR/start.sh" --stop >/dev/null 2>&1 || true
UNIT="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/openkatzeai.service"
if [ -f "$UNIT" ]; then
  systemctl --user disable --quiet openkatzeai 2>/dev/null || true
  rm -f "$UNIT"
  systemctl --user daemon-reload 2>/dev/null || true
fi

echo "[2] Removing the shortcuts..."
rm -f "$HOME/.local/share/applications/openkatzeai.desktop"
DESKTOP="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
rm -f "$DESKTOP/openkatzeai.desktop"

echo "[3] Removing your own search engine (SearXNG)..."
rm -rf "$DATA"

echo
data_deleted=""
if ask "[4] Delete your conversations, memory, automatic backups and logs? This cannot be undone." n; then
  rm -rf "$DIR/conversations" "$STATE"
  rm -f "$DIR/memory.md"
  data_deleted=1
  echo "    Deleted."
else
  echo "    Kept: $DIR/conversations, $DIR/memory.md and $STATE"
  echo "    (Tip: first make a backup in Settings > Backup if you want to keep them somewhere else.)"
fi

if command -v ollama >/dev/null 2>&1; then
  echo
  models="$(ollama list 2>/dev/null | awk 'NR > 1 {print $1}')"
  if [ -n "$models" ]; then
    echo "[5] Downloaded models:"
    ollama list 2>/dev/null | awk 'NR > 1 {print "      " $1 "  (" $3 " " $4 ")"}'
    if ask "    Delete these models?" n; then
      for m in $models; do ollama rm "$m" >/dev/null 2>&1 && echo "    Deleted $m"; done
    else
      echo "    Kept."
    fi
  fi

  echo
  if [ -f /etc/systemd/system/ollama.service.d/openkatzeai.conf ]; then
    if ask "[6] Remove the Ollama settings that OpenKatzeAI added (one model at a time, faster memory use)? Needs your password." y; then
      sudo rm -f /etc/systemd/system/ollama.service.d/openkatzeai.conf
      sudo rmdir /etc/systemd/system/ollama.service.d 2>/dev/null || true
      sudo systemctl daemon-reload && sudo systemctl restart ollama 2>/dev/null || true
      echo "    Removed."
    fi
  fi

  echo
  if ask "[7] Also uninstall Ollama itself? Other programs may use it. Needs your password." n; then
    # The steps from Ollama's own documentation (docs.ollama.com/linux, "Uninstall").
    bin="$(command -v ollama)"
    sudo systemctl stop ollama 2>/dev/null || true
    sudo systemctl disable ollama 2>/dev/null || true
    sudo rm -f /etc/systemd/system/ollama.service
    sudo rm -rf /etc/systemd/system/ollama.service.d
    lib="$(dirname "$(dirname "$bin")")/lib/ollama"
    [ -d "$lib" ] && sudo rm -rf "$lib"
    sudo rm -f "$bin"
    sudo userdel ollama 2>/dev/null || true
    sudo groupdel ollama 2>/dev/null || true
    sudo rm -rf /usr/share/ollama
    sudo systemctl daemon-reload 2>/dev/null || true
    echo "    Ollama is uninstalled (with all its models)."
  fi
fi

echo
if [ -n "$data_deleted" ]; then
  if ask "[8] Finally, delete the program folder $DIR itself?" n; then
    cd / && rm -rf "$DIR"
    echo "OpenKatzeAI is completely removed."
    exit 0
  fi
fi
echo "Done. The program folder is still here: $DIR"
if [ -z "$data_deleted" ]; then
  echo "It also holds your conversations. Delete the folder yourself once you no longer need them."
fi
echo "To install OpenKatzeAI again later: ./install.sh"
