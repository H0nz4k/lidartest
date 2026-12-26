"""Install a private ORBIS shortcut into the existing HUB2 dashboard."""
import argparse
from http.client import HTTPConnection
from pathlib import Path
import os, shutil, subprocess, tempfile, time

SERVER = Path('/opt/hanzhub/dashboard/runtime-abd6f63/dashboard-web.py')
UNIT = 'hanzhub-dashboard2.service'
MARK = '# ORBIS domain 2'
ROUTES = '''
        # ORBIS domain 2
        if calendar_path in ('/lidar','/lidar/'):
            self.send_response(302)
            self.send_header('Location','/living-glass/?orbis=1#lidar')
            self.send_header('Cache-Control','private, no-store')
            self.send_header('Content-Length','0')
            self.end_headers()
            return
        if calendar_path=='/lidar/zahrada' or calendar_path.startswith('/lidar/zahrada/'):
            from dashboard_birds_access import authorized
            if not authorized(self, controls=True):
                return self.send_content(b'{}','application/json',403)
            import re as patterns
            from pathlib import Path as LocalPath
            base=LocalPath('/var/lib/hanzhub/lidar/.orbis/potree')
            if base.resolve()!=base or not (base/'active').is_file():
                return self.send_content(b'Mapa Potree neni pripravena.','text/plain',404)
            target=calendar_path[len('/lidar/zahrada/'):]
            if target=='status.json':
                file=base/target
                if file.resolve()!=file or not file.is_file():
                    return self.send_content(b'{}','application/json',404)
                return self.send_content(file.read_bytes(),'application/json')
            if not target:
                key=(base/'active').read_text().strip()
                if not patterns.fullmatch('[a-f0-9]{20}',key):
                    return self.send_content(b'{}','application/json',503)
                self.send_response(302)
                self.send_header('Location','/lidar/zahrada/'+key+'/index.html')
                self.send_header('Cache-Control','private, no-store')
                self.send_header('Content-Length','0')
                self.end_headers()
                return
            key,_,name=target.partition('/')
            types={'index.html':'text/html; charset=utf-8','cloud.js':'application/json',
                   'three.txt':'text/plain','potree.txt':'text/plain'}
            types.update({s+'.js':'text/javascript' for s in ('viewer','potree','orbit','three')})
            mime=types.get(name)
            if name=='data/r/r.hrc' or patterns.fullmatch(r'data/r/r[0-7]{0,13}[.]bin',name):
                mime='application/octet-stream'
            if not mime or not patterns.fullmatch('[a-f0-9]{20}',key):
                return self.send_content(b'{}','application/json',404)
            file=base/key/name
            if file.resolve()!=file or not file.is_file():
                return self.send_content(b'{}','application/json',404)
            with file.open('rb') as stream:
                self.send_response(200)
                self.send_header('Content-Type',mime)
                self.send_header('Content-Length',str(file.stat().st_size))
                self.send_header('Cache-Control','private, no-store')
                self.send_header('X-Content-Type-Options','nosniff')
                self.send_header('Referrer-Policy','no-referrer')
                self.end_headers()
                if self.command!='HEAD':
                    import shutil as fileops
                    fileops.copyfileobj(stream,self.wfile,65536)
            return
        if calendar_path == '/api/dashboard/lidar/access':
            from dashboard_birds_access import authorized
            allowed = authorized(self, controls=True)
            return self.send_content(b'{}', 'application/json', 200 if allowed else 403)
        if calendar_path == '/living-glass/' and _orbis_urlsplit(self.path).query == 'orbis=1':
            from dashboard_birds_access import authorized
            if not authorized(self, controls=True):
                return self.send_content((
                    '<!doctype html><html lang="cs"><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width,initial-scale=1">'
                    '<title>LiDAR · Přístup zamítnut</title><h1>LiDAR</h1>'
                    '<p>HUB2 neověřil přístup vlastníka. Zkontroluj účet Cloudflare Access.</p>'
                    '<a href="/lidar">Zkusit znovu</a></html>'
                ).encode(), 'text/html; charset=utf-8', 403)
'''
# Keep the normal dashboard, including its Host checks and template options.
RECOVER = """
    if not lidar and not demo:
        html = html.replace('<head>', '<head><script>'
                'if(location.hash==="#lidar" && location.search!=="?orbis=1")'
                'location.replace("/lidar");'
                'else if(location.hostname==="hanzhub.cz" && !location.search)'
                'fetch("/api/dashboard/lidar/access",{cache:"no-store",redirect:"error"})'
                '.then(r=>{if(r.status===200 && r.headers.get("content-type")==="application/json")'
                'location.replace("/living-glass/?orbis=menu"+location.hash)}).catch(()=>{});'
                '</script>', 1)
"""

V2=ROUTES
V1=V2[:V2.index("            if target=='status.json':")]+V2[V2.index("            if not target:"):]
ROUTES=V2.replace("if base.resolve()!=base or not (base/'active').is_file():","if base.resolve()!=base:").replace(
    "            if target=='status.json':", """            prefix='/lidar/zahrada/'
            if target.startswith('p/'):
                match=patterns.fullmatch('p/(dum|les|dilna|solo|p[a-f0-9]{8})/(.*)',target)
                if not match:return self.send_content(b'{}','application/json',404)
                project,target=match.groups()
                base=base/'p'/project
                prefix+='p/'+project+'/'
                if base.resolve()!=base:return self.send_content(b'{}','application/json',404)
            if target=='status.json':""").replace(
    '            if not target:',"""            if not (base/'active').is_file():
                return self.send_content(b'{}','application/json',404)
            if not target:""").replace("'/lidar/zahrada/'+key","prefix+key")

POST="""
        # ORBIS projects 1
        if self.path=='/lidar/zahrada/move':
            from dashboard_birds_access import authorized
            import fcntl as lockops, re as rx, json as codec, tempfile as temps, os as system
            from pathlib import Path as File
            def reject(code):return self.send_content(b'{}','application/json',code)
            host=self.headers.get('Host')
            if (not authorized(self,controls=True) or not host or self.headers.get_all('Host')!=[host]
                or self.headers.get_all('Origin') not in (['https://'+host],['http://'+host])
                or self.headers.get('Sec-Fetch-Site') not in (None,'same-origin')
                or self.headers.get('Content-Type')!='application/json'
                or self.headers.get('Transfer-Encoding') or self.headers.get('X-Orbis')!='move'):
                return reject(403)
            try:
                lengths=self.headers.get_all('Content-Length')
                if not lengths or len(lengths)!=1 or not 1<=int(lengths[0])<=512:return reject(400)
                body=codec.loads(self.rfile.read(int(lengths[0])))
                k,src,dst=body['id'],body['source'],body['target']
                if not rx.fullmatch('[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}',k) or k[:16]<='20261225T072652Z':return reject(400)
                if src==dst or not all(rx.fullmatch('garden|les|dilna|dum|solo|p[a-f0-9]{8}',v) for v in (src,dst)):return reject(400)
                work=File('/var/lib/hanzhub/lidar/.orbis')
                if work.resolve()!=work:return reject(403)
                with (work/'assign.lock').open('a') as lock:
                    lockops.flock(lock,lockops.LOCK_EX)
                    index=codec.loads((work/'projects.json').read_text())
                    path=work/'assignments.json'
                    data=codec.loads(path.read_text()) if path.exists() else {}
                    if k not in index.get(src,[]) or dst not in index or data.get(k,src)!=src:return reject(409)
                    data[k]=dst
                    with temps.NamedTemporaryFile('w',dir=work,delete=False) as tmp:
                        codec.dump(data,tmp)
                        tmp.flush()
                        system.fsync(tmp.fileno())
                    system.replace(tmp.name,path)
                return reject(202)
            except (TypeError,KeyError,ValueError):return reject(400)
            except OSError:return reject(503)
"""

ICP_POST="""
        # ORBIS stored fits 1
        if self.path=='/lidar/zahrada/fits':
            from dashboard_birds_access import authorized
            import fcntl as flockmod, re as fitrx, json as fitjson, tempfile as fittemp
            import math as fitmath, os as fitos, time as fittime
            from pathlib import Path as FitFile
            def reply(code,obj=None):
                return self.send_content(fitjson.dumps(obj or {}).encode(),'application/json',code)
            fh=self.headers
            host=fh.get('Host')
            if (not authorized(self,controls=True) or not host or fh.get_all('Host')!=[host]
                or fh.get_all('Origin') not in (['https://'+host],['http://'+host])
                or fh.get('Sec-Fetch-Site') not in (None,'same-origin')
                or fh.get_all('Content-Type')!=['application/json'] or fh.get_all('X-Orbis')!=['fits']
                or fh.get_all('Transfer-Encoding')):
                return reply(403)
            def valid(f):
                def num(v):return type(v) in (float,int) and fitmath.isfinite(v) and abs(v)<=1000000
                def vec(v,n):return isinstance(v,list) and len(v)==n and all(map(num,v))
                def crop(c):
                    return (isinstance(c,dict) and set(c)=={'lo','hi','basis'} and vec(c['lo'],3)
                        and vec(c['hi'],3) and isinstance(c['basis'],list) and len(c['basis'])==3
                        and all(vec(row,3) for row in c['basis']))
                if not isinstance(f,dict) or set(f)!=set('name source region sign filters lo hi split T score view amount tint'.split()):return False
                t=f['T']
                return (isinstance(f['name'],str) and 1<=len(f['name'].strip())<=64 and f['name'].isprintable()
                    and fitrx.fullmatch('[0-9]{1,8}-[0-9a-f]{16}',f['source'])
                    and type(f['region']) is int and f['region'] in range(4) and f['sign'] in (-1,1)
                    and isinstance(f['filters'],list) and len(f['filters'])<=40 and all(map(crop,f['filters']))
                    and (f['region'] or f['filters']) and f['split'] in ('half','turn')
                    and type(f['lo']) is int and type(f['hi']) is int and 0<=f['lo']<=f['hi']<10000
                    and isinstance(t,dict) and set(t)==set('csxyz') and all(map(num,t.values()))
                    and abs(t['c']**2+t['s']**2-1)<1e-6 and vec(f['score'],2)
                    and vec(f['view'],7) and f['view'][2]>0 and 1<=f['view'][5]<=13 and 1<=f['view'][6]<=100
                    and type(f['amount']) is int and 0<=f['amount']<=100 and type(f['tint']) is bool)
            try:
                sizes=fh.get_all('Content-Length') or []
                if len(sizes)!=1 or not 1<=int(sizes[0])<=24576:return reply(400)
                request=fitjson.loads(self.rfile.read(int(sizes[0])))
                scan=request['id']
                if not fitrx.fullmatch('[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}',scan):return reply(400)
                save=request['op']=='save'
                if not save and request['op']!='list':return reply(400)
                if save and not valid(request['fit']):return reply(400)
                root=FitFile('/var/lib/hanzhub/lidar')
                ply=root/scan/'scan.ply'
                if ply.resolve()!=ply or not ply.is_file():return reply(404)
                folder=root/'.orbis'/'fits'
                if folder.resolve()!=folder:return reply(403)
                path=folder/(scan+'.json')
                if not save and not path.exists():return reply(200,{'items':[]})
                folder.mkdir(mode=0o700,exist_ok=True)
                with (folder/'.lock').open('a') as lock:
                    flockmod.flock(lock,flockmod.LOCK_EX)
                    if path.is_symlink():return reply(403)
                    items=fitjson.loads(path.read_text()) if path.exists() else []
                    if not isinstance(items,list):return reply(409)
                    if save:
                        if len(items)>=100:return reply(507)
                        items.insert(0,dict(request['fit'],saved=int(fittime.time()),version=len(items)+1))
                        with fittemp.NamedTemporaryFile('w',dir=folder,delete=False) as tmp:
                            fitjson.dump(items,tmp,allow_nan=False)
                            tmp.flush()
                            fitos.fsync(tmp.fileno())
                        fitos.replace(tmp.name,path)
                return reply(201 if save else 200,{'items':items})
            except (TypeError,KeyError,ValueError,OverflowError,RecursionError):return reply(400)
            except OSError:return reply(503)
"""

def patch(source):
    result=patch_get(source)
    if POST not in result:
        anchor='    def do_POST(self):\n'
        if result.count(anchor)==1:
            result=result.replace(anchor,anchor+POST,1)
        elif 'do_POST' in result:raise ValueError('Odlišný POST')
    if POST in result and ICP_POST not in result:
        if '# ORBIS stored fits' in result:raise ValueError('Odlišná verze uložených dopasování')
        result=result.replace(POST,ICP_POST+POST,1)
    compile(result,'dashboard-web.py','exec')
    return result

def patch_get(source):
    if ROUTES not in source:
        for legacy in (V1,V2):
            if legacy in source:
                source=source.replace(legacy,ROUTES,1)
                break
    if '# ORBIS domain 1' in source:
        start='        # ORBIS domain 1'
        end="        if calendar_path == '/api/dashboard/lidar/access'"
        if source.count(start)!=1 or source.count(end)!=1 or 'url=/living-glass/?orbis=1#lidar' not in source:
            raise ValueError('Odlišná starší verze ORBIS')
        a=source.index(start)
        b=source.index(end,a)
        import ast
        if len(ast.parse(__import__('textwrap').dedent(source[a:b])).body)!=1:
            raise ValueError('Další úpravy směrování')
        source=source[:a]+ROUTES[1:ROUTES.index(end)]+source[b:]
        compile(source,'dashboard-web.py','exec')
    if MARK in source:
        if ROUTES not in source:
            raise ValueError('Odlišná instalace ORBIS')
        return source
    import ast
    tree=ast.parse(source)
    def unique(nodes,label):
        if len(nodes)!=1:
            raise ValueError(f'Nelze bezpečně určit {label} ({len(nodes)}). Dashboard ponechán.')
        return nodes[0]
    # The running dashboard is assembled by multiple installers. The spelling
    # of the authorization expression and the navigation links is not an API.
    handlers=[node for cls in tree.body if isinstance(cls,ast.ClassDef)
              for node in cls.body if isinstance(node,ast.FunctionDef)
              and node.name=='do_GET' and node.args.args[0].arg=='self']
    handler=unique(handlers,'obsluhu GET')
    if any(isinstance(n,ast.Constant) and n.value in ('/lidar','/lidar/') for n in ast.walk(handler)):
        raise ValueError('Adresa /lidar už existuje')
    if not any(isinstance(n,ast.Constant) and isinstance(n.value,str) and
               '/living-glass/' in n.value for n in ast.walk(handler)):
        raise ValueError('Chybí cesta dashboardu /living-glass/')
    if 'send_content' not in source:
        raise ValueError('Nepodporovaný server dashboardu')
    lines=source.splitlines(keepends=True)
    first=handler.body[0]
    if first.col_offset!=8:
        raise ValueError('Nestandardní odsazení obsluhy GET')
    lines[first.lineno-1]=('        from urllib.parse import urlsplit as _orbis_urlsplit\n        calendar_path = _orbis_urlsplit(self.path).path\n'
                           +ROUTES+lines[first.lineno-1])
    # Recovery for the old hash link is optional. Leave custom templates alone.
    homes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='living_glass_home']
    if len(homes)==1 and {'lidar','demo'} <= {a.arg for a in homes[0].args.args}:
        end=homes[0].body[-1]
        if isinstance(end,ast.Return) and isinstance(end.value,ast.Call) and any(
                isinstance(n,ast.Name) and n.id=='html' for n in ast.walk(end)):
            lines[end.lineno-1]=RECOVER+lines[end.lineno-1]
    result=''.join(lines)
    compile(result,'dashboard-web.py','exec')
    return result

def check():
    for path,host,status,marker in [
        ('/lidar','127.0.0.1:4001',302,b'/living-glass/?orbis=1#lidar'),
        ('/lidar/zahrada/status.json','hanzhub.cz',403,b'{}'),
        ('/lidar/zahrada/','hanzhub.cz',403,b'{}'),
        ('/living-glass/?orbis=1','hanzhub.cz',403,b'Cloudflare Access'),
        ('/living-glass/?orbis=1','127.0.0.1:4001',200,b'view-lidar')]:
        conn=HTTPConnection('127.0.0.1',4001,timeout=4)
        try:
            conn.request('GET',path,headers={'Host':host})
            r=conn.getresponse()
            body=r.read() if status!=302 else r.getheader('Location','').encode()
            if r.status!=status or marker not in body:
                raise RuntimeError(f'{path} HTTP {r.status} nebo nečekaný obsah')
        finally:conn.close()

def panel(html):
    import re
    html=html.replace('<a class="button" href="/lidar/zahrada/">Potree · Zahrada</a>','')
    begin,end='<!-- orbis-status -->','<!-- /orbis-status -->'
    if begin in html:
        if html.count(begin)!=1 or html.count(end)!=1:raise ValueError('Neúplný panel')
        left,rest=html.split(begin)
        html=left+rest.split(end)[1]
    anchor=re.search(r'<div\b[^>]*\bid="ls-actions"[^>]*>',html)
    if not anchor:raise ValueError('Chybí nabídka LiDAR ls-actions')
    at=anchor.end()
    block=Path(__file__).with_name('potree').joinpath('status.html').read_text()
    # Serve the local viewer inside the existing authenticated LiDAR page.
    import base64
    detail=Path(__file__).with_name('potree').joinpath('detail.html').read_bytes()
    if block.count('ORBIS_DETAIL_BASE64')!=1:raise ValueError('Chybí šablona detailu')
    block=block.replace('ORBIS_DETAIL_BASE64',base64.b64encode(detail).decode('ascii'))
    return html[:at]+begin+block+end+html[at:]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if SERVER.is_symlink():raise SystemExit('Neočekávaný odkaz')
    for file in ('dashboard_birds_access.py','dashboard_lidar.py','lidar-view.html'):
        if not (SERVER.parent/file).is_file():
            raise SystemExit('Soubor nenalezen: '+str(SERVER.parent/file))
    original=SERVER.read_text()
    try:
        result=patch(original)
        if POST not in result:raise ValueError('Chybí POST dashboardu')
    except ValueError as exc:raise SystemExit(str(exc)) from exc
    view=SERVER.with_name('lidar-view.html')
    if view.is_symlink():raise SystemExit('Nečekaný odkaz na šablonu')
    old_view=view.read_text()
    new_view=panel(old_view) if Path('/var/lib/hanzhub/lidar/.orbis/potree/active').is_file() else old_view
    if original==result and old_view==new_view:
        check()
        print('Adresa je již nainstalovaná.')
        return
    if not args.apply:
        print('Kompatibilní dashboard. Kontrola bez změn.')
        return
    if os.getuid()!=0:raise SystemExit('Použij sudo pro --apply')
    subprocess.run(['systemctl','is-active','--quiet',UNIT],check=True)
    backup=Path(tempfile.mkdtemp(prefix='orbis-url-',dir='/opt/hanzhub'))/SERVER.name
    shutil.copy2(SERVER,backup)
    print('Záloha',backup,flush=True)
    shutil.copy2(view,backup.parent/view.name)
    def replace(path,data):
        stat=path.stat()
        with tempfile.NamedTemporaryFile(dir=SERVER.parent,mode='w',delete=False) as f:
            f.write(data)
            os.fchown(f.fileno(),stat.st_uid,stat.st_gid)
            os.fchmod(f.fileno(),stat.st_mode & 0o777)
        os.replace(f.name,path)
    def restart():
        subprocess.run(['systemctl','restart',UNIT],check=True)
    if SERVER.read_text()!=original or view.read_text()!=old_view:raise SystemExit('Soubor se změnil')
    try:
        replace(SERVER,result)
        if old_view!=new_view:replace(view,new_view)
        restart()
        for i in range(12):
            try:
                check()
                break
            except OSError:
                if i==11:raise
                time.sleep(1)
    except BaseException:
        replace(SERVER,original)
        if old_view!=new_view:replace(view,old_view)
        restart()
        raise
    print('Lokální kontrola OK. Otevři https://hanzhub.cz/lidar')

if __name__=='__main__':main()
