// Occupied cells in common coordinates. Distinct stations vote once per cell.
// The reference is the first visible layer. Output masks retain original order.
function cleanup(views,step=.02){
 if(![.015,.02,.03].includes(step)||!views.length||views.some(p=>p.length%3||p.length<240))throw Error('Vyber výřezy alespoň s 80 body.');
 if(views.reduce((n,p)=>n+p.length/3,0)>3000000)throw Error('Zmenši výřezy pod 3 miliony bodů.');
 const cells=new Map(),dirs=[],multi=views.length>1;
 for(let a=-1;a<=1;a++)for(let b=-1;b<=1;b++)for(let c=-1;c<=1;c++)
  if(a||b||c)dirs.push(a*65536**2+b*65536+c);
 const origin=views[0].slice(0,3);
 function key(p,i){
  let k=0;
  for(let j=0;j<3;j++){
   const x=Math.floor(p[i+j]/step)-Math.floor(origin[j]/step);
   if(!(Math.abs(x)<32765))throw Error('Zkontroluj rozměry a zarovnání.');
   k=k*65536+x;
  }
  return k;
 }
 views.forEach((p,v)=>{
  for(let i=0;i<p.length;i+=3){
   const k=key(p,i);
   let t=cells.get(k);
   if(!t){
    if(cells.size>=400000)throw Error('Zmenši výřez nebo zvol větší buňku.');
    cells.set(k,t={k,first:v,last:-1,votes:0,n:0,core:false,seen:false,keep:false});
   }
   if(t.last!==v){t.last=v;t.votes++}
   t.n++;
  }
 });
 for(const t of cells.values()){
  let adjacent=0,hits=Math.min(t.n,4),shared=t.votes>1;
  for(const d of dirs){
   const q=cells.get(t.k+d);
   if(!q)continue;
   adjacent++;hits+=Math.min(q.n,4);
   if(q.first!==t.first||q.votes>1)shared=true;
  }
  t.shared=shared;
  t.core=adjacent>=4&&hits>=8&&(!multi||shared);
 }
 const groups=[];
 for(const root of cells.values()){
  if(!root.core||root.seen)continue;
  const list=[root];root.seen=true;
  let score=0,base=0;
  for(const cell of list){
   if(cell.first===0)base++;
   score+=cell.votes;
   for(const d of dirs){
    const t=cells.get(cell.k+d);
    if(t?.core&&!t.seen){list.push(t);t.seen=true}
   }
  }
  if(base>=10)groups.push({list,score:score+base});
 }
 groups.sort((a,b)=>b.score-a.score);
 const best=groups[0];
 if(!best||best.list.length<24)throw Error('Málo souvislých bodů. Zkontroluj zarovnání.');
 if(groups[1]?.score>best.score*.72)throw Error('Dvě podobně velké části. Zmenši výřez kolem předmětu.');
 // Expand by a bounded fringe. A one-view edge may survive without a matching return.
 let frontier=best.list;
 for(const t of frontier)t.keep=true;
 for(let r=0;r<2;r++){
  const next=[];
  for(const t of frontier)for(const d of dirs){
   const q=cells.get(t.k+d);
   if(q&&!q.keep&&(r===0||q.n>=2||q.shared)){q.keep=true;next.push(q)}
  }
  frontier=next;
 }
 return views.map(p=>{
  const mask=new Uint8Array(Math.ceil(p.length/24));
  let count=0,single=0;
  for(let i=0;i<p.length;i+=3){
   const t=cells.get(key(p,i));
   if(!t.keep)continue;
   const j=i/3;mask[j>>3]|=1<<(j&7);count++;
   if(!t.shared)single++;
  }
  if(count<80||count<p.length/3*.35)throw Error('Příliš velká ztráta bodů. Zkontroluj výběr nebo zarovnání.');
  return {mask,count,single};
 });
}
function extract(p,mask,keep=true){
 if(mask.length!==Math.ceil(p.length/24))throw Error('Neplatná maska výřezu.');
 let n=0;
 const out=new Float32Array(p.length);
 for(let i=0;i<p.length/3;i++)if(!!(mask[i>>3]&(1<<(i&7)))===keep){
  out[n++]=p[3*i];out[n++]=p[3*i+1];out[n++]=p[3*i+2];
 }
 return out.slice(0,n);
}
