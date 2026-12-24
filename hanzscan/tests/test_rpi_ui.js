const assert=require("node:assert/strict"),vm=require("node:vm"),fs=require("node:fs"),path=require("node:path");
const elements=new Map(),calls=[];
const ctx={scale(){},fillRect(){},beginPath(){},moveTo(){},lineTo(){},stroke(){},fillText(){}};
function el(id){if(!elements.has(id))elements.set(id,{textContent:"",value:"",disabled:false,checked:false,style:{},clientWidth:180,clientHeight:250,parentElement:{clientWidth:180},classList:{add(){},remove(){}},checkValidity:()=>true,getContext:()=>ctx});return elements.get(id);}
let s={state:"idle",zeroed:false,lidar:true,frames:40,motion:true,max_angle:10,points:0,slices:0,angle:null,export:false,scan:null,level:{roll:.5,pitch:-.5,stable:true}};
let fail=false;
const context=vm.createContext({document:{getElementById:el},window:{addEventListener(){},isSecureContext:false},crypto:{getRandomValues:a=>a.fill(2)},devicePixelRatio:1,setInterval(){},setTimeout(){},navigator:{},fetch:async(url,opt)=>{
 calls.push(url);assert.equal(opt.headers["X-HanzScan-Key"],"key");if(fail)throw Error("offline");
 if(url==="/api/zero")s={...s,state:"ready",zeroed:true};if(url==="/api/scan")s={...s,state:"running",zeroed:false};if(url==="/api/stop")s={...s,state:"stopped",zeroed:false};
 return {ok:true,json:async()=>url==="/api/cloud"?[]:{...s}};
}});
const html=fs.readFileSync(path.join(__dirname,"../web/rpi.html"),"utf8");
vm.runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],context);
const ev=x=>vm.runInContext(x,context);
(async()=>{
 el("arc").value="10";el("inc").value="2";ev('key="key"');
 await ev("poll()");assert.equal(el("roll").textContent,"0.5°");assert.equal(el("levelstatus").textContent,"Vyrovnáno ±1°");
 assert.equal(el("start").disabled,true);
 el("confirmed").checked=true;ev("controls()");assert.equal(el("zero").disabled,false);
 await ev('act("zero")');assert.equal(el("start").disabled,false);
 // Reproduce a late idle heartbeat, then current ready status must restore controls.
 ev('show({...state,state:"idle",zeroed:false})');assert.equal(el("start").disabled,true);
 await ev("poll()");assert.equal(el("start").disabled,false);
 el("arc").value="45";ev("controls()");assert.equal(el("start").disabled,true);assert.match(el("arcnote").textContent,/10°/);
 el("arc").value="10";ev("controls()");assert.equal(el("start").disabled,false);
 await ev('act("scan")');assert.equal(el("start").disabled,true);assert.equal(el("stop").disabled,false);
 await ev('act("stop")');assert(calls.includes("/api/stop"));
 ev('level({roll:5,pitch:-3,stable:true})');assert.equal(el("levelstatus").textContent,"Vyrovnej základnu");
 el("gps").onclick();assert.match(el("gpsnote").textContent,/HTTP hotspot/);
 fail=true;await ev("poll()");assert.equal(el("link").textContent,"Odpojeno");assert.equal(el("start").disabled,true);assert.equal(el("roll").textContent,"—");
 console.log("PASS: RPi UI level, zero, START/STOP, GPS fallback, offline state");
})().catch(e=>{console.error(e);process.exitCode=1;});
