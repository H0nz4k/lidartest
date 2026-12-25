"""Run python3 orbis/test-splash.py on Linux without GPIO."""
from pathlib import Path
import runpy, tempfile, threading, time
from unittest.mock import patch
m=runpy.run_path(str(Path(__file__).parent/'panel/__main__.py'))
boot=m['startup_frame']
status=dict(state='idle',lidar=True,rpm=312,level={'stable':True},hold=True)
assert boot({},0).size==(240,280)
assert boot({},4).size==(240,280)
assert boot(status,2).tobytes()!=boot({},2).tobytes()
assert boot({},6) is None and boot(status,4) is None
frames=[]
ready=threading.Event()
class Display:
    def show(self,im):
        frames.append('splash')
        ready.set()
    def close(self):frames.append('closed')
with tempfile.TemporaryDirectory() as d:
    paths=(Path(d)/'device',Path(d)/'request')
    def panel(demo):
        frames.append('panel')
        m['splash']() # late start must leave the panel alone
    with patch.dict(m['main'].__globals__,lcd_files=lambda:paths,LCD=Display,run_panel=panel),patch('os.access',return_value=True):
        t=threading.Thread(target=m['splash'],daemon=True)
        t.start()
        assert ready.wait(2)
        m['main']()
        t.join(1)
        assert not t.is_alive() and frames[-2:]==['closed','panel']
        assert frames.count('closed')==1
print('PASS: startup frames, no server, handoff and late splash')
