
# ORBIS result index 4.23.0. Read-only, no user-supplied path.
def orbis_results(root, rows):
    import json, os, re, stat
    from pathlib import Path
    def safe(p):
        return not any(x.is_symlink() for x in (p,*p.parents))
    def record(p):
        if not safe(p) or not p.is_file() or p.stat().st_size>131072:raise ValueError()
        data=json.loads(p.read_bytes())
        if not isinstance(data,dict):raise ValueError()
        return data
    valid={s['id']:s for s in rows if re.fullmatch(r'\d{8}T\d{6}Z-[a-f0-9]{8}',s.get('id','')) and s.get('files',{}).get('scan.ply')}
    found={}
    for s in valid.values():s['results']=[]
    def add(folder,full):
        r=record(folder/'report.json')
        sid=r.get('id' if full else 'scan')
        if not isinstance(sid,str) or sid not in valid:return
        src=root/sid/'scan.ply'
        if not safe(src) or not src.is_file():return
        if full:
            if folder.name!=sid or r.get('version')!='4.22.0':return
            manifest=record(folder/'manifest.json')
            meta=src.with_name('metadata.json')
            if not safe(meta):return
            stamp=[v for p in (src,meta) for v in (p.stat().st_size,p.stat().st_mtime_ns)]
            if stamp!=manifest.get('stamp'):return
            key='full422'
            label='ORBIS 4.22'
            count,total,mm=r.get('detail'),r.get('input'),r.get('voxel_mm')
            device=r.get('gpu')
        else:
            if r.get('id')!=folder.name or r.get('task')!='lidar-v1':return
            key='compute-'+folder.name
            label='Compute'
            count,total,mm=r.get('points_out'),r.get('points_in'),r.get('mm')
            device=r.get('device')
        if type(total)!=int or type(count)!=int or not 0<count<=total<=25000000:return
        if valid[sid].get('points') not in (None,total):return
        if type(mm)!=int or not 1<=mm<=1000:return
        p=folder/'detail.ply'
        if not safe(p) or not p.is_file() or p.stat().st_nlink!=1:return
        with p.open('rb') as f:
            head=f.read(1024).split(b'end_header\n',1)
        if len(head)!=2:return
        lines=head[0].decode('ascii').splitlines()
        attrs=['property float '+k for k in ('x','y','z')]
        if not full:attrs+=['property float '+k for k in ('nx','ny','nz')]+['property uchar '+k for k in ('red','green','blue')]
        if [l for l in lines if not l.startswith('comment ')]!=['ply','format binary_little_endian 1.0','element vertex '+str(count)]+attrs:return
        size=len(head[0])+11+count*(12 if full else 27)
        if p.stat().st_size!=size:return
        info=dict(key=key,label=label,points=count,mm=mm,gpu='NVIDIA' in str(device),mirror=bool(r.get('mirror')),flip=bool(r.get('flip_z' if full else 'flip')))
        valid[sid]['results'].append(info)
        found[sid,key]=(p,size)
    errors=(ValueError,TypeError,OSError,KeyError,RecursionError,OverflowError)
    for sid in valid:
        try:add(root/'.orbis-full-4.22.0'/sid,True)
        except errors:pass
    base=Path(os.environ.get('COMPUTE_HOME','/home/hanz/.local/share/compute'))/'results'
    try:
        if base.is_absolute() and safe(base):
            for folder in sorted(base.iterdir(),reverse=True):
                if not re.fullmatch(r'\d{8}-\d{6}-[a-f0-9]{8}',folder.name):continue
                try:add(folder,False)
                except errors:pass
    except OSError:pass
    return found

def orbis_detail(handler,store):
    import os,shutil,re,json,stat
    def error(code):return handler.send_content(b'{}','application/json',code)
    handler.close_connection=True
    try:
        length=handler.headers.get('Content-Length','')
        if handler.headers.get('Transfer-Encoding') or not re.fullmatch('[1-9][0-9]{0,2}',length):return error(400)
        request=json.loads(handler.rfile.read(int(length)))
        if not isinstance(request,dict):return error(400)
        sid,key=request.get('id'),request.get('key')
        if not isinstance(sid,str) or not store.ID.fullmatch(sid) or not isinstance(key,str):return error(400)
        if not re.fullmatch(r'full422|compute-\d{8}-\d{6}-[a-f0-9]{8}',key):return error(400)
        row=store.record(store.ROOT/sid)
        if not row or row.get('id')!=sid:return error(404)
        item=orbis_results(store.ROOT,[row]).get((sid,key))
        if not item:return error(404)
        path,size=item
        f=os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb')
    except (ValueError,RecursionError,TypeError):return error(400)
    except OSError:return error(404)
    with f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size!=size or st.st_nlink!=1:return error(404)
        handler.send_response(200)
        handler.send_header('Content-Type','application/octet-stream')
        handler.send_header('Content-Length',str(size))
        handler.send_header('Cache-Control','private, no-store')
        handler.send_header('X-Content-Type-Options','nosniff')
        handler.end_headers()
        shutil.copyfileobj(f,handler.wfile,262144)
