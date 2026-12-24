#!/usr/bin/env bash
# Stable entry point. The original command remains supported.
set -euo pipefail
exec bash "$(dirname "$0")/start-rpi-v12.sh" "$@"
