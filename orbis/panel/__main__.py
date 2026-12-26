import os, sys, io, time, struct, math, collections, threading, functools, zipfile
import argparse, queue, json, secrets, shutil, subprocess, signal, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from math import sin,cos,radians,hypot,atan2,degrees
VERSION='1.3.1'
PANEL='Panel v'+VERSION
now=time.monotonic
BG='#05121e';FG='#effaff';M='#60f5cb';B='#63caff';Y='#ffc66a';R='#ff8875';P='#122c40';G='#94b3c9'
if zipfile.is_zipfile(sys.argv[0]):
    fontdata=zipfile.ZipFile(sys.argv[0]).read('Inter_700Bold.ttf')
else:fontdata=Path(__file__).with_name('Inter_700Bold.ttf').read_bytes()
@functools.lru_cache(None)
def font(n):return ImageFont.truetype(io.BytesIO(fontdata),n)
def pixel(x,y,r,a):return (x+r*cos(radians(a)),y+r*sin(radians(a)))
def net(out):
    while True:
        try:
            def cmd(*a):return subprocess.check_output(a,text=True,timeout=1,stderr=subprocess.DEVNULL)
            ip=next((x.split()[3].split('/')[0] for x in cmd('ip','-4','-o','addr','show','dev','wlan0').splitlines()),'—')
            try:link=cmd('iw','dev','wlan0','link')
            except Exception:
                line=next((x for x in Path('/proc/net/wireless').read_text().splitlines() if 'wlan0:' in x),'')
                link=('Connected to wlan0\nSSID: wlan0\nsignal: '+line.split()[3].rstrip('.')+' dBm') if line else 'Not connected'
            val=lambda key:next((s.strip().split(':',1)[1].strip() for s in link.splitlines() if s.strip().startswith(key+':')),'—')
            out.update(wifi=val('SSID'),signal=val('signal'),ip=ip,online='Connected to' in link)
        except Exception:out.update(online=None,wifi='Neznámá',signal='—',ip='—')
        try:out['dbm']=float(out['signal'].split()[0])
        except Exception:out['dbm']=None
        out['free']=shutil.disk_usage(Path.home()).free/2**30
        root=Path.home()/'hanzscan-data'
        try:
            a=json.loads((root/'.orbis-transfer.json').read_text())
            a['fresh']=0<=time.time()-a['at']<80
            out['transfer']=a
        except Exception:out['transfer']={}
        time.sleep(2)
class LCD:
    def __init__(self):
        import spidev,lgpio
        self.l=lgpio;self.h=lgpio.gpiochip_open(0)
        for pin in (6,5,18):lgpio.gpio_claim_output(self.h,pin,1)
        self.s=spidev.SpiDev();self.s.open(0,0);self.s.mode=0;self.s.max_speed_hz=8000000
        lgpio.gpio_write(self.h,5,0);time.sleep(.1);lgpio.gpio_write(self.h,5,1);time.sleep(.15)
        for op,data,delay in [(1,[],.15),(17,[],.15),(54,[0],0),(58,[85],0),(33,[],0),(19,[],0),(41,[],.1)]:
            self.cmd(op,data);time.sleep(delay)
    def cmd(self,op,data=()):
        self.l.gpio_write(self.h,6,0);self.s.writebytes([op]);self.l.gpio_write(self.h,6,1)
        if data:self.s.writebytes(data)
    def show(self,im):
        from PIL import ImageChops as ic
        r,g,b=im.split()
        hi=ic.add(r.point(HR),g.point(HG));lo=ic.add(g.point(LG),b.point(LB))
        self.cmd(42,[0,0,0,239]);self.cmd(43,[0,20,1,43]);self.cmd(44)
        self.s.writebytes2(Image.merge('LA',(hi,lo)).tobytes())
    def close(self):
        self.l.gpio_write(self.h,18,0);self.s.close();self.l.gpiochip_close(self.h)
HR,HG,LG,LB=zip(*[(i&248,i>>5,(i&28)<<3,i>>3) for i in range(256)])
def draw(page,s,t=0):
    im=Image.new('RGB',(240,280),BG);d=ImageDraw.Draw(im)
    def text(x,y,v,n=15,c=FG,align='mm',width=210):
        a=str(v)
        while n>11 and font(n).getlength(a)>width:n-=1
        if font(n).getlength(a)>width:
            while a and font(n).getlength(a+'…')>width:a=a[:-1]
            a+='…'
        d.text((x,y),a,font=font(n),fill=c,anchor=align)
    def circle(x,y,r,c,w=1):d.ellipse((x-r,y-r,x+r,y+r),outline=c,width=w)
    def dot(x,y,r,c):d.ellipse((x-r,y-r,x+r,y+r),fill=c)
    def row(y,k,v,c=FG):
        text(14,y,k,14,G,'lm',89);text(226,y,v,16,c,'rm',119)
    def box(y,title,c=M):
        d.rounded_rectangle((18,y-17,222,y+17),12,c);text(120,y,title,15,BG,width=188)
    def dial(x,y,r,gap=False):
        for a in range(0,360,6):
            if gap and 45<a<135:continue
            d.line([pixel(x,y,r,a),pixel(x,y,r-(5 if a%30==0 else 2),a)],G if a%30==0 else '#31546b')
    if page=='logo':
        x,y=120,56
        a=t*180-45
        for j in range(60):
            b=j*6
            d.line([pixel(x,y,44,b),pixel(x,y,40 if j%5==0 else 43,b)],'#549eae' if j%5==0 else '#27576a')
        for r in (12,24,36):circle(x,y,r,'#23546b')
        d.line((84,y,156,y),'#245066');d.line((x,20,x,92),'#245066')
        for j in range(60,0,-1):
            d.line([(x,y),pixel(x,y,36,a-j)],(7,162-j*2,155-j*2))
        d.line([(x,y),pixel(x,y,38,a)],M,2)
        for b,r in [(219,26),(35,30),(296,22),(155,19)]:
            p=pixel(x,y,r,b)
            if (a-b)%360<55:circle(*p,4,'#47bda6')
            dot(*p,2,M)
        dot(x,y,3,FG)
        text(120,124,'ORBIS',42)
        for line,cy in [('Optical Rotating Beam',159),('Imaging System',177)]:
            f=font(15);left=120-f.getlength(line)/2
            for word in line.split():
                d.text((left,cy),word,font=f,anchor='lm',fill='#bbdbe8')
                d.text((left,cy),word[0],font=f,anchor='lm',fill=M)
                left+=f.getlength(word+' ')
        d.line((96,194,144,194),'#326071')
        text(120,210,'precision engineering,',13,G)
        text(120,227,'powered by insomnia.',14,Y)
        text(24,253,'HanzZillion',14,M,'lm')
        text(216,253,PANEL,12,G,'rm')
        return im
    online=s.get('online')
    text(18,21,'DEMO' if s.get('demo') else 'ORBIS',17,Y if s.get('demo') else M,'lm')
    if s.get('hold'):text(105,21,'HOLD',11,Y)
    text(193,21,s.get('signal','Wi-Fi') if online else ('Offline' if online is False else 'Wi-Fi ?'),13,M if online else Y,'rm')
    strength=s.get('dbm')
    for j in range(4):
        x=199+5*j
        d.rectangle((x,27-3*(j+1),x+2,27),M if online and strength is not None and strength>=[-95,-80,-70,-60][j] else '#305069')
    d.line((14,38,226,38),P)
    if page=='count':
        dial(120,134,74)
        d.arc((56,70,184,198),-90,270-s['progress']*360,M,6)
        text(120,133,s['seconds'],54)
        text(120,54,s['name'],15,B)
        box(242,'Stiskem zrušit',Y)
    elif page=='field':
        text(120,60,s['name'],18,B)
        x,y=s.get('tilt') or (0,0)
        dial(120,132,55)
        for radius in (13,30,46):circle(120,132,radius,'#28506a')
        d.line((74,132,166,132),'#436782');d.line((120,86,120,178),'#436782')
        if s.get('tilt'):
            k=min(18,39/max(.001,hypot(x,y)))
            c=M if not s['warning'] else Y
            circle(120,132,13,c,2);dot(120+x*k,132-y*k,6,c)
            text(120,201,f'X {x:+.1f}°   Y {y:+.1f}°',15,c)
        else:text(120,201,'IMU bez dat',15,Y)
        box(242,s['warning'] or f"Start  {s['station']:02}   ·   {s['delay']} s",Y if s['warning'] else M)
    elif page=='info':
        text(120,64,s['title'],18,B)
        for j,(k,v) in enumerate(s['rows']):row(97+j*30,k,v)
        text(120,249,s.get('footer','Stiskem zpět'),13,G)
    elif page=='question':
        text(120,78,s['title'],19,B)
        for j,line in enumerate(s['lines']):text(120,115+j*27,line,15,Y if j==0 else FG)
        box(235,s['action'] if s['yes'] else 'Zrušit',R if s['yes'] else M)
    elif page=='hw':
        text(16,60,'HARDWARE',14,B,'lm')
        text(224,60,PANEL,14,FG,'rm')
        live=s.get('lidar');gpio=s.get('gpio') or {}
        row(91,'LiDAR S9',f"{s.get('rpm') or 0:.0f} RPM" if live else 'Bez dat',M if live else R)
        row(122,'Rámce',s.get('frames','—'))
        row(153,'Vodováha','Aktivní' if s.get('level') else 'Bez dat',M if s.get('level') else Y)
        row(184,'Pohon','HOLD' if s.get('hold') else 'GPIO v klidu' if gpio.get('ok') else 'Neověřeno',M if gpio.get('ok') else Y)
        row(215,'Točna',str(s.get('step_engine','—'))+' · 360°' if s.get('turntable_available') else 'Nepovolena')
        text(120,248,'Server '+s.get('state','nedostupný'),14,B)
    elif page=='level':
        dial(120,120,72)
        for r in (19,40,61):circle(120,120,r,'#28506a')
        d.line((59,120,181,120),'#436782');d.line((120,59,120,181),'#436782')
        if s.get('tilt') is not None:
            x,y=s['tilt'];k=min(14,48/max(.001,hypot(x,y)));c=M if max(abs(x),abs(y))<=s.get('tolerance',.5) else Y
            circle(120,120,16,c,2);dot(120+x*k,120-y*k,8,c)
            text(120,210,f'X {x:+.1f}°    Y {y:+.1f}°',17,c)
            text(120,245,'Nestabilní' if not s['level'].get('stable') else ('Kalibrováno' if s['level'].get('calibrated') else 'Bez kalibrace'),13,G)
        else:text(120,214,'IMU nedostupná',15,Y)
    elif page=='net':
        a=s.get('transfer',{})
        fresh=a.get('fresh') and online
        text(120,57,s.get('wifi','Wi-Fi') if online else 'Mimo Wi-Fi',16,B)
        tx=(str(a['percent'])+' %' if a.get('percent') is not None else 'Spojeno') if fresh else 'Bez potvrzení'
        for i,(k,v) in enumerate([('IP',s.get('ip','—')),('HUB2',tx),('Čeká',a.get('waiting','—') if fresh else '—'),('Přeneseno',a.get('received','—')),('V mapě',a.get('mapped','—')),('Kontrola',str(a.get('review','—'))+' / '+str(a.get('errors','—')))]):
            row(83+27*i,k,v,M if i==1 and fresh else FG)
        text(120,250,('Kontrola / chyby' if fresh else 'Poslední stav')+('  ·  %.1f GiB'%s['free'] if 'free' in s else ''),12,G)
    elif page=='run':
        f=min(1,s.get('pulses',0)/max(1,s.get('requested_pulses',1)))
        dial(120,118,73,True)
        for v,c in [(1,P),(f,M)]:
            if v:d.arc((56,54,184,182),135,135+270*v,c,8)
        text(120,110,f'{f:.0%}',36)
        if s.get('operation')=='ramp_test':
            text(120,142,'TEST 45°',16,M)
            text(120,178,LABELS[MODES.index(s['ramp_mode'])],15)
        else:
            text(120,142,str(s.get('passes',0))+' / '+str(s.get('passes_requested',0)),16,M)
            text(120,178,f"{s.get('points',0):,} bodů".replace(',',' '),15)
        text(120,207,s.get('eta','Měření'),15,B);box(246,'Stiskem zastavit' if s.get('state')=='running' else 'Čekej prosím',R if s.get('state')=='running' else B)
    elif page=='status':
        text(120,91,s['title'],23,s.get('color',M));text(120,145,s['detail'],16);text(120,175,s.get('note',''),14,G);box(242,'Zpět',B)
    else:
        x=17
        if page=='home':
            d.line([(17,60),(25,53),(33,60)],M,2)
            d.line([(19,60),(19,68),(31,68),(31,60)],M,2)
            d.rectangle((24,63,26,68),fill=M);x=41
        text(x,61,s['heading'],14,M if page=='home' else B,'lm',180-x)
        text(222,61,str(s['idx']+1)+' / '+str(len(s['items'])),13,G,'rm',48)
        idx=s['idx'];items=s['items'];base=max(0,min(idx-1,len(items)-4))
        for i,k in enumerate(items[base:base+4]):
            y=94+38*i;active=i+base==idx
            d.rounded_rectangle((12,y-16,228,y+16),9,M if active else P)
            text(24,y,k,16,BG if active else FG,'lm',182)
            if active:text(212,y,'›',19,BG)
        text(120,248,s.get('footer','Stiskem zpět'),13,G)
    if 'held' in s:
        sec=s['held']
        if page=='home':
            d.rounded_rectangle((12,225,228,268),12,P)
            text(120,246,'Jsi v hlavním menu',15,M)
            return im
        ready=sec>=3
        color=M if ready else B if sec>=1 else Y
        d.rounded_rectangle((8,47,231,268),22,'#081c2c',outline='#24506a',width=2)
        text(120,72,'NAVIGACE',13,color)
        circle(120,134,43,'#1c4056',7)
        if ready:circle(120,134,43,M,7)
        else:d.arc((77,91,163,177),-90,-90+sec*120,color,7)
        if ready:
            d.line([(100,132),(120,115),(140,132)],M,4)
            d.line([(105,132),(105,151),(135,151),(135,132)],M,4)
            d.rectangle((116,140,124,151),fill=M)
        else:
            text(120,134,math.ceil(3-sec),36,color)
        text(120,204,'HLAVNÍ MENU' if ready else 'Pusť pro ZPĚT' if sec>=1 else 'Drž pro ZPĚT',21,color)
        text(120,238,'Uvolni tlačítko' if ready else 'Do hlavního menu za '+str(math.ceil(3-sec))+' s',13,FG)
    return im

import http.client,re,html
def profiles(web):
    block=re.search(r'const\s+turnProfiles\s*=\s*\{([^}]+)\}',web)
    if not block:raise ValueError('Chybí turnProfiles')
    entries=[]
    for key,nums in re.findall(r'(\w+)\s*:\s*(\[[^\]]+\])',block[1]):
        name=re.search(r'id="'+key+r'"[^>]*>\s*<span>([^<]+)',web)
        if not name:continue
        n,v,*opt=json.loads(nums)
        mode=opt[0] if opt else '5'
        if type(n)!=int or not 1<=n<=50 or type(v)!=int or v not in (0,50,75,100) or mode not in ('outdoor','outdoor5','3','5'):continue
        body=dict(orbis_hub=True,one_way=True,confirmed=True,arc=360,passes=n,direction='right',background=False,
                  registration_only=key=='bridge360',ramp=800,high_density=bool(v),align=True,
                  mirror_y=True,flip_z=True,color_mode='height',
                  filter_mode='outdoor' if mode.startswith('outdoor') else 'voxel',
                  voxel_mm=10 if mode=='outdoor' else 3 if mode=='3' else 5)
        if v:body.update(hd_speed=v)
        else:body.update(min_pps=100,max_pps=350)
        entries.append((html.unescape(name[1]),body))
    if not entries:raise ValueError('Formát profilů')
    return entries

class API:
    def __init__(self):
        self.session=secrets.token_hex(16);self.seq=0
    def call(self,path='status',body=None):
        h=http.client.HTTPConnection('127.0.0.1',8768,timeout=1)
        try:
            if body is None:h.request('GET','/api/status' if path=='status' else '/')
            else:
                self.seq+=1
                h.request('POST','/api/'+path,json.dumps(dict(body,seq=self.seq,session=self.session)),
                          {'Content-Type':'application/json','X-HanzScan-Control':'1'})
            r=h.getresponse();raw=r.read(512000)
            if path=='web':return profiles(raw.decode())
            obj=json.loads(raw)
            if r.status!=200:raise ValueError(obj.get('error','HTTP '+str(r.status)))
            return obj
        finally:h.close()
def desc(p,mode='standard'):
    return str(p['passes'])+'× 360°  ·  '+('HD '+str(p['hd_speed']) if p['high_density'] else {'standard':'100–350','gentle':'30–350','extra':'15–350'}[mode])+'  ·  '+str(p['voxel_mm'])+' mm'
def reason(s):
    if not s.get('state'):return 'Server 8768 nedostupný'
    if s['state'] not in ('idle','ready','complete','stopped','error'):return 'Skener je obsazený'
    if not s.get('motion') or not s.get('turntable_available'):return 'Chybí režim 360°'
    if not (s.get('gpio') or {}).get('ok'):return 'Zkontroluj GPIO motoru'
    if not s.get('lidar'):return 'LiDAR bez dat'
    return ''
busy=('running','saving','stopping')
def result(s):
    ok=s.get('state')=='complete' and s.get('scan_status')=='complete' and s.get('export')
    return dict(title='Uloženo na Pi' if ok else {'error':'Chyba','stopped':'Zastaveno'}.get(s.get('state'),'Bez výsledku'),
                detail=s.get('error') or s.get('scan') or 'Žádný sken v relaci',note=f"{s.get('points',0):,} bodů".replace(',',' '),color=M if ok else Y)
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
PRAGUE=ZoneInfo("Europe/Prague")
import tempfile
MENU=['Skenovat','Vodováha','Profily','Skeny','Připojení','Diagnostika','Nastavení','Systém']
MODES=('standard','gentle','extra')
LABELS=('Standardní','Jemný','Extra jemný')
PROJECTS={'garden':'Zahrada','dum':'Dům','dilna':'Dílna','les':'Les','solo':'Samostatný sken'}
def project_name(key):
    return PROJECTS.get(key,'Projekt '+key[1:].upper())
DEFAULT=dict(project='garden',custom=[],start_mode='standard',profile='',delay=5,reverse=False,tolerance=.5,field=False)
def archive(root):
    data=[]
    for f in sorted(root.glob('*/metadata.json'),reverse=True):
        if not re.fullmatch(r'\d{8}T\d{6}Z-[a-f0-9]{8}',f.parent.name):continue
        try:
            a=json.loads(f.read_text())
            if a['status']!='complete' or a['id']!=f.parent.name:continue
            mb=(f.parent/'scan.ply').stat().st_size/1048576
            stamp=datetime.strptime(a['id'][:16],'%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc).astimezone(PRAGUE)
            data.append((stamp.strftime('%d.%m.%y   %H:%M:%S'),a,mb))
        except (ValueError,TypeError,KeyError,OSError):continue
    return data

class Panel:
    def __init__(self,api,home):
        self.api=api;self.home=home;self.conf=home/'.config/orbis/panel.json'
        self.demo=isinstance(api,Demo)
        self.cfg=DEFAULT.copy()
        if self.demo:self.conf=home/'.config/orbis/demo.json'
        try:
            cfg=json.loads(self.conf.read_text())
            for key,default in DEFAULT.items():
                if type(cfg.get(key)) is type(default):self.cfg[key]=cfg[key]
        except (ValueError,AttributeError,OSError):pass
        import re
        self.cfg['custom']=[k for k in self.cfg['custom'] if isinstance(k,str) and re.fullmatch('p[a-f0-9]{8}',k)]
        if self.cfg['project'] not in [*PROJECTS,*self.cfg['custom']]:self.cfg['project']='solo'
        if self.cfg['start_mode'] not in MODES:self.cfg['start_mode']='standard'
        if self.cfg['delay'] not in (0,3,5,10):self.cfg['delay']=5
        if self.cfg['tolerance'] not in (.3,.5,1.):self.cfg['tolerance']=.5
        self.s={};self.page='home';self.pos=collections.defaultdict(int);self.items=[]
        self.records=[];self.own=self.restart=self.series=self.yes=False
        self.batch=None;self.station=1;self.note={};self.action='';self.next_poll=0;self.down=None
        self.saved_at=0;self.field_ready=0;self.failure=False
        self.folder_names={}
        self.folder_moves={}
        self.refresh_projects()
    def project_name(self,key):
        return self.folder_names.get(key,project_name(key))
    def refresh_projects(self):
        if self.demo:return
        try:
            path=self.home/'hanzscan-data/.orbis-folders.json'
            cfg=json.loads(self.conf.read_text()) if self.conf.exists() else {}
            db=json.loads(path.read_text()) if path.exists() else {}
            custom=list(dict.fromkeys(k for k in [*cfg.get('custom',[]),*db.get('names',{})]
                                      if isinstance(k,str) and re.fullmatch('p[a-f0-9]{8}',k)))
            key=cfg.get('project','garden')
            if key not in [*PROJECTS,*custom]:key='solo'
            self.folder_names=db.get('names',{})
            self.folder_moves=db.get('moves',{})
        except (ValueError,TypeError,AttributeError,OSError):return
        previous=self.cfg['project']
        if self.page=='projects':
            before=[*PROJECTS,*self.cfg['custom'], '+','back']
            after=[*PROJECTS,*custom,'+','back']
            cursor=before[self.pos['projects']]
            if cursor==previous:cursor=key
            self.pos['projects']=after.index(cursor if cursor in after else key)
        self.cfg.update(project=key,custom=custom)
        if previous!=key:
            if self.page in ('archive','record'):self.page='home'
            if self.page in ('count','field','saved') or (self.page=='question' and self.action in ('start','series')):
                self.notify('Projekt změněn. Potvrď nový start.')
            self.series=False
    def save(self,select=False):
        import fcntl
        self.conf.parent.mkdir(parents=True,exist_ok=True)
        with self.conf.with_suffix('.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            latest=json.loads(self.conf.read_text()) if self.conf.exists() else {}
            data=dict(latest,**self.cfg)
            if not self.demo:
                data['custom']=list(dict.fromkeys([*latest.get('custom',[]),*self.cfg['custom']]))
                if not select:data['project']=latest.get('project','garden')
            with tempfile.NamedTemporaryFile('w',dir=self.conf.parent,delete=False) as t:
                json.dump(data,t)
                t.flush()
                os.fsync(t.fileno())
            os.replace(t.name,self.conf)
        self.refresh_projects()
    def notify(self,msg,title='Pozor'):
        print(msg,flush=True)
        self.note=dict(title=title,detail=str(msg)[:28],note=str(msg)[28:61],color=Y)
        self.page='status';self.series=False
    def load(self):
        self.items=self.api.call('web')
        names=[n for n,p in self.items]
        self.sel=names.index(self.cfg['profile']) if self.cfg['profile'] in names else next((i for i,(_,p) in enumerate(self.items) if p['passes']==1),0)
        self.pos['profiles']=self.sel
    def accept(self,s,t):
        self.s=s
        if s['state'] in busy:
            if self.page!='run' and not self.own:self.series=False
            self.page='run';return
        if self.page=='run' or self.own:
            if s.get('operation')=='ramp_test':
                self.own=self.series=False;self.page='status'
                ok=s['state']=='complete' and s.get('hold')
                self.note=dict(title='Test dokončen' if ok else 'Test zastaven',
                               detail='45°  ·  HOLD' if ok else s.get('error') or 'Ověř pohon',
                               note='Bez skenu · bez přenosu',color=M if ok else Y,motor=True)
                return
            success=self.own and self.series and s['state']=='complete' and s.get('scan_status')=='complete' and s.get('export')
            self.own=False;self.note=result(s);self.page='status'
            if success:
                if not self.demo and re.fullmatch(r'\d{8}T\d{6}Z-[a-f0-9]{8}',s.get('scan') or ''):
                    try:
                        log=self.conf.parent/'stations.jsonl'
                        log.parent.mkdir(parents=True,exist_ok=True)
                        with log.open('a') as f:
                            print(json.dumps(dict(scan=s['scan'],series=self.batch,station=self.station,profile=self.items[self.sel][0])),file=f)
                    except OSError as exc:print(exc,flush=True)
                self.saved_at=t;self.page='saved';self.station+=1
            else:self.series=False
    def stop(self,t):
        self.series=False;self.own=False
        try:self.accept(self.api.call('stop',{}),t)
        except Exception as exc:
            self.failure=True;self.notify('Vypni VMOT! '+str(exc),'STOP nepotvrzen')
    def warning(self):
        if reason(self.s):return reason(self.s)
        a=self.s.get('level')
        if not a:return 'Chybí IMU'
        if not a.get('stable'):return 'Nestabilní'
        if max(abs(a['roll']),abs(a['pitch']))>self.cfg['tolerance']:return 'Vyrovnej skener'
        return ''
    def tick(self,t):
        if t>=self.next_poll:
            self.refresh_projects()
            try:self.accept(self.api.call('heartbeat',{}) if self.own else self.api.call(),t)
            except Exception:
                self.s={}
                if self.own:self.stop(t)
                elif self.page in ('field','count','question','run','saved'):self.notify('Ztráta spojení. Ověř pohon!')
            self.next_poll=t+(.17 if self.page in ('level','field','count') else .4)
        if self.page=='question' and self.action in ('start','series') and reason(self.s):
            self.notify(reason(self.s),'Start zrušen')
        if self.page=='saved' and not self.down and t-self.saved_at>=2:
            self.page='field';self.field_ready=t+.5
        if self.page=='count':
            err=self.warning() if self.series else reason(self.s)
            if err:self.notify(err,'Start zrušen')
            elif t>=self.deadline:
                try:
                    self.accept(self.api.call(),t)
                    if self.page!='count':return
                    err=self.warning() if self.series else reason(self.s)
                    if err:self.notify(err,'Start zrušen');return
                    mode=self.cfg['start_mode']
                    if mode!='standard' and not self.s.get('soft_start') and not self.demo:
                        self.notify('Aktualizuj server ORBIS');return
                    self.own=True;self.page='run'
                    self.accept(self.api.call('sweep',dict(self.items[self.sel][1],start_mode=mode,orbis_project=self.cfg['project'])),t)
                    self.next_poll=0
                except ValueError as exc:
                    self.own=False;self.notify(exc)
                except Exception:
                    if self.own:self.stop(t)
                    else:self.notify('Server nedostupný')
    def entries(self):
        p=self.page;c=self.cfg
        label=self.project_name(c['project'])
        if p=='projects':
            names=[('● ' if k==c['project'] else '')+self.project_name(k) for k in [*PROJECTS,*c['custom']]]
            return 'PROJEKTY',names+['+ Nový projekt','Zpět'],'Platí i po vypnutí'
        if p=='home':return 'HLAVNÍ MENU',[MENU[0],'Projekt · '+label,*MENU[1:]],reason(self.s) or 'Připraveno  ·  360°'
        if p=='scan':
            name,b=self.items[self.sel]
            return name,['Terénní série' if c['field'] else 'Spustit sken','Změnit profil','Vodováha','Odklad   '+str(c['delay'])+' s','Zpět'],'Projekt · '+label
        if p=='profiles':
            i=self.pos[p]
            return 'PROFILY TOČNY',[n for n,_ in self.items]+['Zpět'],desc(self.items[i][1],c['start_mode']) if i<len(self.items) else 'Zpět'
        if p=='settings':
            return 'NASTAVENÍ',['Terén   '+('zapnutý' if c['field'] else 'vypnutý'),'Odklad   '+str(c['delay'])+' s','Tolerance   '+str(c['tolerance'])+'°','Směr   '+('opačný' if c['reverse'] else 'běžný'),'Kalibrace IMU',('Uvolnit hlavu' if self.s.get('hold') else 'Zapnout HOLD') if 'hold' in self.s else 'HOLD nedostupný','Rozjezd · '+LABELS[MODES.index(c['start_mode'])],'Test rozjezdu · 45°','Zpět'],'Stiskem změnit'
        if p=='ramp':
            items=[('●  ' if c['start_mode']==key else '    ')+label for key,label in zip(MODES,LABELS)]
            return 'ROZJEZD',items+['Zpět'],('Původní nastavení','S-křivka · 1 200 µkroků','S-křivka · 1 500 µkroků','Beze změny')[self.pos[p]]
        if p=='archive':return 'SKENY · '+label,[r[0] for r in self.records]+['Zpět'],f'{len(self.records)} uložených na Pi'
        if p=='system':return 'SYSTÉM',['Informace','Restart panelu','Zpět'],PANEL
    def ask(self,action):
        self.action=action;self.yes=False;self.page='question'
    def back(self):
        self.series=False;self.down=None
        if self.page=='status' and self.note.get('motor'):
            self.page='settings';self.pos['settings']=6;return
        if self.page in ('level','profiles'):
            self.page='scan' if getattr(self,'from_scan',False) else 'home';return
        self.page={'ramp':'settings','record':'archive','about':'system','question':'home','count':'scan','field':'scan','saved':'scan'}.get(self.page,'home')
    def event(self,e,t):
        if e=='press':
            if self.page=='run':
                self.down=None
                if self.s.get('state')=='running':self.stop(t)
            elif self.page=='count':
                self.down=None;self.back()
            else:self.down=(t,self.page)
            return
        if e=='release':
            down=self.down;self.down=None
            if not down or down[1]!=self.page:return
            if t-down[0]>=1:
                if t-down[0]>=3:
                    self.series=False;self.page='home';self.pos['home']=0
                else:self.back()
                return
            try:self.click(t)
            except Exception as exc:self.notify(exc)
            return
        if self.down is not None:return
        if self.cfg['reverse']:e=-e
        if self.page=='question':self.yes=e>0
        elif self.entries():self.pos[self.page]=(self.pos[self.page]+e)%len(self.entries()[1])
    def click(self,t):
        p=self.page;i=self.pos[p];c=self.cfg
        if p=='home':
            self.from_scan=False
            if i==1:
                self.refresh_projects()
                self.page='projects';self.pos['projects']=[*PROJECTS,*c['custom']].index(c['project']);return
            if i>1:i-=1
            if i in (0,2):self.load();self.pos['scan']=0
            if i==3:
                self.refresh_projects()
                self.records=[]
                for stamp,meta,size in archive(self.home/'hanzscan-data'):
                    if meta['id'] in self.folder_moves:meta['orbis_project']=self.folder_moves[meta['id']][0]
                    if meta.get('orbis_project','garden')==c['project']:self.records.append((stamp,meta,size))
                self.pos['archive']=0
            self.page=['scan','level','profiles','archive','net','hw','settings','system'][i]
        elif p=='projects':
            keys=[*PROJECTS,*c['custom']]
            if i>len(keys):self.back();return
            old=c.copy()
            if i==len(keys):
                key='p'+secrets.token_hex(4)
                c['custom']=[*c['custom'],key]
            else:key=keys[i]
            c['project']=key
            try:self.save(select=True)
            except OSError:
                self.cfg=old
                raise
            self.series=False;self.page='home';self.pos['home']=0
        elif p=='profiles' and i<len(self.items):
            self.sel=i;c['profile']=self.items[i][0];self.save()
            self.pos['scan']=0;self.page='scan'
        elif p=='scan' and i==0:
            if reason(self.s):self.notify(reason(self.s));return
            self.ask('series' if c['field'] else 'start')
        elif p=='scan' and i in (1,2):
            self.from_scan=True;self.pos['profiles']=self.sel;self.page='profiles' if i==1 else 'level'
        elif (p=='scan' and i==3) or (p=='settings' and i==1):
            values=[0,3,5,10];c['delay']=values[(values.index(c['delay'])+1)%4];self.save()
        elif p=='settings' and i==7:
            if not self.s.get('ramp_test'):self.notify('Vyžaduje server 1.2.5');return
            if not self.s.get('hold'):self.notify('Nejdřív zapni HOLD');return
            self.ask('motor')
        elif p=='settings' and i==6:
            self.pos['ramp']=MODES.index(c['start_mode']);self.page='ramp'
        elif p=='ramp' and i<3:
            old=c['start_mode'];c['start_mode']=MODES[i]
            try:self.save()
            except OSError:
                c['start_mode']=old
                raise
            self.page='settings'
        elif p=='settings' and i==5:
            if 'hold' not in self.s:self.notify('Spusť server s HOLD');return
            self.ask('free' if self.s['hold'] else 'hold')
        elif p=='settings' and i<5:
            if i==4:self.ask('level');return
            if i==2:
                values=[.3,.5,1.];c['tolerance']=values[(values.index(c['tolerance'])+1)%3]
            else:
                k='field' if i==0 else 'reverse';c[k]=not c[k]
            self.save()
        elif p=='archive' and i<len(self.records):self.page='record'
        elif p=='system' and i==0:self.page='about'
        elif p=='system' and i==1:self.ask('restart')
        elif p=='question':
            if not self.yes:
                self.page={'start':'scan','series':'scan','level':'settings','hold':'settings','free':'settings','motor':'settings','restart':'system'}[self.action];return
            if self.action=='motor':
                self.series=False;self.own=True;self.page='run'
                try:
                    self.accept(self.api.call('ramp-test',dict(confirmed=True,start_mode=c['start_mode'])),t)
                    self.next_poll=0
                except ValueError as exc:
                    self.own=False;self.notify(exc)
                except Exception:
                    self.stop(t)
                return
            if self.action in ('hold','free'):
                self.accept(self.api.call('hold',dict(enabled=self.action=='hold',confirmed=True)),t)
                if self.page!='run':self.page='settings'
                return
            if self.action=='restart':self.restart=True;return
            if self.action=='level':
                if not (self.s.get('level') or {}).get('stable'):raise ValueError('IMU není stabilní')
                self.accept(self.api.call('level',dict(confirmed=True,reset=False)),t)
                if self.page!='run':self.page='level'
                return
            if reason(self.s):raise ValueError(reason(self.s))
            self.series=self.action=='series';self.station=1;self.batch=secrets.token_hex(4)
            if self.series:self.page='field';self.field_ready=t+.5
            else:self.count(t)
        elif p=='field':
            if not self.warning() and t>=self.field_ready:self.count(t)
        elif p in ('run','count','saved'):return
        else:self.back()
    def count(self,t):
        self.page='count';self.deadline=t+self.cfg['delay']
    def frame(self,netinfo,t):
        s=dict(self.s,**netinfo,demo=self.demo);p=self.page;entry=self.entries()
        if entry:
            heading,items,footer=entry
            s.update(heading=heading,items=items,footer=footer,idx=self.pos[p])
        elif p=='question':
            action=self.action
            if action in ('start','series'):
                name,b=self.items[self.sel]
                s.update(title=self.project_name(self.cfg['project']),lines=['Volná dráha 360°?','Nula a kabely ověřeny?',desc(b,self.cfg['start_mode'])],action='Přejít na vodováhu' if action=='series' else 'Potvrdit start')
            elif action=='motor':
                s.update(title='Test rozjezdu',lines=[LABELS[MODES.index(self.cfg['start_mode'])],'Volná dráha 45° vpravo?','Bez skenu · bez návratu'],action='Spustit test')
            elif action=='hold':s.update(title='Zapnout HOLD?',lines=['Hlava se může pohnout.','Zkontroluj volnou osu.'],action='Držet hlavu')
            elif action=='free':s.update(title='Uvolnit hlavu?',lines=['Podepři hlavu.','Osa se může protočit.'],action='Uvolnit')
            elif action=='level':s.update(title='Kalibrace IMU',lines=['Polož na rovný podklad.','Přepíšeš uloženou nulu.'],action='Uložit nulu')
            else:s.update(title='Restart panelu',lines=['Obnovit ovládání LCD?'],action='Restartovat')
            s['yes']=self.yes
        elif p in ('level','field'):
            a=s.get('level')
            if a:s.update(tilt=(a['roll'],a['pitch']))
            s['tolerance']=self.cfg['tolerance']
            if p=='field':s.update(name=self.project_name(self.cfg['project']),warning=self.warning(),station=self.station,delay=self.cfg['delay'])
        elif p=='count':
            left=max(0,self.deadline-t)
            s.update(name=self.project_name(self.cfg['project']),seconds=math.ceil(left),progress=1-min(1,left/max(1,self.cfg['delay'])))
        elif p=='run':
            left=(s.get('sweep') or {}).get('remaining_s')
            s['eta']=s.get('processing') or {'saving':'Ukládám','stopping':'Zastavuji'}.get(s.get('state')) or (f'Zbývá {int(left)//60}:{int(left)%60:02}' if left!=None else 'Měření')
            if s.get('operation')=='ramp_test' and s.get('state')=='running':
                s['eta']='Rozjezd' if s['pulses']*2<s['requested_pulses'] else 'Zpomaluji'
            if self.failure:s['eta']='STOP nepotvrzen! VMOT!'
        elif p=='status':
            s.update(self.note)
            if self.demo and s['title']=='Uloženo na Pi':s['title']='Konec ukázky'
        elif p=='saved':
            p='info';s.update(title='Konec ukázky' if self.demo else 'Uloženo na Pi',rows=[('Stanoviště',self.station-1),('Bodů',s.get('points',0)),('Profil',self.items[self.sel][0])],footer='Další stanoviště →')
        elif p=='record':
            stamp,a,mb=self.records[self.pos['archive']];p='info'
            s.update(title=stamp,rows=[('Bodů',a.get('points','—')),('Průjezdy',a.get('passes','—')),('Filtr',a.get('filter_mode','—')),('PLY',f'{mb:.1f} MiB'),('Projekt',self.project_name(a.get('orbis_project','garden')))],footer=a['id'])
        elif p=='about':
            p='info';s.update(title='ORBIS  ·  3D LiDAR',rows=[('Panel',VERSION),('Server',s.get('state','—')),('STEP',s.get('step_engine','—')),('Kroků / ot.',s.get('steps_per_rev','—')),('SPI','0 / CE0')],footer='HanzZillion')
        if (self.down and self.down[1]==self.page and t-self.down[0]>=.25
                and self.page not in ('run','count') and not self.failure):
            s['held']=t-self.down[0]
        return draw(p,s)

DEMO_ITEMS=[('Dřevo · zkouška', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 6, 'direction': 'right', 'background': False, 'registration_only': False, 'ramp': 800, 'high_density': True, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'outdoor', 'voxel_mm': 5, 'hd_speed': 50}), ('Dřevo · detail', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 24, 'direction': 'right', 'background': False, 'registration_only': False, 'ramp': 800, 'high_density': True, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'outdoor', 'voxel_mm': 5, 'hd_speed': 50}), ('Strom', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 18, 'direction': 'right', 'background': False, 'registration_only': False, 'ramp': 800, 'high_density': True, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'outdoor', 'voxel_mm': 10, 'hd_speed': 75}), ('Pozemek', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 12, 'direction': 'right', 'background': False, 'registration_only': False, 'ramp': 800, 'high_density': True, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'outdoor', 'voxel_mm': 10, 'hd_speed': 100}), ('Test · 1×', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 1, 'direction': 'right', 'background': False, 'registration_only': False, 'ramp': 800, 'high_density': False, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'voxel', 'voxel_mm': 5, 'min_pps': 100, 'max_pps': 350}), ('Rychlý · 3×', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 3, 'direction': 'right', 'background': False, 'registration_only': False, 'ramp': 800, 'high_density': False, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'voxel', 'voxel_mm': 5, 'min_pps': 100, 'max_pps': 350}), ('Dílna · 6×', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 6, 'direction': 'right', 'background': False, 'registration_only': False, 'ramp': 800, 'high_density': True, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'voxel', 'voxel_mm': 5, 'hd_speed': 100}), ('Detail · 12×', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 12, 'direction': 'right', 'background': False, 'registration_only': False, 'ramp': 800, 'high_density': True, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'voxel', 'voxel_mm': 5, 'hd_speed': 50}), ('Spojovací · 4×', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 4, 'direction': 'right', 'background': False, 'registration_only': True, 'ramp': 800, 'high_density': False, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'voxel', 'voxel_mm': 5, 'min_pps': 100, 'max_pps': 350}), ('Zlatý střed · 20×', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 20, 'direction': 'right', 'background': False, 'registration_only': False, 'ramp': 800, 'high_density': True, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'voxel', 'voxel_mm': 5, 'hd_speed': 100}), ('Maximum Indoor', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 50, 'direction': 'right', 'background': False, 'registration_only': False, 'ramp': 800, 'high_density': True, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'voxel', 'voxel_mm': 3, 'hd_speed': 50}), ('Maximum Outdoor', {'orbis_hub': True, 'one_way': True, 'confirmed': True, 'arc': 360, 'passes': 50, 'direction': 'right', 'background': False, 'registration_only': False, 'ramp': 800, 'high_density': True, 'align': True, 'mirror_y': True, 'flip_z': True, 'color_mode': 'height', 'filter_mode': 'outdoor', 'voxel_mm': 10, 'hd_speed': 50})]
class Demo:
    def __init__(self):
        self.state=dict(state='idle',motion=True,turntable_available=True,step_engine='C',
          level=dict(roll=.2,pitch=-.1,stable=True,calibrated=True),gpio={'ok':True},lidar=True,rpm=312.,frames=1307)
    def call(self,path='status',body=None):
        s=self.state
        s.setdefault('hold',True)
        if path=='hold':self.hold_pref=s['hold']=body['enabled']
        if path=='stop':self.hold_pref=False
        if path in ('sweep','stop'):s['hold']=False
        if path=='web':return DEMO_ITEMS
        if path=='stop':s.update(state='stopped',scan_status='stopped',export=False)
        if path=='sweep':
            self.begin=now()
            s.update(state='running',requested_pulses=3200*body['passes'],passes_requested=body['passes'],scan='DEMO',export=False)
        if s['state']=='running':
            f=min(1,(now()-self.begin)/12)
            s.update(pulses=int(f*s['requested_pulses']),passes=int(f*s['passes_requested']),points=int(120000*f),sweep=dict(remaining_s=12*(1-f)))
            if f>=1:s.update(state='complete',scan_status='complete',export=True,hold=getattr(self,'hold_pref',True))
        return s.copy()

def try_lock(f):
    import fcntl
    try:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False

def panel_waiting(f):
    import fcntl
    if not try_lock(f):return True
    fcntl.flock(f,fcntl.LOCK_UN)
    return False

def lcd_files():
    root=Path.home()/'.local/lib/orbis'
    root.mkdir(parents=True,exist_ok=True)
    return root/'.lcd.lock',root/'.panel.lock'

def splash():
    # The panel takes priority, even if systemd schedules it first.
    device,request=lcd_files()
    start=now()
    with device.open('a') as owner,request.open('a') as panel:
        if not try_lock(owner):return
        while not panel_waiting(panel):
            if now()-start>=15:raise TimeoutError('SPI/GPIO nedostupné')
            if all(os.access(p,os.R_OK|os.W_OK) for p in ('/dev/spidev0.0','/dev/gpiochip0')):break
            time.sleep(.08)
        else:return
        lcd=LCD()
        try:
            print('ORBIS splash',VERSION,flush=True)
            while not panel_waiting(panel) and now()-start<45:
                lcd.show(draw('logo',{},now()-start))
                time.sleep(.045)
        finally:lcd.close()

def startup_frame(status,elapsed):
    if elapsed<1.6:return draw('logo',{},elapsed)
    if elapsed<3.6 or (not status.get('state') and elapsed<6):
        if not status.get('state'):return draw('logo',{},elapsed)
        return draw('hw',status,elapsed)

def main(demo=False):
    import fcntl
    device,request=lcd_files()
    with request.open('a') as panel,device.open('a') as owner:
        fcntl.flock(panel,fcntl.LOCK_EX)
        fcntl.flock(owner,fcntl.LOCK_EX)
        return run_panel(demo)

def run_panel(demo):
    from gpiozero import RotaryEncoder,Button
    from gpiozero.pins.lgpio import LGPIOFactory
    for cmd in Path('/proc').glob('[0-9]*/cmdline'):
        try:args=cmd.read_bytes().split(b'\0')
        except OSError:continue
        if any(a.endswith((b'rpi_scan_server.py',b'orbis_scan_server.py',b'orbis_hold_server.py',b'orbis_hub_hold_server.py')) for a in args) and ({b'--rgb',b'--limits'}&set(args)):
            sys.exit('Konflikt GPIO – server musí běžet bez --rgb a --limits.')
    factory=LGPIOFactory(chip=0)
    enc=RotaryEncoder(16,20,max_steps=0,pin_factory=factory)
    btn=Button(21,pull_up=True,bounce_time=.05,pin_factory=factory)
    lcd=LCD();api=Demo() if demo else API();netinfo={};events=queue.Queue()
    threading.Thread(target=net,args=(netinfo,),daemon=True).start()
    ui=Panel(api,Path.home());start=now()
    def send(e):events.put((e,now()))
    try:
        btn.when_pressed=lambda:send('press')
        btn.when_released=lambda:send('release')
        enc.when_rotated_clockwise=lambda:send(1)
        enc.when_rotated_counter_clockwise=lambda:send(-1)
        while not ui.restart:
            t=now()
            if ui.page=='count':
                while not events.empty():ui.event(*events.get())
            ui.tick(t)
            while not events.empty():ui.event(*events.get())
            t=now()
            if ui.page!='home' or ui.down or ui.pos['home']:start=-10
            im=startup_frame(dict(ui.s,**netinfo),t-start) if t-start<6 else None
            if im is None:im=ui.frame(netinfo,t)
            lcd.show(im);time.sleep(.03)
    finally:
        if ui.own:ui.stop(now())
        btn.close();enc.close();factory.close();lcd.close()
    return True

HOLD_METHODS="""    # One worker owns ENABLE, STEP and DIR from idle HOLD through motion.
    def keep_idle(self):
        m=self.motor
        if not m.safe() or not m.enabled.value or m.stop_flag.value:
            raise RuntimeError("Motor není připraven pro HOLD")
        token=self.hold_token=object()
        m.pin_state=dict(ok=True,summary="HOLD • EN LOW / STEP LOW")
        def heartbeat():
            while True:
                time.sleep(.15)
                with self.lock:
                    if token is not self.hold_token:return
                    if not m.safe() or not m.enabled.value or m.stop_flag.value:
                        self.hold_token=None
                        self.hold_wanted=False
                        self.error="HOLD přerušen"
                        try:m.off()
                        except Exception as exc:self.error=str(exc)
                        self.state="error"
                        return
        threading.Thread(target=heartbeat,daemon=True,name="idle-hold").start()

    def change_hold(self,enabled):
        with self.lock:
            if self.job or self.closing or type(enabled) is not bool or not self.motor:
                raise ValueError("HOLD lze změnit pouze v klidu")
            if not enabled:
                self.hold_token=None
                self.hold_wanted=False
                self.motor.off()
                return
            if self.hold_token is not None:return
            try:
                self.motor.on()
                self.keep_idle()
                self.hold_wanted=True
            except BaseException:
                self.end_hold()
                raise

    def begin_motion(self):
        # Caller holds the same lock as STOP. Never restart a failed worker.
        m=self.motor
        if self.hold_token is None:
            if self.hold_wanted:raise RuntimeError("HOLD není připraven")
            m.on()
            return
        self.hold_token=None
        if not m.safe() or not m.enabled.value or m.stop_flag.value:
            raise RuntimeError("Ztráta HOLD")
        m.pipe.send(("prepare",m.args))
        if not m.pipe.poll(.5):raise RuntimeError("Motor neodpovídá")
        status,msg=m.pipe.recv()
        if status!="ok" or not m.safe():raise RuntimeError(msg or "Motor není připraven")
        m.max_beat_gap_ms=0
        m.control_peaks={}
        m.pin_state=dict(ok=False,summary="EN aktivní • proces motoru")

    def end_hold(self):
        self.hold_token=None
        self.hold_wanted=False
        if self.motor:self.motor.off()

    def after_motion(self,status):
        with self.lock:
            if status=="complete" and not self.cancel.is_set() and not self.closing and self.hold_wanted:
                try:self.keep_idle()
                except BaseException:
                    self.end_hold()
                    raise
            else:self.end_hold()

"""
def add_hold(s):
    def edit(old,new,n=1):
        nonlocal s
        if s.count(old)!=n:raise SystemExit('Odlišný server – HOLD nebyl vytvořen: '+old[:38])
        s=s.replace(old,new)
    edit('            if command=="move":','''            if command=="prepare":
                guard()
                if step_engine(args)!=step_engine(value) or args.limits!=value.limits:
                    raise RuntimeError("Změna pohonu za běhu")
                args=motor.args=value
                pulses.value=passes.value=motor.pulses=0
                history.reset()
                history.record(0)
            elif command=="move":''')
    edit('    """One process per motion job. Own GPIO only while the job is active."""','    """Own motor lines throughout HOLD and motion."""')
    edit('    """Job-scoped GPIO worker. Idle/STOP always run pinctrl in the parent."""','    """STOP releases the motor worker and parks GPIO."""')
    edit('class Controller:\n','class Controller:\n'+HOLD_METHODS)
    edit('        self.closing = False','        self.closing = False\n        self.hold_token=None\n        self.hold_wanted=False')
    edit('info=dict(**self.sensors.status(),','info=dict(**self.sensors.status(),hold=self.hold_token is not None,continuous_hold=True,soft_start=True,ramp_test=True,')
    edit('                self.motor.en.on()', '                self.begin_motion()',2)
    edit('            self.zero_owner = None\n            self.cancel.set()', '            self.zero_owner = None\n            self.cancel.set()\n            self.hold_wanted=False')
    edit('                    self.motor.off()\n                except Exception as exc:\n                    failure', '                    self.end_hold()\n                except Exception as exc:\n                    failure')
    edit('            try:\n                self.motor.off()\n            except Exception as exc:', '            try:\n                self.after_motion(status)\n            except Exception as exc:',2)
    for line in ['self.state,self.error,self.angle = status,error,None','self.state,self.error,self.angle=status,error,None']:
        edit('                '+line,'''                if status!="complete" or self.cancel.is_set():
                    try:self.after_motion("error")
                    except Exception as exc:status,error="error",str(exc)
                '''+line)
    edit('                if self.path=="/api/level":','''                if self.path=="/api/ramp-test":
                    if self.client_address[0]!="127.0.0.1" or type(data.get("seq")) is not int:
                        raise ValueError("Test je dostupný jen z panelu")
                    ctrl.start(session,"ramp_test",data)
                elif self.path=="/api/hold":
                    if self.client_address[0]!="127.0.0.1" or data.get("confirmed") is not True:
                        raise ValueError("Pouze panel na skeneru")
                    try:
                        with ctrl.lock:
                            ctrl.check_sequence(session,data.get("seq"))
                            ctrl.change_hold(data.get("enabled"))
                    except Exception as exc:raise ValueError("HOLD: "+str(exc)) from exc
                elif self.path=="/api/level":''')
    edit('        server.serve_forever()', '''        if motor and not a.limits:
            ctrl.change_hold(True)
        server.serve_forever()''')
    edit('        self.meta = dict(meta,id=self.path.name,status="partial",slices=0,points=0)', """        self.meta = dict(meta,id=self.path.name,status="partial",slices=0,points=0)
        # Freeze the selection before the first write, including web starts.
        import re as project_re
        from pathlib import Path as ProjectPath
        try:
            project=json.loads((ProjectPath.home()/'.config/orbis/panel.json').read_text()).get('project','garden')
            if not isinstance(project,str) or not project_re.fullmatch('garden|dum|dilna|les|solo|p[a-f0-9]{8}',project):project='solo'
        except FileNotFoundError:project='garden'
        except (ValueError,OSError,AttributeError):project='solo'
        self.meta['orbis_project']=meta.get('orbis_project') or project""")
    edit('class ScanFile:',r'''
def web_projects(root, request):
    """Logical folders. Neither the archive paths nor completed metadata change."""
    import json, os, re, secrets, tempfile, unicodedata, fcntl
    from pathlib import Path
    root=Path(root)
    config=Path.home()/'.config/orbis/panel.json'
    panel=json.loads(config.read_text()) if config.exists() else {}
    names={'garden':'Zahrada','dum':'Dům','dilna':'Dílna','les':'Les','solo':'Samostatný sken'}
    path=root/'.orbis-folders.json'
    def known(key):
        if isinstance(key,str) and re.fullmatch('p[a-f0-9]{8}',key):
            names.setdefault(key,'Projekt '+key[1:].upper())
        return key if isinstance(key,str) and key in names else 'solo'
    for key in panel.get('custom',[]):known(key)
    default=known(panel.get('project','garden'))
    with (root/'.orbis-folders.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        db=json.loads(path.read_text()) if path.exists() else {'names':{},'moves':{}}
        names.update(db['names'])
        op=request.get('action','list')
        key=request.get('project')
        if op=='current':return dict(names=names,default=default)
        if op=='start':
            if not isinstance(key,str) or key not in names:raise ValueError('Vyber platný projekt')
            if key!=default:raise ValueError('Projekt se změnil. Zkontroluj výběr a potvrď start znovu.')
            return key
        records=[]
        for folder in sorted(root.iterdir(),reverse=True):
            sid=folder.name
            if not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}',sid) or folder.is_symlink():continue
            meta=folder/'metadata.json'
            if meta.is_symlink() or not (folder/'scan.ply').is_file():continue
            try:row=json.loads(meta.read_text())
            except (OSError,ValueError):continue
            if not isinstance(row,dict) or row.get('id')!=sid or row.get('status')!='complete' or row.get('processing'):continue
            fixed=sid[:16]<='20261225T072652Z'
            src=db['moves'].get(sid,[row.get('orbis_project','garden')])[0]
            if not isinstance(src,str) or (src not in names and not re.fullmatch('p[a-f0-9]{8}',src)):src='solo'
            records.append(dict(id=sid,project='garden' if fixed else src,fixed=fixed))
        if op=='select':
            if not isinstance(key,str) or key not in names:raise ValueError('Neplatný projekt')
        elif op=='create':
            label=request.get('name')
            if not isinstance(label,str):raise ValueError('Vyplň název')
            label=unicodedata.normalize('NFC',' '.join(label.split()))
            if not 1<=len(label)<=40 or not label.isprintable() or label in ('.','..') or any(ch in label for ch in '/\\<>'):
                raise ValueError('Zadej 1–40 znaků bez lomítek a závorek < >')
            if label.casefold() in {v.casefold() for v in names.values()}:raise ValueError('Projekt už existuje')
            if len(db['names'])>=256:raise ValueError('Dosažen limit 256 složek')
            key='p'+secrets.token_hex(4)
            while key in names:key='p'+secrets.token_hex(4)
            names[key]=db['names'][key]=label
        elif op=='move':
            item=next((r for r in records if r['id']==request.get('id')),None)
            if not item or item['fixed'] or item['project']!=request.get('source') or not isinstance(key,str) or key not in names or key==item['project']:
                raise ValueError('Záznam nelze přesunout. Obnov archiv.')
            item['project']=key
            db['moves'][item['id']]=[key,secrets.token_hex(12)]
        elif op!='list':raise ValueError('Neznámá akce')
        if op in ('create','move'):
            with tempfile.NamedTemporaryFile('w',dir=root,delete=False) as out:
                json.dump(db,out)
                out.flush()
                os.fsync(out.fileno())
            os.replace(out.name,path)
        if op in ('create','select'):
            config.parent.mkdir(parents=True,exist_ok=True)
            with config.with_suffix('.lock').open('a') as guard:
                fcntl.flock(guard,fcntl.LOCK_EX)
                latest=json.loads(config.read_text()) if config.exists() else {}
                latest['project']=default=key
                latest['custom']=list(dict.fromkeys([*latest.get('custom',[]),*db['names']]))
                with tempfile.NamedTemporaryFile('w',dir=config.parent,delete=False) as out:
                    json.dump(latest,out)
                    out.flush()
                    os.fsync(out.fileno())
                os.replace(out.name,config)
        return dict(names=names,records=records,default=default,selected=key)

class ScanFile:''')
    edit('        settings=job_settings(self.args,data)',"""        settings=job_settings(self.args,data)
        settings.web_project=None
        if kind in ('scan','sweep') and data.get('orbis_project') is not None:
            settings.web_project=web_projects(self.args.data,dict(action='start',project=data['orbis_project']))""")
    edit('dict(gps=gps,level=self.sensors.status()["level"],',
         'dict(orbis_project=getattr(self.settings,"web_project",None),gps=gps,level=self.sensors.status()["level"],',2)
    edit('                if self.path=="/api/heartbeat":',"""                if self.path=="/api/projects":
                    if data.get('action')=='start':raise ValueError('Neznámá akce')
                    self.send(web_projects(ctrl.args.data,data))
                    return
                if self.path=="/api/heartbeat":""")
    edit('class ScanFile:',"""
def compute_available(scan):
    # The status request carries no scan data.
    from http.client import HTTPConnection
    from ipaddress import IPv4Address
    conn=None
    try:
        host=IPv4Address((Path.home()/'.config/orbis/compute-ip').read_text().strip())
        if not host.is_private or host.is_loopback or host.is_link_local:
            return False
        if not 20<=scan.meta["points"]<=25000000 or not 1<=scan.meta["passes"]<=100:
            return False
        if any(not 0<p.stat().st_size<=2*1024**3 for p in (scan.csv,scan.path/'scan.ply')):
            return False
        conn=HTTPConnection(str(host),4001,timeout=1.5)
        conn.request('GET','/api/dashboard/compute/status',headers={'Cache-Control':'no-cache'})
        response=conn.getresponse()
        if response.status!=200:
            return False
        d=json.loads(response.read(4096))
        return (d.get('ready') is True and d.get('backend') in ('CUDA · AUTO','CPU · AUTO')
                and d.get('waiting')==0 and d.get('step') in ('volno','hotovo','chyba'))
    except Exception:
        return False
    finally:
        if conn:
            conn.close()


class ScanFile:""")
    edit('                        for phase in ["Zarovnávám","Barvím",filtering]:',"""
                        phases=["Zarovnávám","Barvím",filtering]
                        if not self.cancel.is_set() and compute_available(scan):
                            scan.meta["compute_post"]="msi-v1"
                            notes.append("Barvení a filtraci převezme MSI po přenosu na HUB2.")
                            phases=[]
                        for phase in phases:""")
    return s

def prepare(root,defer,serial,hold=False):
    root=Path(root).resolve()
    src=root/'hanzscan/scripts/start-rpi-v12.sh'
    if not src.is_file():sys.exit('Chybí '+str(src))
    code=src.read_text()
    if code.count(' --rgb ')!=1 or '--limits' in code or 'rpi_scan_server.py' not in code:
        sys.exit('Odlišný spouštěč, nic neměním.')
    items=profiles((root/'hanzscan/web/rpi.html').read_text())
    target=src.with_name('start-orbis-hub.sh' if defer else 'start-orbis.sh')
    changed=code.replace(' --rgb ',' ')
    if serial=='/dev/serial0':
        target=target.with_name(target.stem+'-uart.sh')
        changed=changed.replace('/dev/ttyUSB0',serial)
    files={}
    if defer:
        backend=root/'hanzscan/tools/rpi_scan_server.py'
        s=backend.read_text()
        for old,new in [
          ('settings.one_way=data.get("one_way",False)','settings.one_way=data.get("one_way",False)\n        settings.orbis_hub=data.get("orbis_hub") is True'),
          ('mode="continuous",passes=0,passes_requested=len(positions),one_way=args.one_way,','mode="continuous",passes=0,passes_requested=len(positions),one_way=args.one_way,\n                orbis_target="hub2" if args.orbis_hub else "local",'),
          ('if status=="complete":\n                        notes=[]','if status=="complete" and not args.orbis_hub:\n                        notes=[]')]:
            if s.count(old)!=1:sys.exit('Jiná verze serveru. Režim HUB2 nepřipraven.')
            s=s.replace(old,new)
        compile(s,str(backend),'exec')
        files[backend.with_name('orbis_scan_server.py')]=s
        changed=changed.replace('rpi_scan_server','orbis_scan_server')
    if hold:
        backend=root/'hanzscan/tools/rpi_scan_server.py'
        body=add_hold(s if defer else backend.read_text())
        name='orbis_hub_hold_server' if defer else 'orbis_hold_server'
        compile(body,str(backend),'exec')
        files={backend.with_name(name+'.py'):body}
        changed=changed.replace('orbis_scan_server' if defer else 'rpi_scan_server',name)
        target=target.with_name(target.stem+'-hold.sh')
    files[target]=changed
    for path,content in files.items():
        if path.exists() and path.read_text()!=content:sys.exit('Jiná verze už existuje: '+str(path))
    for path,content in files.items():
        if not path.exists():
            with path.open('x') as out:out.write(content)
    print(len(items),'profilů •',target)

def boot(root,defer,options,serial,hold=False):
    import shlex
    if os.getuid()==0:sys.exit('Spusť jako uživatel skeneru.')
    root=Path(root).resolve()
    if not options or options[0]!='--verified-360':sys.exit('Vyžaduje potvrzenou volnou točnu --verified-360.')
    if any(not re.fullmatch(r'[-.0-9]+|--(?:verified-360|steps-per-rev|pivot|reverse|dma)',x) for x in options):
        sys.exit('Neplatné volby pohonu.')
    launcher=root/'hanzscan/scripts'/('start-orbis-hub.sh' if defer else 'start-orbis.sh')
    if serial=="/dev/serial0":launcher=launcher.with_name(launcher.stem+"-uart.sh")
    if hold:launcher=launcher.with_name(launcher.stem+'-hold.sh')
    if not re.fullmatch(r'[/a-zA-Z0-9_.-]+',str(root)):sys.exit('Nestandardní cesta repozitáře.')
    base=Path.home()/'.config/systemd/user'
    base.mkdir(parents=True,exist_ok=True)
    lib=Path.home()/'.local/lib/orbis'
    lib.mkdir(parents=True,exist_ok=True)
    files={base/'orbis-panel.service':"""[Unit]
Description=Orbis LCD

[Service]
ExecStart=/usr/bin/python3 %h/.local/lib/orbis/panel.pyz
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
""",base/'orbis-scan.service':f"""[Unit]
Description=Orbis HanzScan server
StartLimitIntervalSec=0

[Service]
Type=forking
PIDFile=%h/hanzscan.pid
ExecStartPre=/usr/bin/test -c {serial}
ExecStart=/bin/bash {launcher} {shlex.join(options)}
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
"""}
    for path,body in files.items():
        if path.exists() and path.read_text()!=body:sys.exit('Existuje jiná služba: '+str(path))
    tmp=lib/'new.pyz'
    with tmp.open('xb') as f:f.write(Path(sys.argv[0]).read_bytes())
    tmp.replace(lib/'panel.pyz')
    for path,body in files.items():
        if not path.exists():
            with path.open('x') as out:out.write(body)
    subprocess.run(['systemctl','--user','daemon-reload'],check=True)
    subprocess.run(['systemctl','--user','enable','orbis-panel.service','orbis-scan.service'],check=True)
    print('Připraveno pro příští start. Pro start bez přihlášení povol linger.')

def preview(web,out):
    items=profiles(Path(web).read_text())
    ui=Panel(API(),Path.home());ui.items=items;ui.sel=3;ui.cfg=DEFAULT.copy()
    ui.s=dict(state='idle',motion=True,gpio={'ok':True},turntable_available=True,step_engine='C',
              level=dict(roll=-.3,pitch=.2,stable=True,calibrated=True),frames=1307,rpm=312.2,lidar=True,scan='scan-0726')
    sheet=Image.new('RGB',(1080,690),'#0a1e2d')
    d=ImageDraw.Draw(sheet);d.text((36,25),'ORBIS    /    Terénní série',font=font(22),fill=M)
    d.text((1044,38),PANEL+'   •   UKÁZKOVÁ DATA',font=font(14),fill=G,anchor='rm')
    mask=Image.new('L',(240,280));ImageDraw.Draw(mask).rounded_rectangle((0,0,239,279),35,255)
    ui.pos['profiles']=3;ui.cfg['field']=True;ui.deadline=3;ui.station=4
    for i,page in enumerate(('home','profiles','scan','field','count','run','saved','net')):
        ui.page=page
        netinfo=dict(online=False)
        if page=='run':ui.s.update(state='running',pulses=24000,requested_pulses=38400,passes=7,passes_requested=12,points=459870,sweep={'remaining_s':146})
        if page=='saved':ui.s.update(state='complete',points=735792);ui.station+=1
        if page=='net':netinfo=dict(online=True,wifi='Zahrada',signal='-61 dBm',dbm=-61,ip='192.0.2.10',free=17.4)
        im=ui.frame(netinfo,0)
        sheet.paste(im,(33+258*(i%4),72+299*(i//4)),mask)
    sheet.save(out)
def install_panel():
    if os.getuid()==0:sys.exit('Spusť jako bird, bez sudo.')
    import spidev,lgpio,gpiozero
    if not os.access('/dev/spidev0.0',os.R_OK|os.W_OK):sys.exit('Chybí přístup ke SPI0 CE0')
    try:
        if API().call().get('state') in busy:sys.exit('Nejdřív dokonči sken.')
    except ConnectionRefusedError:pass
    base=Path.home()/'.config/systemd/user'
    lib=Path.home()/'.local/lib/orbis'
    base.mkdir(parents=True,exist_ok=True)
    lib.mkdir(parents=True,exist_ok=True)
    path=base/'orbis-panel.service'
    if path.exists() and 'ExecStart=/usr/bin/python3 %h/.local/lib/orbis/panel.pyz\n' not in path.read_text():
        sys.exit('Odlišná služba panelu, nic neměním.')
    if not path.exists():
        with path.open('x') as out:out.write("""[Unit]
Description=Orbis LCD

[Service]
ExecStart=/usr/bin/python3 %h/.local/lib/orbis/panel.pyz
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
""")
    target=lib/'panel.pyz'
    if target.exists():shutil.copyfile(target,lib/'previous.pyz')
    with tempfile.NamedTemporaryFile(dir=lib,delete=False) as t:t.write(Path(sys.argv[0]).read_bytes())
    os.replace(t.name,target)
    for cmd in [['daemon-reload'],['enable','orbis-panel.service'],['restart','orbis-panel.service']]:
        subprocess.run(['systemctl','--user',*cmd],check=True)
    time.sleep(2)
    if subprocess.call(['systemctl','--user','is-active','orbis-panel.service']):
        subprocess.run(['journalctl','--user','-u','orbis-panel.service','--no-pager','-n','16'])
        sys.exit('Panel nenaběhl.')
    print(PANEL,'• LCD aktivní. Server a motor beze změny.')

if __name__=='__main__':
    a=argparse.ArgumentParser(description='ORBIS • LCD pro HanzScan V2.13')
    a.add_argument('--version',action='version',version='ORBIS '+PANEL)
    g=a.add_mutually_exclusive_group()
    g.add_argument('--splash',action='store_true')
    g.add_argument('--install-panel',action='store_true')
    g.add_argument('--demo',action='store_true',help='LCD a enkodér bez příkazů na server')
    g.add_argument('--prepare',metavar='REPO')
    g.add_argument('--preview',nargs=2,metavar=('HTML','PNG'))
    a.add_argument('--defer',action='store_true',help='Připravit variantu serveru pro zpracování na HUB2')
    a.add_argument('--boot',nargs=argparse.REMAINDER)
    a.add_argument('--serial',choices=['/dev/ttyUSB0','/dev/serial0'],default='/dev/ttyUSB0')
    a.add_argument('--hold',action='store_true',help='Vytvořit server s automatickým držením v klidu')
    opts=a.parse_args()
    if opts.hold and not opts.prepare:a.error('--hold vyžaduje --prepare')
    if not opts.prepare and opts.serial!='/dev/ttyUSB0':a.error('--serial patří k --prepare')
    if opts.boot is not None and not opts.prepare:a.error('--boot vyžaduje --prepare')
    if opts.defer and not opts.prepare:a.error('--defer vyžaduje --prepare')
    if opts.prepare:
        prepare(opts.prepare,opts.defer,opts.serial,opts.hold)
        if opts.boot is not None:boot(opts.prepare,opts.defer,opts.boot,opts.serial,opts.hold)
    elif opts.splash:splash()
    elif opts.install_panel:install_panel()
    elif opts.preview:preview(*opts.preview)
    else:
        def finish(*args):raise KeyboardInterrupt
        signal.signal(signal.SIGTERM,finish)
        try:
            if main(opts.demo):os.execv(sys.executable,[sys.executable,*sys.argv])
        except KeyboardInterrupt:pass
