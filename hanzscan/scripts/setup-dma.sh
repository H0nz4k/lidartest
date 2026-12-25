#!/usr/bin/env bash
# Raspberry Pi 3B+ / Trixie. Run as the normal HanzScan user, with VMOT off.
set -euo pipefail
cd "$(dirname "$0")/../.."
daemon=/usr/local/libexec/hanzscan/pigpiod
archive=https://codeload.github.com/joan2937/pigpio/tar.gz/refs/tags/v79
sha=c5337c0b7ae888caf0262a6f476af0e2ab67065f7650148a0b21900b8d1eaed7
fail() { echo "DMA: $*" >&2; exit 1; }

build_daemon() {
    work=$(mktemp -d)
    trap 'rm -rf -- "$work"' EXIT
    curl -fsSL --proto '=https' --retry 2 --connect-timeout 15 "$archive" -o "$work/v79.tar.gz"
    echo "$sha  $work/v79.tar.gz" | sha256sum --check -
    tar -xzf "$work/v79.tar.gz" -C "$work"
    # Directly link the three upstream objects. No global libpigpio, pip or setup.py.
    (cd "$work/pigpio-79" && gcc -std=gnu17 -O2 -pthread -o ../pigpiod pigpiod.c pigpio.c command.c -lrt)
    [[ $("$work/pigpiod" -v) == 79 ]] || fail "Neočekávaná verze pigpiod."
}

if [[ $# == 1 && $1 == --build-only ]]; then
    build_daemon
    echo "Sestavení pigpiod 79 OK. Bez instalace a přístupu ke GPIO."
    exit 0
fi
[[ $# == 0 ]] || fail "Použití: bash hanzscan/scripts/setup-dma.sh"
model=$(tr -d '\0' 2>/dev/null </proc/device-tree/model || true)
[[ $model == "Raspberry Pi 3 Model B"* ]] || fail "Tento postup je pro Raspberry Pi 3B/3B+ (${model:-model nelze zjistit})."
[[ $EUID != 0 ]] || fail "Spusť skript jako běžný uživatel bez sudo."
[[ ! -e "$HOME/hanzscan.pid" ]] || {
    pid=$(cat "$HOME/hanzscan.pid")
    if [[ $pid =~ ^[1-9][0-9]*$ ]] && kill -0 "$pid" 2>/dev/null; then
        python3 - <<'PY' || fail "Server není v klidu nebo nelze ověřit jeho stav."
import json, sys, urllib.request
with urllib.request.urlopen("http://127.0.0.1:8768/api/status", timeout=2) as res:
    state = json.load(res)
sys.exit(0 if state["state"] in ("idle","complete","ready","stopped","error")
         and state.get("gpio",{}).get("ok") else 1)
PY
    fi
}

if ! python3 -c 'import pigpio; assert hasattr(pigpio.pi, "wave_create_and_pad")' 2>/dev/null ||
   [[ ! -x $daemon ]]; then
    sudo apt-get update
    sudo apt-get install -y --no-install-recommends python3-pigpio gcc libc6-dev ca-certificates curl
fi
python3 -c 'import pigpio; assert hasattr(pigpio.pi, "wave_create_and_pad")' ||
    fail "Chybí podporovaný klient python3-pigpio."
if pgrep -x pigpiod >/dev/null; then
    pgrep -fx "$daemon -l -f -x 0x00800000" >/dev/null ||
        fail "Jiný pigpiod už běží. Nechávám ho beze změn. Zkontroluj pgrep -a pigpiod."
else
    if [[ ! -x $daemon ]]; then
        build_daemon
        sudo install -D -o root -g root -m 0755 "$work/pigpiod" "$daemon"
    fi
    [[ $("$daemon" -v) == 79 ]] || fail "Zkontroluj verzi $daemon."
    sudo "$daemon" -l -f -x 0x00800000
    for i in {1..25}; do
        if timeout 3 python3 hanzscan/tools/dma_step.py >/dev/null 2>&1; then break; fi
        sleep .2
    done
fi
if ! timeout 5 python3 hanzscan/tools/dma_step.py; then
    echo "Diagnostika DMA" >&2
    uname -r >&2
    pgrep -a -x pigpiod >&2 || echo "Proces pigpiod neběží." >&2
    if command -v ss >/dev/null; then ss -ltn 'sport = :8888' >&2; fi
    fail "pigpiod není připraven. Server zůstává beze změn."
fi
echo "DMA připraveno. Lokální pigpiod odpovídá, motor se nespustil."
