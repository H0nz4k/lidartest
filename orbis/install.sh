#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
[[ $(id -un) == hanz && $HOME == /home/hanz ]] || { echo 'Spusť jako hanz přímo na HUB2.'; exit 1; }
host=${1:-lidar.local}
[[ $host =~ ^[A-Za-z0-9][A-Za-z0-9.-]*$ ]] || exit 2
pi=bird@$host
root=/var/lib/hanzhub/lidar
lib=$HOME/.local/lib/orbis-live
key=$HOME/.ssh/orbis-transfer
if ! /usr/bin/python3 -c 'import numpy,scipy.spatial,scipy.fft'; then sudo apt-get install -y python3-numpy python3-scipy;fi
[[ ! -L "$root" && ! -L "$lib" ]] || exit 2
if [[ ! -d $root ]];then sudo install -d -o hanz -g "$(id -gn)" -m 700 "$root";fi
[[ -O $root && -w $root && $(stat -c %a "$root") == 700 ]] || { echo "Zkontroluj oprávnění $root";exit 2; }
ssh -T "$pi" 'set -e; test "$HOME" = /home/bird; test "$(id -un)" = bird; python3 -V; umask 077; mkdir -p ~/hanzscan-data ~/.ssh ~/.local/lib/orbis-live ~/orbis-live'
mkdir -p "$HOME/.ssh"
if [[ ! -e $key && ! -e $key.pub ]]; then ssh-keygen -q -t ed25519 -N '' -C orbis-transfer -f "$key"; fi
test -f "$key";read -r type pub _ < "$key.pub"
[[ $type == ssh-ed25519 && $pub =~ ^[A-Za-z0-9+/]+=*$ ]] || exit 1
tar -cf - -C live archive.py -C .. check.py | ssh -o StrictHostKeyChecking=yes -T "$pi" 'set -eu; umask 077; cd ~/orbis-live; tar -xf -; python3 -m py_compile archive.py check.py; install -m600 archive.py ~/.local/lib/orbis-live/archive.tmp; mv ~/.local/lib/orbis-live/archive.tmp ~/.local/lib/orbis-live/archive.py'
printf 'restrict,command="/usr/bin/python3 -I /home/bird/.local/lib/orbis-live/archive.py export" %s %s orbis-transfer\n' "$type" "$pub" |
ssh -o StrictHostKeyChecking=yes -T "$pi" 'set -eu;umask 077;IFS= read -r entry;touch ~/.ssh/authorized_keys;grep -Fxq "$entry" ~/.ssh/authorized_keys || printf "\n%s\n" "$entry" >>~/.ssh/authorized_keys'
printf 'STATE 0 0 0\nEND\n' | ssh -T -o StrictHostKeyChecking=yes -oBatchMode=yes -oIdentitiesOnly=yes -i "$key" "$pi" orbis-export | grep -Ex 'END|BUSY'
sudo -v
mkdir -p "$lib"
for item in live/*.py; do install -m600 "$item" "$lib/$(basename "$item").tmp";mv "$lib/$(basename "$item").tmp" "$lib/$(basename "$item")";done
if systemctl is-active --quiet hanzscan-sync.timer;then
  touch "$lib/old.timer";sudo systemctl disable --now hanzscan-sync.timer
fi
if systemctl --user is-active --quiet orbis-processing.service;then
  touch "$lib/old.processing";systemctl --user disable --now orbis-processing.service
fi
printf 'HANZSCAN_HOST=%s\n' "$host" | sudo tee /etc/orbis-garden.conf >/dev/null
sudo install -m644 live/orbis-*.service live/orbis-pull.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now orbis-pull.timer
sudo systemctl start --no-block orbis-pull.service
if [[ ! -s "$lib/garden.npy" ]]; then
    seed=$(find "$root/maps" -maxdepth 1 -type f -name '*HanzScan-01-09-ICP.ply' -print -quit 2>/dev/null || true)
    seed=${2:-$seed}
    if [[ -z "$seed" ]]; then
        echo 'Synchronizace zapnutá. Pro mapu znovu spusť install.sh s adresou skeneru a cestou k HanzScan-01-09-ICP.ply.'
        exit 0
    fi
    python3 seed.py "$seed" "$lib"
fi
sudo systemctl enable orbis-map.service
sudo systemctl restart orbis-map.service
echo 'Synchronizace a skládání mapy zapnuty.'
