#!/usr/bin/env bash
# Explicitly for the tested Pi 3B+ setup with manual clearance, no NC switches.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
usage() {
    echo 'Ověř volnou dráhu a vypínač VMOT. Zvol --verified-travel (180°) nebo --verified-360 (jen volná točna bez kabelů přes osu).' >&2
    echo 'Volby: [--dma pouze pro točnu] [--reverse] [--steps-per-rev 3200] [--pivot X Y Z v metrech] [--hall-index pouze pro točnu]' >&2
    exit 2
}
profile=${1:-}
extra=()
engine=C
case "$profile" in
    --verified-travel) label="tam a zpět" ;;
    --verified-360) label="točna 360°"; extra+=(--verified-360) ;;
    *) usage ;;
esac
shift
while (($#)); do
    case "$1" in
        --dma) [[ $profile == --verified-360 ]] || usage; engine=DMA ;;
        --reverse) extra+=("$1") ;;
        --hall-index) [[ $profile == --verified-360 ]] || usage; extra+=("$1") ;;
        --pivot)
            (( $# >= 4 )) || usage
            python3 -c 'import sys; sys.exit(0 if all(abs(float(v))<=2 for v in sys.argv[1:]) else 1)' "$2" "$3" "$4" 2>/dev/null || usage
            for value in "$2" "$3" "$4"; do
                [[ $value =~ ^-?([0-9]+([.][0-9]+)?|[.][0-9]+)$ ]] || usage
            done
            extra+=("$1" "$2" "$3" "$4"); shift 3 ;;
        --steps-per-rev)
            [[ ${2:-} =~ ^[1-9][0-9]{2,5}$ ]] || usage
            (( $2 >= 200 && $2 <= 100000 )) || usage
            extra+=("$1" "$2"); shift ;;
        *) usage ;;
    esac
    shift
done
cache="${HOME}/.cache/hanzscan"
mkdir -p "$cache"
exec 9>"$cache/launch.lock"
flock -n 9 || { echo "Spuštění už probíhá."; exit 1; }
pidfile="$HOME/hanzscan.pid"
log="$HOME/hanzscan.log"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -c 'import scipy.spatial, numpy, gpiozero, serial, smbus, sqlite3'
[[ -r /dev/ttyUSB0 && -w /dev/ttyUSB0 && -r /dev/gpiochip0 ]] || {
    echo "Zkontroluj /dev/ttyUSB0 a přístup ke GPIO."; exit 1; }
if [[ $engine == DMA ]]; then
    timeout 5 python3 hanzscan/tools/dma_step.py || {
        echo "Po dokončení skenu vypni VMOT a spusť bash hanzscan/scripts/setup-dma.sh" >&2
        exit 1
    }
    backend=(--dma)
else
    tmp=$(mktemp "$cache/step.XXXXXXXX")
    trap 'rm -f -- "$tmp"' EXIT
    gcc -O2 -Wall -Wextra -std=c11 -fPIC -shared hanzscan/tools/step_native.c -o "$tmp"
    python3 -c 'import ctypes,sys;ctypes.CDLL(sys.argv[1])' "$tmp"
    backend=(--native-step "$cache/step.so")
fi
status() {
    python3 - <<'PY'
import json,urllib.request
with urllib.request.urlopen("http://127.0.0.1:8768/api/status",timeout=2) as r:
    s=json.load(r)
print(s["state"],s.get("step_engine","old"),s.get("gpio",{}).get("ok",False))
PY
}
if [[ -s "$pidfile" ]]; then
    old=$(cat "$pidfile")
    if [[ $old =~ ^[1-9][0-9]*$ ]] && kill -0 "$old" 2>/dev/null; then
        if ! grep -azEq '(^|/)hanzscan/tools/rpi_scan_server\.py$' "/proc/$old/cmdline" ||
           [[ $(readlink "/proc/$old/cwd") != "$PWD" ]]; then
            echo "PID nepatří tomuto HanzScanu. Proces nechávám běžet."; exit 1
        fi
        previous=$(status) || { echo "Stav staré verze nelze ověřit."; exit 1; }
        case ${previous%% *} in
            idle|complete|stopped|ready|error) ;;
            *) echo "Sken nebo zpracování ještě běží. Počkej na dokončení."; exit 1 ;;
        esac
        kill -TERM "$old"
        for ((i=0;i<60;i++)); do
            kill -0 "$old" 2>/dev/null || break
            sleep .2
        done
        if kill -0 "$old" 2>/dev/null; then echo "Původní proces ještě běží."; exit 1; fi
    fi
fi
python3 - <<'PY'
import socket
with socket.socket() as sock:
    sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    sock.bind(("0.0.0.0",8768))
PY
if [[ $engine == C ]]; then mv "$tmp" "$cache/step.so"; fi
nohup python3 -u hanzscan/tools/rpi_scan_server.py --host 0.0.0.0 \
    --serial /dev/ttyUSB0 --imu --rgb --allow-motion --bench-test \
    --verified-travel --max-angle 180 --theta-zero 103 \
    "${backend[@]}" "${extra[@]}" >>"$log" 2>&1 </dev/null 9>&- &
pid=$!
echo "$pid" > "$pidfile"
for ((i=0;i<40;i++)); do
    kill -0 "$pid" 2>/dev/null || break
    if current=$(status 2>/dev/null); then
        if [[ $current == "idle $engine True" ]]; then
            echo "HanzScan V2.11.0 · $label · STEP $engine · GPIO v klidu"
            hostname -I 2>/dev/null | awk '{print "http://" $1 ":8768/"}' || true
            exit 0
        fi
        echo "Zkontroluj stav GPIO: $current"
        break
    fi
    sleep .25
done
tail -n 18 "$log"
exit 1
