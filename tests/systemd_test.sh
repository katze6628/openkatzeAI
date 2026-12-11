#!/usr/bin/env bash
# Tests OpenKatzeAI as a systemd user service, with a real systemd (run on GitHub, where one is available).
# Needs: a running user manager (loginctl enable-linger), a fake ollama command on PATH and the fake Ollama
# server on port 11434. Exits 1 at the first failure.
set -u
cd "$(dirname "$0")/.." || exit 1
fail() { echo "FAIL $1"; journalctl --user -u openkatzeai --no-pager | tail -20; exit 1; }
ok() { echo "PASS $1"; }
export OPENKATZEAI_NO_BROWSER=1
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/openkatzeai"
UNIT="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/openkatzeai.service"
up() { curl -s --max-time 2 http://127.0.0.1:3210/icon.svg | grep -q "<svg"; }
wait_for() { for _ in $(seq 1 50); do "$@" && return 0; sleep 0.2; done; return 1; }
main_pid() { systemctl --user show -p MainPID --value openkatzeai; }

systemctl --user show-environment >/dev/null || fail "no systemd user manager"

./start.sh >/dev/null || fail "start"
[ -f "$UNIT" ] && ok "start.sh writes the service file" || fail "service file"
systemctl --user is-active --quiet openkatzeai && up && ok "runs as a systemd user service" || fail "service active"

pid="$(main_pid)"
kill -9 "$pid"
sleep 4
wait_for up && [ "$(main_pid)" != "$pid" ] && [ "$(main_pid)" != 0 ] && ok "restarted automatically after a crash" || fail "restart after crash"

token="$(cat "$STATE/secret")"
curl -s -X POST -H "X-Token: $token" -H "Content-Type: application/json" http://127.0.0.1:3210/app/quit >/dev/null
sleep 4
! systemctl --user is-active --quiet openkatzeai && ! up && ok "Stop OpenKatzeAI in the app stays stopped (no restart)" || fail "quit restarted"

./start.sh >/dev/null && wait_for up && ok "starts again" || fail "start again"
[ "$(curl -s -H "X-Token: $token" http://127.0.0.1:3210/app/autostart)" = '{"available": true, "on": false}' ] && ok "app sees the service, start at login off" || fail "autostart status"
curl -s -X POST -H "X-Token: $token" -H "Content-Type: application/json" -d '{"on": true}' http://127.0.0.1:3210/app/autostart >/dev/null
systemctl --user is-enabled --quiet openkatzeai && ok "the app switches start at login on" || fail "enable from app"
[ "$(./start.sh --autostart)" = "on" ] && ./start.sh --autostart off >/dev/null && ! systemctl --user is-enabled --quiet openkatzeai && ok "start.sh --autostart off" || fail "autostart off"
journalctl --user -u openkatzeai --no-pager | grep -q "OpenKatzeAI is running" && ok "messages go to the journal" || fail "journal"

./start.sh --stop >/dev/null
! systemctl --user is-active --quiet openkatzeai && ! up && ok "start.sh --stop stops the service" || fail "stop"
./start.sh --restart >/dev/null && wait_for up && ok "start.sh --restart" || fail "restart"
./start.sh --stop >/dev/null
echo "all systemd checks passed"
