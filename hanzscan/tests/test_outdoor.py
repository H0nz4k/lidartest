"""Outdoor compares pass parity in 3D before reducing supported points."""
import struct
import tempfile
import threading
import unittest
from pathlib import Path

from test_rpi_scan_server import ScanFile, Controller, FakeMotor, FakeSensors, SimpleNamespace
from scan_processing import write_color
from scan_archive import history
from outdoor import supported_rows


class OutdoorTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.stop=threading.Event()
        self.scan=ScanFile(self.root,dict(mode="continuous",passes=2,pass_counts=[0,0],
            color_mode="height",filter_mode="outdoor",flip_z=True,one_way=True))
        self.rows=[(.495,0,.2),(-.501,0,.2),(6.,0,.2),(1,0,0),
                   (.506,0,.2),(-.499,0,.2),(6.08,0,.2),(1,0,.027)]
        self.scan.append_rows([(*pt,3,0,0,0,1+i//4,0,i) for i,pt in enumerate(self.rows)])
        self.scan.finish("complete",None)

    def test_strips_distance_and_exports(self):
        s=self.scan
        before=(s.path/"scan.ply").read_bytes()
        rows=list(supported_rows(s,self.stop,batch=1))
        self.assertCountEqual([tuple(p[:3]) for p in rows],self.rows[:3]+self.rows[4:7])
        s.filter_cloud(self.stop)
        write_color(s,self.stop)
        s.save()
        self.assertEqual((s.path/"scan.ply").read_bytes(),before)
        self.assertEqual(s.meta["outdoor"]["supported_points"],6)
        self.assertEqual(s.meta["outdoor"]["grouping"],"odd_even_turns")
        self.assertEqual(s.meta["filtered_points"],6)
        for file in ("filtered.ply","color.ply"):
            first=(s.path/file).read_text().split("end_header\n")[1].splitlines()[0]
            self.assertAlmostEqual(float(first.split()[2]),-.2)
        self.assertAlmostEqual(struct.unpack_from("<fff",(s.path/"preview.bin").read_bytes())[2],-.2)
        entry=history(self.root)[0]
        self.assertEqual(entry["pass_counts"],[4,4])
        self.assertEqual(entry["filter_mode"],"outdoor")
        self.assertTrue(entry["flip_z"])

    def test_y_is_applied_once_after_alignment_and_raw_is_unchanged(self):
        s=ScanFile(self.root,dict(mode="continuous",color_mode="height",filter_mode="outdoor",
            passes=2,mirror_y=True,flip_z=False,alignment=[dict(deg=90),dict(deg=90)]))
        s.append_rows([(1,2,3,7,0,0,0,i) for i in [1,2]])
        s.finish("complete",None)
        before=[p.read_bytes() for p in (s.path/"scan.ply",s.csv)]
        s.filter_cloud(self.stop)
        write_color(s,self.stop)
        s.save()
        self.assertEqual(before,[p.read_bytes() for p in (s.path/"scan.ply",s.csv)])
        for file in ("filtered.ply","color.ply"):
            first=(s.path/file).read_text().split("end_header\n")[1].splitlines()[0]
            self.assertEqual(list(map(float,first.split()[:3])),[-2,-1,3])
        self.assertEqual(struct.unpack_from("<fff",(s.path/"preview.bin").read_bytes()),(-2,-1,3))
        self.assertTrue(next(e for e in history(self.root) if e["id"]==s.path.name)["mirror_y"])

    def test_merge_and_cancel(self):
        s=self.scan
        s.meta["one_way"]=False
        s.append_rows([(.495,0,.2,9,0,0,0,2,0,9)])
        s.filter_cloud(self.stop)
        self.assertEqual(s.meta["filtered_points"],6)
        self.assertIn("0.4950000 0.0000000 -0.2000000 6",(s.path/"filtered.ply").read_text())
        self.stop.set()
        with self.assertRaises(InterruptedError):
            s.filter_cloud(self.stop)
        self.assertFalse(any(f.is_dir() for f in s.path.iterdir()))

    def test_no_counterpart(self):
        s=ScanFile(self.root,dict(mode="continuous",filter_mode="outdoor",passes=2))
        s.append_rows([(1,0,0,1,0,0,0,1,0,1),(3,0,0,1,0,0,0,2,0,2)])
        s.filter_cloud(self.stop)
        self.assertFalse((s.path/"filtered.ply").exists())
        self.assertEqual(s.meta["filtered_points"],0)
        self.assertIn("Outdoor",s.meta["filter_note"])

    def test_detail_supported_pair(self):
        s=ScanFile(self.root,dict(mode="continuous",passes=2,filter_mode="outdoor"))
        s.append_rows([(1.001,0,0,2,0,0,0,1),(1.008,0,0,2,0,0,0,2)])
        for mm,count in [(10,1),(5,2)]:
            s.meta["voxel_mm"]=mm
            s.filter_cloud(self.stop)
            self.assertEqual(s.meta["filter_voxel_mm"],mm)
            self.assertEqual(s.meta["filtered_points"],count)

    def test_reject_bad_start(self):
        cfg=SimpleNamespace(data=self.root,steps_per_rev=3200,max_angle=180,theta_zero=103)
        controller=Controller(cfg,FakeSensors(),FakeMotor())
        for options in [dict(filter_mode="outdoor",passes=1),dict(filter_mode="novel"),dict(filter_mode="outdoor",passes=2,voxel_mm=3),
                        dict(mirror_y="false"),dict(mirror_y=1),dict(flip_z=1),dict(flip_z="false")]:
            with self.assertRaises(ValueError):
                controller.start("test-outdoor-session","sweep",dict(arc=180,confirmed=True,**options))
            self.assertIsNone(controller.job)


if __name__=="__main__":
    unittest.main()
