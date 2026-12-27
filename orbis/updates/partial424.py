"""ORBIS 4.24.0 · explicit import of a closed interrupted scan; no motor commands."""
import sys,os,subprocess,re,shutil,tempfile,json,hashlib,time
from pathlib import Path
import full422 as core
from full422 import need,send,read,transfer,log
VERSION='4.24.0'
core.V=VERSION
FILES={'metadata.json':1048576,'scan.ply':2147483648,**core.FILES}
SOURCE=r"""
from pathlib import Path
import sys,json,hashlib,re,os
root=Path.home()/'hanzscan-data'
sid=sys.argv[1]
if not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}',sid):raise ValueError('ID')
src=root/sid
paths=[src/'metadata.json',src/'scan.ply']
def stamps():
 if root.is_symlink() or src.is_symlink() or any(not p.is_file() or p.is_symlink() for p in paths) or (src/'scan.ply.tmp').exists():raise ValueError('Chybí uzavřený PLY')
 return [(p.stat().st_size,p.stat().st_mtime_ns) for p in paths]
before=stamps()
if not (0<before[0][0]<=1048576 and 0<before[1][0]<=2147483648):raise ValueError('Velikost')
m=json.loads(paths[0].read_bytes())
if m.get('id')!=sid or m.get('status') not in ('error','stopped') or m.get('processing'):raise ValueError('Sken není ukončený chybou nebo STOP')
for p,(size,_) in zip(paths,before):
 print(size,flush=True)
 h=hashlib.sha256()
 with p.open('rb') as f:
  while size:
   b=f.read(min(size,1048576))
   if not b:raise EOFError()
   sys.stdout.buffer.write(b);h.update(b);size-=len(b)
 print(json.dumps(h.hexdigest()),flush=True)
if stamps()!=before:raise ValueError('Změna během čtení')
"""
def checkmeta(folder,sid):
    m=json.loads((folder/'metadata.json').read_bytes())
    need(m['id']==sid and m['status'] in ('stopped','error') and not m.get('processing'),'Nejde o přerušený sken')
    n=m['points']
    need(type(n)==int and 0<n<=25000000,'Neplatný počet bodů')
    with (folder/'scan.ply').open('rb') as f:
        header=f.read(4096).split(b'end_header\n')
    need(len(header)>1 and b'\nelement vertex %d\n'%n in header[0],'Nesouhlasí PLY')
    return m

def receive(stream,folder,names):
    hashes={}
    for name in names:
        n=read(stream)
        need(type(n)==int and 0<n<=FILES[name],'Velikost '+name)
        need(shutil.disk_usage(folder).free>n+300000000,'Nedostatek místa')
        with (folder/name).open('xb') as f:hashes[name]=transfer(stream,f,n)
        need(hashes[name]==read(stream),'SHA-256 '+name)
    return hashes

def accept(root,sid,inp,out,device='cuda'):
    import fcntl
    os.umask(0o077)
    need(re.fullmatch(core.ID,sid),'ID')
    base=root/'.orbis-partials'
    need(not base.is_symlink() and not (root/sid).exists(),'Konflikt s běžným archivem')
    base.mkdir(exist_ok=True,mode=0o700)
    final=base/sid
    with open(base/'.import.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with tempfile.TemporaryDirectory(dir=base,prefix='.import-') as tmp:
            d=Path(tmp)
            hashes=receive(inp,d,FILES)
            m=checkmeta(d,sid)
            r=json.loads((d/'report.json').read_bytes())
            need(r['id']==sid and r['version']==VERSION and r['device']==device and r['sha256']==hashes['scan.ply'] and r['input']==m['points'] and r['source_status']==m['status'],'Nesouhlasí report')
            with (d/'detail.ply').open('rb') as f:header=f.read(1024).split(b'end_header\n',1)
            need(len(header)==2 and b'\nelement vertex %d\n'%r['detail'] in header[0] and (d/'detail.ply').stat().st_size==len(header[0])+11+12*r['detail'],'Neúplný detail')
            (d/'manifest.json').write_text(json.dumps(dict(files=hashes,sizes={k:(d/k).stat().st_size for k in FILES})))
            need(not final.is_symlink() and not (root/sid).exists(),'Konflikt ID')
            if final.exists():
                old=json.loads((final/'manifest.json').read_bytes())
                for k in FILES:
                    p=final/k
                    need(not p.is_symlink() and p.is_file(),'Neúplný starší import')
                    with p.open('rb') as f:need(hashlib.file_digest(f,'sha256').hexdigest()==old['files'][k],'Změněný starší import')
                need(all(old['files'][k]==hashes[k] for k in ('metadata.json','scan.ply')),'Jiný originál se stejným ID')
                send(out,dict(state='existing',sha256=hashes['scan.ply']))
            else:
                d.rename(final)
                send(out,dict(state='saved',files=hashes))

def compute(d,sid,digest,device='cuda'):
    m=checkmeta(d,sid)
    log(f"{sid} · {m['status']} · {m['points']} bodů · {m.get('passes')} / {m.get('passes_requested')} · {device}")
    # Preserve the last incomplete revolution without inferring an extra complete one.
    # No pass alignment estimated from incomplete rotations.
    core.V=VERSION
    r=core.process(d/'scan.ply',d,dict(id=sid+' / preruseno',points=m['points'],meta={'flip_z':m.get('flip_z') is True}),digest,device)
    r.update(id=sid,partial=True,source_status=m['status'],passes=m.get('passes'),passes_requested=m.get('passes_requested'))
    (d/'report.json').write_text(json.dumps(r,indent=2),encoding='utf8')
    log(f"{sid} · {r['gpu']} · {r['detail']} bodů po 5 mm · {r['triangles']} trojúhelníků")
    return r

def put(folder,out):
    hashes={}
    for name in FILES:
        path=folder/name
        n=path.stat().st_size
        send(out,n)
        with path.open('rb') as f:hashes[name]=transfer(f,out,n)
        send(out,hashes[name])
    return hashes

def run(sid,scanner,hub):
    import torch
    need(torch.cuda.is_available(),'Compute nemá CUDA')
    need(re.fullmatch(core.ID,sid) and re.fullmatch(r'bird@[A-Za-z0-9.-]+',scanner) and re.fullmatch(r'hanz@[A-Za-z0-9.-]+',hub),'Neplatný cíl')
    base=core.HOME/'results'/VERSION
    base.mkdir(parents=True,exist_ok=True)
    cmd=['ssh','-T','-o','ConnectTimeout=12','-o','ServerAliveInterval=20','-o','ServerAliveCountMax=3']
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        d=Path(tmp)
        log(sid+' · čtu metadata a PLY na skeneru')
        with subprocess.Popen(cmd+[scanner,'python3 - '+sid],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
            p.stdin.write(SOURCE.encode());p.stdin.close()
            hashes=receive(p.stdout,d,['metadata.json','scan.ply'])
            need(p.wait()==0,'Čtení skeneru selhalo')
        compute(d,sid,hashes['scan.ply'])
        log(sid+' · ukládám na HUB2')
        with subprocess.Popen(cmd+[hub,'python3 -u ~/.local/lib/orbis-ai/partial424.py --accept '+sid],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
            uploaded=put(d,p.stdin)
            p.stdin.close()
            result=read(p.stdout)
            need(p.wait()==0 and (result.get('files')==uploaded or (result.get('state')=='existing' and result.get('sha256')==uploaded['scan.ply'])),'HUB2 nepotvrdil výsledek')
        log(sid+' · HUB2 potvrzeno · '+result['state'])
        final=base/sid
        if not final.exists():d.rename(final)
        if hasattr(os,'startfile') and (final/'preview.png').is_file():os.startfile(str(final/'preview.png'))
if __name__=='__main__':
    if sys.argv[1]=='--accept':accept(Path('/var/lib/hanzhub/lidar'),sys.argv[2],sys.stdin.buffer,sys.stdout.buffer)
    else:run(*sys.argv[1:])
