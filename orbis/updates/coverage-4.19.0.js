// Inputs are aligned XYZ in metres. Only occupied cells contribute to overlap.
function coverage(views,step=.02,origins=[],base=false){
 if(!views.length||views.length>30||![.015,.02,.03].includes(step)||views.some(p=>p.length%3||p.length<240)||views.reduce((n,p)=>n+p.length/3,0)>3000000)
  throw Error('Vyber 1 až 30 výřezů od 80 bodů, celkem do 3 milionů.');
 const size=step*2, cells=new Map(), B=65536, A=B*B, offset=views[0].slice(0,3);
 let bottom=Infinity;
 for(const p of views)for(let i=2;i<p.length;i+=3)bottom=Math.min(bottom,p[i]);
 const keys=views.map((p,v)=>{
  const ids=new Float64Array(p.length/3);
  for(let i=0;i<p.length;i+=3){
   if(base&&p[i+2]<bottom+size){ids[i/3]=NaN;continue}
   let key=0;
   for(let j=0;j<3;j++){
    const x=Math.floor(p[i+j]/size)-Math.floor(offset[j]/size);
    if(!(Math.abs(x)<32760))throw Error('Zkontroluj souřadnice.');
    key=key*B+x;
   }
   ids[i/3]=key;
   let t=cells.get(key);
   if(!t){
    if(cells.size>=120000)throw Error('Zmenši výřez nebo zvětši krok.');
    cells.set(key,t={key,p:[0,0,0],n:0,bits:0,id:0});
   }
   t.bits|=1<<v;t.n++;
   for(let j=0;j<3;j++)t.p[j]+=p[i+j];
  }
  return ids;
 });
 for(const t of cells.values())t.p=t.p.map(x=>x/t.n);
 // First grow tight patches. Join across a seam only with distinct contacts.
 const near=[],patches=[],edges=new Map();
 for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(let k=-1;k<=1;k++)
  if(i||j||k)near.push(i*A+j*B+k);
 const dist=(t,u)=>Math.hypot(...t.p.map((x,j)=>x-u.p[j]))/size;
 for(const seed of cells.values()){
  if(seed.patch)continue;
  const list=[seed],patch={id:patches.length,list};
  seed.patch=patch;patches.push(patch);
  for(const t of list)for(const d of near){
   const u=cells.get(t.key+d);
   if(u&&!u.patch&&dist(t,u)<=1.18){u.patch=patch;list.push(u)}
  }
 }
 for(const t of cells.values())for(const d of near){
  const u=cells.get(t.key+d);
  if(!u||t.patch.id>=u.patch.id||dist(t,u)>1.85)continue;
  const key=t.patch.id*120001+u.patch.id;
  let e=edges.get(key);
  if(!e)edges.set(key,e={a:t.patch,b:u.patch,left:new Set(),right:new Set(),common:0});
  e.left.add(t.key);e.right.add(u.key);e.common|=t.bits&u.bits;
 }
 function root(p){while(p.parent){p.parent=p.parent.parent||p.parent;p=p.parent}return p}
 const multi=n=>!!(n&(n-1));
 for(const e of edges.values()){
  const a=root(e.a),b=root(e.b);
  if(a!==b&&Math.min(e.left.size,e.right.size)>=(multi(e.common)?2:4))b.parent=a;
 }
 const groups=new Map();
 for(const patch of patches){
  const key=root(patch);
  if(!groups.has(key))groups.set(key,{parts:0,list:[],counts:views.map(()=>0),n:0});
  const g=groups.get(key);g.parts++;
  for(const t of patch.list){t.g=g;g.list.push(t);g.n+=t.n}
 }
 keys.forEach((ids,v)=>ids.forEach(k=>{if(Number.isFinite(k))cells.get(k).g.counts[v]++}));
 const chosen=[...groups.values()].filter(g=>g.counts.every(n=>n>=80)).sort((a,b)=>b.n-a.n).slice(0,12);
 if(!chosen.length)throw Error('Chybí souvislý objekt s 80 body v každém výřezu. Zkontroluj zarovnání nebo skryj slabou vrstvu.');
 const reports=chosen.map((g,i)=>{
  const lo=[Infinity,Infinity,Infinity],hi=lo.map(x=>-x),map=[];
  let shared=0;
  for(const t of g.list){
   t.id=i+1;
   let n=0;for(let bits=t.bits;bits;bits&=bits-1)n++;
   if(n>1)shared++;
   t.p.forEach((x,j)=>{lo[j]=Math.min(lo[j],x);hi[j]=Math.max(hi[j],x)});
   map.push(...t.p,n);
  }
  const center=lo.map((x,j)=>(x+hi[j])/2),angles=[];
  for(const o of origins){
   if(o&&Math.hypot(o[0]-center[0],o[1]-center[1])>size)
    angles.push((Math.atan2(o[1]-center[1],o[0]-center[0])*180/Math.PI+360)%360);
  }
  angles.sort((a,b)=>a-b);
  let gap=0,next=null;
  angles.forEach((a,j)=>{
   const span=(angles[j+1]??angles[0]+360)-a;
   if(span>gap){gap=span;next=(a+span/2)%360}
  });
  return {parts:g.parts,counts:g.counts,total:g.list.length,shared,size,center,angles,gap,next,map:new Float32Array(map)};
 });
 const counts=[keys.reduce((s,x)=>s+x.length,0)-chosen.reduce((s,g)=>s+g.n,0),...chosen.map(g=>g.n)];
 return {reports,counts,names:chosen.map((g,i)=>'Objekt '+(i+1)+' · '+g.n+' b.'),sides:[],labels:keys.map(ids=>Uint8Array.from(ids,k=>cells.get(k)?.id||0))};
}
