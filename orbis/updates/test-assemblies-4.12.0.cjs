// Run with Node.js in orbis/updates. Uses only synthetic scenes and the release payload.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const payload=fs.readFileSync(__dirname+'/ORBIS-All-4.12.0.sh','utf8').split('__DATA__\n')[1];
const src=execFileSync('tar',['xzOf','-','studio.js'],{input:Buffer.from(payload,'base64')}).toString();
const html=JSON.parse(src.split('frame.srcdoc=')[1].split(".replace('SCAN_IDENTIFIER'")[0]);
const code=fs.readFileSync(__dirname+'/assemblies-4.12.0.js','utf8');
assert(html.includes(code)&&html.includes(fs.readFileSync(__dirname+'/assembly-ui-4.12.0.js','utf8')));
const assemble=vm.runInNewContext(code+';proposeAssemblies');
function test(separation,offset){
 const points=[],labels=[],counts=[0],geometry=[null],names=['Zbytek'];
 function part(label,fn){
  const id=counts.length;
  counts.push(1024);names.push('Objekt '+id);geometry.push({label});
  for(let i=0;i<32;i++)for(let j=0;j<32;j++){
   const [x,y,z]=fn(i/31,j/31);
   points.push(.8*x-.6*y+1,.6*x+.8*y-2,z,0);labels.push(id)
  }
 }
 part('Vodorovný útvar',(u,v)=>[.55*u,.52*v,.5]);
 for(const x of [.08,.08+separation])part('Úzký svislý prvek',(u,v)=>[x+.04*Math.cos(u*6.28),.25+.04*Math.sin(u*6.28),v*.49-offset]);
 part('Svislý panel?',(u,v)=>[.49*u,.5,.51+.42*v]);
 const before=labels.slice();
 const results=assemble(points,{labels,counts,geometry,names});
 assert.deepEqual(labels,before);
 return results[0]
}
const chair=test(.34,0);
assert.equal(chair.label,'Možná židle');
assert.equal(chair.members.length,4);
assert.notEqual(test(.1,0).label,'Možná židle');
assert.equal(test(.34,.3).members.length,2);
assert.equal(assemble([],{labels:[],counts:[0],geometry:[null],names:['Zbytek']}).length,0);
console.log('4.12.0 OK · packaged sources, support separation, gap, unchanged labels, empty input')
