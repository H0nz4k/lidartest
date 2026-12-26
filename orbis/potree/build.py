"""Generate private Potree files offline except for hash-pinned renderer downloads."""
from pathlib import Path
import hashlib,io,os,shutil,tarfile,urllib.request,tempfile,sys
from convert import convert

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

if __name__=='__main__':
    os.umask(0o077)
    root=Path('/var/lib/hanzhub/lidar')
    seed=Path(sys.argv[1]).expanduser() if len(sys.argv)>1 else Path.home()/'HanzScan-01-09-ICP.ply'
    if not seed.is_file():seed=next((root/'maps').glob('*HanzScan-01-09-ICP.ply'),seed)
    if not seed.is_file():sys.exit('Chybí původní HanzScan-01-09-ICP.ply')
    out=root/'.orbis/potree'
    out.mkdir(parents=True,exist_ok=True)
    if out.resolve()!=out:sys.exit('Neočekávaná cesta')
    with tempfile.TemporaryDirectory(dir=out) as d:
        dest=Path(d)/'build'
        dest.mkdir()
        assets(dest,Path.home()/'.cache/orbis-potree')
        convert(seed,root,dest)
        checksum=hashlib.sha256()
        for f in sorted(dest.rglob('*')):
            if f.is_file():checksum.update(f.read_bytes())
        key=checksum.hexdigest()[:20]
        if not (out/key).exists():dest.rename(out/key)
        ptr=Path(d)/'active'
        ptr.write_text(key)
        ptr.replace(out/'active')
        print('Připraveno',key)
