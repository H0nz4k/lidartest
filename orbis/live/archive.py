"""Private HanzScan archive. Read-only SSH producer on Pi, timer on HUB2."""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.environ.get("HANZSCAN_ARCHIVE", "/var/lib/hanzhub/lidar"))
ID = re.compile(r"[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}")
FILES = ("metadata.json", "scan.ply", "points.csv", "color.ply", "filtered.ply", "preview.bin")
RESERVE = 1024**3
BLOCK = 256 * 1024


def regular(path):
    try:
        return stat.S_ISREG(path.lstat().st_mode)
    except FileNotFoundError:
        return False


def record(folder):
    meta = folder / "metadata.json"
    if (not ID.fullmatch(folder.name) or folder.is_symlink() or not regular(meta)
            or meta.stat().st_size > 1024**2 or not regular(folder / "scan.ply")):
        return None
    data = json.loads(meta.read_bytes())
    if (not isinstance(data, dict) or data.get("id") != folder.name or data.get("status") != "complete"
            or data.get("processing") or type(data.get("points")) is not int or data["points"] <= 0):
        return None
    files = {f: (folder/f).stat().st_size for f in FILES if regular(folder/f)}
    return dict(id=folder.name, points=data["points"], files=files, flip=data.get("flip_z") is True)


def listing(root, stable=False):
    for folder in sorted(root.glob('*'), reverse=True):
        try:
            row = record(folder)
            if row and (not stable or all(time.time() - (folder/f).stat().st_mtime >= 45 for f in row["files"])):
                yield row
        except (ValueError, OSError, RecursionError):
            continue


def send_line(stream, line):
    stream.write(line.encode("ascii") + b"\n")
    stream.flush()


def line(stream):
    data = stream.readline(4097)
    if not data.endswith(b"\n") or len(data) > 4096:
        raise IOError("Přenos LiDAR byl přerušen")
    return data[:-1].decode("ascii")


def copy_checked(src, dst, size, report):
    total=size
    last=time.monotonic()
    digest = hashlib.sha256()
    while size:
        block = src.read(min(BLOCK, size))
        if not block:
            raise IOError("Neúplný přenos")
        digest.update(block)
        dst.write(block)
        size -= len(block)
        if time.monotonic()-last>1:
            report(total-size)
            last=time.monotonic()
    return digest.hexdigest()


def current():
    from http.client import HTTPConnection
    conn=HTTPConnection('127.0.0.1',8768,timeout=1)
    try:
        conn.request('GET','/api/status')
        s=json.loads(conn.getresponse().read(262144))
        if s['state'] in ('idle','ready','complete','stopped','error'):return None
        return s.get('scan') or ''
    except ConnectionRefusedError:return None
    except Exception:return False
    finally:conn.close()

def import_folders(root, db, ids):
    """Apply each scanner move once. Later HUB edits win until a new move."""
    import fcntl,tempfile
    if not isinstance(db,dict):raise ValueError('Projekt')
    names,moves=db.get('names'),db.get('moves')
    if not isinstance(names,dict) or len(names)>256 or not isinstance(moves,dict) or len(moves)>50000:
        raise ValueError('Počet projektů')
    for key,label in names.items():
        if not re.fullmatch('p[a-f0-9]{8}',key) or not isinstance(label,str) or not 1<=len(label)<=40 or not label.isprintable():
            raise ValueError('Název projektu')
    for sid,pair in moves.items():
        if (not ID.fullmatch(sid) or sid[:16]<='20261225T072652Z' or not isinstance(pair,list) or len(pair)!=2
            or not all(isinstance(v,str) for v in pair) or not re.fullmatch('garden|les|dum|dilna|solo|p[a-f0-9]{8}',pair[0])
            or not re.fullmatch('[a-f0-9]{24}',pair[1])):raise ValueError('Přesun')
    base=root/'.orbis'
    base.mkdir(exist_ok=True)
    if base.resolve()!=base:raise ValueError('Archiv')
    def read(name):
        p=base/name
        return json.loads(p.read_bytes()) if regular(p) else {}
    def write(name,data):
        if read(name)==data:return
        with tempfile.NamedTemporaryFile('w',dir=base,delete=False) as f:
            json.dump(data,f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(f.name,base/name)
    with (base/'assign.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        state=read('scanner-folders.json')
        assigned=read('assignments.json')
        seen=state.setdefault('seen',{})
        state.setdefault('names',{}).update(names)
        for sid,(target,token) in moves.items():
            if sid in ids and seen.get(sid)!=token:
                assigned[sid]=target
                seen[sid]=token
        write('assignments.json',assigned)
        write('scanner-folders.json',state)

def export2(root,src,dst):
    import tempfile
    os.umask(0o077)
    os.nice(10)
    active=current()
    if active is False:
        send_line(dst,'BUSY');return
    rows={r['id']:r for r in listing(root,stable=True) if r['id']!=active}
    # Legacy clients request orbis-export and receive the unchanged wire format.
    folders=root/'.orbis-folders.json'
    if os.getenv('SSH_ORIGINAL_COMMAND')=='orbis-export-folders' and regular(folders):
        payload=folders.read_bytes()
        if len(payload)>5_000_000:raise ValueError('Velký katalog')
        send_line(dst,'FOLDERS '+str(len(payload)))
        dst.write(payload)
    for key in sorted(rows):send_line(dst,key)
    send_line(dst,'END')
    info=dict(received=0,mapped=0,review=0,errors=0)
    def report(key='',percent=None):
        try:
            path=root/'.orbis-transfer.json'
            with tempfile.NamedTemporaryFile('w',dir=root,delete=False) as t:
                json.dump(dict(info,at=time.time(),id=key,percent=percent,waiting=len(rows)),t)
            os.replace(t.name,path)
        except OSError:pass
    command=line(src).split()
    if len(command)!=4 or command[0]!='STATE' or not all(re.fullmatch('[0-9]{1,6}',v) for v in command[1:]):raise ValueError('STATE')
    info.update(zip(('mapped','review','errors'),map(int,command[1:])))
    report()
    while (cmd:=line(src))!='END':
        action,key=cmd.split()
        row=rows[key]
        if action=='GET':
            folder=root/key
            if record(folder)!=row:raise IOError('Sken se změnil')
            before=(folder/'metadata.json').read_bytes()
            send_line(dst,json.dumps(row['files']))
            total=sum(row['files'].values());sent=0;last=0
            for name,size in row['files'].items():
                path=folder/name
                if not regular(path):raise ValueError(name)
                sha=hashlib.sha256()
                with path.open('rb') as f:
                    while size:
                        b=f.read(min(BLOCK,size))
                        if not b:raise IOError('Krátký soubor')
                        sha.update(b);dst.write(b);sent+=len(b);size-=len(b)
                        if time.monotonic()-last>.8:
                            report(key,min(99,100*sent//total));last=time.monotonic()
                        time.sleep(.045)
                send_line(dst,sha.hexdigest())
            if before!=(folder/'metadata.json').read_bytes() or record(folder)!=row:raise IOError('Sken se změnil')
            send_line(dst,'DONE')
            if line(src)!='ACK '+key:raise IOError('Bez potvrzení')
        elif action!='HAVE':raise ValueError('command')
        rows.pop(key);info['received']+=1
        report()
    report()

def receive(root, src, dst):
    import tempfile
    folders=None
    names = []
    while (name := line(src)) != "END":
        if not names and folders is None and re.fullmatch('FOLDERS [0-9]{1,7}',name):
            size=int(name.split()[1])
            if not 0<size<=5_000_000:raise ValueError('Katalog')
            payload=src.read(size)
            if len(payload)!=size:raise IOError('Neúplný katalog')
            folders=json.loads(payload)
            continue
        if name == "BUSY" and not names:
            return False
        if not ID.fullmatch(name) or len(names) >= 50000:
            raise ValueError("Chybné ID skenu")
        names.append(name)
    if folders is not None:import_folders(root,folders,set(names))
    live=root/'.orbis/live.json'
    stats=json.loads(live.read_bytes()) if regular(live) else {}
    send_line(dst,'STATE %d %d %d'%(stats.get('mapped',0),len(stats.get('review',[])),len(stats.get('errors',[]))))
    todo=[]
    for name in names:
        folder=root/name
        if folder.is_symlink():raise IOError('Neplatný adresář')
        if not folder.exists():todo.append(name)
        elif record(folder):send_line(dst,'HAVE '+name)
    def progress(count,percent):
        path=root/'.orbis-transfer.json'
        with tempfile.NamedTemporaryFile(dir=root,delete=False,mode='w') as f:
            json.dump(dict(wait=count,percent=percent,at=int(time.time())),f)
        os.replace(f.name,path)
    progress(len(todo),0)
    for index,name in enumerate(todo):
        target = root / name
        if target.exists() or target.is_symlink():
            continue
        send_line(dst, "GET "+name)
        files = json.loads(line(src))
        if (not isinstance(files, dict) or not {"metadata.json","scan.ply"} <= files.keys() <= set(FILES)
                or any(type(n) is not int or n <= 0 or n > 16*1024**3 for n in files.values())
                or files["metadata.json"] > 1024**2):
            raise ValueError("Chybný manifest")
        if sum(files.values()) + RESERVE > shutil.disk_usage(root).free:
            raise IOError("Nedostatek místa pro sken")
        with tempfile.TemporaryDirectory(dir=root, prefix=".incoming-") as work:
            folder = Path(work) / name
            folder.mkdir(mode=0o700)
            done=0
            for key, size in files.items():
                with (folder/key).open("xb") as f:
                    digest = copy_checked(src, f, size,lambda n:progress(len(todo)-index,(done+n)*100//sum(files.values())))
                    f.flush()
                    os.fsync(f.fileno())
                done+=size
                progress(len(todo)-index,done*100//sum(files.values()))
                if digest != line(src):
                    raise IOError("Neshoduje se kontrolní součet")
            if line(src) != "DONE" or not record(folder):
                raise IOError("Neúplný sken")
            with (folder/"scan.ply").open("rb") as f:
                header = f.read(16384).split(b"end_header")[0].splitlines()
            if b"element vertex %d" % record(folder)["points"] not in header:
                raise ValueError("Počet bodů neodpovídá metadatům")
            folder.rename(target)
            send_line(dst,"ACK "+name)
            progress(len(todo)-index-1,0)
    send_line(dst, "END")
    return True


def sync():
    import fcntl
    os.umask(0o077)
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (ROOT/".sync.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ssh = ['ssh', '-T', '-oBatchMode=yes', '-oIdentitiesOnly=yes', '-oStrictHostKeyChecking=yes',
               '-oConnectTimeout=5', '-oServerAliveInterval=10', '-oServerAliveCountMax=3',
               '-i', str(Path.home()/'.ssh/orbis-transfer'), 'bird@' + os.getenv("HANZSCAN_HOST","lidar.local"),
               'orbis-export-folders']
        with subprocess.Popen(ssh, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            try:
                checked = receive(ROOT, proc.stdout, proc.stdin)
                proc.stdin.close()
                if proc.wait(timeout=10):
                    raise IOError("Spojení se skenerem selhalo")
            except BaseException:
                proc.kill()
                raise
        if checked:
            (ROOT/".last-sync").touch()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("export", "sync"))
    if parser.parse_args().action == "export":
        export2(Path.home()/"hanzscan-data",sys.stdin.buffer,sys.stdout.buffer)
    else:
        sync()
