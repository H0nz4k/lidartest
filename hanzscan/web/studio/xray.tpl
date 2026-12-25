<!doctype html><html lang="cs"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rentgen mračna · HanzScan</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#eaf4fb;background:#07101b;font:14px system-ui,sans-serif;--mint:#71f1d0;--faint:#a5bed0;--line:#24374a}main{display:flex;flex-direction:column;height:100dvh;min-height:570px;max-width:1800px;margin:auto}header,footer,.row,.keys{display:flex;align-items:center;gap:12px}header{justify-content:space-between;padding:18px 26px;border-bottom:1px solid var(--line);background:#091320}h1{font-size:clamp(18px,2.1vw,25px);letter-spacing:-.7px;margin:4px 0 0}.eyebrow{display:flex;align-items:center;gap:9px;color:var(--mint);letter-spacing:1.9px;font:600 11px monospace}small{color:var(--faint);font-size:12px}.row{flex-wrap:wrap;gap:8px}.group{display:flex;padding:3px;background:#0b1725;border:1px solid var(--line);border-radius:11px;gap:2px}button{background:transparent;color:#bfd0de;border:none;cursor:pointer;font:600 13px system-ui;padding:10px 14px;border-radius:8px;white-space:nowrap}button:hover{color:white;background:#193047}button[aria-pressed=true]{background:#203c4a;color:var(--mint)}button:focus-visible,input:focus-visible{outline:2px solid #fff}#stage{min-height:225px;position:relative;flex:1;background:radial-gradient(ellipse at 48% 60%,#0f2233 0%,#070f1c 63%,#050c16);overflow:hidden}canvas{position:absolute;width:100%;height:100%;inset:0;touch-action:none;cursor:grab}canvas:active{cursor:grabbing}.meta,.legend,.help,#scale{position:absolute;pointer-events:none;z-index:2;display:flex;gap:12px;align-items:center;line-height:1.6;text-shadow:0 1px 5px #000}.meta{left:24px;top:17px}.legend{top:17px;right:24px}.help{bottom:15px;right:24px}#scale{bottom:15px;left:24px;font:12px monospace}#bar{height:6px;border:1px solid #aec5da;border-top:0}.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:5px}.gradient{height:6px;border-radius:5px;width:104px;display:inline-block;background:linear-gradient(90deg,#5867ee,#37cbed,#64f1bc,#ffe987)}#tools{display:flex;justify-content:center;align-items:center;gap:10px;flex-wrap:wrap;margin:0 auto 10px;padding:0 8px}#tools button{padding:8px 13px}#play{background:var(--mint);color:#082922;min-width:106px;min-height:43px}#play:hover{background:#a6f9e3}#pos{font:600 19px monospace;color:#ffe58a;width:105px;text-align:right}.slider{flex:1;min-width:60px;width:100%;accent-color:#ffe58a;cursor:pointer;margin:0;height:32px}.panel{padding:14px 26px 15px;border-top:1px solid var(--line);background:#0b1724}footer{justify-content:space-between;gap:15px}.under{margin-top:9px;justify-content:space-between;display:flex;gap:8px;align-items:center}#msg{position:absolute;inset:30% 10%;text-align:center;pointer-events:none;color:#bcd3ec}#msg:empty{display:none}
@media(max-width:740px){main{min-height:615px}header{padding:10px 13px;flex-wrap:wrap;gap:9px}header .row{width:100%;justify-content:space-between}button,#tools button{font-size:12px;padding:9px 10px}.panel{padding:10px 14px 13px}footer{flex-wrap:wrap;gap:7px}footer .group{width:100%}footer .group button{flex:1}#play{min-width:84px}#pos{width:85px;font-size:16px}.help{display:none}.meta,.legend{font-size:11px;top:8px}.meta{left:12px}.legend{right:12px;gap:5px}#scale{left:12px;bottom:8px}.gradient{width:55px}.under{display:block}.under small{display:block;font-size:11px}.eyebrow{font-size:10px}#tools{gap:4px}#tools button{padding:8px}.group{padding:2px}}
</style>
<main><header><div><div class="eyebrow"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" width="17" height="17"><circle cx="10" cy="10" r="9"/><circle cx="10" cy="10" r="5"/><path d="M10 10L18 2" stroke-width="2"/></svg> HANZSCAN &nbsp; / &nbsp; RENTGEN</div><h1>Rentgen mračna</h1></div>
<div class="row"><div class="group" id="color"><button>Výška</button><button>Stanoviště</button></div><div class="group"><button id="reset">Obnovit pohled</button></div></div></header>
<div id="stage"><canvas id="grid"></canvas><canvas id="view" aria-label="Prostorová vizualizace dvou skenů"></canvas>
<small class="meta">Řez ve výšce Z</small><small class="legend" id="key"></small><small class="help">Táhni pro otočení · kolečko přiblíží · Shift + tah posune</small><div id="scale"><div id="bar"></div><span id="units"></span></div><div id="msg">Načítám body…</div></div>
<div id="tools"><div class="group" id="cam"><button>Z boku</button><button>Shora</button><button>Šikmo</button></div><div class="group"><button aria-label="Oddálit" id="minus">−</button><button aria-label="Přiblížit" id="plus">+</button></div><div class="group"><button id="spin" aria-pressed="false">↻ Oběh</button></div></div>
<div class="panel"><footer><div class="group" id="mode"><button>Rentgen</button><button>Odkrývání</button><button>Řez 20 cm</button></div><button id="play">▷ Přehrát</button>
<input class="slider" type="range" step=".01" id="height" aria-label="Výška řezu v metrech"><output for="height" id="pos"></output></footer>
<div class="under"><small id="hint"></small><small><span id="number"></span> z <span id="total"></span> bodů · interaktivní náhled</small></div></div></main>
<script type="application/octet-stream" id="raw">@@DATA@@</script>
<script>
const $=id=>document.getElementById(id),grid=$('grid'),v=$('view'),ctx=grid.getContext('2d'),gl=v.getContext('webgl',{alpha:true,antialias:false,premultipliedAlpha:true});
const {lo,hi,total,layers}=@@INFO@@;
const colors=[[86,222,204],[255,178,95],[176,153,255],[250,130,181],[138,196,255],[212,237,110]];
const raw=$('raw').textContent.trim();
const bytes=Uint8Array.fromBase64?Uint8Array.fromBase64(raw):Uint8Array.from(atob(raw),c=>c.charCodeAt(0));
const data=new DataView(bytes.buffer),count=bytes.length/7,pts=new Float32Array(count*4);
$('raw').remove();
const span=hi.map((n,i)=>n-lo[i]),cx=(hi[0]+lo[0])/2,cy=(hi[1]+lo[1])/2;
const start=Math.floor(lo[2]*100)/100-.01,end=Math.ceil(hi[2]*100)/100+.01;
const middle=(start+end)/2,range=end-start;
const extent=Math.max(.5,Math.hypot(span[0],span[1]));
$('height').min=start;$('height').max=end;
$('total').textContent=total.toLocaleString("cs-CZ");
if(layers===1)$('color').style.display="none";
for(let i=0;i<count;i++){
 for(let j=0;j<3;j++)pts[i*4+j]=lo[j]+data.getUint16(i*7+2*j,true)*span[j]/65535;
 pts[i*4+3]=data.getUint8(i*7+6);
}
let W,H,D,scale,dx=0,dy=0,zoom=1,az,el,style=0,mode=0,run=false,spin=false,h=middle,viewChoice=0;
const clamp=(a,b,c)=>Math.min(c,Math.max(a,b)),rad=Math.PI/180;
let prog,loc={},fallback;
if(gl){
 prog=gl.createProgram();
 function shader(k,code){const s=gl.createShader(k);gl.shaderSource(s,code);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));gl.attachShader(prog,s)}
 shader(gl.VERTEX_SHADER,`
 attribute vec4 pt;
 uniform vec4 xrow,yrow;
 uniform float level,mode,style,size,energy;
 uniform vec2 zRange;
 uniform vec3 palette[6];
 varying vec4 tint;
 void main(){
  vec4 p=vec4(pt.xyz,1.);
  gl_Position=vec4(dot(p,xrow),dot(p,yrow),0.,1.);
  float z=pt.z-level,nearby=1.-smoothstep(.012,.095,abs(z));
  float visible=mode<.5?1.:(mode<1.5?1.-step(.001,z):1.-step(.1001,abs(z)));
  if(visible==0.)gl_Position.x=3.;
  float t=clamp((pt.z-zRange.x)/zRange.y,0.,1.);
  vec3 c=mix(vec3(.18,.18,.89),vec3(.04,.62,.98),smoothstep(.0,.32,t));
  c=mix(c,vec3(.13,.96,.66),smoothstep(.32,.68,t));
  c=mix(c,vec3(1.,.79,.27),smoothstep(.68,1.,t));
  if(style>.5)c=palette[int(pt.w)]/255.;
  if(mode<1.5)c=mix(c,vec3(1.,.76,.18),nearby);
  gl_PointSize=size*(1.+.4*nearby);
  tint=vec4(c,min(.95,((mode>1.5?.6:.19)+nearby*.42)*energy));
 }`);
 shader(gl.FRAGMENT_SHADER,`precision mediump float;varying vec4 tint;void main(){float d=length(gl_PointCoord-.5);float a=tint.a*(1.-smoothstep(.12,.51,d));gl_FragColor=vec4(tint.rgb*a,a);}`);
 gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
 gl.useProgram(prog);let buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,pts,gl.STATIC_DRAW);
 const at=gl.getAttribLocation(prog,'pt');gl.enableVertexAttribArray(at);gl.vertexAttribPointer(at,4,gl.FLOAT,false,0,0);
 for(let k of ['xrow','yrow','level','mode','style','size','energy'])loc[k]=gl.getUniformLocation(prog,k);
 gl.uniform2f(gl.getUniformLocation(prog,"zRange"),start,range);
 gl.uniform3fv(gl.getUniformLocation(prog,"palette[0]"),colors.flat());
 gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_COLOR);
}else fallback=v.getContext('2d');
const group=(id,i)=>Array.from($(id).children).forEach((b,j)=>b.setAttribute('aria-pressed',j===i));
function update(){
 group('mode',mode);group('color',style);group('cam',viewChoice);
 $('key').innerHTML=style?colors.slice(0,layers).map((rgb,i)=>'<span><i class="dot" style="background:rgb('+rgb+')"></i>'+(i+1)+'</span>').join(''):'Dole <i class="gradient"></i> Nahoře';
 $('hint').textContent=['Zlatá vrstva ukazuje zvolenou výšku. Výška odpovídá ose Z mračna.','Zůstávají body pod rovinou. Výška odpovídá ose Z mračna.','Vodorovná vrstva ±10 cm. Zkus pohled shora.'][mode];
 $('play').textContent=run?'Ⅱ Pauza':'▷ Přehrát';$('spin').setAttribute('aria-pressed',spin);
}
let pending=false;
function request(){if(!pending){pending=true;requestAnimationFrame(()=>{pending=false;draw()})}}
function draw(){
 const ca=Math.cos(az),sa=Math.sin(az),ce=Math.cos(el),se=Math.sin(el);
 const depth=Math.max(.5,range*Math.abs(ce)+extent*Math.abs(se));
 scale=Math.min(W/extent,H/depth)*.94*zoom;
 const row=[ca,sa,0,-ca*cx-sa*cy+dx/scale];
 const up=[-sa*se,ca*se,ce,(sa*cx-ca*cy)*se-middle*ce-dy/scale];
 function xy(x,y,z){return [W/2+(x*row[0]+y*row[1]+row[3])*scale,H/2-(x*up[0]+y*up[1]+z*ce+up[3])*scale]}
 ctx.setTransform(D,0,0,D,0,0);ctx.clearRect(0,0,W,H);
 const line=(x,y,u,w)=>{ctx.beginPath();ctx.moveTo(...xy(x,y,h));ctx.lineTo(...xy(u,w,h));ctx.stroke()};
 const radius=extent*.4;
 ctx.strokeStyle='rgba(255,215,132,.16)';ctx.lineWidth=.85;
 for(let i=-5;i<=5;i++){
  const r=i*radius/5;
  line(cx+r,cy-radius,cx+r,cy+radius);line(cx-radius,cy+r,cx+radius,cy+r);
 }
 const step=10**Math.floor(Math.log10(100/scale));
 $('bar').style.width=(step*scale)+'px';$('units').textContent=step.toLocaleString('cs-CZ',{maximumSignificantDigits:2})+' m';
 $('pos').textContent=(h>0?'+':'')+h.toFixed(2).replace('.',',')+' m';$('height').value=h;
 const moving=spin||run||touch.size>0;
 const n=moving?Math.min(count,gl?155000:90000):count;
 $('number').textContent=n.toLocaleString('cs-CZ');
 const size=clamp((W<650?1.02:1.19)+zoom*.4,1.2,4)*D*(moving?1.32:1);
 if(gl){
  gl.viewport(0,0,v.width,v.height);gl.clear(gl.COLOR_BUFFER_BIT);
  gl.uniform4fv(loc.xrow,row.map(n=>2*n*scale/W));gl.uniform4fv(loc.yrow,up.map(n=>2*n*scale/H));
  gl.uniform1f(loc.size,size);gl.uniform1f(loc.style,style);gl.uniform1f(loc.mode,mode);gl.uniform1f(loc.level,h);
  gl.uniform1f(loc.energy,(moving?2.16:1)*(W<650?.71:1));gl.drawArrays(gl.POINTS,0,n)
 }else{
  fallback.clearRect(0,0,v.width,v.height);
  const a=fallback.createImageData(v.width,v.height),pixels=a.data;
  for(let i=0;i<n*4;i+=4){
   let z=pts[i+2];if(mode===1&&z>h||mode===2&&Math.abs(z-h)>.1)continue;
   let [r,s]=xy(pts[i],pts[i+1],z),x=Math.floor(D*r),y=Math.floor(D*s);
   if(x<0||x>=v.width||y<0||y>=v.height)continue;
   const k=4*(x+y*v.width),t=clamp((z-start)/range,0,1);
   const c=mode!==2&&Math.abs(z-h)<.09?[255,210,75]:style?colors[pts[i+3]]:[65+t*t*190,103+150*Math.sin(t*2.15),255-180*t*t];
   pixels[k]=c[0];pixels[k+1]=c[1];pixels[k+2]=c[2];pixels[k+3]+=130;
  }
  fallback.putImageData(a,0,0)
 }
}
function resize(){W=v.clientWidth;H=v.clientHeight;D=Math.min(2,devicePixelRatio||1);for(const c of [grid,v]){c.width=Math.round(W*D);c.height=Math.round(H*D)}request()}
function cam(i){viewChoice=i;az=[90,0,48][i]*rad;el=[8,90,29][i]*rad;dx=dy=0;zoom=1;spin=false;update();request()}
for(const [id,fn] of Object.entries({cam,color:i=>style=i,mode:i=>mode=i}))Array.from($(id).children).forEach((b,i)=>b.onclick=()=>{fn(i);update();request()});
$('reset').onclick=()=>{mode=style=0;run=false;h=middle;cam(0)};
$('height').oninput=e=>{h=+e.target.value;run=false;update();request()};
function mag(a){zoom=clamp(zoom*a,.3,13);request()}
$('plus').onclick=()=>mag(1.3);$('minus').onclick=()=>mag(1/1.3);
v.onwheel=e=>{e.preventDefault();mag(Math.exp(-e.deltaY*.0012))};
const touch=new Map();
v.onpointerdown=e=>{v.setPointerCapture(e.pointerId);touch.set(e.pointerId,[e.clientX,e.clientY]);spin=false;update()};
v.onlostpointercapture=v.onpointercancel=v.onpointerup=e=>{touch.delete(e.pointerId);request()};
v.onpointermove=e=>{
 const p=touch.get(e.pointerId);if(!p)return;
 let x=e.clientX-p[0],y=e.clientY-p[1];
 if(touch.size>1){let q=Array.from(touch.values()).find(a=>a!==p);mag(Math.hypot(e.clientX-q[0],e.clientY-q[1])/Math.max(1,Math.hypot(p[0]-q[0],p[1]-q[1])));dx+=x/2;dy+=y/2}
 else if(e.shiftKey){dx+=x;dy+=y}
 else{az-=x*.007;el=clamp(el+y*.007,-1.57,Math.PI/2);viewChoice=-1;group('cam',-1)}
 touch.set(e.pointerId,[e.clientX,e.clientY]);request()
};
let last,anim=false;
function tick(t){
 if(!run&&!spin){anim=false;return}
 const dt=Math.min(.12,(t-last)/1000);last=t;
 if(spin)az+=dt*.15;
 if(run){h+=dt*range/18;if(h>=end){run=false;h=end;if(mode===2){mode=0;h=middle}update()}}
 draw();requestAnimationFrame(tick)
}
function animate(){update();request();if(!anim){last=performance.now();anim=true;requestAnimationFrame(tick)}}
$('play').onclick=()=>{if(!run&&(h>=end||h===middle))h=start;run=!run;animate()};
$('spin').onclick=()=>{spin=!spin;viewChoice=-1;animate()};
$('msg').textContent='';window.onresize=resize;cam(0);resize();
</script></html>
