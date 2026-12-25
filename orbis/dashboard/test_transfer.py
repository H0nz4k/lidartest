import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"live"))
import os,tempfile,json,time,socket,threading,hashlib
from pathlib import Path
import archive as a
from unittest.mock import patch
with tempfile.TemporaryDirectory() as td:
 home=Path(td);hub=home/'hub';hub.mkdir()
 def make(i,age=90,status='complete'):
    folder=home/f'20261225T18000{i}Z-01234567';folder.mkdir()
    (folder/'metadata.json').write_text(json.dumps(dict(id=folder.name,points=1,status=status)))
    (folder/'scan.ply').write_text('ply\nformat ascii 1.0\nelement vertex 1\nend_header\n1 2 3\n')
    for f in folder.iterdir():os.utime(f,(time.time()-age,)*2)
    return folder.name
 good=make(1);active=make(2);make(3,0);make(4,status='partial')
 def sync():
    x,y=socket.socketpair();x.settimeout(4);y.settimeout(4)
    with patch.object(a,'current',return_value=active),patch('os.nice'):
        t=threading.Thread(target=a.export2,args=(home,x.makefile('rb'),x.makefile('wb')));t.start()
        assert a.receive(hub,y.makefile('rb'),y.makefile('wb'))
        t.join();x.close();y.close()
    assert [f.name for f in hub.iterdir() if f.name!=".orbis-transfer.json"]==[good]
    assert json.loads((home/'.orbis-transfer.json').read_text())['received']==1
 sync();sync()
 print('Concurrent transfer, ACK, duplicate, active, partial, fresh OK')
 progress=json.loads((hub/'.orbis-transfer.json').read_text())
 assert progress['wait']==0
