const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const elements = new Map(), pending = [];
const element = id => {
  if (!elements.has(id)) elements.set(id,{textContent:"",disabled:false, getContext:()=>({}),addEventListener(){}});
  return elements.get(id);
};
let state = {state:"idle",reason:"test",motion:true,zeroed:true,sensor:true,limits:true,
  frames:1,crcErrors:0,rpm:618,run:0,slice:0,total:1,angle:0,mpu:false,
  panelButton:true,armTicket:0,startedTicket:0,thetaSign:1,thetaZero:0,pivot:[0,0,0]};
const context = vm.createContext({document:{getElementById:element},window:{addEventListener(){}},
  location:{protocol:"file:"},requestAnimationFrame(){},setTimeout(){},confirm:()=>true,
  AbortSignal, HanzGeometry:{xyz:p=>p},fetch:async(url,options)=>{
    pending.push(url);
    if(url==="/api/arm"){assert.equal(options.headers["X-HanzScan"],"1");state={...state,armTicket:42};}
    if(url==="/api/disarm?ticket=42")state={...state,armTicket:0};
    if(url==="/api/slice")return {ok:true,json:async()=>({run:1,slice:0,angle:0,points:[[0,1000,100]]})};
    if(url==="/api/ack?run=1&slice=0")state={...state,state:"done"};
    return {ok:true,json:async()=>({...state})};
  }});
const html=fs.readFileSync(path.join(__dirname,"../web/index.html"),"utf8");
vm.runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],context);
const ev=s=>vm.runInContext(s,context);
(async()=>{
  await ev("poll()"); assert.equal(element("arm").disabled,false);
  await ev('action("/api/arm")'); assert.equal(ev("armTicket"),42);
  assert.equal(element("arm").textContent,"Zrušit fyzické START");
  await ev("poll()"); assert(pending.includes("/api/arm?ticket=42"));
  await ev('action("/api/disarm?ticket=42")'); assert.equal(ev("armTicket"),0);
  await ev('action("/api/arm")');
  state={...state,armTicket:0}; await ev("poll()"); assert.equal(ev("armTicket"),0);
  await ev('action("/api/arm")');
  state={...state,armTicket:0,startedTicket:42,run:1,state:"ready",zeroed:false};
  await ev("poll()");
  assert.equal(ev("ownedRun"),1); assert.equal(ev("armTicket"),0);
  assert.equal(ev("cloud.length"),1); assert.equal(ev("lastSlice"),0);
  assert(pending.includes("/api/ack?run=1&slice=0"));
  assert.equal(ev("status.state"),"done");
  console.log("PASS: mock web arm/renew/disarm/expire, physical START adopts first slice and ACK");
})().catch(e=>{console.error(e);process.exitCode=1;});
