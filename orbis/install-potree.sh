#!/usr/bin/env bash
# Run as the dashboard archive owner, never as root.
set -euo pipefail
cd "$(dirname "$0")"
[[ $(id -un) == hanz && $HOME == /home/hanz ]] || { echo 'Spusť jako hanz přímo na HUB2.'; exit 1; }
python3 -I install-domain.py
runtime="$HOME/.local/lib/orbis-potree"
seed="$HOME/HanzScan-01-09-ICP.ply"
if [[ -f "$runtime/seed.txt" ]]; then seed=$(cat "$runtime/seed.txt"); fi
seed=$(realpath -m "${1:-$seed}")
nice -n 10 python3 potree/build.py "$seed"
test -s /var/lib/hanzhub/lidar/.orbis/potree/active || nice -n 10 python3 potree/build.py "$seed"
test -s /var/lib/hanzhub/lidar/.orbis/potree/active
sudo /usr/bin/python3 -I install-domain.py --apply
python3 - <<'PY'
from urllib.request import urlopen
import json
with urlopen('http://127.0.0.1:4001/lidar/zahrada/',timeout=10) as r:
    assert b'viewer.js' in r.read()
    base=r.url.rsplit('/',1)[0]+'/'
with urlopen('http://127.0.0.1:4001/lidar/zahrada/status.json',timeout=10) as r:
    assert 'scans' in json.load(r)
with urlopen('http://127.0.0.1:4001/living-glass/?orbis=1',timeout=10) as r:
    assert b'id="ob-open"' in r.read()
with urlopen(base+'cloud.js',timeout=10) as r:
    meta=json.load(r)
with urlopen(base+'data/r/r.hrc',timeout=10) as r:
    buf=r.read()
    if len(buf)%5 or sum(int.from_bytes(buf[i+1:i+5],'little') for i in range(0,len(buf),5))!=meta['points']:
        raise SystemExit('Nesouhlasí počet bodů')
print('Potree na HUB2:',meta['points'],'bodů,',meta['stations'],'stanovišť')
print('https://hanzhub.cz/lidar/zahrada/')
PY
install -d -m 700 "$runtime"
for file in build.py convert.py status.py viewer.js index.html; do
    install -m 600 "potree/$file" "$runtime/$file.tmp"
    mv "$runtime/$file.tmp" "$runtime/$file"
done
printf '%s' "$seed" > "$runtime/seed.txt.tmp"
mv "$runtime/seed.txt.tmp" "$runtime/seed.txt"
sudo install -m 644 potree/orbis-potree.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now orbis-potree.timer
sudo systemctl start orbis-potree.service
for unit in orbis-pull.timer orbis-map.service orbis-potree.timer; do
    printf '%s  ' "$unit"
    systemctl is-active "$unit" || true
done
python3 potree/status.py
