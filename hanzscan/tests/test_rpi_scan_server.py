import json
import math
import struct
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from threading import Thread
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from rpi_scan_server import *
from compare_lidars import s9_checksum


def packet(start):
    angle=lambda a: 0xA000+round(a%360*64)
    data=HEADER+struct.pack("<HH",300*64,angle(start))
    data+=struct.pack("<HB",1000,30)*8+struct.pack("<H",angle(start+7))
    return data+struct.pack("<H",s9_checksum(data))


class FakeSensors:
    def status(self):
        return dict(lidar=True,frames=1,rpm=300,level=tilt((0,0,1)))
    def capture(self,after,guard):
        guard()
        return [(0,1000,20),(90,1000,25),(180,None,0)]


class FakeOutput:
    def __init__(self): self.active=False
    def on(self): self.active=True
    def off(self): self.active=False


class FakeMotor:
    def __init__(self):
        self.en=FakeOutput()
        self.moves=[]
    def safe(self): return True
    def move(self,delta,guard):
        guard()
        self.moves.append(delta)
    def off(self): self.en.off()


class WorkerFakeMotor:
    """Runs in a real spawned child, without touching Raspberry Pi GPIO."""
    def __init__(self,args):
        self.en=FakeOutput()
        self.args=args
        self.pulses=0
        self.leg=0
    def safe(self): return True
    def move(self,delta,guard):
        if getattr(self.args,"pass_speeds",()):
            speed=self.args.pass_speeds[self.leg]
            assert motor_profile(self.args)==(speed/2,speed,(abs(delta)-1)//2)
            self.leg+=1
        for _ in range(abs(delta)):
            guard()
            self.history.record(self.history.current.value+(1 if delta>0 else -1))
            self.pulses+=1
            self.shared_pulses.value=self.pulses
            time.sleep(.001)
    def off(self): self.en.off()
    def close(self): self.off()


class FakeLiveSensors(FakeSensors):
    def open_stream(self):
        stream=LiveFrames()
        self.stopping=threading.Event()
        frame=decode_frame(packet(0),"s9")
        def produce():
            while not self.stopping.wait(.005):
                stream.add(time.monotonic(),frame)
        self.thread=Thread(target=produce,daemon=True)
        self.thread.start()
        return stream
    def close_stream(self,stream):
        self.stopping.set()
        self.thread.join()


class Tests(unittest.TestCase):
    def test_stop_disables_immediately_and_blocks_activation(self):
        c=Controller(SimpleNamespace(max_angle=10),FakeSensors(),FakeMotor())
        c.motor.en.on()
        c.stop()
        self.assertFalse(c.motor.en.active)
        self.assertTrue(c.cancel.is_set())
        c.shutdown()
        with self.assertRaises(ValueError):
            c.zero("session1234567890",True)

    def test_park_pins(self):
        calls=[]
        self.assertTrue(park_motor_pins(lambda cmd,**kwargs:calls.append(cmd)))
        self.assertEqual(calls,[["pinctrl","set","25","op","dh"],["pinctrl","set","23","op","dl"]])

    def test_manually_verified_range_cli(self):
        import subprocess
        script=Path(__file__).resolve().parents[1]/"tools"/"rpi_scan_server.py"
        base=[sys.executable,str(script),"--host","127.0.0.1","--data","/dev/null","--max-angle","180"]
        rejected=subprocess.run(base,capture_output=True,text=True)
        self.assertIn("--verified-travel",rejected.stderr)
        accepted=subprocess.run(base+["--verified-travel"],capture_output=True,text=True)
        self.assertIn("FileExistsError",accepted.stderr)  # range accepted, no HW initialized
        self.assertNotIn("Rozsah >10",accepted.stderr)

    def test_stop_during_poll_guard(self):
        for stop in (True, False):
            with self.subTest(stop=stop):
                m=MotorProcess(SimpleNamespace(),park=lambda:dict(ok=True))
                m.stop_flag.value=0
                alive=True
                m.process=SimpleNamespace(is_alive=lambda:alive)
                m.pipe=SimpleNamespace(send=lambda _:None,poll=lambda _:False)
                def guard():
                    nonlocal alive
                    if getattr(guard,"started",False):
                        m.stop_flag.value=int(stop)
                        alive=False
                    guard.started=True
                expected=InterruptedError if stop else RuntimeError
                with self.assertRaisesRegex(expected,"STOP" if stop else "neodpovídá"):
                    m.move(10,guard)

    def test_worker_diagnostic_after_drain(self):
        for fault in (0,1):
            m=MotorProcess(SimpleNamespace(),park=lambda:dict(ok=True))
            m.stop_flag.value=0
            m.process=SimpleNamespace(is_alive=lambda:not m.pulses)
            m.pipe=SimpleNamespace(send=lambda _:None,poll=lambda _:bool(m.pulses),
                                   recv=lambda:("error","Watchdog DMA: ztráta spojení"))
            def guard():
                if getattr(guard,"started",False):
                    m.pulses=18432
                    m.fault.value=fault
                    if fault:
                        raise RuntimeError("Motorový proces není připraven")
                guard.started=True
            with self.assertRaisesRegex(RuntimeError,"Watchdog DMA"):
                m.sweep([-3200]*30,guard)

    def test_isolated_worker(self):
        park_calls=[]
        def park():
            park_calls.append(True)
            return dict(ok=True,summary="EN HIGH / STEP LOW",readings=[])
        m=MotorProcess(SimpleNamespace(limits=False,reverse=False),WorkerFakeMotor,park=park)
        try:
            self.assertIsNone(m.process)
            self.assertTrue(m.safe())
            m.on()
            process=m.process
            self.assertNotEqual(process.pid,os.getpid())
            self.assertTrue(m.enabled.value)
            m.move(12,lambda:m.safe())
            self.assertEqual(m.pulses,12)
            m.off()
            self.assertFalse(m.enabled.value)
            self.assertFalse(process.is_alive())
            self.assertIsNone(m.process)
            self.assertGreaterEqual(len(park_calls),2)
            m.on()
            self.assertEqual(m.pulses,0)
            failures=[]
            def run_long():
                try:
                    m.move(300,lambda:m.safe())
                except InterruptedError:
                    failures.append("stopped")
            t=Thread(target=run_long);t.start();time.sleep(.045);m.off();t.join(2)
            self.assertFalse(t.is_alive())
            self.assertFalse(m.enabled.value)
            self.assertLess(m.pulses,300)
            self.assertEqual(failures,["stopped"])
            m.on()
            # No controller heartbeat: the motor worker must autonomously de-energize.
            time.sleep(1.2)
            self.assertFalse(m.enabled.value)
            self.assertTrue(m.fault.value)
        finally:
            m.close()
        self.assertIsNone(m.process)

    def test_history_signed_and_timed_rows(self):
        h=StepHistory(mp.get_context("spawn"))
        h.record(0,1000);h.record(10,1010);h.record(20,1020);h.record(10,1030)
        self.assertIsNone(h.at(.999))
        self.assertEqual(h.at(1.015),10)
        self.assertEqual(h.at(1.025),20)
        self.assertEqual(h.at(1.035),10)
        rows,missed=timed_rows(1.04,decode_frame(packet(0),"s9"),h,3200,1,0,(0,0,0))
        self.assertEqual(missed,0)
        self.assertEqual(len(rows),8)
        self.assertTrue(all(abs(r[4]-1.125)<1e-8 for r in rows))

    def test_hd_plan_and_filter(self):
        cfg=SimpleNamespace()
        for invalid in [0,-5,3019,float("nan")]:
            with self.assertRaises(ValueError):
                sweep_plan(cfg,dict(high_density=True,hd_speed=invalid),10,1600)
        sweep_plan(cfg,dict(high_density=True,background=True),20,1600)
        self.assertEqual(cfg.pass_speeds[:7],(50,53,47,51,49,52,50))
        self.assertEqual(sweep_status(cfg,0)["total_s"],881)
        self.assertEqual(cfg.motor_ramp,799)
        self.assertEqual(sweep_status(cfg,0)["ramp"],800)
        self.assertEqual(sweep_status(cfg,1600)["speed"],26.5)
        self.assertEqual(sweep_status(cfg,32000)["remaining_s"],0)
        self.assertGreater(motion_timeout(32000,cfg),sum(cfg.pass_seconds))
        with tempfile.TemporaryDirectory() as root:
            scan=ScanFile(Path(root),{})
            scan.append_rows([(x,0,0,q,0,0,1) for x,q in [(.001,5),(.003,7),(-.001,9)]])
            scan.finish("complete",None)
            raw=(scan.path/"scan.ply").read_bytes()
            scan.filter_cloud(threading.Event())
            self.assertEqual(scan.meta["filtered_points"],1)
            self.assertEqual((scan.path/"filtered.ply").read_text().splitlines()[-1],"0.0020000 0.0000000 0.0000000 6")
            self.assertEqual((scan.path/"scan.ply").read_bytes(),raw)

    def test_background_sweep(self):
        for action in ("complete","stop","lidar","lease"):
            with self.subTest(action=action), tempfile.TemporaryDirectory() as root:
                cfg=SimpleNamespace(data=Path(root),max_angle=180,steps_per_rev=3200,theta_sign=1,
                                    theta_zero=103,pivot=(0,0,0),limits=False,reverse=False)
                motor=MotorProcess(cfg,WorkerFakeMotor,park=lambda:dict(ok=True,summary="parked",readings=[]))
                c=Controller(cfg,FakeLiveSensors(),motor)
                try:
                    c.start("initial-session-123","sweep",dict(arc=5,passes=8,confirmed=True,
                            high_density=True,hd_speed=50,background=action!="lease"))
                    job=c.job
                    deadline=time.monotonic()+3
                    while motor.pulses<5 and time.monotonic()<deadline:
                        time.sleep(.005)
                    self.assertGreaterEqual(motor.pulses,5)
                    with c.lock:
                        c.owner_time=time.monotonic()-LEASE-1
                    state=c.heartbeat("new-device-session-456")
                    self.assertTrue(state["sweep"]["high_density"])
                    self.assertEqual(state["sweep"]["background"],action!="lease")
                    if action=="stop":
                        c.stop("new-device-session-456",1)
                    if action=="lidar":
                        c.sensors.status=lambda:dict(lidar=False,level=None)
                    job.join(4)
                    self.assertFalse(job.is_alive())
                    self.assertIsNone(motor.process)
                    self.assertFalse(motor.enabled.value)
                    self.assertEqual(c.state,dict(complete="complete",stop="stopped",lidar="error",lease="stopped")[action],c.error)
                    if action=="complete":
                        self.assertEqual(c.scan.meta["passes"],8)
                        self.assertTrue(c.status()["filtered"])
                        self.assertEqual(c.scan.meta["pass_speeds"],(50,53,47,51,49,52,50,53))
                    if action=="lidar":
                        self.assertIn("LiDAR",c.error)
                finally:
                    c.shutdown()
                    if c.job: c.job.join(4)
                    motor.close()

    def test_slow_storage_does_not_starve_motor(self):
        original=os.fsync
        calls=[]
        def slow(fd):
            if not calls:
                calls.append(True)
                time.sleep(1.15)  # longer than the motor watchdog
            original(fd)
        with patch("os.fsync",slow):
            self.check_continuous_scan(2,95)
        self.assertTrue(calls)

    def test_sweep_write_error(self):
        with tempfile.TemporaryDirectory() as root:
            scan=ScanFile(Path(root),{})
            writer=SweepWriter(scan)
            with patch.object(scan,"append_rows",side_effect=OSError("disk full")):
                writer.submit([(1,2,3,4)])
                with self.assertRaisesRegex(OSError,"disk full"):
                    writer.close()
            self.assertEqual(scan.meta["points"],0)

    def test_continuous_scan(self):
        for passes,arc in [(2,18),(12,4),(100,1)]:
            with self.subTest(passes=passes):
                self.check_continuous_scan(passes,arc)

    def check_continuous_scan(self,passes,arc):
        with tempfile.TemporaryDirectory() as d:
            args=SimpleNamespace(data=Path(d),bench_test=True,max_angle=180,steps_per_rev=3200,theta_sign=1,theta_zero=0,pivot=(0,0,0),limits=False,reverse=False)
            motor=MotorProcess(args,WorkerFakeMotor,park=lambda:dict(ok=True,summary="parked",readings=[]))
            c=Controller(args,FakeLiveSensors(),motor)
            session="session1234567890"
            try:
                for invalid in [0,-1,6.7,True,101]:
                    with self.assertRaises(ValueError):
                        c.start(session,"sweep",{"arc":arc,"passes":invalid,"confirmed":True})
                    self.assertIsNone(c.job)
                c.start(session,"sweep",{"arc":arc,"passes":passes,"direction":"right","confirmed":True,"theta_zero":103,"min_pps":80,"ramp":50})
                job=c.job
                if job: job.join(4)
                self.assertEqual(c.state,"complete",c.error)
                self.assertEqual(c.scan.meta["passes"],passes)
                self.assertEqual(c.status()["passes_requested"],passes)
                self.assertEqual(motor.history.current.value,0)
                self.assertEqual(c.scan.meta["direction"],"right")
                self.assertTrue(c.scan.meta["right_dir_high"])
                self.assertTrue(c.status()["right_dir_high"])
                self.assertEqual(c.scan.meta["theta_zero"],103)
                self.assertTrue(c.scan.meta["flip_z"])
                self.assertEqual(tuple(c.scan.meta["motor_profile"]),(80,350,50))
                self.assertEqual(args.theta_zero,0)
                self.assertEqual(c.scan.meta["mode"],"continuous")
                self.assertGreater(c.scan.meta["points"],0)
                self.assertEqual(motor.pulses,round(arc*3200/360)*passes)
                self.assertIsNone(motor.process)
                with c.scan.csv.open() as src:
                    yaws=[float(r["yaw_deg"]) for r in csv.DictReader(src)]
                self.assertEqual(len(yaws),c.scan.meta["points"])
                self.assertEqual(sum(c.scan.meta["pass_counts"]),len(yaws))
                self.assertLess(min(yaws),-arc/2)
                self.assertGreater(max(yaws),-arc/2)
                self.assertTrue(any(b>a for a,b in zip(yaws,yaws[1:])))
                self.assertTrue(any(b<a for a,b in zip(yaws,yaws[1:])))
                self.assertTrue((c.scan.path/"scan.ply").exists())
            finally:
                c.shutdown()
                job=c.job
                if job: job.join(4)
                motor.close()

    def test_job_profile_validation(self):
        for config in (dict(ramp=1.5),dict(min_pps=0),dict(max_pps=3201),
                       dict(min_pps=120,max_pps=80),dict(min_pps=float("nan"))):
            with self.assertRaises(ValueError):
                job_settings(SimpleNamespace(),config)

    def test_exact_motor_pulse_profile(self):
        ns=0
        edges=[]
        def clock():
            nonlocal ns
            ns+=1000
            return ns
        def wait(seconds):
            nonlocal ns
            ns+=round(seconds*1e9)
        class Pin(FakeOutput):
            def on(self):
                super().on()
                edges.append(ns)
        motor=Motor.__new__(Motor)
        motor.args=SimpleNamespace(reverse=False)
        motor.step=Pin();motor.dir=Pin();motor.pulses=0
        motor.history=StepHistory(mp.get_context("spawn"))
        with patch("rpi_scan_server.time.sleep",new=wait),patch("rpi_scan_server.time.monotonic_ns",new=clock):
            motor.move(-800,lambda:None)
            self.assertTrue(motor.dir.value)
            self.assertEqual(motor.history.current.value,-800)
            self.assertAlmostEqual(edges[0]/1e9,.1,places=5)
            motor.move(800,lambda:None)
            self.assertFalse(motor.dir.value)
            self.assertAlmostEqual((edges[800]-edges[799])/1e9,.011,places=5)
            self.assertEqual(motor.pulses,len(edges))
            self.assertEqual(len(edges),1600)
            self.assertFalse(motor.step.active)
            self.assertEqual(motor.history.current.value,0)
            stats=motor.history.timing()
            self.assertEqual(stats["n"],1598)
            self.assertLess(stats["max_error_ms"],.01)
            self.assertEqual(motor_profile(motor.args),(100,350,800))
            for i in [0,100,200,400,699,798]:
                self.assertAlmostEqual((edges[i+1]-edges[i])/1e9,1/pulse_rate(i,800,800,100,350),places=5)
            self.assertEqual(motion_timeout(800,motor.args),15)
            edges.clear()
            motor.args=SimpleNamespace(reverse=True,motor_min_speed=300,motor_max_speed=3200,motor_ramp=800)
            motor.move(800,lambda:None)
            self.assertTrue(motor.dir.value)
            for i in [0,400,798]:
                self.assertAlmostEqual((edges[i+1]-edges[i])/1e9,1/pulse_rate(i,800,800,300,3200),places=5)

    def test_physical_dir_mapping(self):
        for reverse in (False,True):
            cfg=SimpleNamespace(reverse=reverse)
            self.assertEqual(dir_high(-1,cfg),not reverse)
            self.assertEqual(dir_high(1,cfg),reverse)

    def test_jog_and_direct_scan(self):
        with tempfile.TemporaryDirectory() as d:
            args=SimpleNamespace(data=Path(d),bench_test=True,max_angle=10,steps_per_rev=3200,theta_sign=1,theta_zero=0,pivot=(0,0,0))
            m=FakeMotor();sensor=FakeSensors();c=Controller(args,sensor,m);session="session1234567890"
            original_status=sensor.status
            sensor.status=lambda:dict(original_status(),lidar=False,level=None)
            for mode,want in (("right",[-800]),("left",[800]),("roundtrip",[-800,800])):
                m.moves.clear()
                c.start(session,"jog",{"direction":mode,"confirmed":True})
                job=c.job
                if job: job.join(4)
                self.assertEqual(c.state,"complete")
                self.assertEqual(m.moves,want)
                self.assertFalse(m.en.active)
            sensor.status=original_status
            c.start(session,"scan",{"arc":2,"confirmed":True,"seq":1})
            job=c.job
            if job: job.join(4)
            self.assertEqual(c.state,"complete")
            self.assertEqual(c.scan.meta["points"],4)
            c.stop(session,3)
            with self.assertRaises(ValueError):
                c.start(session,"jog",{"direction":"right","confirmed":True,"seq":2})
            args.bench_test=False
            with self.assertRaises(ValueError):
                c.start(session,"jog",{"direction":"right","confirmed":True})

    def test_park_readback(self):
        calls=[]
        def run(cmd,**kwargs):
            calls.append(cmd)
            if cmd[1]=="get":
                pin=cmd[2];level="hi" if pin=="25" else "lo"
                return subprocess.CompletedProcess(cmd,0,stdout=f"{pin}: op -- -- | {level} // GPIO{pin} = output")
            return subprocess.CompletedProcess(cmd,0)
        result=park_and_verify(run)
        self.assertTrue(result["ok"])
        self.assertEqual(calls,[["pinctrl","set","25","op","dh"],["pinctrl","set","23","op","dl"],["pinctrl","get","25"],["pinctrl","get","23"]])
        def wrong(cmd,**kwargs):
            return subprocess.CompletedProcess(cmd,0,stdout="25: op -- -- | lo")
        self.assertFalse(park_and_verify(wrong)["ok"])

    def test_parser(self):
        p=Parser()
        bad=bytearray(packet(0));bad[-1]^=1
        self.assertEqual(list(p.feed(b"noise"+bad+packet(8)[:13])),[])
        frames=list(p.feed(packet(8)[13:]+packet(16)))
        self.assertEqual([f.start for f in frames],[8,16])
        self.assertEqual(p.rejected,1)

    def test_turn(self):
        t=Turns()
        result=None
        for a in range(0,1080,8):
            f=decode_frame(packet(a),"s9")
            r=t.add(f,a)
            if r: result=r
        self.assertIsNotNone(result)
        self.assertEqual(len(result[2]),360)
        self.assertGreater(result[1],result[0])

    def test_level_and_xyz(self):
        self.assertEqual(tilt((0,0,1))["roll"],0)
        self.assertTrue(tilt((0,0,1))["stable"])
        self.assertFalse(tilt((0,0,-1))["stable"])
        self.assertAlmostEqual(tilt((0,.5,math.sqrt(.75)))["roll"],30)
        self.assertAlmostEqual(xyz(90,1000,0)[2],1)
        self.assertAlmostEqual(xyz(0,1000,90)[1],1)
        self.assertEqual(targets(10,2,3200),[0,18,36,53,71,89])
        with self.assertRaises(ValueError): gps_value({"lat":91,"lon":14})

    def test_job(self):
        with tempfile.TemporaryDirectory() as d:
            args=SimpleNamespace(data=Path(d),max_angle=10,steps_per_rev=3200,theta_sign=1,theta_zero=0,pivot=(0,0,0))
            m=FakeMotor(); c=Controller(args,FakeSensors(),m)
            s="session1234567890"
            with self.assertRaises(ValueError): c.start(s,"test",{"arc":2})
            c.zero(s,True)
            self.assertTrue(c.heartbeat(s)["zeroed"])
            self.assertFalse(c.heartbeat("another-session1234")["zeroed"])
            self.assertFalse(c.status()["zeroed"])
            with self.assertRaises(ValueError): c.start(s,"test",{"arc":11})
            c.start(s,"scan",{"arc":2,"gps":{"lat":50,"lon":14,"accuracy":10}})
            job=c.job
            if job: job.join(4)
            self.assertEqual(c.state,"complete")
            self.assertFalse(m.en.active)
            self.assertEqual(c.scan.meta["points"],4)
            self.assertTrue((c.scan.path/"scan.ply").exists())
            self.assertEqual(json.loads((c.scan.path/"metadata.json").read_text())["gps"]["accuracy_m"],10)
            with self.assertRaises(ValueError): c.start(s,"test",{"arc":2})
            c.owner_time=time.monotonic()-6
            with self.assertRaises(InterruptedError): c.guard()
            c.zero(s,True);c.start(s,"scan",{"arc":10})
            job=c.job;c.stop()
            if job: job.join(4)
            self.assertIn(c.state,("stopped","complete"))
            self.assertFalse(m.en.active)

    def test_rgb(self):
        self.assertEqual(DEFAULT_SERIAL,"/dev/serial0")
        self.assertEqual(RGB_PINS,(20,16,21))
        self.assertEqual(rgb_state({"state":"running","phone":True,"lidar":True},.01),(0,0,1))
        self.assertEqual(rgb_state({"state":"idle","phone":True,"lidar":True},.01),(0,1,0))
        self.assertEqual(rgb_state({"state":"error","phone":True,"lidar":True},.01),(1,0,0))

    def test_http_stop_parks_after_worker_exit(self):
        calls=[]
        def park():
            calls.append(True)
            return dict(ok=True,summary="EN HIGH / STEP LOW",readings=[])
        args=SimpleNamespace(bench_test=True,max_angle=10,steps_per_rev=3200,limits=False,reverse=False)
        motor=MotorProcess(args,WorkerFakeMotor,park=park)
        c=Controller(args,FakeSensors(),motor)
        srv=ThreadingHTTPServer(("127.0.0.1",0),handler(c))
        thread=Thread(target=srv.serve_forever,daemon=True);thread.start()
        base=f"http://127.0.0.1:{srv.server_port}"
        def post(path,**body):
            req=Request(base+"/api/"+path,data=json.dumps(dict(session="1234567890123456",**body)).encode(),headers={"X-HanzScan-Control":"1"})
            return json.loads(urlopen(req).read())
        try:
            self.assertTrue(post("heartbeat")["gpio"]["ok"])
            post("jog",direction="right",confirmed=True,seq=1)
            deadline=time.monotonic()+3
            while not motor.enabled.value and time.monotonic()<deadline:
                time.sleep(.01)
            self.assertTrue(motor.enabled.value)
            process=motor.process
            stopped=post("stop",seq=2)
            self.assertTrue(stopped["gpio"]["ok"])
            self.assertFalse(process.is_alive())
            self.assertFalse(motor.enabled.value)
            self.assertIsNone(motor.process)
            self.assertGreaterEqual(len(calls),2)
            job=c.job
            if job: job.join(4)
            self.assertEqual(c.state,"stopped")
        finally:
            c.shutdown()
            job=c.job
            if job: job.join(4)
            motor.close()
            srv.shutdown();srv.server_close();thread.join()

    def test_http_jog_and_scan(self):
        with tempfile.TemporaryDirectory() as d:
            args=SimpleNamespace(data=Path(d),bench_test=True,max_angle=10,steps_per_rev=3200,theta_sign=1,theta_zero=0,pivot=(0,0,0))
            motor=FakeMotor();c=Controller(args,FakeSensors(),motor)
            srv=ThreadingHTTPServer(("127.0.0.1",0),handler(c))
            thread=Thread(target=srv.serve_forever,daemon=True);thread.start()
            base=f"http://127.0.0.1:{srv.server_port}"
            def post(path,**body):
                req=Request(base+"/api/"+path,data=json.dumps(dict(session="1234567890123456",**body)).encode(),headers={"X-HanzScan-Control":"1"})
                return json.loads(urlopen(req).read())
            try:
                self.assertTrue(post("heartbeat")["bench"])
                status=post("jog",direction="right",confirmed=True,seq=1)
                self.assertEqual(status["requested_pulses"],800)
                job=c.job
                if job: job.join(4)
                self.assertEqual(motor.moves,[-800])
                self.assertFalse(motor.en.active)
                post("scan",arc=2,confirmed=True,seq=2)
                job=c.job
                if job: job.join(4)
                self.assertEqual(post("heartbeat")["points"],4)
                self.assertFalse(motor.en.active)
                saved=c.scan.path
                for route,filename in [("ply","scan.ply"),("metadata","metadata.json")]:
                    with urlopen(base+"/api/"+route) as response:
                        self.assertEqual(response.read(),(saved/filename).read_bytes())
                        self.assertEqual(int(response.headers["Content-Length"]),(saved/filename).stat().st_size)
                c.scan.meta.update(mirror_y=True,flip_z=True)
                c.cloud=[(1,2,3,7)]
                self.assertEqual(json.loads(urlopen(base+"/api/cloud").read()),[[1,-2,-3,7]])
                self.assertEqual(c.cloud,[(1,2,3,7)])
                cleared=post("clear")
                self.assertEqual(cleared["points"],0)
                self.assertIsNone(cleared["scan"])
                self.assertEqual(json.loads(urlopen(base+"/api/cloud").read()),[])
                self.assertTrue((saved/"scan.ply").exists())
                self.assertTrue((saved/"points.csv").exists())
            finally:
                c.shutdown();srv.shutdown();srv.server_close();thread.join()

    def test_http(self):
        c=Controller(SimpleNamespace(max_angle=10),FakeSensors(),None)
        srv=ThreadingHTTPServer(("127.0.0.1",0),handler(c))
        t=Thread(target=srv.serve_forever,daemon=True);t.start()
        base=f"http://127.0.0.1:{srv.server_port}"
        try:
            self.assertIn(b"HanzScan",urlopen(base+"/").read())
            self.assertFalse(json.loads(urlopen(base+"/api/status").read())["motion"])
            bad=Request(base+"/api/heartbeat",data=b'{"session":"1234567890123456"}')
            with self.assertRaises(HTTPError) as err: urlopen(bad)
            self.assertEqual(err.exception.code,403)
            cross=Request(base+"/api/heartbeat",data=b'{"session":"1234567890123456"}',headers={"X-HanzScan-Control":"1","Origin":"https://other.invalid"})
            with self.assertRaises(HTTPError) as err: urlopen(cross)
            self.assertEqual(err.exception.code,403)
            req=Request(base+"/api/heartbeat",data=b'{"session":"1234567890123456"}',headers={"X-HanzScan-Control":"1"})
            status=json.loads(urlopen(req).read())
            self.assertTrue(status["phone"])
            self.assertFalse(status["motion"])
        finally:
            srv.shutdown();srv.server_close();t.join()


if __name__=="__main__":
    unittest.main()
