 q('#stCover').onclick=()=>splitProfile('coverage');
 function drawCoverage(r,id){
  if(!r.reports)return;
  details.replaceChildren();
  if(inverse.checked){details.textContent='Pro obrácený výběr spočítej pokrytí znovu po převzetí.';return}
  const a=r.reports[id-1],m=a.map;
  const text=line=>{const el=d.createElement('div');el.textContent=line;details.append(el)};
  text(a.parts+' částí · '+a.counts.join(' + ')+' bodů');
  text('Buňky '+Math.round(a.size*1000)+' mm · společné '+a.shared+' / '+a.total+' ('+(100*a.shared/a.total).toFixed(1)+' %)');
  const c=d.createElement('canvas');c.width=560;c.height=290;c.style.cssText='width:100%;height:auto;cursor:default;margin:6px 0';
  details.append(c);
  const x=c.getContext('2d');
  x.fillStyle='#061320';x.fillRect(0,0,560,290);
  for(const [j,label,left] of [[1,'XY',140],[2,'XZ',420]]){
   let span=.001;
   for(let i=0;i<m.length;i+=4)span=Math.max(span,Math.abs(m[i]-a.center[0]),Math.abs(m[i+j]-a.center[j]));
   for(const both of [false,true]){
    x.fillStyle=both?'#58ffcb':'#70a7df';
    for(let i=0;i<m.length;i+=4)if((m[i+3]>1)===both)
     x.fillRect(left+125*(m[i]-a.center[0])/span,152-125*(m[i+j]-a.center[j])/span,3,3);
   }
   x.font='20px system-ui';x.fillStyle='#f0f7ff';x.fillText(label,left-126,22);
  }
  text('Modře jeden sken, zeleně více. Podíl společných buněk neměří úplnost.');
  if(a.next!==null){
   text('Směry stanovišť od středu · '+a.angles.map(v=>Math.round(v)%360+'°').join(', '));
   text('Největší mezera '+Math.round(a.gap)+'° · zkus '+Math.round(a.next)%360+'° od +X k +Y. Platí pro skeny s počátkem ve skeneru.');
  }
 }
