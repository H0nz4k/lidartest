import runpy,json,tempfile
from pathlib import Path
archive=runpy.run_path(str(Path(__file__).with_name('panel')/'__main__.py'))['archive']
with tempfile.TemporaryDirectory() as td:
    for stamp,expected in [('20261225T190205Z','20:02:05'),('20260601T190205Z','21:02:05'),('20261225T230205Z','00:02:05')]:
        root=Path(td)/stamp
        folder=root/(stamp+'-01234567')
        folder.mkdir(parents=True)
        (folder/'metadata.json').write_text(json.dumps(dict(id=folder.name,status='complete')))
        (folder/'scan.ply').touch()
        actual=archive(root)[0][0]
        print(actual)
        assert actual.endswith(expected)
