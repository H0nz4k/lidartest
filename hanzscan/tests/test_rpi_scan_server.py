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

    def test_http(self):
        c=Controller(SimpleNamespace(max_angle=10),FakeSensors(),None)
        srv=ThreadingHTTPServer(("127.0.0.1",0),handler(c,"correct-key"))
        t=Thread(target=srv.serve_forever,daemon=True);t.start()
        base=f"http://127.0.0.1:{srv.server_port}"
        try:
            self.assertIn(b"HanzScan",urlopen(base+"/").read())
            with self.assertRaises(HTTPError) as err: urlopen(base+"/api/status")
            self.assertEqual(err.exception.code,403)
            req=Request(base+"/api/heartbeat",data=b'{"session":"1234567890123456"}',headers={"X-HanzScan-Key":"correct-key"})
            status=json.loads(urlopen(req).read())
            self.assertTrue(status["phone"])
            self.assertFalse(status["motion"])
        finally:
            srv.shutdown();srv.server_close();t.join()


if __name__=="__main__":
    unittest.main()
