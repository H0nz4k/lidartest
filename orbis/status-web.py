"""Upgrade the scanner status indicator without replacing local profiles."""
from pathlib import Path
import sys
def first(html):
    if '/* ORBIS status 1 */' in html:return html
    def change(old,new):
        nonlocal html
        if html.count(old)!=1:raise SystemExit('Odlišná šablona webu. Ponechána beze změny.')
        html=html.replace(old,new)
    change('</style>','''/* ORBIS status 1 */
#state[data-phase]{display:inline-flex;align-items:center;gap:9px;padding:7px 13px;border-radius:10px;font-size:18px;font-weight:750;line-height:1.35}
#state[data-phase="work"]{background:#ffbf47;color:#231708}
#state[data-phase="work"]::before{content:"";flex:none;width:14px;height:14px;border:3px solid #81510c;border-top-color:transparent;border-radius:50%;animation:ob-spin 1s linear infinite}
#state[data-phase="complete"]{color:#05281e;background:#64eac0}
#state[data-phase="error"]{background:#ff9797;color:#390407}
@keyframes ob-spin{to{transform:rotate(360deg)}}
@media(prefers-reduced-motion:reduce){#state[data-phase="work"]::before{animation:none}}
</style>''')
    change('id="state" class="big"','id="state" class="big" role="status"')
    change('Motor vypnutý · ukládám data…','Ukládám data…')
    change('if(s.processing)$("state").textContent=s.processing+"…";','''const badge=$("state");
 if(s.processing||s.state==="saving"){
  badge.dataset.phase="work";
  badge.textContent=(s.processing||"Ukládám data")+"… · Nevypínej";
 }else if(s.state==="complete"||s.state==="error")badge.dataset.phase=s.state;
 else delete badge.dataset.phase;''')
    change('$("state").textContent="Odpojeno";','delete $("state").dataset.phase;$("state").textContent="Odpojeno";')
    return html
def patch(html):
    html=first(html)
    if '/* ORBIS progress 2 */' in html:return html
    def change(old,new):
        nonlocal html
        if html.count(old)!=1:raise SystemExit('Odlišný ukazatel průběhu. Web zůstal beze změny.')
        html=html.replace(old,new)
    change('</style>','''/* ORBIS progress 2 */
#ob-steps[hidden],#ob-motion[hidden],#ob-meter[hidden]{display:none!important}
#ob-steps{color:#ffbf47;font-weight:700;line-height:1.45}
#ob-track{display:flex;gap:5px;margin:6px 0}
#ob-track i{height:9px;flex:1;background:#374655;border-radius:4px}
#ob-track i.done{background:#ffbf47}
#ob-track i.current{background:repeating-linear-gradient(115deg,#ffbf47 0 8px,#94520b 8px 16px);background-size:35.31px 100%;animation:ob-work 1s linear infinite}
@keyframes ob-work{to{background-position:35.31px 0}}
@media(prefers-reduced-motion:reduce){#ob-track i.current{animation:none}}
#ob-meter[data-stop] #progress{background:#ff9797}
</style>''')
    change('<div class="readout"><span id="pulses"', '''<div id="ob-steps" hidden>
   <div class="readout"><strong id="ob-phase"></strong><span id="ob-stage"></span></div>
   <div id="ob-track" role="progressbar" aria-label="Dokončené fáze zpracování" aria-valuemin="0" aria-valuemax="4"><i></i><i></i><i></i><i></i></div>
  </div>
  <div class="readout" id="ob-motion"><span id="pulses"''')
    change('<div class="meter" aria-label="Průběh impulsů">','<div class="meter" id="ob-meter" aria-label="Průběh impulsů">')
    change('function show(s){','''function scannerProgress(s){
 const working=s&&(!!s.processing||s.state==="saving");
 $("ob-steps").hidden=!working;
 $("ob-motion").hidden=$("ob-meter").hidden=!s||working;
 $("ob-meter").toggleAttribute("data-stop",!!s&&["error","stopped","stopping"].includes(s.state));
 if(!working)return;
 const phase=s.processing||"Ukládám data";
 const index=phase.startsWith("Filtruji")?3:phase==="Barvím"?2:phase==="Zarovnávám"?1:0;
 const stage="Fáze "+(index+1)+" ze 4";
 $("ob-phase").textContent=phase+"…";
 $("ob-stage").textContent=stage;
 const track=$("ob-track");
 track.setAttribute("aria-valuenow",String(index));
 track.setAttribute("aria-valuetext",stage+" · "+phase);
 Array.from(track.children).forEach((el,i)=>{
  const cls=i<index?"done":i===index?"current":"";
  if(el.className!==cls)el.className=cls;
 });
}
function show(s){''')
    change('if(s.processing||s.state==="saving"){','scannerProgress(s);\n if(!$("ob-steps").hidden){')
    change('delete $("state").dataset.phase;$("state").textContent="Odpojeno";','scannerProgress(null);delete $("state").dataset.phase;$("state").textContent="Odpojeno";')
    change('if(!$("ob-steps").hidden){','''if(s.error){
  badge.dataset.phase="error";
  badge.textContent=s.error==="HOLD přerušen"?"HOLD přerušen":"Chyba";
 }else if(!$("ob-steps").hidden){''')
    change('localError||state?.error||""','localError||(state?.error==="HOLD přerušen"?"Držení hlavy vypnuto. Před dalším skenem zkontroluj polohu.":state?.error)||""')
    return html

def install():
    import os, tempfile, shutil
    web=Path.home()/'.local/lib/orbis/scanner-v120/hanzscan/web/rpi.html'
    if web.resolve()!=web or not web.is_file():raise SystemExit('Chybí web ORBIS')
    old=web.read_text()
    new=patch(old)
    if new==old:
        print('Web už je aktuální.')
        return
    backup=Path(tempfile.mkdtemp(prefix='orbis-web-backup-',dir=Path.home()))
    shutil.copy2(web,backup/'rpi.html')
    with tempfile.NamedTemporaryFile('w',dir=web.parent,delete=False) as f:
        f.write(new)
        os.fchmod(f.fileno(),web.stat().st_mode & 0o777)
    if web.read_text()!=old:raise SystemExit('Web se mezitím změnil.')
    os.replace(f.name,web)
    print('Web aktualizován bez restartu. Záloha',backup)
    
if __name__=='__main__':
    if sys.argv[1:]==['--install']:install()
    else:Path(sys.argv[2]).write_text(patch(Path(sys.argv[1]).read_text()))
