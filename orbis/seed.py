"""Convert the private 01-09 PLY locally. Never include map data in Git."""
import sys
from pathlib import Path
import numpy as np
target=Path(sys.argv[2])/'garden.npy'
with open(sys.argv[1],'rb') as f:
    lines=[]
    for _ in range(100):
        line=f.readline(1024).strip()
        if line==b'end_header':break
        lines.append(line)
    else:raise ValueError('PLY header')
    assert b'format binary_little_endian 1.0' in lines
    n=int(next(l.split()[-1] for l in lines if l.startswith(b'element vertex ')))
    if not 0<n<=20000000 or Path(sys.argv[1]).stat().st_size-f.tell()!=15*n:raise ValueError('Expected XYZ float32 + RGB uint8')
    a=np.fromfile(f,'3f,3u1',count=n)['f0'].copy()
a=a[np.isfinite(a).all(1)&(abs(a)<100).all(1)]
if not len(a):raise ValueError('Empty cloud')
key=np.floor(a/.055).astype('i8')@np.array([10**8,10000,1])
idx=np.unique(key,return_index=True)[1]
with target.open('xb') as f:np.save(f,a[idx].astype('f'),allow_pickle=False)
