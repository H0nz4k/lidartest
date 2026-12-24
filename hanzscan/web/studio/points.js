/* Shared by the UI, worker and tests. Positions are metres, angles are degrees. */
"use strict";
const Cloud = (()=>{
  const rad=Math.PI/180;
  const views={orbit:[-32,24],top:[0,90],front:[0,0],right:[90,0],back:[180,0],left:[-90,0]};
  function basis(yaw,pitch){
    const c=Math.cos(yaw*rad),s=Math.sin(yaw*rad),a=Math.cos(pitch*rad),b=Math.sin(pitch*rad);
    return [[c,s,0],[-s*b,c*b,a],[s*a,-c*a,b]];
  }
  function transform(src,{angle=0,x=0,y=0,z=0,mirror=false}={}){
    const out=new Float32Array(src.length),c=Math.cos(angle*rad),s=Math.sin(angle*rad);
    for(let i=0;i<src.length;i+=3){
      const u=mirror?-src[i]:src[i],v=src[i+1];
      out[i]=c*u-s*v+x; out[i+1]=s*u+c*v+y; out[i+2]=src[i+2]+z;
    }
    return out;
  }
  function fit(points){
    const r=[];
    for(let i=0;i<points.length;i+=3*Math.max(1,Math.floor(points.length/6000))){
      r.push(Math.hypot(points[i],points[i+1],points[i+2]));
    }
    r.sort((a,b)=>a-b);
    return Math.max(.15,r[Math.floor(r.length*.995)]||1);
  }
  // Chain point indices by voxel. Check all three coordinates even for hash collisions.
  function voxel(points,mm){
    if(![3,5,10,20].includes(mm))throw Error("Neplatná velikost buňky");
    const scale=1000/mm,n=points.length/3,mask=2**Math.ceil(Math.log2(Math.max(1,n)))-1;
    const heads=new Uint32Array(mask+1),next=new Uint32Array(n);
    const cell=(i)=>Math.floor(points[i]*scale);
    for(let i=0;i<n;i++){
      const k=i*3;
      const hash=(Math.imul(cell(k),73856093)^Math.imul(cell(k+1),19349663)^Math.imul(cell(k+2),83492791))&mask;
      next[i]=heads[hash]; heads[hash]=i+1;
    }
    const result=new Float32Array(Math.floor(n/2)*3);
    let used=0;
    for(let h=0;h<heads.length;h++){
      for(let j=heads[h]-1;j>=0;j=next[j]-1){
        const i=j*3,a=cell(i),b=cell(i+1),c=cell(i+2);
        let x=points[i],y=points[i+1],z=points[i+2],count=1,prev=j;
        for(let l=next[j]-1;l>=0;l=next[l]-1){
          const k=3*l;
          if(cell(k)===a&&cell(k+1)===b&&cell(k+2)===c){
            x+=points[k]; y+=points[k+1]; z+=points[k+2]; count++; next[prev]=next[l];
          }else prev=l;
        }
        if(count>1){
          result[used++]=x/count; result[used++]=y/count; result[used++]=z/count;
        }
      }
    }
    return result.slice(0,used);
  }
  // Parse HanzScan ASCII PLY incrementally. Never materialize the entire file as text.
  async function parse(stream,progress=()=>{}){
    const reader=stream.getReader(),decoder=new TextDecoder();
    let tail="",header=0,props=[],n=null,i=0,points=null,first=true,ascii=false,vertex=false;
    function consume(line){
      if(!points){
        header+=line.length+1;
        if(header>16384)throw Error("Příliš dlouhá hlavička PLY");
        if(first){first=false;if(line!=="ply")throw Error("Chybí hlavička PLY");}
        if(line==="format ascii 1.0")ascii=true;
        if(line.startsWith("element ")){
          vertex=line.startsWith("element vertex ");
          if(vertex)n=Number(line.split(/\s+/)[2]);
        }
        if(vertex&&line.startsWith("property "))props.push(line.split(/\s+/).pop());
        if(line==="end_header"){
          if(!ascii||props.slice(0,3).join(",")!=="x,y,z"||!Number.isInteger(n)||n<1)throw Error("Očekávám HanzScan ASCII PLY s XYZ");
          if(n>8000000)throw Error("Přes 8 milionů bodů. Otevři uložený filtr.");
          points=new Float64Array(n*3);
        }
        return;
      }
      if(!line||i>=points.length)return;
      const row=line.split(/\s+/,3);
      if(row.length<3)throw Error("Neúplný bod v PLY");
      for(let j=0;j<3;j++){
        const val=Number(row[j]);
        if(!Number.isFinite(val)||Math.abs(val)>100000)throw Error("Neplatná souřadnice");
        points[i++]=val;
      }
      if(i%300000===0)progress(i/3,n);
    }
    try{
      while(true){
        const {value,done}=await reader.read();
        if(done)break;
        const lines=(tail+decoder.decode(value,{stream:true})).split("\n");
        tail=lines.pop();
        if(tail.length>16384)throw Error("Neplatný řádek PLY");
        for(const line of lines)consume(line.trim());
      }
      tail+=decoder.decode();
      if(tail.trim())consume(tail.trim());
      if(!points||i!==points.length)throw Error("Neúplný přenos PLY");
      return points;
    }finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
  }
  // Two corresponding landmarks determine planar yaw and translation.
  function register([a,b,c,d],mirror){
    const sign=mirror?-1:1;
    const target=[c[0]-a[0],c[1]-a[1]],source=[sign*(d[0]-b[0]),d[1]-b[1]];
    if(Math.min(Math.hypot(...target),Math.hypot(...source))<.10)
      throw Error("Vyber dva různé body vzdálené v půdorysu alespoň 10 cm.");
    const phi=Math.atan2(target[1],target[0])-Math.atan2(source[1],source[0]);
    const u=(b[0]+d[0])*sign/2,v=(b[1]+d[1])/2;
    return {angle:Math.atan2(Math.sin(phi),Math.cos(phi))/rad,mirror,
      x:(a[0]+c[0])/2-u*Math.cos(phi)+v*Math.sin(phi),
      y:(a[1]+c[1])/2-u*Math.sin(phi)-v*Math.cos(phi),z:(a[2]+c[2]-b[2]-d[2])/2};
  }
  // Score concentrations along both horizontal axes, using a bounded sample.
  function wallAngle(points){
    const bins=new Uint32Array(2*4096);
    const step=3*Math.max(1,Math.floor(points.length/36000));
    let best=0,bestScore=0;
    for(let i=-90;i<90;i++){
      const c=Math.cos(i*.5*rad)*40,s=Math.sin(i*.5*rad)*40;
      bins.fill(0);
      let score=0;
      for(let j=0;j<points.length;j+=step){
        const x=points[j],y=points[j+1];
        const a=Math.round(c*x+s*y),b=Math.round(c*y-s*x);
        if(Math.abs(a)<2048)score+=bins[a+2048]++;
        if(Math.abs(b)<2048)score+=bins[b+6144]++;
      }
      if(score>bestScore){bestScore=score;best=i*.5;}
    }
    return best;
  }
  return {views,basis,transform,fit,voxel,parse,register,wallAngle};
})();
if(typeof module!=="undefined")module.exports=Cloud;
