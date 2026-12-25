"use strict";
importScripts("/studio/points.js");
let source,assembled;
const bounds=new Map();
onmessage=async({data})=>{
  try{
    if(data.icp){
      importScripts("/studio/icp.js");
      assembled=[data.reference];
      let map=ICP.sample(data.reference,120000);
      for(const [index,item] of data.icp.entries()){
        const report=progress=>postMessage({index,progress});
        try{
          report("Načítám body");
          let stream;
          if(item.file)stream=item.file.stream();
          else{
            const r=await fetch(item.url,{headers:{"X-HanzScan-Control":"1"}});
            if(!r.ok)throw Error("Sken není dostupný.");
            stream=r.body;
          }
          const points=await Cloud.parse(stream);
          if(item.mirrorY)Cloud.flipAxis(points,1);
          if(item.flip)Cloud.flipZ(points);
          const result=ICP.align(map,points,report);
          const aligned=ICP.transform(points,result.m);
          assembled[index+1]=aligned;
          // The next station may overlap its neighbour but not the first.
          const prev=ICP.sample(map,90000),next=ICP.sample(aligned,90000);
          map=new Float32Array(prev.length+next.length);
          map.set(prev);map.set(next,prev.length);
          const preview=ICP.sample(aligned,180000);
          postMessage({index,result,preview,n:aligned.length/3});
        }catch(e){postMessage({index,rejected:e.message||"Spojení se nezdařilo."});}
      }
      postMessage({complete:true});
    }else if(data.exportICP){
      const layers=data.exportICP.map(id=>assembled[id]);
      if(layers.length<2||layers.some(p=>!p?.length))throw Error("Chybí vrstva pro export.");
      postMessage({xray:data.xray,blob:data.xray?await rentgen(layers):mergePLY(...layers)});
    }else if(data.overview){
      const id=data.key+":"+data.frame+":"+!!data.mirrorY;
      if(!bounds.has(id))bounds.set(id,Cloud.projectionBounds(source,data.key,data.frame,data.mirrorY));
      const image=Cloud.project(source,bounds.get(id),data);
      postMessage({overview:data.overview,key:data.key,...image},[image.pixels.buffer]);
    }else if(data.merge){
      postMessage({blob:data.xray?await rentgen(data.merge):mergePLY(...data.merge)});
    }else if(data.file||data.url){
      let stream;
      if(data.file)stream=data.file.stream();
      else{
        const r=await fetch(data.url,{headers:{"X-HanzScan-Control":"1"}});
        if(!r.ok)throw Error("Sken nelze načíst. Obnov historii.");
        stream=r.body;
      }
      bounds.clear();
      source=await Cloud.parse(stream,(done,total)=>postMessage({done,total}));
      postMessage({ready:source.length/3});
    }else{
      const points=data.mm==="outdoor"?Cloud.outdoor(source,data.counts,data.outdoorMm):data.mm?Cloud.voxel(source,data.mm):new Float32Array(source);
      postMessage({points,mm:data.mm},[points.buffer]);
    }
  }catch(e){postMessage({error:e.message});}
};

function mergePLY(...layers){
  const n=layers.reduce((sum,p)=>sum+p.length/3,0);
  const parts=["ply\nformat ascii 1.0\ncomment HanzScan Studio XYZ metres\nelement vertex "+n+"\nproperty float x\nproperty float y\nproperty float z\nend_header\n"];
  for(const p of layers){
    if(!p)continue;
    for(let start=0;start<p.length;start+=30000){
      let block="";
      for(let i=start;i<Math.min(p.length,start+30000);i+=3)
        block+=p[i].toFixed(6)+" "+p[i+1].toFixed(6)+" "+p[i+2].toFixed(6)+"\n";
      parts.push(new Blob([block]));
    }
  }
  return new Blob(parts,{type:"application/octet-stream"});
}

// Only numeric data enters the standalone file. No filenames, URLs or GPS.
async function rentgen(layers){
  const res=await fetch("/studio/xray.tpl");
  if(!res.ok)throw Error("Nepodařilo se načíst šablonu rentgenu.");
  const template=await res.text();
  const total=layers.reduce((sum,p)=>sum+p.length/3,0);
  if(!total||!template.includes("@@DATA@@"))throw Error("Chybí šablona nebo body.");
  const lo=[Infinity,Infinity,Infinity],hi=lo.map(v=>-v);
  for(const p of layers)for(let i=0;i<p.length;i++){
    const axis=i%3;
    lo[axis]=Math.min(lo[axis],p[i]);hi[axis]=Math.max(hi[axis],p[i]);
  }
  // Randomize draw order so the smaller moving preview contains every layer.
  // Reserve one point per layer and cap the complete file at 1M points.
  const limit=Math.min(total,1000000),bytes=new Uint8Array(limit*7);
  const view=new DataView(bytes.buffer);
  let seed=127,filled=0;
  const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  layers.forEach((p,k)=>{
    const n=p.length/3,quota=limit===total?n:1+Math.floor((limit-layers.length)*n/total);
    for(let i=0;i<quota;i++){
      const index=3*Math.floor((i+rand())*n/quota);
      const slot=Math.floor(rand()*(filled+1))*7;
      bytes.copyWithin(filled*7,slot,slot+7);
      for(let j=0;j<3;j++){
        const unit=(p[index+j]-lo[j])/(hi[j]-lo[j]||1);
        view.setUint16(slot+2*j,Math.round(unit*65535),true);
      }
      bytes[slot+6]=k;
      filled++;
    }
  });
  const info={lo,hi,total,layers:layers.length};
  const [before,after]=template.replace("@@INFO@@",JSON.stringify(info)).split("@@DATA@@");
  const parts=[before];
  for(let i=0;i<filled*7;i+=24576)
    parts.push(btoa(String.fromCharCode(...bytes.subarray(i,Math.min(filled*7,i+24576)))));
  parts.push(after);
  return new Blob(parts,{type:"text/html;charset=utf-8"});
}
