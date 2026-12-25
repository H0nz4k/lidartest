"""No hardware. Exercise real motion code with a finite two-slot DMA model."""
import json
import multiprocessing as mp
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from urllib.request import Request, urlopen

from test_rpi_scan_server import Controller, FakeLiveSensors, FakeOutput, MotorProcess
from rpi_scan_server import Motor, StepHistory, handler, monotonic_ms, ThreadingHTTPServer, sweep_plan, motor_profile
from motor_test import pulse_rate
from turntable import hd_rate
import dma_step


class Waves:
    RISING_EDGE = 0
    WAVE_MODE_ONE_SHOT = 0
    WAVE_MODE_ONE_SHOT_SYNC = 2
    NO_TX_WAVE = 9999
    connected = True

    def __init__(self, real_time=False):
        self.current = self.queued = None
        self.slots = {}
        self.log = []
        self.periods = []
        self.real_time = real_time
        self.tick = 0xfffff000
        self.drop = False

    def write(self, pin, value):
        assert pin == 23 and value == 0
        self.level = value
        self.log.append("low")

    def read(self, pin):
        return self.level

    def callback(self, pin, edge, cb):
        assert (pin, edge) == (23, 0)
        self.cb = cb
        return NS(cancel=lambda: self.log.append("cancel"))

    def get_current_tick(self):
        return self.tick

    def wave_add_new(self):
        self.data = []

    @staticmethod
    def pulse(on, off, duration):
        return on, off, duration

    def wave_add_generic(self, data):
        for high, low in zip(data[::2], data[1::2]):
            assert high == (1 << 23, 0, 50)
            assert low[:2] == (0, 1 << 23) and low[2] > 0
            self.data.append(50 + low[2])

    def wave_create_and_pad(self, percent):
        assert percent == 45 and len(self.slots) < 2
        wid = int(0 in self.slots)
        self.slots[wid] = self.data
        return wid

    def wave_send_using_mode(self, wid, mode):
        if mode == 0:
            assert self.current is None
            self.current = wid
            self.due = time.monotonic()
            self.log.append("start")
        else:
            assert mode == 2 and self.current is not None and self.queued is None
            self.queued = wid
            self.log.append("sync")

    def wave_tx_at(self):
        while self.current is not None:
            if self.real_time and time.monotonic() < self.due:
                break
            block = self.slots[self.current]
            if not block:
                self.current, self.queued = self.queued, None
                break
            period = block.pop(0)
            self.periods.append(period)
            self.level = 1
            if not self.drop:
                self.cb(23, 1, self.tick)
            self.tick = (self.tick + period) & 0xffffffff
            self.due += period / 1e6
            if not self.real_time:
                break
        return self.current if self.current is not None else self.NO_TX_WAVE

    def wave_tx_busy(self):
        return self.current is not None

    def wave_delete(self, wid):
        assert wid not in (self.current, self.queued)
        del self.slots[wid]

    def wave_tx_stop(self):
        self.log.append("abort")
        self.current = self.queued = None

    def stop(self):
        self.log.append("disconnect")


class DMA(unittest.TestCase):
    def setUp(self):
        self.pi = Waves()
        self.stop, self.beat, self.pulses = NS(value=0), NS(value=monotonic_ms()), NS(value=0)
        self.h = StepHistory(mp.get_context("spawn"))
        with patch("dma_step.connect", return_value=(self.pi, self.pi)):
            self.s = dma_step.DmaStep(lambda: self.pi.log.append("disabled"))
        self.addCleanup(self.s.close)

    def motion(self, delta, profile=(100, 200, 200), **kw):
        # Simulate the parent heartbeat on virtual polls, even on a busy CI host.
        def heartbeat(_):
            self.beat.value = monotonic_ms()
        with patch("dma_step.time.sleep", heartbeat):
            self.s.run(delta, profile, self.h, self.stop, self.beat, self.pulses, 1000, **kw)

    def test_user_profile_360_and_tick_wrap(self):
        self.motion(-3200)
        self.assertEqual(self.h.current.value, -3200)
        self.assertEqual(self.pulses.value, 3200)
        self.assertEqual(self.h.timing()["n"], 3199)
        self.assertEqual(self.h.timing()["max_error_ms"], 0)
        self.assertEqual(self.pi.periods, [round(1e6 / pulse_rate(i, 3200, 200, 100, 200))
                                            for i in range(3200)])
        self.assertEqual(self.pi.log.count("start"), 1)
        self.assertFalse(self.pi.slots)

    def test_turntable_presets(self):
        for turns,base,seconds in [(1,0,13),(3,0,31),(6,100,197),(12,50,777),(50,50,3193),(20,100,642),
                                   (6,50,395),(24,50,1541),(18,75,773),(12,100,388)]:
            with self.subTest(turns=turns):
                cfg=NS(one_way=True)
                sweep_plan(cfg,dict(high_density=bool(base),hd_speed=base),turns,3200)
                self.pi.periods.clear()
                self.pi.log.clear()
                self.motion(-3200*turns,motor_profile(cfg),turn_steps=3200,speeds=cfg.pass_speeds)
                self.assertEqual(len(self.pi.periods),3200*turns)
                self.assertEqual(self.pi.log.count("start"),1)
                self.assertEqual(round(sum(self.pi.periods)/1e6),seconds)
                self.assertEqual(round(sum(cfg.pass_seconds)),seconds)
                self.assertFalse(self.pi.slots)

    def test_fifty_turns_at_350(self):
        self.motion(-160000, (100,350,200))
        self.assertEqual(self.pulses.value,160000)
        self.assertEqual(self.pi.log.count("start"),1)
        self.assertEqual(round(sum(self.pi.periods)/1e6),458)
        self.assertFalse(self.pi.slots)

    def test_thirty_revolutions(self):
        self.motion(-96000)
        self.assertEqual(self.pulses.value,96000)
        self.assertEqual(self.h.current.value,-96000)
        self.assertEqual(self.pi.log.count("start"),1)
        self.assertFalse(self.pi.slots)

    def test_hd_no_seam(self):
        speeds = (100,106,94,102,98,104,100,106,94,102)
        self.motion(32000, (100,350,800), turn_steps=3200, speeds=speeds)
        self.assertEqual(self.h.current.value, 32000)
        self.assertEqual(self.pi.periods, [round(1e6 / hd_rate(i,3200,speeds,800)) for i in range(32000)])
        self.assertEqual(self.pi.periods[0],20000)
        self.assertEqual(self.pi.periods[-1],round(1e6/51))
        for j in range(1,len(speeds)):
            seam=j*3200
            periods=self.pi.periods[seam-401:seam+401]
            self.assertEqual(periods[0],round(1e6/speeds[j-1]))
            self.assertEqual(periods[-1],round(1e6/speeds[j]))
            self.assertEqual(periods,sorted(periods,reverse=speeds[j]>speeds[j-1]))
            self.assertLessEqual(max(abs(a-b) for a,b in zip(periods,periods[1:])),3)
        self.assertEqual(self.h.timing()["max_error_ms"],0)
        self.assertEqual(self.pi.log.count("start"), 1)

    def test_stop_with_queued_wave(self):
        send = self.pi.wave_send_using_mode
        def cancel(wid, mode):
            send(wid, mode)
            if mode == 2:
                self.stop.value = 1
        self.pi.wave_send_using_mode = cancel
        with self.assertRaises(InterruptedError):
            self.motion(3200)
        self.assertEqual(self.pi.log[-3:], ["disabled", "abort", "low"])
        self.assertEqual(self.pi.wave_tx_at(), 9999)
        self.assertFalse(self.pi.slots)
        self.assertEqual(self.pi.level, 0)
        self.assertLess(self.pulses.value, 2)

    def test_watchdog_and_pre_cancel(self):
        self.beat.value -= 1100
        with self.assertRaisesRegex(InterruptedError, "Watchdog DMA.*Pi.*ms.*1000 ms"):
            self.motion(3200)
        self.stop.value = 1
        with self.assertRaisesRegex(InterruptedError, "STOP"):
            self.motion(3200)
        self.assertNotIn("start", self.pi.log)

    def test_lost_feedback(self):
        self.pi.drop = True
        with self.assertRaisesRegex(RuntimeError, "GPIO23"):
            self.motion(3200)
        self.assertEqual(self.pi.log[-3:], ["disabled", "abort", "low"])

    def test_broken_daemon_while_running(self):
        def lost():
            raise ConnectionResetError("pigpiod")
        self.pi.wave_tx_at = lost
        self.pi.wave_tx_stop = lost
        with self.assertRaises(ConnectionResetError):
            self.motion(3200)
        self.assertEqual(self.pi.log[-1], "disabled")
        self.assertEqual(self.pulses.value, 0)

    def test_loopback_only(self):
        for addr in ("::1", "127.0.0.1", None):
            with self.subTest(addr=addr):
                calls = []
                def client(host, port, show_errors):
                    self.assertEqual(port, 8888)
                    self.assertFalse(show_errors)
                    calls.append(host)
                    return Waves() if host == addr else NS(connected=False)

                with patch.dict(sys.modules, pigpio=NS(pi=client)):
                    if addr:
                        dma_step.check_daemon()
                    else:
                        with self.assertRaisesRegex(RuntimeError, "neodpovídá"):
                            dma_step.check_daemon()
                self.assertEqual(calls, ["::1"] if addr == "::1" else ["::1", "127.0.0.1"])

    def test_busy_daemon_is_left_alone(self):
        other = Waves()
        other.current = 1
        other.pi = lambda host, port, show_errors: other
        with patch.dict(sys.modules, pigpio=other), self.assertRaisesRegex(RuntimeError, "již vysílá"):
            dma_step.check_daemon()
        self.assertEqual(other.log, ["disconnect"])


class Output(FakeOutput):
    def close(self):
        self.off()


class SimMotor(Motor):
    def __init__(self, args):
        self.pi = Waves(real_time=True)
        self.args = args
        self.en, self.dir, self.limits = Output(), Output(), []
        with patch("dma_step.connect", return_value=(self.pi, self.pi)):
            self.step = dma_step.DmaStep(self.en.off)

    def close(self):
        super().close()
        assert not self.en.active and not self.pi.level and not self.pi.slots
        (self.args.data / "trace").write_text(json.dumps(self.pi.log))


def dma_simulator(root):
    args = NS(data=Path(root), bench_test=True, max_angle=180, steps_per_rev=200,
              theta_sign=1, theta_zero=103, pivot=(0,0,0), limits=False, reverse=False,
              verified_360=True, dma=True)
    motor = MotorProcess(args, SimMotor, park=lambda:dict(ok=True, summary="parked"))
    return Controller(args, FakeLiveSensors(), motor)


class Worker(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.c = dma_simulator(root.name)
        self.args, self.motor = self.c.args, self.c.motor
        self.addCleanup(self.c.shutdown)
        self.req = dict(arc=360, one_way=True, confirmed=True, passes=2, background=True,
                        high_density=True, hd_speed=1000, align=False)

    def test_complete_real_worker(self):
        self.c.start("turntable-session", "sweep", self.req)
        self.c.job.join(6)
        self.assertEqual(self.c.state, "complete", self.c.error)
        meta = self.c.scan.meta
        self.assertEqual((meta["step_engine"], meta["steps_emitted"], meta["passes"]), ("DMA",400,2))
        self.assertGreater(meta["points"], 0)
        self.assertEqual(meta["hd_curve"],"smoothstep")
        self.assertEqual(meta["motor_profile"][2],100)
        self.assertFalse(self.motor.enabled.value)

    def test_status_does_not_block_supervision_on_slow_storage(self):
        session="turntable-session"
        self.c.start(session,"sweep", self.req | dict(background=False, high_density=False,
                     passes=3,min_pps=100,max_pps=350,ramp=200))
        job=self.c.job
        deadline=time.monotonic()+4
        while self.motor.pulses<10 and time.monotonic()<deadline:
            time.sleep(.005)
        self.assertGreaterEqual(self.motor.pulses,10,self.c.error)
        scan=self.c.scan
        original=Path.exists
        probes=[]
        def slow_exists(path):
            if path.parent==scan.path and path.suffix==".ply":
                if not probes:
                    time.sleep(1.15)  # simulate a slow storage lookup during a heartbeat
                probes.append(path.name)
            return original(path)
        with patch.object(Path,"exists",slow_exists):
            self.c.heartbeat(session)
        job.join(6)
        self.assertEqual(self.c.state,"complete",self.c.error)
        self.assertEqual(probes,[])
        self.assertEqual(self.motor.pulses,600)
        self.assertTrue(0<scan.meta["max_beat_gap_ms"]<=1000)
        self.assertTrue(self.c.status()["export"])
        self.assertFalse(self.motor.enabled.value)

    def test_slow_conversion_does_not_starve_motor(self):
        import rpi_scan_server as server
        original=server.timed_rows
        stalled=False
        def delayed(*args,**kwargs):
            nonlocal stalled
            if not stalled and self.motor.pulses>=12:
                stalled=True
                time.sleep(1.15)
            return original(*args,**kwargs)
        with patch.object(server,"timed_rows",delayed):
            self.c.start("turntable-session","sweep",self.req | dict(
                passes=4, high_density=False, min_pps=100, max_pps=350, ramp=800))
            self.c.job.join(8)
        self.assertTrue(stalled)
        self.assertEqual(self.c.state,"complete",self.c.error)
        self.assertEqual(self.motor.pulses,800)
        self.assertFalse(self.motor.enabled.value)
        self.assertEqual(self.c.scan.meta["unmatched_points"],0)
        self.assertEqual(self.c.scan.meta["points"],sum(self.c.scan.meta["pass_counts"]))
        self.assertTrue(all(self.c.scan.meta["pass_counts"]))
        self.assertLess(self.c.scan.meta["max_beat_gap_ms"],1000)

        self.assertGreaterEqual(self.c.scan.meta["max_conversion_ms"],1100)
        self.assertGreater(self.c.scan.meta["frame_queue_peak"],1)

    def test_stop_with_blocked_converter(self):
        self.check_blocked_converter(manual=True)

    def test_stuck_conversion_aborts_before_join(self):
        self.check_blocked_converter(manual=False)

    def check_blocked_converter(self,manual):
        import rpi_scan_server as server
        original=server.timed_rows
        entered,release=threading.Event(),threading.Event()
        def block(*args,**kwargs):
            if self.motor.pulses>10 and not entered.is_set():
                entered.set()
                release.wait(7)
            return original(*args,**kwargs)
        with patch.object(server,"timed_rows",block):
            self.c.start("turntable-session","sweep",self.req | dict(passes=8,hd_speed=100))
            job=self.c.job
            try:
                self.assertTrue(entered.wait(4))
                self.assertTrue(self.motor.enabled.value)
                if manual:
                    self.c.stop()
                deadline=time.monotonic()+(1 if manual else 3.5)
                while self.motor.enabled.value and time.monotonic()<deadline:
                    time.sleep(.01)
                self.assertFalse(self.motor.enabled.value)
                self.assertLess(self.motor.pulses,1600)
                self.assertTrue(job.is_alive())
            finally:
                release.set()
                job.join(6)
        self.assertFalse(job.is_alive())
        self.assertEqual(self.c.state,"stopped" if manual else "error",self.c.error)
        if not manual:
            self.assertIn("Převod dat LiDARu",self.c.error)
        self.assertIn("abort",json.loads((self.args.data/"trace").read_text()))

    def test_missing_heartbeat_still_aborts_background_motion(self):
        guard=self.c.guard
        stalled=False
        def stall_once():
            nonlocal stalled
            guard()
            if not stalled and self.motor.pulses>=10:
                stalled=True
                time.sleep(1.25)
        with patch.object(self.c,"guard",stall_once):
            self.c.start("turntable-session","sweep", self.req | dict(passes=3,hd_speed=100))
            self.c.job.join(7)
        self.assertTrue(stalled)
        self.assertEqual(self.c.state,"error",self.c.error)
        self.assertRegex(self.c.error,"Watchdog DMA.*Pi.*ms.*1000 ms")
        meta=json.loads((self.c.scan.path/"metadata.json").read_text())
        self.assertGreaterEqual(meta["control_peaks_ms"]["guard"],1200)
        self.assertIn("poll",meta["control_peaks_ms"])
        self.assertEqual(self.c.status()["scan_status"],"error")
        self.assertTrue(self.c.status()["export"])
        self.assertGreater(meta["points"],0)
        ply=(self.c.scan.path/"scan.ply").read_text().splitlines()
        self.assertEqual(len(ply)-ply.index("end_header")-1,meta["points"])
        self.assertFalse(self.c.status()["filtered"])
        self.assertLess(self.motor.pulses,600)
        self.assertFalse(self.motor.enabled.value)
        self.assertIn("abort",json.loads((self.args.data/"trace").read_text()))

    def test_shutdown_mid_rotation(self):
        self.c.start("turntable-session", "sweep", self.req | dict(hd_speed=100))
        job = self.c.job
        end = time.monotonic() + 4
        while self.motor.pulses < 3 and time.monotonic() < end:
            time.sleep(.005)
        self.assertGreaterEqual(self.motor.pulses, 3, self.c.error)
        self.c.shutdown()
        job.join(4)
        self.assertEqual(self.c.state, "stopped", self.c.error)
        self.assertIsNone(self.motor.process)
        self.assertFalse(self.motor.enabled.value)
        self.assertIn("abort", json.loads((self.args.data / "trace").read_text()))
        with self.assertRaises(ValueError):
            self.c.start("turntable-session", "sweep", self.req)

    def test_http_stop_background(self):
        srv = ThreadingHTTPServer(("127.0.0.1",0), handler(self.c))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        def post(path, seq, **data):
            req = Request(f"http://127.0.0.1:{srv.server_port}/api/{path}",
                          data=json.dumps(dict(session="1234567890123456", seq=seq, **data)).encode(),
                          headers={"X-HanzScan-Control":"1"})
            with urlopen(req, timeout=5) as res:
                return json.load(res)
        post("sweep", 1, **(self.req | dict(passes=10,hd_speed=100)))
        job = self.c.job
        end = time.monotonic() + 4
        while self.motor.pulses < 3 and time.monotonic() < end:
            time.sleep(.005)
        self.assertGreaterEqual(self.motor.pulses, 3, self.c.error)
        self.assertTrue(post("stop", 2)["gpio"]["ok"])
        counter = self.motor.pulses
        job.join(4)
        self.assertEqual(self.c.state, "stopped", self.c.error)
        trace = json.loads((self.args.data / "trace").read_text())
        self.assertIn("sync", trace)
        self.assertIn("abort", trace)
        self.assertIsNone(self.motor.process)
        self.assertFalse(self.motor.enabled.value)
        self.assertLess(counter, 2000)
        self.assertTrue(post("stop", 3)["gpio"]["ok"])
        self.assertEqual(counter, self.motor.pulses)


if __name__ == "__main__":
    unittest.main()
