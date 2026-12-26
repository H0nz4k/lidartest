#!/usr/bin/env bash
# Stable entry point for ORBIS Studio (HUB2 + MSI). Keep stdin available for SSH.
set -euo pipefail
umask 077
check=0
if [[ ${1:-} == --check ]]; then check=1; shift; fi
hub=${1:-${ORBIS_HUB:-hanz@HUB2.local}}
if [[ $# -gt 1 || ! $hub =~ ^hanz@[a-zA-Z0-9.-]+$ ]]; then
    echo 'Použití: bash update.sh [--check] [hanz@HOST]' >&2
    exit 2
fi
root=https://raw.githubusercontent.com/H0nz4k/lidartest
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
download() {
    curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 12 --max-time 90 --retry 2 -o "$2" "$1"
}
download "$root/orbis-1.2.0/orbis/updates/latest.txt?t=$(date +%s)" "$work/latest.txt"
manifest=$(cat "$work/latest.txt")
if [[ ! $manifest =~ ^([0-9a-f]{40})\ (ORBIS-[a-zA-Z0-9._-]+\.sh)\ ([0-9a-f]{64})$ ]]; then
    echo 'Neplatný záznam vydání. Instalace zastavena.' >&2
    exit 1
fi
ref=${BASH_REMATCH[1]}
name=${BASH_REMATCH[2]}
expected=${BASH_REMATCH[3]}
printf 'ORBIS · %s · %.12s\n' "$name" "$ref"
download "$root/$ref/orbis/updates/$name" "$work/$name"
(cd "$work" && printf '%s  %s\n' "$expected" "$name" | sha256sum -c -)
bash -n "$work/$name"
if (( check )); then exit 0; fi
bash "$work/$name" "$hub"
