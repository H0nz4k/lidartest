#!/usr/bin/env bash
# Maintainer build only. The Pi serves the checked-in gzip offline.
set -euo pipefail
cd "$(dirname "$0")/../web/studio"
dest="$PWD"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
npm install --ignore-scripts --no-audit --no-fund --no-save three@0.180.0 esbuild@0.25.0
echo 'export {WebGLRenderer,Scene,OrthographicCamera,BufferGeometry,BufferAttribute,Points,ShaderMaterial} from "three";' > entry.js
node_modules/.bin/esbuild entry.js --bundle --format=iife --global-name=THREE --minify --outfile=three.js
gzip -n -9c three.js > "$dest/three.js.gz"
cp node_modules/three/LICENSE "$dest/THREE-LICENSE.txt"
