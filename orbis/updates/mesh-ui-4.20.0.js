 q('#stMesh').onclick=()=>run(async()=>{
  const vis=active(),h=Number(q('#stMeshGrid').value);
  if(!vis.length||vis.some(l=>!l.obj)||vis.reduce((n,l)=>n+l.obj.length/3,0)>3000000)throw Error('Vyber výřezy do 3 milionů bodů.');
  note('Počítám lokální normály a síť…');
  const url=URL.createObjectURL(new Blob([stationMath.toString(),
   'onmessage=({data})=>{try{postMessage(stationMath().reconstruct(...data))}catch(e){postMessage({error:e.message})}}'],{type:'text/javascript'}));
  let m;
  try{
   m=await new Promise((ok,no)=>{
    worker=new Worker(url);worker.onerror=e=>no(Error(e.message));
    worker.onmessage=e=>e.data.error?no(Error(e.data.error)):ok(e.data);
    worker.abort=()=>no(Error('Výpočet zrušen.'));
    const views=vis.map(l=>I.transform(l.obj,l.m));
    worker.postMessage([views,h,q('#stSmooth').checked,q('#stFill').checked,vis.map(l=>[l.m[3],l.m[7],l.m[11]])],views.map(p=>p.buffer));
   });
  }finally{worker?.terminate();worker=null;URL.revokeObjectURL(url)}
  if(!box.open)return;
  const win=d.createElement('dialog');
  win.id='stModel';win.style.cssText='width:min(94vw,920px);max-height:94dvh;padding:14px;background:#102537;color:#edfaff;border:1px solid #335269;border-radius:12px;overflow:auto';
  win.innerHTML=`<div class=stHead><strong>Povrch · 4.20</strong><button id=smClose>Zavřít ×</button></div>
  <div id=smStats></div><canvas width=960 height=700 style="max-width:100%;height:auto;max-height:55dvh;object-fit:contain;background:#06131f"></canvas>
  <div class=stRow><button id=smHome>Obnovit</button><button id=smIn>+</button><button id=smOut>−</button>
  <label><input id=smWire type=checkbox> Síť</label><label style="color:#ff95ae"><input id=smEdge type=checkbox> Okraje</label></div>
  <small>Tyrkysově povrch z okolních bodů, oranžově doplněné díry. Táhni pro otočení, Shift pro posun. OBJ zachová skupiny, STL je spojí. Před tiskem zkontroluj uzavřenost a měřítko.</small>
  <div class=stRow><button id=smObj class=primary>OBJ · m</button><button id=smStl>STL · mm</button></div>`;
  box.append(win);win.onclose=()=>win.remove();win.showModal();
  const el=s=>win.querySelector(s),view=meshView(el('canvas'),m);
  el('#smStats').textContent=m.supported+' trojúhelníků z měření + '+(m.faces.length-m.supported)+' doplněných · malé otvory '+m.patched+' / '+m.holes+' opraveno · volné hrany '+m.boundary.length;
  el('#smClose').onclick=()=>win.close();el('#smHome').onclick=()=>view('home');
  el('#smIn').onclick=()=>view('zoom',1.25);el('#smOut').onclick=()=>view('zoom',.8);
  el('#smWire').onchange=e=>view('mode',e.target.checked?'wire':'solid');
  el('#smEdge').onchange=e=>view('edges',e.target.checked);
  for(const stl of [false,true])el(stl?'#smStl':'#smObj').onclick=()=>{
   const a=d.createElement('a');a.download=(frame.dataset.prefix||id)+'_povrch_420_'+Math.round(h*1000)+'mm'+(stl?'.stl':'.obj');
   a.href=URL.createObjectURL(new Blob([I.meshFile(m,stl)],{type:'application/octet-stream'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000);
  };
  note('Náhled sítě · '+m.faces.length+' trojúhelníků. Původní body zůstaly zachované.');
 });
