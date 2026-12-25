"""Public HTTP boundary of the read-only studio. No Pi or data required."""
import gzip
import json
import tempfile
import unittest
from pathlib import Path
from threading import RLock, Thread
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from rpi_scan_server import ScanFile, ThreadingHTTPServer, handler
from scan_archive import ASSETS, history


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.scan=ScanFile(self.root,dict(passes=2,gps={"lat":50,"lon":14}))
        self.scan.append_rows([(1,2,3,4,0,0,0)])
        self.scan.finish("complete",None)
        self.ctrl=SimpleNamespace(args=SimpleNamespace(data=self.root),lock=RLock(),job=None,scan=self.scan)
        srv=ThreadingHTTPServer(("127.0.0.1",0),handler(self.ctrl))
        self.base="http://127.0.0.1:"+str(srv.server_port)
        Thread(target=srv.serve_forever,daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

    def get(self,path,headers=None):
        headers={"X-HanzScan-Control":"1"} if headers is None else headers
        with urlopen(Request(self.base+path,headers=headers),timeout=4) as r:
            return r.read()

    def denied(self,path,status=404,headers=None):
        with self.assertRaises(HTTPError) as cm:
            self.get(path,headers)
        self.assertEqual(cm.exception.code,status)

    def test_gallery_and_offline_bundle(self):
        self.assertIn(b"/studio/gallery.js",self.get("/"))
        self.assertIn(b"/studio/studio.js",self.get("/studio"))
        for name in ASSETS:
            data=self.get("/studio/"+name)
            self.assertTrue(data)
            if name=="three.js":
                self.assertIn(b"WebGLRenderer",gzip.decompress(data))
        self.denied("/studio/../tools/rpi_scan_server.py")

    def test_publish_only_complete(self):
        ScanFile(self.root,dict(passes=0))
        for suffix in ("AAAA1111","abcd1111","abcd1112"):
            folder=self.root/("20261224T142211Z-"+suffix)
            folder.mkdir()
            (folder/"metadata.json").write_text("not JSON")
        records=json.loads(self.get("/api/scans"))
        self.assertEqual(len(records),1)
        self.assertNotIn("gps",records[0])
        self.assertFalse(records[0]["mirror_y"])
        self.assertFalse(records[0]["flip_z"])  # legacy metadata without an orientation
        self.assertEqual(records[0]["points"],1)
        path="/api/scans/"+self.scan.path.name+"/scan.ply"
        self.assertEqual(self.get(path),(self.scan.path/"scan.ply").read_bytes())
        self.ctrl.job=object()
        self.assertEqual(json.loads(self.get("/api/scans")),[])
        self.denied(path)
        self.ctrl.job=self.ctrl.scan=None
        self.assertEqual(len(history(self.root)),1)

    def test_interrupted_scan_exposes_only_final_raw_ply(self):
        for state in ("stopped","error"):
            self.scan.finish(state,"private diagnostic")
            (self.scan.path/"filtered.ply").write_text("stale")
            records=json.loads(self.get("/api/scans"))
            self.assertTrue(records[0]["incomplete"])
            self.assertEqual(records[0]["files"],["scan.ply"])
            self.assertNotIn("error",records[0])
            self.denied("/api/scans/"+self.scan.path.name+"/filtered.ply")
            self.ctrl.job=object()
            self.assertEqual(history(self.root,self.scan.path.name),[])
            self.ctrl.job=None
        self.scan.meta["points"]=0
        self.scan.save()
        self.assertEqual(history(self.root),[])

    def test_scoped_files_and_origin(self):
        self.denied("/api/scans",403,{})
        self.denied("/api/scans",403,{"Origin":"https://other.invalid","X-HanzScan-Control":"1"})
        prefix="/api/scans/"+self.scan.path.name+"/"
        for name in ("points.csv","metadata.json","../scan.ply","%2e%2e","preview.tmp","scan.ply?test"):
            self.denied(prefix+name)
        (self.scan.path/"color.ply").symlink_to(self.scan.path/"points.csv")
        self.denied(prefix+"color.ply")
        alias="20261224T142212Z-abcd1111"
        (self.root/alias).symlink_to(self.scan.path,target_is_directory=True)
        self.denied("/api/scans/"+alias+"/scan.ply")
        self.denied("/api/scans/../scan.ply")


if __name__=="__main__":
    unittest.main()
