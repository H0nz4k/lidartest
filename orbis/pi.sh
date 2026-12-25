#!/bin/bash
set -euo pipefail
umask 077
cd "$HOME/orbis-live"
[[ $(id -un) == bird ]] || exit 2
app="$PWD/Orbis-Panel-1.2.0.pyz"
repo="$HOME/orbis-live/repo"
unitdir="$HOME/.config/systemd/user"
pilot=orbis-monitor.service
case "${1:-panel}" in
panel)
    python3 "$app" --install-panel
    loginctl show-user "$USER" -p Linger|grep -qx Linger=yes || sudo loginctl enable-linger "$USER"
    if curl -fsS --max-time 2 http://127.0.0.1:8768/api/status >/dev/null 2>&1; then
        python3 check.py;exit
    fi
    if systemctl --user is-enabled --quiet orbis-scan.service 2>/dev/null;then echo 'Server je už nakonfigurovaný. Zkontroluj orbis-scan.';exit 1;fi
    python3 check.py
    test -f "$repo/hanzscan/tools/rpi_scan_server.py"
    if [[ ! -e "$unitdir/$pilot" ]];then
        cat > "$unitdir/$pilot" <<'UNIT'
[Unit]
Description=ORBIS sensors only
[Service]
WorkingDirectory=%h/orbis-live/repo
ExecStart=/usr/bin/python3 -u hanzscan/tools/rpi_scan_server.py --host 127.0.0.1 --serial /dev/serial0 --imu
Restart=on-failure
RestartSec=5
[Install]
WantedBy=default.target
UNIT
    fi
    systemctl --user daemon-reload
    systemctl --user enable --now "$pilot"
    sleep 5
    python3 check.py
    echo 'LCD a data OK, pohon není povolen. Pro terénní snímání pokračuj podle návodu.'
    ;;
scan)
    shift
    [[ ${1:-} == --verified-360 ]] || { echo 'Chybí --verified-360';exit 2; }
    systemctl --user is-active --quiet "$pilot" || { echo 'Nejdřív spusť režim panel.';exit 2; }
    python3 check.py
    python3 - <<'PY'
from check import status
s=status()
if s['motion'] or s['state']!='idle' or not s['lidar']:raise SystemExit('Neplatný stav monitoru')
PY
    printf 'Připraveno pro %s\n' "$*"
    read -rp 'Ověřil jsi kroky, volnou osu bez kabelů a dostupný vypínač VMOT? Pro zapnutí HOLD napiš ANO: ' ok
    [[ $ok == ANO ]] || exit 2
    dest="$HOME/.local/lib/orbis/scanner-v120"
    mkdir -p "$dest/hanzscan"
    for dir in tools scripts web;do cp -r "$repo/hanzscan/$dir" "$dest/hanzscan/";done
    extra=()
    if [[ -f "$HOME/orbis-live/defer.enabled" ]];then extra+=(--defer);fi
    python3 "$app" --prepare "$dest" --serial /dev/serial0 --hold "${extra[@]}" --boot "$@"
    systemctl --user disable --now "$pilot"
    if ! systemctl --user start orbis-scan.service;then
        journalctl --user -u orbis-scan -n 18 --no-pager
        tail -n 10 ~/hanzscan.log || true
        systemctl --user disable --now orbis-scan
        systemctl --user enable --now "$pilot"
        exit 1
    fi
    python3 check.py
    ;;
*) exit 2;;
esac
