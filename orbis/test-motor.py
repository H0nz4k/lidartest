"""Run from the orbis folder with a prepared server on PYTHONPATH. Dummy GPIO only."""
import os,runpy,sys,types,tempfile,threading,subprocess,time
from pathlib import Path
from unittest.mock import patch,Mock
from http.server import ThreadingHTTPServer
import http.client
class Pin:
    def __init__(self,*args,**kw): pass
    def on(self):pass
    def off(self):pass
    def close(self):pass
sys.modules['gpiozero']=types.SimpleNamespace(OutputDevice=Pin,DigitalInputDevice=Pin)
import orbis_hold_server as x
base=Path(__file__).resolve().parent
def test(home):
    so=home/'dummy.so'
    subprocess.run(['gcc','-O2','-DHS_TEST','-shared','-fPIC',str(Path(x.__file__).with_name('step_native.c')),'-o',str(so)],check=True)
    a=types.SimpleNamespace(limits=False,native_step=so,steps_per_rev=3200,verified_360=True,max_angle=10,data=home/'data')
    sensors=Mock()
    sensors.status.return_value=dict(lidar=False)
    m=x.MotorProcess(a,park=lambda:dict(ok=True))
    c=x.Controller(a,sensors,m)
    server=ThreadingHTTPServer(('127.0.0.1',0),x.handler(c))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    ui=runpy.run_path(str(base/'panel/__main__.py'))
    real=http.client.HTTPConnection
    try:
        assert c.hold_token is None and m.process is None
        with patch.object(http.client,'HTTPConnection',lambda host,port,**kw:real(host,server.server_port,**kw)),patch.object(x,'ScanFile',side_effect=AssertionError):
            p=ui['Panel'](ui['API'](),home)
            p.tick(time.monotonic())
            for event in ('press',1,-1):
                t=time.monotonic()
                p.event(event,t)
                assert p.s['hold'] and c.hold_until==t+60
                if event=='press':pid=m.process.pid
                assert m.process.pid==pid
            p.event('release',t+3)
            assert c.hold_until==t+60
            # Advance the deadline without waiting a minute for the server watchdog.
            with c.lock:c.hold_until=time.monotonic()+.05
            time.sleep(.5)
            with c.lock:assert c.hold_token is None and m.process is None
            p.event(1,time.monotonic())
            pid=m.process.pid
            p.pos['home']=7;p.click(0)
            for mode in ('standard','gentle','extra','extra'):
                p.pos['settings']=6;p.click(0);p.pos['ramp']=ui['MODES'].index(mode);p.click(0)
                p.event(1,time.monotonic());p.click(0)
                assert p.page=='question' and not p.yes and not c.job
                p.frame({},0)
                p.event(1,time.monotonic());p.click(0)
                assert p.page=='run',p.note
                p.event(-1,time.monotonic())
                assert not p.s['hold'] and c.hold_token is None
                try:c.change_hold(True)
                except ValueError:pass
                else:raise AssertionError('HOLD during motion')
                start=time.monotonic()
                cancel=(mode=='extra' and getattr(test,'done',False))
                if mode=='extra':test.done=True
                while p.page=='run':
                    t=time.monotonic()
                    p.tick(t);p.frame({},t)
                    if cancel and c.state=='running' and m.pulses>=2:p.event('press',t)
                    assert t-start<38
                    time.sleep(.05)
                print(mode,c.state,c.error,m.pulses,round(t-start,2),flush=True)
                assert not a.data.exists() and not c.scan and not sensors.capture.called and not sensors.open_stream.called
                if cancel:
                    assert c.state in ('stopped','idle') and m.process is None
                else:
                    assert c.state=='complete' and m.process.pid==pid and c.hold_token and m.pulses==400
                    p.click(0);assert p.page=='settings'
    finally:
        c.shutdown();server.shutdown();server.server_close()
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:test(Path(d))
