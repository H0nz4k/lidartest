const assert=require("node:assert/strict"),vm=require("node:vm"),fs=require("node:fs"),path=require("node:path");
const elements=new Map(),calls=[];
const ctx={getImageData(x,y,w,h){return {data:new Uint8ClampedArray(w*h*4)}},putImageData(){},scale(){},fillRect(){},beginPath(){},moveTo(){},lineTo(){},stroke(){},fillText(){}};
function el(id){if(!elements.has(id))elements.set(id,{textContent:"",value:"",disabled:false,dataset:{},style:{},clientWidth:180,clientHeight:250,parentElement:{clientWidth:180},toggleAttribute(k,on){if(on)this[k]="";else delete this[k];return !!on;},setAttribute(k,v){this[k]=v;},classList:{add(){},remove(){},toggle(){}},getContext:()=>ctx});return elements.get(id);}
let s={right_dir_high:true,theta_default:103,motor_defaults:[100,350,800],motor_profile:[100,350,800],state:"idle",lidar:false,frames:40,motion:true,bench:true,max_angle:10,points:0,slices:0,angle:null,export:false,scan:null,level:null,pulses:0,requested_pulses:0};
let fail=false,confirm=true;
const context=vm.createContext({document:{getElementById:el},window:{addEventListener(){},isSecureContext:false,confirm:()=>confirm},crypto:{getRandomValues:a=>a.fill(2)},TextDecoder,devicePixelRatio:1,setInterval(){},setTimeout(){},navigator:{},fetch:async(url,opt)=>{
 const body=opt.body?JSON.parse(opt.body):null;calls.push({url,body});assert.equal(opt.headers["X-HanzScan-Control"],"1");if(fail)throw Error("offline");
 if(url==="/api/jog"){assert.equal(body.confirmed,true);s={...s,state:"running",operation:"jog",requested_pulses:800};}
 if(url==="/api/sweep"){
   if(!s.lidar)return {ok:false,json:async()=>({error:"LiDAR neposílá platné rámce"})};
   assert.equal(body.confirmed,true);s={...s,state:"running",operation:"sweep"};
 }
 if(url==="/api/stop")s={...s,state:"stopped"};
 if(url==="/api/clear")s={...s,points:0,slices:0,scan:null,export:false};
 return {ok:true,json:async()=>url==="/api/cloud"?[]:{...s}};
}});
const html=fs.readFileSync(path.join(__dirname,"../web/rpi.html"),"utf8");
vm.runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],context);
const ev=x=>vm.runInContext(x,context);
const latest=()=>calls.at(-1);
(async()=>{
 ev('turnLevel({clockwise_deg:270,turn:2,current:[[-2,1],null,[2,-1]],previous:[[1,0],[2,1]]},3,true)');
 assert.equal(el("dialAngle").textContent,"270,0°");
 assert.equal(el("dialPointer").transform,"rotate(270 80 80)");
 assert.equal(el("rollSpan").textContent,"Příčný 4,0°");
 assert.equal(el("newRoll").d.split("M").length,3);
 assert.ok(el("oldPitch").d.includes("L"));
 ev("turnLevel(null)");
 assert.equal(el("dialAngle").textContent,"—");assert.equal(el("oldRoll").d,"");
 el("arc").value="10";el("passes").value="2";el("sweepdir").value="right";
 await ev("poll()");
 assert.match(el("dir-map").textContent,/vpravo HIGH, vlevo LOW/);
 assert.equal(Number(el("theta").value),103);el("theta").value="102.8";
 assert.equal(Number(el("minpps").value),100);
 assert.equal(Number(el("maxpps").value),350);
 assert.equal(Number(el("ramp").value),800);
 assert.match(el("profile").textContent,/100–350 STEP.s · rampa 800/);
 el("minpps").value="40";el("maxpps").value="100";el("ramp").value="50";
 await ev("poll()");assert.equal(el("minpps").value,"40");
 assert.equal(el("left").disabled,false);assert.equal(el("right").disabled,false);
 assert.equal(el("start").disabled,false);assert.match(el("levelstatus").textContent,/neblokuje sken/);
 confirm=false;el("right").onclick();assert(!calls.some(c=>c.url==="/api/jog"));confirm=true;
 await ev('act("jog",{direction:"right",confirmed:true})');
 assert.equal(latest().body.min_pps,40);assert.equal(latest().body.ramp,50);assert.equal(latest().body.direction,"right");assert.equal(el("right").disabled,true);assert.equal(el("stop").disabled,false);
 await ev('act("stop",{})');assert.equal(latest().url,"/api/stop");assert.equal(el("right").disabled,false);
 assert(latest().body.seq>calls.find(c=>c.url==="/api/jog").body.seq);
 await ev('act("jog",{direction:"left",confirmed:true})');assert.equal(latest().body.direction,"left");
 await ev('act("stop",{})');
 await ev('act("jog",{direction:"roundtrip",confirmed:true})');assert.equal(latest().body.direction,"roundtrip");
 await ev('act("stop",{})');
 el("arc").value="45";el("start").onclick();assert.match(el("error").textContent,/10°/);assert(!calls.some(c=>c.url==="/api/sweep"));
 el("arc").value="10";await ev('act("sweep",{arc:10,passes:2,direction:"right",confirmed:true})');assert.match(el("error").textContent,/LiDAR/);
 await ev("poll()");assert.match(el("error").textContent,/LiDAR/);
 s={...s,lidar:true,step_timing:{n:400,min_ms:9.99,max_ms:10.1,max_error_ms:.1}};await ev("poll()");
 assert.match(el("timing").textContent,/9.99–10.10/);
 await ev('act("sweep",{arc:10,passes:2,direction:"right",confirmed:true})');assert.equal(el("start").disabled,true);assert.equal(el("state").textContent,"Plynulé skenování");assert.equal(latest().body.theta_zero,102.8);
 await ev('act("stop",{})');
 for(const value of ["","0","6.5","101"]){
   el("passes").value=value;const before=calls.length;el("start").onclick();
   assert.match(el("error").textContent,/1 do 100/);assert.equal(calls.length,before);
 }
 for(const passes of [12,100]){
   el("passes").value=String(passes);el("start").onclick();await new Promise(resolve=>setImmediate(resolve));
   assert.equal(latest().url,"/api/sweep");assert.equal(latest().body.passes,passes);
   assert.equal(el("passes").disabled,true);await ev('act("stop",{})');
 }
 el("align").checked=true;el("voxel").value="5";el("exportmode").value="distance";
 el("hd").checked=true;el("hd").onchange();el("hdspeed").value="50";el("background").checked=true;
 assert.equal(el("hdspeed").disabled,false);
 el("start").onclick();await new Promise(resolve=>setImmediate(resolve));
 assert.equal(latest().body.high_density,true);assert.equal(latest().body.background,true);
 assert.equal(latest().body.voxel_mm,5);assert.equal(latest().body.color_mode,"distance");
 assert.equal(latest().body.align,true);
 assert.equal(latest().body.hd_speed,50);assert.equal(latest().body.ramp,50);assert(!("min_pps" in latest().body));
 s={...s,sweep:{remaining_s:95,background:true,high_density:true,speed:53}};await ev("poll()");
 assert.match(el("eta").textContent,/1 min 35 s/);assert.match(el("profile").textContent,/53 STEP/);
 s={...s,state:"saving"};await ev("poll()");assert.equal(el("start").disabled,true);
 s={...s,state:"complete",filtered:true};await ev("poll()");assert.equal(el("filtered").disabled,false);
 await ev('act("stop",{})');
 s={...s,scan:"test-scan",points:50,slices:1,export:true};await ev("poll()");assert.equal(el("clear").disabled,false);
 const interrupted={...s,state:"error",scan_status:"error",operation:"sweep",error:"Watchdog DMA"};
 context.interrupted=interrupted;
 ev("show(interrupted)");assert.equal(el("partial").hidden,false);
 assert.match(el("savedPoints").textContent,/50 bodů/);assert.match(el("error").textContent,/Watchdog DMA/);
 for(const change of [{export:false},{points:0},{scan_status:"complete"},{operation:"jog"},{state:"running"}]){
   context.change=change;ev("show({...interrupted,...change})");assert.equal(el("partial").hidden,true);
 }
 await ev("poll()");
 await ev('act("clear",{})');assert.equal(el("counts").textContent,"0 bodů • 0 řezů");assert.equal(el("clear").disabled,true);
 ev('level({roll:.5,pitch:-.5,stable:true})');assert.equal(el("levelstatus").textContent,"Vyrovnáno ±1°");
 el("gps").onclick();assert.match(el("gpsnote").textContent,/HTTP hotspot/);
 s={...s,level:{calibrated:true,roll:0,pitch:0,stable:true}};
 await ev('act("level",{confirmed:true,reset:false})');
 assert.equal(latest().url,"/api/level");assert.equal(el("uncalibrate").disabled,false);
 context.file=new Blob(["ply\nformat ascii 1.0\nelement vertex 2\nproperty float x\nproperty float y\nproperty float z\nend_header\n1 2 3\n0 0 0\n"]);
 await ev("readPly(file)");assert.equal(ev("current().length"),2);
 el("view-top").onclick();assert.equal(ev("mode"),"top");
 el("palette").value="distance";el("palette").onchange();assert.equal(el("legend").textContent,"0 m → 4 m");
 el("clip").value="2";el("clip").onchange();assert.equal(ev("radius"),2);
 el("clip").value="0";el("clip").onchange();assert(ev("radius")>3.7);
 assert.equal(ev("current().length"),2);
 el("live").onclick();assert.equal(ev("offline"),null);
 s={...s,state:"idle",sweep:{},turntable_available:true,steps_per_rev:3200,hd_pattern:[50,53,47,51,49,52]};
 await ev("poll()");
 for(const [id,n,base,eta,mm] of [["test360",1,0,"0:13"],["quick360",3,0,"0:31"],["bridge360",4,0,"0:40"],["shop360",6,100,"3:17"],["fine360",12,50,"12:57"],
     ["balanced360",20,100,"10:42"],["indoor360",50,50,"53:13"],["outdoor360",50,50,"53:13"],
     ["woodTest360",6,50,"6:35",5],["wood360",24,50,"25:41",5],["tree360",18,75,"12:53",10],["garden360",12,100,"6:28",10]]){
   const before=calls.length;
   el(id).onclick();assert.equal(calls.length,before);
   assert.equal(el(id+"Time").textContent,eta);
   el("start").onclick();await new Promise(resolve=>setImmediate(resolve));
   const b=latest().body;
   assert.equal(latest().url,"/api/sweep");
   assert.equal(b.registration_only,id==="bridge360");
   assert.equal(b.one_way,true);assert.equal(b.arc,360);assert.equal(b.passes,n);
   if(mm){
     assert.equal(b.voxel_mm,mm);
     assert.equal(b.filter_mode,"outdoor");
     assert.equal(el("outdoorSize").textContent,String(mm));
     assert.equal(el("sceneHint").hidden,false);
     assert(!("clip" in b));
   }
   if(id==="balanced360"){assert.equal(b.voxel_mm,5);assert.equal(b.filter_mode,"voxel");}
   else if(n===50){
     assert.equal(b.filter_mode,id==="indoor360"?"voxel":"outdoor");
     assert.equal(b.voxel_mm,id==="indoor360"?3:10);
   }
   if(base){assert.equal(b.high_density,true);assert.equal(b.hd_speed,base);assert.equal(b.ramp,800);}
   else{assert(!b.high_density);assert.deepEqual([b.min_pps,b.max_pps,b.ramp],[100,350,800]);}
   await ev('act("stop",{})');
 }
 console.log("PASS: 360 presets, payloads and duration at 3200 STEP/rev");
 fail=true;await ev("poll()");assert.equal(el("link").textContent,"Odpojeno");assert.equal(el("start").disabled,true);
 console.log("PASS: RPi UI independent jog, direct START, STOP, error persistence, GPS and optional level");
})().catch(e=>{console.error(e);process.exitCode=1;});
