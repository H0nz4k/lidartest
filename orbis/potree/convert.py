"""Lossless point count, Potree 1.7 octree. Only read an immutable seed and accepted scans."""
import argparse, json, re, struct
from pathlib import Path
import numpy as np

def header(f):
    lines=[]
    for _ in range(256):
        line=f.readline(2048).decode('ascii').strip()
        if line=='end_header':break
        lines.append(line)
    else:raise ValueError('PLY header')
    count=int(next(x.split()[-1] for x in lines if x.startswith('element vertex ')))
    if not 0<count<=100_000_000:raise ValueError('PLY count')
    return lines,count

def sources(seed,root,state=None):
    if seed is not None:
        with seed.open('rb') as f:
            lines,n=header(f)
            props=[l.split()[1:] for l in lines if l.startswith('property ')]
            if 'format binary_little_endian 1.0' not in lines or props!=[['float',c] for c in 'xyz']+[['uchar',c] for c in ('red','green','blue')] or seed.stat().st_size!=f.tell()+15*n:
                raise ValueError('Vyžadována původní binární mapa 01–09 (XYZ + RGB)')
            yield seed,n,f.tell(),None
    db=root/'.orbis/map.json'
    if state is None:state=json.loads(db.read_text()) if db.exists() else {}
    for k,item in sorted(state.items()):
        if item.get('status')!='mapped':continue
        if not re.fullmatch(r'\d{8}T\d{6}Z-[a-f0-9]{8}',k) or k[:16]<='20261225T072652Z':raise ValueError(k)
        path=root/k/'scan.ply'
        if path.is_symlink() or path.parent.is_symlink():raise ValueError(k)
        with path.open('rb') as f:
            lines,n=header(f)
            if 'format ascii 1.0' not in lines or [x.split()[-1] for x in lines if x.startswith('property ')][:3]!=list('xyz'):raise ValueError(k)
            mat=np.array(item['matrix'],dtype=float)
            if mat.shape!=(3,4) or not np.isfinite(mat).all():raise ValueError(k)
            yield path,n,f.tell(),mat

def convert(seed,root,dest,state=None):
    files=list(sources(seed,root,state))
    n=sum(x[1] for x in files)
    data=dest/'data/r'
    data.mkdir(parents=True)
    pos=np.empty((n,3),'f')
    rgb=np.empty((n,3),'u1')
    start=0
    for i,(path,count,offset,mat) in enumerate(files):
        print(path.name,count,flush=True)
        end=start+count
        if mat is None:
            raw=np.memmap(path,dtype='<3f,3u1',mode='r',offset=offset,shape=count)
            pos[start:end]=raw['f0']
            rgb[start:end]=raw['f1']
            del raw
        else:
            with path.open('rb') as f:
                f.seek(offset)
                for k in range(start,end,100000):
                    size=min(100000,end-k)
                    a=np.loadtxt(f,dtype='f',usecols=(0,1,2),max_rows=size,ndmin=2)
                    if len(a)!=size:raise ValueError(path)
                    a[:,1]*=-1
                    pos[k:k+size]=a@mat[:,:3].T+mat[:,3]
            rgb[start:end]=[(71,230,193),(255,167,78),(125,184,255),(238,103,145)][(i-1)%4]
        start=end
    if not np.isfinite(pos).all():raise ValueError('Neplatné XYZ')
    lo=pos.min(0).astype(float);hi=pos.max(0).astype(float)
    side=float(np.ceil(max(hi-lo)+.001))
    if side>4000:raise ValueError('Rozsah mapy')
    nodes={}
    scale=1e-6
    def write(name,idx,origin,width):
        size=len(idx) if len(idx)<=160000 or len(name)>=14 else 110000
        take=idx[:size]
        block=np.empty(size,dtype='<3u4,4u1')
        block['f0']=np.rint((pos[take].astype(float)-origin)/scale)
        block['f1'][:,:3]=rgb[take]
        block['f1'][:,3]=255
        block.tofile(data/(name+'.bin'))
        rest=idx[size:]
        mask=0
        if len(rest):
            half=width/2
            code=np.zeros(len(rest),'u1')
            for axis,bit in enumerate((4,2,1)):
                code|=(pos[rest,axis].astype(float)>=origin[axis]+half).astype('u1')*bit
            for j in range(8):
                sub=rest[code==j]
                if len(sub):
                    mask|=1<<j
                    write(name+str(j),sub,origin+half*np.array([j>>2,(j>>1)&1,j&1]),half)
        nodes[name]=(mask,size)
    ids=np.arange(n,dtype='i4')
    np.random.default_rng(42).shuffle(ids)
    write('r',ids,lo,side)
    names=sorted(nodes,key=lambda x:(len(x),x))
    if sum(nodes[k][1] for k in names)!=n:raise RuntimeError('Počet bodů')
    (data/'r.hrc').write_bytes(b''.join(struct.pack('<BI',*nodes[k]) for k in names))
    def box(b):return dict(zip(('lx','ly','lz','ux','uy','uz'),[*lo,*b]))
    meta=dict(version='1.7',octreeDir='data',points=n,boundingBox=box(lo+side),tightBoundingBox=box(hi),
              hierarchyStepSize=16,pointAttributes=['POSITION_CARTESIAN','COLOR_PACKED'],scale=scale,
              spacing=side/128,projection='',stations=(8 if seed is not None else 0)+len(files),height=np.percentile(pos[:,2],[2,98]).tolist(),
              center=np.median(pos,0).tolist(),accepted=[x[0].parent.name for x in files[int(seed is not None):]])
    (dest/'cloud.js').write_text(json.dumps(meta))
    print(n,'bodů',len(nodes),'uzlů',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('seed','root','dest'):p.add_argument(arg,type=Path)
    a=p.parse_args()
    convert(a.seed,a.root,a.dest)
