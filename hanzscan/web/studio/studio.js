"use strict";
const $=id=>document.getElementById(id);
const fmt=n=>n.toLocaleString("cs-CZ");
const apiHeaders={"X-HanzScan-Control":"1"},sizes=[3,5,10,20];
const canvas=$("drawing"),ctx=canvas.getContext("2d"),gpu=$("gpu");
const pressed=(button,on)=>button.setAttribute("aria-pressed",String(on));
const overview=window.createOverview($,download);
function notice(t){
  $("notice").textContent=t;
  if(mode==="overview")$("atlasMessage").textContent=t;
}
const labels={height:"Výška od −2 do +2 m",range:"Vzdálenost od 0 do 4 m",depth:"Hloubka od vzdálených bodů po blízké"};
const outsideLabels={...labels,height:"Výška od −3 do +9 m",range:"Vzdálenost od 0 do 9 m"};
function outside(){
  return mode!=="compare"&&((A.scan?.filter_mode==="outdoor"&&$("filter").value==="0")||$("filter").value==="outdoor"||($("filter").value==="stored"&&storedKey()==="outdoor"));
}
// Keep the same colour scale when switching from all points to a preview
// or a surface. All comparison tiles also share the same scale.
let rangeSource=null,localScale=null;
function heightScale(){
  if($("color").value!=="local")return outside()?[-3,12]:[-2,4];
  const p=detailView.selected();
  if(!p?.length)return [-2,4];
  if(rangeSource!==p){
    let low=Infinity,high=-Infinity;
    for(let i=2;i<p.length;i+=3){low=Math.min(low,p[i]);high=Math.max(high,p[i]);}
    rangeSource=p;localScale=high>low?[low,high-low]:[low-.5,1];
  }
  return localScale;
}
const colorIndex=()=>({height:0,local:0,range:1,depth:2})[$("color").value];
const cuts=["all","near","far","slice"];
let mode="single",view="orbit",yaw=-32,pitch=24,zoom=1,panX=0,panY=0,radius=1;
let orientationOffset=0;
let pan=false,measure=false,marks=[],match=null,registered=null;
let activePoints=null,animation=0,dpr=1,tiles=[],gl=null,scans=[],liveId=null;
const clamp=(val,lo,hi)=>Math.max(lo,Math.min(hi,val));

const A={cache:new Map()},B={cache:new Map()};
const assembly=createAssembly();
const detailView=createDetail();
const automatic=()=>mode==="merge"&&assembly.active;
const dot=(axis,x,y,z)=>axis[0]*x+axis[1]*y+axis[2]*z;
function visible(depth,cut){
  return cut===0||(cut===1&&depth>=0)||(cut===2&&depth<=0)||(cut===3&&Math.abs(depth)<=.2);
}
function palette(t){
  const u=clamp(t,0,1)*4,i=Math.min(3,Math.floor(u));
  const colors=[[70,121,207],[40,181,229],[88,224,186],[255,219,141],[255,132,95]];
  return colors[i].map((x,j)=>Math.round(x+(colors[i+1][j]-x)*(u-i)));
}
const ramp=Array.from({length:256},(_,i)=>palette(i/255));
function initGPU(){
  if(!window.THREE)return;
  const context=gpu.getContext("webgl2",{alpha:false,preserveDrawingBuffer:true});
  if(!context)return;
  const renderer=new THREE.WebGLRenderer({canvas:gpu,context,preserveDrawingBuffer:true});
  renderer.setClearColor(0x07121d);
  renderer.autoClear=false;
  const scene=new THREE.Scene(),camera=new THREE.OrthographicCamera();
  const uniforms=Object.fromEntries(["right","up","eye","scale","offset","diam","colorBy","cut","span","layer","outside","heightScale"].map(k=>[k,{value:0}]));
  const material=new THREE.ShaderMaterial({uniforms,
    vertexShader:`
    uniform vec3 right, up, eye;
    uniform vec2 scale, offset, heightScale;
    uniform float diam, span;
    uniform int colorBy, cut, layer, outside;
    varying vec3 tint;
    vec3 palette(float t){
      vec3 a=vec3(70.,121.,207.),b=vec3(40.,181.,229.),c=vec3(88.,224.,186.),d=vec3(255.,219.,141.),e=vec3(255.,132.,95.);
      float u=clamp(t,0.,1.)*4.;
      return (u<1.?mix(a,b,u):u<2.?mix(b,c,u-1.):u<3.?mix(c,d,u-2.):mix(d,e,u-3.))/255.;
    }
    void main(){
      float z=dot(position,eye);
      vec2 p=vec2(dot(position,right),dot(position,up))*scale+offset;
      if((cut==1&&z<0.)||(cut==2&&z>0.)||(cut==3&&abs(z)>.2))p=vec2(4.);
      gl_Position=vec4(p,-z/1000.,1.);
      gl_PointSize=diam;
      tint=layer==1?vec3(.34,.87,.80):layer==2?vec3(1.,.70,.37):
        layer==3?vec3(.69,.60,1.):layer==4?vec3(.98,.51,.71):
        layer==5?vec3(.54,.77,1.):layer==6?vec3(.83,.93,.43):
        palette(colorBy==0?(position.z-heightScale.x)/heightScale.y:
          colorBy==1?length(position)/(outside==1?9.:4.):.5+.5*z/span);
    }`,
    fragmentShader:`varying vec3 tint; void main(){gl_FragColor=vec4(tint,1.);}`
  });
  const points=new THREE.Points(new THREE.BufferGeometry(),material);
  points.frustumCulled=false;scene.add(points);
  const geometries=new Map();
  gl={renderer,scene,camera,uniforms,points,geometries};
  gpu.addEventListener("webglcontextlost",event=>{event.preventDefault();gl=null;detailView.sync();render();});
}
try{initGPU();}catch(e){console.warn(e);}
function drawGPU(tile,points,layer){
  const {renderer,scene,camera,uniforms,geometries}=gl;
  if(!geometries.has(points)){
    const geometry=new THREE.BufferGeometry();
    geometry.setAttribute("position",new THREE.BufferAttribute(points,3));
    geometries.set(points,geometry);
  }
  gl.points.geometry=geometries.get(points);
  const {x,y,w,h,axes,k,ox,oy,cut,size}=tile;
  const params={right:axes[0],up:axes[1],eye:axes[2],scale:[2*k/w,2*k/h],
    offset:[2*(ox-x)/w-1,1-2*(oy-y)/h],diam:size,span:radius,cut,layer,outside:outside()?1:0,
    colorBy:colorIndex(),heightScale:heightScale()};
  for(const key in params)uniforms[key].value=params[key];
  renderer.setViewport(x,canvas.height-y-h,w,h);
  renderer.render(scene,camera);
}
function drawCPU(t){
  const outdoor=outside(),[low,span]=heightScale();
  const density=mode==="density",bin=density?Math.max(1,Math.round(t.size)):1;
  const w=Math.ceil(t.w/bin),h=Math.ceil(t.h/bin),img=ctx.createImageData(w,h);
  const depth=new Float32Array(w*h),shade=$("color").value;
  if(!density)depth.fill(-Infinity);
  const [u,v,e]=t.axes;
  for(const [p,layer] of t.layers){
    for(let i=0;i<p.length;i+=3){
      const x=p[i],y=p[i+1],z=p[i+2],d=dot(e,x,y,z);
      if(!visible(d,t.cut))continue;
      const X=Math.floor((t.ox-t.x+t.k*dot(u,x,y,z))/bin),Y=Math.floor((t.oy-t.y-t.k*dot(v,x,y,z))/bin);
      if(X<0||X>=w||Y<0||Y>=h)continue;
      if(density){depth[Y*w+X]++;continue;}
      const val=(shade==="height"||shade==="local")?(z-low)/span:shade==="range"?Math.sqrt(x*x+y*y+z*z)/(outdoor?9:4):.5+.5*d/radius;
      const rgb=layer?assembly.colors[layer-1]:ramp[clamp(Math.round(val*255),0,255)];
      const size=Math.round(t.size),start=-Math.floor(size/2);
      for(let j=start;j<start+size;j++)for(let l=start;l<start+size;l++){
        if(Y+j<0||Y+j>=h||X+l<0||X+l>=w)continue;
        const idx=(Y+j)*w+X+l;
        if(d>depth[idx]){
          depth[idx]=d;
          img.data.set(rgb,idx*4);img.data[4*idx+3]=255;
        }
      }
    }
  }
  if(density){
    let max=0;
    for(const n of depth)if(n>max)max=n;
    for(let i=0;i<depth.length;i++)if(depth[i]){
      const f=Math.sqrt(Math.log1p(depth[i])/Math.log1p(max));
      const c=f<.5?[23+42*f,68+226*f,114+178*f]:[44+422*(f-.5),181+98*(f-.5),203-88*(f-.5)];
      img.data.set(c,i*4);img.data[i*4+3]=255;
    }
    $("legend").textContent="Hustota v projekci · 1 až "+fmt(max)+" bodů na políčko · zesílené slabé odrazy";
  }
  if(bin===1)ctx.putImageData(img,t.x,t.y);
  else{
    const buffer=document.createElement("canvas");buffer.width=w;buffer.height=h;
    buffer.getContext("2d").putImageData(img,0,0);
    ctx.imageSmoothingEnabled=false;ctx.drawImage(buffer,t.x,t.y,t.w,t.h);
  }
}
function tag(str,x,y){
  ctx.font="600 "+(12*dpr)+"px system-ui";ctx.textBaseline="middle";
  const width=ctx.measureText(str).width+14*dpr;
  ctx.fillStyle="#0a1a28ea";ctx.fillRect(x,y,width,25*dpr);
  ctx.fillStyle="#b6ffeb";ctx.fillText(str,x+7*dpr,y+12*dpr);
}
function annotate(t){
  const {x,y,w,h,k,ox,oy,axes}=t;
  ctx.save();ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();
  if(t.title)tag(t.title,x+5*dpr,y+5*dpr);
  if(!t.layers[0][0].length)tag("Bez bodů",x+w/2-34*dpr,y+h/2-12*dpr);
  const length=Math.min(w*.28,115*dpr)/k;
  const base=10**Math.floor(Math.log10(length)),unit=base*([5,2,1].find(i=>base*i<=length)||1);
  ctx.fillStyle="#c6efff";ctx.fillRect(x+12*dpr,y+h-11*dpr,unit*k,2*dpr);
  tag(unit>=1?fmt(unit)+" m":fmt(unit*100)+" cm",x+5*dpr,y+h-38*dpr);
  const selected=match?match.filter((_,i)=>i%2===match.length%2):marks;
  const xy=selected.map(p=>[ox+k*dot(axes[0],...p),oy-k*dot(axes[1],...p)]);
  ctx.strokeStyle="#fff";ctx.lineWidth=2*dpr;
  if(xy.length===2){ctx.beginPath();ctx.moveTo(...xy[0]);ctx.lineTo(...xy[1]);ctx.stroke();}
  xy.forEach(([px,py],i)=>{
    ctx.fillStyle="#ff7456";ctx.beginPath();ctx.arc(px,py,5*dpr,0,7);ctx.fill();ctx.stroke();
    tag(i?"B":"A",px+7*dpr,py-15*dpr);
  });
  ctx.restore();
}
function render(){
  if(rangeSource!==detailView.selected())rangeSource=null;
  if(!animation)animation=requestAnimationFrame(paint);
}
function paint(){
  animation=0;
  if(mode==="overview")return;
  dpr=Math.min(2,window.devicePixelRatio||1,2000/Math.max(1,canvas.clientWidth));
  const w=Math.max(2,Math.round(canvas.clientWidth*dpr)),h=Math.max(2,Math.round(canvas.clientHeight*dpr));
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
  ctx.clearRect(0,0,w,h);
  const useGPU=gl&&mode!=="density";
  gpu.hidden=!useGPU;
  if(gl){
    if(gpu.width!==w||gpu.height!==h)gl.renderer.setSize(w,h,false);
    gl.renderer.setClearColor(0x07121d);gl.renderer.clear();
  }
  const axes=Cloud.basis(yaw,pitch),cut=cuts.indexOf($("cut").value);
  const size=Math.max(1,Number($("size").value)*dpr*(mode==="compare"?.55:1));
  const split=mode==="compare",joining=mode==="merge",cols=split?2:1;
  const tw=split?Math.floor(w/2)-1:w,th=split?Math.floor(h/2)-1:h;
  const k=Math.min(tw,th)*.49*zoom/radius;
  tiles=[];
  if(!activePoints&&!split){
    if(gl){for(const g of gl.geometries.values())g.dispose();gl.geometries.clear();}
    return;
  }
  for(let i=0;i<cols*cols;i++){
    const x=(i%cols)*(tw+2),y=Math.floor(i/cols)*(th+2);
    const p=split?cloudFor(sizes[i]):detailView.displayed();
    if(!p)continue;
    let layers=[[p,joining?1:0]];
    if(automatic())layers=assembly.layers(p);
    else if(joining&&registered){
      if(match)layers=match.length%2?[[B.points,2]]:[[p,1]];
      else layers.push([registered,2]);
    }
    const title=split?sizes[i]+" mm · "+fmt(p.length/3):"";
    const tile={x,y,w:tw,h:th,k,ox:x+tw*(.5+panX),oy:y+th*(.5+panY),axes,cut,size,layers,title};
    const center=detailView.center;
    if(center){
      tile.ox-=k*dot(axes[0],...center);
      tile.oy+=k*dot(axes[1],...center);
    }
    tiles.push(tile);
    if(useGPU){
      if(!detailView.surfaceOnly)for(const [pts,layer] of layers)if(pts.length)drawGPU(tile,pts,layer);
      detailView.draw(tile);
    }
    else drawCPU(tile);
    annotate(tile);
  }
  if(gl){
    const visibleSets=new Set(tiles.flatMap(t=>t.layers.map(l=>l[0])));
    for(const [p,g] of gl.geometries)if(!visibleSets.has(p)){g.dispose();gl.geometries.delete(p);}
  }
  $("engine").textContent=useGPU?"Three.js · WebGL 2":mode==="density"?"Projekce v prohlížeči":"Canvas 2D · bez WebGL";
  if(automatic()){
    $("legend").className="assembly";
    $("legend").textContent=assembly.legend();
    return;
  }
  $("legend").className=mode;
  if(!joining&&mode!=="density"&&$("color").value==="local"){
    const [lo,span]=heightScale();
    $("legend").textContent="Výška výběru · "+fmt(+lo.toFixed(2))+" až "+fmt(+(lo+span).toFixed(2))+" m";
    return;
  }
  if(mode!=="density")$("legend").textContent=joining?"Tyrkysová · první sken / oranžová · druhý sken":(outside()?outsideLabels:labels)[$("color").value];
}
function scanTitle(scan){
  const s=scan.id;
  const dt=new Date(s.slice(0,4)+"-"+s.slice(4,6)+"-"+s.slice(6,8)+"T"+s.slice(9,11)+":"+s.slice(11,13)+":"+s.slice(13,15)+"Z");
  return (scan.incomplete?"Nedokončený · ":"")+(scan.registration_only?"Spojovací · ":"")+dt.toLocaleString("cs-CZ")+" · "+fmt(scan.points||0)+" bodů · "+s.slice(-8);
}
// Derived PLYs already carry the chosen reflection. Raw scans and local
// files are always read as supplied, with no inference from the filename.
function needsY(scan,name,wanted){
  const mirrored=!!scan?.mirror_y&&(name==="color.ply"||name==="filtered.ply");
  return mirrored!==!!wanted;
}
function sourceName(slot,full){
  if(slot.file)return "file";
  const f=slot.scan.files;
  if(!full&&f.includes("filtered.ply"))return "filtered.ply";
  return f.includes("color.ply")?"color.ply":"scan.ply";
}
function info(){
  const s=A.scan;
  $("info").textContent=A.file?A.file.name:(s?s.id+" · "+(s.passes||0)+(s.one_way?" otáček · ":" průjezdů · ")+fmt(s.points)+" bodů":"Vyber sken nebo soubor.");
  if(!A.source)return;
  const choice=$("filter").value;
  const what=choice==="outdoor"&&mode!=="compare"?"Outdoor":(A.stored&&A.stored===activePoints&&mode!=="compare")?"Uložený filtr":A.source==="color.ply"?"Plný barevný export":A.file?"Lokální PLY":"Původní PLY";
  $("status").textContent=what+(mode==="compare"?" · buňka obsahuje alespoň dvě měření":activePoints?" · "+fmt(activePoints.length/3)+" bodů":"");
}
function terminate(slot){
  if(slot===A)overview.setSource(null);
  slot.worker?.terminate();
  slot.worker=null;slot.source=null;slot.points=null;slot.ready=false;
  slot.cache.clear();slot.pending=new Set();
}
function outdoorSize(slot){
  return slot.scan?.filter_mode==="outdoor"&&slot.scan?.filter_voxel_mm===5?5:10;
}
function storedKey(){
  return A.scan?.filter_mode==="outdoor"?"outdoor":A.scan?.filter_voxel_mm;
}
function cloudFor(mm){
  if(A.stored&&(mm==="stored"||mm===storedKey()))return A.stored;
  return A.cache.get(mm);
}
function request(slot,mm){
  if(!slot.ready||slot.cache.has(mm)||slot.pending.has(mm))return;
  slot.pending.add(mm);
  slot.worker.postMessage({mm,counts:slot.scan?.pass_counts,outdoorMm:outdoorSize(slot)});
}
function load(slot,full,raw=false){
  terminate(slot);
  const name=slot.source=raw?"scan.ply":sourceName(slot,full);
  const worker=slot.worker=new Worker("/studio/worker.js");
  const prefix=slot===A?"":"Druhý sken · ";
  notice(prefix+"Načítám "+(slot.file?slot.file.name:name)+"…");
  function fail(message){
    if(worker!==slot.worker)return;
    terminate(slot);notice(prefix+message);
    if(slot===B)clearB();
    else{activePoints=null;detailView.sync();render();}
  }
  worker.onerror=e=>fail(e.message||"Prohlížeč nezvládl zpracovat soubor.");
  worker.onmessage=({data})=>{
    if(worker!==slot.worker)return;
    if(data.error){fail(data.error);return;}
    if(data.overview){overview.receive(data);return;}
    if(data.total){notice(prefix+"Načítám "+Math.round(100*data.done/data.total)+" %");return;}
    if(data.ready){
      slot.ready=true;
      if(slot===A)update();else request(B,0);
      return;
    }
    slot.pending.delete(data.mm);
    if(needsY(slot.scan,name,$(slot===A?"mirrorY":"mirrorYB").checked))Cloud.flipAxis(data.points,1);
    const preflipped=!!slot.scan?.flip_z&&(name==="color.ply"||name==="filtered.ply");
    if(preflipped!==$(slot===A?"flipZ":"flipB").checked)Cloud.flipZ(data.points);
    if(slot===A&&name==="filtered.ply")A.stored=data.points;
    else slot.cache.set(data.mm,data.points);
    if(slot===B){
      B.points=data.points;worker.terminate();B.worker=null;
      notice("");setTransform(readTransform());
      $("guide").textContent="Vyber dvě dvojice stejných míst nebo uprav polohu ručně.";
    }else{
      if(A.source==="filtered.ply"){worker.terminate();A.worker=null;}
      update();
    }
  };
  worker.postMessage(slot.file?{file:slot.file}:{url:"/api/scans/"+slot.scan.id+"/"+name});
}
function update(){
  if(!A.scan&&!A.file)return;
  if(mode==="overview"){
    const raw=A.file?"file":"scan.ply";
    if(A.source!==raw||!A.worker){
      activePoints=null;A.fitted=false;
      load(A,true,!A.file);
    }else if(A.ready){
      notice("");overview.setSource(A.worker);
    }
    return;
  }
  const comparison=mode==="compare",stored=$("filter").value==="stored";
  const outdoor=$("filter").value==="outdoor"&&!comparison;
  const keys=comparison?sizes:[stored?"stored":outdoor?"outdoor":Number($("filter").value)];
  $("outdoorNote").hidden=!outdoor&&!(stored&&storedKey()==="outdoor");
  $("outdoorNote").textContent=storedKey()==="outdoor"&&A.scan?.files.includes("filtered.ply")
    ?"Outdoor · uložená shoda průjezdů, průměrování po "+outdoorSize(A)+" mm."
    :A.scan?.pass_counts?"Outdoor · shoda průjezdů z původních dat, průměrování po "+outdoorSize(A)+" mm."
    :"Outdoor odhaduje průjezdy z pořadí bodů. Použij původní scan.ply.";
  $("saveRay").hidden=$("saveView").hidden=comparison||mode==="merge";
  $("saveRay").disabled=$("saveView").disabled=true;
  const needStored=A.scan?.files.includes("filtered.ply")&&!A.stored&&
      (stored||keys.includes(storedKey()));
  const missing=keys.filter(k=>!cloudFor(k));
  if(missing.length){
    const raw=outdoor&&!needStored&&!A.file;
    const name=raw?"scan.ply":sourceName(A,!needStored);
    if(name!==A.source){
      activePoints=null;detailView.sync();load(A,!needStored,raw);render();return;
    }
    if(!A.ready)return;
    if(needStored)request(A,0);
    else for(const mm of missing)request(A,mm);
    notice("Připravuji mračno · "+(keys.length-missing.length)+"/"+keys.length);
  }else if(!B.worker||B.points)notice("");
  activePoints=cloudFor(keys[0])||null;
  detailView.sync();
  if(automatic())assembly.checkReference();
  $("saveRay").disabled=$("saveView").disabled=!activePoints?.length||!!exporting;
  if(!A.fitted&&activePoints?.length){
    radius=Cloud.fit(activePoints);A.fitted=true;
    fitView();
  }
  assembly.sync();info();render();
}
function selectA(scan,file){
  detailView.reset();assembly.reset(true);terminate(A);clearB();clearMarks();
  $("atlasY").checked=$("mirrorY").checked=!!scan?.mirror_y;
  $("atlasZ").checked=$("flipZ").checked=!!scan?.flip_z;
  overview.reset();
  A.scan=scan;A.file=file;A.stored=null;A.fitted=false;activePoints=null;orientationOffset=0;
  $("alignWalls").disabled=false;pressed($("alignWalls"),false);
  const stored=!!scan?.files.includes("filtered.ply"),filter=$("filter");
  filter.options[0].disabled=!stored;
  filter.options[0].textContent=stored?"Uložený filtr · "+(storedKey()==="outdoor"?"Outdoor "+outdoorSize(A)+" mm":(scan.filter_voxel_mm||"?")+" mm"):"Bez uloženého filtru";
  filter.value=stored&&mode!=="single"?"stored":"0";
  $("history").value=scan?.id||"";
  if(file)history.replaceState(null,"",location.pathname);
  else history.replaceState(null,"","#"+scan.id+(mode==="overview"?"/overview":""));
  $("status").textContent="";
  info();setView(view||"orbit");update();
}
function tabs(next){
  if(next==="overview"&&assembly.busy)assembly.reset();
  if(next!==mode){if(detailView.cropped)A.fitted=false;detailView.reset();}
  mode=next;clearMarks();cancelMatch();
  const grid=mode==="overview";
  $("workspace").hidden=grid;
  $("atlas").hidden=!grid;
  $("png").disabled=grid;
  if(A.scan)history.replaceState(null,"","#"+A.scan.id+(grid?"/overview":""));
  if(grid){
    $("atlasY").checked=$("mirrorY").checked;
    $("atlasZ").checked=$("flipZ").checked;
    $("atlasMessage").textContent=$("notice").textContent;
    overview.reset();
  }else overview.setSource(null);
  for(const el of document.querySelectorAll("[data-tab]"))pressed(el,el.dataset.tab===mode);
  $("join").hidden=mode!=="merge";
  if(mode==="merge")assembly.sync();
  $("filterLabel").hidden=mode==="compare";
  $("colorLabel").hidden=mode==="density"||mode==="merge";
  $("measure").disabled=grid||mode==="compare"||mode==="density";
  if($("measure").disabled)measuring(false);
  if(mode==="density"){ $("cut").value="all";setView("top"); }

  if(mode==="compare")$("status").textContent="Čtyři filtry ze stejného skenu";
  update();detailView.sync();render();
}
function selectB(scan,file){
  clearB();clearMarks();B.scan=scan;B.file=file;
  $("mirrorYB").checked=!!scan?.mirror_y;
  $("flipB").checked=!!scan?.flip_z;
  if(file)$("secondary").value="";
  if(scan||file)load(B,false);
}
async function archive(preferred,initial=false){
  try{
    const r=await fetch("/api/scans",{headers:apiHeaders});
    if(!r.ok)throw Error();
    scans=await r.json();
    for(const [id,slot] of [["history",A],["secondary",B]]){
      const sel=$(id);
      sel.replaceChildren(new Option(id==="history"?"Historie skenů":"Vyber druhý sken",""));
      for(const s of scans)sel.add(new Option(scanTitle(s),s.id));
      sel.value=slot.scan?.id||"";
    }
    assembly.sync();
    const selected=scans.find(s=>s.id===preferred);
    if(preferred&&!selected&&initial)notice("Tento sken není v historii. Zvol jiný nebo otevři PLY.");
    else if(selected||(!A.scan&&!A.file&&scans.length))selectA(selected||scans[0],null);
    else if(!scans.length&&!A.file)notice("Zatím žádný dokončený sken. Můžeš otevřít PLY z disku.");
  }catch(e){notice("Historie není dostupná. Zkus obnovu nebo otevři PLY z disku.");}
}
function fitView(){
  if(mode==="overview"||!activePoints?.length)return;
  // Robust bounds keep isolated returns from shrinking the workshop to a dot.
  const [u,v,e]=Cloud.basis(yaw,pitch),cut=cuts.indexOf($("cut").value);
  const xs=[],ys=[];
  const sets=automatic()?assembly.layers(activePoints).map(l=>l[0]):mode==="merge"&&registered?[activePoints,registered]:[detailView.selected()];
  for(const p of sets){
    const step=3*Math.max(1,Math.floor(p.length/36000));
    for(let i=0;i<p.length;i+=step){
      const x=p[i],y=p[i+1],z=p[i+2];
      if(!visible(dot(e,x,y,z),cut))continue;
      xs.push(dot(u,x,y,z));ys.push(dot(v,x,y,z));
    }
  }
  if(!xs.length)return;
  xs.sort((a,b)=>a-b);ys.sort((a,b)=>a-b);
  const lo=Math.floor(xs.length*(detailView.cropped ? .0005 : .003)),hi=xs.length-1-lo;
  const w=canvas.clientWidth,h=canvas.clientHeight;
  const k=.89*Math.min(w/Math.max(.05,xs[hi]-xs[lo]),h/Math.max(.05,ys[hi]-ys[lo]));
  zoom=clamp(k*radius/(Math.min(w,h)*.49),.08,40);
  const center=detailView.center||[0,0,0],actual=Math.min(w,h)*.49*zoom/radius;
  panX=(dot(u,...center)-(xs[lo]+xs[hi])/2)*actual/w;
  panY=((ys[lo]+ys[hi])/2-dot(v,...center))*actual/h;
  render();
}
function setView(name){
  view=name;[yaw,pitch]=Cloud.views[name];yaw+=orientationOffset;zoom=1;panX=panY=0;
  syncAngle();fitView();render();
}
function syncAngle(){
  yaw=((yaw%360+540)%360)-180;
  $("deg").textContent=fmt(Math.round(yaw*10)/10)+"°";
  $("yaw").value=yaw;
  for(const el of document.querySelectorAll("[data-view]"))pressed(el,el.dataset.view===view);
}
function clearMarks(){
  marks=[];$("result").textContent="";$("clear").hidden=true;render();
}
function measuring(value){
  measure=value;
  if(measure){detailView.stopCrop();detailView.sync();cancelMatch();$("result").textContent="Vyber bod A";}
  else clearMarks();
  pressed($("measure"),measure);canvas.classList.toggle("pick",measure);
}
function pick(mx,my){
  if(!activePoints)return;
  if(animation){cancelAnimationFrame(animation);paint();}
  const t=tiles.find(t=>mx>=t.x&&mx<t.x+t.w&&my>=t.y&&my<t.y+t.h);
  if(!t)return;
  const [u,v,e]=t.axes;
  let best=Infinity,front=-Infinity,selected;
  for(const [p] of t.layers)for(let i=0;i<p.length;i+=3){
    const x=p[i],y=p[i+1],z=p[i+2];
    const dx=(t.ox+t.k*dot(u,x,y,z)-mx)/dpr;
    if(Math.abs(dx)>12)continue;
    const dy=(t.oy-t.k*dot(v,x,y,z)-my)/dpr;
    const dist=Math.hypot(dx,dy),depth=dot(e,x,y,z);
    if(dist>12||!visible(depth,t.cut))continue;
    const score=Math.max(0,dist-t.size/(2*dpr));
    if(score<best||(score===best&&depth>front)){best=score;front=depth;selected=[x,y,z];}
  }
  if(!selected){$("result").textContent="Vyber místo blíž k bodu";return;}
  if(match){landmark(selected);return;}
  if(marks.length===2)clearMarks();
  marks.push(selected);$("clear").hidden=false;
  $("result").textContent=marks.length===1?"Vyber bod B":
    "A–B ≈ "+fmt(Math.round(Math.hypot(...marks[0].map((x,i)=>x-marks[1][i]))*1000))+" mm";
  render();
}
function params(){
  const val=k=>Number($(k).value)||0;
  return {angle:val("angle"),x:val("tx")/100,y:val("ty")/100,z:val("tz")/100,mirror:$("mirror").checked};
}
function pairKey(){
  const suffix=($("mirrorY").checked?":ya":"")+($("mirrorYB").checked?":yb":"")+($("flipZ").checked?":za":"")+($("flipB").checked?":zb":"");
  return A.scan&&B.scan?"hs13:"+A.scan.id+":"+B.scan.id+suffix:null;
}
function readTransform(){
  try{return pairKey()&&JSON.parse(localStorage.getItem(pairKey()));}catch{return null;}
}
function setTransform(p){
  $("angle").value=p?.angle||0;$("mirror").checked=!!p?.mirror;
  for(const k of ["x","y","z"])$("t"+k).value=Number(((p?.[k]||0)*100).toFixed(4));
  apply();
}
function apply(){
  if(!B.points)return;
  const p=params();registered=Cloud.transform(B.points,p);
  try{if(pairKey())localStorage.setItem(pairKey(),JSON.stringify(p));}catch{}
  clearMarks();cancelMatch();render();
  $("save").disabled=exporting;$("match").disabled=false;
}
function clearB(){
  terminate(B);B.scan=B.file=registered=null;$("mirrorYB").checked=$("flipB").checked=false;
  $("secondary").value="";$("save").disabled=$("match").disabled=true;
  cancelMatch();setTransform(null);render();
}
function cancelMatch(){
  match=null;$("save").disabled=!registered||exporting;$("match").textContent="Spojit podle bodů";
  $("guide").textContent=registered?"Druhý sken je oranžový. Zkontroluj shodu i z boku.":"Vyber druhý sken. Zarovnání vyžaduje dvě společná místa.";
  canvas.classList.toggle("pick",measure);
}
function promptMatch(){
  const msg=["1/4 · První sken, místo A","2/4 · Druhý sken, stejné místo A","3/4 · První sken, místo B","4/4 · Druhý sken, stejné místo B"][match.length];
  $("guide").textContent=msg;$("result").textContent=msg;
  $("save").disabled=true;$("match").textContent="Zrušit párování";canvas.classList.add("pick");render();
}
function landmark(p){
  match.push(p);
  if(match.length<4){promptMatch();return;}
  try{
    const solution=Cloud.register(match,$("mirror").checked);
    const [a,b,c,d]=match;
    const mapped=Cloud.transform([...b,...d],solution);
    const delta=Math.hypot(...a.map((v,i)=>v-mapped[i]));
    setTransform(solution);
    $("guide").textContent="Odchylka na zvolených bodech ≈ "+fmt(Math.round(delta*1000))+" mm. Zkontroluj i další místa.";
  }catch(e){cancelMatch();clearMarks();$("guide").textContent=e.message;}
}
function download(blob,name){
  const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=name;a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
let exporting=false;
function saveMerged(single=false,xray=false){
  if(!activePoints?.length||exporting||(!single&&(!registered||match)))return;
  const button=$(xray?"saveRay":single?"saveView":"save");
  const label=button.textContent;
  const name=single?"HanzScan-"+(detailView.cropped?"vyrez-":"")+(A.scan?.id||"lokalni")+"-"+$("filter").value+($("mirrorY").checked?"-Y":"")+($("flipZ").checked?"-Z":"")+".ply":"HanzScan-spojene.ply";
  const worker=new Worker("/studio/worker.js");
  exporting=true;$("save").disabled=$("saveRay").disabled=$("saveView").disabled=true;button.textContent="Ukládám…";
  function finish(blob){
    worker.terminate();exporting=false;
    button.textContent=label;$("save").disabled=!registered||!!match;
    $("saveRay").disabled=$("saveView").disabled=!activePoints?.length;
    if(blob)download(blob,xray?"HanzScan-rentgen.html":name);
    else notice("Export se nepodařil. Zkus menší mračno.");
  }
  worker.onmessage=({data})=>finish(data.blob);
  worker.onerror=()=>finish(null);
  worker.postMessage({xray,merge:single?[detailView.selected()]:[activePoints,registered]});
}
const touches=new Map();
let drag=null;
function touch(){
  const [a,b]=[...touches.values()];
  if(!a)return null;
  return b?{x:(a.x+b.x)/2,y:(a.y+b.y)/2,d:Math.hypot(a.x-b.x,a.y-b.y)}:{...a,d:0};
}
function begin(){
  const p=touch();
  drag=p?{...p,panX,panY,yaw,pitch,zoom,moved:!!p.d}:null;
}
canvas.onpointerdown=e=>{
  if(detailView.start(e))return;
  canvas.setPointerCapture(e.pointerId);
  touches.set(e.pointerId,{x:e.clientX,y:e.clientY});begin();
};
canvas.onpointermove=e=>{
  if(detailView.move(e))return;
  if(!drag||!touches.has(e.pointerId))return;
  touches.set(e.pointerId,{x:e.clientX,y:e.clientY});
  const p=touch(),dx=p.x-drag.x,dy=p.y-drag.y;
  if(!drag.moved&&Math.hypot(dx,dy)<4)return;
  drag.moved=true;
  if(p.d||e.shiftKey||pan){
    const multi=mode==="compare"?2:1;
    panX=drag.panX+dx*multi/canvas.clientWidth;panY=drag.panY+dy*multi/canvas.clientHeight;
    if(p.d&&drag.d)zoom=clamp(drag.zoom*p.d/drag.d,.08,40);
  }else{
    yaw=drag.yaw-dx*.4;pitch=clamp(drag.pitch+dy*.4,-90,90);view=null;syncAngle();
  }
  render();
};
function release(e){
  if(detailView.move(e,true))return;
  if(!touches.delete(e.pointerId))return;
  if(e.type==="pointerup"&&drag&&!drag.moved&&(measure||match)){
    const rect=canvas.getBoundingClientRect();pick((e.clientX-rect.left)*dpr,(e.clientY-rect.top)*dpr);
  }
  begin();if(drag)drag.moved=true;
}
canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=release;
canvas.addEventListener("wheel",e=>{e.preventDefault();zoom=clamp(zoom*Math.exp(-e.deltaY*.0015),.08,40);render();},{passive:false});
$("pan").onclick=()=>{pan=!pan;pressed($("pan"),pan);};
$("measure").onclick=()=>measuring(!measure);
$("clear").onclick=clearMarks;
$("reset").onclick=fitView;
$("minus").onclick=()=>{zoom=Math.max(.08,zoom/1.3);render();};
$("plus").onclick=()=>{zoom=Math.min(40,zoom*1.3);render();};
$("alignWalls").onclick=()=>{
  if(!activePoints)return;
  const on=$("alignWalls").getAttribute("aria-pressed")!=="true";
  orientationOffset=on?Cloud.wallAngle(activePoints):0;
  pressed($("alignWalls"),on);setView(view||"top");
};
$("yaw").oninput=()=>{view=null;yaw=Number($("yaw").value);syncAngle();render();};
for(const el of document.querySelectorAll("[data-view]"))el.onclick=()=>setView(el.dataset.view);
for(const el of document.querySelectorAll("[data-tab]"))el.onclick=()=>tabs(el.dataset.tab);
$("filter").onchange=()=>{detailView.reset();assembly.reset();clearMarks();cancelMatch();update();if(mode==="single")fitView();};
$("color").onchange=$("size").oninput=render;
$("cut").onchange=()=>{clearMarks();render();};
$("history").onchange=()=>{const s=scans.find(s=>s.id===$("history").value);if(s)selectA(s,null);};
$("secondary").onchange=()=>selectB(scans.find(s=>s.id===$("secondary").value),null);
$("refresh").onclick=()=>archive();
for(const suffix of ["","B"]){
  const input=$("file"+suffix);
  $("open"+suffix).onclick=()=>input.click();
  input.onchange=()=>{if(input.files[0])(suffix?selectB:selectA)(null,input.files[0]);input.value="";};
}
for(const k of ["angle","tx","ty","tz","mirror"])$(k).oninput=apply;
$("undo").onclick=()=>setTransform(null);
$("match").onclick=()=>{
  if(match){cancelMatch();clearMarks();return;}
  if(!B.points||!activePoints)return;
  measuring(false);match=[];promptMatch();
};
$("save").onclick=()=>saveMerged();
$("saveView").onclick=()=>saveMerged(true);
$("saveRay").onclick=()=>saveMerged(true,true);
function toggleAxis(slot,axis){
  rangeSource=null;
  if(slot===A){detailView.flip(axis);assembly.reset();}
  const clouds=slot===A?new Set([A.stored,...A.cache.values()]):new Set([B.points]);
  for(const p of clouds)if(p){
    Cloud.flipAxis(p,axis);
    const attr=gl?.geometries.get(p)?.attributes.position;
    if(attr)attr.needsUpdate=true;
  }
  clearMarks();cancelMatch();
  if(B.points)setTransform(readTransform());
  detailView.sync();fitView();render();
}
for(const [axis,first,second,atlas] of [[1,"mirrorY","mirrorYB","atlasY"],[2,"flipZ","flipB","atlasZ"]]){
  $(first).onchange=()=>toggleAxis(A,axis);
  $(atlas).onchange=()=>{
    $(first).checked=$(atlas).checked;
    toggleAxis(A,axis);overview.invalidate();
  };
  $(second).onchange=()=>toggleAxis(B,axis);
}
$("png").onclick=()=>{
  if(mode==="overview")return overview.exportPNG(A.scan?.id||"PLY");
  if(animation){cancelAnimationFrame(animation);paint();}
  const out=document.createElement("canvas");out.width=canvas.width;out.height=canvas.height;
  const c=out.getContext("2d");c.fillStyle="#07121d";c.fillRect(0,0,out.width,out.height);
  if(!gpu.hidden)c.drawImage(gpu,0,0);
  c.drawImage(canvas,0,0);
  out.toBlob(b=>{if(b)download(b,"HanzScan-"+(A.scan?.id||"PLY")+"-"+mode+".png");});
};
const session=Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,"0")).join("");
let seq=0;
$("stop").onclick=async()=>{
  $("state").textContent="Zastavuji…";
  try{
    const r=await fetch("/api/stop",{method:"POST",headers:{...apiHeaders,"Content-Type":"application/json"},body:JSON.stringify({session,seq:++seq})});
    if(!r.ok)throw Error();
    const status=await r.json();
    if(status.state==="error"||status.gpio?.ok===false)throw Error();
    $("state").textContent="STOP odeslán";
  }catch{alert("STOP se nepodařilo potvrdit. Použij vypínač VMOT.");}
};
async function monitor(){
  try{
    const r=await fetch("/api/status",{signal:AbortSignal.timeout(4000)});
    if(!r.ok)throw Error();
    const s=await r.json();
    $("state").textContent=({running:"V pohybu",saving:"Ukládám",error:"Chyba",stopping:"Zastavuji",stopped:"Zastaveno",complete:"Hotovo"})[s.state]||"Připraveno";
    if(s.scan&&["running","saving"].includes(s.state))liveId=s.scan;
    if(["complete","stopped","error"].includes(s.state)&&s.export&&s.scan&&liveId===s.scan){
      liveId=null;await archive(!A.scan&&!A.file?s.scan:undefined);
    }
  }catch{$("state").textContent="Bez spojení";}
  finally{setTimeout(monitor,1800);}
}
new ResizeObserver(render).observe(canvas);
const [initial,orientation]=location.hash.slice(1).split("/");
clearB();tabs(orientation==="overview"?"overview":orientation==="density"?"density":"single");
if(Object.hasOwn(Cloud.views,orientation))setView(orientation);
archive(initial,true);monitor();
