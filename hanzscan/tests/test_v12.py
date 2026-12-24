import os,sys,unittest,tempfile,time,math,threading,multiprocessing as mp
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from rpi_scan_server import StepHistory,FrameClock,timed_rows,ScanFile,Sensors,monotonic_ms
from native_step import NativeStep
from scan_processing import estimate_rotations,write_color,rgb

class V12(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("HS_FAKE_SO"),"Use tests/run.sh for the compiled GPIO simulator")
    def test_native_clock_stop_watchdog(self):
        # HS_TEST replaces only the GPIO file descriptor and write operations.
        dev=NativeStep(os.environ["HS_FAKE_SO"])
        try:
            self.assertEqual(dev.lib.test_late_heartbeat(),0)
            ctx=mp.get_context("spawn")
            stop,beat,pulses=ctx.RawValue('B',0),ctx.RawValue('I',monotonic_ms()),ctx.RawValue('I',0)
            h=StepHistory(ctx)
            h.record(0)
            for sign in (-1,1):
                beat.value=monotonic_ms()
                dev.run(sign*20,(200,400,5),h,stop,beat,pulses,1000)
                self.assertEqual(dev.lib.test_level(),0)
                self.assertEqual(h.current.value,-20 if sign<0 else 0)
            self.assertEqual((h.count.value,pulses.value,h.intervals.value),(41,40,38))
            self.assertEqual(h.at(time.monotonic()),0)
            beat.value=monotonic_ms()-1500
            with self.assertRaises(RuntimeError):
                dev.run(10,(100,100,1),h,stop,beat,pulses,1000)
            self.assertEqual(pulses.value,40)
            beat.value=monotonic_ms()
            timer=threading.Timer(.05,lambda:setattr(stop,'value',1))
            timer.start()
            with self.assertRaises(InterruptedError):
                dev.run(100,(100,100,10),h,stop,beat,pulses,1000)
            timer.join()
            self.assertLess(pulses.value,140)
            self.assertEqual(dev.lib.test_level(),0)
        finally:
            dev.close()

    def test_usb_backtrack_and_reversal(self):
        h=StepHistory(mp.get_context('spawn'))
        for i,k in enumerate([0,1,2,1,0]):
            h.record(k,1000+i*10)
        clock=FrameClock(2)
        frame=SimpleNamespace(start=10,end=17,rpm=300,points=[(i,1000,3) for i in range(10,18)])
        rows=[]
        for received in (1.019,1.015,1.031,1.045):
            rows.extend(timed_rows(received,frame,h,3200,1,103,(0,0,0),clock)[0])
        self.assertGreater(clock.corrections,0)
        for k in (7,8,9):
            self.assertEqual([r[k] for r in rows],sorted(r[k] for r in rows))
        self.assertEqual(rows[-1][7],2)
        h.reset();h.record(5,4294967.1);h.record(6,4294967.6)
        self.assertEqual(h.at(4294.9672),5)
        self.assertEqual(h.at(4294.9677),6)

    def test_fixed_imu(self):
        with tempfile.TemporaryDirectory() as d:
            s=Sensors(None,True,d)
            g=(.5,.5,math.sqrt(.5))
            s.gravity.extend([g]*16)
            s.level_time=time.monotonic()
            s.set_level(False)
            new=Sensors(None,True,d)
            z=new.read_level(g)
            self.assertAlmostEqual(z["roll"],0)
            self.assertAlmostEqual(z["pitch"],0)
            self.assertGreater(abs(z["raw"]["roll"]),20)
            s.gravity.append((1,0,0))
            with self.assertRaises(ValueError):s.set_level(False)
            s.set_level(True)
            self.assertFalse(Sensors(None,True,d).read_level(g)["calibrated"])

    def test_alignment(self):
        import numpy as np
        cloud=np.random.default_rng(42).uniform(-2,2,(5000,3))
        a=math.radians(.4)
        c,s=math.cos(a),math.sin(a)
        rotated=cloud@np.array([[c,s,0],[-s,c,0],[0,0,1.]])
        result=estimate_rotations([cloud,rotated,cloud,[],cloud+30],threading.Event())
        self.assertAlmostEqual(result[1]["deg"],-.4,delta=.025)
        self.assertEqual([r["deg"] for r in result[2:]],[0,0,0])

    def test_colors_cells(self):
        self.assertNotEqual(rgb(0,0,0,"height"),rgb(0,0,0,"distance"))
        for mm in [3,5,10,20]:
            with tempfile.TemporaryDirectory() as d:
                s=ScanFile(Path(d),dict(voxel_mm=mm,color_mode="height",mode="continuous",alignment=[dict(deg=90)]))
                s.append_rows([(x,0,0,5,0,0,1,1,3,1) for x in [.001,.002,.006,.007,.013,.014]])
                s.finish("complete",None)
                cancel=threading.Event()
                write_color(s,cancel)
                self.assertEqual((s.path/"preview.bin").stat().st_size,72)
                line=(s.path/"color.ply").read_text().split("end_header\n")[1].splitlines()[0].split()
                self.assertEqual(len(line),7)
                self.assertAlmostEqual(float(line[1]),.001)
                s.filter_cloud(cancel)
                self.assertEqual(s.meta["filtered_points"],{3:3,5:3,10:2,20:1}[mm])
                self.assertEqual(s.meta["filter_voxel_mm"],mm)

if __name__=="__main__":
    unittest.main()
