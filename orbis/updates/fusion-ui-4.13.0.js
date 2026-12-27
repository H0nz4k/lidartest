 let mode='';
 const rect=d.createElement('div');
 rect.style.cssText='position:fixed;pointer-events:none;border:2px solid #78ebce;background:#78ebce22;display:none';
 box.append(rect);
 const active=()=>layers.filter(l=>l.visible);
 function applyCrop(l,roi,obj){
  gl.deleteBuffer(l.buf||null);l.buf=null;l.roi=roi;l.obj=obj;l.preview=I.sample(obj||l.p,175000);
 }
 function endCrop(){
  mode='';rect.style.display='none';c.style.cursor='';
  for(const id of ['XY','Z'])q('#st'+id).classList.remove('chosen');
 }
 for(const axis of ['XY','Z'])q('#st'+axis).onclick=()=>{
  if(mode===axis){endCrop();note('Výběr zrušen.');return}
  view(axis==='XY'?0:Math.PI/2,axis==='XY'?Math.PI/2:0);
  mode=axis;c.style.cursor='crosshair';q('#st'+axis).classList.add('chosen');
  note(axis==='XY'?'Táhni obdélník okolo předmětu shora.':'Táhni od dolní po horní hranu. Mění se pouze výška.');
 };
 function outline(e){
  const b=c.getBoundingClientRect(),z=mode==='Z';
  Object.assign(rect.style,{display:'block',left:(z?b.left:Math.min(drag.x,e.clientX))+'px',top:Math.min(drag.y,e.clientY)+'px',width:(z?b.width:Math.abs(drag.x-e.clientX))+'px',height:Math.abs(drag.y-e.clientY)+'px'});
 }
 c.onpointerup=e=>{
  if(drag?.kind!=='crop'||drag.id!==e.pointerId)return;
  try{
   const b=c.getBoundingClientRect(),z=mode==='Z',vis=active();
   if(!vis.length||Math.abs(e.clientY-drag.y)<4||(!z&&Math.abs(e.clientX-drag.x)<4))throw Error('Vyber větší oblast.');
   const x=t=>center[0]+(t-b.left-b.width/2)/scale-px;
   const y=t=>center[z?2:1]-(t-b.top-b.height/2)/scale-py;
   const low=y(Math.max(drag.y,e.clientY)),high=y(Math.min(drag.y,e.clientY));
   const changes=vis.map(l=>{
    if(z&&!l.roi)throw Error('Nejdřív vyber půdorys u všech viditelných vrstev.');
    const roi=z?{m:l.roi.m,lo:[...l.roi.lo.slice(0,2),low],hi:[...l.roi.hi.slice(0,2),high]}:
      {m:l.m.slice(),lo:[x(Math.min(drag.x,e.clientX)),low,-1e6],hi:[x(Math.max(drag.x,e.clientX)),high,1e6]};
    if(z&&l.m.some((v,i)=>v!==roi.m[i]))throw Error('Po změně polohy znovu vyber půdorys.');
    return [l,roi,I.cropPoints(l.p,roi)];
   });
   changes.forEach(args=>applyCrop(...args));changed();fit();
   note(z?'Výřez připraven. Dolaď ICP a ověř hrany.':'Půdorys vybrán. Výšku můžeš omezit tlačítkem 2 · Výška.');
  }catch(err){note(err.message)}finally{endCrop();drag=null;update()}
 };
 q('#stClear').onclick=()=>{
  endCrop();for(const l of layers)if(l.roi)applyCrop(l,null,null);
  changed();fit();update();note('Všechny výřezy zrušeny. Polohy zůstaly zachované.');
 };
 q('#stFuse').onclick=()=>run(async()=>{
  const vis=active(),step=Number(q('#stGrid').value);
  if(vis.some(l=>!l.obj))throw Error('Vyber předmět ve všech viditelných vrstvách.');
  if(vis.reduce((n,l)=>n+l.obj.length/3,0)>3000000)throw Error('Zmenši výřez pod 3 miliony bodů.');
  note('Kontroluji překryv a slučuji body…');
  const url=URL.createObjectURL(new Blob([stationMath.toString(),'\nonmessage=e=>{try{const I=stationMath(),f=I.fuse(e.data.views,e.data.step);postMessage(f,[f.points.buffer,f.support.buffer])}catch(err){postMessage({error:err.message})}}'],{type:'text/javascript'}));
  let f;
  try{
   f=await new Promise((ok,no)=>{
    worker=new Worker(url);worker.onerror=e=>no(Error(e.message));
    worker.onmessage=e=>e.data.error?no(Error(e.data.error)):ok(e.data);
    worker.abort=()=>no(Error('Sloučení zrušeno'));
    const views=vis.map(l=>I.transform(l.obj,l.m));
    worker.postMessage({views,step},views.map(p=>p.buffer));
   });
  }finally{worker?.terminate();worker=null;URL.revokeObjectURL(url)}
  const chunks=['ply\nformat ascii 1.0\ncomment ORBIS 4.13.0 voxel_m '+step+'\nelement vertex '+f.support.length+'\nproperty float x\nproperty float y\nproperty float z\nproperty ushort stations\nend_header\n'];
  let part='';
  for(let i=0;i<f.support.length;i++){
   part+=f.points[3*i].toFixed(6)+' '+f.points[3*i+1].toFixed(6)+' '+f.points[3*i+2].toFixed(6)+' '+f.support[i]+'\n';
   if(i%10000===9999){chunks.push(part);part=''}
  }
  chunks.push(part);
  const a=d.createElement('a');a.download='ORBIS-'+id+'-objekt.ply';a.href=URL.createObjectURL(new Blob(chunks));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000);
  note('Objekt PLY · '+f.support.length+' bodů · '+f.shared+' společných buněk · min. překryv do 3 cm '+Math.round(Math.min(...f.scores)*100)+' %');
 });
