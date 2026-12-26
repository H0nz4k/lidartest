"""Read-only view of HUB2 archive, poses and active Potree snapshot."""
from datetime import datetime,timezone
import json,re,time
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path('/var/lib/hanzhub/lidar')
ID=re.compile(r'[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}')
KEY=re.compile('[a-f0-9]{20}')
ZONE=ZoneInfo('Europe/Prague')

def read(path):
    try:return json.loads(path.read_text())
    except FileNotFoundError:return {}

def active(out):
    try:key=(out/'active').read_text().strip()
    except FileNotFoundError:return '',{}
    if not KEY.fullmatch(key):raise ValueError('Neplatný ukazatel Potree')
    return key,read(out/key/'cloud.js')

def stamp(k):
    return datetime.strptime(k[:16],'%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc).astimezone(ZONE).strftime('%d.%m. %H:%M:%S')

PROJECT=re.compile('garden|dum|dilna|les|solo|p[a-f0-9]{8}')
def paths(root,project):
    if not PROJECT.fullmatch(project):raise ValueError('Projekt')
    base=root/'.orbis'
    out=base/'potree'
    if project=='garden':return base,out
    return base/'projects'/project,out/'p'/project

def report(root,project='garden'):
    work,out=paths(root,project)
    index=read(root/'.orbis/projects.json')
    state=read(work/'map.json')
    key,meta=active(out)
    ids=sorted((f.name for f in root.iterdir() if ID.fullmatch(f.name) and not f.is_symlink()
                and (f/'scan.ply').is_file()),reverse=True)
    if index:
        members=set(index.get(project,[]))
        ids=[k for k in ids if k in members]
    elif project!='garden':ids=[]
    previous=read(out/'status.json')
    history={r['id']:r for r in previous.get('scans',[])}
    now=int(time.time())
    scans=[]
    for k in ids:
        item=state.get(k,{}) if project!='solo' else {'status':'archive'}
        stage=item.get('status','pending' if k[:16]>'20261225T072652Z' else 'archive')
        old=history.get(k,{})
        changed=old.get('stage')!=stage
        result_at=(now if previous else None) if changed else old.get('result_at')
        meta_path=root/k/'metadata.json'
        try:
            info=read(meta_path) if not meta_path.is_symlink() and meta_path.is_file() else {}
        except (ValueError,OSError):info={}
        scans.append(dict(id=k,time=stamp(k),stage=stage,included=k in meta.get('accepted',[]),
                          written=int((root/k/'scan.ply').stat().st_mtime),complete=info.get('status')=='complete',
                          points=info.get('points'),result_at=result_at if stage not in ('pending','archive') else None,
                          reason=str(item.get('reason') or '')[:160]))
    sync=root/'.last-sync'
    transfer=read(root/'.orbis-transfer.json')
    return dict(project=project,projectNames=read(root/'.orbis/scanner-folders.json').get('names',{}),projects=list(index) or ['garden'],key=key,published=int((out/'active').stat().st_mtime) if key else None,
                review=sum(v.get('status')=='review' for v in state.values()),points=meta.get('points',0),stations=meta.get('stations',0),
                mapped=(9 if project=='garden' else 0)+sum(v.get('status')=='mapped' for v in state.values()) if (work/'map.json').exists() else (None if project=='garden' else 0),
                scans=scans,checked=int(time.time()),sync=int(sync.stat().st_mtime) if sync.exists() else None,
                transfer=transfer if time.time()-transfer.get('at',0)<100 and transfer.get('wait') else None)

if __name__=='__main__':
    s=report(ROOT)
    fmt=lambda ts: datetime.fromtimestamp(ts,ZONE).strftime('%d.%m. %H:%M:%S') if ts else 'nezjištěno'
    print('Poslední úspěšná synchronizace',fmt(s['sync']))
    if s['transfer']:print('Přenáší se',s['transfer']['percent'],'%')
    print('Mapa',s['mapped'],'stanovišť | Potree',s['stations'],'stanovišť,',s['points'],'bodů')
    print('Nejnovější skeny na HUB2 podle času měření')
    for row in s['scans'][:6]:
        desc={'mapped':'PŘIPOJEN', 'review':'KE KONTROLE','pending':'ČEKÁ NA ZPRACOVÁNÍ',
              'error':'CHYBA','excluded':'VYŘAZEN','archive':'ARCHIV'}.get(row['stage'],row['stage'])
        print(row['time'],row['id'],desc,row['reason'],'| v Potree' if row['included'] else '')
    if s['scans']:print(ROOT/s['scans'][0]['id']/'scan.ply')
