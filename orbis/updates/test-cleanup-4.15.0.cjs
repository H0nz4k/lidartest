// Run with Node.js in orbis/updates. Uses only synthetic scenes and the release payload.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const payload=fs.readFileSync(__dirname+'/ORBIS-All-4.15.0.sh','utf8').split('__DATA__\n')[1];
const src=execFileSync('tar',['xzOf','-','studio.js'],{input:Buffer.from(payload,'base64')}).toString();
for(const file of ['cleanup','cleanup-ui'])assert(src.includes(fs.readFileSync(__dirname+'/'+file+'-4.15.0.js','utf8')));
const I=new Function(src.slice(src.indexOf('function stationMath()'),src.indexOf('function stationWorker()'))+';return stationMath()')();
function patch(width,height,x){
 const p=[];
 for(let i=0;i<width;i++)for(let j=0;j<height;j++)p.push(.005+x+.02*i,.005+.02*j,.003);
 return new Float32Array(p);
}
const main=patch(24,18,0),other=patch(8,10,1),edge=patch(1,18,.48);
const a=new Float32Array([...main,...edge,...other,2,2,2]),b=new Float32Array([...main,...other]);
const copy=a.slice(),r=I.cleanup([a,b]);
assert.deepEqual(a,copy);
assert.deepEqual(I.extract(a,r[0].mask),new Float32Array([...main,...edge]));
assert.deepEqual(I.extract(b,r[1].mask),main);
assert.deepEqual(I.extract(a,r[0].mask,false),new Float32Array([...other,2,2,2]));
assert.deepEqual(I.cleanup([a,b]),r);
const twin=new Float32Array([...main,...patch(24,18,1)]);
assert.throws(()=>I.cleanup([twin]),/podobně/);
assert.throws(()=>I.cleanup([main,other]));
assert.throws(()=>I.cleanup([main.slice(0,30)]));
assert.throws(()=>I.extract(a,new Uint8Array(0)));
assert.equal(I.cleanup([main])[0].count,main.length/3);
console.log('4.15.0 · sources, outliers, fringe, complements, unchanged input, determinism, ambiguous, sparse, invalid mask OK');
