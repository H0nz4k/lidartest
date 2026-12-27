"""Offline regression: run next to the ORBIS 4.23.0 bundle with Python 3."""
import base64,io,json,os,re,struct,tarfile,tempfile,types
from pathlib import Path
src=Path(__file__).with_name('ORBIS-All-4.23.0.sh').read_bytes().split(b'__DATA__\n',1)[1]
with tarfile.open(fileobj=io.BytesIO(base64.b64decode(src)),mode='r:gz') as package:
    exec(package.extractfile('results423.py').read())
with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    sid='20000101T010000Z-00000000'
    jid='20000101-020000-00000000'
    orig=root/sid
    orig.mkdir()
    (orig/'scan.ply').write_text('test')
    (orig/'metadata.json').write_text('{}')
    def record(d):return dict(id=d.name,files={'scan.ply':4},points=1)
    store=types.SimpleNamespace(ID=re.compile(r'\d{8}T\d{6}Z-[a-f0-9]{8}'),ROOT=root,record=record)
    os.environ['COMPUTE_HOME']=str(root/'compute')
    a=root/'compute/results'/jid
    b=root/'.orbis-full-4.22.0'/sid
    header=b'ply\nformat binary_little_endian 1.0\nelement vertex 1\nproperty float x\nproperty float y\nproperty float z\n'
    for d in [a,b]:
        d.mkdir(parents=True)
        extra=b'property float nx\nproperty float ny\nproperty float nz\nproperty uchar red\nproperty uchar green\nproperty uchar blue\n' if d==a else b''
        (d/'detail.ply').write_bytes(header+extra+b'end_header\n'+struct.pack('<fff',1,2,3)+(bytes(15) if d==a else b''))
    (a/'report.json').write_text(json.dumps(dict(id=jid,scan=sid,task='lidar-v1',points_in=1,points_out=1,mm=5)))
    (b/'report.json').write_text(json.dumps(dict(id=sid,version='4.22.0',detail=1,input=1,voxel_mm=5)))
    stamp=[v for p in (orig/'scan.ply',orig/'metadata.json') for v in (p.stat().st_size,p.stat().st_mtime_ns)]
    (b/'manifest.json').write_text(json.dumps(dict(stamp=stamp)))
    class Handler:
        def __init__(self,key):
            body=json.dumps(dict(id=sid,key=key)).encode()
            self.rfile=io.BytesIO(body)
            self.wfile=io.BytesIO()
            self.headers={'Content-Length':str(len(body))}
        def send_header(self,*args):pass
        def end_headers(self):pass
        def send_response(self,status):self.status=status
        def send_content(self,b,m,status):self.status=status
    def read(key,status=200):
        h=Handler(key)
        orbis_detail(h,store)
        assert h.status==status,(h.status,key)
        return h.wfile.getvalue()
    row=record(orig)
    orbis_results(root,[row])
    key='compute-'+jid
    assert [i['key'] for i in row['results']]==['full422',key]
    assert read(key)==(a/'detail.ply').read_bytes()
    assert read('full422')==(b/'detail.ply').read_bytes()
    read('../report.json',400)
    (orig/'scan.ply').write_bytes(b'changed')
    read('full422',404)
    (a/'detail.ply').write_bytes(b'incomplete')
    read(key,404)
    (a/'detail.ply').unlink()
    (a/'detail.ply').symlink_to(b/'detail.ply')
    read(key,404)
    (a/'report.json').write_bytes(b'{')
    orbis_results(root,[row])
    assert not row['results']
    print('PASS: both result formats, selection, stale stamp, bad file, symlink, invalid ID and JSON')
