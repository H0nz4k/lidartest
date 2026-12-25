"use strict";
const assert=require("node:assert/strict");
const Surface=require("../web/studio/surface.js");
assert.throws(()=>Surface.build([]),/Chybí/);
assert.throws(()=>Surface.build([NaN,1,1]),/Neplatné/);
assert.throws(()=>Surface.build(new Float32Array(60)),/sousedních/);
const points=[];
for(let y=-15;y<=15;y++)for(let x=-15;x<=15;x++){
  for(const z of [-.6,.6])points.push(x/50,y/50,z);
}
const p=new Float32Array(points);
const mesh=Surface.build(p,.02);
assert.equal(mesh.step,.02);
assert.ok(mesh.indices.length>1000);
assert.ok(mesh.xyz.every(Number.isFinite));
assert.equal(mesh.indices.length%6,0);
for(let i=0;i<mesh.indices.length;i+=3){
  const tri=mesh.indices.slice(i,i+3);
  assert.ok(tri.every(j=>j*3<mesh.xyz.length));
  const z=tri.map(j=>Math.sign(mesh.xyz[3*j+2])+1);
  assert.ok(z.every(v=>v===z[0]),"a gap between sheets must stay open");
}
assert.deepEqual(Surface.build(Float32Array.from([...points,...points]),.02),mesh);
const coarse=Surface.build(p,.005,50000);
assert.ok(coarse.step>.005);
assert.ok(mesh.xyz.some((v,i)=>i%3===2&&v<-.6));
assert.ok(mesh.xyz.some((v,i)=>i%3===2&&v>.6));
// Sparse, individually resolvable samples need a larger cell to form a sheet.
const plane=[];
for(let i=-25;i<=25;i++)for(let j=-25;j<=25;j++)plane.push(i/40,j/40,(i+j)/100);
assert.ok(Surface.build(plane).step>.01);
console.log("PASS: bounded surface grid, gaps, duplicated returns, invalid and sparse input");
