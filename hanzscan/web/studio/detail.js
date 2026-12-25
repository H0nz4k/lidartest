"use strict";
// The Studio bundle exports Three.Points only. Draw the indexed surface in the
// same WebGL2 context and depth buffer, restoring Three's state afterwards.
function surfaceRenderer(renderer,mesh){
  const g=renderer.getContext(),program=g.createProgram();
  const vao=g.createVertexArray(),vertices=g.createBuffer(),elements=g.createBuffer();
  const dispose=()=>{
    g.deleteBuffer(vertices);g.deleteBuffer(elements);g.deleteVertexArray(vao);g.deleteProgram(program);
  };
  function shader(type,src){
    const sh=g.createShader(type);
    g.shaderSource(sh,"#version 300 es\n"+src);g.compileShader(sh);
    g.attachShader(program,sh);g.deleteShader(sh);
  }
  shader(g.VERTEX_SHADER,`
    layout(location=0) in vec3 position;
    uniform vec3 right,up,eye;
    uniform vec2 scale,offset;
    out vec3 projected;
    out vec3 coord;
    void main(){
      coord=position;
      projected=vec3(dot(position,right),dot(position,up),dot(position,eye));
      gl_Position=vec4(projected.xy*scale+offset,-projected.z/1000.,1.);
    }`);
  shader(g.FRAGMENT_SHADER,`
    precision highp float;
    in vec3 projected;
    in vec3 coord;
    uniform int cut,colorBy;
    uniform float span;
    uniform bool mixed,outdoor;
    uniform vec2 heightScale;
    out vec4 result;
    void main(){
      vec3 normal=cross(dFdx(projected),dFdy(projected));
      float z=projected.z;
      if((cut==1&&z<0.)||(cut==2&&z>0.)||(cut==3&&abs(z)>.2))discard;
      if(mixed){result=vec4(.55,.88,.94,.46);return;}
      float t=colorBy==0?(coord.z-heightScale.x)/heightScale.y:
        colorBy==1?length(coord)/(outdoor?9.:4.):.5+.5*z/span;
      float u=clamp(t,0.,1.)*4.;
      vec3 a=vec3(70.,121.,207.),b=vec3(40.,181.,229.),c=vec3(88.,224.,186.),d=vec3(255.,219.,141.),e=vec3(255.,132.,95.);
      vec3 rgb=u<1.?mix(a,b,u):u<2.?mix(b,c,u-1.):u<3.?mix(c,d,u-2.):mix(d,e,u-3.);
      float light=.42+.58*abs(dot(normalize(normal),normalize(vec3(-.3,.55,1.))));
      result=vec4(rgb*light/255.,1.);
    }`);
  g.linkProgram(program);
  if(!g.getProgramParameter(program,g.LINK_STATUS)){dispose();throw Error("Povrch se nepodařilo vykreslit.");}
  // Each pair of triangles describes one quad. Keep only the four outer edges.
  const f=mesh.indices,lines=new Uint32Array(f.length/6*8);
  for(let i=0,j=0;i<f.length;i+=6){
    lines[j++]=f[i];lines[j++]=f[i+1];lines[j++]=f[i+1];lines[j++]=f[i+2];
    lines[j++]=f[i+2];lines[j++]=f[i+5];lines[j++]=f[i+5];lines[j++]=f[i];
  }
  g.bindVertexArray(vao);
  g.bindBuffer(g.ARRAY_BUFFER,vertices);g.bufferData(g.ARRAY_BUFFER,mesh.xyz,g.STATIC_DRAW);
  g.enableVertexAttribArray(0);g.vertexAttribPointer(0,3,g.FLOAT,false,0,0);
  g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,elements);
  g.bufferData(g.ELEMENT_ARRAY_BUFFER,f.byteLength+lines.byteLength,g.STATIC_DRAW);
  g.bufferSubData(g.ELEMENT_ARRAY_BUFFER,0,f);g.bufferSubData(g.ELEMENT_ARRAY_BUFFER,f.byteLength,lines);
  g.bindVertexArray(null);renderer.resetState();
  const loc=n=>g.getUniformLocation(program,n);
  function draw(t,mixed){
    renderer.resetState();
    g.useProgram(program);g.bindVertexArray(vao);
    g.viewport(0,0,t.w,t.h);g.enable(g.DEPTH_TEST);g.disable(g.CULL_FACE);
    g.uniform3fv(loc("right"),t.axes[0]);g.uniform3fv(loc("up"),t.axes[1]);g.uniform3fv(loc("eye"),t.axes[2]);
    g.uniform2f(loc("scale"),2*t.k/t.w,2*t.k/t.h);
    g.uniform2f(loc("offset"),2*t.ox/t.w-1,1-2*t.oy/t.h);
    g.uniform1f(loc("span"),radius);g.uniform1i(loc("cut"),t.cut);
    g.uniform1i(loc("colorBy"),colorIndex());g.uniform2fv(loc("heightScale"),heightScale());
    g.uniform1i(loc("outdoor"),outside());g.uniform1i(loc("mixed"),mixed);
    if(mixed){
      g.enable(g.BLEND);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);
      g.drawElements(g.LINES,lines.length,g.UNSIGNED_INT,f.byteLength);
    }else g.drawElements(g.TRIANGLES,f.length,g.UNSIGNED_INT,0);
    g.bindVertexArray(null);renderer.resetState();
  }
  return {dispose,draw,step:mesh.step,count:f.length/3};
}

function createDetail(){
  const buttons=Array.from(document.querySelectorAll("[data-style]"));
  let style="full",source=null,region=null,center=null,preview=null;
  let job=null,mesh=null,error="",selecting=false,box=null;
  const wantsMesh=()=>style==="surface"||style==="mixed";
  function releaseMesh(){
    job?.terminate();job=null;
    mesh?.dispose();mesh=null;error="";
  }
  function stopCrop(){
    selecting=false;box=null;$("cropBox").hidden=true;
    pressed($("crop"),false);canvas.classList.remove("crop");
  }
  function clear(){
    releaseMesh();stopCrop();
    source=region=center=preview=null;
  }
  function flip(axis){
    releaseMesh();stopCrop();preview=null;
    if(region){
      Cloud.flipAxis(region,axis);center[axis]*=-1;
      const attr=gl?.geometries.get(region)?.attributes.position;
      if(attr)attr.needsUpdate=true;
    }
  }
  function reset(){
    clear();style="full";
  }
  function fail(text){
    releaseMesh();style="full";error=text;sync();render();
  }
  function build(points){
    let worker;
    try{worker=job=new Worker("/studio/surface.js");}
    catch(e){fail("Prohlížeč nemůže spustit výpočet povrchu.");return;}
    worker.onerror=()=>{if(worker===job)fail("Povrch se nepodařilo vytvořit. Zkus menší výřez.");};
    worker.onmessage=({data})=>{
      if(worker!==job)return;
      worker.terminate();job=null;
      if(data.error){fail(data.error);return;}
      try{mesh=surfaceRenderer(gl.renderer,data);}
      catch(e){fail(e.message);return;}
      sync();render();
    };
    try{worker.postMessage({points,step:Number($("meshStep").value)});}
    catch(e){fail("Nedostatek paměti. Zkus menší výřez.");}
  }
  function selected(){
    return mode==="single"&&region?region:activePoints;
  }
  function displayed(){
    const p=selected();
    if(mode!=="single"||style!=="preview"||!p)return p;
    if(!preview){
      preview=new Float32Array(3*Math.ceil(p.length/24));
      for(let i=0,j=0;i<p.length;i+=24){
        preview[j++]=p[i];preview[j++]=p[i+1];preview[j++]=p[i+2];
      }
    }
    return preview;
  }
  function sync(){
    const single=mode==="single";
    $("detailBar").hidden=$("crop").hidden=!single;
    $("uncrop").hidden=!single||!region;
    if(!single)return;
    if(source!==activePoints){
      clear();source=activePoints;$("uncrop").hidden=true;
    }
    const p=selected(),filtered=$("filter").value!=="0";
    if(!gl&&wantsMesh()){releaseMesh();style="full";}
    if(p?.length&&wantsMesh()&&!mesh&&!job)build(p);
    for(const button of buttons){
      const key=button.dataset.style,needsGPU=key==="surface"||key==="mixed";
      pressed(button,style===key&&!(filtered&&key==="full"));
      button.disabled=!p?.length||(needsGPU&&!gl);
      if(needsGPU)button.title=gl?"Odhad povrchu z hustoty bodů":"Povrch vyžaduje WebGL 2";
    }
    $("meshLabel").hidden=!wantsMesh()&&!(error&&gl&&style==="full");
    $("measure").disabled=style==="surface";
    $("crop").disabled=!p?.length;
    const hint=selecting?"Táhni přes objekt. Výřez zahrne i body za ním.":error||
      (job?"Počítám povrch… Pro zrušení přepni na body.":
       wantsMesh()&&mesh?fmt(mesh.count)+" trojúhelníků · buňka "+fmt(Math.round(mesh.step*1000))+" mm · odhad":
       !gl?"Pro povrch zapni WebGL 2.":style==="preview"?"Každý osmý bod · export beze zředění":
       filtered?"Aktivní filtr · Plné body ho vypnou.":"Bez filtrace");
    $("drawCount").textContent=p?.length?(region?"Výřez · ":"")+fmt(displayed().length/3)+
      (style==="preview"?" z "+fmt(p.length/3):"")+" bodů":"";
    $("drawHint").textContent=p?.length?hint:"";
  }
  function choose(key){
    stopCrop();measuring(false);error="";style=key;
    if(!wantsMesh()&&job)releaseMesh();
    if(key==="full"&&$("filter").value!=="0"){
      $("filter").value="0";$("filter").dispatchEvent(new Event("change"));return;
    }
    sync();render();
  }
  for(const b of buttons)b.onclick=()=>choose(b.dataset.style);
  $("meshStep").onchange=()=>{
    releaseMesh();if(!wantsMesh())style="surface";sync();render();
  };
  $("crop").onclick=()=>{
    if(selecting)stopCrop();
    else{
      measuring(false);selecting=true;error="";
      pressed($("crop"),true);canvas.classList.add("crop");
    }
    sync();
  };
  $("uncrop").onclick=()=>{clear();clearMarks();sync();fitView();render();};
  function position(e){
    const r=canvas.getBoundingClientRect();
    return [clamp(e.clientX-r.left,0,r.width),clamp(e.clientY-r.top,0,r.height)];
  }
  function start(e){
    if(!selecting)return false;
    if(!box){
      canvas.setPointerCapture(e.pointerId);
      box={id:e.pointerId,from:position(e)};
    }
    return true;
  }
  function move(e,finish=false){
    if(!box||box.id!==e.pointerId)return false;
    const [a,b]=box.from,[x,y]=position(e);
    const l=Math.min(a,x),t=Math.min(b,y),w=Math.abs(a-x),h=Math.abs(b-y);
    if(!finish){
      $("cropBox").hidden=false;
      Object.assign($("cropBox").style,{left:l+"px",top:t+"px",width:w+"px",height:h+"px"});
      return true;
    }
    stopCrop();
    if(e.type!=="pointerup"||w<5||h<5||!tiles[0]){sync();return true;}
    const tile=tiles[0],p=selected(),[u,v,eye]=tile.axes;
    const out=new Float32Array(p.length),mid=[0,0,0];
    let j=0;
    for(let i=0;i<p.length;i+=3){
      const x=p[i],y=p[i+1],z=p[i+2],X=(tile.ox+tile.k*dot(u,x,y,z))/dpr,Y=(tile.oy-tile.k*dot(v,x,y,z))/dpr;
      if(X<l||X>l+w||Y<t||Y>t+h||!visible(dot(eye,x,y,z),tile.cut))continue;
      out[j++]=x;out[j++]=y;out[j++]=z;mid[0]+=x;mid[1]+=y;mid[2]+=z;
    }
    if(!j){sync();$("drawHint").textContent="Výřez neobsahuje body. Zkus jinou část.";return true;}
    releaseMesh();region=out.slice(0,j);center=mid.map(x=>3*x/j);preview=null;
    $("cut").value="all";sync();fitView();render();return true;
  }
  return {reset,clear,flip,sync,selected,displayed,start,move,stopCrop,
    get center(){return mode==="single"?center:null;},
    get surfaceOnly(){return mode==="single"&&style==="surface"&&!!mesh;},
    get cropped(){return mode==="single"&&!!region;},
    draw(t){if(mode==="single"&&wantsMesh()&&mesh)mesh.draw(t,style==="mixed");}
  };
}
