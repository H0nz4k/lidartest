"""Orbis HUB2 • process explicitly deferred scans after HanzScan sync."""
import argparse,fcntl,json,math,os,re,sys,tempfile,threading,time
from pathlib import Path
from scan_processing import rotated_rows,estimate_csv,write_color
from outdoor import supported_rows
class Job:
    def filter_cloud(self,cancel):
        """Post-process only after motor OFF and atomic publication of raw PLY."""
        import sqlite3
        import tempfile
        from contextlib import closing

        outdoor=self.meta.get("filter_mode")=="outdoor"
        mm=self.meta.get("voxel_mm",10)
        minimum=1 if outdoor else 2
        scale=1000/mm
        sign=-1 if self.meta.get("flip_z") else 1
        ysign=-1 if self.meta.get("mirror_y") else 1
        def samples():
            rows=supported_rows(self,cancel) if outdoor else rotated_rows(self,cancel)
            for i,(x,y,z,q) in enumerate(rows):
                if i%1024==0 and cancel.is_set():
                    raise InterruptedError("STOP")
                yield (math.floor(x*scale),math.floor(y*scale),math.floor(z*scale),x,y,z,q)

        # File-backed table with bounded page cache, even on a 1 GB Pi.
        with tempfile.TemporaryDirectory(dir=self.path) as tmp, closing(sqlite3.connect(str(Path(tmp)/"bins.db"))) as db:
            db.execute("PRAGMA cache_size=-16384")
            db.execute("PRAGMA journal_mode=OFF")
            db.execute("CREATE TABLE bins(a,b,c,x,y,z,q,n,PRIMARY KEY(a,b,c)) WITHOUT ROWID")
            db.executemany("""INSERT INTO bins VALUES (?,?,?,?,?,?,?,1)
                ON CONFLICT(a,b,c) DO UPDATE SET x=x+excluded.x,y=y+excluded.y,
                z=z+excluded.z,q=q+excluded.q,n=n+1""",samples())
            count=db.execute("SELECT COUNT(*) FROM bins WHERE n>=?",(minimum,)).fetchone()[0]
            self.meta.update(filter_voxel_mm=mm,filter_min_points=minimum,filtered_points=count)
            if not count:
                self.meta["filter_note"]=("Outdoor nenašel shodu průjezdů. Použij původní PLY." if outdoor
                                          else "Žádná buňka neměla dva body. Použij původní PLY.")
                return
            result=Path(tmp)/"filtered.ply"
            with result.open("w") as out:
                out.write(f"ply\nformat ascii 1.0\nelement vertex {count}\nproperty float x\nproperty float y\nproperty float z\nproperty uchar quality\nend_header\n")
                for i,(x,y,z,q,n) in enumerate(db.execute("SELECT x,y,z,q,n FROM bins WHERE n>=?",(minimum,))):
                    if i%1024==0 and cancel.is_set():
                        raise InterruptedError("STOP")
                    out.write(f"{x/n:.7f} {ysign*y/n:.7f} {sign*z/n:.7f} {round(q/n)}\n")
            result.replace(self.path/"filtered.ply")


def process(folder):
    if folder.is_symlink() or not re.fullmatch(r'\d{8}T\d{6}Z-[a-f0-9]{8}',folder.name):return
    if (folder/'orbis-done.json').exists():return
    for name in ['metadata.json','points.csv','scan.ply']:
        f=folder/name
        if not f.is_file() or f.is_symlink():return
    meta=json.loads((folder/'metadata.json').read_text())
    if meta.get('orbis_target')!='hub2' or meta.get('status')!='complete' or meta.get('id')!=folder.name:return
    if not 1<=meta['passes']<=100 or meta['voxel_mm'] not in (3,5,10,20):raise ValueError('Profil')
    print(folder.name,'start',flush=True)
    job=Job();job.csv=folder/'points.csv';job.meta=meta;cancel=threading.Event()
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        job.path=Path(tmp)
        if meta.get('align_requested') and meta['passes']>1:meta['alignment']=estimate_csv(job,cancel)
        write_color(job,cancel)
        job.filter_cloud(cancel)
        (job.path/'orbis-done.json').write_text(json.dumps(meta,allow_nan=False))
        for name in ('color.ply','filtered.ply','preview.bin','orbis-done.json'):
            f=job.path/name
            if f.is_file():
                try:os.link(f,folder/name)
                except FileExistsError:
                    import filecmp
                    if (folder/name).is_symlink() or not filecmp.cmp(f,folder/name,shallow=False):raise
    print(folder.name,'OK',meta.get('filtered_points'),flush=True)
def run():
    a=argparse.ArgumentParser()
    a.add_argument('--root',type=Path,default=Path('/var/lib/hanzhub/lidar'))
    a.add_argument('--watch',action='store_true')
    opts=a.parse_args()
    import scipy.spatial,numpy
    with (opts.root/'.orbis.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        while True:
            errors=0
            for folder in sorted(opts.root.iterdir()):
                try:process(folder)
                except Exception as e:print(folder.name,e,file=sys.stderr,flush=True);errors+=1
            if not opts.watch:return int(bool(errors))
            time.sleep(60)
if __name__=='__main__':sys.exit(run())
