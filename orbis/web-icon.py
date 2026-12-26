"""Embed the offline HanzScan icon. No server, GPIO or scan data changes."""
import argparse
from base64 import b64encode
from pathlib import Path
import os
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
URI = 'data:image/svg+xml;base64,' + b64encode((HERE/'hanzscan.svg').read_bytes()).decode()
ICON = f'<link data-hanzscan rel="icon" type="image/svg+xml" sizes="any" href="{URI}">'
MARK = f'<img data-hanzscan alt="" width="24" height="24" style="vertical-align:middle;margin-right:6px" src="{URI}">'
PAGES = {
    'hanzscan/web/rpi.html': '<h1>HanzScan',
    'hanzscan/web/index.html': '<h1>HanzScan',
    'hanzscan/web/studio/index.html': '<h1>HanzScan',
    'orbis/potree/index.html': '<b>ORBIS',
    'orbis/potree/detail.html': '<b>3D STUDIO',
}

def embed(html, anchor):
    import re
    html = re.sub(r'<(?:link|img) data-hanzscan [^>]+>', '', html)
    if html.count(anchor) != 1 or html.count('<title>') != 1:
        raise ValueError('Neznámá hlavička webu, soubor nezměněn.')
    tag, label = anchor.split('>', 1)
    return html.replace('<title>', ICON+'<title>').replace(anchor, tag+'>'+MARK+label)

def install():
    root = Path.home()/'.local/lib/orbis/scanner-v120/hanzscan/web'
    changes = []
    for name in ('rpi.html','studio/index.html','index.html'):
        path = root/name
        if name != 'rpi.html' and not path.exists():
            continue
        if path.resolve() != path or not path.is_file():
            raise SystemExit(f'Chybí běžný soubor {path}')
        old = path.read_text()
        new = embed(old, '<h1>HanzScan')
        if new != old:
            changes.append((path, old, new))
    if not changes:
        print('Ikona je aktuální.')
        return
    backup = Path(tempfile.mkdtemp(prefix='orbis-icon-',dir=Path.home()))
    print('Záloha:', backup)
    for path, old, new in changes:
        dest = backup/path.relative_to(root)
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(path,dest)
        with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as f:
            f.write(new)
            os.fchmod(f.fileno(),path.stat().st_mode & 0o777)
        try:
            if path.read_text() != old:
                raise SystemExit(f'Web se mezitím změnil: {path}')
            os.replace(f.name,path)
        finally:
            Path(f.name).unlink(missing_ok=True)
        print('Aktualizováno:',path)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--install',action='store_true')
    mode.add_argument('--sources',action='store_true')
    mode.add_argument('--staged',type=Path)
    args = parser.parse_args()
    if args.install:
        install()
    elif args.staged:
        args.staged.write_text(embed(args.staged.read_text(),'<h1>HanzScan'))
    else:
        for name, anchor in PAGES.items():
            path = HERE.parent/name
            path.write_text(embed(path.read_text(), anchor))
        panel = HERE/'potree/status.html'
        html = panel.read_text()
        start = '<strong id="ob-title">'
        before, tail = html.split(start)
        if tail.startswith('<img data-hanzscan'):
            tail = tail.split('>',1)[1]
        panel.write_text(before+start+MARK+tail)
