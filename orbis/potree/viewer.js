import * as T from 'three';
import {OrbitControls} from './orbit.js';
import {Potree,PointColorType,PointSizeType,PointShape} from './potree.js';
const $=id=>document.getElementById(id);
const msg=$('msg'), fmt=n=>n.toLocaleString('cs-CZ');
clearTimeout(window.bootWait);
const arrived=new Map(),mb=b=>(b/1e6).toLocaleString('cs-CZ',{maximumFractionDigits:1});
let total=0,bytes=0,active=0,shown=false,failed=false,changed=performance.now(),stage='Načítám údaje o mapě…';
function error(e){
 if(failed)return;
 failed=true;console.error(e);msg.hidden=false;msg.classList.add('failed');
 $('phase').textContent='Načítání se nezdařilo';
 $('detail').textContent=shown?'Část mapy chybí. Zkus načíst mapu znovu.':'Ověř připojení, přihlášení a podporu WebGL.';
 $('meter').hidden=true;$('retry').hidden=false;$('percent').textContent='';
}
function progress(){
 if(failed||msg.hidden)return;
 const idle=Math.floor((performance.now()-changed)/1000);
 $('phase').textContent=idle>=12?'Čekám na data · '+idle+' s':stage;
 $('retry').hidden=idle<12;
 if(total){
  const pct=Math.min(100,Math.floor(100*bytes/total));
  $('percent').textContent=pct+' %';
  $('meter').setAttribute('aria-valuenow',pct);
  $('bar').style.setProperty('--progress',pct+'%');
  $('detail').textContent=mb(bytes)+' / '+mb(total)+' MB celé mapy';
 }
}
setInterval(progress,250);progress();
function updateStage(text){
 if(failed)return;
 stage=text;changed=performance.now();msg.hidden=false;
}
async function tracked(url,options){
 const pointFile=/[.]bin$/.test(url);
 if(pointFile){active++;updateStage(shown?'Dočítám detail…':'Stahuji první body…')}
 try{
  const r=await fetch(url,{...options,redirect:'error'});
  if(!r.ok||r.headers.get('content-type')?.includes('html'))throw Error(url);
  if(!pointFile)return r;
  const reader=r.body.getReader();
  let count=0;
  return new Response(new ReadableStream({
   async pull(controller){
    try{
     const {value,done}=await reader.read();
     if(done){
      active--;controller.close();
      if(!active)updateStage('Vykresluji body…');
      return;
     }
     count+=value.byteLength;
     const prior=arrived.get(url)||0;
     if(count>prior){bytes+=count-prior;arrived.set(url,count)}
     changed=performance.now();controller.enqueue(value);
    }catch(e){active--;controller.error(e);error(e)}
   },
   cancel(reason){active--;return reader.cancel(reason)}
  }),{headers:r.headers});
 }catch(e){if(pointFile){active--;error(e)}throw e}
}
async function start(){
 const canvas=document.querySelector('canvas'),renderer=new T.WebGLRenderer({canvas,antialias:false});
 renderer.setClearColor(0x06121d);
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(54,1,.015,500);
 camera.up.set(0,0,1);
 const controls=new OrbitControls(camera,canvas);
 controls.minDistance=.12;controls.maxDistance=160;
 const potree=new Potree();
 const get=tracked;
 const meta=await (await get('./cloud.js',{cache:'no-store'})).json();
 // ORBIS 1.7 nodes use 12 bytes for XYZ and 4 for packed color.
 total=meta.points*16;
 updateStage('Načítám strukturu mapy…');progress();
 const cloud=await potree.loadPointCloud('cloud.js',{getUrl:async p=>'./'+p,fetch:get});
 scene.add(cloud);
 const m=cloud.material;
 m.pointSizeType=PointSizeType.FIXED;m.shape=PointShape.CIRCLE;
 m.gradient=['#091940','#064d85','#0fafa3','#d8a43c','#ed5032'].map((c,i)=>[i/4,new T.Color(c)]);
 m.elevationRange=meta.height;
 $('stations').textContent=meta.stations+' stanovišť';
 const b=meta.tightBoundingBox,box=new T.Box3(new T.Vector3(b.lx,b.ly,b.lz),new T.Vector3(b.ux,b.uy,b.uz));
 function resize(){
  camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
  renderer.setSize(innerWidth,innerHeight,false);
 }
 resize();addEventListener('resize',resize);
 function view(id,dir){
  box.getCenter(controls.target);
  const angle=Math.min(1,camera.aspect)*camera.fov*Math.PI/360;
  camera.position.copy(controls.target).addScaledVector(new T.Vector3(...dir).normalize(),
    box.getSize(new T.Vector3()).length()*.43/Math.sin(angle));
  controls.update();
  for(const key of ['fit','topview','side'])$(key).setAttribute('aria-pressed',String(key===id));
 }
 $('fit').onclick=()=>view('fit',[.52,-1,.88]);
 $('topview').onclick=()=>view('topview',[0,-.00001,1]);
 $('side').onclick=()=>view('side',[0,-1,0]);
 $('fit').click();
 $('fs').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
 $('budget').selectedIndex=innerWidth<720?0:2;
 const storage='orbis-camera:'+location.pathname;
 try{
  const saved=JSON.parse(sessionStorage.getItem(storage));
  sessionStorage.removeItem(storage);
  if(saved && Date.now()-saved.at<90000){
   camera.position.fromArray(saved.position);controls.target.fromArray(saved.target);controls.update();
   for(const k of ['budget','color','size'])$(k).value=saved[k];
   for(const k of ['fit','topview','side'])$(k).setAttribute('aria-pressed',String(k===saved.view));
  }
 }catch{}
 let checking=false;
 async function check(){
  if(document.hidden||checking)return;
  checking=true;
  try{
   const s=await (await get('../status.json',{cache:'no-store',signal:AbortSignal.timeout(9000)})).json();
   const title=({garden:'Zahrada',dum:'Dům',les:'Les',dilna:'Dílna'})[s.project]||'Projekt '+(s.project||'').slice(1).toUpperCase();
   $('project').textContent=title;document.title=title+' · ORBIS';
   if(!s.key){location.replace('/lidar');return}
   $('update').textContent=s.build==='error'?'Přepočet selhal':s.build==='building'?'Přepočítávám…':
    Date.now()/1000-s.checked>95?'Stav zastaralý':s.review+' ke kontrole';
   if(/^[a-f0-9]{20}$/.test(s.key)&&s.key!==location.pathname.split('/').at(-2)){
    const next=new URL('../'+s.key+'/index.html',location.href);
    try{sessionStorage.setItem('orbis-camera:'+next.pathname,JSON.stringify({
     at:Date.now(),position:camera.position.toArray(),target:controls.target.toArray(),
     view:document.querySelector('button[aria-pressed=true]')?.id,
     budget:$('budget').value,color:$('color').value,size:$('size').value
    }))}catch{}
    location.replace(next);
   }
  }catch{$('update').textContent='Stav nedostupný'}
  finally{checking=false}
 }
 setInterval(check,15000);document.addEventListener('visibilitychange',check);check();
 function style(){
  potree.pointBudget=Number($('budget').value)||meta.points;
  cloud.minNodePixelSize=$('budget').value==='0'?0:20;
  m.pointColorType=$('color').selectedIndex?PointColorType.RGB:PointColorType.HEIGHT;
  m.size=Number($('size').value);
 }
 for(const key of ['size','budget','color'])$(key).oninput=style;
 style();
 let last=-1,dirty=true,force=true;
 for(const source of [controls,document,window])source.addEventListener(source===controls?'change':source===window?'resize':'input',()=>{force=true;dirty=true});
 function loop(){
  requestAnimationFrame(loop);
  if(!dirty)return;
  camera.updateMatrixWorld();cloud.updateMatrixWorld();
  const status=potree.updatePointClouds([cloud],camera,renderer);
  const loading=status.exceededMaxLoadsToGPU||!!status.nodeLoadPromises.length||!!cloud.pcoGeometry.numNodesLoading;
  const loaded=cloud.visibleNodes.reduce((sum,node)=>sum+node.geometryNode.numPoints,0);
  if(!force&&loading&&(last>0&&loaded>last&&loaded-last<2000000))return;
  force=false;
  renderer.render(scene,camera);
  const n=renderer.info.render.points;
  if(n!==last){
   $('counts').textContent=fmt(n)+' / '+fmt(meta.points)+' bodů';
   if(n&&!shown){
    shown=true;msg.classList.add('mini');updateStage('Dočítám detail…');progress();
   }
   last=n;
  }
  dirty=loading;
  if(shown&&!loading&&!active&&!failed){progress();msg.hidden=true;}
  if(status.nodeLoadFailed){error('node');dirty=false}
 }
 loop();
}
start().catch(error);
