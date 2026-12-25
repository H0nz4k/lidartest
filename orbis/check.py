"""Read-only ORBIS preflight. Does not start any service or command motion."""
import sys,json,time,subprocess,shutil
from pathlib import Path
from http.client import HTTPConnection

def status():
    c=HTTPConnection('127.0.0.1',8768,timeout=3)
    try:
        c.request('GET','/api/status')
        if (r:=c.getresponse()).status!=200:raise ValueError('HTTP '+str(r.status))
        return json.loads(r.read())
    finally:c.close()

def main():
    for args in (['systemctl','--user','is-enabled','orbis-scan','orbis-panel'],['systemctl','--user','is-active','orbis-scan','orbis-panel'],['pinctrl','get','14,15']):
        if shutil.which(args[0]):
            print(' '.join(args),flush=True);subprocess.run(args,timeout=5)
    port=Path('/dev/serial0')
    print(port,'→',port.resolve() if port.exists() else 'chybí')
    try:s=status()
    except ConnectionRefusedError:s=None
    if s is not None:
        print('Web na 8768 běží.',s.get('state'),s.get('gpio'))
        time.sleep(2);u=status()
        n=u.get('frames',0)-s.get('frames',0)
        print('Nové rámce za 2 s:',n,'RPM:',u.get('rpm'),'IMU:',u.get('level'))
        if not (u.get('lidar') and n>0):sys.exit('Bez platných dat. Nespouštěj pohon.')
        return
    print('Web na portu 8768 neběží.')
    if not port.exists():sys.exit('V raspi-config vypni sériovou konzoli a povol UART.')
    if any(v.startswith(('console=serial0,','console='+port.resolve().name+',')) for v in Path('/proc/cmdline').read_text().split()):
        sys.exit('Nejdřív v raspi-config vypni sériovou konzoli.')
    if not shutil.which('fuser'):sys.exit('Nelze ověřit obsazení portu, chybí fuser.')
    if subprocess.run(['fuser',str(port)]).returncode!=1:sys.exit('UART obsazený.')
    tool=next((root/'hanzscan/tools' for root in (Path.home()/'orbis-live/repo',Path('/opt/lidar/lidartest'),Path.home()/'lidartest',Path.cwd()) if (root/'hanzscan/tools/rpi_scan_server.py').is_file()),None)
    if tool is None:sys.exit('Spusť kontrolu z kořene lidartest.')
    sys.path.insert(0,str(tool))
    from rpi_scan_server import Parser
    import serial
    p=Parser();n=0;rpm=None
    with serial.Serial(str(port),115200,timeout=.2,exclusive=True) as f:
        end=time.monotonic()+4
        while time.monotonic()<end:
            for frame in p.feed(f.read(512)):n+=1;rpm=frame.rpm
    print('UART S9 • platné rámce:',n,'chybné:',p.rejected,'RPM:',rpm)
    if n<100 or p.rejected>n*.01:sys.exit('Nestabilní příjem. Nespouštěj pohon.')
    print('Data přicházejí. Server zatím neběží. Repozitář:',tool.parents[1])

if __name__=='__main__':main()
