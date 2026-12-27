"""4.25.0: use HS_FAKE_SO built with -DHS_TEST only."""
import os, tempfile, time, unittest, csv
from unittest.mock import patch
from test_turntable import simulator
from test_rpi_scan_server import delayed_batch
import rpi_scan_server as r

class LongScan(unittest.TestCase):
    def exercise(self,stop):
        with tempfile.TemporaryDirectory() as root:
            c=simulator(root)
            try:
                with patch.object(r,'disk_batch',delayed_batch):
                    c.start('long-scan-test','sweep',dict(arc=360,one_way=True,confirmed=True,
                            passes=7,background=True,high_density=True,hd_speed=250,
                            min_pps=200,max_pps=350,ramp=50,align=False))
                    job=c.job
                    trace=[]
                    until=time.monotonic()+18
                    while job.is_alive() and time.monotonic()<until:
                        trace.append(c.motor.history.scale[1])
                        if stop and trace[-1]<900:
                            c.stop()
                            self.assertFalse(c.motor.enabled.value)
                            break
                        time.sleep(.02)
                    job.join(4)
                    self.assertFalse(job.is_alive())
                    self.assertEqual(c.state,'stopped' if stop else 'complete',c.error)
                    m=c.scan.meta
                    print(m['max_write_ms'],m['control_peaks_ms'],m['adaptive_speed'],flush=True)
                    self.assertNotEqual(m['writer_pid'],os.getpid())
                    self.assertGreaterEqual(m['max_write_ms'],1230)
                    self.assertLess(min(trace),900)
                    if not stop:
                        self.assertEqual(trace[-1],1000)
                        self.assertEqual(m['steps_emitted'],1400)
                    with c.scan.csv.open() as f:
                        self.assertEqual(sum(1 for _ in csv.reader(f))-1,m['points'])
                    self.assertEqual(m['points'],sum(m['pass_counts']))
            finally:
                c.shutdown()

    def test_stop_during_write(self):self.exercise(True)
    def test_recovers(self):self.exercise(False)

if __name__=='__main__':unittest.main()
