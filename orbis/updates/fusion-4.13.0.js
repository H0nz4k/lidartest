// Inputs in metres. Crops stay attached to their source after pose refinement.
function cropPoints(p,{m,lo,hi}){
 if(![m,lo,hi].every((v,i)=>Array.isArray(v)&&v.length===(i?3:12)&&v.every(Number.isFinite))||lo.some((x,j)=>x>=hi[j]))throw Error('Neplatný výřez');
 const out=new Float32Array(p.length);
 let n=0;
 outer:for(let i=0;i<p.length;i+=3){
  for(let j=0;j<3;j++){
   const k=4*j,v=m[k]*p[i]+m[k+1]*p[i+1]+m[k+2]*p[i+2]+m[k+3];
   if(v<lo[j]||v>hi[j])continue outer;
  }
  out[n++]=p[i];out[n++]=p[i+1];out[n++]=p[i+2];
 }
 if(n<240)throw Error('Ve výřezu je méně než 80 bodů. Zvětši oblast.');
 return out.slice(0,n);
}
function fuse(views,step=.02){
 if(views.length<2||![.005,.01,.02,.04].includes(step))throw Error('Vyber aspoň dvě stanoviště a platný krok.');
 const cells=new Map(),scores=[],refs=[];
 function hit(points,tree){
  let count=0;
  for(let i=0;i<points.length;i+=3)if(tree.nearest(points[i],points[i+1],points[i+2],.03**2)>=0)count++;
  return count<30?0:3*count/points.length;
 }
 for(const p of views){
  const a=thin(p,.015,20000),tree=index(a);
  if(refs.length){
   const score=Math.max(...refs.map(b=>Math.min(hit(a,b),hit(b.p,tree))));
   if(score<.25)throw Error('Slabý překryv u vrstvy č. '+(refs.length+1)+'. Zkontroluj polohu a dolaď ICP.');
   scores.push(score);
  }
  refs.push(tree);
  // One centroid per station and cell, then equal weights across stations.
  const local=new Map();
  for(let i=0;i<p.length;i+=3){
   const x=p[i],y=p[i+1],z=p[i+2],key=Math.floor(x/step)+','+Math.floor(y/step)+','+Math.floor(z/step);
   let v=local.get(key);
   if(!v)local.set(key,v=[0,0,0,0]);
   v[0]+=x;v[1]+=y;v[2]+=z;v[3]++;
   if(local.size>400000)throw Error('Zvětši krok nebo zmenši oblast.');
  }
  for(const [key,v] of local){
   let c=cells.get(key);
   if(!c)cells.set(key,c=[0,0,0,0]);
   for(let j=0;j<3;j++)c[j]+=v[j]/v[3];
   c[3]++;
   if(cells.size>400000)throw Error('Zvětši krok nebo zmenši oblast.');
  }
 }
 const points=new Float32Array(cells.size*3),support=new Uint16Array(cells.size);
 let i=0,shared=0;
 for(const v of cells.values()){
  support[i]=v[3];if(v[3]>1)shared++;
  for(let j=0;j<3;j++)points[i*3+j]=v[j]/v[3];
  i++;
 }
 return {points,support,shared,scores};
}
