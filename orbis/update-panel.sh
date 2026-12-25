#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
[[ $(id -un) == bird ]] || exit 2
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -m zipapp panel -c -o "$tmp/orbis.pyz"
python3 "$tmp/orbis.pyz" --install-panel
