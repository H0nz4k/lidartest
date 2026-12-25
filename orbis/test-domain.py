"""Offline regression for dashboard variations. No credentials or systemd."""
from pathlib import Path
import runpy

patch = runpy.run_path(str(Path(__file__).with_name('install-domain.py')))['patch']
source = """
class Dashboard:
    def do_GET(self):
        path = self.path
        if path.startswith('/living-glass/'):
            return living_glass_home(lidar = authorized(self, controls = True))
        return self.send_content(b'', 'text/plain', 404)
def living_glass_home(demo=False, lidar=False):
    html = '<head></head>'
    return html.strip()
"""
for version in (source,source.replace('living_glass_home','other_template')):
    new = patch(version)
    assert patch(new)==new
    assert 'lidar = authorized(self, controls = True)' in new
    assert 'orbis=1#lidar' in new
for unsupported in (source.replace('do_GET','do_POST'),source.replace("path = self.path","path = '/lidar'")):
    try:patch(unsupported)
    except ValueError:pass
    else:raise AssertionError('unexpected server accepted')
print('PASS: dashboard variants, idempotency, conflicts')
