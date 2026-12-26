"""Scanner folders and backward-compatible transfer. Does not access GPIO."""
import ast, io, json, os, runpy, sys, tempfile, time
from pathlib import Path
from unittest.mock import patch
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'live'))
import archive
panel=runpy.run_path(str(here/'panel/__main__.py'))
base=here.parent/'hanzscan'
server=panel['add_hold']((base/'tools/rpi_scan_server.py').read_text())
module=ast.parse(server)
exec(compile(ast.Module(body=[n for n in module.body if getattr(n,'name','') in ('web_projects','ScanFile')],type_ignores=[]),'server','exec'))
import secrets
from datetime import datetime,timezone
web=runpy.run_path(str(here/'project-web.py'))['patch']
html=web(runpy.run_path(str(here/'status-web.py'))['patch']((base/'web/rpi.html').read_text()))
assert web(html)==html and 'body.orbis_project' in html
with tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve()
    hub=root/'hub'
    hub.mkdir()
    with patch.object(Path,'home',return_value=root):
        key=web_projects(root,dict(action='create',name=' Kancelář '))['selected']
        assert web_projects(root,dict(action='start',project=key))==key
        scan=ScanFile(root,dict(orbis_project=key))
        assert scan.meta['orbis_project']==key
        sid='20261226T095900Z-abcdef12'
        folder=root/sid
        folder.mkdir()
        (folder/'metadata.json').write_text(json.dumps(dict(id=sid,status='complete',points=1)))
        (folder/'scan.ply').write_text('ply\nformat ascii 1.0\nelement vertex 1\nend_header\n0 0 0\n')
        for p in folder.iterdir():os.utime(p,(time.time()-80,)*2)
        move=dict(action='move',id=sid,source='garden',project=key)
        web_projects(root,move)
        for bad in [move,dict(action='create',name='kancelář'),dict(action='start',project='../'),dict(action='create',name='a/b')]:
            try:web_projects(root,bad)
            except ValueError:pass
            else:raise AssertionError(bad)
    def wire(command):
        out=io.BytesIO()
        with patch.dict(os.environ,SSH_ORIGINAL_COMMAND=command),patch.object(archive,'current',return_value=None),patch.object(os,'nice'):
            archive.export2(root,io.BytesIO(b'STATE 0 0 0\nEND\n'),out)
        return out.getvalue()
    legacy=wire('orbis-export')
    assert legacy==(sid+'\nEND\n').encode()
    data=wire('orbis-export-folders')
    assert data.startswith(b'FOLDERS ')
    (hub/sid).mkdir()
    def sync():archive.receive(hub,io.BytesIO(data),io.BytesIO())
    sync()
    path=hub/'.orbis/assignments.json'
    assert json.loads(path.read_text())[sid]==key
    assert json.loads((hub/'.orbis/scanner-folders.json').read_text())['names'][key]=='Kancelář'
    path.write_text(json.dumps({sid:'les'}))
    sync()
    assert json.loads(path.read_text())[sid]=='les'
print('PASS: web folders, immutable scan project, transfer and subsequent HUB move')
