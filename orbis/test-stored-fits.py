"""Offline dashboard persistence and upgrade tests, no live archive required."""
import json,runpy,sys,tempfile
from email.message import Message
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

here=Path(__file__).parent
domain=runpy.run_path(str(here/'install-domain.py'))
src=runpy.run_path(str(here/'test-domain.py'))['source']
previous=domain['patch_get'](src)+'\n'
# Simulate a dashboard with a previous version of the project move handler.
previous=previous.replace('    def do_GET(self):','    def do_POST(self):\n'+domain['POST']+'        pass\n    def do_GET(self):')
updated=domain['patch'](previous)
assert updated.count(domain['ICP_POST'])==updated.count(domain['POST'])==1
assert domain['patch'](updated)==updated
sid='20261226T024018Z-0737640d'
fit=dict(name='Židle',source='2105242-0123456789abcdef',region=1,sign=1,filters=[],lo=2,hi=6,
         split='half',T=dict(c=1,s=0,x=0,y=.01,z=0),score=[.05,.006],
         view=[0,0,1,0,0,3,100],amount=100,tint=True)
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    (root/'.orbis').mkdir()
    (root/sid).mkdir()
    ply=root/sid/'scan.ply'
    ply.write_bytes(b'original')
    class Fake:
        path='/lidar/zahrada/fits'
        def send_content(self,content,mime,code):return code,json.loads(content)
    exec('class H(Fake):\n    def do_POST(self):\n'+domain['ICP_POST'].replace('/var/lib/hanzhub/lidar',d))
    def call(item=None,allowed=True,origin='https://hanzhub.cz',key=sid):
        h=H()
        headers=h.headers=Message()
        data=json.dumps(dict(id=key,op='save' if item else 'list',fit=item)).encode()
        h.rfile=BytesIO(data)
        for k,v in [('Host','hanzhub.cz'),('Origin',origin),('X-Orbis','fits'),('Content-Type','application/json'),('Content-Length',str(len(data)))]:
            headers[k]=v
        with patch.dict(sys.modules,dashboard_birds_access=SimpleNamespace(authorized=lambda h,controls:controls and allowed)):
            return h.do_POST()
    assert call()==(200,{'items':[]})
    assert call(allowed=False)[0]==call(fit,origin='https://other.invalid')[0]==403
    assert call(fit,key='../bad')[0]==400
    assert call(fit,key='20261226T024018Z-11111111')[0]==404
    assert call(dict(fit,amount=101))[0]==400
    assert call(dict(fit,score=[float('nan'),0]))[0]==400
    assert call(fit)[0]==call(dict(fit,amount=40))[0]==201
    versions=call()[1]['items']
    assert [v['amount'] for v in versions]==[40,100]
    assert [v['version'] for v in versions]==[2,1]
    assert ply.read_bytes()==b'original'
print('PASS: existing deployment, permissions, versions, original PLY')
