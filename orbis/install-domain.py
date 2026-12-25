"""Install a private ORBIS shortcut into the existing HUB2 dashboard."""
import argparse
from http.client import HTTPConnection
from pathlib import Path
import os, shutil, subprocess, tempfile, time

SERVER = Path('/opt/hanzhub/dashboard/runtime-abd6f63/dashboard-web.py')
UNIT = 'hanzhub-dashboard2.service'
MARK = '# ORBIS domain 1'
ROUTES = '''
        # ORBIS domain 1
        if calendar_path in ('/lidar', '/lidar/'):
            # No dashboard or scanner content here. Start a same-origin navigation
            # after Access login. URL fragments do not travel to the server.
            return self.send_content((
                '<!doctype html><html lang="cs"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '<meta http-equiv="refresh" content="0;url=/living-glass/?orbis=1#lidar">'
                '<title>LiDAR · HanzHub</title>'
                '<a href="/living-glass/?orbis=1#lidar">Otevřít LiDAR</a></html>'
            ).encode(), 'text/html; charset=utf-8')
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

def patch(source):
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
        ('/lidar','127.0.0.1:4001',200,b'/living-glass/?orbis=1#lidar'),
        ('/living-glass/?orbis=1','hanzhub.cz',403,b'Cloudflare Access'),
        ('/living-glass/?orbis=1','127.0.0.1:4001',200,b'view-lidar')]:
        conn=HTTPConnection('127.0.0.1',4001,timeout=4)
        try:
            conn.request('GET',path,headers={'Host':host})
            r=conn.getresponse()
            if r.status!=status or marker not in r.read():
                raise RuntimeError(f'{path} HTTP {r.status} nebo nečekaný obsah')
        finally:conn.close()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if SERVER.is_symlink():raise SystemExit('Neočekávaný odkaz')
    for file in ('dashboard_birds_access.py','dashboard_lidar.py','lidar-view.html'):
        if not (SERVER.parent/file).is_file():
            raise SystemExit('Soubor nenalezen: '+str(SERVER.parent/file))
    original=SERVER.read_text()
    try: result=patch(original)
    except ValueError as exc:raise SystemExit(str(exc)) from exc
    if original==result:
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
    def replace(data):
        stat=SERVER.stat()
        with tempfile.NamedTemporaryFile(dir=SERVER.parent,mode='w',delete=False) as f:
            f.write(data)
            os.fchown(f.fileno(),stat.st_uid,stat.st_gid)
            os.fchmod(f.fileno(),stat.st_mode & 0o777)
        os.replace(f.name,SERVER)
        subprocess.run(['systemctl','restart',UNIT],check=True)
    if SERVER.read_text()!=original:raise SystemExit('Soubor se změnil')
    try:
        replace(result)
        for i in range(12):
            try:
                check()
                break
            except OSError:
                if i==11:raise
                time.sleep(1)
    except BaseException:
        replace(original)
        raise
    print('Lokální kontrola OK. Otevři https://hanzhub.cz/lidar')

if __name__=='__main__':main()
