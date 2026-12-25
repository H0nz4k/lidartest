const assert=require("node:assert/strict");
const Cloud=require("../web/studio/points.js");
function reference(p,mm){
  const grid=new Map();
  for(let i=0;i<p.length;i+=3){
    const a=Array.from(p.slice(i,i+3)),key=a.map(x=>Math.floor(x*(1000/mm))).join(",");
    if(!grid.has(key))grid.set(key,[0,0,0,0]);
    const g=grid.get(key);
    a.forEach((v,j)=>g[j]+=v);g[3]++;
  }
  return new Float32Array([...grid.values()].filter(g=>g[3]>=2).flatMap(([x,y,z,n])=>[x/n,y/n,z/n]));
}
const sorted=p=>Array.from({length:p.length/3},(_,i)=>Array.from(p.slice(3*i,3*i+3)).map(x=>x.toFixed(7)).join(" ")).sort();
const points=new Float64Array(Array.from({length:30000},(_,i)=>Math.sin(i*17)*.082));
for(const mm of [3,5,10,20]){
  assert.deepEqual(sorted(Cloud.voxel(points,mm)),sorted(reference(points,mm)));
}
assert.equal(Cloud.voxel([-.00001,0,0,0,0,0],5).length,0);
assert.throws(()=>Cloud.voxel(points,4));
assert.equal(Cloud.voxel([],5).length,0);
for(const [yaw,pitch] of Object.values(Cloud.views)){
  const [u,v,e]=Cloud.basis(yaw,pitch);
  const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
  assert.ok(Math.abs(dot(u,v))+Math.abs(dot(v,e))+Math.abs(dot(u,e))<1e-8);
}
for(const mirror of [true,false]){
  const b=[.2,0,.4],d=[1,2,-.25];
  const raw=[...b,...d];
  const expected=Cloud.transform(raw,{angle:43,x:.25,y:2,z:-1.6,mirror});
  const result=Cloud.register([expected.slice(0,3),b,expected.slice(3),d],mirror);
  const actual=Cloud.transform(raw,result);
  assert.ok(actual.every((x,i)=>Math.abs(x-expected[i])<1e-6));
}
assert.throws(()=>Cloud.register(Array(4).fill([0,0,0]),false));
const wall=Cloud.transform(Array.from({length:3000},(_,i)=>i%3===0?i/300:i%3===1?2:0),{angle:27});
assert.ok(Math.abs(Cloud.wallAngle(wall)-27)<=.5);
const header="ply\r\nformat ascii 1.0\nelement vertex 2\nproperty float x\nproperty float y\nproperty float z\nend_header\n";
function stream(str){
  return new ReadableStream({start(c){
    for(let i=0;i<str.length;i+=7)c.enqueue(new TextEncoder().encode(str.slice(i,i+7)));
    c.close();
  }});
}
(async()=>{
  assert.deepEqual([...await Cloud.parse(stream(header+"-1 0 0\r\n   2 3  4"))],[-1,0,0,2,3,4]);
  for(const s of ["bad",header+"1 2 3",header+"NaN 2 3\n2 1 4",header.replace("vertex 2","vertex 8000001"),header.replace("ascii","binary")])
    await assert.rejects(Cloud.parse(stream(s)));
  console.log("PASS: HanzScan projections, voxel centroids, landmark registration and streaming PLY");
})().catch(err=>{console.error(err);process.exit(1);});
const scene=Float64Array.from([.495,0,.2,-.501,0,.2,6,0,.2,1,0,0,
                             .506,0,.2,-.499,0,.2,6.08,0,.2,1,0,.027]);
const closePair=[1.001,0,0,1.008,0,0];
assert.equal(Cloud.outdoor(closePair,[1,1]).length,3);
assert.equal(Cloud.outdoor(closePair,[1,1],5).length,6);
assert.throws(()=>Cloud.outdoor(closePair,[1,1],3),/Outdoor/);
const clean=Cloud.outdoor(scene,[4,4]);
assert.equal(clean.length,18);
assert(clean.every((val,i)=>i%3!==2||Math.abs(val-.2)<1e-6));
const restored=clean.slice();
Cloud.flipZ(clean);assert(clean[2]<0);
Cloud.flipZ(clean);assert.deepEqual(clean,restored);
assert.throws(()=>Cloud.outdoor(scene,[8]),/Outdoor/);
assert.throws(()=>Cloud.outdoor(scene,[4,3]),/Outdoor/);
assert.throws(()=>Cloud.outdoor([1,0,0,3,0,0],[1,1]),/Outdoor/);
const trace=Array.from({length:41},(_,i)=>Math.min(i,40-i)*.1).flatMap(a=>[Math.cos(a),Math.sin(a),.2]);
assert.deepEqual([...Cloud.passGroups(trace)],Array.from({length:41},(_,i)=>Number(i>20)));
assert.equal(Cloud.outdoor(trace).length,20*3);
console.log("PASS: Outdoor, alternating sweeps, strip boundaries and Z inversion");

// Overview must retain all original points and apply the live gallery's half spaces.
for(const key of ["top","front","right","back","left","density"]){
  const box=Cloud.projectionBounds(points,key);
  const n=Array.from({length:points.length/3},(_,i)=>{
    const x=points[i*3],y=points[i*3+1];
    return {top:true,density:true,front:y<=0,right:x>=0,back:y>=0,left:x<=0}[key];
  }).filter(Boolean).length;
  const options={key,w:180,h:140};
  const im=Cloud.project(points,box,options);
  const mirrored=Cloud.flipAxis(points.slice(),1);
  const projected=Cloud.project(points,Cloud.projectionBounds(points,key,true,true),{...options,mirrorY:true,flip:true});
  const referenceImage=Cloud.project(mirrored,Cloud.projectionBounds(mirrored,key,true),{...options,flip:true});
  assert.equal(projected.visible,referenceImage.visible);
  assert.deepEqual(projected.pixels,referenceImage.pixels);
  assert.equal(im.total,10000);
  assert.equal(im.visible,n);
  assert.equal(im.eligible,n);
  assert.ok(Cloud.project(points,box,{...options,zoom:5}).visible<n);
  const flipped=Cloud.project(points,box,{...options,flip:true});
  if(key==="top"||key==="density")assert.deepEqual(im.pixels,flipped.pixels);
  else assert.notDeepEqual(im.pixels,flipped.pixels);
}
const behind=[0,1,1];
assert.equal(Cloud.projectionBounds(behind,"front").count,0);
console.log("PASS: six full-data projections, sides, zoom, Z orientation");
const stray=[...points,0,-12,0];
const framed=Cloud.projectionBounds(stray,"top",true);
assert.ok(framed.height<.2);
assert.equal(Cloud.project(stray,framed,{key:"top",w:240,h:240}).visible,10000);
assert.equal(Cloud.project(stray,framed,{key:"top",w:240,h:240,zoom:.005}).visible,10001);
