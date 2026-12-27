// Run with Node.js in orbis/updates. Uses only synthetic scenes and the release payload.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const payload=fs.readFileSync(__dirname+'/ORBIS-All-4.14.0.sh','utf8').split('__DATA__\n')[1];
const src=execFileSync('tar',['xzOf','-','studio.js'],{input:Buffer.from(payload,'base64')}).toString();
for(const file of ['search','search-ui'])assert(src.includes(fs.readFileSync(__dirname+'/'+file+'-4.14.0.js','utf8')));
const I=new Function(src.slice(src.indexOf('function stationMath()'),src.indexOf('function stationWorker()'))+';return stationMath()')();
let seed=41;
const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
const p=new Float32Array(1800);
for(let i=0;i<p.length;i+=3){
 p[i]=rand()*.16;p[i+1]=rand()*.27;p[i+2]=rand()*.37;
}
const moved=I.transform(p,I.pose(0,.24,-.08,.08));
const cloud=new Float32Array([...moved,...I.transform(p,I.pose(0,1.1))]);
const copy=cloud.slice(),r=I.locate(null,p,cloud,I.pose());
assert(r.overlap>.95&&!r.uncertain);
assert(Math.abs(r.roi.m[3]+.24)<.005);
assert(I.cropPoints(cloud,r.roi).length===p.length);
assert.deepEqual(cloud,copy);
assert.throws(()=>I.locate(null,p,I.transform(p,I.pose(0,2)),I.pose()));
assert.throws(()=>I.locate(null,p,p.slice(0,15),I.pose()));
const twin=I.transform(p,I.pose(0,-.24,-.08,.08));
assert.throws(()=>I.locate(null,p,new Float32Array([...moved,...twin]),I.pose()),/Více podobných/);
console.log('4.14.0 · sources, translation, crop, immutable input, no match, sparse scene, duplicates OK');
