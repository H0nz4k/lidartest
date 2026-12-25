"""Apply the live view only to the matching HanzHub 1.1 adapter."""
from pathlib import Path
import json,sys,hashlib,re
root,dest=map(Path,sys.argv[1:3])
def sha(text):return hashlib.sha256(text.encode()).hexdigest()
for name,(before,after,changes,*other) in json.loads(Path(__file__).with_name('changes.json').read_text()).items():
    assert name in ('dashboard_lidar.py','dashboard-lidar.js')
    src=root/name
    if src.is_symlink():sys.exit('Symlink '+str(src))
    text=src.read_text().strip()
    if sha(text)==after:continue
    for previous,patch in other:
        if sha(text)==previous:before,changes=previous,patch
    if sha(text)!=before:sys.exit('Odlišná verze HanzHubu, soubory ponechány: '+str(src))
    lines=text.splitlines()
    for i,j,body in reversed(changes):lines[i:j]=body
    text='\n'.join(lines)
    if sha(text)!=after:sys.exit('Nesouhlasí kontrolní součet')
    if name.endswith('.py'):compile(text,name,'exec')
    (dest/name).write_text(text+'\n')
if len(sys.argv)>3 and Path(sys.argv[3]).is_file():
    stations=[]
    with open(sys.argv[3],'rb') as f:
        for i in range(100):
            line=f.readline(1024).strip()
            if line==b'end_header':break
            m=re.match(rb'comment (\d{2}) .*transform row major 3x4 (.*)',line)
            if m:
                vals=list(map(float,m[2].split()))
                if len(vals)==12 and all(abs(x)<10000 for x in vals):
                    stations.append([m[1].decode(),*vals[3::4]])
    if stations:(dest/'stations.json').write_text(json.dumps(stations))
