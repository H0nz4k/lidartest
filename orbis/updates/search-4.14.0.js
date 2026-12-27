// Fixed first station. Find a translation of its selection inside an aligned scene.
// Rotations come exclusively from the full scene or a user-supplied pose.
function locate(anchor,object,scan,known=null,progress=()=>{}){
 const m=known||align(sample(anchor,240000),sample(scan,150000),progress).m;
 progress('Hledám tvar v okolí…');
 const lo=[Infinity,Infinity,Infinity],hi=lo.map(x=>-x);
 for(let i=0;i<object.length;i++){
  const j=i%3;lo[j]=Math.min(lo[j],object[i]);hi[j]=Math.max(hi[j],object[i]);
 }
 for(let j=0;j<3;j++){lo[j]-=.008;hi[j]+=.008}
 const ref=thin(sample(object,240000),.02,12000);
 if(ref.length<240)throw Error('Příliš malý vzor.');
 const near=cropPoints(scan,{m,lo:lo.map(x=>x-.42),hi:hi.map(x=>x+.42)});
 const map=index(thin(transform(sample(near,240000),m),.025,50000));
 const probe=sample(ref,240),seeds=[];
 for(let x=-4;x<=4;x++)for(let y=-4;y<=4;y++)for(let z=-4;z<=4;z++){
  const r=evaluate(probe,map,pose(0,x*.08,y*.08,z*.08),.085);
  seeds.push(r);
 }
 seeds.sort((a,b)=>b.score-a.score);
 const distance=(a,b)=>Math.hypot(a[3]-b[3],a[7]-b[7],a[11]-b[11]);
 const starts=[pose()];
 for(const s of seeds){
  if(starts.every(p=>distance(s.m,p)>.14))starts.push(s.m);
  if(starts.length===6)break;
 }
 progress('Porovnávám oběma směry…');
 const small=sample(ref,1400),reference=index(ref),ranked=[];
 for(const start of starts){
  const coarse=refine(small,map,start,.095,14,true);
  const shift=refine(small,map,coarse.m,.05,12,true).m;
  if(distance(shift,pose())>.35)continue;
  const placed=compose(pose(0,-shift[3],-shift[7],-shift[11]),m);
  const roi={lo,hi,m:placed};
  let part;
  try{part=cropPoints(scan,roi)}catch{continue}
  const pts=thin(transform(sample(part,180000),placed),.02,12000);
  if(pts.length<240)continue;
  const a=evaluate(ref,index(pts),pose(),.04),b=evaluate(pts,reference,pose(),.04);
  const overlap=Math.min(a.overlap,b.overlap);
  const quality=Math.min(a.score,b.score);
  ranked.push({roi,overlap,quality,forward:a.overlap,reverse:b.overlap,count:part.length/3,shift});
 }
 ranked.sort((a,b)=>b.quality-a.quality);
 const best=ranked[0];
 if(!best||best.overlap<.32||best.quality<.16)throw Error('Nedostatečná shoda předmětu.');
 if(ranked.some(r=>r.quality>=.94*best.quality&&distance(r.shift,best.shift)>.12))
  throw Error('Více podobných poloh. Vyber předmět ručně.');
 best.uncertain=best.overlap<.6||best.quality<.35;
 return best;
}
