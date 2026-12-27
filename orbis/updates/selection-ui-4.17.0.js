 const editor=q('#stEditor'),tool=q('#stTool'),op=q('#stOp'),through=q('#stDepth');
 const sparse=q('#stSparse');
 sparse.onchange=showSelection;
 function fullMask(n){
  const a=new Uint8Array(Math.ceil(n/8)).fill(255);
  if(n%8)a[a.length-1]=(1<<(n%8))-1;
  return a;
 }
 const ink=d.createElement('canvas'),pen=ink.getContext('2d',{willReadFrequently:true});
 ink.style.cssText='position:absolute;inset:0;pointer-events:none;display:none;width:100%;height:100%';
 c.after(ink);
 function showSelection(){
  const a=review,counts=[];
  a.rows.forEach(({l,raw,roi},i)=>{
   const obj=I.extract(raw,a.masks[i]);
   counts.push(obj.length/3);
   setCrop(l,{raw,roi,obj,drop:I.sample(I.extract(raw,a.masks[i],false),70000)});
  });
  a.valid=counts.some(n=>n>=80)&&(sparse.checked||counts.every(n=>n>=80));
  q('#stTotal').textContent=counts.map((n,i)=>'#'+(1+layers.indexOf(a.rows[i].l))+' '+n+(n<80&&sparse.checked?' (skrýt)':'')).join(' + ')+' = '+counts.reduce((x,y)=>x+(sparse.checked&&y<80?0:y),0)+' bodů'+(a.valid?'':' · minimum 80 na vrstvu');
  q('#stUndoEdit').disabled=!a.past.length;q('#stRedoEdit').disabled=!a.future.length;
  q('#stApplyEdit').disabled=!a.valid;
  update();
 }
 function finishEdit(accept){
  const a=review;
  if(!a?.edit||accept&&!a.valid)return;
  const include=a.rows.map(({l})=>l.obj.length>=240);
  const result=a.rows.map(({roi,raw},i)=>prepareCrop(accept&&include[i]?{...roi,clean:{hash:fingerprint(raw),bits:encodeMask(a.masks[i]),step:a.step,manual:true}}:roi,raw));
  result.forEach((v,i)=>{
   const l=a.rows[i].l;setCrop(l,v);
   if(accept&&!include[i])l.visible=false;
  });
  rejected.checked=a.show;editor.hidden=true;review=null;drag=null;ink.style.display='none';
  update();fit();note(accept?'Výběr připraven pro export. Pro příště ulož sestavu.':'Výběr obnoven.');
 }
 q('#stApplyEdit').onclick=()=>finishEdit(true);
 q('#stCancelEdit').onclick=()=>finishEdit(false);
 function historyEdit(from,to){
  if(!review?.edit||!review[from].length)return;
  review[to].push(review.masks);review.masks=review[from].pop();showSelection();
 }
 q('#stUndoEdit').onclick=()=>historyEdit('past','future');
 q('#stRedoEdit').onclick=()=>historyEdit('future','past');
 tool.onchange=()=>{
  q('#stRadius').disabled=tool.value!=='brush';
  through.disabled=tool.value==='pick'||tool.value==='orbit';
 };
 q('#stEdit').onclick=()=>run(async()=>{
  const vis=active(),step=Number(q('#stStrength').value)||.02;
  if(!vis.length||vis.some(l=>!l.raw)||vis.reduce((n,l)=>n+l.raw.length/3,0)>3000000)
   throw Error('Vyber výřezy do 3 milionů bodů.');
  const rows=vis.map(l=>({l,raw:l.raw,roi:l.roi}));
  const masks=rows.map(({raw,roi})=>{
   if(roi.clean)return Uint8Array.from(atob(roi.clean.bits),x=>x.charCodeAt(0));
   return fullMask(raw.length/3);
  });
  note('Připravuji části pro kliknutí…');
  const url=URL.createObjectURL(new Blob([stationMath.toString(),`
   onmessage=({data})=>{try{postMessage({g:stationMath().selectionGroups(...data)})}
   catch(e){postMessage({error:e.message})}}`],{type:'text/javascript'}));
  let result;
  try{
   result=await new Promise((ok,no)=>{
    worker=new Worker(url);worker.onerror=e=>no(Error(e.message));
    worker.onmessage=e=>ok(e.data);
    worker.abort=()=>no(Error('Úpravy zrušeny.'));
    const views=vis.map(l=>I.transform(l.obj,l.m));
    worker.postMessage([views,step,masks,rows.map(r=>r.raw.length/3)],views.map(p=>p.buffer));
   });
  }finally{worker?.terminate();worker=null;URL.revokeObjectURL(url)}
  clearSearch();review={edit:true,rows,masks,step,groups:result.g,views:rows.map(r=>I.transform(r.raw,r.l.m)),past:[],future:[],show:rejected.checked};
  sparse.checked=false;
  if(rows.some(r=>r.roi.clean))review.past.push(rows.map(r=>fullMask(r.raw.length/3)));
  editor.hidden=false;rejected.checked=true;tool.options[0].disabled=!result.g;
  tool.value=result.g?'pick':'brush';op.value=result.g?'replace':'remove';through.value='.02';
  tool.onchange();showSelection();editor.scrollIntoView({block:'nearest'});
  note(result.g?'Klikni na část. Štětec a laso upravují viditelnou vrstvu.':result.error+' Použij štětec nebo laso.');
 });
 function traceEdit(e){
  const b=c.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top;
  const pts=drag.pts;pts.push([x,y]);
  pen.clearRect(0,0,ink.width,ink.height);
  pen.beginPath();pen.moveTo(...pts[0]);
  for(const p of pts)pen.lineTo(...p);
  pen.lineTo(x+.001,y);
  pen.lineJoin=pen.lineCap='round';pen.lineWidth=drag.tool==='brush'?drag.radius*2:2;
  pen.strokeStyle=pen.fillStyle=drag.op==='remove'?'#ff814a99':'#63efcf99';
  if(drag.tool==='lasso'){pen.closePath();pen.fill('evenodd')}
  pen.stroke();
 }
 function commitEdit(e){
  try{
   if(ink.width!==c.clientWidth||ink.height!==c.clientHeight)throw Error('Pohled se změnil, opakuj tah.');
   traceEdit(e);
   if(drag.tool==='lasso'&&drag.pts.length<4)throw Error('Obkresli oblast tažením.');
   const w=ink.width,h=ink.height;
   let stamp;
   if(drag.tool!=='pick'){
    const pixels=pen.getImageData(0,0,w,h).data;stamp=new Uint8Array(w*h);
    for(let i=0;i<stamp.length;i++)stamp[i]=pixels[i*4+3]>64;
   }
   const a=review;
   const r=I.editPoints(a.views,a.masks,a.groups,{w,h,yaw,tilt,px,py,scale,center},drag.tool,drag.op,drag.pts[0],stamp,Number(through.value),rejected.checked);
   if(!r.changed){note('Výběr je stejný.');return}
   a.past.push(a.masks);if(a.past.length>24)a.past.shift();
   a.future=[];a.masks=r.next;
   if(op.value==='replace')op.value='add';
   showSelection();note(r.key?(r.key>32?'Část '+(r.key-32):'Plocha '+r.key):'Tah použit.');
  }catch(err){note(err.message)}finally{ink.style.display='none';drag=null}
 }
