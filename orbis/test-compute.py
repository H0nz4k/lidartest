"""Offline checks for the optional Compute readiness check in the generated server."""
import ast
import json
import runpy
import tempfile
from pathlib import Path
from unittest.mock import patch,MagicMock

root=Path(__file__).resolve().parents[1]
generate=runpy.run_path(str(root/'orbis/panel/__main__.py'))['add_hold']
code=generate((root/'hanzscan/tools/rpi_scan_server.py').read_text())
compile(code,'server','exec')
tree=ast.parse(code)
[fn]=[f for f in tree.body if getattr(f,'name','')=='compute_available']
exec(compile(ast.Module(body=[fn],type_ignores=[]),'test','exec'))
with tempfile.TemporaryDirectory() as tmp, patch('pathlib.Path.home',return_value=Path(tmp)), patch('http.client.HTTPConnection') as conn:
    scan=MagicMock()
    scan.path=Path(tmp)
    scan.csv=scan.path/'points.csv'
    scan.meta={'points':300,'passes':3}
    for path in (scan.csv,scan.path/'scan.ply'):
        path.write_text('data')
    assert not compute_available(scan)
    config=scan.path/'.config/orbis/compute-ip'
    config.parent.mkdir(parents=True)
    config.write_text('192.168.1.3')
    resp=conn.return_value.getresponse.return_value
    resp.status=200
    good=dict(ready=True,backend='CUDA · AUTO',waiting=0,step='volno')
    for change in (dict(ready=False),dict(backend='CUDA'),dict(waiting=1),dict(step='Filtruji'),{}):
        resp.read.return_value=json.dumps({**good,**change}).encode()
        assert compute_available(scan)==(not change)
    resp.status=403
    assert not compute_available(scan)
    conn.side_effect=TimeoutError
    assert not compute_available(scan)
print("Compute readiness OK")
