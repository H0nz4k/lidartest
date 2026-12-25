#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
target=$HOME/orbis-live
[[ $(id -un) == bird && -f ../hanzscan/scripts/start-rpi-v12.sh ]] || exit 2
mkdir -p "$target/repo/hanzscan"
for dir in scripts tools web; do cp -r "../hanzscan/$dir" "$target/repo/hanzscan/"; done
install -m600 check.py pi.sh "$target/"
python3 -m zipapp panel -c -o "$target/panel.tmp"
mv "$target/panel.tmp" "$target/Orbis-Panel-1.2.0.pyz"
bash "$target/pi.sh" panel
if systemctl --user is-active --quiet orbis-monitor; then
    bash "$target/pi.sh" scan --verified-360 "$@"
fi
