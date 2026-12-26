"""Private route, coordinate transform, exact POTREE point counts. No HUB2 needed."""
import json, tempfile, runpy, sys, types, struct
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from http.client import HTTPConnection
from threading import Thread
import numpy as np
from convert import convert

with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    folder=root/'.orbis/potree'
    dest=folder/('b'*20)
    folder.mkdir(parents=True)
    (folder/'active').write_text(dest.name)
    seed=root/'map.ply'
    seed.write_bytes(b'ply\nformat binary_little_endian 1.0\nelement vertex 1\nproperty float x\nproperty float y\nproperty float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n'+struct.pack('<fffBBB',1,2,3,111,222,10))
    k='20261226T112233Z-aaaaaaaa'
    (root/k).mkdir()
    (root/k/'scan.ply').write_text('ply\nformat ascii 1.0\nelement vertex 1\nproperty float x\nproperty float y\nproperty float z\nend_header\n1 2 3\n')
    (root/'.orbis/map.json').write_text(json.dumps({k:dict(status='mapped',matrix=[[1,0,0,1],[0,1,0,1],[0,0,1,1]]),'ignored':dict(status='review')}))
    convert(seed,root,dest)
    meta=json.loads((dest/'cloud.js').read_text())
    assert meta['points']==2 and meta['stations']==10
    pts=np.fromfile(dest/'data/r/r.bin','<3u4,4u1')['f0']*meta['scale']+[1,-1,3]
    assert sorted(pts.tolist())==[[1,2,3],[2,-1,4]]
    routes=runpy.run_path(str(Path(__file__).parent.parent/'install-domain.py'))['ROUTES']
    from urllib.parse import urlsplit as _orbis_urlsplit
    sys.modules['dashboard_birds_access']=types.SimpleNamespace(authorized=lambda h,controls: controls and h.headers.get('Test')=='yes')
    class Base(BaseHTTPRequestHandler):
        def send_content(self,content,mime,status=200):
            self.send_response(status)
            self.end_headers()
            self.wfile.write(content)
        def log_message(self,*a):pass
    exec('class Handler(Base):\n    def do_GET(self):\n        calendar_path=_orbis_urlsplit(self.path).path\n'+routes.replace('/var/lib/hanzhub/lidar/.orbis/potree',str(folder)))
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    Thread(target=server.serve_forever,daemon=True).start()
    def get(path,allowed=True):
        conn=HTTPConnection(*server.server_address,timeout=3)
        conn.request('GET',path,headers={'Test':'yes' if allowed else 'no'})
        r=conn.getresponse()
        return r.status,r.getheader('Location'),r.read()
    assert get('/lidar')[:2]==(302,'/living-glass/?orbis=1#lidar')
    base='/lidar/zahrada/'
    assert get(base,False)[0]==403
    assert get(base)[1]==base+dest.name+'/index.html'
    target=base+dest.name+'/'
    assert get(target+'cloud.js',False)[0]==403
    assert get(target+'../map.json')[0]==404
    assert get(target+'data/r/r.bin')[2]==(dest/'data/r/r.bin').read_bytes()
    server.shutdown()
    print('PASS: Potree')
