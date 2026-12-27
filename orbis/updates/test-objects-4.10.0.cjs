// Run with Node.js in orbis/updates. Uses only synthetic scenes and the release payload.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const payload=fs.readFileSync(__dirname+'/ORBIS-All-4.10.0.sh','utf8').split('__DATA__\n')[1];
const src=execFileSync('tar',['xzOf','-','studio.js'],{input:Buffer.from(payload,'base64')}).toString();
const html=JSON.parse(src.split('frame.srcdoc=')[1].split(".replace('SCAN_IDENTIFIER'")[0]);
assert(html.includes('id=aiHits') && html.includes('async function segment('));
const fragment=fs.readFileSync(__dirname+'/fragments-4.10.0.js','utf8');
assert(html.includes(fragment));
const worker=execFileSync('tar',['xzOf','-','worker.py'],{input:Buffer.from(payload,'base64')}).toString();
assert.equal(worker,fs.readFileSync(__dirname+'/worker-4.10.0.py','utf8'));
const recover=vm.runInNewContext(fragment+';recoverFragments');
const voxel=(x,y,id)=>({key:x+y*100,x,y,z:0,id,n:4});
function test(id){
 const group=[voxel(0,0,-1),voxel(1,0,-1)];
 const all=[...group,voxel(-1,1,7),voxel(2,1,id)];
 const map=new Map(all.map(v=>[v.key,v]));
 const count=recover([group],k=>map.get(k),1,100,10000,5);
 assert.equal(count,id===7?8:0);
 assert(group.every(v=>v.id===(id===7?7:-1)))
}
test(7);test(8);test(1);test(0);
execFileSync('python3',['-c',`
import numpy as np
${worker.slice(worker.indexOf('def shape_evidence'),worker.indexOf('class Recognizer'))}
z=np.repeat(np.linspace(0,2.4,90),32)
a=np.tile(np.linspace(-1.1,1.1,32),90)
p=np.c_[.34*np.cos(a),.34*np.sin(a),z]
assert shape_evidence(p,['Kmen'])['label']=='Možný kmen'
assert shape_evidence(p,[])['label']=='Svislý válec'
p[:,0]=.2
assert shape_evidence(p,['Kmen']) is None
q=np.random.default_rng(42).uniform([0,0,0],[1,.6,.01],(2048,3))
assert shape_evidence(q,[])['source']=='shape'
`]);
console.log('4.10.0 OK · packaged Studio and worker, fragment ownership, cylinder, plane, desk')
