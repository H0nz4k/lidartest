"""One writer. The source PLYs are immutable. Rebuildable previews and poses."""
import re,os,time,hashlib,fcntl,json,sys,tempfile,argparse
from pathlib import Path
import numpy as np
from align import register,voxel,rot,sample
from archive import ROOT,record,ID
from post import process

def atomic(path,write):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as t:
        write(t);t.flush();os.fsync(t.fileno())
    os.replace(t.name,path)

def save(path,data):
    atomic(path,lambda f:f.write(json.dumps(data,ensure_ascii=False,allow_nan=False).encode()))

def cloud(folder):
    with (folder/'scan.ply').open('rb') as f:
        header=[]
        while len(header)<80:
            l=f.readline(2048).strip()
            if l==b'end_header':break
            header.append(l)
        if b'format ascii 1.0' not in header:raise ValueError('Formát PLY')
        n=int(next(l.split()[-1] for l in header if l.startswith(b'element vertex ')))
        if not 0<n<=8000000:raise ValueError('Rozsah bodů')
        a=np.loadtxt(f,dtype='f',usecols=(0,1,2),max_rows=n,ndmin=2)
    if len(a)!=n or n!=record(folder)['points'] or not np.isfinite(a).all():raise ValueError('Vadná data')
    a[:,1]*=-1
    r=np.linalg.norm(a,axis=1)
    return voxel(a[(r>.20)&(r<20)])

def rebuild(root,work,state):
    x=np.load(Path(__file__).with_name('garden.npy'),allow_pickle=False) if work.name=='.orbis' else np.empty((0,3),'f')
    for k,item in state.items():
        if item['status']!='mapped':continue
        a=np.load(work/(k+'.npy'),allow_pickle=False)
        mat=np.asarray(item['matrix'])
        a=a@mat[:,:3].T+mat[:,3]
        x=voxel(np.vstack((x,a.astype('f'))))
    return x

def publish(root,work,state,x):
    maps=root/'maps'
    if maps.is_symlink():raise IOError('Symlink maps')
    maps.mkdir(exist_ok=True)
    garden=work.name=='.orbis'
    view=sample(x,220000)
    def write(f):
        f.write(('ply\nformat ascii 1.0\ncomment ORBIS garden\nelement vertex %d\nproperty float x\nproperty float y\nproperty float z\nend_header\n'%len(view)).encode())
        np.savetxt(f,view,fmt='%.3f')
    tmp=work/'publish.tmp';atomic(tmp,write)
    key=hashlib.sha256(tmp.read_bytes()).hexdigest()+('-ORBIS-Zahrada.ply' if garden else '-ORBIS-'+work.name+'.ply')
    old=work/'live.json'
    before=json.loads(old.read_text()) if old.exists() else {}
    path=maps/key
    if not path.exists():os.replace(tmp,path)
    else:tmp.unlink()
    save(work/'map.json',state)
    summary=dict(key=key,mapped=(9 if garden else 0)+sum(v['status']=='mapped' for v in state.values()),
                 review=[k for k,v in state.items() if v['status']=='review'],
                 errors=[k for k,v in state.items() if v['status']=='error'],updated=int(time.time()))
    summary['schema']=2
    poses=work/'stations.json'
    summary['stations']=json.loads(poses.read_text()) if poses.is_file() else []
    latest=None
    number=9 if garden else 0
    for scan,result in state.items():
        if result['status']=='mapped':
            latest=result;number+=1
            summary['stations'].append([str(number),*[row[3] for row in result['matrix']]])
    summary['fresh']=[]
    if latest and 'delta' in latest:
        delta=work/(latest['delta']+'.json')
        if delta.is_file():summary['fresh']=json.loads(delta.read_text())
    for prev in before.get('previous',[]):
        if prev not in (key,before.get('key')) and len(prev)==82 and prev.endswith('-ORBIS-Zahrada.ply') and '/' not in prev:
            (maps/prev).unlink(missing_ok=True)
    if not garden:
        for prev in before.get('previous',[]):
            if prev not in (key,before.get('key')) and re.fullmatch('[a-f0-9]{64}-ORBIS-'+work.name+r'[.]ply',prev):
                (maps/prev).unlink(missing_ok=True)
    if 'key' in before:
        summary['previous']=[before['key']] if before['key']!=key else before.get('previous',[])
    save(old,summary)
    print('Mapa',summary['mapped'],key,flush=True)

def merge(work,k,a,res,x):
    atomic(work/(k+'.npy'),lambda f:np.save(f,a,allow_pickle=False))
    mat=np.asarray(res['matrix'])
    placed=(a@mat[:,:3].T+mat[:,3]).astype('f')
    def keys(v):return np.floor(v/.055).astype('i8')@np.array([10000000000,100000,1])
    ids,idx=np.unique(keys(placed),return_index=True)
    novel=placed[idx[~np.isin(ids,keys(x))]]
    res['delta']=k+'-fresh'
    save(work/(res['delta']+'.json'),np.round(sample(novel,2400).astype(float),3).tolist())
    x=voxel(np.vstack((x,placed)))
    return x

def guided(root,work,state):
    request=work/'fit-request.json'
    if not request.exists():return
    reply=work/'fit-result.json'
    result={}
    try:
        job=json.loads(request.read_text())
        k=job['scan']
        result=dict(token=job['token'],scan=k,key=job['key'])
        live=json.loads((work/'live.json').read_text())
        if not ID.fullmatch(k) or state.get(k,{}).get('status')!='review' or job['key']!=live['key']:
            raise ValueError('Mapa se změnila. Otevři dopasování znovu.')
        if 'matrix' not in state[k]:raise ValueError('Tento sken nemá vhodný profil 360°.')
        folder=root/k
        if folder.is_symlink() or not record(folder):raise ValueError('Chybí původní sken.')
        a=cloud(folder)
        x=rebuild(root,work,state)
        if job['action']=='preview':
            hint=np.array(job['hint'],dtype=float)
            if hint.shape!=(3,) or not np.isfinite(hint).all() or hint[2] not in (1,2,4):raise ValueError('Neplatné okolí')
            fit=register(a,x,hint)
            fit['hint']=hint.tolist()
            mat=np.array(fit['matrix'])
            preview=sample(a,8000)@mat[:,:3].T+mat[:,3]
            result.update(stage='preview',fit=fit,points=preview[:,:2].round(3).tolist())
        elif job['action']=='apply':
            prior=json.loads(reply.read_text())
            if (prior.get('stage')!='preview' or prior['token']!=job['preview'] or
                prior['key']!=job['key'] or prior['scan']!=k or prior['fit']['reason']):
                raise ValueError('Návrh už neplatí nebo shoda nestačí.')
            fit=prior['fit']
            fit.update(status='mapped',guided=True)
            x=merge(work,k,a,fit,x)
            state.pop(k)
            state[k]=fit
            publish(root,work,state,x)
            result.update(stage='applied')
        else:raise ValueError('Neznámý požadavek')
    except Exception as exc:
        result.update(stage='error',message=str(exc)[:160])
    save(reply,result)
    request.unlink(missing_ok=True)

PROJECT=re.compile(r'garden|dum|dilna|les|solo|p[a-f0-9]{8}')
FIXED='20261225T072652Z'

def once(root,opts):
    base=root/'.orbis'
    base.mkdir(exist_ok=True)
    if base.resolve()!=base:raise ValueError('Neplatný archiv')
    projects=base/'projects'
    projects.mkdir(exist_ok=True)
    if projects.is_symlink():raise ValueError('Neplatná cesta')
    moves=base/'assignments.json'
    overrides=json.loads(moves.read_text()) if moves.exists() else {}
    groups={key:[] for key in ('garden','dum','dilna','les','solo')}
    for directory in projects.iterdir():
        if PROJECT.fullmatch(directory.name) and directory.is_dir() and not directory.is_symlink():
            groups.setdefault(directory.name,[])
    for folder in sorted(root.iterdir()):
        k=folder.name
        if not ID.fullmatch(k) or folder.is_symlink():continue
        try:
            if not record(folder):continue
            meta=json.loads((folder/'metadata.json').read_text())
        except (ValueError,OSError,AttributeError):continue
        project=overrides.get(k,meta.get('orbis_project','garden'))
        if not isinstance(project,str) or not PROJECT.fullmatch(project):project='solo'
        if k[:16]<=FIXED:project='garden'
        groups.setdefault(project,[]).append(folder)
    index=base/'projects.json'
    catalog={key:[f.name for f in files] for key,files in groups.items()}
    if opts.status:return process_group(root,base,opts,groups['garden'],catalog)
    if not index.exists() or json.loads(index.read_text())!=catalog:save(index,catalog)
    for project,files in groups.items():
        work=base if project=='garden' else projects/project
        if work.is_symlink():raise ValueError('Neplatný projekt')
        work.mkdir(exist_ok=True)
        if project=='solo':
            done=work/'done.json'
            seen=set(json.loads(done.read_text()) if done.exists() else [])
            for f in files:
                if f.name not in seen:
                    try:process(f)
                    except Exception as e:print('Archiv',f.name,e,flush=True)
                    seen.add(f.name);save(done,sorted(seen))
            continue
        if project!='garden' and (opts.exclude or opts.retry):continue
        process_group(root,work,opts,files,catalog)

def process_group(root,work,opts,paths,catalog):
    garden=work.name=='.orbis'
    db=work/'map.json'
    state=json.loads(db.read_text()) if db.exists() else {}

    if opts.status:
        print(json.dumps(state,indent=2,ensure_ascii=False));return
    moved={k for group,ids in catalog.items() if group!=('garden' if garden else work.name) for k in ids}
    removed=state.keys() & moved
    if removed:
        # Keep the immutable garden baseline. Re-anchor independent projects if necessary.
        if not garden and any(state[k].get('anchor') for k in removed):state={}
        else:state={k:v for k,v in state.items() if k not in removed}
    if not garden and not paths and not state:
        if removed:save(db,{})
        (work/'live.json').unlink(missing_ok=True)
        return
    dirty=bool(removed) or not (work/'live.json').exists()
    if not dirty:dirty=not (root/'maps'/json.loads((work/'live.json').read_text())['key']).is_file()
    if not dirty:dirty=json.loads((work/'live.json').read_text()).get('schema')!=2
    poses=work/'stations.json'
    if not dirty and poses.exists():dirty=poses.stat().st_mtime>(work/'live.json').stat().st_mtime
    if opts.exclude:
        if opts.exclude not in state:raise ValueError('Neznámé ID')
        state[opts.exclude]['status']='excluded';dirty=True
    if opts.retry:
        if state.get(opts.retry,{}).get('status') not in ('review','excluded','error'):raise ValueError('Neplatné ID k opakování')
        del state[opts.retry];dirty=True
    if not dirty and (work/"fit-request.json").is_file():
        guided(root,work,state)
        return
    pending=[p for p in paths if p.name[:16]>'20261225T072652Z' and p.name not in state]
    if not pending and not dirty:return
    x=rebuild(root,work,state)
    if dirty:publish(root,work,state,x)
    for folder in pending:
        k=folder.name
        try:
            if not record(folder):continue
            meta=json.loads((folder/'metadata.json').read_text())
            print('Sken',k,flush=True)
            a=cloud(folder)
            if meta.get('mode')!='continuous' or not meta.get('one_way') or meta.get('requested_arc')!=360:
                res=dict(reason='Mimo profil 360°')
            elif not garden and not len(x):
                if len(a)<100:res=dict(reason='Málo bodů pro základ projektu')
                else:res=dict(reason='',anchor=True,matrix=np.eye(3,4).tolist())
            else:res=register(a,x)
            res['status']='review' if res['reason'] else 'mapped'
            if res['status']=='mapped':
                x=merge(work,k,a,res,x)
        except Exception as e:res=dict(status='error',reason=str(e)[:200])
        state[k]=res
        publish(root,work,state,x)
        try:process(folder)
        except Exception as e:
            res['processing_error']=str(e)[:200];save(db,state);print('Postprocessing',k,e,flush=True)

if __name__=='__main__':
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    g=parser.add_mutually_exclusive_group()
    for flag in ('watch','status'):g.add_argument('--'+flag,action='store_true')
    for flag in ('exclude','retry'):g.add_argument('--'+flag)
    opt=parser.parse_args()
    with (ROOT/'.orbis-map.lock').open('a') as lock:
        if not opt.status:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        while True:
            once(ROOT,opt)
            if not opt.watch:break
            for _ in range(8):
                if (ROOT/".orbis/fit-request.json").is_file():break
                time.sleep(1)
