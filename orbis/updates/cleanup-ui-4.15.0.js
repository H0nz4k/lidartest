 const rejected=q('#stRejected');
 rejected.onchange=draw;
 function fingerprint(p){
  let h=2166136261;
  for(const x of new Uint32Array(p.buffer,p.byteOffset,p.length))h=Math.imul(h^x,16777619);
  return p.length+'-'+(h>>>0);
 }
 function encodeMask(mask){
  let s='';
  for(let i=0;i<mask.length;i+=16384)s+=String.fromCharCode(...mask.subarray(i,i+16384));
  return btoa(s);
 }
 function prepareCrop(roi,raw){
  const clean=roi?.clean;
  let obj=raw,drop=null;
  if(clean){
   if(clean.hash!==fingerprint(raw))throw Error('Zdroj výřezu se změnil. Masku nelze obnovit.');
   const mask=Uint8Array.from(atob(clean.bits),x=>x.charCodeAt(0));
   obj=I.extract(raw,mask);drop=I.sample(I.extract(raw,mask,false),70000);
   if(obj.length<240)throw Error('Neplatný výsledek čištění.');
  }
  return {roi,raw,obj,drop};
 }
 function setCrop(l,data){
  gl.deleteBuffer(l.buf||null);l.buf=null;Object.assign(l,data);
  const a=I.sample(l.obj||l.p,175000);
  l.kept=a.length/3;l.preview=a;
  if(l.drop?.length){
   l.preview=new Float32Array(a.length+l.drop.length);l.preview.set(a);l.preview.set(l.drop,a.length);
  }
 }
 q('#stRestore').onclick=()=>{
  for(const l of active())if(l.roi?.clean)applyCrop(l,{...l.roi,clean:null},l.raw);
  clearSearch();update();fit();note('Body viditelných výřezů obnoveny.');
 };
 q('#stClean').onclick=()=>run(async()=>{
  const vis=active(),step=Number(q('#stStrength').value)||(vis.length>1?.015:.03);
  if(!vis.length||vis.some(l=>!l.raw))throw Error('Ponech viditelné jen zarovnané výřezy.');
  if(vis.reduce((n,l)=>n+l.raw.length/3,0)>3000000)throw Error('Zmenši výřezy pod 3 miliony bodů.');
  note('Odděluji hlavní souvislou část…');
  const url=URL.createObjectURL(new Blob([stationMath.toString(),`
   onmessage=({data})=>{try{postMessage(stationMath().cleanup(data.views,data.step))}
   catch(e){postMessage({error:e.message})}}`],{type:'text/javascript'}));
  let masks;
  try{
   masks=await new Promise((ok,no)=>{
    worker=new Worker(url);worker.onerror=e=>no(Error(e.message));
    worker.onmessage=e=>e.data.error?no(Error(e.data.error)):ok(e.data);
    worker.abort=()=>no(Error('Čištění zastaveno.'));
    const views=vis.map(l=>I.transform(l.raw,l.m));
    worker.postMessage({views,step},views.map(p=>p.buffer));
   });
  }finally{worker?.terminate();worker=null;URL.revokeObjectURL(url)}
  const data=vis.map((l,i)=>prepareCrop({...l.roi,clean:{hash:fingerprint(l.raw),bits:encodeMask(masks[i].mask),step}},l.raw));
  data.forEach((v,i)=>setCrop(vis[i],v));clearSearch();rejected.checked=true;fit();
  note('Oranžově vidíš vyřazené body. Zkontroluj okraje před exportem.');
 });
