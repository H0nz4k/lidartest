 const results=q('#stResults');
 let review=null;
 function clearSearch(){results.replaceChildren()}
 function finishReview(accept){
  if(!review)return;
  const {layer,m,roi,obj,shown,selection,row}=review;
  if(!accept){layer.m=m;applyCrop(layer,roi,obj)}
  else{layer.history=[];row.replaceChildren('Převzato · '+short(layer.id))}
  layers.forEach((v,i)=>v.visible=shown[i]);selected=selection;review=null;
  q('#stReview').hidden=true;results.hidden=false;
  fit();update();note(accept?'Výřez převzat. Ulož sestavu pro příště.':'Původní stav obnoven.');
 }
 q('#stAccept').onclick=()=>finishReview(true);
 q('#stBack').onclick=()=>finishReview(false);
 function propose(layer,r,row){
  const button=d.createElement('button');
  button.textContent='Porovnat';
  button.onclick=()=>{
   if(busy||review||!layers.includes(layer))return;
   endCrop();move=false;
   const obj=I.cropPoints(layer.p,r.roi);
   review={layer,m:layer.m,roi:layer.roi,obj:layer.obj,shown:layers.map(l=>l.visible),selection:selected,row};
   layer.m=r.roi.m.slice();applyCrop(layer,r.roi,obj);
   selected=layers.indexOf(layer);layers.forEach((l,i)=>l.visible=!i||l===layer);
   results.hidden=true;q('#stReview').hidden=false;
   fit();update();note('Náhled · tyrkysová je vzor. Zkontroluj shodu shora i z boku.');
  };
  row.textContent=short(layer.id)+' · '+(r.uncertain?'Nejisté':'Návrh')+' · '+Math.round(r.overlap*100)+' % · '+r.count+' bodů ';
  row.append(button);
 }
 q('#stKnown').onchange=clearSearch;
 q('#stFind').onclick=()=>run(async()=>{
  clearSearch();
  const base=layers[0],targets=layers.slice(1).filter(l=>l.visible),known=q('#stKnown').checked;
  if(!base?.obj||!targets.length)throw Error('Vyber vzor v první vrstvě a zobraz další stanoviště.');
  const url=URL.createObjectURL(new Blob([stationMath.toString(),`
   onmessage=({data:{anchor,obj,scan,m}})=>{
    try{postMessage({result:stationMath().locate(anchor,obj,scan,m,text=>postMessage({text}))})}
    catch(e){postMessage({error:e.message})}
   }`],{type:'text/javascript'}));
  let found=0;
  try{
   for(const [i,l] of targets.entries()){
    const row=d.createElement('small');results.append(row);
    const label=(i+1)+' / '+targets.length+' · '+short(l.id)+' · ';
    note(label+'Porovnávám skeny…');
    try{
     const r=await new Promise((ok,no)=>{
      worker=new Worker(url);worker.onerror=e=>no(Error(e.message));
      worker.abort=()=>no(Error('Hledání zastaveno.'));
      worker.onmessage=({data})=>{
       if(data.text)note(label+data.text);
       else if(data.error)no(Error(data.error));else ok(data.result);
      };
      worker.postMessage({anchor:known?null:I.sample(base.p,240000),obj:base.obj,scan:l.p,m:known?l.m:null});
     });
     propose(l,r,row);found++;
    }catch(e){if(!box.open)throw e;row.textContent=short(l.id)+' · '+e.message}
    finally{worker?.terminate();worker=null}
   }
   note('Návrhy · '+found+' / '+targets.length+'. Výřezy se změní až po převzetí.');
  }finally{URL.revokeObjectURL(url)}
 });
