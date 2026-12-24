#!/usr/bin/env python3
"""HanzScan V1: local, authenticated Raspberry Pi controller, no automatic motion."""
import argparse
import csv
import hmac
import json
import math
import multiprocessing as mp
import os
import secrets
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from compare_lidars import decode_frame
from motor_test import pulse_rate

HEADER = b"\x55\xaa\x03\x08"
DEFAULT_SERIAL = "/dev/serial0"
LEASE = 5
RGB_PINS = (20, 16, 21)  # R, G, B; physical 38, 36, 40 (bench verified)
WEB = Path(__file__).resolve().parents[1] / "web" / "rpi.html"


class Parser:
    def __init__(self):
        self.buf = bytearray()
        self.rejected = 0

    def feed(self, data):
        self.buf.extend(data)
        while True:
            i = self.buf.find(HEADER)
            if i < 0:
                del self.buf[:-3]
                return
            del self.buf[:i]
            if len(self.buf) < 36:
                return
            frame = decode_frame(self.buf[:36], "s9")
            if frame is None:
                self.rejected += 1
                del self.buf[0]
            else:
                del self.buf[:36]
                yield frame


class Turns:
    """Collect a full turn between successive angular wraps; reject large gaps."""
    def __init__(self):
        self.last = None
        self.start = None
        self.points = []

    def add(self, frame, now):
        result = None
        for p in frame.points:
            a = p[0]
            if self.last is not None:
                gap = (a - self.last) % 360
                if -2 < a-self.last < 0:
                    continue  # tolerate minor overlap from adjacent frames
                if gap > 45:
                    self.start, self.points = None, []
                elif self.last > 300 and a < 60:
                    if self.start is not None and 0 < len(self.points) <= 1024:
                        result = (self.start, now, self.points)
                    self.start, self.points = now, []
            if self.start is not None:
                self.points.append(p)
                if len(self.points) > 1024:
                    self.start, self.points = None, []
            self.last = a
        return result


class Sensors:
    def __init__(self, port, imu):
        self.port, self.imu = port, imu
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.frame_time = 0
        self.frames = 0
        self.rpm = None
        self.turn = None
        self.level = None
        self.level_time = 0
        self.threads = []

    def start(self):
        for target in [self.serial_loop] + ([self.imu_loop] if self.imu else []):
            t = threading.Thread(target=target, daemon=True)
            t.start()
            self.threads.append(t)

    def close(self):
        self.stop.set()
        for t in self.threads:
            t.join(timeout=2)

    def serial_loop(self):
        while not self.stop.is_set():
            try:
                import serial
                parser, turns = Parser(), Turns()
                with serial.Serial(self.port, 115200, timeout=.1) as uart:
                    uart.reset_input_buffer()
                    while not self.stop.is_set():
                        data = uart.read(256)
                        for frame in parser.feed(data):
                            now = time.monotonic()
                            turn = turns.add(frame, now)
                            with self.lock:
                                self.frames += 1
                                self.frame_time, self.rpm = now, frame.rpm
                                if turn:
                                    self.turn = turn
            except Exception:
                with self.lock:
                    self.frame_time, self.turn = 0, None
                self.stop.wait(1)

    def imu_loop(self):
        while not self.stop.is_set():
            bus = None
            try:
                from smbus import SMBus
                bus = SMBus(1)
                addr = next((a for a in (0x68, 0x69) if probe(bus, a)), None)
                if addr is None:
                    raise OSError("MPU-6050 not found")
                bus.write_byte_data(addr, 0x6B, 1)
                bus.write_byte_data(addr, 0x1C, 0)
                bus.write_byte_data(addr, 0x1A, 3)
                for _ in range(10):
                    if self.stop.wait(.05):
                        return
                smoothed = None
                while not self.stop.is_set():
                    b = bus.read_i2c_block_data(addr, 0x3B, 6)
                    v = [int.from_bytes(bytes(b[i:i+2]), "big", signed=True)/16384 for i in (0, 2, 4)]
                    smoothed = v if smoothed is None else [a*.8+b*.2 for a,b in zip(smoothed,v)]
                    level = tilt(smoothed)
                    with self.lock:
                        self.level, self.level_time = level, time.monotonic()
                    self.stop.wait(.05)
            except Exception:
                with self.lock:
                    self.level = None
                self.stop.wait(1)
            finally:
                if bus is not None:
                    bus.close()

    def status(self):
        with self.lock:
            now = time.monotonic()
            return dict(lidar=now-self.frame_time < 1 and self.frame_time > 0,
                        frames=self.frames, rpm=self.rpm,
                        level=self.level if now-self.level_time < 1 else None)

    def capture(self, after, guard):
        deadline = time.monotonic()+4
        while time.monotonic() < deadline:
            guard()
            with self.lock:
                if self.turn and self.turn[0] > after:
                    return self.turn[2]
            time.sleep(.025)
        raise RuntimeError("LiDAR: chybí kompletní 360° otáčka")


def probe(bus, addr):
    try:
        return bus.read_byte_data(addr, 0x75) == 0x68
    except OSError:
        return False


def tilt(v):
    x,y,z = v
    norm = math.sqrt(x*x+y*y+z*z)
    return dict(roll=math.degrees(math.atan2(y,z)), pitch=math.degrees(math.atan2(-x,math.hypot(y,z))),
                stable=.9 <= norm <= 1.1 and z > 0)


def xyz(theta, d, yaw, sign=1, theta_zero=0, pivot=(0,0,0)):
    t, a = math.radians(sign*theta+theta_zero), math.radians(yaw)
    r = d/1000*math.cos(t)+pivot[0]
    return (r*math.cos(a)-pivot[1]*math.sin(a),r*math.sin(a)+pivot[1]*math.cos(a),d/1000*math.sin(t)+pivot[2])


def targets(arc, increment, spr):
    end = round(arc*spr/360)
    if end < 1:
        raise ValueError("Příliš malý úhel")
    return sorted(set([0,end]+[round(i*spr/360) for i in range(increment,math.ceil(arc),increment)]))


def gps_value(g):
    if g is None:
        return None
    if not isinstance(g,dict):
        raise ValueError("GPS")
    lat,lon = float(g["lat"]),float(g["lon"])
    acc = g.get("accuracy")
    acc = None if acc is None else float(acc)
    if not(-90 <= lat <= 90 and -180 <= lon <= 180) or (acc is not None and not 0 <= acc <= 100000):
        raise ValueError("GPS mimo rozsah")
    return dict(lat=lat,lon=lon,accuracy_m=acc,source="phone_or_manual")


class Motor:
    def __init__(self, args):
        from gpiozero import OutputDevice, DigitalInputDevice
        self.en = OutputDevice(25,active_high=False,initial_value=False)
        self.step = OutputDevice(23,initial_value=False)
        self.dir = OutputDevice(24,initial_value=False)
        self.limits = [DigitalInputDevice(i,pull_up=True) for i in (5,6)] if args.limits else []
        self.args = args
        self.pulses = 0

    def safe(self):
        # NC switches closed to ground; active-low input reads True when closed.
        return all(s.value for s in self.limits)

    def move(self, delta, guard):
        if delta == 0:
            return
        self.dir.value = (delta > 0) != self.args.reverse
        time.sleep(.1)  # proven bench script
        count = abs(delta)
        for i in range(count):
            guard()
            delay = 1/(2*pulse_rate(i,count,800,300,3200))
            self.step.on()
            self.pulses += 1
            if getattr(self,"shared_pulses",None) is not None:
                self.shared_pulses.value = self.pulses
            time.sleep(delay)
            self.step.off()
            time.sleep(delay)

    def off(self):
        self.en.off()
        self.step.off()

    def close(self):
        # Release GPIO only after disabling the driver, then set the same
        # safe pin levels used by the proven standalone bench procedure.
        try:
            self.off()
        finally:
            try:
                for d in [self.step,self.dir,*self.limits,self.en]:
                    d.close()
            finally:
                park_motor_pins()


def park_motor_pins(run=subprocess.run):
    """Best-effort graceful-exit protection; external EN pull-up is mandatory."""
    ok = True
    for pin, level in ((25,"dh"),(23,"dl")):
        try:
            run(["pinctrl","set",str(pin),"op",level],check=True,timeout=3,
                stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        except (OSError,subprocess.SubprocessError) as exc:
            print(f"VAROVÁNÍ: nelze zajistit GPIO{pin} po ukončení: {exc}. Odpoj VMOT.",file=sys.stderr,flush=True)
            ok = False
    if ok:
        print("Motor vypnut: EN=HIGH, STEP=LOW (pinctrl).",flush=True)
    return ok


# Motor GPIO ownership stays entirely in a separate process. The UART/I2C,
# HTTP, JSON, filesystem, and controller locks never execute in its pulse loop.
WORKER_LEASE_MS = 1000


def monotonic_ms():
    return int(time.monotonic()*1000) & 0xFFFFFFFF


def motor_worker(args, pipe, flags, motor_class=Motor):
    stop, enabled, limits_ok, fault, beat, pulses = flags
    motor = None
    signal.signal(signal.SIGINT,signal.SIG_IGN)
    def terminate(*_):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM,terminate)

    def off():
        if motor is not None:
            motor.off()
        enabled.value = 0

    def guard():
        if stop.value:
            raise InterruptedError("STOP")
        if ((monotonic_ms()-beat.value)&0xFFFFFFFF) > WORKER_LEASE_MS:
            raise InterruptedError("Watchdog motoru: ztráta spojení")
        if not motor.safe():
            limits_ok.value = 0
            raise RuntimeError("Koncový spínač otevřen")

    try:
        motor = motor_class(args)
        motor.shared_pulses = pulses
        limits_ok.value = int(motor.safe())
        off()
        pipe.send(("ok",None))
        while True:
            limits_ok.value = int(motor.safe())
            if enabled.value:
                try:
                    guard()
                except Exception:
                    fault.value = int(not stop.value)
                    off()
            if not pipe.poll(.01):
                continue
            command, value = pipe.recv()
            if command == "close":
                off()
                pipe.send(("ok",None))
                break
            try:
                if command == "enable":
                    guard()
                    motor.pulses = 0
                    pulses.value = 0
                    motor.en.on()
                    enabled.value = 1
                elif command == "move":
                    guard()
                    if not enabled.value:
                        raise RuntimeError("Motor není aktivní")
                    motor.move(value,guard)
                else:
                    raise ValueError("Neznámý příkaz motoru")
                pipe.send(("ok",None))
            except Exception as exc:
                fault.value = int(not stop.value)
                off()
                pipe.send(("error",str(exc)))
    except (EOFError,BrokenPipeError):
        pass
    except Exception as exc:
        try:
            pipe.send(("error",str(exc)))
        except (BrokenPipeError,EOFError,OSError):
            pass
    finally:
        try:
            if motor is not None:
                motor.close()
        finally:
            enabled.value = 0
            fault.value = 1
            pipe.close()


class MotorProcess:
    """Controller-compatible proxy, with lock-free shared stop/lease signals."""
    def __init__(self,args,motor_class=Motor):
        ctx = mp.get_context("spawn")
        self.stop_flag,self.enabled,self.limits_ok,self.fault = (
            ctx.RawValue("B",v) for v in (1,0,0,0))
        self.beat = ctx.RawValue("I",monotonic_ms())
        self.counter = ctx.RawValue("I",0)
        self.pipe,child = ctx.Pipe()
        self.process = ctx.Process(target=motor_worker,args=(args,child,
            (self.stop_flag,self.enabled,self.limits_ok,self.fault,self.beat,self.counter),motor_class),
            name="hanzscan-stepper",daemon=True)
        self.expected_enabled = False
        self.en = self  # same interface as original Controller
        self.ipc_lock = threading.Lock()
        self.process.start()
        child.close()
        try:
            if not self.pipe.poll(8):
                raise RuntimeError("Motorový proces nenastartoval")
            status,msg = self.pipe.recv()
            if status != "ok":
                raise RuntimeError(msg)
        except BaseException:
            self.stop_flag.value = 1
            if self.process.is_alive():
                self.process.terminate()
            self.process.join(3)
            self.pipe.close()
            park_motor_pins()
            raise

    @property
    def pulses(self):
        return self.counter.value

    @pulses.setter
    def pulses(self,value):
        self.counter.value = value

    def safe(self):
        self.beat.value = monotonic_ms()
        return (self.process.is_alive() and bool(self.limits_ok.value)
                and not (self.expected_enabled and self.fault.value))

    def _rpc(self,command,value=None,guard=None,timeout=4):
        with self.ipc_lock:
            if not self.process.is_alive():
                raise RuntimeError("Motorový proces neběží")
            self.pipe.send((command,value))
            end = time.monotonic()+timeout
            cancelled = None
            while not self.pipe.poll(.01):
                if guard is not None and cancelled is None:
                    try:
                        guard()
                    except Exception as exc:
                        cancelled = exc
                        self.stop_flag.value = 1
                        end = min(end,time.monotonic()+1)
                if time.monotonic()>end or not self.process.is_alive():
                    self.stop_flag.value = 1
                    raise RuntimeError("Motorový proces neodpovídá; odpoj VMOT")
            status,msg = self.pipe.recv()
            if cancelled is not None:
                raise cancelled
            if status != "ok":
                if self.stop_flag.value:
                    raise InterruptedError("STOP")
                raise RuntimeError(msg)

    def on(self):
        self.fault.value = 0
        self.beat.value = monotonic_ms()
        self.stop_flag.value = 0
        self.expected_enabled = True
        try:
            self._rpc("enable")
        except BaseException:
            self.off()
            raise

    def move(self,delta,guard):
        if delta:
            self.beat.value = monotonic_ms()
            self._rpc("move",delta,guard,timeout=abs(delta)/300+5)

    def off(self):
        self.stop_flag.value = 1
        self.expected_enabled = False
        until = time.monotonic()+.5
        while self.enabled.value and time.monotonic()<until:
            time.sleep(.005)
        if self.enabled.value:
            raise RuntimeError("Motor nepotvrdil vypnutí; odpoj VMOT")

    def close(self):
        try:
            self.off()
            if self.process.is_alive():
                self._rpc("close")
        finally:
            self.process.join(4)
            if self.process.is_alive():
                self.process.terminate()
                self.process.join(4)
                if self.process.is_alive():
                    self.process.kill()
                    self.process.join(2)
                if self.process.is_alive():
                    raise RuntimeError("Motorový proces nelze ukončit; odpoj VMOT")
                park_motor_pins()
            self.pipe.close()


class ScanFile:
    def __init__(self, root, meta):
        self.path = root / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+secrets.token_hex(4))
        self.path.mkdir(parents=True)
        self.meta = dict(meta,id=self.path.name,status="partial",slices=0,points=0)
        self.csv = self.path/"points.csv"
        self.csv.write_text("x_m,y_m,z_m,quality_raw,yaw_deg,theta_deg,distance_mm\n")
        self.save()

    def save(self):
        tmp = self.path/"metadata.tmp"
        tmp.write_text(json.dumps(self.meta,ensure_ascii=False,indent=2,allow_nan=False))
        tmp.replace(self.path/"metadata.json")

    def append(self, points, yaw, sign, zero, pivot):
        rows = [(*xyz(t,d,yaw,sign,zero,pivot),q,yaw,t,d) for t,d,q in points if d is not None]
        with self.csv.open("a",newline="") as f:
            csv.writer(f).writerows(rows)
            f.flush()
            os.fsync(f.fileno())
        self.meta["slices"] += 1
        self.meta["points"] += len(rows)
        self.save()
        return [r[:4] for r in rows]

    def finish(self, status, error):
        self.meta.update(status=status,error=error)
        self.save()
        with self.csv.open() as src, (self.path/"scan.ply.tmp").open("w") as out:
            rows = list(csv.reader(src))[1:]
            out.write(f"ply\nformat ascii 1.0\nelement vertex {len(rows)}\nproperty float x\nproperty float y\nproperty float z\nproperty uchar quality\nend_header\n")
            for r in rows:
                out.write(" ".join(r[:4])+"\n")
        (self.path/"scan.ply.tmp").replace(self.path/"scan.ply")


class Controller:
    def __init__(self,args,sensors,motor):
        self.args,self.sensors,self.motor = args,sensors,motor
        self.lock = threading.RLock()
        self.cancel = threading.Event()
        self.job = None
        self.closing = False
        self.owner = self.zero_owner = None
        self.zero_until = self.last_phone = self.owner_time = 0
        self.state,self.error,self.angle = "idle",None,None
        self.cloud,self.scan = [],None
        self.operation = None
        self.requested_pulses = 0
        self.last_command = {}

    def heartbeat(self,session):
        with self.lock:
            self.last_phone = time.monotonic()
            if session == self.owner:
                self.owner_time = self.last_phone
            return self.status(session)

    def status(self,session=None):
        with self.lock:
            scan = self.scan
            if self.state == "ready" and time.monotonic() > self.zero_until:
                self.state,self.zero_owner,self.angle = "idle",None,None
            return dict(**self.sensors.status(),state=self.state,error=self.error,angle=self.angle,
                        motion=self.motor is not None,max_angle=self.args.max_angle,
                        bench=bool(self.motor and getattr(self.args,'bench_test',False)),
                        operation=self.operation,pulses=getattr(self.motor,'pulses',0),requested_pulses=self.requested_pulses,
                        zeroed=bool(session and session == self.zero_owner and self.state == "ready"),
                        points=scan.meta["points"] if scan else 0,slices=scan.meta["slices"] if scan else 0,
                        scan=scan.meta["id"] if scan else None,export=bool(scan and (scan.path/"scan.ply").exists()),
                        phone=time.monotonic()-self.last_phone < LEASE and self.last_phone > 0)

    def zero(self,session,confirmed):
        with self.lock:
            if self.closing or self.job or not self.motor or not confirmed or not self.motor.safe():
                raise ValueError("Nulování není povoleno")
            self.zero_owner,self.zero_until = session,time.monotonic()+120
            self.state,self.error,self.angle = "ready",None,0

    def start(self,session,kind,data):
        if kind == "jog":
            if not getattr(self.args,"bench_test",False):
                raise ValueError("90° test vyžaduje --bench-test")
            if data.get("confirmed") is not True:
                raise ValueError("Potvrď volnou dráhu motoru pro 90° test")
            count = round(self.args.steps_per_rev/4)
            mode = data.get("direction")
            if mode not in ("left","right","roundtrip"):
                raise ValueError("Neznámý směr testu")
            positions = {"left":[-count],"right":[count],"roundtrip":[count,0]}[mode]
            gps = None
        else:
            arc = float(data["arc"])
            if not math.isfinite(arc) or not 0 < arc <= self.args.max_angle:
                raise ValueError(f"Úhel musí být v rozsahu 0–{self.args.max_angle:g}°")
            inc = int(data.get("increment",2))
            if inc not in (1,2,5,10):
                raise ValueError("Krok musí být 1/2/5/10°")
            gps = gps_value(data.get("gps"))
            positions = targets(arc,inc,self.args.steps_per_rev)
            if kind == "test":
                positions = [positions[-1],0]
        with self.lock:
            self.check_sequence(session,data.get("seq"))
            if self.closing or self.job or not self.motor:
                raise ValueError("Pohyb není povolen nebo již probíhá")
            # Atomic confirmation with START eliminates the old UI arming race.
            # Legacy /api/zero remains available for existing clients.
            legacy_zero = session == self.zero_owner and time.monotonic() <= self.zero_until
            if kind != "jog" and data.get("confirmed") is not True and not legacy_zero:
                raise ValueError("Potvrď mechanickou nulu a volnou dráhu")
            if not self.motor.safe():
                raise ValueError("Koncový spínač otevřen")
            if kind == "scan" and not self.sensors.status()["lidar"]:
                raise ValueError("LiDAR neposílá platné rámce")
            self.cancel.clear()
            self.owner,self.owner_time,self.zero_owner = session,time.monotonic(),None
            self.state,self.error,self.angle = "running",None,0
            self.operation = kind
            self.motor.pulses = 0
            self.requested_pulses = sum(abs(y-x) for x,y in zip([0]+positions,positions))
            self.job = threading.Thread(target=self.run,args=(kind,positions,gps),daemon=True)
            self.job.start()

    def guard(self):
        if self.cancel.is_set():
            raise InterruptedError("STOP")
        with self.lock:
            if time.monotonic()-self.owner_time > LEASE:
                raise InterruptedError("Ztráta spojení s telefonem")
        if not self.motor.safe():
            raise RuntimeError("Motorový proces nebo koncový spínač není připraven")

    def run(self,kind,positions,gps):
        status,error,position = "complete",None,0
        scan = None
        try:
            self.guard()
            if kind == "scan":
                scan = ScanFile(self.args.data,dict(gps=gps,level=self.sensors.status()["level"],
                    steps_per_rev=self.args.steps_per_rev,theta_sign=self.args.theta_sign,
                    theta_zero=self.args.theta_zero,pivot_m=self.args.pivot,geometry="vertical_plane_manual_calibration"))
                with self.lock:
                    self.scan,self.cloud = scan,[]
            # STOP and activation share the same lock: a cancelled job
            # cannot re-enable the driver after STOP returns.
            with self.lock:
                self.guard()
                self.motor.en.on()
            for target in positions:
                self.guard()
                self.motor.move(target-position,self.guard)
                position = target
                yaw = position*360/self.args.steps_per_rev
                with self.lock:
                    self.angle = yaw
                if scan:
                    until = time.monotonic()+.35
                    while time.monotonic()<until:
                        self.guard()
                        time.sleep(.025)
                    points = self.sensors.capture(time.monotonic(),self.guard)
                    rows = scan.append(points,yaw,self.args.theta_sign,self.args.theta_zero,self.args.pivot)
                    with self.lock:
                        self.cloud.extend(rows)
                        if len(self.cloud)>80000:
                            self.cloud=self.cloud[::2]
                else:
                    until = time.monotonic()+.5  # same pause as the proven bench script
                    while time.monotonic()<until:
                        self.guard()
                        time.sleep(.025)
            self.guard()
        except InterruptedError as exc:
            status,error = "stopped",str(exc)
        except Exception as exc:
            status,error = "error",str(exc)
        finally:
            try:
                self.motor.off()
            except Exception as exc:
                status,error = "error","Motor OFF: "+str(exc)
            if scan:
                try:
                    scan.finish(status,error)
                except Exception as exc:
                    status,error = "error",str(exc)
            with self.lock:
                self.state,self.error,self.angle = status,error,None
                self.owner,self.job = None,None

    def check_sequence(self,session,seq):
        # Called with the controller lock. A delayed START cannot overtake a
        # later STOP from the same browser. Legacy requests omit sequence.
        if seq is None:
            return
        if not isinstance(seq,int) or isinstance(seq,bool) or seq < 1:
            raise ValueError("Neplatné pořadí příkazu")
        if seq <= self.last_command.get(session,0):
            raise ValueError("Příkaz je zastaralý")
        self.last_command[session] = seq
        if len(self.last_command)>128:
            for k in list(self.last_command):
                if k not in (session,self.owner):
                    self.last_command.pop(k)
                    break

    def stop(self,session=None,seq=None):
        with self.lock:
            self.check_sequence(session,seq)
            self.zero_owner = None
            self.cancel.set()
            # Driver remains under GPIO ownership; disable current immediately,
            # even if the worker is waiting on capture or file IO.
            failure = None
            if self.motor:
                try:
                    self.motor.off()
                except Exception as exc:
                    failure = "Motor OFF: " + str(exc) + "; odpoj VMOT"
            if failure:
                self.state,self.error = "error",failure
            elif self.job:
                self.state = "stopping"
            else:
                self.state,self.angle = "idle",None

    def shutdown(self):
        with self.lock:
            self.closing = True
            self.stop()


class RGB:
    def __init__(self,ctrl,anode):
        from gpiozero import OutputDevice
        self.ctrl=ctrl
        self.devices=[OutputDevice(p,active_high=not anode,initial_value=False) for p in RGB_PINS]
        self.stop=threading.Event()
        self.thread=threading.Thread(target=self.loop,daemon=True)
        self.thread.start()

    def loop(self):
        while not self.stop.wait(.05):
            s=self.ctrl.status()
            phase=time.monotonic()%1
            color=rgb_state(s,phase)
            for d,v in zip(self.devices,color):
                d.value=v

    def close(self):
        self.stop.set()
        self.thread.join()
        for d in self.devices:
            d.off()
            d.close()


def rgb_state(s,phase):
    if s["state"] in ("error","stopped","stopping"):
        return (1,0,0) if phase<.7 else (0,0,0)
    if s["state"]=="running":
        return (0,0,1) if phase%0.25<.125 else (0,0,0)
    if not s["phone"]:
        return (1,1,0) if phase<.35 else (0,0,0)
    if not s["lidar"]:
        return (1,1,0)
    if s["state"]=="complete":
        return (0,1,1)
    return (0,1,0)


def handler(ctrl,key):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(3)

        def log_message(self,*args):
            pass

        def send(self,data,status=200,typ="application/json",filename=None):
            content=data if isinstance(data,bytes) else json.dumps(data,allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type",typ)
            self.send_header("Content-Length",str(len(content)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            if filename:
                self.send_header("Content-Disposition",f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(content)

        def auth(self):
            if not hmac.compare_digest(self.headers.get("X-HanzScan-Key","").encode(),key.encode()):
                self.send({"error":"Neplatný klíč"},403)
                return False
            return True

        def do_GET(self):
            if self.path=="/":
                self.send(WEB.read_bytes(),typ="text/html; charset=utf-8")
                return
            if not self.auth():
                return
            if self.path=="/api/status":
                self.send(ctrl.status())
            elif self.path=="/api/cloud":
                with ctrl.lock:
                    sample=ctrl.cloud[::max(1,math.ceil(len(ctrl.cloud)/6000))]
                self.send(sample)
            elif self.path in ("/api/ply","/api/metadata"):
                with ctrl.lock:
                    scan=ctrl.scan
                name="scan.ply" if self.path.endswith("ply") else "metadata.json"
                file=scan.path/name if scan else None
                if not file or not file.exists():
                    self.send({"error":"Soubor není hotový"},404)
                    return
                self.send(file.read_bytes(),typ="application/octet-stream",filename=scan.path.name+"-"+name)
            else:
                self.send({"error":"Nenalezeno"},404)

        def do_POST(self):
            if not self.auth():
                return
            try:
                count=int(self.headers.get("Content-Length","0"))
                if not 0<count<=4096:
                    raise ValueError("Délka požadavku")
                self.connection.settimeout(3)
                data=json.loads(self.rfile.read(count))
                session=data["session"]
                if not isinstance(session,str) or not 16<=len(session)<=128:
                    raise ValueError("Session")
                if self.path=="/api/heartbeat":
                    self.send(ctrl.heartbeat(session))
                    return
                if self.path=="/api/zero":
                    ctrl.zero(session,data.get("confirmed") is True)
                elif self.path in ("/api/test","/api/scan","/api/jog"):
                    ctrl.start(session,self.path.split("/")[-1],data)
                elif self.path=="/api/stop":
                    ctrl.stop(session,data.get("seq"))
                else:
                    self.send({"error":"Nenalezeno"},404)
                    return
                self.send(ctrl.status(session))
            except (ValueError,TypeError,KeyError,OverflowError,OSError) as exc:
                self.send({"error":str(exc)},400)
    return Handler


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--host",default="127.0.0.1")
    p.add_argument("--port",type=int,default=8768)
    p.add_argument("--serial",default=DEFAULT_SERIAL,help="UART GPIO (default) or USB adapter /dev/ttyUSB0")
    p.add_argument("--data",type=Path,default=Path.home()/"hanzscan-data")
    p.add_argument("--key-file",type=Path,required=True)
    p.add_argument("--allow-motion",action="store_true")
    p.add_argument("--bench-test",action="store_true",help="Enable explicit 90-degree motor bench jogs; clear mechanical travel required")
    p.add_argument("--max-angle",type=float,default=10)
    p.add_argument("--limits",action="store_true")
    p.add_argument("--verified-travel",action="store_true",help="Manual confirmation: mechanical travel, cable clearance and physical VMOT cutoff verified, no homing")
    p.add_argument("--reverse",action="store_true")
    p.add_argument("--steps-per-rev",type=int,default=3200)
    p.add_argument("--theta-sign",type=int,choices=(-1,1),default=1)
    p.add_argument("--theta-zero",type=float,default=0)
    p.add_argument("--pivot",type=float,nargs=3,default=(0,0,0),metavar=("RADIAL","TANGENTIAL","VERTICAL"),help="LiDAR pivot offsets in metres")
    p.add_argument("--imu",action="store_true")
    p.add_argument("--rgb",action="store_true")
    p.add_argument("--common-anode",action="store_true")
    a=p.parse_args()
    if a.bench_test and not a.allow_motion:
        p.error("--bench-test requires --allow-motion")
    if not 0<a.max_angle<=180 or (a.max_angle>10 and not (a.limits or a.verified_travel)) or not 200<=a.steps_per_rev<=100000 or not math.isfinite(a.theta_zero) or not all(math.isfinite(x) and abs(x)<=2 for x in a.pivot):
        p.error("Rozsah >10° vyžaduje --limits nebo --verified-travel; max 180°")
    key=a.key_file.read_text().strip()
    if len(key)<16:
        p.error("Klíč nejméně 16 znaků")
    a.data.mkdir(parents=True,exist_ok=True)
    sensors=Sensors(a.serial,a.imu)
    motor=MotorProcess(a) if a.allow_motion else None
    ctrl=Controller(a,sensors,motor)
    rgb=None
    server=None
    def interrupt(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,interrupt)
    try:
        rgb=RGB(ctrl,a.common_anode) if a.rgb else None
        sensors.start()
        server=ThreadingHTTPServer((a.host,a.port),handler(ctrl,key))
        print(f"HanzScan: http://{a.host}:{a.port}/",flush=True)
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        ctrl.shutdown()
        job=ctrl.job
        if job:
            job.join()
        try:
            if motor:
                motor.close()
        finally:
            if rgb:
                rgb.close()
            sensors.close()
            if server:
                server.server_close()


if __name__=="__main__":
    main()
