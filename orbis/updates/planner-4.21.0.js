// Outdoor presets mirror HanzScan turnProfiles, not the mesh voxel size.
function scanPreset(range){
 if(!Number.isFinite(range)||range<.5||range>6)return null;
 const [name,turns,hd,mm,band]=range<1.5?['Dřevo · detail',24,50,5,'0,5–1,5']:range<=3?['Strom',18,75,10,'1,5–3']:['Pozemek',12,100,10,'3–6'];
 return {name,turns,hd,mm,band,ramp:800};
}
function scanPlan(m,origins){
 const v=m.vertices,h=m.h,lo=[Infinity,Infinity,Infinity],hi=lo.map(x=>-x);
 const sub=(a,b)=>a.map((x,j)=>x-b[j]),dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
 const unit=a=>{const n=Math.hypot(...a)||1;return a.map(x=>x/n)};
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 for(const p of v)p.forEach((x,j)=>{lo[j]=Math.min(lo[j],x);hi[j]=Math.max(hi[j],x)});
 const center=lo.map((x,j)=>(x+hi[j])/2),extent=Math.max(...sub(hi,lo));
 const stations=origins.filter(o=>o.length===3&&o.every(Number.isFinite));
 const result={stations,center,zones:[]};
 if(!v.length||!stations.length||!m.boundary.length)return result;
 const z=stations.map(o=>o[2]).sort((a,b)=>a-b)[Math.floor(stations.length/2)];
 const radius=Math.max(4*h,Math.min(.42,extent*.16));
 const byEdge=new Map(),index=(a,b)=>Math.min(a,b)*1000000+Math.max(a,b);
 m.boundary.forEach(([a,b],i)=>byEdge.set(index(a,b),i));
 const edges=[],tris=[];
 for(const face of m.faces){
  const [a,b,c]=face.map(i=>v[i]),u=sub(b,a),w=sub(c,a);
  tris.push({a,u,w,lo:a.map((x,j)=>Math.min(x,b[j],c[j])),hi:a.map((x,j)=>Math.max(x,b[j],c[j]))});
  for(let j=0;j<3;j++){
   const x=face[j],y=face[(j+1)%3],i=byEdge.get(index(x,y));
   if(i===undefined)continue;
   const t=sub(v[y],v[x]),p=v[x].map((s,k)=>s+t[k]*.5),n=unit(cross(u,w));
   edges.push({i,p,n,out:unit(cross(t,n)),len:Math.hypot(...t)});
  }
 }
 // Split long boundaries into local targets, avoiding a single centroid inside the object.
 const bins=new Map();
 for(const e of edges){
  const k=e.p.map((x,j)=>Math.floor((x-lo[j])/radius)).join(',');
  if(!bins.has(k))bins.set(k,{w:0,p:[0,0,0]});
  const g=bins.get(k);g.w+=e.len;e.p.forEach((x,j)=>g.p[j]+=x*e.len);
 }
 function blocked(o,p){
  const d=sub(p,o),end=1-.5*h/Math.hypot(...d);
  const low=p.map((x,j)=>Math.min(o[j],x)),high=p.map((x,j)=>Math.max(o[j],x));
  for(const t of tris){
   if(t.hi[0]<low[0]||t.lo[0]>high[0]||t.hi[1]<low[1]||t.lo[1]>high[1]||t.hi[2]<low[2]||t.lo[2]>high[2])continue;
   const a=cross(d,t.w),det=dot(t.u,a);
   if(Math.abs(det)<1e-12)continue;
   const s=sub(o,t.a),u=dot(s,a)/det;
   if(u<0||u>1)continue;
   const q=cross(s,t.u),b=dot(d,q)/det;
   if(b<0||u+b>1)continue;
   const l=dot(t.w,q)/det;
   if(l>0&&l<end)return true;
  }
  return false;
 }
 const seeds=[];
 for(const g of [...bins.values()].sort((a,b)=>b.w-a.w).slice(0,40)){
  const p=g.p.map(x=>x/g.w);
  if(seeds.some(s=>Math.hypot(...sub(p,s))<radius*1.6))continue;
  const near=edges.filter(e=>Math.hypot(...sub(e.p,p))<radius);
  if(near.length<4)continue;
  seeds.push(p);
  const sample=Array.from({length:Math.min(12,near.length)},(_,i)=>near[Math.floor(i*near.length/Math.min(12,near.length))]);
  const distance=extent<1.6?1:extent<5.5?2.2:4;
  const choices=[];
  for(let angle=0;angle<360;angle+=15){
   const u=Math.cos(angle*Math.PI/180),w=Math.sin(angle*Math.PI/180);
   const o=[p[0]+distance*u,p[1]+distance*w,z];
   const novelty=Math.min(...stations.map(s=>Math.acos(Math.max(-1,Math.min(1,dot(unit(sub(s,p)),unit(sub(o,p))))))));
   if(novelty<.35)continue;
   let clearance=Infinity;
   for(const a of v)clearance=Math.min(clearance,(o[0]-a[0])**2+(o[1]-a[1])**2);
   if(clearance<.25)continue;
   let weight=0;
   for(const e of sample){
    const dir=unit(sub(o,e.p));
    weight+=.35+.4*Math.max(0,dot(dir,e.out))+.25*Math.abs(dot(dir,e.n));
   }
   choices.push({angle,o,score:weight/sample.length*(.35+.65*Math.min(1,novelty/1.9))});
  }
  let best=null;
  for(const c of choices.sort((a,b)=>b.score-a.score)){
   if(best&&c.score<=best.score)break;
   const seen=sample.filter(e=>!blocked(c.o,e.p)).length;
   if(seen<Math.ceil(.6*sample.length))continue;
   const score=c.score*seen/sample.length;
   if(!best||score>best.score)best={...c,score,seen};
  }
  if(best){
   result.zones.push({...best,p,ids:near.map(e=>e.i),samples:sample.length,distance,priority:best.score*near.reduce((s,e)=>s+e.len,0)});
  }
  if(result.zones.length===3||seeds.length===6)break;
 }
 result.zones.sort((a,b)=>b.priority-a.priority);
 return result;
}
