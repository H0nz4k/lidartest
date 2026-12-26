import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';

const html=readFileSync(new URL('./detail.html',import.meta.url),'utf8');
const source=html.slice(html.indexOf('async function segment('),html.indexOf('async function start('));
const segment=runInNewContext(source+';segment');
const points=[];
// Perpendicular floor and wall, two isolated patches crossing a cell boundary.
for(let i=0;i<36;i++)for(let j=0;j<36;j++)for(let k=0;k<4;k++){
 const a=i*.05+.01+k*.002,b=j*.05+.01;
 points.push(a,b,-1,0,1.9,a,b-1,0)
}
for(const off of [.25,1.1])for(let i=0;i<6;i++)for(let j=0;j<6;j++)for(let k=0;k<4;k++)
 points.push(off+.01+.05*i,.21+j*.05,-.8+k*.002,0);
const input=new Float32Array(points);
const {names,labels,counts}=await segment(input,.05,async()=>{});
assert.deepEqual(input,new Float32Array(points));
assert.equal(counts.reduce((a,b)=>a+b),points.length/4);
assert.equal(names.filter(n=>n.startsWith('Podlaha')).length,1);
assert.equal(names.filter(n=>n.startsWith('Stěna')).length,1);
assert.notEqual(labels.at(-1),labels.at(-145));
for(const id of [labels.at(-1),labels.at(-145)]){
 assert.match(names[id],/^Objekt /);
 assert.equal(counts[id],144)
}
