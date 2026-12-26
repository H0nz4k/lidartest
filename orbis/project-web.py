"""Install project controls into the locally customized ORBIS scanner web."""
from pathlib import Path
import sys

def patch(html):
    if '/* ORBIS shared projects 1 */' in html:return html
    upgrade='id="ob-folders"' in html
    if upgrade:
        start=html.index("<script>\n(()=>{\n const by=id=>document.getElementById('ob-'")
        end=html.index('</script>',start)+len('</script>')
        html=html[:start]+html[end:]
        html=html.replace('Projekt pro další sken','Projekt · web a LCD')
    def before(anchor,value):
        nonlocal html
        if upgrade and anchor!='</body>':return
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
<label for="ob-project">Projekt · web a LCD</label>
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
 /* ORBIS shared projects 1 */
 let model,busy=false,polling=false,revision=0;
 sel.onchange=()=>load({action:'select',project:sel.value});
 async function refresh(){
  if(!model||busy||polling||document.hidden)return;
  polling=true;
  const token=revision;
  try{
   const next=await api('projects',{action:'current'});
   if(token!==revision||busy)return;
   if(next.default!==model.default||JSON.stringify(next.names)!==JSON.stringify(model.names)){
    await load();
   }
  }catch{}finally{polling=false}
 }
 function label(key){return model.names[key]||'Projekt '+key.slice(1).toUpperCase()}
 function options(){return Object.entries(model.names).map(([k,v])=>new Option(v,k))}
 function update(){
  const item=model?.records.find(r=>r.id===record.value);
  by('source').textContent=item?'Z projektu '+label(item.project)+' · '+item.id.slice(-8):'';
  by('move').disabled=busy||!item||item.fixed||item.project===target.value;
 }
 record.onchange=target.onchange=update;
 async function load(data={action:'list'}){
  if(busy)return;
  revision++;busy=true;sel.disabled=true;by('save').disabled=true;update();msg.textContent='Načítám složky…';
  try{
   model=await api('projects',data);
   const id=record.value;
   const dest=target.value;
   sel.replaceChildren(...options());
   if(data.action==='create'){by('create').hidden=true;by('name').value=''}
   sel.value=model.default;sel.disabled=false;
   target.replaceChildren(...options());
   target.value=by('archive').open&&data.action==='list'&&Object.hasOwn(model.names,dest)?dest:model.default;
   record.replaceChildren(...model.records.map(r=>{
    const d=r.id,date=new Date(d.slice(0,4)+'-'+d.slice(4,6)+'-'+d.slice(6,8)+'T'+d.slice(9,11)+':'+d.slice(11,13)+':'+d.slice(13,15)+'Z');
    const stamp=isNaN(date)?d.slice(0,16):date.toLocaleString('cs-CZ',{timeZone:'Europe/Prague',hour12:false});
    const o=new Option(stamp+' · '+label(r.project)+' · '+d.slice(-8)+(r.fixed?' 🔒':''),d);
    o.disabled=r.fixed;return o
   }));
   if(id&&model.records.some(r=>r.id===id))record.value=id;
   if(!model.records.length)record.add(new Option('Žádné dokončené skeny',''));
   msg.textContent=data.action==='create'?'Složka vytvořena a vybrána.':data.action==='move'?'Přesun uložen na skeneru. Čeká na synchronizaci.':'';
  }catch(e){if(model)sel.value=model.default;sel.disabled=!model;msg.textContent=e.message+' · Zkus Obnovit v archivu.'}
  finally{busy=false;by('save').disabled=false;update()}
 }
 by('new').onclick=()=>{by('create').hidden=!by('create').hidden;if(!by('create').hidden)by('name').focus()};
 by('save').onclick=()=>load({action:'create',name:by('name').value});
 by('name').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();by('save').click()}};
 by('archive').ontoggle=()=>{if(by('archive').open)load()};
 by('refresh').onclick=()=>load();
 by('move').onclick=()=>{
  const r=model.records.find(r=>r.id===record.value);
  if(r&&confirm('Přesunout '+r.id+' z projektu '+label(r.project)+' do '+model.names[target.value]+'? HUB2 znovu vyhodnotí mapu.'))
   load({action:'move',source:r.project,id:r.id,project:target.value})
 };
 load();
 setInterval(refresh,1500);
 document.addEventListener('visibilitychange',refresh);
})();
</script>""")
    return html

if __name__=='__main__':Path(sys.argv[2]).write_text(patch(Path(sys.argv[1]).read_text()))
