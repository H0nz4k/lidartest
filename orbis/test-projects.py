"""Offline regression for LCD, server metadata, project isolation, moves and Potree."""
import argparse,ast,json,os,runpy,sys,tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here/'live'),str(here/'potree')]
import map as mapper,build
from status import read
panel=runpy.run_path(str(here/'panel/__main__.py'))
with tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve()
    ui=panel['Panel'](None,root)
    assert ui.cfg['project']=='garden'
    ui.pos['home']=1;ui.click(0);assert ui.page=='projects'
    ui.pos['projects']=5;ui.click(0)
    key=ui.cfg['project']
    assert key.startswith('p') and panel['Panel'](None,root).cfg['project']==key
    code=panel['add_hold']((here.parent/'hanzscan/tools/rpi_scan_server.py').read_text())
    node=next(n for n in ast.parse(code).body if getattr(n,'name','')=='ScanFile')
    import secrets
    from datetime import datetime,timezone
    exec(compile(ast.Module(body=[node],type_ignores=[]),'scan','exec'))
    with patch.object(Path,'home',return_value=root):
        scan=ScanFile(root,{})
        assert scan.meta['orbis_project']==key
    opts=argparse.Namespace(status=False,exclude=None,retry=None)
    def create(i,project):
        k='20261226T10000%dZ-aaaaaaaa'%i
        folder=root/k;folder.mkdir()
        info=dict(id=k,points=200,status='complete',mode='continuous',one_way=True,requested_arc=360)
        if project:info['orbis_project']=project
        (folder/'metadata.json').write_text(json.dumps(info))
        (folder/'scan.ply').write_text('ply\nformat ascii 1.0\nelement vertex 200\nproperty float x\nproperty float y\nproperty float z\nend_header\n'+''.join(f'{j%10} {j//10%10} {1+j//100}\n' for j in range(200)))
        return k
    old=create(1,None);a=create(2,key);b=create(3,'solo');c=create(4,'dum')
    base=root/'.orbis'
    reg=lambda x,y:dict(reason='review')
    with patch.object(mapper,'register',reg),patch.object(mapper,'process'),patch.object(mapper.np,'load',return_value=np.ones((3,3),'f')),patch.object(build,'assets',lambda *args:None):
        mapper.once(root,opts)
        idx=read(base/'projects.json')
        assert idx['garden']==[old] and idx[key]==[a] and idx['solo']==[b]
        assert list(read(base/'map.json'))==[old]
        assert not (base/'projects/solo/map.json').exists()
        assert read(base/'projects'/key/'map.json')[a]['anchor']
        build.refresh(root,None,root,key)
        report=read(base/'potree/p'/key/'status.json')
        assert report['points']==200 and report['stations']==1 and report['scans'][0]['included']
        mapper.save(base/'assignments.json',{a:'dum'})
        mapper.once(root,opts)
        assert not read(base/'projects'/key/'map.json')
        assert read(base/'projects/dum/map.json')[a]['status']=='review'
        assert not build.refresh(root,None,root,key)
        assert not (base/'potree/p'/key/'active').exists()
        assert (root/a/'scan.ply').exists()
print('PASS: projects')

# Same-origin owner requests only. No dashboard installation or real network needed.
from email.message import Message
from io import BytesIO
from types import SimpleNamespace
domain=runpy.run_path(str(here/'install-domain.py'))
with tempfile.TemporaryDirectory() as d:
    base=Path(d)
    k='20261226T100001Z-bbbbbbbb'
    mapper.save(base/'projects.json',{'garden':[k],'les':[]})
    class Fake:
        path='/lidar/zahrada/move'
        def send_content(self,content,mime,code):return code
    exec('class H(Fake):\n    def do_POST(self):\n'+domain['POST'].replace('/var/lib/hanzhub/lidar/.orbis',d))
    def request(origin='https://hanzhub.cz',allowed=True,target='les'):
        h=H()
        headers=h.headers=Message()
        data=json.dumps(dict(id=k,source='garden',target=target)).encode()
        h.rfile=BytesIO(data)
        for key,value in [('Host','hanzhub.cz'),('Origin',origin),('X-Orbis','move'),('Content-Type','application/json'),('Content-Length',str(len(data)))]:
            headers[key]=value
        with patch.dict(sys.modules,dashboard_birds_access=SimpleNamespace(authorized=lambda h,controls:controls and allowed)):
            return h.do_POST()
    assert request(allowed=False)==403 and request('https://example.org')==403
    assert request(target='../x')==400 and request()==202 and request()==409
    assert read(base/'assignments.json')=={k:'les'}
print('PASS: move permissions and conflicts')
