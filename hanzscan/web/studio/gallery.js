/* Small automatic previews. No second request for the full PLY. */
window.scanGallery=function(id,points){
  const grid=document.getElementById("projections"),link=document.getElementById("inspect");
  grid.replaceChildren();
  const scan="/studio#"+id;
  link.href=scan+"/overview";
  if(!points.length)return;
  const range=points.filter((_,i)=>i%20===0).map(p=>Math.max(...p.slice(0,3).map(Math.abs))).sort((a,b)=>a-b);
  const radius=Math.max(.15,range[Math.floor(range.length*.995)]||1);
  for(const [key,title,axis,sign] of [
    ["top","Půdorys",2,1],["front","Zepředu",1,-1],["right","Zprava",0,1],
    ["back","Zezadu",1,1],["left","Zleva",0,-1],["density","Hustota shora",2,1]]){
    const a=document.createElement("a"),canvas=document.createElement("canvas");
    a.href=scan+"/"+key;a.target="_blank";a.rel="noopener";a.textContent=title;
    const w=canvas.width=480,h=canvas.height=320,k=(h-10)/(2*radius);
    const ctx=canvas.getContext("2d"),im=ctx.createImageData(w,h),counts=new Uint32Array(w*h);
    for(const [x,y,z] of points){
      if((axis===0&&sign*x<0)||(axis===1&&sign*y<0))continue;
      const u=axis===2?x:axis===1?-sign*x:sign*y,v=axis===2?y:z;
      const X=Math.floor(w/2+u*k),Y=Math.floor(h/2-v*k);
      if(X>=0&&X<w&&Y>=0&&Y<h)counts[Y*w+X]++;
    }
    for(let i=0;i<counts.length;i++)if(counts[i]){
      const t=Math.min(1,Math.log2(1+counts[i])/5);
      im.data.set(key==="density"?[60+195*t,100+110*t,245-170*t,255]:[75+170*t,204+45*t,212-32*t,255],i*4);
    }
    ctx.putImageData(im,0,0);a.append(canvas);grid.append(a);
  }
};

// Studio uses the existing PLY worker. Only one projection is in flight so
// resizing or navigating on a large cloud cannot build a queue of old frames.
window.createOverview=function($,save){
  const names={top:"Půdorys",front:"Zepředu",right:"Zprava",back:"Zezadu",left:"Zleva",density:"Hustota shora"};
  const keys=Object.keys(names),grid=$("atlasGrid"),detail=$("detail");
  const count=n=>n.toLocaleString("cs-CZ");
  const cards=keys.map((key,index)=>{
    const button=document.createElement("button");
    button.disabled=true;button.className="projection";button.dataset.projection=key;
    button.setAttribute("aria-label","Zvětšit pohled "+names[key]);
    button.innerHTML='<span class="caption">'+names[key]+'<small></small>'+
      '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M9 2h5v5M14 2 9 7M7 14H2V9m0 5 5-5"/></svg></span><canvas></canvas>';
    button.onclick=()=>open(index);
    grid.append(button);
    return {button,canvas:button.querySelector("canvas"),summary:button.querySelector("small")};
  });
  let worker=null,selected=-1,revision=0,frame=0,pending=[],sending=null;
  let zoom=1,dx=0,dy=0;
  const fingers=new Map();
  function reset(){
    zoom=1;dx=0;dy=0;fingers.clear();
  }
  function open(index,focus=true){
    const old=selected;
    selected=index;
    reset();
    const big=index>=0;
    grid.hidden=$("atlasTitle").hidden=big;
    $("atlasNav").hidden=$("detailStage").hidden=$("atlasTools").hidden=!big;
    $("viewTitle").textContent=names[keys[index]]||"";
    $("atlasLegend").classList.toggle("points",big&&keys[index]!=="density");
    $("atlasHint").textContent=big
      ?"Tažením posouvej, kolečkem nebo dvěma prsty přibližuj. Šipky mění pohled, Esc vrátí přehled."
      :"Kliknutím zvětšíš pohled. Boční pohledy ukazují bližší polovinu prostoru.";
    if(focus){
      if(big){
        $("allViews").focus({preventScroll:true});
        $("atlas").scrollIntoView({block:"nearest"});
      }else if(old>=0)cards[old].button.focus();
    }
    if(big)detail.width=1;
    invalidate();
  }
  function setSource(next){
    if(worker===next)return;
    worker=next;sending=null;pending=[];revision++;
    for(const c of cards){
      c.canvas.width=1;c.button.disabled=true;c.summary.textContent="";
    }
    detail.width=1;
    $("atlasCount").textContent="";
    if(!$("atlas").hidden)$("png").disabled=true;
    if(next)invalidate();
  }
  function invalidate(){
    if(!worker||$("atlas").hidden)return;
    revision++;pending=[];$("png").disabled=true;
    if(!frame)frame=requestAnimationFrame(()=>{
      frame=0;
      if(!worker||$("atlas").hidden)return;
      pending=selected<0?[0,1,2,3,4,5]:[selected];
      send();
    });
  }
  function send(){
    if(!worker||sending||!pending.length)return;
    const i=pending.shift(),target=selected<0?cards[i].canvas:detail;
    const scale=Math.min(4096/Math.max(1,target.clientWidth),3072/Math.max(1,target.clientHeight),
                         Math.max(1,window.devicePixelRatio||1));
    const w=Math.max(1,Math.round(target.clientWidth*scale)),h=Math.max(1,Math.round(target.clientHeight*scale));
    sending={target,w,h,i,scale,revision};
    worker.postMessage({overview:revision,key:keys[i],w,h,zoom,dx,dy,frame:!$("fullExtent").checked,mirrorY:$("atlasY").checked,flip:$("atlasZ").checked});
  }
  function receive(data){
    const job=sending;
    if(!job||data.overview!==job.revision)return;
    sending=null;
    if(data.overview===revision&&worker){
      const {target,w,h,i,scale}=job;
      target.width=w;target.height=h;
      const ctx=target.getContext("2d");
      ctx.putImageData(new ImageData(data.pixels,w,h),0,0);
      if(!data.visible){
        ctx.fillStyle="#a5baca";ctx.font=13*scale+"px system-ui";ctx.textAlign="center";
        ctx.fillText(data.eligible?"Mimo výřez":"Bez bodů",w/2,h/2);
      }else{
        const length=Math.min(w*.23,86*scale)/data.k;
        const pow=10**Math.floor(Math.log10(length)),unit=pow*([5,2,1].find(n=>n*pow<=length)||1);
        ctx.save();ctx.scale(scale,scale);ctx.translate(10,h/scale-10);
        ctx.font="500 11px system-ui";
        const text=unit>=1?count(unit)+" m":unit>=.01?count(unit*100)+" cm":count(unit*1000)+" mm";
        const lengthPx=unit*data.k/scale;
        ctx.fillStyle="#07121dbb";ctx.fillRect(-4,-21,Math.max(ctx.measureText(text).width,lengthPx)+9,26);
        ctx.fillStyle="#c6e8ed";ctx.fillText(text,0,-6);ctx.fillRect(0,0,lengthPx,1.5);ctx.restore();
      }
      $("atlasCount").textContent=count(data.total)+" bodů";
      if(selected<0){
        cards[i].summary.textContent=count(data.visible)+" bodů";
        cards[i].button.disabled=false;
      }
      if(!pending.length){
        $("png").disabled=false;
        $("atlasMessage").textContent=selected<0?"":count(data.visible)+" bodů ve výřezu";
      }
    }
    send();
  }
  function exportPNG(id){
    const out=document.createElement("canvas"),ctx=out.getContext("2d");
    const big=selected>=0,first=big?detail:cards[0].canvas;
    const w=first.width,h=first.height,title=big?0:Math.max(28,Math.round(w*.075));
    out.width=big?w:3*w;out.height=big?h:2*(h+title);
    ctx.fillStyle="#07121d";ctx.fillRect(0,0,out.width,out.height);
    if(big)ctx.drawImage(detail,0,0);
    else cards.forEach(({canvas},i)=>{
      const x=i%3*w,y=Math.floor(i/3)*(h+title);
      ctx.drawImage(canvas,x,y+title,w,h);
      ctx.fillStyle="#122535";ctx.fillRect(x,y,w,title);
      ctx.fillStyle="#eaf7ff";ctx.font="600 "+Math.floor(title*.48)+"px system-ui";
      ctx.fillText(names[keys[i]],x+12,y+title*.68);
    });
    out.toBlob(b=>{if(b)save(b,"HanzScan-"+id+"-"+(keys[selected]||"prehled")+".png");});
  }
  function magnify(ratio,x=.5,y=.5){
    const next=Math.max(.2,Math.min(50,zoom*ratio));
    dx=(dx+.5-x)*next/zoom+x-.5;dy=(dy+.5-y)*next/zoom+y-.5;
    zoom=next;invalidate();
  }
  $("closer").onclick=()=>magnify(1.35);
  $("wider").onclick=()=>magnify(1/1.35);
  $("fitProjection").onclick=()=>{reset();invalidate();};
  $("fullExtent").onchange=()=>{reset();invalidate();};
  $("allViews").onclick=()=>open(-1);
  $("prevView").onclick=()=>open((selected+5)%6,false);
  $("nextView").onclick=()=>open((selected+1)%6,false);
  document.addEventListener("keydown",e=>{
    if($("atlas").hidden||selected<0||e.altKey||e.ctrlKey||e.metaKey||e.target.matches("input,select"))return;
    const action={Escape:"allViews",ArrowLeft:"prevView",ArrowRight:"nextView"}[e.key];
    if(action){e.preventDefault();$(action).click();}
  });
  detail.onwheel=e=>{
    e.preventDefault();
    magnify(e.deltaY<0?1.18:1/1.18,e.offsetX/detail.clientWidth,e.offsetY/detail.clientHeight);
  };
  detail.onpointerdown=e=>{
    detail.setPointerCapture(e.pointerId);fingers.set(e.pointerId,e);
  };
  function gesture(){
    const [a,b]=fingers.values(),rect=detail.getBoundingClientRect();
    const x=b?(a.clientX+b.clientX)/2:a.clientX,y=b?(a.clientY+b.clientY)/2:a.clientY;
    return [(x-rect.left)/rect.width,(y-rect.top)/rect.height,
            b?Math.max(1,Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY)):1];
  }
  detail.onpointermove=e=>{
    if(!fingers.has(e.pointerId))return;
    const [x,y,d]=gesture();fingers.set(e.pointerId,e);
    const [nx,ny,nd]=gesture();dx+=nx-x;dy+=ny-y;magnify(nd/d,nx,ny);
  };
  detail.onlostpointercapture=detail.onpointercancel=detail.onpointerup=e=>fingers.delete(e.pointerId);
  const resize=new ResizeObserver(invalidate);
  resize.observe(grid);resize.observe(detail);
  open(-1,false);
  return {setSource,receive,exportPNG,invalidate,reset:()=>open(-1,false)};
};
