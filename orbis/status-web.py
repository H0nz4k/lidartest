"""Upgrade the scanner status indicator without replacing local profiles."""
from pathlib import Path
import sys
def patch(html):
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
if __name__=='__main__':
    Path(sys.argv[2]).write_text(patch(Path(sys.argv[1]).read_text()))
