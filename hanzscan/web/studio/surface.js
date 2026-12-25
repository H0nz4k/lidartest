"use strict";
// Surface nets on a smoothed occupancy grid. Input XYZ and spacing in metres.
// Repeated returns in one cell have the same weight as a single return.
const Surface=(()=>{
  function bounds(p){
    if(!p?.length||p.length%3)throw Error("Chybí body pro povrch.");
    const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
    for(let i=0;i<p.length;i+=3)for(let k=0;k<3;k++){
      lo[k]=Math.min(lo[k],p[i+k]);hi[k]=Math.max(hi[k],p[i+k]);
    }
    const span=hi.map((x,i)=>x-lo[i]);
    if(!span.every(Number.isFinite))throw Error("Neplatné souřadnice.");
    return {lo,span};
  }
  function blur(values,dims){
    const tmp=new Float32Array(values.length);
    // Separable approximation to a Gaussian with sigma ~1.1 cells.
    let stride=1;
    for(const n of dims){
      for(let base=0;base<values.length;base+=n*stride){
        for(let i=base+2*stride;i<base+(n-2)*stride;i++){
          tmp[i]=.37*values[i]+.24*(values[i-stride]+values[i+stride])+
            .075*(values[i-2*stride]+values[i+2*stride]);
        }
      }
      values.set(tmp);tmp.fill(0);stride*=n;
    }
  }
  function build(p,spacing=0,limit=3200000){
    const {lo,span}=bounds(p);
    let step=spacing>0?spacing:Math.max(.01,Math.max(...span)/315);
    // Reserve five empty cells on each side. Bound both the grid and the
    // output independently, retrying at lower resolution for noisy clouds.
    let sparseRetries=0;
    for(let attempt=0;attempt<48;attempt++){
      const dims=span.map(v=>Math.round(v/step)+11);
      const n=dims[0]*dims[1]*dims[2];
      if(n>limit){step*=Math.max(1.12,Math.cbrt(n/limit));continue;}
      const [nx,ny,nz]=dims,plane=nx*ny,strides=[1,nx,plane];
      const field=new Float32Array(n);
      let occupied=0;
      for(let i=0;i<p.length;i+=3){
        const id=(5+Math.round((p[i]-lo[0])/step))+
          nx*(5+Math.round((p[i+1]-lo[1])/step))+
          plane*(5+Math.round((p[i+2]-lo[2])/step));
        if(!field[id]){occupied++;field[id]=1;}
      }
      if(occupied<5)break;
      blur(field,dims);
      const level=.122;
      let faces=0;
      for(let i=plane;i<n-plane;i++)for(let j=0;j<3;j++)
        if((field[i]>level)!==(field[i+strides[j]]>level))faces++;
      if(!faces){
        if(!spacing&&sparseRetries++<3){step*=1.6;continue;}
        break;
      }
      if(faces>220000){step*=1.32;continue;}
      const ids=new Uint32Array(n),weights=new Uint8Array(faces*4);
      const vertices=new Float32Array(faces*12),indices=new Uint32Array(faces*6);
      let count=0,cursor=0;
      function corner(cell,x,y,z){
        if(!ids[cell])ids[cell]=++count;
        const id=ids[cell]-1;
        vertices[3*id]+=x;vertices[3*id+1]+=y;vertices[3*id+2]+=z;weights[id]++;
        return id;
      }
      // Each crossing contributes its position to the four adjacent cubes.
      // With the padded boundary, no crossing reaches the outermost cells.
      for(let i=plane;i<n-plane;i++)for(let j=0;j<3;j++){
        const a=field[i],b=field[i+strides[j]];
        if((a>level)===(b>level))continue;
        const f=(level-a)/(b-a);
        const x=i%nx+(j===0?f:0),y=Math.floor(i/nx)%ny+(j===1?f:0),z=Math.floor(i/plane)+(j===2?f:0);
        const u=strides[(j+1)%3],v=strides[(j+2)%3];
        const A=corner(i,x,y,z),B=corner(i-u,x,y,z),C=corner(i-u-v,x,y,z),D=corner(i-v,x,y,z);
        const first=a>level?B:D,last=a>level?D:B;
        indices[cursor++]=A;indices[cursor++]=first;indices[cursor++]=C;
        indices[cursor++]=A;indices[cursor++]=C;indices[cursor++]=last;
      }
      const xyz=new Float32Array(count*3);
      for(let i=0;i<count;i++)for(let k=0;k<3;k++)
        xyz[3*i+k]=lo[k]+step*(vertices[3*i+k]/weights[i]-5);
      return {xyz,indices,step};
    }
    throw Error("Málo sousedních bodů pro povrch. Zkus hrubší síť nebo jiný výřez.");
  }
  return {build,bounds};
})();
if(typeof module!=="undefined")module.exports=Surface;
if(typeof self!=="undefined"&&typeof document==="undefined"){
  self.onmessage=({data})=>{
    try{
      const mesh=Surface.build(data.points,data.step);
      self.postMessage(mesh,[mesh.xyz.buffer,mesh.indices.buffer]);
    }catch(e){self.postMessage({error:e.message});}
  };
}
