"""Generate both launcher families and verify offline completion without GPIO."""
import ast
from pathlib import Path
import runpy
import shutil
import tempfile
from unittest.mock import Mock

root=Path(__file__).resolve().parents[1]
panel=runpy.run_path(str(root/'orbis/panel/__main__.py'))
for hold in (False,True):
    for defer in (False,True):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('scripts/start-rpi-v12.sh','tools/rpi_scan_server.py','web/rpi.html'):
                dest=Path(tmp)/'hanzscan'/name
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(root/'hanzscan'/name,dest)
            panel['prepare'](tmp,defer,'/dev/serial0',hold)
            [server]=list((Path(tmp)/'hanzscan/tools').glob('orbis*server.py'))
            [launcher]=list((Path(tmp)/'hanzscan/scripts').glob('start-orbis*.sh'))
            assert server.name in launcher.read_text() and 'rpi_scan_server.py' not in launcher.read_text()
            code=server.read_text()
            compile(code,str(server),'exec')
            tree=ast.parse(code)
            sweep=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='run_sweep')
            calls=[ast.unparse(n.func) for n in ast.walk(sweep) if isinstance(n,ast.Call)]
            assert not set(calls)&{'compute_available','scan.filter_cloud','write_color','estimate_csv'}
            assert calls.count('scan.finish')==1
            start=code.index('                    if status=="complete":\n                        scan.meta.update(orbis_target=')
            end=code.index('                    scan.finish(status,error)',start)
            import textwrap
            for status in ('complete','stopped','error'):
                scan=Mock(meta={})
                exec(textwrap.dedent(code[start:end]),dict(scan=scan,status=status))
                assert (scan.meta.get('compute_post')=='auto-v1')==(status=='complete')
print('Offline ORBIS OK')
