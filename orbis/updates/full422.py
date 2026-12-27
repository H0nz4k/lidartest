"""ORBIS 4.22.0. One SSH channel per original, no web listener."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
V='4.22.0'
ID=r'[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}'
FILES={'detail.ply':450000000,'surface.ply':60000000,'preview.png':12000000,'report.json':32768}
HOME=Path.home()/'ORBIS-AI'
def need(ok,msg):
    if not ok: raise ValueError(msg)

def transfer(src,dst,n):
    h=hashlib.sha256()
    while n:
        b=src.read(min(n,1048576))
        if not b: raise EOFError('Přerušený přenos')
        h.update(b)
        dst.write(b)
        n-=len(b)
    return h.hexdigest()

def send(out,obj):
    out.write(json.dumps(obj,allow_nan=False).encode()+b'\n')
    out.flush()

def read(inp):
    line=inp.readline(262145)
    need(line.endswith(b'\n'),'Chybí zpráva SSH')
    return json.loads(line)

def fingerprint(folder):
    result=[]
    for name in ('scan.ply','metadata.json'):
        p=folder/name
        need(p.is_file() and not p.is_symlink(),'Chybí originál')
        st=p.stat()
        result.extend([st.st_size,st.st_mtime_ns])
    return result

def serve(root,inp,out,expected_device="cuda"):
    import fcntl,signal
    signal.alarm(3600)
    os.umask(0o077)
    req=read(inp)
    first=req.get('first','')
    target=root/'.orbis-full-4.22.0'
    need(not target.is_symlink(),'Neplatný adresář')
    target.mkdir(exist_ok=True,mode=0o700)
    lock=open(target/'.lock','a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return send(out,{'state':'busy'})
    for p in target.glob('.stage-*'):
        if p.is_dir() and not p.is_symlink():shutil.rmtree(p)
    for folder in sorted(root.iterdir(),key=lambda p:(p.name==first,p.name),reverse=True):
        sid=folder.name
        if not re.fullmatch(ID,sid) or folder.is_symlink() or sid in req['skip']:continue
        try:
            stamp=fingerprint(folder)
            if not (0<stamp[0]<=2147483648 and stamp[2]<8388608):continue
            meta=json.loads((folder/'metadata.json').read_bytes())
            n=meta['points']
            if meta['status']!='complete' or type(n)!=int or not 0<n<=25000000:continue
            final=target/sid
            if final.is_symlink():continue
            if final.exists():
                try:record=json.loads((final/'manifest.json').read_bytes())
                except (ValueError,OSError):record={}
                if record.get('stamp')==stamp and all((final/k).is_file() and (final/k).stat().st_size==record.get('sizes',{}).get(k) for k in FILES):continue
        except (OSError,ValueError,TypeError,KeyError):continue
        break
    else:return send(out,{'state':'idle'})
    info={k:meta.get(k) for k in ('pass_counts','alignment','flip_z')}
    send(out,dict(state='job',id=sid,size=stamp[0],points=n,meta=info))
    with open(folder/'scan.ply','rb') as f:digest=transfer(f,out,stamp[0])
    send(out,digest)
    need(read(inp)==digest,'Nesouhlasí vstup')
    with tempfile.TemporaryDirectory(dir=target,prefix='.stage-') as tmp:
        stage=Path(tmp)
        hashes={}
        for name,limit in FILES.items():
            size=read(inp)
            need(type(size)==int and 0<size<=limit,'Velikost výsledku')
            need(shutil.disk_usage(target).free>size+256000000,'Málo místa na HUB2')
            with open(stage/name,'xb') as f:hashes[name]=transfer(inp,f,size)
            need(read(inp)==hashes[name],'Poškozený výstup')
        r=json.loads((stage/'report.json').read_bytes())
        need(r['sha256']==digest and r['input']==n and r['id']==sid and r['version']==V and r['device']==expected_device,'Nesouhlasí report')
        need(fingerprint(folder)==stamp,'Změna zdroje')
        (stage/'manifest.json').write_text(json.dumps(dict(stamp=stamp,files=hashes,sizes={k:(stage/k).stat().st_size for k in FILES})))
        if final.exists():final.rename(target/('.previous-'+sid+'-'+str(time.time_ns())))
        stage.rename(final)
    send(out,hashes)

def load_points(path,n):
    import numpy as np
    with open(path,'rb') as f:
        need(f.readline(100).strip()==b'ply' and f.readline(100).strip()==b'format ascii 1.0','Očekávám ASCII PLY')
        cols=[]
        count=None
        while f.tell()<16384:
            line=f.readline(16384).split()
            if line==[b'end_header']:break
            if line[:2]==[b'element',b'vertex']:count=int(line[2])
            if line[:1]==[b'property']:cols.append(line[-1])
        else:raise ValueError('Hlavička PLY')
        need(count==n and cols[:3]==[b'x',b'y',b'z'],'Nesouhlasí PLY a metadata')
        xyz=np.loadtxt(f,comments=None,dtype=np.float32,ndmin=2)
        need(xyz.shape==(n,len(cols)) and np.isfinite(xyz).all() and np.abs(xyz[:,:3]).max()<1000,'Neúplná data')
        return xyz[:,:3].copy()

def ply(path,p,faces=None):
    import numpy as np
    with open(path,'wb') as f:
        h=f'ply\nformat binary_little_endian 1.0\ncomment metres\nelement vertex {len(p)}\nproperty float x\nproperty float y\nproperty float z\n'
        if faces is not None:h+=f'element face {len(faces)}\nproperty list uchar int vertex_indices\n'
        f.write((h+'end_header\n').encode())
        p.astype('<f4',copy=False).tofile(f)
        if faces is not None:
            rows=np.empty(len(faces),dtype=[('n','u1'),('idx','<i4',3)])
            rows['n']=3
            rows['idx']=faces
            rows.tofile(f)

def geometry(xyz,m,device):
    import torch,math
    p=torch.from_numpy(xyz).to(device)
    if m.get('flip_z'):p[:,2].neg_()
    counts=m.get('pass_counts') or []
    angles=m.get('alignment') or []
    if angles:
        need(counts and sum(counts)==len(p) and len(angles)==len(counts),'Neplatné průjezdy')
        i=0
        for n,a in zip(counts,angles):
            need(type(n)==int and n>=0,'Počet bodů')
            rad=math.radians(float((a or {}).get('deg') or 0))
            need(math.isfinite(rad),'Úhel')
            c,s=math.cos(rad),math.sin(rad)
            xy=p[i:i+n,:2]
            xy[:]=xy@p.new_tensor([[c,s],[-s,c]])
            i+=n
    # Retain all hits in each 5 mm cell, including single returns.
    k=torch.floor(p/.005).long()+524288
    key=(k[:,0]<<40)|(k[:,1]<<20)|k[:,2]
    del k
    keys,idx,num=torch.unique(key,return_inverse=True,return_counts=True)
    detail=p.new_zeros((len(keys),3))
    detail.index_add_(0,idx,p)
    detail/=num[:,None]
    del keys,key,idx,num
    # Closest measured surface per angular cell. No bridge over gaps or depth steps.
    w,h=1440,720
    r=torch.linalg.vector_norm(p,dim=1)
    x=((torch.atan2(p[:,1],p[:,0])/math.pi+1)*(w/2)).long()%w
    y=((torch.asin((p[:,2]/r.clamp_min(1e-8)).clamp(-1,1))/math.pi+.5)*h).long().clamp(0,h-1)
    bins=y*w+x
    z=r.new_full((h*w,),float('inf'))
    r[r<.03]=float('inf')
    z.scatter_reduce_(0,bins,r,'amin')
    best=torch.full_like(z,len(p),dtype=torch.long)
    ix=torch.where((r==z[bins])&r.isfinite())[0]
    best.scatter_reduce_(0,bins[ix],ix,'amin')
    ok=best<len(p)
    v=p[best[ok]]
    ids=torch.where(ok,ok.long().cumsum(0)-1,-1).reshape(h,w)
    right=ids.roll(-1,1)
    a,b,c,d=ids[:-1],right[:-1],ids[1:],right[1:]
    faces=torch.cat([torch.stack(t,-1).reshape(-1,3) for t in ((a,b,c),(b,d,c))])
    faces=faces[(faces>=0).all(1)]
    tri=v[faces]
    faces=faces[((tri-tri.roll(1,1)).square().sum(2)<.10**2).all(1)]
    return detail.cpu().numpy(),v.cpu().numpy(),faces.cpu().numpy()

def preview(folder,p,r):
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont
    bg='#07131e'
    canvas=Image.new('RGB',(1800,1080),bg)
    draw=ImageDraw.Draw(canvas)
    def label(x,y,t,size,color='#e5edf5'):
        for name in ('C:/Windows/Fonts/segoeui.ttf','DejaVuSans.ttf'):
            try:font=ImageFont.truetype(name,size);break
            except OSError:pass
        else:font=ImageFont.load_default()
        draw.text((x,y),t,font=font,fill=color)
    fmt=lambda n:f'{n:,}'.replace(',',' ')
    label(46,27,'ORBIS   /   4.22     +     '+r['id'],29)
    label(46,79,fmt(r['input'])+' vstupních bodů     /     '+fmt(len(p))+' buněk 5 mm     /     '+fmt(r['triangles'])+' trojúhelníků',25,'#68e1cf')
    label(46,1020,r['gpu']+'    •    Barva podle výšky    /    pohledy oříznuté podle 0,5.–99,5. percentilu',21,'#96acbf')
    low,high=np.percentile(p[:,2],[.5,99.5])
    def view(box,title,u,v,d,cut):
        x,y,w,h=box
        label(x,y-42,title,23)
        q=p[p[:,2]<cut] if cut is not None else p
        if not len(q):return
        a,b,z=(q@np.array([u,v,d],np.float32).T).T
        bounds=np.percentile([a,b],[.5,99.5],axis=1)
        scale=min((w-32)/max(.01,bounds[1,0]-bounds[0,0]),(h-32)/max(.01,bounds[1,1]-bounds[0,1]))
        i=((a-bounds[:,0].mean())*scale+w/2).astype(int)
        j=(-(b-bounds[:,1].mean())*scale+h/2).astype(int)
        ok=(i>=0)&(i<w)&(j>=0)&(j<h)
        px=j[ok]*w+i[ok]
        depth=np.full(h*w,-np.inf,np.float32)
        np.maximum.at(depth,px,z[ok])
        pick=z[ok]==depth[px]
        ids=px[pick]
        lut=np.array([[45,102,192],[22,200,215],[125,241,192],[255,201,97],[254,121,79]])
        f=np.clip((q[ok,2][pick]-low)/max(.01,high-low),0,1)
        rgb=np.stack([np.interp(f,np.linspace(0,1,5),c) for c in lut.T],1)
        img=np.empty((h*w,3),np.uint8)
        img[:]=[11,28,41]
        img[ids]=rgb
        canvas.paste(Image.fromarray(img.reshape(h,w,3)),(x,y))
        length=next((k for k in (2,1,.5,.2,.1,.05,.01) if k*scale<w*.23),.001)
        draw.line((x+22,y+h-24,x+22+scale*length,y+h-24),fill='white',width=3)
        label(x+22,y+h-55,f'{length} m',18)
    cut=low+.78*(high-low)
    view((44,205,1010,780),'01    Šikmý řez bez horní části',(.8,.6,0),(-.42,.56,.714),(.428,-.571,.7),cut)
    view((1080,205,676,352),'02    Půdorys řezu',(1,0,0),(0,1,0),(0,0,1),cut)
    view((1080,633,676,352),'03    Pohled z boku • celá výška',(1,0,0),(0,0,1),(0,-1,0),None)
    canvas.save(folder/'preview.png')

def process(path,folder,job,digest,device='cuda'):
    import torch
    t=time.monotonic()
    gpu=torch.cuda.get_device_name(0) if device=='cuda' else 'CPU / test'
    xyz=load_points(path,job['points'])
    p,v,f=geometry(xyz,job['meta'],device)
    ply(folder/'detail.ply',p)
    ply(folder/'surface.ply',v,f)
    r=dict(id=job['id'],version=V,device=device,gpu=gpu,input=len(xyz),sha256=digest,voxel_mm=5,detail=len(p),vertices=len(v),triangles=len(f),aligned=bool(job['meta'].get('alignment')),flip_z=bool(job['meta'].get('flip_z')))
    preview(folder,p,r)
    r['seconds']=round(time.monotonic()-t,2)
    (folder/'report.json').write_text(json.dumps(r,indent=2),encoding='utf8')
    return r

def log(msg):
    s=time.strftime('%Y-%m-%d %H:%M:%S')+' ORBIS '+V+' '+msg
    print(s,flush=True)
    with open(HOME/'full.log','a',encoding='utf8') as f:print(s,file=f)

def client(inp,out,skip,first,device="cuda"):
    send(out,dict(first=first,skip=list(skip)))
    job=read(inp)
    if job['state']!='job':return False
    sid=job['id']
    need(re.fullmatch(ID,sid) and 0<job['size']<=2147483648 and 0<job['points']<=25000000,'Neplatná úloha')
    skip[sid]=time.time()+900
    log(f"{sid} · stahuji originál · {job['points']} bodů")
    results=HOME/'results'/V
    results.mkdir(parents=True,exist_ok=True)
    need(shutil.disk_usage(results).free>job['size']+600000000,'Málo místa na MSI')
    with tempfile.TemporaryDirectory(dir=results) as tmp:
        folder=Path(tmp)
        path=folder/'scan.ply'
        with open(path,'xb') as f:digest=transfer(inp,f,job['size'])
        need(digest==read(inp),'Poškozený originál')
        log(sid+' · SHA-256 OK · zpracovávám na '+device)
        r=process(path,folder,job,digest,device)
        path.unlink()
        log(f"{sid} · {r['gpu']} · {r['detail']} buněk · vracím na HUB2")
        send(out,digest)
        hashes={}
        for name in FILES:
            p=folder/name
            size=p.stat().st_size
            send(out,size)
            with open(p,'rb') as f:hashes[name]=transfer(f,out,size)
            send(out,hashes[name])
        dest=results/sid
        if dest.exists():dest.rename(results/(sid+'-'+str(time.time_ns())))
        folder.rename(dest)
        need(read(inp)==hashes,'HUB2 nepotvrdil zápis')
        log(f"{sid} · HUB2 potvrzeno · {dest/'preview.png'}")
    if sid==first and hasattr(os,'startfile'):
        try:os.startfile(str(dest/'preview.png'))
        except OSError:log('Náhled otevři ze složky výsledků.')
    skip.pop(sid,None)
    return True

def loop():
    first=os.environ.get('ORBIS_FIRST_SCAN','')
    skip={}
    log('Automatické zpracování originálů spuštěno · priorita '+(first or 'nejnovější'))
    cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=10','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=2',os.environ['ORBIS_HUB'],'python3 -u ~/.local/lib/orbis-ai/full422.py']
    while True:
        skip={k:v for k,v in skip.items() if v>time.time()}
        try:
            with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
                try:worked=client(proc.stdout,proc.stdin,skip,first)
                finally:
                    proc.stdin.close()
                    if proc.poll() is None:proc.terminate()
            time.sleep(3 if worked else 60)
        except Exception as e:
            log('Chyba · '+str(e)[:250])
            time.sleep(30)
if __name__=='__main__':serve(Path('/var/lib/hanzhub/lidar'),sys.stdin.buffer,sys.stdout.buffer)
