// Run with Node.js in orbis/updates. Uses only synthetic scenes and the release payload.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const payload=fs.readFileSync(__dirname+'/ORBIS-All-4.21.0.sh','utf8').split('__DATA__\n')[1];
const src=execFileSync('tar',['xzOf','-','studio.js'],{input:Buffer.from(payload,'base64')}).toString();
for(const file of ['planner','planner-ui'])assert(src.includes(fs.readFileSync(__dirname+'/'+file+'-4.21.0.js','utf8')));
const I=new Function(src.slice(src.indexOf('function stationMath()'),src.indexOf('function stationWorker()'))+';return stationMath()')();
for(const [d,turns,speed,filter] of [[.5,24,50,5],[1.5,18,75,10],[3,18,75,10],[3.1,12,100,10],[6,12,100,10]]){
 const p=I.scanPreset(d);assert.deepEqual([p.turns,p.hd,p.mm,p.ramp],[turns,speed,filter,800]);
}
for(const d of [NaN,.49,6.1])assert.equal(I.scanPreset(d),null);
const pts=[];
for(let i=0;i<32;i++)for(let j=0;j<40;j++)pts.push(i*.02,j*.02,0);
const m=I.reconstruct([Float32Array.from(pts)]),origins=[[0,1,.6]];
const r=I.scanPlan(m,origins);
assert(r.zones.length>0&&r.zones.length<=3);
for(const z of r.zones){
 assert(z.seen>=.6*z.samples&&z.ids.every(i=>m.boundary[i]));
 assert(Math.abs(Math.hypot(z.p[0]-z.o[0],z.p[1]-z.o[1])-z.distance)<1e-6);
}
assert.equal(I.scanPlan(m,[]).zones.length,0);
assert.equal(I.scanPlan({...m,boundary:[]},origins).zones.length,0);
// A roof between the scanner and the patch occludes all original boundaries.
const k=m.vertices.length;
m.vertices.push([-8,-8,.3],[8,-8,.3],[8,8,.3],[-8,8,.3]);
m.faces.push([k,k+1,k+2],[k,k+2,k+3]);
assert.equal(I.scanPlan(m,origins).zones.length,0);
console.log('4.21.0 · presets, limits, target, distance, no boundary, occlusion OK');
