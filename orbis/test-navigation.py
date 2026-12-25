import runpy,tempfile
from pathlib import Path
mod=runpy.run_path(str(Path(__file__).with_name('panel')/'__main__.py'))
with tempfile.TemporaryDirectory() as home:
    p=mod['Panel'](mod['Demo'](),Path(home))
    p.load()
    def hold(page,duration):
        p.page=page;p.event('press',0);p.frame({},duration);p.event('release',duration)
        return p.page
    assert hold('home',.15)=='scan'
    p.from_scan=True
    assert hold('profiles',1)=='scan'
    assert hold('profiles',2.99)=='scan'
    assert hold('profiles',3)=='home'
    p.from_scan=False
    assert hold('profiles',1.25)=='home'
    p.records=[('scan',{'id':'id'},1)]
    assert hold('record',1.1)=='archive'
    p.page='count';p.event('press',0);assert p.page=='scan'
    calls=[];p.stop=calls.append;p.s={'state':'running'};p.page='run'
    p.event('press',1);p.event('release',5)
    assert calls==[1] and p.page=='run'
    print('Navigation OK')
