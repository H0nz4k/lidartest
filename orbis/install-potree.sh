#!/usr/bin/env bash
# Run as the dashboard archive owner, never as root.
set -euo pipefail
cd "$(dirname "$0")"
[[ $(id -un) == hanz && $HOME == /home/hanz ]] || { echo 'Spusť jako hanz přímo na HUB2.'; exit 1; }
python3 -I install-domain.py
nice -n 10 python3 potree/build.py "${1:-$HOME/HanzScan-01-09-ICP.ply}"
sudo /usr/bin/python3 -I install-domain.py --apply
python3 - <<'PY'
from urllib.request import urlopen
import json
with urlopen('http://127.0.0.1:4001/lidar/zahrada/',timeout=10) as r:
    assert b'viewer.js' in r.read()
    base=r.url.rsplit('/',1)[0]+'/'
with urlopen(base+'cloud.js',timeout=10) as r:
    meta=json.load(r)
with urlopen(base+'data/r/r.hrc',timeout=10) as r:
    buf=r.read()
    if len(buf)%5 or sum(int.from_bytes(buf[i+1:i+5],'little') for i in range(0,len(buf),5))!=meta['points']:
        raise SystemExit('Nesouhlasí počet bodů')
print('Potree na HUB2:',meta['points'],'bodů,',meta['stations'],'stanovišť')
print('https://hanzhub.cz/lidar/zahrada/')
PY
