// Run with Node.js in orbis/updates. Uses only synthetic scenes and the release payload.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const payload=fs.readFileSync(__dirname+'/ORBIS-All-4.9.0.sh','utf8').split('__DATA__\n')[1];
const src=execFileSync('tar',['xzOf','-','studio.js'],{input:Buffer.from(payload,'base64')}).toString();
const html=JSON.parse(src.split('frame.srcdoc=')[1].split(".replace('SCAN_IDENTIFIER'")[0]);
const code=html.slice(html.indexOf('// Occupied cells index'),html.indexOf('// ORBIS 4.8.0.'));
assert.equal(code.trim(),fs.readFileSync(__dirname+'/geometry-4.9.0.js','utf8').trim());
const {noiseMask,patchSingleGaps,separateCores}=vm.runInNewContext(code+';({noiseMask,patchSingleGaps,separateCores})',{performance});
(async()=>{
 const p=new Float32Array([0,0,1,1,.005,0,1,1,-.005,0,1,1,1,1,1,1]),original=p.slice();
 assert.deepEqual([...await noiseMask(p,1,async()=>{})],[1,1,1,0]);
 assert.deepEqual([...await noiseMask(p,2,async()=>{})],[0,0,0,0]);
 assert.deepEqual(p,original);
 const a=new Float32Array(25).fill(1);
 a[12]=0;
 assert.equal(patchSingleGaps(a,5,.04,.12,.02),1);
 assert.equal(a[12],1);
 a[12]=0;a[13]=2;
 assert.equal(patchSingleGaps(a,5,.04,.12,.02),0);
 const map=new Map(),add=key=>map.set(key,{key,n:10,id:-1});
 for(const start of [0,9])for(let x=0;x<5;x++)for(let y=0;y<5;y++)add(start+x+100*y);
 for(let x=5;x<9;x++)add(x+200);
 const split=mode=>separateCores([...map.values()],540,mode,k=>map.get(k),[1,-1,100,-100,10000,-10000]);
 assert.equal(split(0).length,1);
 for(const mode of [1,2]){
  const groups=split(mode);
  assert.equal(groups.length,2);
  assert.equal(new Set(groups.flatMap(g=>g.group)).size,map.size);
  assert.equal(groups.reduce((sum,g)=>sum+g.count,0),540);
 }
 console.log('4.9.0 OK · noise masks, unchanged input, depth discontinuity, bridge separation, coverage')
})().catch(err=>{console.error(err);process.exitCode=1});
