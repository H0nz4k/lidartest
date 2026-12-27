// ORBIS 4.12.0. Propose reversible assemblies in metres, Z up.
function proposeAssemblies(p,parts){
 const {counts,labels,names,geometry}=parts;
 const groups=counts.map(()=>[]),seen=new Uint32Array(counts.length);
 for(let i=0;i<labels.length;i++){
  const id=labels[i],n=counts[id];
  if(!id||n<140)continue;
  const g=groups[id];
  if(seen[id]++>=Math.floor(g.length*n/Math.min(n,4096)))g.push([p[4*i],p[4*i+1],p[4*i+2]])
 }
 const items=[];
 for(const [id,g] of groups.entries()){
  if(!g.length||/^(Stěna|Strop|Podlaha|Šikmá)/.test(names[id]))continue;
  const axes=[0,1,2].map(k=>g.map(v=>v[k]).sort((a,b)=>a-b));
  const at=t=>axes.map(a=>a[Math.floor(t*(a.length-1))]);
  const l=at(.02),h=at(.98),mid=at(.5),[x,y,z]=l.map((v,k)=>h[k]-v),w=Math.hypot(x,y);
  const kind=geometry[id]?.label||'';
  items.push({id,g,l,h,mid,z,w,stem:kind.startsWith('Kmen'),
   top:kind.startsWith('Vodor')||(/^(Vodorovná|Deska|Pracovní)/.test(names[id])&&z<.21&&w>.5&&w<2.1),
   support:kind.startsWith('Svislý')||kind.startsWith('Úzký')})
 }
 // Require multiple different contact points on both parts, not just intersecting boxes.
 function contacts(a){
  const cell=.06,Y=65536,Z=Y*Y;
  const key=v=>Math.floor(v[0]/cell)+Y*Math.floor(v[1]/cell)+Z*Math.floor(v[2]/cell);
  const grid=new Map(),deltas=[];
  for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(let k=-1;k<=1;k++)deltas.push(i+j*Y+k*Z);
  for(const u of a.g){
   const k=key(u);if(!grid.has(k))grid.set(k,[]);
   const bucket=grid.get(k);if(bucket.length<32)bucket.push(u)
  }
  return b=>{
   const used=new Set(),other=new Set();
   let best=Infinity;
   for(const v of b.g){
    const k=key(v);
    for(const delta of deltas){
     const bucket=grid.get(k+delta);if(!bucket)continue;
     for(const u of bucket){
      const d=(u[0]-v[0])**2+(u[1]-v[1])**2+(u[2]-v[2])**2;
      if(d<cell*cell){used.add(key(u));other.add(k);best=Math.min(best,d)}
     }
    }
   }
   return {cells:Math.min(used.size,other.size),mm:Math.round(1000*Math.sqrt(best))}
  }
 }
 const candidates=[];
 for(const a of items.filter(t=>t.stem||t.top).sort((a,b)=>Number(b.stem)-Number(a.stem)||counts[b.id]-counts[a.id]).slice(0,24)){
  const near=contacts(a),links=[];
  for(const b of items){
   if(b===a||b.stem||b.l.some((v,i)=>v>a.h[i]+.13||a.l[i]>b.h[i]+.13))continue;
   let role='';
   if(a.stem){
    const end=b.l[2]>a.h[2]-.16?'horní':b.h[2]<a.l[2]+.16?'dolní':'';
    if(end&&b.z>.17&&b.w<1.6*a.w&&b.w>.3*a.w&&Math.hypot(b.mid[0]-a.mid[0],b.mid[1]-a.mid[1])<.52*a.w)role=end+' pokračování'
   }else if(b.z<.14&&b.w>.25&&b.w<1.45*a.w&&Math.abs(b.mid[2]-a.mid[2])<.055){
    role='navazující plocha'
   }else if(b.z>.3&&b.z<1.45&&b.w<.95&&b.z>(b.support ? .60 : 1.15)*b.w&&
      (b.support||b.w<.24)&&Math.min(Math.abs(b.h[2]-a.mid[2]),Math.abs(b.l[2]-a.mid[2]))<.13){
    role=b.mid[2]<a.mid[2]?'spodní prvek':'horní prvek'
   }
   if(!role)continue;
   const hit=near(b);
   if(hit.cells>=(b.w<.22?2:4)&&hit.mm<=45)links.push({id:b.id,role,...hit})
  }
  links.sort((a,b)=>b.cells-a.cells);
  if(!a.stem&&!geometry[a.id]&&!links.some(v=>v.role.endsWith('prvek')))continue;
  if(!links.length)continue;
  const members=[{id:a.id,role:a.stem?'střed kmene / sloupu':'vodorovný díl'},...links.slice(0,7)];
  const lower=members.filter(t=>t.role==='spodní prvek');
  const upper=members.some(t=>t.role==='horní prvek'&&items.find(v=>v.id===t.id).w>.23);
  const legs=lower.map(t=>items.find(x=>x.id===t.id));
  const pair=legs.some(v=>legs.some(u=>Math.hypot(u.mid[0]-v.mid[0],u.mid[1]-v.mid[1])>.21&&Math.abs(u.l[2]-v.l[2])<.09));
  const seat=pair&&upper&&a.w>.42&&a.w<1.05&&legs.every(t=>t.z>.28&&t.z<.64);
  const label=a.stem?'Kmen / sloup':seat?'Možná židle':pair?'Deska s podpěrami':lower.length||upper?'Vodorovné a svislé díly':'Spojená plocha';
  candidates.push({label,members})
 }
 // Different proposals may share a part, but never expand transitively.
 return candidates.filter((v,i)=>!candidates.slice(0,i).some(u=>v.members.every(x=>u.members.some(y=>y.id===x.id))))
}
