#!/usr/bin/env bash
# Run as the normal ORBIS user. Stage only, never restart an active panel.
set -euo pipefail
cd "$(dirname "$0")"
lib="$HOME/.local/lib/orbis"
unit=/etc/systemd/system/orbis-splash.service
[[ $EUID != 0 && $HOME =~ ^/home/[a-zA-Z0-9._-]+$ && -f $lib/panel.pyz ]] || {
    echo 'Spusť pod účtem s nainstalovaným panelem ORBIS.' >&2; exit 1; }
systemctl --user is-enabled --quiet orbis-panel.service || {
    echo 'Chybí automatické spuštění orbis-panel.service.' >&2; exit 1; }
tmp=$(mktemp -d "$lib/.splash.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -m zipapp panel -c -o "$tmp/panel.pyz"
/usr/bin/python3 -I "$tmp/panel.pyz" --version
/usr/bin/python3 -I -c 'import lgpio,spidev,gpiozero,PIL'
cat > "$tmp/orbis-splash.service" <<EOF
[Unit]
Description=ORBIS early SPI display
DefaultDependencies=no
After=local-fs.target systemd-udev-trigger.service
Before=basic.target shutdown.target
Conflicts=shutdown.target
RequiresMountsFor=$lib

[Service]
Type=simple
User=$(id -u)
Group=$(id -g)
WorkingDirectory=$lib
ExecStart=/usr/bin/python3 -I $lib/panel.pyz --splash
NoNewPrivileges=yes
RuntimeMaxSec=50
TimeoutStopSec=2

[Install]
WantedBy=basic.target
EOF
if [[ -e $unit ]] && ! cmp -s "$tmp/orbis-splash.service" "$unit"; then
    echo "Existuje jiná služba $unit. Nic nezměněno." >&2; exit 1
fi
sudo -v
backup=$(mktemp -d "$HOME/orbis-panel-backup.XXXXXXXX")
cp -p "$lib/panel.pyz" "$backup/"
echo "Záloha $backup/panel.pyz"
sudo install -m 0644 "$tmp/orbis-splash.service" "$unit"
mv -f "$tmp/panel.pyz" "$lib/panel.pyz"
sudo systemctl daemon-reload
sudo systemctl enable orbis-splash.service
echo 'ORBIS 1.2.6 připraven pro příští start. Server a motor beze změny.'
