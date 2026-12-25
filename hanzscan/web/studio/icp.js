"use strict";
// Rigid registration in metres. All matrices are row-major 3x4, source -> map.
// Coarse hypotheses assume upright stations. ICP refines all six pose parameters.
const ICP=(()=>{
  const rad=Math.PI/180;
  function pose(a=0,x=0,y=0,z=0){
    const c=Math.cos(a*rad),s=Math.sin(a*rad);
    return [c,-s,0,x,s,c,0,y,0,0,1,z];
  }
  function transform(p,m,out=new Float32Array(p.length)){
    for(let i=0;i<p.length;i+=3){
      const x=p[i],y=p[i+1],z=p[i+2];
      for(let j=0;j<3;j++){
        const k=4*j;
        out[i+j]=m[k]*x+m[k+1]*y+m[k+2]*z+m[k+3];
      }
    }
    return out;
  }
  function compose(a,b){
    const m=[];
    for(let i=0;i<12;i+=4)for(let j=0;j<4;j++)
      m.push(a[i]*b[j]+a[i+1]*b[j+4]+a[i+2]*b[j+8]+(j===3?a[i+3]:0));
    return m;
  }
  // Deterministic reservoir, then equal weight per occupied voxel.
  function sample(p,n){
    if(p.length<=3*n)return p;
    const a=new Float32Array(p.subarray(0,n*3));
    let state=417;
    for(let i=n;i<p.length/3;i++){
      state=(Math.imul(1664525,state)+1013904223)>>>0;
      const j=Math.floor((i+1)*state/4294967296);
      if(j<n){a[3*j]=p[3*i];a[3*j+1]=p[3*i+1];a[3*j+2]=p[3*i+2];}
    }
    return a;
  }
  function thin(p,size,n){
    const bins=new Map();
    for(let i=0;i<p.length;i+=3){
      const x=p[i],y=p[i+1],z=p[i+2];
      const key=Math.floor(x/size)+","+Math.floor(y/size)+","+Math.floor(z/size);
      const b=bins.get(key);
      if(b){b[0]+=x;b[1]+=y;b[2]+=z;b[3]++;}
      else bins.set(key,[x,y,z,1]);
    }
    const a=new Float32Array(3*bins.size);
    let j=0;
    for(const b of bins.values())for(let k=0;k<3;k++)a[j++]=b[k]/b[3];
    return sample(a,n);
  }
  function center(p){
    const a=[0,0,0];
    for(let i=0;i<p.length;i+=3)for(let j=0;j<3;j++)a[j]+=p[i+j];
    return a.map(x=>x*3/p.length);
  }
  function extent(p){
    const c=center(p),r=[];
    for(let i=0;i<p.length;i+=3)r.push(Math.hypot(p[i]-c[0],p[i+1]-c[1],p[i+2]-c[2]));
    r.sort((a,b)=>a-b);
    return r[Math.floor(.92*r.length)];
  }
  // A single flat patch cannot constrain a general rigid pose reliably.
  function volume(p){
    const c=center(p);
    let a=0,b=0,d=0,e=0,f=0,g=0;
    for(let i=0;i<p.length;i+=3){
      const x=p[i]-c[0],y=p[i+1]-c[1],z=p[i+2]-c[2];
      a+=x*x;b+=x*y;d+=x*z;e+=y*y;f+=y*z;g+=z*z;
    }
    return (a*(e*g-f*f)-b*(b*g-d*f)+d*(b*f-d*e))/(a+e+g)**3;
  }
  // Bounded nearest-neighbour queries in a balanced 3D k-d tree.
  function index(p){
    function build(ids,axis){
      if(!ids.length)return null;
      ids.sort((i,j)=>p[i+axis]-p[j+axis]);
      const k=ids.length>>1,next=(axis+1)%3;
      return {i:ids[k],axis,l:build(ids.slice(0,k),next),r:build(ids.slice(k+1),next)};
    }
    const root=build(Array.from({length:p.length/3},(_,i)=>i*3),0);
    let x,y,z,best,id;
    function visit(node){
      if(!node)return;
      const i=node.i,a=x-p[i],b=y-p[i+1],c=z-p[i+2],d=a*a+b*b+c*c;
      if(d<best){best=d;id=i;}
      const delta=node.axis===0?a:node.axis===1?b:c;
      visit(delta<0?node.l:node.r);
      if(delta*delta<best)visit(delta<0?node.r:node.l);
    }
    return {p,nearest(a,b,c,limit2){
      x=a;y=b;z=c;best=limit2;id=-1;visit(root);return id;
    },distance2:()=>best};
  }
  // Horn's quaternion fit. Jacobi rotations find the largest algebraic
  // eigenvalue even when the magnitude of the negative eigenvalue is similar.
  function fit(a,b,pairs,k){
    const ca=[0,0,0],cb=[0,0,0],s=Array(9).fill(0);
    for(let t=0;t<k;t++){
      const {i,j}=pairs[t];
      for(let l=0;l<3;l++){ca[l]+=a[i+l]/k;cb[l]+=b[j+l]/k;}
    }
    for(let t=0;t<k;t++){
      const {i,j}=pairs[t];
      for(let u=0;u<3;u++)for(let v=0;v<3;v++)s[3*u+v]+=(a[i+u]-ca[u])*(b[j+v]-cb[v]);
    }
    const [xx,xy,xz,yx,yy,yz,zx,zy,zz]=s;
    const h=[[xx+yy+zz,yz-zy,zx-xz,xy-yx],[yz-zy,xx-yy-zz,xy+yx,zx+xz],
             [zx-xz,xy+yx,yy-xx-zz,yz+zy],[xy-yx,zx+xz,yz+zy,zz-xx-yy]];
    const v=h.map((r,i)=>r.map((_,j)=>+(i===j)));
    for(let round=0;round<10;round++)for(let i=0;i<3;i++)for(let j=i+1;j<4;j++){
      if(Math.abs(h[i][j])<1e-12)continue;
      const t=.5*Math.atan2(2*h[i][j],h[j][j]-h[i][i]),c=Math.cos(t),d=Math.sin(t);
      for(const row of [...h,...v]){
        const a=row[i],b=row[j];row[i]=c*a-d*b;row[j]=d*a+c*b;
      }
      for(let l=0;l<4;l++){
        const a=h[i][l],b=h[j][l];h[i][l]=c*a-d*b;h[j][l]=d*a+c*b;
      }
    }
    const diag=h.map((row,i)=>row[i]),col=diag.indexOf(Math.max(...diag));
    const [w,x,y,z]=v.map(r=>r[col]);
    const m=[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0,
             2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0,
             2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0];
    const off=transform(ca,m,new Float64Array(3));
    for(let i=0;i<3;i++)m[i*4+3]=cb[i]-off[i];
    return m;
  }
  function evaluate(p,tree,m,gate,collect=false){
    const a=transform(p,m),pairs=[],limit=gate*gate;
    let score=0,sum=0,count=0;
    for(let i=0;i<a.length;i+=3){
      const j=tree.nearest(a[i],a[i+1],a[i+2],limit);
      if(j<0)continue;
      const d=tree.distance2();
      if(collect)pairs.push({i,j,d});
      score+=1-d/limit;sum+=d;count++;
    }
    return {m,score:3*score/a.length,overlap:3*count/a.length,rmse:count?Math.sqrt(sum/count):Infinity,pairs};
  }
  function refine(p,tree,start,gate,steps){
    let m=start,best=null;
    for(let iter=0;iter<=steps;iter++){
      const r=evaluate(p,tree,m,gate,true);
      if(!best||r.score>best.score)best=r;
      if(iter===steps||r.pairs.length<24)break;
      r.pairs.sort((a,b)=>a.d-b.d);
      const next=fit(p,tree.p,r.pairs,Math.floor(r.pairs.length*.86));
      if(Math.max(...next.map((x,i)=>Math.abs(x-m[i])))<.00001)break;
      m=next;
    }
    return best;
  }
  // For each yaw, repeated pairwise XYZ offsets vote for likely translations.
  // Limit candidates before fine ICP so points outside the overlap have little influence.
  function seeds(map,src,scale,fine=false){
    const size=scale*(fine ? .068 : .125);
    const a=fine?sample(map,560):thin(map,size*.74,560);
    const b=fine?sample(src,460):thin(src,size*.74,460);
    const ca=center(a),cb=center(b),votes=new Uint32Array(128**3),touched=new Uint32Array(560*460);
    const out=[pose()];
    for(let angle=-180;angle<180;angle+=6){
      const m=pose(angle),q=transform(b,m),mid=transform(cb,m),offset=ca.map((x,i)=>x-mid[i]);
      out.push(pose(angle),pose(angle,...offset));
      let used=0;
      for(let i=0;i<q.length;i+=3){
        const x=q[i]+offset[0],y=q[i+1]+offset[1],z=q[i+2]+offset[2];
        for(let j=0;j<a.length;j+=3){
          const u=Math.round((a[j]-x)/size)+64,v=Math.round((a[j+1]-y)/size)+64,w=Math.round((a[j+2]-z)/size)+64;
          if((u|v|w)>>>7)continue;
          const id=(u<<14)+(v<<7)+w;
          if(votes[id]++===0)touched[used++]=id;
        }
      }
      const top=[0,0,0,0],ids=[0,0,0,0];
      for(let j=0;j<used;j++){
        const id=touched[j],n=votes[id];votes[id]=0;
        if(n<=top[3])continue;
        let l=3;
        while(l&&n>top[l-1]){top[l]=top[l-1];ids[l]=ids[l-1];l--;}
        top[l]=n;ids[l]=id;
      }
      for(const id of ids)out.push(pose(angle,...[id>>14,(id>>7)&127,id&127].map((x,i)=>offset[i]+(x-64)*size)));
    }
    return out;
  }
  function distinct(list,n,scale){
    const kept=[];
    for(const r of list.sort((a,b)=>b.score-a.score)){
      if(kept.every(({m})=>Math.hypot(r.m[0]-m[0],r.m[4]-m[4])>.14||
           Math.hypot(r.m[3]-m[3],r.m[7]-m[7],r.m[11]-m[11])>scale*.085))kept.push(r);
      if(kept.length===n)break;
    }
    return kept;
  }
  function align(target,source,progress=()=>{}){
    const a=sample(target,120000),b=sample(source,120000);
    if(Math.min(a.length,b.length)<240||!(volume(a)>.00001&&volume(b)>.00001))
      throw Error("Málo prostorových detailů. Zkus jinou dvojici nebo ruční spojení.");
    const scale=Math.max(.5,Math.min(5,extent(a),extent(b)));
    progress("Hledám natočení a posun");
    const tree=index(thin(a,scale*.06,4000)),src=thin(b,scale*.08,850);
    if(Math.min(tree.p.length,src.length)<120)throw Error("Příliš málo různých bodů.");
    // Uniform voxels favour surfaces. A second finer vote on raw samples
    // preserves small landmarks when repetitive fences dominate the overlap.
    const initial=[...seeds(a,b,scale),...seeds(a,b,scale,true)];
    let choices=distinct(initial.map(m=>evaluate(src,tree,m,scale*.10)),22,scale);
    progress("Zarovnávám přes ICP");
    choices=distinct(choices.map(r=>refine(src,tree,r.m,scale*.108,14)),9,scale);
    const medium=index(thin(a,scale*.025,11000)),moving=thin(b,scale*.03,3300);
    choices=distinct(choices.map(r=>refine(moving,medium,r.m,scale*.061,18)),4,scale);
    progress("Ověřuji společné plochy");
    const reference=thin(a,.015,120000),detail=thin(b,.019,11000);
    const fine=index(sample(reference,38000));
    const gate=Math.max(.06,scale*.029);
    const poses=choices.map(r=>refine(detail,fine,r.m,gate,16).m);
    // Keep refinement cheap, but score every pose against the same denser
    // reference. Thinning large gardens twice leaves artificial gaps >5 cm.
    const verify=reference.length===fine.p.length?fine:index(reference);
    const ranked=poses.map(m=>evaluate(detail,verify,m,.05,true)).sort((a,b)=>b.score-a.score);
    const best=ranked[0];
    const matched=new Float32Array(best.pairs.length*3);
    best.pairs.forEach(({i},k)=>matched.set(detail.subarray(i,i+3),k*3));
    if(best.overlap<.32||best.pairs.length<50||!(volume(matched)>.00001))
      throw Error("Slabá shoda do 5 cm ("+Math.round(best.overlap*100)+" %). Zkus bližší stanoviště.");
    // Distinct seeds can converge to the same pose. Compare the transformed
    // positions before declaring two equally good solutions ambiguous.
    const placed=transform(detail,best.m);
    const ambiguous=ranked.slice(1).some(r=>{
      if(r.score<=best.score*.965)return false;
      const other=transform(detail,r.m);
      let sum=0;
      for(let i=0;i<placed.length;i++)sum+=(placed[i]-other[i])**2;
      return Math.sqrt(3*sum/placed.length)>.05;
    });
    if(ambiguous)
      throw Error("Více podobně dobrých poloh. Ověř orientaci ručně.");
    return {m:best.m,overlap:best.overlap,rmse:best.rmse,count:best.pairs.length};
  }
  return {align,pose,compose,transform,sample,thin};
})();
if(typeof module!=="undefined")module.exports=ICP;
