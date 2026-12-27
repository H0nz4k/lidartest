// Inputs in metres, common coordinate frame. Return labels in input order.
function profiles(views,mode,step=.02){
 if(!views.length||views.some(p=>p.length%3||p.length<240)||views.reduce((n,p)=>n+p.length/3,0)>3000000||![.015,.02,.03].includes(step))
  throw Error('Vyber 80 až 3 miliony bodů.');
 if(mode==='smooth'){
  const r=surfaces(views,step*2,true);
  return {...r,names:r.counts.slice(1).map((n,i)=>'Povrch '+(i+1)+' · '+n+' b.'),info:'Plynulá změna normál. Zkontroluj, zda se nespojily sousední plochy.'};
 }
 let seed=418;
 const rand=n=>Math.floor(n*((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296));
 const norm=a=>Math.hypot(...a),sub=(a,b)=>a.map((x,j)=>x-b[j]),dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
 const median=a=>{a.sort((x,y)=>x-y);return (a[Math.floor(a.length/2)]+a[Math.floor((a.length-1)/2)])/2};
 const samplePoints=[];
 for(const p of views){
  const a=sample(p,Math.ceil(48000/views.length));
  for(let i=0;i<a.length;i+=3)samplePoints.push([a[i],a[i+1],a[i+2]]);
 }
 const rows=[],names=[];
 function label(test){
  const counts=[0,...names.map(()=>0)];
  const labels=views.map(p=>{
   const a=new Uint8Array(p.length/3);
   for(let i=0;i<p.length;i+=3){
    const id=test([p[i],p[i+1],p[i+2]]);
    a[i/3]=id;counts[id]++;
   }
   return a;
  });
  if(!names.length||counts[1]<80)throw Error('Málo souvislých měření. Zmenši výřez nebo změň režim.');
  return {labels,counts,rows,names:names.map((s,i)=>s+' · '+counts[i+1]+' b.'),sideLabels:[],sides:[]};
 }
 if(mode==='line'){
  let pts=samplePoints;
  const gate=step*1.35;
  function distance(p,r){
   const b=sub(p,r.o),t=dot(b,r.v);
   return [Math.sqrt(Math.max(0,dot(b,b)-t*t)),t];
  }
  for(let part=0;part<6&&pts.length>=80;part++){
   let best=null,score=0;
   const probe=pts.length<800?pts:Array.from({length:800},()=>pts[rand(pts.length)]);
   for(let k=0;k<220;k++){
    const o=pts[rand(pts.length)],d=sub(pts[rand(pts.length)],o),length=norm(d);
    if(length<.16)continue;
    const r={o,v:d.map(x=>x/length)};
    let s=0;
    for(const p of probe){const e=distance(p,r)[0];if(e<gate)s+=1-(e/gate)**2}
    if(s>score){best=r;score=s}
   }
   if(!best)break;
   for(let k=0;k<4;k++){
    const group=pts.filter(p=>distance(p,best)[0]<=gate);
    if(group.length<30)break;
    const o=[0,1,2].map(j=>group.reduce((s,p)=>s+p[j],0)/group.length);
    const v=[0,0,0];
    for(const p of group){const d=sub(p,o),t=dot(d,best.v);for(let i=0;i<3;i++)v[i]+=t*d[i]}
    const length=norm(v);if(length<1e-10)break;
    best={o,v:v.map(x=>x/length)};
   }
   const offsets=pts.map(p=>distance(p,best)).filter(([d])=>d<gate).map(x=>x[1]).sort((a,b)=>a-b);
   if(offsets.length<65||offsets.length<samplePoints.length*.055)break;
   let start=0,end=0,lo=0;
   for(let i=1;i<offsets.length;i++){
    if(offsets[i]-offsets[i-1]>Math.max(.09,gate*4))lo=i;
    if(i-lo>end-start){start=lo;end=i}
   }
   best.lo=offsets[start];best.hi=offsets[end];
   const span=best.hi-best.lo;
   if(span<Math.max(.24,gate*10)||end-start<64)break;
   const inside=p=>{const [d,t]=distance(p,best);return d<=gate&&t>=best.lo-.01&&t<=best.hi+.01};
   const group=pts.filter(inside);
   const bins=new Set(group.map(p=>Math.floor(12*(distance(p,best)[1]-best.lo)/span)));
   if(bins.size<10)break;
   // Reject a stripe carved arbitrarily out of a broad, dense surface.
   const halo=pts.filter(p=>{const [d,t]=distance(p,best);return d>gate&&d<=gate*2.5&&t>=best.lo&&t<=best.hi}).length;
   if(halo>group.length*1.05)break;
   rows.push({...best,span,gate});names.push('Osa '+rows.length+' · '+span.toFixed(2)+' m');
   pts=pts.filter(p=>!inside(p));
  }
  return {...label(p=>rows.findIndex(r=>{const [d,t]=distance(p,r);return d<=r.gate&&t>=r.lo-.01&&t<=r.hi+.01})+1),info:'Délka pozorovaného úseku. Šířka pásma není průměr prvku.'};
 }
 const trunk=mode==='trunk',axis=trunk?2:['x','y','z'].indexOf(mode);
 if(axis<0)throw Error('Neplatná osa.');
 const u=(axis+1)%3,v=(axis+2)%3;
 let low=Infinity,high=-Infinity;
 for(const p of samplePoints){low=Math.min(low,p[axis]);high=Math.max(high,p[axis])}
 const size=high-low;
 if(size<.18)throw Error('Příliš krátký úsek.');
 const n=Math.max(4,Math.min(32,Math.round(size/(trunk?.36:.2)))),dz=size/n;
 const section=p=>Math.max(0,Math.min(n-1,Math.floor((p[axis]-low)/dz)));
 const bins=Array.from({length:n},()=>[]);
 for(const p of samplePoints)bins[section(p)].push([p[u],p[v]]);
 const error=(p,c)=>Math.abs(Math.hypot(p[0]-c.x,p[1]-c.y)-c.r);
 function fit(q){
  if(q.length<30)return [];
  const probe=q.length<=500?q:Array.from({length:500},()=>q[rand(q.length)]);
  const fits=[];
  for(let k=0;k<420;k++){
   const a=q[rand(q.length)],b=sub(q[rand(q.length)],a),c=sub(q[rand(q.length)],a);
   const det=2*(b[0]*c[1]-b[1]*c[0]);if(Math.abs(det)<.0001)continue;
   const x=(dot(b,b)*c[1]-dot(c,c)*b[1])/det,y=(dot(c,c)*b[0]-dot(b,b)*c[0])/det,r=Math.hypot(x,y);
   if(r<.025||r>1.3)continue;
   const f={x:a[0]+x,y:a[1]+y,r},gate=Math.min(step*1.8,r*.16);
   let s=0;
   for(const p of probe){const d=error(p,f);if(d<=gate)s+=1-(d/gate)**2}
   fits.push({...f,score:s/probe.length});
  }
  fits.sort((a,b)=>b.score-a.score);
  const out=[];
  for(const best of fits){
   if(best.score<.18||best.score<fits[0].score*.65||out.length>=14)break;
   if(out.some(f=>Math.hypot(f.x-best.x,f.y-best.y)<.02))continue;
   const gate=Math.min(step*2,best.r*.18);
   const hits=q.filter(p=>error(p,best)<=gate);
   if(hits.length<25||hits.length<q.length*.30)continue;
   const angles=hits.map(p=>Math.atan2(p[1]-best.y,p[0]-best.x)).sort((a,b)=>a-b);
   const sectors=new Set(angles.map(a=>Math.floor((a+Math.PI)*36/(2*Math.PI))%36));
   if(sectors.size<8)continue;
   let gap=angles[0]+2*Math.PI-angles.at(-1);
   for(let j=1;j<angles.length;j++)gap=Math.max(gap,angles[j]-angles[j-1]);
   if(gap>Math.PI*1.55)continue;
   out.push({...best,gate,arc:Math.round(360-gap*180/Math.PI),mad:median(hits.map(p=>error(p,best)))});
  }
  return out;
 }
 // Select a continuous path of strong hypotheses. Do not bridge empty slices.
 let longest=[],top=0,previous=[];
 for(const [i,q] of bins.entries()){
  const current=[];
  for(const c of fit(q)){
   let value=c.score,path=[];
   for(const prev of previous){
    const p=prev.path.at(-1),d=Math.hypot(c.x-p.x,c.y-p.y),dr=Math.abs(c.r-p.r);
    if(d>Math.min(.2,.35*dz+.035)||dr>Math.max(.02,.30*p.r))continue;
    const gain=prev.value+c.score-(d+dr)*.65;
    if(gain>value){path=prev.path;value=gain}
   }
   path=path.concat({...c,i,z:low+(i+.5)*dz});
   current.push({value,path});
   if(value>top){top=value;longest=path}
  }
  previous=current;
 }
 if(longest.length<Math.max(3,Math.ceil(n*.4)))throw Error('Málo návazných kruhových řezů. Ověř osu a výřez.');
 const r=median(longest.map(c=>c.r)),x=median(longest.map(c=>c.x)),y=median(longest.map(c=>c.y));
 for(const c of longest){
  if(!trunk&&(Math.abs(c.r-r)>Math.min(.18*r,step*2)||Math.hypot(c.x-x,c.y-y)>step*2))throw Error('Proměnlivá osa nebo poloměr. Zkus režim kmene.');
  rows.push(trunk?c:{...c,x,y,r});
 }
 const bySlice=new Map(rows.map(c=>[c.i,c]));
 names.push((trunk?'Kmen':'Válec')+' · '+rows.length+'/'+n+' řezů');
 const result=label(p=>{const c=bySlice.get(section(p));return c&&p[axis]>=low&&p[axis]<=high&&error([p[u],p[v]],c)<=c.gate?1:0});
 return {...result,axis,dz,n,info:'Odhad Ø '+Math.round(200*r)+' cm (medián). Jen naměřené oblouky, neověřeno měřidlem.'};
}
