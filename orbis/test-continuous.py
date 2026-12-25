"""Simulate pin transitions with the actual spawned motor worker, no GPIO."""
import os,sys,time,types,tempfile,threading,copy
from pathlib import Path
from unittest.mock import Mock
class Pin:
    def __init__(self,n,**kw):
        self.n=n
        if n==25:assert kw['active_high']==False and kw['initial_value']==False
    def log(self,s):
        if self.n==25:
            with open(os.environ['TEST_EN'],'a') as f:print(s,file=f)
    def on(self):self.log('LOW')
    def off(self):self.log('HIGH')
    def close(self):self.log('close')
class SimClock:
    def __init__(self,path):pass
    def run(self,delta,profile,h,stop,beat,pulses,lease,*,turn_steps,speeds):
        assert turn_steps==3200 and pulses.value==0 and speeds[0]==profile[0]
        if speeds[0]==77:raise RuntimeError('fake step fault')
        if speeds[0]==78:
            while not stop.value:time.sleep(.005)
            raise InterruptedError('STOP')
        pulses.value+=abs(delta)
    def off(self):pass
    def close(self):pass
sys.modules['gpiozero']=types.SimpleNamespace(OutputDevice=Pin,DigitalInputDevice=Pin)
sys.modules['native_step']=types.SimpleNamespace(NativeStep=SimClock)
import orbis_hold_server as x
def test(log):
    os.environ['TEST_EN']=str(log)
    a=types.SimpleNamespace(limits=False,native_step='test',steps_per_rev=3200,one_way=True,verified_360=True)
    m=x.MotorProcess(a,park=lambda:dict(ok=True))
    c=x.Controller(a,Mock(),m)
    def start(speed):
        m.args=copy.copy(a)
        m.args.pass_speeds=(speed,)*2
        m.args.motor_min_speed=speed
        with c.lock:c.begin_motion()
    def move():m.sweep([3200,3200],lambda:m.safe())
    try:
        c.change_hold(True)
        pid=m.process.pid
        time.sleep(1.3)
        for speed in [50,65]:
            start(speed);move()
            assert m.pulses==6400 and m.completed_passes.value==2
            c.after_motion('complete')
            assert m.process.pid==pid and log.read_text().splitlines()==['LOW']
        c.change_hold(False)
        assert log.read_text().splitlines()==['LOW','HIGH','close']
        c.change_hold(True);start(77)
        try:move()
        except RuntimeError:c.after_motion('error')
        else:raise AssertionError('missing failure')
        assert not c.hold_wanted and m.process is None
        c.change_hold(True);start(78)
        timer=threading.Timer(.15,c.stop);timer.start()
        try:move()
        except InterruptedError:pass
        else:raise AssertionError('STOP ignored')
        timer.join()
        assert m.process is None and not c.hold_wanted
        c.change_hold(True);start(50)
        time.sleep(1.4)
        assert not m.process.is_alive() and not m.enabled.value
        c.after_motion('error')
        assert log.read_text().splitlines()==['LOW','HIGH','close']*4
        print('PASS: idle, 2 profiles, uninterrupted EN, release, fault, STOP, watchdog')
    finally:c.shutdown()
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:test(Path(d)/'enable')
