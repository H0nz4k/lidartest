"""Offline regression on Linux, PyTorch CPU. Run beside released bundle; optional ASCII scan and point count."""
from pathlib import Path
import tempfile,io,sys,os,json,subprocess,base64,tarfile,shutil
import torch
torch.set_num_threads(4)
with tempfile.TemporaryDirectory() as t:
    home=Path(t)
    data=Path(__file__).with_name('ORBIS-All-4.24.0.sh').read_bytes().split(b'__DATA__\n',1)[1]
    with tarfile.open(fileobj=io.BytesIO(base64.b64decode(data)),mode='r:gz') as package:
        for name in ['partial424.py','full422.py','results423.py']:
            (home/name).write_bytes(package.extractfile(name).read())
    sys.path.insert(0,t)
    import partial424 as p,results423 as res
    p.core.HOME=home
    sid='20000101T010000Z-00000000'
    root=home/'hub'
    root.mkdir()
    d=home/'msi';d.mkdir()
    scan=home/'hanzscan-data'/sid;scan.mkdir(parents=True)
    src=scan/'scan.ply'
    if len(sys.argv)>1:
        shutil.copyfile(sys.argv[1],src)
        n=int(sys.argv[2])
    else:
        n=2500
        src.write_text(f'ply\nformat ascii 1.0\nelement vertex {n}\nproperty float x\nproperty float y\nproperty float z\nend_header\n'+''.join(f'1 {i/200} {j/200}\n' for i in range(50) for j in range(50)))
    meta=scan/'metadata.json'
    def read(status):
        meta.write_text(json.dumps(dict(id=sid,status=status,points=n,passes=25,passes_requested=50,flip_z=True)))
        return subprocess.Popen([sys.executable,'-c',p.SOURCE,sid],env=dict(os.environ,HOME=t),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    for status in ('partial','running','complete','saving'):
        with read(status) as q:assert q.wait()!=0
    with read('error') as q:
        hashes=p.receive(q.stdout,d,['metadata.json','scan.ply'])
        assert q.wait()==0
    r=p.compute(d,sid,hashes['scan.ply'],'cpu')
    assert r['input']==n and r['partial'] and r['passes']==25
    with tempfile.TemporaryFile() as f:
        hashes=p.put(d,f)
        f.seek(0)
        broken=io.BytesIO(f.read(256))
        try:p.accept(root,sid,broken,io.BytesIO(),'cpu');raise AssertionError
        except (ValueError,EOFError):pass
        assert not (root/'.orbis-partials'/sid).exists()
        for state in ['saved','existing']:
            f.seek(0)
            out=io.BytesIO()
            p.accept(root,sid,f,out,'cpu')
            result=json.loads(out.getvalue());assert result['state']==state
            if state=='saved':assert result['files']==hashes
    rows=[]
    res.orbis_append_partial(root,rows)
    found=res.orbis_results(root,rows)
    assert rows[0]['partial'] and rows[0]['status']=='error' and rows[0]['results'][0]['points']==r['detail']
    assert (sid,'full422') in found
    assert (d/'metadata.json').read_bytes()==meta.read_bytes()
    print('PASS',n,r['detail'])
