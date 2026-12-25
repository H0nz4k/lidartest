"""Run against the staged adapter, with an isolated archive."""
import io,json,sys,tempfile,types
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'live'))
import map as mapper
import numpy as np
from align import register,rot
sys.modules['dashboard_birds_access']=types.SimpleNamespace(authorized=lambda *a,**kw:False)
import dashboard_lidar as api
class Request:
    def __init__(self,obj):
        body=json.dumps(obj).encode()
        self.headers={'Content-Length':str(len(body)),'X-Orbis-Fit':'1'}
        self.rfile=io.BytesIO(body)
    def send_content(self,j,typ,status=200):return status,json.loads(j)
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    sys.modules['lidar_archive']=types.SimpleNamespace(ROOT=root,regular=Path.is_file)
    w=root/'.orbis';w.mkdir()
    k='20261225T190205Z-abcdef12'
    key='a'*64+'-ORBIS-Zahrada.ply'
    mapper.save(w/'live.json',dict(key=key,review=[k]))
    job=dict(action='preview',scan=k,key=key,hint=[1,2,2])
    def submit(**extra):return api.upload_map(Request(dict(job,**extra)))
    assert submit()[0]==403
    api.authorized=lambda *a,**kw:True
    assert submit(key='stale')[0]==409
    assert submit(hint=[0,0,20])[0]==400
    assert submit(scan='../x')[0]==400
    code,res=submit();assert code==202
    assert submit()[0]==409
    state={k:dict(status='review',matrix=[])}
    rng=np.random.default_rng(42)
    a=rng.uniform(-3,3,(8000,3))
    b=a@rot(32).T+[1,2,.4]
    with patch.object(mapper,'cloud',return_value=a),patch.object(mapper,'record',return_value=True),patch.object(mapper,'rebuild',return_value=b):
        mapper.guided(root,w,state)
        r=json.loads((w/'fit-result.json').read_text())
        assert r['stage']=='preview' and r['token']==res['token'] and not r['fit']['reason'],r.get('message')
        assert state[k]['status']=='review'
        assert submit(action='apply',preview=res['token'])[0]==202
        mapper.guided(root,w,state)
        assert state[k]['status']=='mapped'
        assert submit()[0]==409
print('PASS auth, bounds, stale map, conflict, preview, confirm')
