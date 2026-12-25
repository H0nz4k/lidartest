#!/usr/bin/env bash
# Stage for the next boot. Never start, stop, or move the motor here.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
lib="$HOME/.local/lib/orbis"
root="$lib/scanner-v120/hanzscan"
unit="$HOME/.config/systemd/user/orbis-scan.service"
extra=()
if grep -Fq "ExecStart=/bin/bash $root/scripts/start-orbis-hub-uart-hold.sh --verified-360" "$unit"; then
    extra=(--defer)
    name=orbis_hub_hold_server.py
    launcher=start-orbis-hub-uart-hold.sh
    old=f2e771bc814997efb12f90bf53ad89899b246d8f87b6ef4b3de1c3143f7faa49
elif grep -Fq "ExecStart=/bin/bash $root/scripts/start-orbis-uart-hold.sh --verified-360" "$unit"; then
    name=orbis_hold_server.py
    launcher=start-orbis-uart-hold.sh
    old=048c77aaf0db2ff5e19f939d507bc0f20400e70e663fb8f3a134afad4978fdeb
else
    echo 'Nenalezena instalace ORBIS UART HOLD 360. Nic nezměněno.' >&2
    exit 1
fi
tmp=$(mktemp -d "$lib/.hold.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/hanzscan"/{tools,scripts,web}
for file in tools/rpi_scan_server.py scripts/start-rpi-v12.sh web/rpi.html; do
    cp "$root/$file" "$tmp/hanzscan/$file"
done
python3 -m zipapp panel -c -o "$tmp/panel.pyz"
python3 "$tmp/panel.pyz" --prepare "$tmp" --serial /dev/serial0 --hold "${extra[@]}"
cmp "$tmp/hanzscan/scripts/$launcher" "$root/scripts/$launcher"
src="$tmp/hanzscan/tools/$name"
dest="$root/tools/$name"
python3 -m py_compile "$src"
if ! cmp -s "$src" "$dest"; then
    echo "$old  $dest" | sha256sum -c - || { echo 'Neznámá verze serveru. Nic nezměněno.' >&2; exit 1; }
fi
python3 - <<'PY'
import json,urllib.request
with urllib.request.urlopen('http://127.0.0.1:8768/api/status',timeout=3) as r:
    s=json.load(r)
if not (s.get('state') in ('idle','complete','ready') and s.get('hold') and s.get('turntable_available') and not s.get('error')):
    raise SystemExit('Vyžadován klidový stav s aktivním HOLD. Nic nezměněno.')
PY
backup=$(mktemp -d "$HOME/orbis-backup.XXXXXXXX")
cp -p "$dest" "$lib/panel.pyz" "$backup/"
echo "Záloha $backup"
mv -f "$src" "$dest"
mv -f "$tmp/panel.pyz" "$lib/panel.pyz"
echo 'ORBIS 1.2.3 připraven pro příští start.'
