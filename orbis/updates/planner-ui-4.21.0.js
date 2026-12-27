function stationAdvice(host,m,view,preset){
 const d=host.ownerDocument,plan=m.plan;
 if(!plan?.zones.length){
  host.textContent='Pro otevřené hrany chybí vhodný výhled nebo není dost dat. Zkus původní síť bez doplnění.';
  return;
 }
 host.innerHTML=`<div style="display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin:10px 0">
 <div style="flex:1 1 235px;min-width:0"><canvas width=580 height=442 style="width:100%;height:auto;cursor:default;border-radius:10px" aria-label="Půdorys stanovišť XY"></canvas>
 <small>Modře původní pozice · žlutě návrh · růžově cíl</small></div>
 <div style="flex:1.35 1 260px;min-width:0;line-height:1.55">
 <select aria-label="Cílová oblast" id=spZone></select>
 <strong id=spWalk style="display:block;color:#ffcb71;font-size:15px"></strong><div id=spPosition></div><div id=spTest></div>
 <div style="margin-top:8px">Profil podle odstupu <input id=spRange type=number min=0.5 max=6 step=0.1 aria-label="Odstup v metrech" style="width:76px"> m</div>
 <div id=spProfile style="color:#76eed0"></div>
 <small>Ruční změna odstupu upraví jen profil. V HanzScanu zvol točnu 360°.</small>
 </div></div>
 <small>Úhel je od cíle k navržené pozici od +X k +Y. Souřadnice jsou v metrech v soustavě scény. Platí jen pro skeny s počátkem ve skeneru. Okraj může být i hranicí výřezu. Viditelnost ověřujeme jen proti této síti. Na místě zkontroluj výhled a zachovej společné pevné body.</small>`;
 const q=s=>host.querySelector(s),sel=q('#spZone'),range=q('#spRange'),ctx=q('canvas').getContext('2d');
 const xy=p=>p.slice(0,2).map(x=>x.toFixed(2)).join(' / ');
 for(let i=0;i<plan.zones.length;i++){
  const opt=d.createElement('option');opt.value=i;opt.textContent='Oblast '+(i+1)+' · '+plan.zones[i].angle+'°';sel.append(opt);
 }
 function profile(){
  const p=preset(range.valueAsNumber);
  q('#spProfile').textContent=p?p.name+' · '+p.turns+'× · HD '+p.hd+' · Outdoor '+p.mm+' mm · rampa '+p.ramp+' · pásmo '+p.band+' m':'Mimo rozsah 0,5 až 6 m. Změň stanoviště.';
 }
 function show(){
  const z=plan.zones[+sel.value];
  view('target',z.ids);
  const first=plan.stations[0],x=first[0]-z.p[0],y=first[1]-z.p[1];
  const turn=Math.round((z.angle-Math.atan2(y,x)*180/Math.PI+540)%360-180);
  q('#spWalk').textContent=Math.hypot(x,y)<.1?'':(Math.abs(turn)>170?'Téměř naproti stanovišti 1, za cílem.':'Od pozice 1 při pohledu na cíl · '+Math.abs(turn)+'° '+(turn>0?'vpravo':'vlevo')+' kolem cíle');
  q('#spPosition').textContent='Pozice XY '+xy(z.o)+' · cíl XY '+xy(z.p)+' · cíl Z '+z.p[2].toFixed(2)+' m';
  q('#spTest').textContent='Volný směr k '+z.seen+' z '+z.samples+' vzorků hran při Z skeneru '+z.o[2].toFixed(2)+' m. Odstup v půdorysu '+z.distance+' m.';
  range.value=z.distance;profile();
  const lo=[Infinity,Infinity],hi=[-Infinity,-Infinity];
  for(const set of [m.vertices,plan.stations,[z.o]])for(const p of set)for(let j=0;j<2;j++){lo[j]=Math.min(lo[j],p[j]);hi[j]=Math.max(hi[j],p[j])}
  const sc=Math.min(480/(hi[0]-lo[0]),325/(hi[1]-lo[1]));
  const X=p=>290+(p[0]-(lo[0]+hi[0])/2)*sc,Y=p=>221-(p[1]-(lo[1]+hi[1])/2)*sc;
  ctx.fillStyle='#061521';ctx.fillRect(0,0,580,442);ctx.font='bold 22px system-ui';ctx.textAlign='center';
  ctx.fillStyle='#559687';for(const p of m.vertices)ctx.fillRect(X(p)-1,Y(p)-1,3,3);
  function mark(p,color,label){
   ctx.strokeStyle=color;ctx.beginPath();ctx.moveTo(X(z.p),Y(z.p));ctx.lineTo(X(p),Y(p));ctx.stroke();
   ctx.fillStyle=color;ctx.beginPath();ctx.arc(X(p),Y(p),9,0,2*Math.PI);ctx.fill();
   ctx.fillText(label,X(p),Y(p)-16);
  }
  ctx.lineWidth=2;ctx.setLineDash([6,6]);plan.stations.forEach((p,i)=>mark(p,'#76baff',String(i+1)));
  ctx.setLineDash([]);ctx.lineWidth=4;mark(z.o,'#ffcb71',z.angle+'°');mark(z.p,'#ff86ad','');
  ctx.fillStyle='#b9ccdf';ctx.fillText('↑ +Y',38,35);ctx.fillText('+X →',532,424);
 }
 sel.onchange=show;range.oninput=profile;show();
}
