// Orthogonal least squares. The smallest eigenvector of a symmetric covariance
// gives the unoriented surface normal. Reject line-like neighbourhoods.
function surfaceNormal(points){
 if(points.length<8)return null;
 const c=[0,0,0],a=new Float64Array(9),v=[1,0,0,0,1,0,0,0,1];
 for(const p of points)for(let j=0;j<3;j++)c[j]+=p[j]/points.length;
 for(const p of points)for(let i=0;i<3;i++)for(let j=0;j<3;j++)a[3*i+j]+=(p[i]-c[i])*(p[j]-c[j]);
 for(let k=0;k<12;k++){
  let i=0,j=1;
  if(Math.abs(a[2])>Math.abs(a[1]))j=2;
  if(Math.abs(a[5])>Math.abs(a[3*i+j])){i=1;j=2}
  if(Math.abs(a[3*i+j])<1e-12)break;
  const phi=.5*Math.atan2(2*a[3*i+j],a[4*j]-a[4*i]),co=Math.cos(phi),si=Math.sin(phi);
  function turn(m,x,y){
   const t=m[x];m[x]=co*t-si*m[y];m[y]=si*t+co*m[y];
  }
  for(let r=0;r<3;r++){turn(a,3*r+i,3*r+j);turn(v,3*r+i,3*r+j)}
  for(let r=0;r<3;r++)turn(a,3*i+r,3*j+r);
 }
 const [l,h,b]=[0,1,2].sort((x,y)=>a[4*x]-a[4*y]);
 if(a[4*h]<1e-10||a[4*h]<a[4*b]*.08)return null;
 return {c,n:[v[l],v[l+3],v[l+6]],noise:Math.max(0,a[4*l])/a[4*h]};
}
function surfaces(views,step=.02){
 if(!views.length||![.015,.02,.03].includes(step)||views.some(p=>p.length%3||p.length<240)||views.reduce((s,p)=>s+p.length/3,0)>3000000)
  throw Error('Použij výřezy od 80 bodů, dohromady do 3 milionů.');
 const cells=new Map(),near=[],wide=[],origin=views[0].slice(0,3);
 for(let i=-2;i<=2;i++)for(let j=-2;j<=2;j++)for(let k=-2;k<=2;k++){
  const d=i*65536**2+j*65536+k;
  wide.push(d);if(d&&Math.max(Math.abs(i),Math.abs(j),Math.abs(k))<=1)near.push(d);
 }
 const keys=views.map(p=>{
  const ids=new Float64Array(p.length/3);
  for(let i=0;i<p.length;i+=3){
   let key=0;
   for(let j=0;j<3;j++){
    const x=Math.floor(p[i+j]/step)-Math.floor(origin[j]/step);
    if(!(Math.abs(x)<32760))throw Error('Zkontroluj zarovnání.');
    key=key*65536+x;
   }
   ids[i/3]=key;
   let t=cells.get(key);
   if(!t){
    if(cells.size>=120000)throw Error('Zmenši výřez nebo zvětši buňku.');
    cells.set(key,t={key,p:[0,0,0],size:0,id:0});
   }
   t.size++;
   for(let j=0;j<3;j++)t.p[j]+=p[i+j];
  }
  return ids;
 });
 for(const t of cells.values())for(let j=0;j<3;j++)t.p[j]/=t.size;
 const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
 const dist=(q,p)=>Math.abs(dot(q.n,p)-dot(q.n,q.c));
 const seeds=[];
 for(const t of cells.values()){
  const pts=[];
  for(const d of wide){
   const u=cells.get(t.key+d);
   if(u&&Math.hypot(u.p[0]-t.p[0],u.p[1]-t.p[1],u.p[2]-t.p[2])<step*2.7)pts.push(u.p);
  }
  t.fit=surfaceNormal(pts);
  if(t.fit&&t.fit.noise<.25)seeds.push(t);
 }
 seeds.sort((a,b)=>a.fit.noise-b.fit.noise);
 const parts=[];
 for(const seed of seeds){
  if(seed.used||seed.fit.noise>.14)continue;
  const list=[seed];seed.used=true;
  for(const t of list)for(const d of near){
   const u=cells.get(t.key+d);
   if(!u||u.used||!u.fit||u.fit.noise>.25)continue;
   if(Math.abs(dot(t.fit.n,u.fit.n))<.90||Math.abs(dot(seed.fit.n,u.fit.n))<.82)continue;
   if(dist(seed.fit,u.p)>step*1.6||dist(t.fit,u.p)>step*.92||dist(u.fit,t.p)>step*.92)continue;
   u.used=true;list.push(u);
  }
  if(list.length<30)continue;
  const plane=surfaceNormal(list.map(x=>x.p));
  if(!plane||plane.noise>.16)continue;
  parts.push({list,plane});
 }
 parts.sort((a,b)=>b.list.length-a.list.length);
 const chosen=parts.slice(0,12);
 if(!chosen.length)throw Error('Nenalezena stabilní plocha. Zkus jinou velikost buňky.');
 chosen.forEach(({list},i)=>{for(const t of list)t.id=i+1});
 // Attach only one ring at the boundary. Never propagate through uncertain edges.
 const border=[];
 for(const t of cells.values())if(!t.id){
  let id=0,best=.86*step;
  for(const d of near){
   const u=cells.get(t.key+d);if(!u?.id)continue;
   const f=chosen[u.id-1].plane,delta=dist(f,t.p);
   if(delta<best&&(!t.fit||Math.abs(dot(f.n,t.fit.n))>.72)){best=delta;id=u.id}
  }
  if(id)border.push([t,id]);
 }
 for(const [t,i] of border)t.id=i;
 const counts=new Array(chosen.length+1).fill(0);
 const labels=keys.map(ids=>Uint8Array.from(ids,k=>{const id=cells.get(k).id;counts[id]++;return id}));
 // Split protrusions on either side of the largest patch. The clearance band
 // stays unassigned so contact points cannot merge two separate components.
 const largest=chosen[0],sideLabels=views.map(p=>new Uint8Array(p.length/3));
 const total=counts.reduce((a,b)=>a+b,0);
 const sides=[];
 if(counts[1]>=total*.1){
  const f=largest.plane;
  const axis=[0,1,2].sort((a,b)=>Math.abs(f.n[b])-Math.abs(f.n[a]))[0];
  const sign=Math.sign(f.n[axis]);
  for(const t of cells.values()){
   const h=sign*(dot(t.p,f.n)-dot(f.c,f.n));
   t.side=t.id===1||Math.abs(h)<=1.25*step?0:Math.sign(h);
  }
  for(const seed of cells.values()){
   if(!seed.side||seed.visited)continue;
   const list=[seed];seed.visited=true;
   for(const t of list)for(const d of near){
    const u=cells.get(t.key+d);
    if(u&&!u.visited&&u.side===seed.side){u.visited=true;list.push(u)}
   }
   if(list.length>=16)sides.push({list,side:seed.side});
  }
  sides.sort((a,b)=>b.list.length-a.list.length);sides.splice(12);
  sides.forEach((s,i)=>{
   s.count=0;s.direction=(s.side>0?'+':'−')+'XYZ'[axis];
   for(const t of s.list)t.cluster=i+1;
   delete s.list;
  });
  keys.forEach((ids,v)=>ids.forEach((k,i)=>{
   const id=cells.get(k).cluster;
   if(!id)return;
   const p=views[v],j=3*i;
   const h=sign*(p[j]*f.n[0]+p[j+1]*f.n[1]+p[j+2]*f.n[2]-dot(f.c,f.n));
   if(h*sides[id-1].side>step){sideLabels[v][i]=id;sides[id-1].count++}
  }));
 }
 return {labels,counts,sideLabels,sides,weak:counts[1]<total*.1,angles:chosen.map(x=>Math.round(Math.acos(Math.min(1,Math.abs(x.plane.n[2])))*180/Math.PI))};
}
function regionMask(n,prior,labels,id,invert){
 const mask=new Uint8Array(Math.ceil(n/8));
 let j=0,count=0;
 for(let i=0;i<n;i++){
  if(prior&&!(prior[i>>3]&(1<<(i&7))))continue;
  if((labels[j++]===id)!==invert){mask[i>>3]|=1<<(i&7);count++}
 }
 if(j!==labels.length)throw Error('Výřez se změnil.');
 return {mask,count};
}
