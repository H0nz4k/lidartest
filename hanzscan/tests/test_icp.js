"use strict";
const assert=require("node:assert/strict"),I=require("../web/studio/icp.js");
let state=6;
const random=()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)/4294967296);
// Sloped ground, two fences, steps and posts at several heights.
function site(n){
  const a=[];
  for(let i=0;i<n;i++){
    let x=8*random()-4,y=5*random()-2.5,z=2.2*random();
    switch(i%7){
      case 0:z=0;break;
      case 1:y=2.2;break;
      case 2:y=-1.8;x*=.8;z*=.6;break;
      case 3:x=Math.round(x);y=Math.sin(x)+y*.03;break;
      case 4:x=1.6;y*=.53;z*=.8;break;
      case 5:x=x*.2+.2;y=y*.25-1;z=.85;break;
      case 6:x=x*.12+1;y=1.4;z=z*.8;break;
    }
    a.push(x,y,z+.23*x);
  }
  return new Float32Array(a);
}
function crop(p,lo,hi){
  const a=[];
  for(let i=0;i<p.length;i+=3)if(p[i]>lo&&p[i]<hi)a.push(...p.subarray(i,i+3));
  return new Float32Array(a);
}
const p=site(11500),tilt=4*Math.PI/180,c=Math.cos(tilt),s=Math.sin(tilt);
let map=crop(p,-5,.9);
for(const [lo,hi,yaw,dx,dz] of [[-2.6,2.4,118,1.3,-.48],[.5,5,-69,-2.1,-.95]]){
  const offset=I.compose(I.pose(yaw,dx,-.87,dz),[1,0,0,0, 0,c,-s,0, 0,s,c,0]);
  const src=I.transform(crop(p,lo,hi),offset).map(x=>x+.01*(random()-.5));
  const result=I.align(map,src);
  const residual=I.compose(result.m,offset);
  const error=Math.max(...residual.map((v,i)=>Math.abs(v-I.pose()[i])));
  console.log({yaw,dz,error,overlap:result.overlap,rmse:result.rmse});
  assert.ok(error<.012);
  const aligned=I.transform(src,result.m);
  const next=new Float32Array(map.length+aligned.length);
  next.set(map);next.set(aligned,map.length);map=next;
}
assert.throws(()=>I.align(map,p.map((x,i)=>i%3===2?0:x)),/detail/);
assert.throws(()=>I.align(p,new Float32Array(60)),/detail/);
assert.throws(()=>I.align(p,p.slice(0,3000).map(()=>random()*18)),/shoda|detail/);
const half=p.slice(0,1200);
const symmetric=new Float32Array([...half,...I.transform(half,I.pose(180))]);
assert.throws(()=>I.align(symmetric,symmetric),/podobně dobrých poloh/);
console.log("PASS: tilted hillside, partial overlaps, two offsets, degenerate and unrelated scans");
