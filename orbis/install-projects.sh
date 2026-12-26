#!/usr/bin/env bash
# HUB2 only. Never rewrite scanner data, old poses or the original garden seed.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
[[ $(id -un) == hanz && $HOME == /home/hanz ]] || exit 2
root=/var/lib/hanzhub/lidar
lib=$HOME/.local/lib/orbis-live
[[ -s $lib/garden.npy && -d $root/.orbis && -w $root/.orbis ]] || { echo 'Chybí původní instalace zahrady.';exit 1; }
python3 -I install-domain.py
python3 -c 'import numpy,scipy'
python3 -m py_compile live/{map,align,archive}.py potree/{build,convert,status}.py
systemctl is-active --quiet orbis-pull.timer
sudo -v
backup=$(mktemp -d "$HOME/orbis-backup.XXXXXXXX")
cp -p "$lib/"{map,align,archive}.py "$backup/"
echo "Záloha $backup"
sudo systemctl stop orbis-map.service
restore(){
    trap - ERR
    cp -p "$backup/"{map,align,archive}.py "$lib/"
    sudo systemctl restart orbis-map.service
    echo "Instalace mapování selhala, původní kód obnoven."
    exit 1
}
trap restore ERR
for f in map.json live.json assignments.json projects.json; do
    if [[ -f $root/.orbis/$f ]];then cp -p "$root/.orbis/$f" "$backup/";fi
done
for file in map.py align.py archive.py; do
    install -m600 "live/$file" "$lib/$file.new"
    mv "$lib/$file.new" "$lib/$file"
done
sudo systemctl start orbis-map.service
for i in {1..30}; do
    if [[ -s $root/.orbis/projects.json ]];then break;fi
    sleep 1
done
sleep 1
test -s "$root/.orbis/projects.json"
systemctl is-active --quiet orbis-map.service
trap - ERR
bash install-potree.sh "$@"
python3 - <<'PY'
import json
from pathlib import Path
base=Path('/var/lib/hanzhub/lidar/.orbis')
for key,ids in json.loads((base/'projects.json').read_text()).items():
    path=base/'potree'
    if key!='garden':path=path/'p'/key
    state=json.loads((path/'status.json').read_text())
    assert state['project']==key
    print(key,len(ids),'skenů, v Potree',state['stations'],'stanovišť')
PY
echo 'ORBIS 1.3.0 · https://hanzhub.cz/lidar · Projekty'
