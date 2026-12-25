"use strict";
// Main-thread controls. One disposable worker owns the full registered clouds.
function createAssembly(){
  const colors=[[86,222,204],[255,178,95],[176,153,255],[250,130,181],[138,196,255],[212,237,110]];
  let items=[],worker=null,reference=null,busy=false,saving=false,active=true;
  const message=t=>$("icpInfo").textContent=t;
  const used=()=>items.filter(item=>item.preview&&item.include);
  // All stations participate in ICP. Layer visibility and PLY selection are separate.
  const exportIds=()=>[0,...items.flatMap((item,i)=>item.preview&&item.include&&!item.helper?[i+1]:[])];
  const inputName=item=>item.scan.registration_only?"scan.ply":sourceName(item,false);
  function reset(clear=false){
    worker?.terminate();worker=reference=null;busy=saving=false;
    items=clear?[]:items.map(({scan,file,flip,mirrorY,helper})=>({scan,file,flip,mirrorY,helper}));
    message("");sync();render();
  }
  function checkReference(){
    if(reference&&reference!==activePoints)reset();
  }
  function layers(p){
    return [[p,1],...items.flatMap((item,i)=>item.preview&&item.include?[[item.preview,i+2]]:[])];
  }
  function legend(){
    const n=used().reduce((sum,item)=>sum+item.n,activePoints?.length/3||0);
    return "Pevný sken tyrkysově · Stanoviště "+(1+used().length)+" · "+fmt(n)+" bodů"+
      (used().some(item=>item.preview.length/3<item.n)?" · výběrový náhled, export se všemi body":"");
  }
  function line(node,text,style=""){
    const label=document.createElement("small");
    label.className=style;label.textContent=text;node.append(label);
  }
  function row(item,i){
    const card=document.createElement("div"),head=document.createElement("div");
    card.className="station";card.style.setProperty("--station","rgb("+colors[i]+")");
    head.className="row";card.append(head);
    if(item.preview){
      const show=document.createElement("input");show.type="checkbox";show.checked=item.include;
      show.disabled=busy||saving;show.setAttribute("aria-label",(item.helper?"Zobrazit pomocné stanoviště ":"Zobrazit a exportovat stanoviště ")+(i+1));
      show.onchange=()=>{item.include=show.checked;clearMarks();sync();fitView();};
      head.append(show);
    }
    const title=document.createElement("b");
    title.textContent=(i+1)+" · "+(item.file?.name||item.scan?.id?.slice(-8)||"Vyber první sken");
    head.append(title);
    if(item.scan)line(card,scanTitle(item.scan).split(" · "+item.scan.id.slice(-8))[0]);
    if(!i){line(card,"Pevný sken · "+($("filter").selectedOptions[0]?.textContent||""));return card;}
    const remove=document.createElement("button");
    remove.textContent="×";remove.disabled=busy||saving;
    remove.setAttribute("aria-label","Odebrat stanoviště "+(i+1));
    remove.onclick=()=>{items.splice(i-1,1);reset();fitView();};head.append(remove);
    const yLabel=document.createElement("label"),yInput=document.createElement("input");
    yInput.type="checkbox";yInput.checked=!!item.mirrorY;yInput.disabled=busy||saving;
    yInput.onchange=()=>{item.mirrorY=yInput.checked;reset();};
    yLabel.className="inline";yLabel.append(yInput,"Zrcadlit Y");card.append(yLabel);
    const label=document.createElement("label"),flip=document.createElement("input");
    flip.type="checkbox";flip.checked=item.flip;flip.disabled=busy||saving;
    flip.onchange=()=>{item.flip=flip.checked;reset();};
    label.className="inline";label.append(flip,"Obrátit Z");card.append(label);
    const role=document.createElement("label"),helper=document.createElement("input");
    helper.type="checkbox";helper.checked=!!item.helper;helper.disabled=busy||saving;
    helper.setAttribute("aria-label","Jen pro zarovnání · stanoviště "+(i+1));
    helper.onchange=()=>{item.helper=helper.checked;sync();};
    role.className="inline";role.append(helper,"Jen pro zarovnání");card.append(role);
    if(item.scan)line(card,inputName(item));
    if(item.helper)line(card,"Pomůže navázat další sken. V exportu bude vynechán.","helper");
    if(item.error)line(card,"Vynecháno · "+item.error,"warning");
    if(item.result){
      const {m,overlap,rmse}=item.result;
      line(card,"Shoda "+Math.round(overlap*100)+" % · RMS "+Math.round(rmse*1000)+" mm",
        overlap<.5||rmse>.03?"warning":"quality");
      const val=n=>(Math.abs(n)<.005?0:n).toLocaleString("cs-CZ",{maximumFractionDigits:2});
      line(card,"Posun XYZ (m)  "+[m[3],m[7],m[11]].map(val).join(" / "));
      line(card,"Otočení "+val(Math.atan2(m[4],m[0])*180/Math.PI)+"° · náklon "+
        val(Math.acos(clamp(m[10],-1,1))*180/Math.PI)+"°");
    }
    return card;
  }
  function sync(){
    if(mode!=="merge"||!active)return;
    const full=items.length>=colors.length-1,disabled=busy||saving||full||!activePoints?.length;
    const picker=$("addStation");
    picker.replaceChildren(new Option(full?"Nejvýše šest stanovišť":"Vyber další sken…",""));
    for(const s of scans)if(s.id!==A.scan?.id&&!items.some(item=>item.scan?.id===s.id))
      picker.add(new Option(scanTitle(s),s.id));
    picker.disabled=disabled||picker.options.length<2;
    $("addFiles").disabled=disabled;
    $("stations").replaceChildren(row(A,0),...items.map((item,i)=>row(item,i+1)));
    $("alignICP").disabled=!activePoints?.length||!items.length||saving;
    $("alignICP").textContent=busy?"Zrušit ICP":reference?"Přepočítat ICP":"Spojit přes ICP";
    const count=exportIds().length;
    $("icpActions").hidden=busy||count<2;
    $("icpHint").hidden=busy||!items.some(item=>item.result);
    $("rayICP").disabled=$("saveICP").disabled=saving||count<2;
    $("rayICP").textContent=saving==="ray"?"Ukládám…":"Uložit rentgen HTML";
    $("saveICP").textContent=saving==="ply"?"Ukládám…":"Sloučené PLY · "+count+"×";
  }
  function choose(auto){
    active=auto;
    pressed($("autoMode"),auto);pressed($("pairMode"),!auto);
    $("autoPanel").hidden=!auto;$("pairPanel").hidden=auto;
    measuring(false);cancelMatch();sync();fitView();render();
  }
  $("pairMode").onclick=()=>choose(false);
  $("autoMode").onclick=()=>choose(true);
  $("addStation").onchange=()=>{
    const scan=scans.find(s=>s.id===$("addStation").value);
    if(scan){items.push({scan,mirrorY:!!scan.mirror_y,flip:scan.flip_z,helper:scan.registration_only===true});reset();}
  };
  $("addFiles").onclick=()=>$("stationFiles").click();
  $("stationFiles").onchange=()=>{
    let skipped=0;
    for(const file of $("stationFiles").files){
      if(items.length>=colors.length-1||[A,...items].some(({file:f})=>f&&f.name===file.name&&f.size===file.size&&f.lastModified===file.lastModified)){
        skipped++;continue;
      }
      items.push({file,mirrorY:false,flip:$("flipZ").checked});
    }
    $("stationFiles").value="";reset();
    if(skipped)message("Duplicitní soubor nebo limit šesti stanovišť. Vynecháno "+skipped+".");
  };
  $("alignICP").onclick=()=>{
    if(busy){reset();message("Výpočet zrušen.");fitView();return;}
    if(!activePoints?.length||!items.length||saving)return;
    reset();measuring(false);cancelMatch();
    reference=activePoints;busy=true;sync();
    message("Připravuji mapu…");
    const job=worker=new Worker("/studio/worker.js");
    const fail=text=>{reset();message(text);};
    job.onerror=()=>{if(worker===job)fail("Výpočet selhal. Zkus menší soubory nebo uložené filtry.");};
    job.onmessage=({data})=>{
      if(worker!==job)return;
      if(data.error&&saving){saving=false;message(data.error);sync();return;}
      if(data.error){fail(data.error);return;}
      if(data.blob){
        saving=false;download(data.blob,"HanzScan-ICP-"+exportIds().length+(data.xray?"-rentgen.html":".ply"));sync();return;
      }
      if(data.complete){
        busy=false;
        message("Připojeno "+used().length+" z "+items.length+" dalších skenů."+
          (items.some(i=>i.error)?" Vynechané vrstvy se neexportují.":""));
        sync();if(automatic()){fitView();render();}return;
      }
      const item=items[data.index];
      if(data.progress){message((data.index+2)+"/"+(items.length+1)+" · "+data.progress+"…");return;}
      if(data.rejected)item.error=data.rejected;
      else Object.assign(item,{preview:data.preview,result:data.result,n:data.n,include:true});
      sync();if(automatic()){fitView();render();}
    };
    const icp=items.map(item=>{
      const {file,scan,flip,mirrorY}=item;
      if(file)return {file,flip,mirrorY};
      const name=inputName(item);
      return {url:"/api/scans/"+scan.id+"/"+name,mirrorY:needsY(scan,name,mirrorY),flip:flip!==(name!=="scan.ply"&&scan.flip_z)};
    });
    job.postMessage({icp,reference});
  };
  $("saveICP").onclick=()=>save(false);
  $("rayICP").onclick=()=>save(true);
  function save(xray){
    const exportICP=exportIds();
    if(!worker||busy||saving||exportICP.length<2||activePoints!==reference)return;
    saving=xray?"ray":"ply";sync();
    worker.postMessage({exportICP,xray});
  };
  return {colors,sync,reset,checkReference,layers,legend,get active(){return active;},get busy(){return busy;}};
}
