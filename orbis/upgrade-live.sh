#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
[[ $(id -un) == hanz && $HOME == /home/hanz ]] || { echo 'Spusť jako hanz přímo na HUB2.'; exit 1; }
root=/var/lib/hanzhub/lidar
lib=$HOME/.local/lib/orbis-live
runtime=/opt/hanzhub/dashboard/runtime-abd6f63
unit=hanzhub-dashboard2.service
systemctl is-active --quiet orbis-pull.timer || { echo 'Nejprve nastav synchronizaci pomocí install.sh.';exit 1; }
seed=${1:-$HOME/HanzScan-01-09-ICP.ply}
if [[ ! -f $seed ]];then seed=$(find "$root/maps" -maxdepth 1 -name '*HanzScan-01-09-ICP.ply' -type f -print -quit 2>/dev/null || true);fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 dashboard/prepare.py "$runtime" "$tmp" "$seed"
if [[ ! -s "$lib/garden.npy" && -f "$seed" ]];then
 python3 seed.py "$seed" "$tmp"
 install -m600 "$tmp/garden.npy" "$lib/garden.npy.tmp"
 mv "$lib/garden.npy.tmp" "$lib/garden.npy"
fi
mkdir -p "$root/.orbis"
if [[ -f $tmp/stations.json ]];then
 install -m600 "$tmp/stations.json" "$root/.orbis/stations.tmp"
 mv "$root/.orbis/stations.tmp" "$root/.orbis/stations.json"
fi
sudo -v
backup=$(mktemp -d "$HOME/orbis-backup.XXXXXXXX")
cp "$lib/align.py" "$lib/map.py" "$lib/archive.py" "$backup/"
web=0
for f in dashboard_lidar.py dashboard-lidar.js;do
 if [[ -f $tmp/$f ]];then cp "$runtime/$f" "$backup/";web=1;fi
done
echo "Záloha $backup"
rollback(){
 trap - ERR
 set +e
 for f in map.py archive.py align.py;do cp "$backup/$f" "$lib/$f";done
 for f in dashboard_lidar.py dashboard-lidar.js;do
  if [[ -f $backup/$f ]];then sudo install -m644 "$backup/$f" "$runtime/$f";fi
 done
 if ((web));then sudo systemctl restart "$unit";fi
 if [[ -s $lib/garden.npy ]];then sudo systemctl restart orbis-map.service;fi
 echo 'Aktualizace selhala, proběhl pokus o obnovu ze zálohy.' >&2
 exit 1
}
trap rollback ERR
for f in map.py archive.py align.py;do
 install -m600 "live/$f" "$lib/$f.new"
 mv "$lib/$f.new" "$lib/$f"
done
if ((web));then
 for f in dashboard_lidar.py dashboard-lidar.js;do
  if [[ -f $tmp/$f ]];then
   sudo install -m644 "$tmp/$f" "$runtime/$f.new"
   sudo mv "$runtime/$f.new" "$runtime/$f"
  fi
 done
 sudo systemctl restart "$unit"
 sleep 3
fi
systemctl is-active --quiet "$unit"
if [[ -s $lib/garden.npy ]];then
 sudo systemctl enable orbis-map.service
 sudo systemctl restart orbis-map.service
 sleep 3
 systemctl is-active --quiet orbis-map.service
 echo 'Služba mapy běží.'
else
 echo 'Chybí podklad. Ulož HanzScan-01-09-ICP.ply do /home/hanz a spusť upgrade-live.sh znovu.'
fi
echo 'HanzHub → LiDAR → Složená mapa nebo Dopasovat sken. Obnov stránku Ctrl+F5.'
