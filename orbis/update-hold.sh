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
    previous_server=6ffa5a540a0ed4f766db51e4e0825fece837cf10b1443fd84f45236ecd9b9ae0
    v131=81748c7534b31ba709b7a7f1736991dab4150540c33ff047549feb09ac42591d
    web1=37d73cbe80c33204d17ee0f3fed8fbe7a26fa50307c8e553d2c7c5a63b19fb80
    v130=eb65774aa247cc25023c66620b30f6f106eb03ab38fde650cc15e50e3c192754
    extra=(--defer)
    v46=5f97e3af31898c7ced6d2e8eadbbf138ec5d271b6a8d923378600a03066b80da
    v46guard=a2cabd250df35330b7258ef96afd4f4a76809caf831cdd2ac8e2cc01b5203272
    name=orbis_hub_hold_server.py
    launcher=start-orbis-hub-uart-hold.sh
    v125=51fdcec81402da24adb2e706b458d31b14abc82c754478db24d7f40ea5b0c10b
    v124=7569f5a250451249eda0650dbe2d3c593652bf1a411e8ab513aabfdf706e4d24
    v123=6556a969f266b260699ce2d0475dd4a2d9195f89159c07429ee7b867fd8f6800
    old=f2e771bc814997efb12f90bf53ad89899b246d8f87b6ef4b3de1c3143f7faa49
elif grep -Fq "ExecStart=/bin/bash $root/scripts/start-orbis-uart-hold.sh --verified-360" "$unit"; then
    previous_server=7b7e2ef33e9ba63e182919720671b32ac795b28c67454c731c0fed649c69cf26
    v131=6375a6789c3b66cbbbe0ea0706779dcefb6f0afd0df0057b95bc10c7e3e5fb62
    web1=5e47d84db8a251926be2f6e7fb59374dc53207e9eba18a96b1406b0f22f566be
    v130=d4811c93c82db48d89e959496953b84e4b179a2f55812161eae88d73fcfcd471
    v46=5f97e3af31898c7ced6d2e8eadbbf138ec5d271b6a8d923378600a03066b80da
    v46guard=a2cabd250df35330b7258ef96afd4f4a76809caf831cdd2ac8e2cc01b5203272
    name=orbis_hold_server.py
    launcher=start-orbis-uart-hold.sh
    v125=6cf77e5e45748e056edb8254517f9768451ca7dc6cf482842655925a5cbec91c
    v124=a06147320245342a267158ed8a7a905429f1c9ad690333cc7404ab5aff9f5306
    v123=f5c2b92600609c62b260a56333d16ede31f62ba924dc5481bd009567e6f5b315
    old=048c77aaf0db2ff5e19f939d507bc0f20400e70e663fb8f3a134afad4978fdeb
else
    echo 'Nenalezena instalace ORBIS UART HOLD 360. Nic nezměněno.' >&2
    exit 1
fi
tmp=$(mktemp -d "$lib/.hold.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/hanzscan"/{tools,scripts,web}
files=(rpi_scan_server.py native_step.py dma_step.py turntable.py step_native.c)
declare -A previous=(
    [step_native.c]=3daff2d6e86f606ed374e9ca1bffe2a616a4879f79b855ad7539e264853a33ae
    [dma_step.py]=d991b7277fd8fb73a4672679602eaf7c99114898ec978e33d0ab58e4b67bb73b
    [rpi_scan_server.py]=3d62d4632898eda6e4959497d7333074a88e5e92627636b367f330437168eec7
)
declare -A v460=(
    [native_step.py]=bdc749fe1c61777c46835f0ac9c67b43e8d69f1960fbc462333da59e2eb791db
    [step_native.c]=2965529686d2b6fb0728874539e4f4c057a7be02734d16f037546d00d18facb5
    [rpi_scan_server.py]=0d3604700a4b0ece1dec77f86e9abd5930df24ae32be05abf73959e19d848803
)
declare -A known=(
    [rpi_scan_server.py]=04f07aad70977a6de686676c609b0f127096508a95ff84aeb214b17a93ced661
    [native_step.py]=69d1eeee2f5ca86fa7c528bfbffbe7be1a11f577ffb246772f49f6d36ec5ac00
    [dma_step.py]=c6f851a2341d17768a1d4dc317f48ed8929865b97e39bc9fca8500eb4c258823
    [turntable.py]=312a873cd1511e40e5ed6d8ebb2d74b2471a408f8646ead2152c8f717c062c58
    [step_native.c]=a36f94c1a5a40d1061626f5447acaf8218c26fd0bf1e7c494c5d4c76e987be5a
)
for f in "${files[@]}"; do
    if ! cmp -s "../hanzscan/tools/$f" "$root/tools/$f"; then
        echo "${v460[$f]:-none}  $root/tools/$f" | sha256sum -c --status - 2>/dev/null || echo "${previous[$f]:-none}  $root/tools/$f" | sha256sum -c --status - 2>/dev/null || echo "${known[$f]}  $root/tools/$f" | sha256sum -c - || { echo "Lokálně změněný $f. Nic nezměněno."; exit 1; }
    fi
    cp "../hanzscan/tools/$f" "$tmp/hanzscan/tools/"
done
gcc -O2 -Wall -Wextra -std=c11 -fPIC -shared "$tmp/hanzscan/tools/step_native.c" -o "$tmp/step.so"
for file in scripts/start-rpi-v12.sh web/rpi.html; do
    cp "$root/$file" "$tmp/hanzscan/$file"
done
python3 -m zipapp panel -c -o "$tmp/panel.pyz"
python3 "$tmp/panel.pyz" --prepare "$tmp" --serial /dev/serial0 --hold "${extra[@]}"
cmp "$tmp/hanzscan/scripts/$launcher" "$root/scripts/$launcher"
src="$tmp/hanzscan/tools/$name"
dest="$root/tools/$name"
python3 -m py_compile "$tmp"/hanzscan/tools/*.py
if ! cmp -s "$src" "$dest"; then
    panel131=b672f734bb238d9022de7a8725139a7888dcf5484981bcf5e3f9219f4b0814ac
    echo "$panel131  $dest" | sha256sum -c --status - || echo "$v46  $dest" | sha256sum -c --status - || echo "$previous_server  $dest" | sha256sum -c --status - || echo "$v131  $dest" | sha256sum -c --status - || echo "$web1  $dest" | sha256sum -c --status - || echo "$v130  $dest" | sha256sum -c --status - || echo "$v125  $dest" | sha256sum -c --status - || echo "$v124  $dest" | sha256sum -c --status - || echo "$v123  $dest" | sha256sum -c --status - || echo "$old  $dest" | sha256sum -c - || { echo 'Neznámá verze serveru. Nic nezměněno.' >&2; exit 1; }
fi
python3 status-web.py "$root/web/rpi.html" "$tmp/status.html"
python3 project-web.py "$tmp/status.html" "$tmp/rpi.html"
python3 web-icon.py --staged "$tmp/rpi.html"
python3 -m py_compile live/archive.py
transfer="$HOME/.local/lib/orbis-live/archive.py"
python3 - "${1:-}" <<'PY'
import json,sys,time,urllib.request
wait=sys.argv[1]=='--wait'
deadline=time.monotonic()+1800
while True:
    with urllib.request.urlopen('http://127.0.0.1:8768/api/status',timeout=4) as r:
        s=json.load(r)
    state=s.get('state')
    phase=s.get('processing')
    print(time.strftime('%H:%M:%S'), 'Stav:',state,'| Zpracování:',phase or '—',
          '| HOLD:',s.get('hold'),'| 360°:',s.get('turntable_available'),'| Chyba:',s.get('error') or '—',flush=True)
    if s.get('error'):raise SystemExit('Server hlásí chybu. Nic nezměněno.')
    if state=='saving' or (phase and state in ('idle','ready','complete')):
        if wait and time.monotonic()<deadline:
            time.sleep(10)
            continue
        raise SystemExit('Probíhá ukládání nebo zpracování. Nic nezměněno.')
    if state not in ('idle','complete','ready'):raise SystemExit('Server není v klidu. Nic nezměněno.')
    if not s.get('turntable_available'):raise SystemExit('Není dostupný režim 360°. Nic nezměněno.')
    if not s.get('hold') and not (s.get('encoder_hold') and (s.get('gpio') or {}).get('ok')):
        raise SystemExit('Neověřený stav pohonu. Nic nezměněno.')
    break
PY
backup=$(mktemp -d "$HOME/orbis-backup.XXXXXXXX")
cp -p "$dest" "$root/web/rpi.html" "$lib/panel.pyz" "$backup/"
for f in "${files[@]}"; do cp -p "$root/tools/$f" "$backup/"; done
if [[ -f $transfer ]]; then
    cp -p "$transfer" "$backup/archive.py"
    install -m600 live/archive.py "$transfer.tmp"
    mv "$transfer.tmp" "$transfer"
fi
echo "Záloha $backup"
for f in "${files[@]}"; do
    mv -f "$tmp/hanzscan/tools/$f" "$root/tools/$f"
done
mv -f "$tmp/rpi.html" "$root/web/rpi.html"
mv -f "$src" "$dest"
mv -f "$tmp/panel.pyz" "$lib/panel.pyz"
echo 'ORBIS · Zpracování na MSI nebo HUB2 připraveno pro příští start.'
