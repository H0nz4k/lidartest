"""Generate private Potree files offline except for hash-pinned renderer downloads."""
from pathlib import Path
import hashlib,io,os,shutil,tarfile,urllib.request,tempfile,sys

HERE=Path(__file__).resolve().parent
def assets(dest,cache):
    cache.mkdir(parents=True,exist_ok=True)
    for name,pin,files in [
        ('potree-core-2.0.17','d381e97f2d042b0124ec0066a7da451c6568c1b577ac5a928c0abad8a4d14828',
            {'dist/index.js':'potree.js','LICENSE':'potree.txt'}),
        ('three-0.154.0','e94c89435b13978ee76ed70cfbca3a0d4234524def0ca244316ed2819268475b',
            {'build/three.module.js':'three.js','examples/jsm/controls/OrbitControls.js':'orbit.js','LICENSE':'three.txt'})]:
        f=cache/(name+'.tgz')
        if not f.exists():
            url='https://registry.npmjs.org/'+name.rsplit('-',1)[0]+'/-/'+f.name
            with urllib.request.urlopen(url,timeout=60) as response:
                raw=response.read(24000000)
        else:raw=f.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=pin:raise ValueError('Nesouhlasí balíček '+name)
        if not f.exists():f.write_bytes(raw)
        with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as tar:
            for src,out in files.items():
                (dest/out).write_bytes(tar.extractfile('package/'+src).read())
    for name in ('index.html','viewer.js'):shutil.copyfile(HERE/name,dest/name)

import fcntl,json,time
from status import PROJECT,paths,ROOT,KEY,active,read,report

def put(path,text):
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as f:
        f.write(text)
    os.replace(f.name,path)

def fingerprint(seed,root,state):
    def identity(p):
        s=p.stat()
        return [s.st_size,s.st_mtime_ns,s.st_ino]
    from status import ID
    entries=[identity(seed)] if seed else []
    for k,v in sorted(state.items()):
        if v['status']!='mapped':continue
        if not ID.fullmatch(k):raise ValueError(k)
        entries.append([k,v['matrix'],identity(root/k/'scan.ply')])
    code=[(HERE/n).read_bytes() for n in ('convert.py','build.py','index.html','viewer.js')]
    return hashlib.sha256(json.dumps(entries,allow_nan=False).encode()+b''.join(code)).hexdigest()

def validate(dest):
    meta=read(dest/'cloud.js')
    h=(dest/'data/r/r.hrc').read_bytes()
    if not h or len(h)%5 or sum(int.from_bytes(h[i+1:i+5],'little') for i in range(0,len(h),5))!=meta['points']:
        raise ValueError('Neúplná hierarchie')
    if sum(f.stat().st_size for f in (dest/'data/r').glob('*.bin'))!=16*meta['points']:
        raise ValueError('Neúplná data')

def prune(out,current):
    # Only remove derived snapshots marked by this builder. Keep the previous
    # version and a grace period for viewers still fetching older nodes.
    old=sorted((p for p in out.iterdir() if KEY.fullmatch(p.name) and p.name!=current
                and not p.is_symlink() and (p/'.generated').is_file()),key=lambda p:p.stat().st_mtime,reverse=True)
    for p in old[1:]:
        if time.time()-p.stat().st_mtime>900:shutil.rmtree(p)

def refresh(root,seed,cache,project='garden'):
    work,out=paths(root,project)
    if out.resolve()!=out or work.resolve()!=work:raise ValueError('Neočekávaná cesta')
    out.mkdir(parents=True,exist_ok=True)
    if out.resolve()!=out:raise ValueError('Neočekávaná cesta')
    def publish(stage):
        data=report(root,project)
        data['build']=stage
        put(out/'status.json',json.dumps(data,ensure_ascii=False))
    with (out/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        try:
            state=read(work/'map.json')
            old,meta=active(out)
            if meta.get('accepted') and not (work/'map.json').exists():
                raise RuntimeError('Chybí map.json')
            if not seed and not any(v.get('status')=='mapped' for v in state.values()):
                (out/'active').unlink(missing_ok=True)
                publish('empty')
                return ''
            sig=fingerprint(seed,root,state)
            if old and meta and (out/old/'.generated').is_file() and (out/old/'.generated').read_text()==sig:
                publish('ready')
                prune(out,old)
                return old
            publish('building')
            from convert import convert
            with tempfile.TemporaryDirectory(dir=out) as d:
                dest=Path(d)/'build'
                dest.mkdir()
                assets(dest,cache)
                convert(seed,root,dest,state)
                validate(dest)
                if fingerprint(seed,root,read(work/'map.json'))!=sig:
                    publish('queued')
                    print('Mapa se změnila, opakuji v příštím cyklu.')
                    return old
                checksum=hashlib.sha256(sig.encode())
                for f in sorted(dest.rglob('*')):
                    if f.is_file():checksum.update(f.read_bytes())
                key=checksum.hexdigest()[:20]
                (dest/'.generated').write_text(sig)
                if not (out/key).exists():dest.rename(out/key)
                else:validate(out/key)
                put(out/'active',key)
                publish('ready')
                prune(out,key)
                print('Potree',key,flush=True)
                return key
        except Exception:
            publish('error')
            raise

if __name__=='__main__':
    os.umask(0o077)
    config=HERE/'seed.txt'
    seed=Path(sys.argv[1]).expanduser() if len(sys.argv)>1 else (
         Path(config.read_text()) if config.exists() else Path.home()/'HanzScan-01-09-ICP.ply')
    if not seed.is_file():seed=next((ROOT/'maps').glob('*HanzScan-01-09-ICP.ply'),seed)
    cache=Path.home()/'.cache/orbis-potree'
    failed=[]
    for project in read(ROOT/'.orbis/projects.json') or ['garden']:
        if not PROJECT.fullmatch(project):raise ValueError('Projekt')
        try:refresh(ROOT,seed if project=='garden' else None,cache,project)
        except Exception as exc:
            print(project,repr(exc),flush=True)
            failed.append(project)
    if failed:raise SystemExit('Selhal převod: '+', '.join(failed))
