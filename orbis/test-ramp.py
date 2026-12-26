"""From the repository root run python3 orbis/test-ramp.py. No GPIO."""
import ctypes as c
from pathlib import Path
import runpy, subprocess, sys, tempfile
from types import SimpleNamespace
base=Path(__file__).resolve().parent
tools=base.parent/'hanzscan/tools'
sys.path.insert(0,str(tools))
import rpi_scan_server as x
ui=runpy.run_path(str(base/'panel/__main__.py'))
class Api(ui['Demo']):
    def call(self,path='status',body=None):
        if path=='sweep':self.body=body
        return super().call(path,body)
with tempfile.TemporaryDirectory() as d:
    home=Path(d)
    so=home/'lib.so'
    subprocess.run(['gcc','-O2','-DHS_TEST','-shared','-fPIC',str(tools/'step_native.c'),'-o',str(so)],check=True)
    lib=c.CDLL(str(so))
    rate=lib.test_soft_rate
    rate.argtypes=[c.c_int,c.c_int,c.POINTER(c.c_double),c.c_uint,c.c_int,c.c_double]
    rate.restype=c.c_double
    profiles=ui['profiles']((tools.parent/'web/rpi.html').read_text())
    for i,mode in enumerate(ui['MODES']):
        api=Api()
        panel=ui['Panel'](api,home)
        panel.tick(0)
        for k in (7,6,i):
            panel.pos[panel.page]=k
            panel.frame({},0)
            panel.click(0)
        assert panel.page=='settings'
        panel=ui['Panel'](api,home)
        assert panel.cfg['start_mode']==mode
        panel.load();panel.count(1);panel.tick(7)
        assert api.body['start_mode']==mode
        for label,body in profiles:
            cfg=x.job_settings(SimpleNamespace(one_way=True),body)
            steps=3200
            x.sweep_plan(cfg,dict(body,start_mode=mode),body['passes'],steps)
            status=x.sweep_status(cfg,0)
            assert status['start_mode']==mode and status['high_density']==body['high_density']
            if body['passes']==1:
                assert cfg.motor_min_speed==(100,30,15)[i] and cfg.motor_max_speed==350
                print(mode,round(sum(cfg.pass_seconds),2),'s')
            if not cfg.turn_rates:continue
            n=len(cfg.turn_rates)
            rates=(c.c_double*n)(*cfg.turn_rates)
            for turn in {0,n-1,n//2}:
                total=0.
                for j in range(turn*steps,(turn+1)*steps):
                    v=rate(j,steps,rates,n,cfg.motor_ramp,cfg.start_cap or 100.)
                    assert abs(v-x.hd_rate(j,steps,cfg.turn_rates,cfg.motor_ramp,cfg.start_cap))<1e-8
                    total+=1/v
                assert abs(total-cfg.pass_seconds[turn])<1e-7
    print('PASS: LCD, persistence, dispatch, timing & C rates',len(profiles),'profiles x 3')
    # Run the actual ctypes bridge on a dummy GPIO line. Confirm STOP during a slow first step.
    import multiprocessing as mp, threading
    from native_step import NativeStep
    ctx=mp.get_context('spawn')
    h=x.StepHistory(ctx)
    stop=ctx.RawValue('B',0)
    pulses=ctx.RawValue('I',0)
    beat=ctx.RawValue('I',x.monotonic_ms())
    step=NativeStep(so)
    try:
        step.run(-200,(30.,350.,2),h,stop,beat,pulses,2000,turn_steps=200,speeds=(350.,),cap=30.)
        assert pulses.value==200
        timer=threading.Timer(.025,lambda:setattr(stop,'value',1))
        timer.start()
        try:step.run(200,(15.,350.,100),h,stop,beat,pulses,2000,turn_steps=200,speeds=(350.,),cap=15.)
        except InterruptedError:pass
        else:raise AssertionError('STOP ignored')
        timer.join()
        assert pulses.value<=201
        print('PASS: native clock + STOP')
    finally:step.close()
