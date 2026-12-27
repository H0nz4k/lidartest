"""Optional storage stress. Requires about 140 MiB free. No GPIO."""
import sys,tempfile,time,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from rpi_scan_server import ScanFile,SweepWriter

def run():
    with tempfile.TemporaryDirectory() as d:
        scan=ScanFile(Path(d),dict(mode='continuous',pass_counts=[0]*80))
        writer=SweepWriter(scan)
        try:
            writer.isolate()
            for batch in range(4400):
                while len(writer.tasks)>=3:
                    writer.check()
                    time.sleep(.001)
                turn=batch//55+1
                writer.submit([(1.3,1.2,0.12,2,37,11,2200,turn,500*batch+i,batch) for i in range(500)])
        finally:
            writer.close()
        assert scan.meta['points']==2200000 and scan.meta['pass_counts']==[27500]*80
        with scan.csv.open() as f:
            next(f)
            for i,row in enumerate(csv.reader(f)):
                assert int(row[8])==i
            assert i+1==2200000
        print('PASS',i+1,scan.meta['max_write_ms'])

if __name__=='__main__':run()
