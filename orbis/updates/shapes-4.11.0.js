// Metric shape proposals. XYZ only, Z up, metres. No file names or AI labels.
function shape3D(points){
 if(points.length<90)return null;
 const sorted=a=>a.sort((x,y)=>x-y),q=(a,t)=>a[Math.floor(t*(a.length-1))];
 const median=a=>q(sorted(a),.5),mean=a=>a.reduce((s,v)=>s+v,0)/a.length;
 const cm=x=>Math.round(x*100);
 const z=sorted(points.map(p=>p[2])),bottom=q(z,.02),height=q(z,.98)-bottom;
 const cx=mean(points.map(p=>p[0])),cy=mean(points.map(p=>p[1]));
 let xx=0,yy=0,xy=0;
 for(const [x,y] of points){xx+=(x-cx)**2;yy+=(y-cy)**2;xy+=(x-cx)*(y-cy)}
 const angle=.5*Math.atan2(2*xy,xx-yy),c=Math.cos(angle),s=Math.sin(angle);
 const local=points.map(([x,y,z])=>[(x-cx)*c+(y-cy)*s,(y-cy)*c-(x-cx)*s,z]);
 const axes=[0,1,2].map(i=>sorted(local.map(p=>p[i])));
 const low=axes.map(a=>q(a,.02)),size=axes.map((a,i)=>q(a,.98)-low[i]);
 const [w,d]=size;
 function coverage(i,j){
  const cells=new Set();
  for(const p of local){
   const u=Math.floor((p[i]-low[i])/size[i]*8),v=Math.floor((p[j]-low[j])/size[j]*8);
   if(u>=0&&u<8&&v>=0&&v<8)cells.add(u+8*v)
  }
  return cells.size
 }
 if(height>=1.1&&w>.13&&w<1.6&&d>.035&&points.length>=540){
  const bands=Array.from({length:9},()=>[]),fits=[];
  for(const p of local)bands[Math.floor((p[2]-bottom)*9/height)]?.push(p);
  for(const b of bands){
   if(b.length<28)continue;
   const mx=mean(b.map(p=>p[0])),my=mean(b.map(p=>p[1]));
   let a=0,h=0,t=0,u=0,v=0;
   for(const [i,j] of b){
    const x=i-mx,y=j-my,r=(x*x+y*y)/2;
    a+=x*x;t+=y*y;h+=x*y;u+=x*r;v+=y*r
   }
   const det=a*t-h*h;
   if(det<=1e-8)continue;
   const x=mx+(u*t-v*h)/det,y=my+(v*a-u*h)/det;
   const distances=b.map(p=>Math.hypot(p[0]-x,p[1]-y)),radius=median(distances);
   if(radius<.06||radius>.75)continue;
   const residual=median(distances.map(r=>Math.abs(r-radius)));
   if(residual>Math.min(.047,.11*radius))continue;
   const direction=Math.atan2(my-y,mx-x),C=Math.cos(direction),S=Math.sin(direction);
   const proj=b.map(([i,j])=>[Math.abs((i-x)*S-(j-y)*C),(i-x)*C+(j-y)*S]).sort((a,b)=>a[0]-b[0]);
   const n=Math.floor(b.length/5);
   const bow=median(proj.slice(0,n).map(p=>p[1]))-median(proj.slice(-n).map(p=>p[1]));
   if(bow>Math.max(.018,1.3*residual)&&proj[4*n][0]>.4*radius)fits.push([x,y,radius,bands.indexOf(b)])
  }
  if(fits.length>=6){
   const [x,y,r]=[0,1,2].map(i=>median(fits.map(p=>p[i])));
   const matched=fits.filter(([a,b,t])=>Math.hypot(a-x,b-y)<Math.min(.22,.45*r)&&Math.abs(t-r)<.3*r);const agree=matched.length;
   if(agree>=6&&height>3*r)return {bands:matched.map(v=>v[3]),bottom,height,label:'Kmen nebo sloup?',evidence:agree+'/9 oblouků · výška '+cm(height)+' cm · odhad Ø '+cm(r*2)+' cm'}
  }
 }
 if(height>=.55&&Math.max(w,d)<=Math.min(.18,.21*height)&&Math.min(w,d)>.009){
  const levels=new Set(local.map(p=>Math.floor((p[2]-bottom)*10/height)).filter(i=>i>=0&&i<10));
  if(levels.size>=9)return {label:'Úzký svislý prvek',evidence:levels.size+'/10 pásem · výška '+cm(height)+' cm · šířka '+cm(Math.max(w,d))+' cm'}
 }
 const flat=q(z,.95)-q(z,.05);
 if(w>.48&&w<2.6&&d>.27&&d<1.6&&flat<Math.min(.08,d*.18)&&coverage(0,1)>=42)
  return {label:'Vodorovný útvar',evidence:cm(w)+' × '+cm(d)+' cm · 90 % bodů v pásu '+cm(flat)+' cm'};
 if(w>.32&&w<2.5&&height>.35&&height<2.6&&d<Math.min(.075,.18*w,.18*height)&&coverage(0,2)>=52)
  return {label:'Svislý panel?',evidence:cm(w)+' × '+cm(height)+' cm · hloubka '+cm(d)+' cm · '+coverage(0,2)+'/64 polí'};
 return null
}
function detectShapes(points,parts){
 const samples=parts.counts.map(()=>[]),seen=new Uint32Array(samples.length);
 for(let i=0;i<parts.labels.length;i++){
  const id=parts.labels[i],n=parts.counts[id];
  if(!id||n<180)continue;
  const sample=samples[id];
  if(seen[id]++<Math.floor(sample.length*n/Math.min(n,4096)))continue;
  sample.push([points[4*i],points[4*i+1],points[4*i+2]])
 }
 return samples.map((p,i)=>{
  if(/^(Podlaha|Strop|Stěna)/.test(parts.names[i]))return null;
  const hit=shape3D(p);if(!hit)return null;
  let seed=78191;
  const halves=[[],[]];
  for(const point of p){seed=(Math.imul(seed,1664525)+1013904223)>>>0;halves[seed>>>31].push(point)}
  return halves.every(set=>shape3D(set)?.label===hit.label)?hit:null
 })
}
