"""Check the offline viewer survives repeated dashboard upgrades."""
from base64 import b64encode
from pathlib import Path
import runpy

root = Path(__file__).resolve().parent
panel = runpy.run_path(str(root / 'install-domain.py'))['panel']
page = '<div id="ls-actions"><!-- orbis-status -->old<!-- /orbis-status --></div>'
updated = panel(page)
assert panel(updated) == updated
assert updated.count(b64encode((root / 'potree/detail.html').read_bytes()).decode()) == 1
assert 'ORBIS_DETAIL_BASE64' not in updated
assert '3D Studio' in updated
print('PASS: embedded scan viewer upgrade')
