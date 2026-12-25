"""Simulated GPIO, native timer, background child, LiDAR and on-disk exports."""
import csv
import ctypes
import json
import multiprocessing as mp
import os
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_rpi_scan_server import Controller, FakeLiveSensors, FakeOutput, MotorProcess
from rpi_scan_server import Motor, sweep_plan, LiveFrames, StepHistory, TiltProfile, ScanFile
from native_step import NativeStep
from motor_test import pulse_rate
from turntable import HallIndex, durations, require_space, hd_rate, hd_width, hd_durations


class Output(FakeOutput):
    def close(self):
        self.off()


class SimMotor(Motor):
    def __init__(self, args):
        self.args = args
        self.step = NativeStep(args.native_step)
        self.en, self.dir, self.limits = Output(), Output(), []


def simulator(root):
    ctypes.CDLL(os.environ["HS_FAKE_SO"]).test_level  # Require the no-GPIO build.
    args = SimpleNamespace(data=Path(root), bench_test=True, max_angle=180, steps_per_rev=200,
        theta_sign=1, theta_zero=103, pivot=(0,0,0), limits=False, reverse=False,
        verified_360=True, native_step=os.environ["HS_FAKE_SO"])
    motor = MotorProcess(args, SimMotor, park=lambda:dict(ok=True,summary="parked"))
    return Controller(args, FakeLiveSensors(), motor)


class Turntable(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.c = simulator(root.name)
        self.addCleanup(self.c.shutdown)

    def start(self, **kw):
        req = dict(arc=360, one_way=True, confirmed=True, passes=3, background=True,
                   high_density=True, hd_speed=1500, align=False)
        self.c.start("turntable-session","sweep",req | kw)

    def test_mpu_time_matching_and_seam(self):
        for sign,sector in [(-1,18),(1,54)]:
            h=StepHistory(mp.get_context("spawn"))
            stream=LiveFrames()
            t=TiltProfile(200,2)
            base=4294.94  # cross the microsecond timer wrap
            def record(k):
                h.record(sign*k,base*1000+k)
            for k in range(51):
                record(k)
            for dt,r in [(.0502,-1),(.0504,3),(.0506,99)]:
                stream.add_tilt(base+dt,dict(roll=r,pitch=-.2,stable=r!=99))
            t.consume(stream,h)
            self.assertEqual(t.samples,0)  # delayed DMA edge
            for k in range(51,251):
                record(k)
            stream.add_tilt(base+.2501,dict(roll=2,pitch=.5,stable=True))
            t.consume(stream,h)
            v=t.view()
            self.assertEqual((v["turn"],v["clockwise_deg"]),(2,sector*5))
            self.assertEqual(v["previous"][sector],(1,-.2))
            self.assertIsNone(v["current"][sector])
            for k in range(251,401):
                record(k)
            stream.add_tilt(base+.45,dict(roll=4,pitch=2,stable=True))
            t.consume(stream,h,base+.401)
            self.assertEqual(t.view()["current"][sector],(2,.5))
            self.assertEqual(t.samples,3)
            self.assertEqual(t.view()["clockwise_deg"],0)
            self.assertEqual(len(t.export()["turns"]),2)

    def test_turn_level_saved_and_cleared(self):
        original=LiveFrames.add
        def add(stream,stamp,frame):
            stream.add_tilt(stamp,dict(roll=2,pitch=-.4,stable=True))
            original(stream,stamp,frame)
        with patch.object(LiveFrames,"add",add):
            self.start(passes=2,hd_speed=500)
            self.c.job.join(6)
        self.assertEqual(self.c.state,"complete",self.c.error)
        v=self.c.status()["turn_level"]
        self.assertEqual(v["turn"],2)
        for key in ("current","previous"):
            self.assertIn((2,-.4),v[key])
        meta=json.loads((self.c.scan.path/"metadata.json").read_text())
        self.assertEqual(meta["tilt_profile"]["bin_deg"],5)
        self.assertEqual(len(meta["tilt_profile"]["turns"]),2)
        self.c.clear_cloud()
        self.assertIsNone(self.c.status()["turn_level"])

    def test_tilt_archive_size(self):
        t=TiltProfile(3200,100)
        t.steps=320000
        t.rows=[[(-89.99,-89.99)]*72 for _ in range(100)]
        scan=ScanFile(self.c.args.data,dict(tilt_profile=t.export()))
        self.assertLess((scan.path/"metadata.json").stat().st_size,256*1024)

    def test_bridge_role_saved(self):
        from scan_archive import history
        self.start(passes=4,high_density=False,min_pps=100,max_pps=350,ramp=800,registration_only=True)
        self.c.job.join(9)
        self.assertEqual(self.c.state,"complete",self.c.error)
        meta=json.loads((self.c.scan.path/"metadata.json").read_text())
        self.assertTrue(meta["registration_only"])
        self.assertEqual(meta["steps_emitted"],800)
        self.assertTrue(history(self.c.args.data)[0]["registration_only"])

    def test_interlocks(self):
        for invalid in [dict(registration_only="false"),dict(arc=180),dict(one_way=False),dict(one_way=1),dict(confirmed=False),
                        dict(passes=101),dict(passes=0),dict(passes=True)]:
            with self.assertRaises(ValueError):
                self.start(**invalid)
        for key, bad in [("verified_360",False),("native_step",None),("limits",True)]:
            with patch.object(self.c.args,key,bad), self.assertRaises(ValueError):
                self.start()
        self.assertIsNone(self.c.job)
        with patch("turntable.shutil.disk_usage",return_value=SimpleNamespace(free=1000)):
            with self.assertRaises(ValueError):
                require_space(self.c.args.data,64)
        for flags in [[],["--verified-travel","--hall-index"],["--verified-360","--steps-per-rev","0"],
                      ["--verified-360","--steps-per-rev","100001"],["--verified-360","--pivot","1","nan","0"],["--verified-360","--unknown"]]:
            p = subprocess.run(["bash","scripts/start-rpi.sh",*flags],capture_output=True)
            self.assertEqual(p.returncode,2)

    def test_seams(self):
        for direction,sign in [("left",1),("right",-1)]:
            self.start(direction=direction)
            self.c.job.join(6)
            self.assertEqual(self.c.state,"complete",self.c.error)
            meta=json.loads((self.c.scan.path/"metadata.json").read_text())
            self.assertTrue(meta["one_way"])
            self.assertEqual(meta["passes"],3)
            self.assertEqual(meta["steps_emitted"],600)
            self.assertEqual(meta["step_timing"]["n"],599)
            self.assertEqual(self.c.motor.history.current.value,sign*600)
            self.assertEqual(self.c.motor.enabled.value,0)
            self.assertTrue((self.c.scan.path/"scan.ply").exists())
            with self.c.scan.csv.open() as f:
                rows=list(csv.DictReader(f))
            seq=[int(r["step_seq"]) for r in rows]
            self.assertEqual(seq,sorted(seq))
            self.assertEqual(set(int(r["pass_id"]) for r in rows),{1,2,3})
            self.assertTrue(all(abs(float(r["yaw_deg"])-sign*k*1.8)<1e-6 for r,k in zip(rows,seq)))
            self.assertGreater(seq[-1],500)

    def test_direct_drive_wrap(self):
        self.c.args.steps_per_rev=3200
        self.start(passes=2,high_density=False,min_pps=2000,max_pps=2600,ramp=400)
        self.c.job.join(12)
        self.assertEqual(self.c.state,"complete",self.c.error)
        self.assertEqual(self.c.motor.history.current.value,-6400)
        self.assertEqual(self.c.scan.meta["step_timing"]["n"],6399)
        self.assertEqual(self.c.scan.meta["passes"],2)
        self.assertEqual(self.c.scan.meta["unmatched_points"],0)
        self.assertGreater(self.c.scan.meta["pre_motion_points"],0)
        with self.c.scan.csv.open() as f:
            seq=[int(row["step_seq"]) for row in csv.DictReader(f)]
        self.assertTrue(0<min(seq)<100)
        self.assertGreater(max(seq),6200)
        self.assertEqual(seq,sorted(seq))

    def test_stop_after_first_turn(self):
        self.start(passes=100,hd_speed=900)
        end=time.monotonic()+5
        while self.c.motor.pulses<210 and time.monotonic()<end:
            time.sleep(.01)
        job=self.c.job
        self.c.stop()
        n=self.c.motor.pulses
        job.join(5)
        self.assertEqual(self.c.state,"stopped",self.c.error)
        self.assertEqual(n,self.c.motor.pulses)
        self.assertTrue(210<=n<20000)
        self.assertEqual(self.c.scan.meta["passes"],n//200)
        self.assertIsNone(self.c.motor.process)
        self.assertEqual(self.c.motor.enabled.value,0)

    def test_single_ramp(self):
        for ramp in (20,450,900):
            times=durations(200,4,50,500,ramp)
            for i,t in enumerate(times):
                self.assertAlmostEqual(t,sum(1/pulse_rate(k,800,ramp,50,500) for k in range(i*200,(i+1)*200)))
        cfg=SimpleNamespace(one_way=True)
        sweep_plan(cfg,dict(high_density=True),100,3200)
        self.assertAlmostEqual(cfg.pass_seconds[0],70.510737679)
        self.assertEqual(len(cfg.pass_speeds),100)

    def test_hd_native_matches_dma_and_plan(self):
        real=ctypes.CDLL(os.environ["HS_FAKE_SO"]).test_hd_rate
        real.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.POINTER(ctypes.c_double),ctypes.c_uint,ctypes.c_int]
        real.restype=ctypes.c_double
        for steps,ramp,targets in [(3200,800,(50,53,47,51,49,52,50)),
                                    (201,100000,(2,1.88)),(200,1,(3018,3199.08)),
                                    (3200,799,(100,106,94)),(200,90,(50,))]:
            rates=(ctypes.c_double*len(targets))(*targets)
            width=hd_width(steps,ramp)
            times=hd_durations(steps,targets,width)
            for turn,target in enumerate(targets):
                values=[]
                for i in range(turn*steps,(turn+1)*steps):
                    speed=real(i,steps,rates,len(targets),ramp)
                    self.assertAlmostEqual(speed,hd_rate(i,steps,targets,width),places=9)
                    self.assertTrue(1<=speed<=3200)
                    values.append(speed)
                self.assertAlmostEqual(sum(1/v for v in values),times[turn])
                self.assertAlmostEqual(values[steps//2],target)

    def test_index(self):
        motor=SimpleNamespace(pulses=0)
        index=HallIndex(motor,3200,lambda pin,pull_up:Output())
        motor.pulses=3300
        self.assertTrue(index.report(final=True)["warning"])
        for n in (3310,3311,6512,9710):
            motor.pulses=n
            index.pin.when_activated()
        self.assertEqual(index.report()["errors_steps"],[2,-2])
        self.assertFalse(index.report()["warning"])
        motor.pulses=13400
        index.mark()
        self.assertTrue(index.report()["warning"])
        index.close()


if __name__=="__main__":
    unittest.main()
