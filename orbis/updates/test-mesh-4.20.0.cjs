// Run with Node.js in orbis/updates. Uses only synthetic scenes and the release payload.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const payload=fs.readFileSync(__dirname+'/ORBIS-All-4.20.0.sh','utf8').split('__DATA__\n')[1];
const src=execFileSync('tar',['xzOf','-','studio.js'],{input:Buffer.from(payload,'base64')}).toString();
for(const file of ['mesh','mesh-ui','mesh-view'])assert(src.includes(fs.readFileSync(__dirname+'/'+file+'-4.20.0.js','utf8')));
const I=new Function(src.slice(src.indexOf('function stationMath()'),src.indexOf('function stationWorker()'))+';return stationMath()')();
const pts=[],line=[],sphere=[];
for(let i=-25;i<=25;i++)for(let j=-25;j<=25;j++){
 if(Math.abs(i)>5)pts.push(i*.02,j*.02,.25);
 line.push(i*.02,0,0);
 const a=i/25*Math.PI,b=j/25*1.5;
 sphere.push(Math.cos(a)*Math.cos(b)*.4,Math.sin(a)*Math.cos(b)*.4,Math.sin(b)*.4);
}
const mesh=(p,h=.03,fill=false)=>I.reconstruct([Float32Array.from(p)],h,true,fill);
assert.throws(()=>mesh(line));
assert.throws(()=>mesh([1,NaN,0]));
function check(m){
 const edges=new Set();
 for(const f of m.faces){
  for(let i=0;i<3;i++){
   const j=f[i],k=f[(i+1)%3];assert(j!==k&&m.vertices[j].every(Number.isFinite));
   assert(!edges.has(j+','+k));edges.add(j+','+k);
  }
 }
 for(const [a,b] of m.boundary)assert(edges.has(a+','+b)&&!edges.has(b+','+a));
 assert(!/NaN|Infinity/.test(I.meshFile(m,true)));
 assert.equal(I.meshFile(m).split('\nf ').length-1,m.faces.length);
}
for(const fill of [true,false]){
 const m=mesh(pts,.03,fill);check(m);
 assert(m.boundary.length>0&&m.vertices.every(p=>Math.abs(p[2]-.25)<1e-6));
 assert(m.faces.every(f=>f.every(i=>m.vertices[i][0]*m.vertices[f[0]][0]>0)));
}
const curved=mesh(sphere,.04);check(curved);
assert(curved.vertices.every(p=>Math.abs(Math.hypot(...p)-.4)<.035));
console.log('4.20.0 · sources, separated planes, sphere, normals, invalid, line, OBJ/STL OK');
