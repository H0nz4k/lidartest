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
  function voxel(points,mm,minimum=2){
    if(![3,5,10,20].includes(mm))throw Error("Neplatná velikost buňky");
    const scale=1000/mm,n=points.length/3,mask=2**Math.ceil(Math.log2(Math.max(1,n)))-1;
    const heads=new Uint32Array(mask+1),next=new Uint32Array(n);
    const cell=(i)=>Math.floor(points[i]*scale);
    for(let i=0;i<n;i++){
      const k=i*3;
      const hash=(Math.imul(cell(k),73856093)^Math.imul(cell(k+1),19349663)^Math.imul(cell(k+2),83492791))&mask;
      next[i]=heads[hash]; heads[hash]=i+1;
    }
    const result=new Float32Array(Math.floor(n/minimum)*3);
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
        if(count>=minimum){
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
  // New scans retain exact counts in acquisition order. For old raw S9
  // exports only, recover sweeps from the vertical plane angle modulo π.
  function passGroups(p,counts){
    const n=p.length/3,group=new Uint8Array(n);
    const invalid=()=>{throw Error("Outdoor potřebuje aspoň dva průjezdy v původním pořadí. Otevři surový scan.ply.");};
    if(counts){
      let end=0;
      for(let i=0;i<counts.length;i++){
        if(!Number.isSafeInteger(counts[i])||counts[i]<0)invalid();
        group.fill(i%2,end,end+counts[i]);end+=counts[i];
      }
      if(end!==n)invalid();
    }else{
      let prev,travel=0,sign=0,turns=0,leg=0,first=true;
      for(let i=0;i<n;i++){
        const x=p[3*i],y=p[3*i+1];
        if(Math.hypot(x,y)<.00001){group[i]=turns&1;continue;}
        const a=Math.atan2(y,x);
        if(first){first=false;prev=a;}
        let delta=a-prev;
        prev=a;delta-=Math.PI*Math.round(delta/Math.PI);
        if(Math.abs(delta)>.3)invalid();
        if(Math.abs(delta)>1e-5){
          const s=Math.sign(delta);
          if(sign&&sign!==s){
            if(leg<.03||turns>=99)invalid();
            turns++;leg=0;
          }
          sign=s;leg+=Math.abs(delta);travel+=Math.abs(delta);
        }
        group[i]=turns&1;
      }
      if(!turns){
        // A single-direction export must contain at least two full turns.
        if(travel<4*Math.PI-.03)invalid();
        let phase=0;prev=undefined;
        for(let i=0;i<n;i++){
          const x=p[3*i],y=p[3*i+1];
          if(Math.hypot(x,y)>=.00001){
            const a=Math.atan2(y,x),delta=a-(prev??a);
            phase+=sign*(delta-Math.PI*Math.round(delta/Math.PI));prev=a;
          }
          group[i]=Math.max(0,Math.ceil((phase-1e-5)/(2*Math.PI))-1)&1;
        }
      }else if(leg<.03)invalid();
    }
    if(!group.includes(0)||!group.includes(1))invalid();
    return group;
  }

  function outdoor(points,counts,mm=10){
    if(mm!==5&&mm!==10)throw Error("Outdoor vyžaduje buňku 5 nebo 10 mm.");
    const group=passGroups(points,counts),n=group.length;
    const mask=2**Math.ceil(Math.log2(Math.max(64,n)))-1;
    const heads=new Uint32Array(mask+1),next=new Uint32Array(n),keep=new Uint8Array(n);
    const hash=(x,y,z)=>(Math.imul(x,73856093)^Math.imul(y,19349663)^Math.imul(z,83492791))&mask;
    // Search chained buckets in the other group only. Always verify XYZ
    // distance, including for different cells hashing to the same bucket.
    const scale=20;
    function supported(i){
      const x=points[i],y=points[i+1],z=points[i+2];
      const sq=Math.max(.0004,.015*.015*(x*x+y*y+z*z)),radius=Math.sqrt(sq);
      if(radius>1)throw Error("Outdoor je určen pro rozsah S9 v metrech.");
      const X=Math.floor(x*scale),Y=Math.floor(y*scale),Z=Math.floor(z*scale);
      function test(h){
        for(let k=heads[h]-1;k>=0;k=next[k]-1){
          const j=k*3,dx=x-points[j],dy=y-points[j+1],dz=z-points[j+2];
          if(dx*dx+dy*dy+dz*dz<=sq)return true;
        }
        return false;
      }
      if(test(hash(X,Y,Z)))return true;
      for(let a=Math.floor((x-radius)*scale);a<=Math.floor((x+radius)*scale);a++)
        for(let b=Math.floor((y-radius)*scale);b<=Math.floor((y+radius)*scale);b++)
          for(let c=Math.floor((z-radius)*scale);c<=Math.floor((z+radius)*scale);c++)
            if((a!==X||b!==Y||c!==Z)&&test(hash(a,b,c)))return true;
      return false;
    }
    let used=0;
    for(let side=0;side<2;side++){
      heads.fill(0);
      for(let i=0;i<n;i++)if(group[i]!==side){
        const j=i*3,h=hash(Math.floor(points[j]*scale),Math.floor(points[j+1]*scale),Math.floor(points[j+2]*scale));
        next[i]=heads[h];heads[h]=i+1;
      }
      for(let i=0;i<n;i++)if(group[i]===side&&supported(i*3)){
        keep[i]=1;used++;
      }
    }
    if(!used)throw Error("Outdoor nenašel shodu mezi průjezdy.");
    const selected=new Float64Array(used*3);
    for(let i=0,j=0;i<n;i++)if(keep[i]){
      selected[j++]=points[i*3];selected[j++]=points[i*3+1];selected[j++]=points[i*3+2];
    }
    return voxel(selected,mm,1);
  }
  function flipZ(p){return flipAxis(p,2);}
  function flipAxis(p,axis){
    for(let i=axis;i<p.length;i+=3)p[i]=-p[i];
    return p;
  }
  // Project the original XYZ buffer. Only the four elevations clip at the
  // scanner plane, exactly as in the live gallery. Fit every visible return.
  const projections={
    top:[0,1,1,0],front:[0,2,1,-1],right:[1,2,1,1],
    back:[0,2,-1,1],left:[1,2,-1,-1],density:[0,1,1,0]
  };
  function projectionBounds(p,key,frame=false,mirrorY=false){
    const [u,v,sign,face]=projections[key],normal=1-u;
    const side=mirrorY&&normal===1?-face:face;
    let left=Infinity,right=-Infinity,bottom=Infinity,top=-Infinity,count=0;
    for(let i=0;i<p.length;i+=3){
      if(side*p[i+normal]<0)continue;
      const x=sign*p[i+u],y=p[i+v];
      left=Math.min(left,x);right=Math.max(right,x);
      bottom=Math.min(bottom,y);top=Math.max(top,y);count++;
    }
    // Estimate the camera window only. Every point still contributes to
    // the raster, including outliers brought back by zooming or panning.
    if(frame&&count>=1000){
      const size=1024,bx=new Uint32Array(size),by=new Uint32Array(size);
      const sx=(size-1)/(right-left||1),sy=(size-1)/(top-bottom||1);
      for(let i=0;i<p.length;i+=3){
        if(side*p[i+normal]<0)continue;
        bx[Math.round((sign*p[i+u]-left)*sx)]++;
        by[Math.round((p[i+v]-bottom)*sy)]++;
      }
      function range(bins,start,scale){
        let lo=0,hi=size-1,a=Math.floor(count*.001),b=a;
        while(bins[lo]<=a)a-=bins[lo++];
        while(bins[hi]<=b)b-=bins[hi--];
        return [start+lo/scale,start+hi/scale];
      }
      [left,right]=range(bx,left,sx);
      [bottom,top]=range(by,bottom,sy);
    }
    return count?{cx:(left+right)/2,cy:(bottom+top)/2,width:right-left,height:top-bottom,count}
                :{cx:0,cy:0,width:1,height:1,count};
  }
  function project(p,box,{key,w,h,flip,mirrorY=false,zoom=1,dx=0,dy=0}){
    const [u,v,sign,face]=projections[key],normal=1-u;
    const side=mirrorY&&normal===1?-face:face;
    const k=.92*zoom*Math.min(w/Math.max(.05,box.width),h/Math.max(.05,box.height));
    const kx=mirrorY&&u===1?-k:k;
    const ky=(flip&&v===2)||(mirrorY&&v===1)?-k:k;
    const ox=w*(.5+dx)-kx*box.cx,oy=h*(.5+dy)+ky*box.cy;
    const bins=new Uint32Array(w*h),pixels=new Uint8ClampedArray(w*h*4);
    let peak=0,visible=0;
    for(let i=0;i<p.length;i+=3){
      if(side*p[i+normal]<0)continue;
      const x=Math.floor(ox+kx*sign*p[i+u]),y=Math.floor(oy-ky*p[i+v]);
      if(x<0||y<0||x>=w||y>=h)continue;
      peak=Math.max(peak,++bins[y*w+x]);visible++;
    }
    const density=key==="density",scale=Math.log1p(Math.max(8,peak));
    for(let i=0;i<bins.length;i++){
      if(!bins[i])continue;
      const f=Math.sqrt(Math.log1p(bins[i])/scale),j=i*4;
      pixels[j]=density?50+205*f:55+200*f;
      pixels[j+1]=density?86+139*f:202+46*f;
      pixels[j+2]=density?249-177*f:213-45*f;
      pixels[j+3]=255;
    }
    return {pixels,visible,k,total:p.length/3,eligible:box.count};
  }
  return {views,basis,transform,fit,voxel,parse,register,wallAngle,outdoor,flipAxis,flipZ,passGroups,projectionBounds,project};
})();
if(typeof module!=="undefined")module.exports=Cloud;
