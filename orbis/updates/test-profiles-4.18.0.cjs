// Run with Node.js in orbis/updates. Uses only synthetic scenes and the release payload.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const payload=fs.readFileSync(__dirname+'/ORBIS-All-4.18.0.sh','utf8').split('__DATA__\n')[1];
const src=execFileSync('tar',['xzOf','-','studio.js'],{input:Buffer.from(payload,'base64')}).toString();
for(const file of ['profiles','profiles-ui'])assert(src.includes(fs.readFileSync(__dirname+'/'+file+'-4.18.0.js','utf8')));
const I=new Function(src.slice(src.indexOf('function stationMath()'),src.indexOf('function stationWorker()'))+';return stationMath()')();
function tube(axis,taper=0,arc=3.5){
 const a=[];
 for(let i=0;i<101;i++)for(let j=0;j<52;j++){
  const t=arc*j/51,r=.2+taper*i/100;
  const p=[0,0,0];p[axis]=i*.02;
  p[(axis+1)%3]=.1+r*Math.cos(t);p[(axis+2)%3]=-.2+r*Math.sin(t);
  a.push(...p);
 }
 return new Float32Array(a);
}
for(const [axis,mode] of ['x','y','z'].entries()){
 const a=tube(axis),copy=a.slice(),r=I.profiles([a],mode);
 assert(r.rows.every(x=>Math.abs(x.r-.2)<1e-5));assert.equal(r.counts[0],0);
 assert.deepEqual(a,copy);
}
const p=tube(2,-.08);
const t=I.profiles([p],'trunk');
assert(t.rows[0].r>t.rows.at(-1).r+.04);
assert.deepEqual(I.profiles([p],'trunk'),t);
assert.throws(()=>I.profiles([tube(2,0,.4)],'trunk'));
assert.throws(()=>I.profiles([new Float32Array(360)],'trunk'));
const smooth=I.profiles([tube(2)],'smooth');
assert(smooth.counts[1]>3000);
const pts=[],wall=[];
for(let i=0;i<250;i++){
 for(const y of [.05,.19])pts.push(i*.004,y,i*.003);
 for(let j=0;j<30;j++)wall.push(i*.004,j*.01,0);
}
const rods=I.profiles([new Float32Array(pts)],'line');
assert.equal(rods.rows.length,2);
assert(rods.rows.every(r=>Math.abs(r.span-1.245)<.003));
assert.throws(()=>I.profiles([new Float32Array(wall)],'trunk'));
console.log('4.18.0 · sources, XYZ cylinders, taper, short arcs, sparse, curved surface, two inclined rods, plane OK');
