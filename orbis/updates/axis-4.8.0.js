// ORBIS 4.8.0. Recover the sign of the ray in a rotating vertical plane.
// PLY is in acquisition order. Opposite rays have the same yaw modulo pi.
// Never infer rotation speed from the number of returns.
function raySides(data,turns,cor,direction){
 const out=new Int8Array(data.length/4),dir=direction==='right'?-1:1;
 let j=0;
 for(let t=0;t<turns.length;t++){
  let yaw=0,seen=0;
  const [c,s]=cor[t],end=j+turns[t];
  for(;j<end;j++){
   const x=data[j*4],y=data[j*4+1];
   if(x*x+y*y<1e-10)continue;
   const a=Math.atan2(y*c-x*s,x*c+y*s);
   const k=Math.round((yaw-a)/Math.PI),next=a+k*Math.PI;
   if(Math.abs(next-yaw)>.6||dir*(next-yaw)<-.015)throw Error('Nesouvislé pořadí bodů. Osa zůstala beze změny.');
   yaw=next;out[j]=k%2?-1:1;seen++;
  }
  if(seen<200||Math.abs(dir*yaw-2*Math.PI)>.6)throw Error('Některá otáčka nemá úplný úhlový rozsah.');
 }
 return out;
}
function axisEstimate(data){
 // Cylindrical radius and height are invariant between the two opposing
 // observations for a purely lateral eccentricity. Search in millimetres.
 const A=[],B=[];
 for(let i=0;i<data.length;i+=4){
  const x=data[i],y=data[i+1],z=data[i+2],r=Math.hypot(x,y);
  if(r<.25||r>15||!data[i+3])continue;
  (data[i+3]>0?A:B).push([x,y,z,1/r])
 }
 if(Math.min(A.length,B.length)<600)throw Error('Málo bodů v jednom směru. Zvětši výřez.');
 function pick(a,n){return a.length<=n?a:Array.from({length:n},(_,i)=>a[Math.floor(i*a.length/n)])}
 const target=pick(B,60000),tree=icpTree(target.slice()),query=pick(A,6000);
 function evaluate(mm,points){
  const k=mm*.001,dist=[];
  for(const [x,y,z,ir] of points){
   // Rotate through twice the lateral offset angle to match the opposite ray.
   const t=k*ir,c=(1-t*t)/(1+t*t),s=2*t/(1+t*t);
   const best={d:.12**2};icpNearest(tree,[x*c-y*s,x*s+y*c,z],best);
   dist.push(Math.sqrt(best.d)*1000)
  }
  dist.sort((a,b)=>a-b);
  const mid=dist[Math.floor(dist.length*.5)],p80=dist[Math.floor(dist.length*.8)];
  return {mm,mid,p80,cost:mid+.35*p80}
 }
 const train=query.filter((_,i)=>!(i%2)),test=query.filter((_,i)=>i%2);
 let best=evaluate(0,train);
 for(let k=-150;k<=150;k+=10){const r=evaluate(k,train);if(r.cost<best.cost)best=r}
 const base=best.mm;
 for(let k=base-9;k<=base+9;k++){const r=evaluate(k,train);if(r.cost<best.cost)best=r}
 // Check independent query points at the actual corrected positions.
 function validate(k){
  function shift([x,y,z,ir],d){return [x-d*y*ir,y+d*x*ir,z]}
  const index=icpTree(target.map(p=>shift(p,-k*.001)));
  const distances=test.map(p=>{const b={d:.12**2};icpNearest(index,shift(p,k*.001),b);return Math.sqrt(b.d)*1000}).sort((x,y)=>x-y);
  return distances[Math.floor(distances.length/2)]
 }
 const before=validate(0),after=validate(best.mm);
 if(Math.abs(best.mm)>=150||after>60||before-after<Math.max(1.5,before*.08))
  throw Error('Nejednoznačný odhad. Vyber menší oblast s pevnými hranami nebo nastav posun ručně.');
 return {mm:best.mm,before,after,n:test.length}
}
const axisButton=el('axisOpen'),axisBar=el('axisBar'),axisInfo=el('axisInfo'),axisRange=el('axisRange');
const axisKey='orbis-axis-v1-'+scanId+'-'+sourceKey,axisBuffer=gl.createBuffer();
let axisOn=false,axisAfter=false,axisColor=true,axisSides=null,axisJob=null,axisOldPass=-1;
const axisEligible=meta.mode==='continuous'&&meta.one_way===true&&+meta.requested_arc===360&&
 meta.status==='complete'&&['left','right'].includes(meta.direction)&&turns.length&&
 meta.geometry==='vertical_plane_manual_calibration'&&Array.isArray(meta.pivot_m)&&meta.pivot_m.length===3&&
 meta.pivot_m.every(v=>v===0)&&cor.every(v=>v.every(Number.isFinite));
const axisAmount=()=>axisOn&&axisAfter?+axisRange.value:0;
const axisSide=i=>axisSides[sourceIds?sourceIds[i]:i];
function axisSync(){
 axisBar.hidden=!axisOn;
 axisButton.setAttribute('aria-pressed',String(axisOn));
 axisButton.classList.toggle('on',axisOn);
 axisButton.disabled=fitting||m===-1||m>=2||measuring||picking;
 for(const id of ['local','measure','versions','assembly'])if(el(id))el(id).disabled=axisOn||(id==='local'&&m===-1)||(id==='versions'&&fetching);
 if(!axisOn)return;
 for(const ctrl of document.querySelectorAll('#modes button,#pick,#flip,#undo,#save,#names,#del,#pass'))ctrl.disabled=true;
 el('axisValue').textContent=axisRange.value+' mm';
 for(const [id,pressed] of [['axisBefore',!axisAfter],['axisAfter',axisAfter],['axisTint',axisColor]]){
  el(id).classList.toggle('on',pressed);el(id).setAttribute('aria-pressed',String(pressed))
 }
 el('export').textContent=axisAmount()?'Export PLY · '+axisAmount()+' mm':'Export PLY · před';
 $('.legend').textContent=axisColor?'Paprsky A · zelená  /  B · růžová':'Barva podle hloubky';
 tip('Korekce osy · původní data zůstávají v archivu. Exportuje se viditelný výřez.');
}
function axisStop(){
 if(!axisJob)return;
 axisJob.terminate();axisJob=null;
 el('axisAuto').disabled=false;
}
function axisLeave(){
 if(!axisOn)return;
 axisStop();axisOn=axisAfter=false;pass.value=axisOldPass;
 el('export').textContent='Export PLY';sync();pass.onchange();
}
function axisUpdate(after){
 axisAfter=after;axisSync();draw()
}
axisButton.onclick=()=>{
 if(axisOn){axisLeave();return}
 if(!axisEligible){tip('Korekce vyžaduje úplný 360° sken s původním pořadím bodů, nulovým posunem a počty bodů otáček.');return}
 try{
  axisSides??=raySides(all,turns,cor,meta.direction);
  const tags=sourceIds?Int8Array.from(sourceIds,i=>axisSides[i]):axisSides;
  gl.bindBuffer(gl.ARRAY_BUFFER,axisBuffer);gl.bufferData(gl.ARRAY_BUFFER,tags,gl.STATIC_DRAW);
 }catch(e){tip(e.message);return}
 axisOldPass=pass.value;pass.value=-1;axisOn=true;axisAfter=false;axisColor=true;m=0;
 let saved=null;try{saved=JSON.parse(localStorage.getItem(axisKey))}catch{}
 axisRange.value=Number.isInteger(saved)&&Math.abs(saved)<=150?saved:0;
 axisInfo.textContent=+axisRange.value?'Uložený posun · zobrazíš tlačítkem Po.':'Zvol Odhadnout nebo uprav posun. Výpočet používá celý výřez před řezem.';
 sync();draw()
};
el('axisClose').onclick=axisLeave;
el('axisBefore').onclick=()=>axisUpdate(false);
el('axisAfter').onclick=()=>axisUpdate(true);
el('axisTint').onclick=()=>{axisColor=!axisColor;axisUpdate(axisAfter)};
axisRange.oninput=()=>{axisStop();axisInfo.textContent='Ruční posun · ověř hrany z více pohledů.';axisUpdate(true)};
el('axisKeep').onclick=()=>{
 axisStop();
 try{
  if(+axisRange.value)localStorage.setItem(axisKey,axisRange.value);else localStorage.removeItem(axisKey);
  axisInfo.textContent=+axisRange.value?'Posun uložen pro tento sken v prohlížeči.':'Uložený posun smazán.'
 }catch{axisInfo.textContent='Prohlížeč nepovolil uložení.'}
};
el('axisAuto').onclick=()=>{
 if(axisJob)return;
 const count=Math.min(current.length/4,220000),sample=new Float32Array(count*4);
 for(let i=0;i<count;i++){
  const j=Math.floor(i*(current.length/4)/count);
  sample[i*4]=current[j*4];sample[i*4+1]=current[j*4+1];sample[i*4+2]=current[j*4+2];sample[i*4+3]=axisSide(j)
 }
 let uri;
 try{
  const code=[icpTree,icpNearest,axisEstimate].map(f=>f.toString()).join('\n')+
   '\nonmessage=e=>{try{postMessage(axisEstimate(e.data))}catch(err){postMessage({error:err.message})}}';
  uri=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
  const worker=axisJob=new Worker(uri);
  el('axisAuto').disabled=true;axisInfo.textContent='Porovnávám protilehlé paprsky…';
  worker.onerror=event=>{event.preventDefault();if(worker===axisJob){axisStop();axisInfo.textContent='Výpočet selhal. Lze použít ruční posun.'}};
  worker.onmessage=({data:r})=>{
   if(worker!==axisJob)return;
   axisStop();
   if(r.error){axisInfo.textContent=r.error;axisUpdate(false);return}
   axisRange.value=r.mm;axisUpdate(true);
   const mm=x=>x.toLocaleString('cs-CZ',{maximumFractionDigits:1});
   axisInfo.textContent='Medián vzdáleností · '+mm(r.before)+' → '+mm(r.after)+' mm · '+fmt(r.n)+' kontrolních bodů. Ověř pohledem.'
  };
  worker.postMessage(sample,[sample.buffer])
 }catch{axisStop();axisInfo.textContent='Nelze spustit výpočet. Použij ruční posun.'}
 finally{if(uri)URL.revokeObjectURL(uri)}
};
window.addEventListener('pagehide',axisStop);
