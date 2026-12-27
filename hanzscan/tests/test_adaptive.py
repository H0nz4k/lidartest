"""Simulated GPIO only. Run HS_FAKE_SO=... python3 tests/test_adaptive.py."""
import multiprocessing as mp
import random
import tempfile
import time
import unittest
from unittest.mock import patch
from test_turntable import simulator
import rpi_scan_server as r

class Adaptive(unittest.TestCase):
    def test_ring_wrap(self):
        h=r.StepHistory(mp.get_context('spawn'))
        for i in range(6000):
            h.record(-i,4293000+i)
        for i in [1903,1904,1905,5994,5995,5996,5999,6000]+random.Random(2).sample(range(6000),300):
            expected=None if i<1904 else (-min(i,5999),min(i,5999))
            self.assertEqual(h.sample((4293000+i+.25)/1000),expected)

    def test_hysteresis(self):
        scale=[1000,1000]
        g=r.SweepGovernor(scale)
        for k,lag,queued,expected in [(0,0,45,700),(.2,0,398,400),(.4,0,45,400),
              (.5,0,0,400),(1.2,0,25,400),(1.5,0,0,400),(2.6,0,0,1000),
              (3,410,0,700),(3.1,1000,0,400)]:
            g.update(k,.02,lag,queued,0)
            self.assertEqual(scale[0],expected)
        self.assertEqual(g.events,2)

    def run_load(self,mode):
        root=tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        c=simulator(root.name)
        self.addCleanup(c.shutdown)
        original=r.timed_rows
        n=0
        def delayed(*args):
            nonlocal n
            n+=1
            if mode=='stall' and n==10:time.sleep(2.38)
            elif mode=='reverse' and n==50:time.sleep(1.05)
            elif mode!='stall' and n<=398:time.sleep(2.38/398)
            return original(*args)
        with patch.object(r,'timed_rows',delayed):
            reverse=mode=='reverse'
            c.start('adaptive-simulation','sweep',dict(arc=180 if reverse else 360,
                    one_way=not reverse,confirmed=True,passes=20 if reverse else 7,
                    background=True,high_density=not reverse,hd_speed=250,
                    min_pps=200,max_pps=350,ramp=50,align=False))
            job=c.job
            trace=[]
            until=time.monotonic()+15
            while job.is_alive() and time.monotonic()<until:
                trace.append(c.motor.history.scale[1])
                if mode=='stop' and trace[-1]<850:
                    c.stop()
                    break
                time.sleep(.025)
            job.join(4)
            self.assertFalse(job.is_alive())
            self.assertLess(min(trace),900)
            meta=c.scan.meta
            if mode in ('recover','reverse'):
                self.assertEqual(c.state,'complete',c.error)
                self.assertEqual(meta['steps_emitted'],2000 if reverse else 1400)
                self.assertEqual(trace[-1],1000)
                if reverse:
                    self.assertEqual(c.motor.history.current.value,0)
                    self.assertEqual(meta['passes'],20)
                    self.assertEqual(min(trace),400)
                self.assertGreater(meta['adaptive_speed']['slowdowns'],0)
                print(meta['adaptive_speed'],meta['steps_emitted'],flush=True)
            elif mode=='stop':self.assertEqual(c.state,'stopped')
            else:
                self.assertEqual(c.state,'error')
                self.assertIn('nestíhá',c.error)

    def test_recovers(self):self.run_load('recover')
    def test_reverse(self):self.run_load('reverse')
    def test_stop(self):self.run_load('stop')
    def test_no_progress(self):self.run_load('stall')

if __name__=='__main__':unittest.main()
