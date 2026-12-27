// Run with Node.js in orbis/updates. Uses only synthetic scenes and the release payload.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const payload=fs.readFileSync(__dirname+'/ORBIS-All-4.11.0.sh','utf8').split('__DATA__\n')[1];
const src=execFileSync('tar',['xzOf','-','studio.js'],{input:Buffer.from(payload,'base64')}).toString();
const html=JSON.parse(src.split('frame.srcdoc=')[1].split(".replace('SCAN_IDENTIFIER'")[0]);
const code=fs.readFileSync(__dirname+'/shapes-4.11.0.js','utf8');
assert(html.includes(code)&&html.includes('id=shapes'));
const detect=vm.runInNewContext(code+';detectShapes');
function check(fn,expected,name='Objekt 1'){
 const points=[];
 for(let i=0;i<64;i++)for(let j=0;j<64;j++){
  const [x,y,z]=fn(i/63,j/63);
  points.push(2+.8*x-.6*y,3+.6*x+.8*y,z,0)
 }
 const parts={names:['Zbytek',name],counts:[0,4096],labels:new Uint8Array(4096).fill(1)};
 const p=new Float32Array(points),saved=p.slice();
 assert.equal(detect(p,parts)[1]?.label,expected);
 assert.deepEqual(p,saved)
}
check((u,v)=>[u,.6*v,.01*v],'Vodorovný útvar');
check((u,v)=>[u,.6*v,0],undefined,'Podlaha / zem?');
check((u,v)=>[u,0,v],'Svislý panel?');
check((u,v)=>[.06*u,0,v],undefined);
check((u,v)=>[.03*Math.cos(6.28*u),.03*Math.sin(6.28*u),v],'Úzký svislý prvek');
check((u,v)=>[.3*Math.cos(2*u-1),.3*Math.sin(2*u-1),2*v],'Kmen nebo sloup?');
check((u,v)=>[0,0,0],undefined);
console.log('4.11.0 · archive, transformed shapes, floor, degenerate input and immutability OK')
