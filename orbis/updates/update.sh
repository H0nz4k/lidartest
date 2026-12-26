#!/usr/bin/env bash
# ORBIS Studio updater 1.1.0 · keep stdin available for SSH.
set -euo pipefail
umask 077
version=1.1.0
state="$HOME/ORBIS-AI"
mkdir -p "$state"
log="$state/update.log"
check=0
if [[ ${1:-} == --check ]]; then check=1; shift; fi
mode=install
if ((check)); then mode=check; fi
run="$(date -u +%Y%m%dT%H%M%SZ)-$$"
record() {
    printf '%s run=%s updater=%s mode=%s %s\n' "$(date -u +%FT%TZ)" "$run" "$version" "$mode" "$*" >>"$log"
}
work=
stage=start
finish() {
    local rc=$?
    trap - EXIT
    if [[ -n $work && -f $work/installed ]]; then
        record "event=agent_exit code=$rc" || :
    elif (( rc != 0 )); then
        record "event=failed_or_interrupted stage=$stage code=$rc" || :
    else
        record "event=completed stage=$stage" || :
    fi
    if [[ -n $work ]]; then rm -rf -- "$work"; fi
    exit "$rc"
}
trap finish EXIT
record event=start
hub=${1:-${ORBIS_HUB:-hanz@HUB2.local}}
if [[ $# -gt 1 || ! $hub =~ ^hanz@[a-zA-Z0-9.-]+$ ]]; then
    echo 'Použití: bash update.sh [--check] [hanz@HOST]' >&2
    exit 2
fi
root=https://raw.githubusercontent.com/H0nz4k/lidartest
work=$(mktemp -d)
work=$(cd "$work" && pwd)
download() {
    curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 12 --max-time 90 --retry 2 -o "$2" "$1"
}
stage=manifest
download "$root/orbis-1.2.0/orbis/updates/latest.txt?t=$(date +%s)" "$work/latest.txt"
manifest=$(cat "$work/latest.txt")
if [[ ! $manifest =~ ^([0-9a-f]{40})\ (ORBIS-[a-zA-Z0-9._-]+\.sh)\ ([0-9a-f]{64})$ ]]; then
    echo 'Neplatný záznam vydání. Instalace zastavena.' >&2
    exit 1
fi
ref=${BASH_REMATCH[1]}
name=${BASH_REMATCH[2]}
expected=${BASH_REMATCH[3]}
record "event=release package=$name commit=$ref sha256=$expected"
printf 'ORBIS · %s · %.12s\n' "$name" "$ref"
stage=download
download "$root/$ref/orbis/updates/$name" "$work/$name"
stage=sha256
(cd "$work" && printf '%s  %s\n' "$expected" "$name" | sha256sum -c -)
stage=syntax
bash -n "$work/$name"
record event=verified
if (( check )); then exit 0; fi
stage=install
export ORBIS_RUN="$run" ORBIS_REF="$ref" ORBIS_MARKER="$work/installed"
record event=install_started
bash "$work/$name" "$hub"
