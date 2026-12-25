"use strict";
importScripts("/studio/points.js");
let source;
const bounds=new Map();
onmessage=async({data})=>{
  try{
    if(data.overview){
      const id=data.key+":"+data.frame;
      if(!bounds.has(id))bounds.set(id,Cloud.projectionBounds(source,data.key,data.frame));
      const image=Cloud.project(source,bounds.get(id),data);
      postMessage({overview:data.overview,key:data.key,...image},[image.pixels.buffer]);
    }else if(data.merge){
      postMessage({blob:mergePLY(...data.merge)});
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
      const points=data.mm==="outdoor"?Cloud.outdoor(source,data.counts):data.mm?Cloud.voxel(source,data.mm):new Float32Array(source);
      postMessage({points,mm:data.mm},[points.buffer]);
    }
  }catch(e){postMessage({error:e.message});}
};

function mergePLY(activePoints,registered){
  const n=(activePoints.length+(registered?.length||0))/3;
  const parts=["ply\nformat ascii 1.0\ncomment HanzScan Studio XYZ metres\nelement vertex "+n+"\nproperty float x\nproperty float y\nproperty float z\nend_header\n"];
  for(const p of [activePoints,registered]){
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
