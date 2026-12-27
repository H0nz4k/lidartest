"""Offline Linux test. Place next to unpacked full422.py. Arguments: ASCII PLY, count."""
import sys,tempfile,subprocess,json,hashlib,io
from pathlib import Path
import full422 as f
import torch
torch.set_num_threads(4)
source=Path(sys.argv[1]).resolve()
n=int(sys.argv[2])
sid='20000101T010000Z-00000000'
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    f.HOME=root/'pc'
    f.HOME.mkdir()
    d=root/sid
    d.mkdir()
    import shutil
    shutil.copyfile(source,d/'scan.ply')
    (d/'metadata.json').write_text(json.dumps(dict(points=n,status='complete')))
    bad=root/'20000102T010000Z-00000000'
    bad.mkdir()
    (bad/'scan.ply').write_text('invalid')
    (bad/'metadata.json').write_text(json.dumps(dict(points=n,status='partial')))
    def relay():
        return subprocess.Popen([sys.executable,'-c','import full422 as f,sys;f.serve(f.Path(sys.argv[1]),sys.stdin.buffer,sys.stdout.buffer,"cpu")',str(root)],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    dest=root/'.orbis-full-4.22.0'/sid
    with relay() as p:
        f.send(p.stdin,dict(skip=[]))
        assert f.read(p.stdout)['id']==sid
        p.stdin.close()
        p.stdout.close()
        assert p.wait()!=0
    assert not dest.exists()
    with relay() as p:
        assert f.client(p.stdout,p.stdin,{},sid,'cpu')
        assert p.wait()==0
    assert json.loads((dest/'report.json').read_text())['input']==n
    for name in f.FILES:
        assert (dest/name).read_bytes()==(f.HOME/'results'/f.V/sid/name).read_bytes()
    with relay() as p:
        assert not f.client(p.stdout,p.stdin,{},sid,'cpu')
        assert p.wait()==0
    try:f.load_points(source,n+1)
    except ValueError:pass
    else:raise AssertionError('count mismatch accepted')
    import numpy as np
    xyz=np.array([[1.,0.,1.]],np.float32)
    points,_,_=f.geometry(xyz,dict(pass_counts=[1],alignment=[dict(deg=90)],flip_z=True),'cpu')
    assert np.allclose(points,[[0,1,-1]],atol=1e-5)
    print('PASS',n)
