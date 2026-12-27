#!/usr/bin/env python3
"""HanzScan V2: trusted-LAN Raspberry Pi controller, no automatic motion."""
import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from scan_archive import archive_get
from scan_processing import estimate_csv,rotated_rows,write_color
import copy
import csv
import json
import math
import multiprocessing as mp
import queue
import os
import re
import secrets
import signal
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from compare_lidars import decode_frame
from motor_test import pulse_rate
from outdoor import supported_rows
from turntable import durations, hd_durations, hd_rate, hd_start, hd_width, require_space, HallIndex

HEADER = b"\x55\xaa\x03\x08"
DEFAULT_SERIAL = "/dev/serial0"
LEASE = 5
MAX_PASSES = 100
DEFAULT_PROFILE = (100,350,800)
HD_PATTERN = (50,53,47,51,49,52)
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
    def __init__(self, port, imu, data=None):
        self.reference_file=Path(data)/"imu-zero.json" if data else None
        self.reference=None
        self.gravity=deque(maxlen=16)
        if self.reference_file and self.reference_file.exists():
            ref=json.loads(self.reference_file.read_text())
            if len(ref)!=2 or not all(math.isfinite(x) for x in ref):
                raise ValueError("Chybná kalibrace MPU")
            self.reference=ref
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
        self.stream = None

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
                        # Read available bytes, not a blocking 256-byte batch.
                        data = uart.read(min(256,max(1,uart.in_waiting)))
                        frames = list(parser.feed(data))
                        now = time.monotonic()
                        for i,frame in enumerate(frames):
                            received = now-(len(frames)-1-i)*36*10/115200
                            turn = turns.add(frame,received)
                            with self.lock:
                                self.frames += 1
                                self.frame_time, self.rpm = received,frame.rpm
                                if turn:
                                    self.turn = turn
                                stream = self.stream
                            if stream is not None:
                                stream.add(received,frame)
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
                    stamp = time.monotonic()
                    smoothed = v if smoothed is None else [a*.8+b*.2 for a,b in zip(smoothed,v)]
                    with self.lock:
                        self.gravity.append(v)
                        self.level,self.level_time=self.read_level(smoothed),stamp
                        if self.stream is not None:
                            # Preserve phase. Only the live bubble uses the slow EMA.
                            self.stream.add_tilt(stamp,self.read_level(v))
                    self.stop.wait(.05)
            except Exception:
                with self.lock:
                    self.level = None
                    self.gravity.clear()
                self.stop.wait(1)
            finally:
                if bus is not None:
                    bus.close()

    def read_level(self,v):
        raw=tilt(v)
        if self.reference is None:
            return dict(raw,calibrated=False)
        r,p=map(math.radians,self.reference)
        x,y,z=v
        y,z=y*math.cos(r)-z*math.sin(r),y*math.sin(r)+z*math.cos(r)
        x,z=x*math.cos(p)+z*math.sin(p),-x*math.sin(p)+z*math.cos(p)
        return dict(tilt((x,y,z)),calibrated=True,raw=raw,reference=self.reference)

    def set_level(self,reset):
        with self.lock:
            if not self.reference_file:
                raise ValueError("Chybí úložiště kalibrace")
            if reset:
                self.reference_file.unlink(missing_ok=True)
                self.reference=None
            else:
                if len(self.gravity)<16 or time.monotonic()-self.level_time>.3:
                    raise ValueError("MPU není připravené. Nech skener sekundu v klidu.")
                avg=[sum(col)/len(self.gravity) for col in zip(*self.gravity)]
                if not .90<math.hypot(*avg)<1.1 or max(math.dist(v,avg) for v in self.gravity)>.035:
                    raise ValueError("MPU není v klidu. Vyrovnej základnu a počkej sekundu.")
                raw=tilt(avg)
                ref=[raw["roll"],raw["pitch"]]
                tmp=self.reference_file.with_suffix(".tmp")
                tmp.write_text(json.dumps(ref))
                tmp.replace(self.reference_file)
                self.reference=ref
            if self.gravity:
                self.level=self.read_level([sum(col)/len(self.gravity) for col in zip(*self.gravity)])

    def status(self):
        with self.lock:
            now = time.monotonic()
            return dict(lidar=now-self.frame_time < 1 and self.frame_time > 0,
                        frames=self.frames, rpm=self.rpm,
                        level=self.level if now-self.level_time < 1 else None)

    def open_stream(self):
        with self.lock:
            if self.stream is not None:
                raise RuntimeError("LiDAR stream již běží")
            self.stream=LiveFrames()
            return self.stream

    def close_stream(self,stream):
        with self.lock:
            if self.stream is stream:
                self.stream=None


    def capture(self, after, guard):
        deadline = time.monotonic()+4
        while time.monotonic() < deadline:
            guard()
            with self.lock:
                if self.turn and self.turn[0] > after:
                    return self.turn[2]
            time.sleep(.025)
        raise RuntimeError("LiDAR: chybí kompletní 360° otáčka")


class LiveFrames:
    def __init__(self):
        self.queue=queue.Queue(maxsize=2048)
        self.dropped=0
        self.tilts=deque(maxlen=128)

    def add_tilt(self,stamp,level):
        if level["stable"]:
            self.tilts.append((stamp,level["roll"],level["pitch"]))

    def add(self,received,frame):
        try:
            self.queue.put_nowait((received,frame))
        except queue.Full:
            self.dropped+=1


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


def motor_profile(args):
    return (getattr(args,"motor_min_speed",DEFAULT_PROFILE[0]),getattr(args,"motor_max_speed",DEFAULT_PROFILE[1]),
            getattr(args,"motor_ramp",DEFAULT_PROFILE[2]))


def job_settings(args, data):
    """Snapshot settings per movement, never mutate defaults or an active job."""
    cfg = copy.copy(args)
    lo, hi, ramp = motor_profile(args)
    cfg.motor_min_speed = float(data.get("min_pps",lo))
    cfg.motor_max_speed = float(data.get("max_pps",hi))
    ramp = float(data.get("ramp",ramp))
    if not (1 <= cfg.motor_min_speed <= cfg.motor_max_speed <= 3200 and
            1 <= ramp <= 100000 and ramp.is_integer()):
        raise ValueError("Zadej 1 ≤ minimum ≤ maximum ≤ 3200 STEP/s a celou rampu 1–100000.")
    cfg.motor_ramp = int(ramp)
    return cfg


def sweep_plan(cfg,data,passes,steps):
    """Snapshot the entire plan before enabling GPIO. No IPC at turnarounds."""
    cfg.background=data.get("background") is True
    cfg.registration_only=data.get("registration_only",False)
    if type(cfg.registration_only) is not bool or (cfg.registration_only and not getattr(cfg,"one_way",False)):
        raise ValueError("Spojovací sken vyžaduje režim točny 360°")
    cfg.pass_speeds=()
    if data.get("high_density") is True:
        base=float(data.get("hd_speed",50))
        speeds=tuple(round(base*n/50,3) for n in HD_PATTERN)
        if not 2<=base<=3018 or not all(1<=n<=3200 for n in speeds):
            raise ValueError("Rychlost High Density musí být v rozsahu 2 až 3018 STEP/s")
        cfg.pass_speeds=tuple(speeds[i%len(speeds)] for i in range(passes))
        ramp=motor_profile(cfg)[2]
        cfg.requested_ramp=ramp
        cfg.motor_min_speed=hd_start(base)
        cfg.motor_max_speed=base
        if getattr(cfg,"one_way",False):
            cfg.motor_ramp=hd_width(steps,ramp)
            cfg.pass_seconds=hd_durations(steps,cfg.pass_speeds,cfg.motor_ramp)
        else:
            # Reverse only after slowing down. Leave room to reach each target.
            cfg.motor_ramp=min(ramp,max(1,(steps-1)//2))
            times={v:durations(steps,1,hd_start(v),v,cfg.motor_ramp)[0]
                   for v in set(cfg.pass_speeds)}
            cfg.pass_seconds=tuple(times[v] for v in cfg.pass_speeds)
    else:
        lo,hi,ramp=motor_profile(cfg)
        if getattr(cfg,"one_way",False):
            cfg.pass_seconds=durations(steps,passes,lo,hi,ramp)
        else:
            seconds=steps/lo if lo==hi else sum(1/pulse_rate(i,steps,ramp,lo,hi) for i in range(steps))
            cfg.pass_seconds=(seconds,)*passes
    cfg.pass_steps=steps
    cfg.start_mode=data.get("start_mode","standard")
    cfg.start_cap=None
    cfg.turn_rates=cfg.pass_speeds
    if cfg.start_mode!="standard":
        modes={"gentle":(30.,1200),"extra":(15.,1500)}
        if not isinstance(cfg.start_mode,str) or cfg.start_mode not in modes or not getattr(cfg,"one_way",False):
            raise ValueError("Neplatný rozjezd točny")
        cap,width=modes[cfg.start_mode]
        # Share the HD clock for constant-rate profiles without changing HD metadata.
        cfg.turn_rates=cfg.pass_speeds or (cfg.motor_max_speed,)*passes
        cfg.start_cap=max(1.,min(cap,cfg.motor_min_speed*cap/50))
        cfg.motor_min_speed=min(cfg.start_cap,hd_start(cfg.turn_rates[0]))
        cfg.requested_ramp=width
        cfg.motor_ramp=hd_width(steps,width)
        cfg.pass_seconds=hd_durations(steps,cfg.turn_rates,cfg.motor_ramp,cfg.start_cap)


def sweep_status(cfg,pulses):
    durations=getattr(cfg,"pass_seconds",())
    if not durations:
        return {}
    leg,offset=divmod(pulses,cfg.pass_steps)
    remaining=sum(durations[leg:])
    if leg<len(durations):
        remaining-=durations[leg]*offset/cfg.pass_steps
    speed=None
    rates=getattr(cfg,"turn_rates",cfg.pass_speeds)
    if rates and leg<len(rates):
        target=rates[leg]
        speed=(hd_rate(pulses,cfg.pass_steps,rates,cfg.motor_ramp,getattr(cfg,"start_cap",None))
               if getattr(cfg,"one_way",False) else
               pulse_rate(offset,cfg.pass_steps,cfg.motor_ramp,hd_start(target),target))
        speed=round(speed,2)
    return dict(high_density=bool(cfg.pass_speeds),background=cfg.background,
                registration_only=getattr(cfg,"registration_only",False),
                filter_mode=getattr(cfg,"filter_mode","voxel"),mirror_y=getattr(cfg,"mirror_y",False),flip_z=getattr(cfg,"flip_z",True),
                voxel_mm=getattr(cfg,"voxel_mm",10),
                base_speed=cfg.pass_speeds[0] if cfg.pass_speeds else None,
                arc=getattr(cfg,"arc",None),one_way=getattr(cfg,"one_way",False),
                direction=getattr(cfg,"direction",None),passes=len(durations),
                speed=speed,start_mode=getattr(cfg,"start_mode","standard"),ramp=getattr(cfg,"requested_ramp",None),
                remaining_s=math.ceil(max(0,remaining)),total_s=round(sum(durations)))


def motion_timeout(delta,args):
    speeds=getattr(args,"pass_speeds",())
    if speeds and getattr(args,"pass_seconds",()):
        return 1.25*sum(args.pass_seconds)+5
    return 1.25*abs(delta)/(min(speeds) if speeds else motor_profile(args)[0])+5


class TiltProfile:
    """One writer, bounded sector averages. Readers copy immutable pairs."""
    BINS=72

    def __init__(self,spr,turns):
        self.spr=spr
        self.rows=[[None]*self.BINS for _ in range(turns)]
        self.key=None
        self.samples=0
        self.steps=0

    def consume(self,stream,history,end_time=None):
        # Wait for the next observed STEP before assigning an MPU timestamp.
        # This also handles delayed pigpiod callbacks without waiting on I/O.
        if not history.count.value:
            return
        last=history.time[(history.count.value-1)%history.SIZE]
        while stream.tilts:
            stamp,roll,pitch=stream.tilts[0]
            ahead=(round(stamp*1e6)-last)&history.MASK
            if end_time is None and 0<ahead<0x80000000:
                break
            stream.tilts.popleft()
            if end_time is not None and stamp>end_time:
                continue
            item=history.sample(stamp)
            if item is None or item[1]==0:
                continue
            pos,seq=item
            # A left turn ends at sector 0. A right turn starts there.
            turn=(seq-int(pos>0))//self.spr
            if turn>=len(self.rows) or seq>=len(self.rows)*self.spr:
                continue
            # Motor convention is positive left. The dial is clockwise.
            sector=(-pos%self.spr)*self.BINS//self.spr
            if self.key!=(turn,sector):
                self.key=(turn,sector)
                self.total_r=self.total_p=self.n=0
            self.n+=1
            self.total_r+=roll
            self.total_p+=pitch
            self.rows[turn][sector]=(round(self.total_r/self.n,2),round(self.total_p/self.n,2))
            self.samples+=1
        self.steps=history.current.value

    def view(self):
        pos=self.steps
        i=min(max(0,abs(pos)-int(pos>0))//self.spr,len(self.rows)-1)
        return dict(clockwise_deg=round((-pos%self.spr)*360/self.spr,2)%360,turn=i+1,
                    current=self.rows[i].copy(),previous=self.rows[i-1].copy() if i else None)

    def export(self):
        view=self.view()
        return dict(bin_deg=360//self.BINS,origin="scan start",positive="clockwise",
                    axes=["roll_deg","pitch_deg"],samples=self.samples,
                    position="STEP estimate",turns=self.rows[:view["turn"]])


class StepHistory:
    """Shared ring of commanded STEP positions and monotonic microsecond times."""
    SIZE=4096
    MASK=0xFFFFFFFF

    def __init__(self,ctx):
        self.scale=ctx.RawArray("I",[1000,1000])
        self.time=ctx.RawArray("I",self.SIZE)
        self.pos=ctx.RawArray("i",self.SIZE)
        self.count=ctx.RawValue("I",0)
        self.current=ctx.RawValue("i",0)
        self.intervals=ctx.RawValue("I",0)
        self.shortest=ctx.RawValue("I",0)
        self.longest=ctx.RawValue("I",0)
        self.worst=ctx.RawValue("I",0)

    def reset(self):
        self.scale[:]=[1000,1000]
        self.count.value=0
        self.current.value=0
        self.intervals.value=self.shortest.value=self.longest.value=self.worst.value=0

    def observe(self,dt_ns,period_ns):
        us=round(dt_ns/1000)
        if not self.intervals.value or us<self.shortest.value:
            self.shortest.value=us
        self.longest.value=max(self.longest.value,us)
        self.worst.value=max(self.worst.value,round(abs(dt_ns-period_ns)/1000))
        self.intervals.value+=1

    def timing(self):
        return dict(n=self.intervals.value,min_ms=self.shortest.value/1000,
                    max_ms=self.longest.value/1000,max_error_ms=self.worst.value/1000)

    def record(self,position,when=None):
        seq=self.count.value
        idx=seq%self.SIZE
        self.time[idx]=(time.monotonic_ns()//1000 if when is None else round(when*1000))&self.MASK
        self.pos[idx]=position
        self.current.value=position
        self.count.value=seq+1

    def at(self,when):
        item=self.sample(when)
        return item[0] if item else None

    def sample(self,when):
        target=round(when*1_000_000)&self.MASK
        end=self.count.value
        # Fast path for live frames. A late batch must not scan thousands of
        # GPIO timestamps per point. Compare modulo 2^32, as in the live path.
        first=max(0,end-self.SIZE)
        lo,hi=first,end
        for seq in range(end-1,max(first-1,end-5),-1):
            if ((target-self.time[seq%self.SIZE])&self.MASK)<0x80000000:
                lo=seq+1
                break
            hi=seq
        else:
            while lo<hi:
                mid=(lo+hi)//2
                if ((target-self.time[mid%self.SIZE])&self.MASK)<0x80000000:
                    lo=mid+1
                else:
                    hi=mid
        if lo==first:return None
        seq=lo-1
        position=self.pos[seq%self.SIZE]
        if self.count.value-seq<=self.SIZE:
            return position,seq
        return None


class FrameClock:
    """Track scan phase in UART order. Never rewind estimated sample time."""
    def __init__(self,pass_steps,skip_idle=False):
        self.steps=pass_steps
        self.skip_idle=skip_idle
        self.pre_motion=0
        self.last=None
        self.angle=None
        self.corrections=0

    def interval(self,frame,end,duration):
        start=end-duration
        if self.last is not None:
            gap=(frame.start-self.angle)%360
            if frame.rpm>0 and gap<45:
                predicted=self.last+gap/(6*frame.rpm)
                # Reduce USB delivery jitter. Re-lock on longer discontinuities.
                if abs(predicted-start)<.020:
                    start=min(start,predicted+.08*(start-predicted))
            if start<self.last:
                self.corrections+=1
                start=self.last
        self.angle=frame.end
        self.last=max(start,min(end,start+duration))
        return start,self.last


def timed_rows(received,frame,history,spr,sign,zero,pivot,clock=None):
    """Approximate acquisition time using UART serialization and LiDAR RPM."""
    span=(frame.end-frame.start)%360
    duration=span/(frame.rpm*6) if frame.rpm>0 else 0
    end=received-36*10/115200
    start,end=clock.interval(frame,end,duration) if clock else (end-duration,end)
    rows=[]
    missed=0
    for i,(theta,d,q) in enumerate(frame.points):
        if d is None:
            continue
        stamp=start+(end-start)*i/max(1,len(frame.points)-1)
        item=history.sample(stamp)
        # Seq 0 is the stationary DIR setup interval. With the initial ring
        # entry still present, any earlier sample predates the job entirely.
        if clock and clock.skip_idle and ((item is None and history.count.value<=history.SIZE)
                                          or (item is not None and item[1]==0)):
            clock.pre_motion+=1
            continue
        if item is None:
            missed+=1
            continue
        position,seq=item
        yaw=360*position/spr
        extra=(1+max(0,seq-1)//clock.steps,round(stamp*1e6),seq) if clock else ()
        rows.append((*xyz(theta,d,yaw,sign,zero,pivot),q,yaw,theta,d,*extra))
    return rows,missed


def dir_high(delta,args):
    # Viewed from above, right is negative yaw. Invert only the GPIO polarity.
    return (delta < 0) != bool(getattr(args,"reverse",False))


def step_engine(args):
    if getattr(args, "dma", False):
        return "DMA"
    return "C" if getattr(args, "native_step", None) else "Python"


class Motor:
    def __init__(self, args):
        from gpiozero import OutputDevice, DigitalInputDevice
        self.en = OutputDevice(25,active_high=False,initial_value=False)
        if step_engine(args) == "DMA":
            from dma_step import DmaStep
            self.step = DmaStep(self.en.off)
        elif getattr(args,"native_step",None):
            from native_step import NativeStep
            self.step=NativeStep(args.native_step)
        else:
            self.step=OutputDevice(23,initial_value=False)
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
        guard()
        self.dir.value = dir_high(delta,self.args)
        # Let the rotor settle once on enable. DIR changes during a sweep
        # have a separate, short setup interval, not another 100 ms hold.
        if step_engine(self.args)=="DMA" and not self.pulses:
            until=time.monotonic()+.1
            while time.monotonic()<until:
                guard()
                time.sleep(.002)
        else:
            time.sleep(.1 if self.pulses == 0 else .001)
        count = abs(delta)
        minimum,maximum,ramp = motor_profile(self.args)
        history=getattr(self,"history",None)
        shared=getattr(self,"shared_pulses",None)
        if step_engine(self.args) != "Python":
            one_way=getattr(self.args,"one_way",False)
            self.step.run(delta,(minimum,maximum,ramp),history,self.stop_flag,self.beat,shared,WORKER_LEASE_MS,
                          turn_steps=getattr(self.args,"test_steps",self.args.steps_per_rev) if one_way else 0,
                          speeds=getattr(self.args,"turn_rates",self.args.pass_speeds) if one_way else (),
                          **({"cap":self.args.start_cap} if one_way and getattr(self.args,"start_cap",None) else {}))
            self.pulses=shared.value
            guard()
            return
        sign=1 if delta>0 else -1
        clock=time.monotonic_ns
        deadline=clock()
        previous=last_period=None
        for i in range(count):
            guard()
            period=round(1e9/pulse_rate(i,count,ramp,minimum,maximum))
            self.step.on()
            edge=clock()
            if history is not None:
                history.record(history.current.value+sign,edge/1_000_000)
                if previous is not None:
                    history.observe(edge-previous,last_period)
            previous,last_period=edge,period
            self.pulses+=1
            if shared is not None:
                shared.value=self.pulses
            # Keep edge deadlines independent of GPIO and bookkeeping costs.
            # Rebase late cycles rather than bursting to recover lost time.
            if edge-deadline > period//10:
                deadline=edge
            deadline+=period
            time.sleep(max(.00001,(edge+period//2-clock())/1e9))
            self.step.off()
            # Sleep most of LOW. Trim only the last <=150 us on the worker
            # core for slow profiles. Do not attempt to spin through overruns.
            trim=min(150_000,period//50) if period>=2_000_000 else 0
            time.sleep(max(.00001,(deadline-clock()-trim)/1e9))
            if trim:
                while clock()<deadline:
                    pass

    def off(self):
        self.en.off()
        self.step.off()

    def close(self):
        # The worker must release every gpiozero output. The parent will park
        # GPIO25/23 *after this process has exited*, just like the bench script.
        try:
            self.off()
        finally:
            for d in [self.step,self.dir,*self.limits,self.en]:
                d.close()


def park_motor_pins(run=subprocess.run):
    """Apply the exact final command from the proven shell procedure."""
    ok = True
    for pin, level in ((25,"dh"),(23,"dl")):
        try:
            run(["pinctrl","set",str(pin),"op",level],check=True,timeout=3,
                stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        except (OSError,subprocess.SubprocessError) as exc:
            print(f"VAROVÁNÍ: nelze zajistit GPIO{pin}: {exc}. Odpoj VMOT.",file=sys.stderr,flush=True)
            ok = False
    return ok


def park_and_verify(run=subprocess.run):
    """Park without GPIO ownership, then confirm pinctrl's actual readback."""
    ok = park_motor_pins(run)
    readings = []
    for pin,level in ((25,"hi"),(23,"lo")):
        try:
            res=run(["pinctrl","get",str(pin)],check=True,timeout=3,
                    capture_output=True,text=True)
            line=res.stdout.strip()
            readings.append(line)
            ok = ok and bool(re.search(r"\bop\b.*\|\s*"+level+r"\b",line))
        except (OSError,subprocess.SubprocessError) as exc:
            ok=False
            readings.append(f"GPIO{pin}: {exc}")
    summary = "EN HIGH / STEP LOW • ověřeno" if ok else "GPIO nelze ověřit – odpoj VMOT"
    print(summary + ": " + " | ".join(readings),flush=True)
    return dict(ok=ok,summary=summary,readings=readings)


# Motor GPIO ownership stays entirely in a separate process. The UART/I2C,
# HTTP, JSON, filesystem, and controller locks never execute in its pulse loop.
WORKER_LEASE_MS = 1000
# Buffer brief slowdowns without allowing a stuck converter to run a blind scan.
CONVERSION_TIMEOUT_S = 2.0


class SweepGovernor:
    """Load feedback for native continuous sweeps only. Never renew a lease."""
    def __init__(self,scale):
        self.scale=scale
        self.quiet=None
        self.low=1000
        self.events=0
        self.peak=0

    def update(self,now,age,behind,queued,writes,write_age=0.):
        self.peak=max(self.peak,queued)
        self.low=min(self.low,self.scale[1])
        old=self.scale[0]
        if age>=.40 or behind>=1000 or queued>=128 or writes>=8 or write_age>=.65:
            goal=400
        elif age>=.15 or behind>=400 or queued>=40 or writes>=4 or write_age>=.25:
            goal=min(old,700)
        elif age<.06 and behind<200 and queued<12 and writes<=1 and write_age<.12:
            if self.quiet is None:self.quiet=now
            if now-self.quiet<1.:return
            self.scale[0]=1000
            return
        else:
            self.quiet=None
            return
        self.quiet=None
        if old==1000:self.events+=1
        self.scale[0]=goal

    def report(self):
        return dict(version=2,slowdowns=self.events,min_percent=min(self.low,self.scale[1])/10,
                    backlog_peak=self.peak)


def monotonic_ms():
    return int(time.monotonic()*1000) & 0xFFFFFFFF


def motor_worker(args,pipe,flags,history,motor_class=Motor):
    """One process per motion job. Own GPIO only while the job is active."""
    stop, enabled, limits_ok, fault, beat, pulses, passes = flags
    motor = None
    signal.signal(signal.SIGINT,signal.SIG_IGN)
    def terminate(*_):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM,terminate)

    def guard():
        if stop.value:
            raise InterruptedError("STOP")
        # Sample the heartbeat first so a concurrent update cannot make
        # unsigned elapsed time wrap into a spurious 49-day timeout.
        last_beat=beat.value
        if ((monotonic_ms()-last_beat)&0xFFFFFFFF) > WORKER_LEASE_MS:
            raise InterruptedError("Watchdog motoru: ztráta spojení")
        if not motor.safe():
            limits_ok.value=0
            raise RuntimeError("Koncový spínač otevřen")

    try:
        # Same gpiozero objects and initial EN inactive as the proven script.
        motor=motor_class(args)
        motor.stop_flag,motor.beat=stop,beat
        motor.shared_pulses=pulses
        motor.history=history
        history.record(0)
        motor.pulses=0
        pulses.value=0
        limits_ok.value=int(motor.safe())
        guard()
        motor.en.on()
        enabled.value=1
        pipe.send(("ok",None))
        while True:
            guard()
            if not pipe.poll(.01):
                continue
            command,value=pipe.recv()
            if command=="move":
                guard()
                motor.move(value,guard)
            elif command=="sweep" and getattr(args,"one_way",False):
                if not 1<=len(value)<=MAX_PASSES or abs(value[0])!=args.steps_per_rev or any(d!=value[0] for d in value):
                    raise ValueError("Chybná dráha točny")
                motor.move(sum(value),guard)
                passes.value=len(value)
            elif command=="sweep":
                speeds=getattr(args,"pass_speeds",())
                for index,delta in enumerate(value):
                    guard()
                    if speeds:
                        # Only this spawned worker mutates its own private copy.
                        args.motor_min_speed=hd_start(speeds[index])
                        args.motor_max_speed=speeds[index]
                    motor.move(delta,guard)
                    passes.value+=1
            else:
                raise ValueError("Neznámý příkaz motoru")
            pipe.send(("ok",None))
    except (EOFError,BrokenPipeError):
        pass
    except Exception as exc:
        try:
            pipe.send(("error",str(exc)))
        except (BrokenPipeError,EOFError,OSError):
            pass
        finally:
            fault.value=int(not stop.value)
    finally:
        try:
            if motor is not None:
                motor.close()
        finally:
            enabled.value=0
            pipe.close()


class MotorProcess:
    """Job-scoped GPIO worker. Idle/STOP always run pinctrl in the parent."""
    def __init__(self,args,motor_class=Motor,park=park_and_verify):
        self.args,self.motor_class,self.park=args,motor_class,park
        self.ctx=mp.get_context("spawn")
        self.stop_flag,self.enabled,self.limits_ok,self.fault=(
            self.ctx.RawValue("B",v) for v in (1,0,1,0))
        self.beat=self.ctx.RawValue("I",monotonic_ms())
        self.counter=self.ctx.RawValue("I",0)
        self.completed_passes=self.ctx.RawValue("I",0)
        self.history=StepHistory(self.ctx)
        self.process,self.pipe=None,None
        self.en=self
        self.lifecycle=threading.RLock()
        self.ipc_lock=threading.Lock()
        self.dma_fault=False
        self.max_beat_gap_ms=0
        self.control_peaks={}
        self.pin_state=self.park()

    @property
    def pulses(self):
        return self.counter.value

    @pulses.setter
    def pulses(self,value):
        self.counter.value=value

    def safe(self):
        now=monotonic_ms()
        if self.enabled.value:
            self.max_beat_gap_ms=max(self.max_beat_gap_ms,(now-self.beat.value)&0xffffffff)
        self.beat.value=now
        process=self.process
        if process is None:
            return bool(self.pin_state["ok"])
        return process.is_alive() and bool(self.limits_ok.value) and not self.fault.value

    def on(self):
        with self.lifecycle:
            if self.process is not None:
                raise RuntimeError("Motorový proces již běží")
            if not self.pin_state["ok"]:
                raise RuntimeError(self.pin_state["summary"])
            self.stop_flag.value=0
            self.max_beat_gap_ms=0
            self.control_peaks={}
            self.enabled.value=0
            self.fault.value=0
            self.limits_ok.value=1
            self.beat.value=monotonic_ms()
            self.counter.value=0
            self.completed_passes.value=0
            self.history.reset()
            self.pipe,child=self.ctx.Pipe()
            self.process=self.ctx.Process(target=motor_worker,
                args=(self.args,child,(self.stop_flag,self.enabled,self.limits_ok,
                    self.fault,self.beat,self.counter,self.completed_passes),self.history,self.motor_class),
                name="hanzscan-stepper-job",daemon=True)
            self.process.start()
            child.close()
            self.pin_state=dict(ok=False,summary="EN aktivní • proces motoru")
            try:
                until=time.monotonic()+8
                while not self.pipe.poll(.025):
                    self.beat.value=monotonic_ms()
                    if not self.process.is_alive() or time.monotonic()>until:
                        raise RuntimeError("Motorový proces nenastartoval")
                status,msg=self.pipe.recv()
                if status!="ok":
                    raise RuntimeError(msg)
            except BaseException:
                self.off()
                raise

    def move(self,delta,guard):
        if delta:
            self.motion("move",delta,abs(delta),guard)

    def sweep(self,deltas,guard):
        self.motion("sweep",deltas,sum(abs(d) for d in deltas),guard)

    def motion(self,command,value,total_steps,guard):
        with self.ipc_lock:
            process,pipe=self.process,self.pipe
            if process is None or pipe is None or not process.is_alive():
                if self.stop_flag.value:
                    raise InterruptedError("STOP")
                raise RuntimeError("Motorový proces neběží")
            # Measure the final stalled call too, even if a fault is already
            # waiting in the pipe. Never renew a lease in the timing code.
            def measured(stage, fn, *args):
                start=time.monotonic_ns()
                cpu=time.thread_time_ns()
                try:
                    return fn(*args)
                finally:
                    ms=(time.monotonic_ns()-start)//1_000_000
                    if ms>self.control_peaks.get(stage,-1):
                        self.control_peaks[stage]=ms
                        self.control_peaks[stage+"_cpu"]=(time.thread_time_ns()-cpu)//1_000_000
                    if stage=="poll":
                        # Include the terminal gap even if the worker has
                        # already stopped. Observation never extends the lease.
                        gap=(monotonic_ms()-self.beat.value)&0xffffffff
                        self.max_beat_gap_ms=max(self.max_beat_gap_ms,gap)

            try:
                measured("guard",guard)
                self.beat.value=monotonic_ms()
                pipe.send((command,value))
                end=time.monotonic()+motion_timeout(total_steps,self.args)
                # Credit only time actually spent throttled, never a stalled worker.
                adaptive=command=="sweep" and step_engine(self.args)=="C"
                tick=time.monotonic()
                while not measured("poll",pipe.poll,.01):
                    try:
                        measured("guard",guard)
                    except RuntimeError:
                        # The worker may have reported a fault during drain().
                        if self.stop_flag.value:
                            raise InterruptedError("STOP")
                        if self.fault.value and pipe.poll(0):
                            status,msg=pipe.recv()
                            if status=="error":
                                raise RuntimeError(msg) from None
                        raise
                    if self.stop_flag.value:
                        raise InterruptedError("STOP")
                    if not process.is_alive():
                        if pipe.poll(0):
                            break  # read the final diagnostic before reporting exit
                        raise RuntimeError(f"Motorový proces neodpovídá (exit {getattr(process,'exitcode',None)})")
                    if adaptive:
                        now=time.monotonic()
                        end+=min(.05,now-tick)*(1-self.history.scale[1]/1000)
                        tick=now
                    if time.monotonic()>end:
                        raise RuntimeError(f"Vypršel čas pohybu při {self.pulses} z {total_steps} STEP")
                if self.stop_flag.value:
                    raise InterruptedError("STOP")
                status,msg=pipe.recv()
                if status!="ok":
                    if self.stop_flag.value:
                        raise InterruptedError("STOP")
                    raise RuntimeError(msg)
            except InterruptedError:
                raise
            except (EOFError,OSError) as exc:
                if self.stop_flag.value:
                    raise InterruptedError("STOP") from exc
                raise RuntimeError("Motorový proces ukončen") from exc

    def off(self):
        # STOP first cancels the worker. Wait until GPIO ownership is gone;
        # only afterwards apply *pinctrl* in this main process, even on idle.
        self.stop_flag.value=1
        with self.lifecycle:
            process,pipe=self.process,self.pipe
            if process is not None:
                process.join(.5)
                if process.is_alive():
                    process.terminate()
                    process.join(.5)
                if process.is_alive():
                    process.kill()
                    process.join(.5)
                if process.is_alive():
                    raise RuntimeError("Motorový proces nelze ukončit – odpoj VMOT")
                if step_engine(self.args)=="DMA" and (process.exitcode or self.enabled.value):
                    self.dma_fault=True
                self.process,self.pipe=None,None
                if pipe is not None:
                    pipe.close()
            self.enabled.value=0
            self.pin_state=self.park()
            if self.dma_fault:
                self.pin_state.update(ok=False,summary="Ukončení DMA nepotvrzeno, odpoj VMOT a ověř pigpiod")
            if not self.pin_state["ok"]:
                raise RuntimeError(self.pin_state["summary"])

    def close(self):
        self.off()


class ScanFile:
    def __init__(self, root, meta):
        self.path = root / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+secrets.token_hex(4))
        self.path.mkdir(parents=True)
        self.meta = dict(meta,id=self.path.name,status="partial",slices=0,points=0)
        self.csv = self.path/"points.csv"
        suffix=",pass_id,estimated_monotonic_us,step_seq" if meta.get("mode")=="continuous" else ""
        self.csv.write_text("x_m,y_m,z_m,quality_raw,yaw_deg,theta_deg,distance_mm"+suffix+"\n")
        self.save()

    def save(self):
        tmp = self.path/"metadata.tmp"
        tmp.write_text(json.dumps(self.meta.copy(),ensure_ascii=False,indent=None if "tilt_profile" in self.meta else 2,
                                  allow_nan=False))
        tmp.replace(self.path/"metadata.json")

    def append_rows(self,rows,add_slice=False):
        if rows:
            with self.csv.open("a",newline="") as f:
                csv.writer(f).writerows(rows)
                f.flush()
                os.fsync(f.fileno())
        self.meta["slices"] += int(add_slice)
        counts=self.meta.get("pass_counts")
        if counts is not None:
            for row in rows:
                counts[int(row[7])-1]+=1
        self.meta["points"] += len(rows)
        self.save()
        return [r[:4] for r in rows]

    def append(self, points, yaw, sign, zero, pivot):
        rows = [(*xyz(t,d,yaw,sign,zero,pivot),q,yaw,t,d) for t,d,q in points if d is not None]
        return self.append_rows(rows,add_slice=True)

    def finish(self, status, error):
        self.meta.update(status=status,error=error)
        self.save()
        with self.csv.open() as src, (self.path/"scan.ply.tmp").open("w") as out:
            rows = csv.reader(src)
            next(rows,None)
            out.write(f"ply\nformat ascii 1.0\nelement vertex {self.meta['points']}\nproperty float x\nproperty float y\nproperty float z\nproperty uchar quality\nend_header\n")
            for r in rows:
                out.write(" ".join(r[:4])+"\n")
        (self.path/"scan.ply.tmp").replace(self.path/"scan.ply")


    def filter_cloud(self,cancel):
        """Post-process only after motor OFF and atomic publication of raw PLY."""
        import sqlite3
        import tempfile
        from contextlib import closing

        outdoor=self.meta.get("filter_mode")=="outdoor"
        mm=self.meta.get("voxel_mm",10)
        minimum=1 if outdoor else 2
        scale=1000/mm
        sign=-1 if self.meta.get("flip_z") else 1
        ysign=-1 if self.meta.get("mirror_y") else 1
        def samples():
            rows=supported_rows(self,cancel) if outdoor else rotated_rows(self,cancel)
            for i,(x,y,z,q) in enumerate(rows):
                if i%1024==0 and cancel.is_set():
                    raise InterruptedError("STOP")
                yield (math.floor(x*scale),math.floor(y*scale),math.floor(z*scale),x,y,z,q)

        # File-backed table with bounded page cache, even on a 1 GB Pi.
        with tempfile.TemporaryDirectory(dir=self.path) as tmp, closing(sqlite3.connect(str(Path(tmp)/"bins.db"))) as db:
            db.execute("PRAGMA cache_size=-16384")
            db.execute("PRAGMA journal_mode=OFF")
            db.execute("CREATE TABLE bins(a,b,c,x,y,z,q,n,PRIMARY KEY(a,b,c)) WITHOUT ROWID")
            db.executemany("""INSERT INTO bins VALUES (?,?,?,?,?,?,?,1)
                ON CONFLICT(a,b,c) DO UPDATE SET x=x+excluded.x,y=y+excluded.y,
                z=z+excluded.z,q=q+excluded.q,n=n+1""",samples())
            count=db.execute("SELECT COUNT(*) FROM bins WHERE n>=?",(minimum,)).fetchone()[0]
            self.meta.update(filter_voxel_mm=mm,filter_min_points=minimum,filtered_points=count)
            if not count:
                self.meta["filter_note"]=("Outdoor nenašel shodu průjezdů. Použij původní PLY." if outdoor
                                          else "Žádná buňka neměla dva body. Použij původní PLY.")
                return
            result=Path(tmp)/"filtered.ply"
            with result.open("w") as out:
                out.write(f"ply\nformat ascii 1.0\nelement vertex {count}\nproperty float x\nproperty float y\nproperty float z\nproperty uchar quality\nend_header\n")
                for i,(x,y,z,q,n) in enumerate(db.execute("SELECT x,y,z,q,n FROM bins WHERE n>=?",(minimum,))):
                    if i%1024==0 and cancel.is_set():
                        raise InterruptedError("STOP")
                    out.write(f"{x/n:.7f} {ysign*y/n:.7f} {sign*z/n:.7f} {round(q/n)}\n")
            result.replace(self.path/"filtered.ply")


def disk_batch(scan,rows):
    # Runs in a fresh interpreter without the motor, UART or GPIO descriptors.
    # Publish counters only after durable CSV and atomic metadata replacement.
    scan.append_rows(rows)
    return scan.meta["points"],scan.meta.get("pass_counts")


class SweepWriter:
    """One ordered writer. The motor supervisor must never wait for fsync."""
    def __init__(self,scan):
        self.scan=scan
        self.started=None
        self.disk=None
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix="scan-csv")
        self.tasks=deque()
        self.longest=0
        self.peak=0
        self.failed=False

    def isolate(self):
        # Warm up before enabling motion. Never fork a live controller.
        self.disk=ProcessPoolExecutor(max_workers=1,mp_context=mp.get_context("spawn"))
        self.scan.meta["writer_pid"]=self.disk.submit(os.getpid).result(timeout=15)

    def age(self,now):
        started=self.started
        return 0. if started is None else max(0.,now-started)

    def _write(self,rows):
        start=time.monotonic()
        if self.failed:
            return
        try:
            self.started=start
            if self.disk is None:
                self.scan.append_rows(rows)
            else:
                snapshot=copy.copy(self.scan)
                snapshot.meta=copy.deepcopy(self.scan.meta)
                points,counts=self.disk.submit(disk_batch,snapshot,rows).result()
                self.scan.meta["points"]=points
                if counts is not None:
                    self.scan.meta["pass_counts"]=counts
        except Exception:
            self.failed=True
            raise
        finally:
            self.longest=max(self.longest,time.monotonic()-start)
            self.started=None

    def check(self):
        while self.tasks and self.tasks[0].done():
            self.tasks[0].result()
            self.tasks.popleft()

    def submit(self,rows):
        self.check()
        if len(self.tasks)>=16:
            raise RuntimeError("Úložiště nestíhá zápis mračna (16 dávek)")
        self.tasks.append(self.pool.submit(self._write,rows))
        self.peak=max(self.peak,len(self.tasks))

    def close(self):
        # Called only after parking the motor, before final PLY generation.
        self.pool.shutdown(wait=True)
        if self.disk is not None:
            self.disk.shutdown(wait=True)
        self.scan.meta.update(max_write_ms=round(self.longest*1000,1),write_queue_peak=self.peak)
        self.check()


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
        self.tilt_profile=None
        self.operation = None
        self.requested_pulses = 0
        self.last_command = {}
        self.settings = args

    def heartbeat(self,session):
        with self.lock:
            self.last_phone = time.monotonic()
            if session == self.owner:
                self.owner_time = self.last_phone
        return self.status(session)

    def status(self,session=None):
        with self.lock:
            scan = self.scan
            profile=self.tilt_profile
            if self.state == "ready" and time.monotonic() > self.zero_until:
                self.state,self.zero_owner,self.angle = "idle",None,None
            info=dict(**self.sensors.status(),state=self.state,error=self.error,angle=self.angle,
                        motion=self.motor is not None,max_angle=self.args.max_angle,
                        turntable_available=getattr(self.args,"verified_360",False),
                        steps_per_rev=getattr(self.args,"steps_per_rev",3200),hall_enabled=getattr(self.args,"hall_index",False),
                        one_way=bool(scan and scan.meta.get("one_way")),
                        hall=scan.meta.get("hall") if scan else None,
                        hd_pattern=HD_PATTERN,
                        bench=bool(self.motor and getattr(self.args,'bench_test',False)),
                        operation=self.operation,ramp_mode=getattr(self.settings,"start_mode",None),pulses=getattr(self.motor,'pulses',0),requested_pulses=self.requested_pulses,
                        gpio=getattr(self.motor,"pin_state",None),motor_profile=motor_profile(self.settings),
                        right_dir_high=dir_high(-1,self.args),
                        motor_defaults=motor_profile(self.args),theta_default=getattr(self.args,"theta_zero",0),
                        adaptive_percent=(self.motor.history.scale[1]/10 if self.state=="running" and
                            self.operation=="sweep" and step_engine(self.settings)=="C" and
                            hasattr(getattr(self.motor,"history",None),"scale") else None),
                        step_timing=self.motor.history.timing() if hasattr(self.motor,"history") else None,
                        zeroed=bool(session and session == self.zero_owner and self.state == "ready"),
                        points=scan.meta["points"] if scan else 0,slices=scan.meta["slices"] if scan else 0,
                        scan_mode=scan.meta.get("mode","slices") if scan else None,
                        passes=scan.meta.get("passes",0) if scan else 0,
                        passes_requested=scan.meta.get("passes_requested",0) if scan else 0,
                        captured_frames=scan.meta.get("captured_frames",0) if scan else 0,
                        scan=scan.meta["id"] if scan else None,
                        scan_status=scan.meta["status"] if scan else None,
                        sweep=sweep_status(self.settings,getattr(self.motor,"pulses",0)) if self.operation=="sweep" else {},
                        step_engine=step_engine(self.args),
                        voxel_mm=scan.meta.get("voxel_mm",10) if scan else 10,
                        filter_mode=scan.meta.get("filter_mode","voxel") if scan else "voxel",
                        mirror_y=bool(scan and scan.meta.get("mirror_y")),
                        flip_z=bool(scan and scan.meta.get("flip_z")),
                        filtered_points=scan.meta.get("filtered_points",0) if scan else 0,
                        processing=scan.meta.get("processing","") if scan else "",
                        aligned_count=scan.meta.get("aligned_count",0) if scan else 0,
                        filter_note=scan.meta.get("filter_note","") if scan else "",
                        phone=time.monotonic()-self.last_phone < LEASE and self.last_phone > 0)

        # Status is polled by the web UI and RGB LED. The same lock gates
        # motor supervision and STOP, so never hold it across filesystem I/O.
        if info["adaptive_percent"] is not None and info["sweep"].get("speed"):
            info["sweep"]["speed"]=max(1.,round(info["sweep"]["speed"]*info["adaptive_percent"]/100,2))
        info["turn_level"]=profile.view() if profile is not None else None
        published=scan is not None and info["state"] not in ("running","stopping")
        for key,name in (("export","scan.ply"),("color_export","color.ply"),("filtered","filtered.ply")):
            info[key]=published and (scan.path/name).exists()
        return info

    def zero(self,session,confirmed):
        with self.lock:
            if self.closing or self.job or not self.motor or not confirmed or not self.motor.safe():
                raise ValueError("Nulování není povoleno")
            self.zero_owner,self.zero_until = session,time.monotonic()+120
            self.state,self.error,self.angle = "ready",None,0

    def start(self,session,kind,data):
        if kind=="ramp_test":
            # Use only the selected mode. Never take speed, travel or scan settings from a caller.
            if data.get("confirmed") is not True or not getattr(self.args,"verified_360",False) or self.args.limits or step_engine(self.args)=="Python":
                raise ValueError("Vyžaduje potvrzenou volnou točnu 360°")
            data=dict(start_mode=data.get("start_mode"),seq=data.get("seq"),confirmed=True,
                      min_pps=100,max_pps=350,ramp=800)
        settings=job_settings(self.args,data)
        settings.one_way=data.get("one_way",False)
        if type(settings.one_way) is not bool:
            raise ValueError("Neplatný režim točny")
        if settings.one_way:
            if (kind!="sweep" or not getattr(self.args,"verified_360",False)
                    or step_engine(self.args) == "Python" or self.args.limits):
                raise ValueError("Točna vyžaduje samostatné spuštění s --verified-360")
            if data.get("confirmed") is not True:
                raise ValueError("Potvrď volnou točnu bez kabelů přes osu")
        if kind=="ramp_test":
            settings.one_way=True
            steps=self.args.steps_per_rev
            count=round(steps/8)
            if steps<1600 or steps>100000 or count<200:
                raise ValueError("Test vyžaduje minimálně 1600 kroků na otáčku")
            sweep_plan(settings,data,1,steps)
            settings.test_steps=count
            positions=[-count]
            gps=None
        elif kind == "jog":
            if not getattr(self.args,"bench_test",False):
                raise ValueError("90° test vyžaduje --bench-test")
            if data.get("confirmed") is not True:
                raise ValueError("Potvrď volnou dráhu motoru pro 90° test")
            count = round(self.args.steps_per_rev/4)
            mode = data.get("direction")
            if mode not in ("left","right","roundtrip"):
                raise ValueError("Neznámý směr testu")
            positions = {"left":[count],"right":[-count],"roundtrip":[-count,0]}[mode]
            gps = None
        else:
            arc = float(data["arc"])
            if settings.one_way:
                if arc!=360:
                    raise ValueError("Točna vyžaduje celou otáčku 360°")
            elif not math.isfinite(arc) or not 0 < arc <= self.args.max_angle:
                raise ValueError(f"Úhel musí být v rozsahu 0–{self.args.max_angle:g}°")
            gps = gps_value(data.get("gps"))
            if kind == "sweep":
                settings.theta_zero=float(data.get("theta_zero",self.args.theta_zero))
                if not math.isfinite(settings.theta_zero):
                    raise ValueError("Neplatná korekce úhlu LiDARu")
                passes=data.get("passes",1)
                if isinstance(passes,str) and passes.isdecimal():
                    passes=int(passes)
                if type(passes) is not int or not 1<=passes<=MAX_PASSES:
                    raise ValueError(f"Zadej celý počet průjezdů od 1 do {MAX_PASSES}")
                direction=data.get("direction","right")
                if direction not in ("left","right"):
                    raise ValueError("Zvol směr vlevo nebo vpravo")
                settings.arc,settings.direction=arc,direction
                end=round(arc*self.args.steps_per_rev/360)*(-1 if direction=="right" else 1)
                if not end:
                    raise ValueError("Úhel je příliš malý")
                positions=([end*(i+1) for i in range(passes)] if settings.one_way else
                           [end if i%2==0 else 0 for i in range(passes)])
                sweep_plan(settings,data,passes,abs(end))
                if settings.one_way:
                    require_space(settings.data,sum(settings.pass_seconds))
                settings.filter_mode=data.get("filter_mode","voxel")
                # Old clients submitted no Y preference. Preserve their coordinates.
                settings.mirror_y=data.get("mirror_y",False)
                if type(settings.mirror_y) is not bool:
                    raise ValueError("Neplatná volba zrcadlení Y")
                settings.flip_z=data.get("flip_z",True)
                if type(settings.flip_z) is not bool or settings.filter_mode not in ("voxel","outdoor"):
                    raise ValueError("Neplatný filtr nebo orientace Z")
                if settings.filter_mode=="outdoor" and passes<2:
                    raise ValueError("Outdoor vyžaduje alespoň 2 průjezdy nebo otáčky.")
                settings.voxel_mm=data.get("voxel_mm",10)
                if settings.filter_mode=="outdoor" and settings.voxel_mm not in (5,10):
                    raise ValueError("Outdoor vyžaduje buňku 5 nebo 10 mm")
                settings.color_mode=data.get("color_mode","height")
                settings.align=data.get("align",True) is True
                if type(settings.voxel_mm) is not int or settings.voxel_mm not in (3,5,10,20):
                    raise ValueError("Velikost buňky musí být 3, 5, 10 nebo 20 mm")
                if settings.color_mode not in ("height","distance"):
                    raise ValueError("Neznámé barvení")
            else:
                inc=int(data.get("increment",2))
                if inc not in (1,2,5,10):
                    raise ValueError("Krok musí být 1/2/5/10°")
                positions=targets(arc,inc,self.args.steps_per_rev)
                if kind=="test":
                    positions=[positions[-1],0]
        with self.lock:
            self.check_sequence(session,data.get("seq"))
            if self.closing or self.job or not self.motor:
                raise ValueError("Pohyb není povolen nebo již probíhá")
            # Atomic confirmation with START eliminates the old UI arming race.
            # Legacy /api/zero remains available for existing clients.
            legacy_zero = session == self.zero_owner and time.monotonic() <= self.zero_until
            if kind != "jog" and data.get("confirmed") is not True and not legacy_zero:
                raise ValueError("Potvrď mechanickou nulu a volnou dráhu")
            if kind=="ramp_test" and (getattr(self,"hold_token",None) is None or self.state not in ("idle","ready","complete")):
                raise ValueError("Nejprve zapni HOLD v klidu")
            if not self.motor.safe():
                raise ValueError(getattr(self.motor,"pin_state",{}).get("summary","Koncový spínač otevřen"))
            if kind in ("scan","sweep") and not self.sensors.status()["lidar"]:
                raise ValueError("LiDAR neposílá platné rámce")
            self.cancel.clear()
            self.owner,self.owner_time,self.zero_owner = session,time.monotonic(),None
            self.state,self.error,self.angle = "running",None,0
            self.settings=settings
            self.motor.args=settings
            self.tilt_profile=None
            self.operation = kind
            self.motor.pulses = 0
            self.requested_pulses = sum(abs(y-x) for x,y in zip([0]+positions,positions))
            self.job = threading.Thread(target=self.run_sweep if kind=="sweep" else self.run,args=(kind,positions,gps),daemon=True)
            self.job.start()

    def guard(self):
        if self.cancel.is_set():
            raise InterruptedError("STOP")
        # Operation and settings are fixed for the lifetime of this job.
        # Read the owner's timestamp without waiting for HTTP/preview work.
        detached=self.operation=="sweep" and getattr(self.settings,"background",False)
        if not detached and time.monotonic()-self.owner_time > LEASE:
            raise InterruptedError("Ztráta spojení s telefonem")
        if not self.motor.safe():
            if self.cancel.is_set():
                raise InterruptedError("STOP")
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
                elif kind=="ramp_test":
                    if self.motor.pulses!=self.requested_pulses:
                        raise RuntimeError("Nesouhlasí počet kroků testu")
                elif kind != "jog":
                    until = time.monotonic()+.5  # legacy axis test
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

    def run_sweep(self,kind,positions,gps):
        # One continuous motion per pass, no stop-and-settle at each LiDAR frame.
        scan=stream=index=writer=profile=None
        end_time=None
        pending=[]
        status,error,position="complete",None,0
        last_flush=time.monotonic()
        args=self.settings
        # Keep acquisition independent of pigpiod notification delivery.
        frames=deque()
        dma=step_engine(args)=="DMA"
        clock=FrameClock(args.pass_steps,skip_idle=args.one_way)
        converter=task=None
        finish_capture=threading.Event()
        checkpoint=(time.monotonic(),0)
        max_conversion_ms=0
        queue_peak=0
        governor=None

        def flush():
            nonlocal last_flush,pending
            if pending:
                if writer is None:
                    cloud=scan.append_rows(pending)
                else:
                    writer.submit(pending)
                    cloud=[r[:4] for r in pending]
                pending=[]
                with self.lock:
                    self.cloud.extend(cloud)
                    if len(self.cloud)>80000:
                        self.cloud=self.cloud[::2]
            last_flush=time.monotonic()

        def supervise():
            # Only this control path renews the motor lease. Never wait for
            # conversion, file IO, preview generation or an unfinished Future.
            self.guard()
            if not self.sensors.status()["lidar"]:
                raise RuntimeError("LiDAR přestal posílat platné rámce")
            if stream.dropped:
                raise RuntimeError("Přetečení fronty LiDARu")
            if task.done():
                task.result()
                raise RuntimeError("Převod dat LiDARu se zastavil")
            if writer.failed:
                raise RuntimeError("Selhal zápis mračna")
            last,seq=checkpoint
            now=time.monotonic()
            behind=self.motor.pulses-seq
            if governor is not None:
                governor.update(now,now-last,behind,stream.queue.qsize()+len(frames),len(writer.tasks),writer.age(now))
            if (now-last>CONVERSION_TIMEOUT_S or behind>=self.motor.history.SIZE*3//4):
                raise RuntimeError("Převod dat LiDARu nestíhá sledovat motor")

        def convert():
            # Single consumer preserves UART ordering and exclusive ownership
            # of the clock, pending rows, preview batches and writer queue.
            nonlocal checkpoint,max_conversion_ms,queue_peak
            # Process bounded batches back to back under load. Let the supervisor
            # see genuine progress instead of waiting for a full queue to drain.
            while not finish_capture.wait(.0005 if governor and stream.queue.qsize()>=16 else .01):
                started=time.monotonic()
                queue_peak=max(queue_peak,stream.queue.qsize())
                writer.check()
                drain()
                now=time.monotonic()
                max_conversion_ms=max(max_conversion_ms,round((now-started)*1000,1))
                seq=self.motor.pulses
                if governor and clock.last is not None:
                    item=self.motor.history.sample(clock.last)
                    if item is not None:seq=item[1]
                    elif self.motor.history.count.value>self.motor.history.SIZE:
                        raise RuntimeError("Převod dat překročil historii STEP")
                    else:seq=0
                checkpoint=(now,seq)

        def drain(check=True):
            # Leave new arrivals for the next batch.
            limit=32 if check and governor else stream.queue.maxsize
            for _ in range(limit):
                try:
                    frames.append(stream.queue.get_nowait())
                except queue.Empty:
                    break
            # Process up to the latest confirmed edge. A later callback may
            # otherwise change the yaw of rows already written to disk.
            history=self.motor.history
            if profile is not None:
                profile.consume(stream,history,end_time)
            if dma:
                stamp=history.time[(history.count.value-1)%history.SIZE]
            while frames:
                if check and finish_capture.is_set():
                    break
                if dma and check:
                    ahead=(round(frames[0][0]*1e6)-stamp)&history.MASK
                    if 0 < ahead < 0x80000000:
                        break
                received,frame=frames.popleft()
                # Ignore new frames during driver parking and GPIO readback.
                if end_time is not None and received>end_time:
                    continue
                rows,missed=timed_rows(received,frame,self.motor.history,args.steps_per_rev,
                    args.theta_sign,args.theta_zero,args.pivot,clock)
                pending.extend(rows)
                scan.meta["captured_frames"]+=1
                scan.meta["unmatched_points"]+=missed
            scan.meta["passes"]=(self.motor.pulses//args.steps_per_rev if args.one_way
                                 else self.motor.completed_passes.value)
            if index:
                scan.meta["hall"]=index.report(final=not check)
            with self.lock:
                self.angle=self.motor.history.current.value*360/args.steps_per_rev
            if len(pending)>=512 or (pending and time.monotonic()-last_flush>.5):
                flush()

        try:
            self.guard()
            scan=ScanFile(args.data,dict(gps=gps,level=self.sensors.status()["level"],
                steps_per_rev=args.steps_per_rev,theta_sign=args.theta_sign,theta_zero=args.theta_zero,
                pivot_m=args.pivot,geometry="vertical_plane_manual_calibration",
                mode="continuous",passes=0,passes_requested=len(positions),one_way=args.one_way,
                hall_enabled=args.one_way and getattr(args,"hall_index",False),
                background=args.background,high_density=bool(args.pass_speeds),
                registration_only=args.registration_only,
                step_engine=step_engine(args),
                voxel_mm=args.voxel_mm,color_mode=args.color_mode,align_requested=args.align,
                filter_mode=args.filter_mode,mirror_y=args.mirror_y,flip_z=args.flip_z,pass_counts=[0]*len(positions),
                start_mode=args.start_mode,start_cap=args.start_cap,
                pass_speeds=args.pass_speeds,planned_motion_s=sum(args.pass_seconds),
                hd_curve=("smoothstep" if args.one_way else "linear") if args.turn_rates else None,
                requested_arc=abs(positions[0])*360/args.steps_per_rev,
                direction="right" if positions[0]<0 else "left",
                reverse_dir=bool(getattr(args,"reverse",False)),right_dir_high=dir_high(-1,args),
                captured_frames=0,unmatched_points=0,
                timing=("estimated UART time matched to sampled GPIO23 edges (no encoder)"
                        if dma else "estimated UART frame/point time matched to commanded STEP history"),
                motor_profile=motor_profile(args)))
            writer=SweepWriter(scan)
            writer.isolate()
            with self.lock:
                self.scan,self.cloud=scan,[]
                self.guard()
                if scan.meta["hall_enabled"]:
                    index=HallIndex(self.motor,args.steps_per_rev)
                self.motor.en.on()
                if args.one_way:
                    profile=self.tilt_profile=TiltProfile(args.steps_per_rev,len(positions))
            stream=self.sensors.open_stream()
            deltas=[target-prev for prev,target in zip([0]+positions,positions)]
            # Send all sweeps at once. The motor worker never waits for the
            # parent, the LiDAR, or a disk flush at reversal boundaries.
            converter=ThreadPoolExecutor(max_workers=1,thread_name_prefix="scan-frames")
            checkpoint=(time.monotonic(),0)
            if step_engine(args)=="C" and hasattr(self.motor.history,"scale"):
                governor=SweepGovernor(self.motor.history.scale)
            task=converter.submit(convert)
            self.motor.sweep(deltas,supervise)
            end_time=time.monotonic()
            supervise()
        except InterruptedError as exc:
            status,error="stopped",str(exc)
        except Exception as exc:
            status,error="error",str(exc)
        finally:
            if end_time is None:
                end_time=time.monotonic()
            finish_capture.set()
            try:
                self.motor.off()
            except Exception as exc:
                status,error="error","Motor OFF: "+str(exc)
            if stream is not None:
                try:
                    self.sensors.close_stream(stream)
                except Exception as exc:
                    status,error="error",str(exc)
            # First de-energize and close acquisition, then take back the
            # converter state. No join or drain may delay STOP.
            if converter is not None:
                converter.shutdown(wait=True)
                if task is not None:
                    try:
                        task.result()
                    except Exception as exc:
                        if status=="complete":
                            status,error="error",str(exc)
                if governor:scan.meta["adaptive_speed"]=governor.report()
                scan.meta.update(max_conversion_ms=max_conversion_ms,frame_queue_peak=queue_peak)
            if index is not None:
                try:
                    index.close()
                except Exception as exc:
                    status,error="error",str(exc)
            if scan is not None:
                try:
                    with self.lock:
                        if self.state=="running":
                            self.state="saving"
                    if writer is not None:
                        writer.close()
                        writer=None
                    if stream is not None:
                        drain(check=False)
                        flush()
                    scan.meta["step_timing"]=self.motor.history.timing()
                    if profile is not None and profile.samples:
                        scan.meta["tilt_profile"]=profile.export()
                    scan.meta["steps_emitted"]=self.motor.pulses
                    scan.meta["max_beat_gap_ms"]=getattr(self.motor,"max_beat_gap_ms",None)
                    scan.meta["control_peaks_ms"]=dict(getattr(self.motor,"control_peaks",{}))
                    if status=="complete" and self.motor.pulses!=self.requested_pulses:
                        status,error="error","Nesouhlasí počet impulsů STEP"
                    scan.meta["frame_clock_clamps"]=clock.corrections
                    scan.meta["pre_motion_points"]=clock.pre_motion
                    if status=="complete" and not scan.meta["points"]:
                        status,error="error","LiDAR: žádné body se nepodařilo přiřadit k úhlu"
                    scan.finish(status,error)
                    if status=="complete":
                        notes=[]
                        filtering="Filtruji Outdoor" if args.filter_mode=="outdoor" else "Filtruji"
                        for phase in ["Zarovnávám","Barvím",filtering]:
                            if self.cancel.is_set():
                                notes.append("Zpracování přerušeno. Původní PLY je uložené.")
                                break
                            scan.meta["processing"]=phase
                            try:
                                if phase=="Zarovnávám":
                                    if args.align and len(positions)>1:
                                        scan.meta["alignment"]=estimate_csv(scan,self.cancel)
                                        scan.meta["aligned_count"]=sum(bool(r["deg"]) for r in scan.meta["alignment"])
                                elif phase=="Barvím":
                                    write_color(scan,self.cancel)
                                else:
                                    scan.filter_cloud(self.cancel)
                            except InterruptedError:
                                notes.append("Zpracování přerušeno. Původní PLY je uložené.")
                                break
                            except Exception as exc:
                                notes.append(f"{phase} – {exc}")
                        scan.meta["processing"]=""
                        scan.meta["filter_note"]=" ".join(notes+[scan.meta.get("filter_note","")]).strip()
                        scan.save()
                except Exception as exc:
                    status,error="error",str(exc)
            with self.lock:
                self.state,self.error,self.angle=status,error,None
                self.owner,self.job=None,None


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

    def clear_cloud(self):
        with self.lock:
            if self.job or self.closing:
                raise ValueError("Nejprve zastav sken")
            # Clear the active preview only, never delete saved scans on disk.
            self.cloud,self.scan = [],None
            self.tilt_profile=None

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
    if s["state"] in ("running","saving"):
        return (0,0,1) if phase%0.25<.125 else (0,0,0)
    if not s["phone"]:
        return (1,1,0) if phase<.35 else (0,0,0)
    if not s["lidar"]:
        return (1,1,0)
    if s["state"]=="complete":
        return (0,1,1)
    return (0,1,0)


def handler(ctrl):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(3)

        def log_message(self,*args):
            pass

        def send(self,data,status=200,typ="application/json",filename=None):
            content=data if isinstance(data,bytes) else json.dumps(data,allow_nan=False).encode()
            self.headers_for(len(content),status,typ,filename)
            self.wfile.write(content)

        def headers_for(self,size,status,typ,filename,compressed=False):
            self.send_response(status)
            self.send_header("Content-Type",typ)
            self.send_header("Content-Length",str(size))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Security-Policy","frame-ancestors 'none'")
            if compressed:
                self.send_header("Content-Encoding","gzip")
            if filename:
                self.send_header("Content-Disposition",f'attachment; filename="{filename}"')
            self.end_headers()

        def local_command(self):
            if self.headers.get("X-HanzScan-Control") != "1":
                self.send({"error":"Neplatný lokální požadavek"},403)
                return False
            origin=self.headers.get("Origin")
            if origin and origin not in ("http://"+self.headers.get("Host",""),"https://"+self.headers.get("Host","")):
                self.send({"error":"Požadavek z jiné stránky"},403)
                return False
            return True

        def stream_file(self,file):
            # Keep large exports out of RAM and release clients that change scans.
            try:
                with file.open("rb") as src:
                    self.headers_for(os.fstat(src.fileno()).st_size,200,"application/octet-stream",file.parent.name+"-"+file.name)
                    shutil.copyfileobj(src,self.wfile,length=64*1024)
            except FileNotFoundError:
                self.send({"error":"Soubor není hotový"},404)
            except (BrokenPipeError,ConnectionResetError,TimeoutError):
                self.close_connection=True

        def do_GET(self):
            if self.path=="/":
                self.send(WEB.read_bytes(),typ="text/html; charset=utf-8")
                return
            if self.path=="/api/status":
                self.send(ctrl.status())
            elif self.path=="/api/cloud":
                with ctrl.lock:
                    sample=ctrl.cloud[::max(1,math.ceil(len(ctrl.cloud)/6000))]
                    flip=ctrl.scan and ctrl.scan.meta.get("flip_z")
                    mirror=ctrl.scan and ctrl.scan.meta.get("mirror_y")
                if flip or mirror:
                    sample=[(x,-y if mirror else y,-z if flip else z,q) for x,y,z,q in sample]
                self.send(sample)
            elif self.path in ("/api/ply","/api/filtered","/api/color","/api/metadata","/api/preview"):
                with ctrl.lock:
                    scan=ctrl.scan
                name={"/api/preview":"preview.bin","/api/color":"color.ply","/api/ply":"scan.ply","/api/filtered":"filtered.ply","/api/metadata":"metadata.json"}[self.path]
                file=scan.path/name if scan else None
                if not file or not file.exists():
                    self.send({"error":"Soubor není hotový"},404)
                    return
                self.stream_file(file)
            else:
                archive_get(self,ctrl)

        def do_POST(self):
            if not self.local_command():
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
                if self.path=="/api/level":
                    with ctrl.lock:
                        ctrl.check_sequence(session,data.get("seq"))
                        if ctrl.job or ctrl.closing or data.get("confirmed") is not True:
                            raise ValueError("Kalibrace je možná jen v klidu po potvrzení")
                        ctrl.sensors.set_level(data.get("reset") is True)
                elif self.path=="/api/zero":
                    ctrl.zero(session,data.get("confirmed") is True)
                elif self.path in ("/api/test","/api/scan","/api/jog","/api/sweep"):
                    ctrl.start(session,self.path.split("/")[-1],data)
                elif self.path=="/api/stop":
                    ctrl.stop(session,data.get("seq"))
                elif self.path=="/api/clear":
                    ctrl.clear_cloud()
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
    engine=p.add_mutually_exclusive_group()
    engine.add_argument("--dma",action="store_true",help="GPIO23 waves on dedicated local pigpiod (Pi 3B+)")
    engine.add_argument("--native-step",type=Path,help="Native Linux GPIO23 STEP library for Pi 3B+")
    p.add_argument("--allow-motion",action="store_true")
    p.add_argument("--bench-test",action="store_true",help="Enable explicit 90-degree motor bench jogs; clear mechanical travel required")
    p.add_argument("--max-angle",type=float,default=10)
    p.add_argument("--limits",action="store_true")
    p.add_argument("--verified-360",action="store_true",help="Allow one-way turns on a verified cable-free turntable")
    p.add_argument("--hall-index",action="store_true",help="Observe active-low GPIO17 once per full turn")
    p.add_argument("--verified-travel",action="store_true",help="Manual confirmation: mechanical travel, cable clearance and physical VMOT cutoff verified, no homing")
    p.add_argument("--reverse",action="store_true",help="Invert GPIO24 DIR (default: right HIGH, left LOW)")
    p.add_argument("--steps-per-rev",type=int,default=3200)
    p.add_argument("--motor-min-speed",type=float,default=DEFAULT_PROFILE[0],help="STEP pulses/s (default: %(default)s)")
    p.add_argument("--motor-max-speed",type=float,default=DEFAULT_PROFILE[1],help="STEP pulses/s (default: %(default)s)")
    p.add_argument("--motor-ramp",type=int,default=DEFAULT_PROFILE[2],help="Ramp steps (equal min/max means constant speed)")
    p.add_argument("--theta-sign",type=int,choices=(-1,1),default=1)
    p.add_argument("--theta-zero",type=float,default=0)
    p.add_argument("--pivot",type=float,nargs=3,default=(0,0,0),metavar=("RADIAL","TANGENTIAL","VERTICAL"),help="LiDAR pivot offsets in metres")
    p.add_argument("--imu",action="store_true")
    p.add_argument("--rgb",action="store_true")
    p.add_argument("--common-anode",action="store_true")
    a=p.parse_args()
    if not (1<=a.motor_min_speed<=a.motor_max_speed<=3200 and 1<=a.motor_ramp<=100000):
        p.error("Motor: 1 <= min <= max <= 3200 impulsů/s, ramp 1–100000")
    if a.bench_test and not a.allow_motion:
        p.error("--bench-test requires --allow-motion")
    if not 0<a.max_angle<=180 or (a.max_angle>10 and not (a.limits or a.verified_travel)) or not 200<=a.steps_per_rev<=100000 or not math.isfinite(a.theta_zero) or not all(math.isfinite(x) and abs(x)<=2 for x in a.pivot):
        p.error("Rozsah >10° vyžaduje --limits nebo --verified-travel; max 180°")
    if a.verified_360 and not (a.allow_motion and (a.native_step or a.dma) and not a.limits):
        p.error("--verified-360 requires --allow-motion and (--native-step or --dma) without --limits")
    if a.dma:
        if not a.verified_360:
            p.error("--dma requires --verified-360")
        from dma_step import check_daemon
        check_daemon()
    if a.hall_index and not a.verified_360:
        p.error("--hall-index requires --verified-360")
    a.data.mkdir(parents=True,exist_ok=True)
    if a.native_step:
        if a.limits:
            p.error("S koncovými spínači použij režim bez --native-step")
        a.native_step=a.native_step.resolve(strict=True)
    sensors=Sensors(a.serial,a.imu,a.data)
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
        server=ThreadingHTTPServer((a.host,a.port),handler(ctrl))
        print(f"HanzScan: http://{a.host}:{a.port}/ (bez klíče, pouze důvěryhodná LAN/AP)",flush=True)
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
