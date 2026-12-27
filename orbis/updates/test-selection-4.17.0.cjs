// Run with Node.js in orbis/updates. Uses only synthetic scenes and the release payload.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const payload=fs.readFileSync(__dirname+'/ORBIS-All-4.17.0.sh','utf8').split('__DATA__\n')[1];
const src=execFileSync('tar',['xzOf','-','studio.js'],{input:Buffer.from(payload,'base64')}).toString();
for(const file of ['selection','selection-ui'])assert(src.includes(fs.readFileSync(__dirname+'/'+file+'-4.17.0.js','utf8')));
const I=new Function(src.slice(src.indexOf('function stationMath()'),src.indexOf('function stationWorker()'))+';return stationMath()')();
const cam={w:100,h:100,yaw:0,tilt:Math.PI/2,px:0,py:0,center:[0,0,0],scale:100};
const p=new Float32Array([0,0,.1, 0,0,-.2, 0,0,.09, .2,0,0]);
const masks=[new Uint8Array([15])],groups=[[2,3,2,2]],stamp=new Uint8Array(10000);
stamp[5050]=1;
function act(tool,op,d=.02,show=true,prior=masks){
 return I.editPoints([p],prior,groups,cam,tool,op,[50,50],stamp,d,show).next[0][0];
}
assert.equal(act('pick','replace'),13);
assert.equal(act('lasso','replace'),5);
assert.equal(act('brush','remove'),10);
assert.equal(act('brush','add',.02,true,[new Uint8Array([8])]),13);
assert.equal(act('lasso','replace',Infinity),7);
assert.equal(act('brush','remove',.005),14);
assert.equal(act('brush','replace',.02,false,[new Uint8Array([2])]),2);
assert.equal(masks[0][0],15);
assert.throws(()=>I.editPoints([p],masks,groups,cam,'pick','replace',[5,5],stamp,.02,true));
cam.tilt=0;
const side=new Float32Array([0,-1,0,0,1,0]);
assert.equal(I.editPoints([side],[new Uint8Array([3])],null,cam,'brush','remove',[50,50],stamp,.02,true).next[0][0],2);
console.log('4.17.0 · sources, depth, through, occlusion, add, remove, replace, side view, no hit OK');
