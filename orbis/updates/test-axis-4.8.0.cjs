// Run with Node.js in orbis/updates. Uses only synthetic scenes and the release payload.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const payload=fs.readFileSync(__dirname+'/ORBIS-All-4.8.0.sh','utf8').split('__DATA__\n')[1];
const src=execFileSync('tar',['xzOf','-','studio.js'],{input:Buffer.from(payload,'base64')}).toString();
const html=JSON.parse(src.split('frame.srcdoc=')[1].split(".replace('SCAN_IDENTIFIER'")[0]);
const lib=html.slice(html.indexOf('function icpTree('),html.indexOf('function icpPoint('))+
html.slice(html.indexOf('function raySides('),html.indexOf('async function start()'));
const {raySides,axisEstimate}=vm.runInNewContext(lib+';({raySides,axisEstimate})');
for(const [direction,mm] of [['right',-64],['left',37],['left',0]]){
 const pts=[],want=[];
 for(let i=0;i<1800;i++){
  const a=i/1800*2*Math.PI*(direction==='right'?-1:1),c=Math.cos(a),s=Math.sin(a);
  for(const sign of [-1,1]){
   const x0=-mm*.001*s,y0=mm*.001*c;
   const hit=(v,p,b)=>Math.abs(v)<1e-10?Infinity:(Math.sign(v)*b-p)/v;
   const len=Math.min(hit(sign*c,x0,1.3),hit(sign*s,y0,2.1));
   for(const z of [-.6,-.1,.3,.85]){pts.push(c*sign*len,s*sign*len,z,sign);want.push(sign)}
  }
 }
 const tags=raySides(pts,[want.length],[[1,0]],direction);
 assert(tags.every((x,i)=>x===want[i]));
 assert.throws(()=>raySides(pts,[want.length/3],[[1,0]],direction));
 if(mm){
  const fit=axisEstimate(pts);
  assert(Math.abs(fit.mm-mm)<=3,JSON.stringify(fit));
  assert(fit.after<fit.before);
  console.log(direction,fit)
 }else assert.throws(()=>axisEstimate(pts),/Nejednoznačný/);
}
console.log('PASS · both directions, signed offsets, partial turn, zero displacement');
