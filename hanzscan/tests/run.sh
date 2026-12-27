#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
g++ -std=c++17 -Wall -Wextra -Werror -Iinclude tests/test_core.cpp -o "$tmp/test_core"
"$tmp/test_core"
python3 tests/test_compare_lidars.py
python3 tests/test_analyze_s9.py
python3 tests/test_motor_test.py
python3 tests/test_rpi_scan_server.py
python3 tests/test_dma.py
gcc -std=c11 -O2 -Wall -Wextra -Werror -shared -fPIC tools/step_native.c -o "$tmp/step.so"
gcc -std=c11 -O2 -Wall -Wextra -Werror -shared -fPIC -DHS_TEST tools/step_native.c -o "$tmp/fake.so"
HS_FAKE_SO="$tmp/fake.so" python3 tests/test_v12.py
HS_FAKE_SO="$tmp/fake.so" python3 tests/test_adaptive.py
HS_FAKE_SO="$tmp/fake.so" python3 tests/test_long_scan.py
python3 tests/test_outdoor.py
HS_FAKE_SO="$tmp/fake.so" python3 tests/test_turntable.py
python3 tests/test_scan_archive.py
for script in web/studio/*.js; do node --check "$script"; done
node tests/test_studio.js
node tests/test_icp.js
node tests/test_surface.js
node tests/test_geometry.js
node tests/test_panel_ui.js
node tests/test_rpi_ui.js
python3 - "$tmp/app.js" <<'PY'
from pathlib import Path
import re,sys
src=Path("web/index.html").read_text()
scripts=re.findall(r'<script>(.*?)</script>',src,re.S)
assert len(scripts)==1
Path(sys.argv[1]).write_text(scripts[0])
PY
node --check "$tmp/app.js"
python3 - "$tmp/rpi.js" <<'PY'
from pathlib import Path
import re,sys
src=Path("web/rpi.html").read_text()
scripts=re.findall(r'<script>(.*?)</script>',src,re.S)
assert len(scripts)==1
Path(sys.argv[1]).write_text(scripts[0])
PY
node --check "$tmp/rpi.js"
echo "PASS: browser JS syntax"
