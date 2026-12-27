 const region=q('#stRegion'),panel=q('#stRegions'),inverse=q('#stInverse');
 function previewSurface(){
  if(!review?.surface)return;
  const {layersBefore,step,r}=review;
  const id=Number(region.value),labels=id<0?r.sideLabels:r.labels;
  try{
   const next=layersBefore.map(({l,roi,raw,prior},i)=>{
    const {mask,count}=I.regionMask(raw.length/3,prior,labels[i],Math.abs(id),inverse.checked);
    if(count<80)throw Error('Málo bodů v některém pohledu. Vyber jinou část nebo skryj řídkou vrstvu před výpočtem.');
    return prepareCrop({...roi,clean:{bits:encodeMask(mask),hash:fingerprint(raw),step,surface:true}},raw);
   });
   next.forEach((v,i)=>setCrop(layersBefore[i].l,v));
   review.valid=true;
   note('Tyrkysově zůstane '+next.reduce((n,x)=>n+x.obj.length/3,0)+' bodů. Oranžově jsou vyřazené body včetně dřívějšího čištění.');
  }catch(e){
   review.valid=false;
   for(const {l,roi,raw} of layersBefore)applyCrop(l,roi,raw);
   note(e.message);
  }
  update();
 }
 function finishSurface(accept){
  if(!review?.surface||accept&&!review.valid)return;
  if(!accept)for(const {l,roi,raw} of review.layersBefore)applyCrop(l,roi,raw);
  rejected.checked=review.show;review=null;panel.hidden=true;
  update();fit();note(accept?'Výběr převzat pro export. Ulož sestavu.':'Předchozí výřezy obnoveny.');
 }
 region.onchange=inverse.onchange=previewSurface;
 q('#stUseSurface').onclick=()=>finishSurface(true);
 q('#stCancelSurface').onclick=()=>finishSurface(false);
 q('#stSplit').onclick=()=>run(async()=>{
  const vis=active(),step=Number(q('#stStrength').value)||.02;
  if(!vis.length||vis.some(l=>!l.obj)||vis.reduce((n,l)=>n+l.obj.length/3,0)>3000000)
   throw Error('Vyber výřezy do 3 milionů bodů.');
  note('Počítám normály a hrany…');
  const url=URL.createObjectURL(new Blob([stationMath.toString(),`
   onmessage=({data})=>{try{postMessage(stationMath().surfaces(data.views,data.step))}
   catch(e){postMessage({error:e.message})}}`],{type:'text/javascript'}));
  let r;
  try{
   r=await new Promise((ok,no)=>{
    worker=new Worker(url);worker.onerror=e=>no(Error(e.message));
    worker.onmessage=e=>e.data.error?no(Error(e.data.error)):ok(e.data);
    worker.abort=()=>no(Error('Rozdělení zrušeno.'));
    const views=vis.map(l=>I.transform(l.obj,l.m));
    worker.postMessage({views,step},views.map(p=>p.buffer));
   });
  }finally{worker?.terminate();worker=null;URL.revokeObjectURL(url)}
  if(r.weak)throw Error('Žádná hlavní plocha nad prahem 10 %. Zkus menší výřez. Zakřivený povrch se může dělit na pásy.');
  clearSearch();region.replaceChildren();
  r.angles.forEach((a,i)=>region.add(new Option('Plocha '+(i+1)+' · '+a+'° · '+r.counts[i+1]+' b.',i+1)));
  r.sides.forEach((x,i)=>{if(x.count>=80)region.add(new Option('Část '+(i+1)+' · '+x.direction+' · '+x.count+' b.',-i-1))});
  const layersBefore=vis.map(l=>({l,roi:l.roi,raw:l.raw,prior:l.roi.clean?Uint8Array.from(atob(l.roi.clean.bits),x=>x.charCodeAt(0)):null}));
  review={surface:true,r,layersBefore,step,show:rejected.checked};
  inverse.checked=false;rejected.checked=true;panel.hidden=false;
  previewSurface();
 });
