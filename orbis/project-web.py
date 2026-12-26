"""Install project controls into the locally customized ORBIS scanner web."""
from pathlib import Path
import sys

def patch(html):
    if 'id="ob-folders"' in html:return html
    def before(anchor,value):
        nonlocal html
        if html.count(anchor)!=1:raise SystemExit('Odlišný web skeneru. Nepřepisuji.')
        html=html.replace(anchor,value+'\n'+anchor)
    before('</style>',"""
#ob-folders{border:1px solid #365364;background:#10242e;border-radius:10px;padding:12px;margin:12px 0}
#ob-folders .ob-row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:6px 0}
#ob-folders :is(input,select){flex:1 1 145px;width:0;min-width:120px;margin:0}
#ob-folders button{width:auto;padding:8px 11px;font-size:14px}
#ob-folders summary,#ob-folders label{color:#74efd1;cursor:pointer;font-size:14px}
#ob-folders small{display:block;color:#b8cbd8;line-height:1.45}
#ob-notice{color:#ffd18c;font-size:14px;overflow-wrap:anywhere}
#ob-folders [hidden]{display:none!important}
""")
    before('<label id="driveMode"',"""<div id="ob-folders">
<label for="ob-project">Projekt pro další sken</label>
<div class="ob-row"><select id="ob-project" disabled><option>Načítám…</option></select><button type="button" id="ob-new">+ Složka</button></div>
<div class="ob-row" hidden id="ob-create"><input id="ob-name" aria-label="Název projektu" maxlength="40" placeholder="Např. Kancelář"><button type="button" id="ob-save">Vytvořit</button></div>
<div id="ob-notice" role="status"></div>
<details id="ob-archive"><summary>Zařadit hotový sken</summary>
<small>Vyber záznam z archivu skeneru a cílovou složku. Přesun se po synchronizaci projeví i na HUB2. Základ 01–09 zůstává v Zahradě.</small>
<div class="ob-row"><select id="ob-record" aria-label="Hotový sken"></select><button type="button" id="ob-refresh">Obnovit</button></div>
<small id="ob-source"></small>
<div class="ob-row"><select id="ob-target" aria-label="Cílový projekt"></select><button type="button" id="ob-move">Přesunout</button></div>
<small>Archiv ukazuje místní přiřazení. Pozdější přesuny z HUB2 se do něj nevracejí.</small></details></div>""")
    before('const s=await api(name,{...body,seq:++sequence})','''if(name==="scan"||name==="sweep"){
   const field=$("ob-project");
   if(field.disabled)throw Error("Nejprve obnov seznam projektů.");
   if(field.value)body.orbis_project=field.value;
  }''')
    before('</body>',"""<script>
(()=>{
 const by=id=>document.getElementById('ob-'+id),sel=by('project'),record=by('record'),target=by('target'),msg=by('notice');
 let model,busy=false,choice='';
 try{choice=localStorage.getItem('orbis-scanner-project')||''}catch{}
 function remember(){choice=sel.value;try{localStorage.setItem('orbis-scanner-project',choice)}catch{}}
 sel.onchange=()=>{remember();msg.textContent=''};
 function options(){return Object.entries(model.names).map(([k,v])=>new Option(v,k))}
 function update(){
  const item=model?.records.find(r=>r.id===record.value);
  by('source').textContent=item?'Z projektu '+model.names[item.project]+' · '+item.id.slice(-8):'';
  by('move').disabled=busy||!item||item.fixed||item.project===target.value;
 }
 record.onchange=target.onchange=update;
 async function load(data={action:'list'}){
  if(busy)return;
  busy=true;sel.disabled=true;by('save').disabled=true;update();msg.textContent='Načítám složky…';
  try{
   model=await api('projects',data);
   const id=record.value;
   sel.replaceChildren(new Option('Podle LCD',''),...options());
   if(data.action==='create'){choice=model.selected;by('create').hidden=true;by('name').value=''}
   if(choice&&!Object.hasOwn(model.names,choice))choice='';
   sel.value=choice;remember();sel.disabled=false;
   target.replaceChildren(...options());target.value=choice||model.default;
   record.replaceChildren(...model.records.map(r=>{
    const d=r.id,date=new Date(d.slice(0,4)+'-'+d.slice(4,6)+'-'+d.slice(6,8)+'T'+d.slice(9,11)+':'+d.slice(11,13)+':'+d.slice(13,15)+'Z');
    const stamp=isNaN(date)?d.slice(0,16):date.toLocaleString('cs-CZ',{timeZone:'Europe/Prague',hour12:false});
    const o=new Option(stamp+' · '+model.names[r.project]+' · '+d.slice(-8)+(r.fixed?' 🔒':''),d);
    o.disabled=r.fixed;return o
   }));
   if(id&&model.records.some(r=>r.id===id))record.value=id;
   if(!model.records.length)record.add(new Option('Žádné dokončené skeny',''));
   msg.textContent=data.action==='create'?'Složka vytvořena a vybrána.':data.action==='move'?'Přesun uložen na skeneru. Čeká na synchronizaci.':'';
  }catch(e){sel.disabled=!model;msg.textContent=e.message+' · Zkus Obnovit v archivu.'}
  finally{busy=false;by('save').disabled=false;update()}
 }
 by('new').onclick=()=>{by('create').hidden=!by('create').hidden;if(!by('create').hidden)by('name').focus()};
 by('save').onclick=()=>load({action:'create',name:by('name').value});
 by('name').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();by('save').click()}};
 by('archive').ontoggle=()=>{if(by('archive').open)load()};
 by('refresh').onclick=()=>load();
 by('move').onclick=()=>{
  const r=model.records.find(r=>r.id===record.value);
  if(r&&confirm('Přesunout '+r.id+' z projektu '+model.names[r.project]+' do '+model.names[target.value]+'? HUB2 znovu vyhodnotí mapu.'))
   load({action:'move',source:r.project,id:r.id,project:target.value})
 };
 load();
})();
</script>""")
    return html

if __name__=='__main__':Path(sys.argv[2]).write_text(patch(Path(sys.argv[1]).read_text()))
