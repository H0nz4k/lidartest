// Local signed-distance field in voxel units. Unknown samples stay unknown.
function reconstruct(views,h=.03,smooth=true,fill=false,origins=[]){
 if(!views.length||![.015,.02,.03,.04,.06].includes(h)||views.some(p=>p.length%3||p.length<3)||views.reduce((s,p)=>s+p.length/3,0)>3000000)throw Error('Zkontroluj výběr, nejvýše 3 miliony bodů.');
 const offset=Array.from(views[0].slice(0,3)),D=[1,65536,4294967296],cells=new Map(),field=new Map();
 const key=p=>p[0]+p[1]*D[1]+p[2]*D[2],sub=(p,q)=>p.map((x,j)=>x-q[j]),dot=(p,q)=>p[0]*q[0]+p[1]*q[1]+p[2]*q[2];
 const dist=(p,q)=>Math.hypot(p[0]-q[0],p[1]-q[1],p[2]-q[2]);
 const cross=(a,b)=>a.map((_,j)=>a[(j+1)%3]*b[(j+2)%3]-a[(j+2)%3]*b[(j+1)%3]);
 views.forEach((v,i)=>{
  for(let j=0;j<v.length;j+=3){
   const p=offset.map((x,k)=>(v[j+k]-x)/h);
   if(p.some(x=>!(Math.abs(x)<32000)))throw Error('Neplatné souřadnice.');
   const k=key(p.map(Math.floor));let t=cells.get(k);
   if(!t){
    if(cells.size>=65000)throw Error('Zvětši krok nebo zmenši výřez.');
    cells.set(k,t={k,p:[0,0,0],n:0,station:i});
   }
   for(let a=0;a<3;a++)t.p[a]+=p[a];t.n++;
  }
 });
 const ring=[];
 for(let i=-2;i<=2;i++)for(let j=-2;j<=2;j++)for(let k=-2;k<=2;k++)ring.push(key([i,j,k]));
 for(const t of cells.values())t.p=t.p.map(x=>x/t.n);
 for(const t of cells.values()){
  const pts=[];
  for(const d of ring){
   const u=cells.get(t.k+d);
   if(u&&dist(t.p,u.p)<2.65)pts.push(u.p);
  }
  const fit=surfaceNormal(pts);
  if(!fit||fit.noise>.26||Math.abs(dot(fit.n,sub(t.p,fit.c)))>.82)continue;
  t.fit=fit;
 }
 // Propagate signs only across locally compatible tangent planes.
 for(const seed of cells.values()){
  if(!seed.fit||seed.done)continue;
  const list=[seed];seed.done=true;
  let vote=0;
  for(const t of list){
   const o=origins[t.station]||[0,0,0],n=t.fit.n;
   vote+=Math.sign(dot(n,offset.map((x,j)=>o[j]-x-h*t.p[j])));
   for(const d of ring){
    const u=cells.get(t.k+d);
    if(!u?.fit||u.done||dist(t.p,u.p)>2.25||Math.abs(dot(n,u.fit.n))<.72||Math.abs(dot(n,sub(t.p,u.p)))>.85)continue;
    if(dot(n,u.fit.n)<0)u.fit.n=u.fit.n.map(x=>-x);
    u.done=true;list.push(u);
   }
  }
  if(list.length<6)continue;
  for(const t of list){
   const n=t.fit.n.map(x=>vote<0?-x:x),b=t.p.map(Math.floor);
   const shift=smooth?.65*dot(n,sub(t.fit.c,t.p)):0;
   for(let x=b[0]-1;x<=b[0]+2;x++)for(let y=b[1]-1;y<=b[1]+2;y++)for(let z=b[2]-1;z<=b[2]+2;z++){
    const p=[x,y,z],r=dist(p,t.p);
    if(r>1.85)continue;
    const s=dot(n,sub(p,t.p))-shift,w=(1.9-r)**2,k=key(p);
    let a=field.get(k);
    if(!a){
     if(field.size>=300000)throw Error('Zvětši krok sítě.');
     field.set(k,a={k,p,s:0,w:0,n:[0,0,0],min:r});
    }
    a.s+=s*w;a.w+=w;a.min=Math.min(a.min,r);
    for(let i=0;i<3;i++)a.n[i]+=w*n[i];
   }
  }
 }
 for(const [k,a] of field){
  if(Math.hypot(...a.n)<.78*a.w||a.min>1.55)field.delete(k);
  else a.s/=a.w;
 }
 // One dual vertex per active cube. Orient each quad toward positive distance.
 const cubes=new Map(),quads=[];
 for(const a of field.values())for(let j=0;j<3;j++){
  const b=field.get(a.k+D[j]);
  if(!b||(a.s<0)===(b.s<0)||dot(a.n,b.n)<.65*a.w*b.w||Math.abs(a.s-b.s)>1.45)continue;
  const p=a.p.slice();p[j]+=a.s/(a.s-b.s);
  const u=D[(j+1)%3],v=D[(j+2)%3];
  const q=[0,u,u+v,v].map(d=>{
   const k=a.k-d;let t=cubes.get(k);
   if(!t)cubes.set(k,t={p:[0,0,0],n:0});
   for(let i=0;i<3;i++)t.p[i]+=p[i];t.n++;return t;
  });
  quads.push(a.s<0?q:q.reverse());
 }
 const points=[],faces=[],edges=new Map();
 for(const t of cubes.values())t.p=t.p.map(x=>x/t.n);
 const edge=(a,b)=>Math.min(a,b)*1000000+Math.max(a,b);
 function triangle(i,j,k){
  const n=cross(sub(points[j],points[i]),sub(points[k],points[i]));
  if(Math.hypot(...n)<.001)return;
  const pairs=[[i,j],[j,k],[k,i]];
  for(const [a,b] of pairs){
   const e=edges.get(edge(a,b));if(e&&(e.closed||e.a===a))return;
  }
  faces.push([i,j,k]);
  for(const [a,b] of pairs){
   const id=edge(a,b),e=edges.get(id);
   if(e)e.closed=true;else edges.set(id,{a,b,third:i+j+k-a-b});
  }
 }
 for(const q of quads){
  if(q.some((t,j)=>dist(t.p,q[(j+1)%4].p)>1.85))continue;
  if(dist(q[0].p,q[2].p)>dist(q[1].p,q[3].p))q.push(q.shift());
  const [a,b,c,d]=q.map(t=>t.id??(t.id=points.push(t.p)-1));
  triangle(a,b,c);triangle(a,c,d);
 }
 if(faces.length<8)throw Error('Chybí souvislá plocha. Zkus jiný krok nebo další pohled.');
 const supported=faces.length,out=new Map(),incoming=new Map();
 for(const e of edges.values())if(!e.closed){
  out.set(e.a,out.has(e.a)?null:e.b);incoming.set(e.b,(incoming.get(e.b)||0)+1);
 }
 const seen=new Set();let holes=0,patched=0;
 for(const start of out.keys()){
  if(seen.has(start))continue;
  const loop=[];let i=start;
  while(i!=null&&!seen.has(i)&&incoming.get(i)===1){
   seen.add(i);loop.push(i);i=out.get(i);
  }
  if(i!==start||loop.length<3||loop.length>8)continue;
  const center=[0,1,2].map(j=>loop.reduce((s,k)=>s+points[k][j],0)/loop.length);
  if(loop.some(k=>dist(points[k],center)>1.55))continue;
  const normals=loop.map((k,j)=>cross(sub(points[k],center),sub(points[loop[(j+1)%loop.length]],center)));
  const sum=[0,1,2].map(j=>normals.reduce((s,n)=>s+n[j],0));
  if(normals.some(n=>Math.hypot(...n)<.001||dot(n,sum)<=.72*Math.hypot(...n)*Math.hypot(...sum)))continue;
  // Only interior loops. An isolated island has no triangles on the outside.
  const inside=new Set(loop);
  if(loop.some((k,j)=>inside.has(edges.get(edge(k,loop[(j+1)%loop.length])).third)))continue;
  holes++;
  if(!fill)continue;
  const c=points.push(center)-1;
  loop.forEach((k,j)=>triangle(loop[(j+1)%loop.length],k,c));patched++;
 }
 const boundary=[];
 for(const e of edges.values())if(!e.closed)boundary.push([e.a,e.b]);
 const used=new Map(),vertices=[];
 for(const f of faces)for(let j=0;j<3;j++){
  const i=f[j];
  if(!used.has(i))used.set(i,vertices.push(points[i].map((x,k)=>x*h+offset[k]))-1);
  f[j]=used.get(i);
 }
 return {vertices,faces,supported,boundary:boundary.map(e=>e.map(i=>used.get(i))),holes,patched,h,smooth};
}
function meshFile(m,stl=false){
 const lines=[stl?'solid ORBIS':'# ORBIS 4.20.0 metres'];
 if(!stl)for(const p of m.vertices)lines.push('v '+p.join(' '));
 m.faces.forEach((f,i)=>{
  if(!stl){
   if(!i||i===m.supported)lines.push(i?'g inferred':'g supported');
   lines.push('f '+f.map(k=>k+1).join(' '));return;
  }
  const [a,b,c]=f.map(k=>m.vertices[k].map(x=>x*1000)),u=b.map((x,j)=>x-a[j]),v=c.map((x,j)=>x-a[j]);
  const n=u.map((_,j)=>u[(j+1)%3]*v[(j+2)%3]-u[(j+2)%3]*v[(j+1)%3]),l=Math.hypot(...n);
  lines.push('facet normal '+n.map(x=>x/l).join(' '),'outer loop',...[a,b,c].map(p=>'vertex '+p.join(' ')),'endloop','endfacet');
 });
 if(stl)lines.push('endsolid ORBIS');
 return lines.join('\n')+'\n';
}
