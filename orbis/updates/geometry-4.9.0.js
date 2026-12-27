// Occupied cells index exact radius queries. No averaging or reordering.
async function noiseMask(p,level,progress){
 const n=p.length/4,mask=new Uint8Array(n),link=new Int32Array(n),grid=new Map();
 const Y=65536,Z=Y*Y,step=.055,min=level===1?2:5;
 const deltas=[0];
 for(let z=-1;z<=1;z++)for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++)if(x||y||z)deltas.push(x+y*Y+z*Z);
 const key=(x,y,z)=>Math.floor(x/step)+Math.floor(y/step)*Y+Math.floor(z/step)*Z;
 let last=0;
 for(let i=0;i<n;i++){
  const j=4*i,x=p[j],y=p[j+1],z=p[j+2],k=key(x,y,z);
  if(Math.max(Math.abs(x),Math.abs(y),Math.abs(z))>1600)throw Error('Mimo rozsah filtru.');
  if(grid.size>=1800000&&!grid.has(k))throw Error('Příliš velká mřížka pro filtr.');
  link[i]=grid.get(k)||0;grid.set(k,i+1);
  if(!(i%32768)&&performance.now()-last>55){await progress(.24*i/n);last=performance.now()}
 }
 for(let i=0;i<n;i++){
  const j=4*i,x=p[j],y=p[j+1],z=p[j+2],k=key(x,y,z);
  const r2=Math.min(step,.016+.010*Math.sqrt(x*x+y*y+z*z))**2;
  let hits=0;
  outer:for(const d of deltas){
   for(let v=(grid.get(k+d)||0)-1;v>=0;v=link[v]-1){
    if(v===i)continue;
    const t=v*4;
    if((p[t]-x)**2+(p[t+1]-y)**2+(p[t+2]-z)**2<=r2&&++hits>=min){mask[i]=1;break outer}
   }
  }
  if(!(i%8192)&&performance.now()-last>55){await progress(.24+.76*i/n);last=performance.now()}
 }
 return mask
}
// A narrow connection is not enough to merge two supported cores.
// Grow their boundaries simultaneously. If no stable split exists keep the group.
function separateCores(group,count,mode,lookup,offsets){
 const original=[{group,count}];
 if(!mode||group.length<32||count<160)return original;
 const seeds=[],cores=[];
 for(const v of group){
  let degree=0;
  for(const d of offsets)if(lookup(v.key+d)?.id===-1)degree++;
  v.core=degree>=(mode===2?4:3);v.region=0
 }
 for(const v of group){
  if(!v.core||v.region)continue;
  const cells=[v];v.region=-1;let mass=0;
  for(let i=0;i<cells.length;i++){
   const u=cells[i];mass+=u.n;
   for(const d of offsets){
    const t=lookup(u.key+d);
    if(t?.id===-1&&t.core&&!t.region){t.region=-1;cells.push(t)}
   }
  }
  if(cells.length>=Math.max(7,Math.ceil(group.length*.009))&&mass>=Math.max(60,count*.008)){
   const id=cores.push({group:[],count:0});
   for(const u of cells){u.region=id;seeds.push(u)}
  }
 }
 if(cores.length<2||seeds.length<group.length*.12)return original;
 for(let i=0;i<seeds.length;i++){
  const u=seeds[i],dest=cores[u.region-1];dest.group.push(u);dest.count+=u.n;
  for(const d of offsets){
   const t=lookup(u.key+d);
   if(t?.id===-1&&t.region<=0){t.region=u.region;seeds.push(t)}
  }
 }
 return seeds.length===group.length?cores:original
}
function patchSingleGaps(radius,cols,jump,edge,g){
 const fill=[],N=radius.length;
 for(let i=cols;i<N-cols;i++){
  if(radius[i])continue;
  const l=i%cols?i-1:i+cols-1,r=i%cols===cols-1?i-cols+1:i+1;
  if(!radius[l]||!radius[r]||!radius[i-cols]||!radius[i+cols])continue;
  let lo=Infinity,hi=0,total=0,n=0;
  for(const j of [l,r,i-cols,i+cols,l-cols,l+cols,r-cols,r+cols]){
   const v=radius[j];if(!v)continue;
   lo=Math.min(lo,v);hi=Math.max(hi,v);n++;total+=v
  }
  if(n>=6&&hi-lo<=Math.min(.04,jump)&&hi*g<=edge*.8)fill.push(i,total/n)
 }
 for(let j=0;j<fill.length;j+=2)radius[fill[j]]=fill[j+1];
 return fill.length/2
}
