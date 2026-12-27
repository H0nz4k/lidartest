// Orthographic projection matches the station shader. Lower camera depth wins.
// Build the depth buffer from full-resolution data, not the WebGL sample.
function editPoints(views,masks,groups,cam,tool,op,xy,stamp,depth,show){
 const {w,h,yaw,tilt,px,py,scale,center}=cam;
 if(w*h>12000000||!w||!h)throw Error('Zmenši okno náhledu.');
 const C=Math.cos(yaw),S=Math.sin(yaw),U=Math.cos(tilt),V=Math.sin(tilt);
 const bw=Math.ceil(w/3),bh=Math.ceil(h/3),zbuf=new Float32Array(bw*bh).fill(Infinity);
 const click=tool==='pick',hits=[];
 let key=0,nearest=Infinity,dist=Infinity;
 function scan(second){
  views.forEach((p,v)=>{
   const mask=masks[v],out=hits[v];
   for(let i=0;i<p.length;i+=3){
    const j=i/3,bit=1<<(j&7);
    if(!show&&!(mask[j>>3]&bit))continue;
    const x=p[i]-center[0],y=p[i+1]-center[1],z=p[i+2]-center[2],b=y*C-x*S;
    const u=w/2+scale*(x*C+y*S+px),t=h/2-scale*(z*U+b*V+py),d=b*U-z*V;
    if(u<0||u>=w||t<0||t>=h||Math.abs(d)>2048)continue;
    const k=Math.floor(t/3)*bw+Math.floor(u/3);
    if(!second){if(d<zbuf[k])zbuf[k]=d;continue}
    if(click){
     const ds=(u-xy[0])**2+(t-xy[1])**2;
     if(ds>64||d>zbuf[k]+.002)continue;
     if(ds<dist-1||ds<=dist+1&&d<nearest){
      dist=Math.min(ds,dist);nearest=d;key=groups?.[v]?.[j]||0;
     }
    }else if(stamp[Math.floor(t)*w+Math.floor(u)]&&d<=zbuf[k]+depth+1e-6)out[j>>3]|=bit;
   }
  });
 }
 scan(false);masks.forEach(m=>hits.push(new Uint8Array(m.length)));scan(true);
 if(click&&!key)throw Error('Tady není jednoznačná část. Zkus jiný bod, štětec nebo laso.');
 let touched=0,changed=false;
 const next=masks.map((m,v)=>{
  if(click)groups[v].forEach((g,i)=>{if(g===key)hits[v][i>>3]|=1<<(i&7)});
  return m.map((x,i)=>{
   const y=hits[v][i],n=op==='add'?x|y:op==='remove'?x&~y:y;
   if(y)touched++;if(n!==x)changed=true;return n;
  });
 });
 if(!touched)throw Error('Tah nezasáhl žádný viditelný bod.');
 return {next,changed,key};
}
function selectionGroups(views,step,prior,sizes){
 const r=surfaces(views,step);
 if(r.weak)throw Error('Slabá hlavní plocha.');
 return r.labels.map((a,v)=>{
  let j=0;
  const g=new Uint8Array(sizes[v]);
  for(let i=0;i<g.length;i++)if(prior[v][i>>3]&(1<<(i&7))){
   const side=r.sideLabels[v][j];
   g[i]=side?side+32:a[j];j++;
  }
  if(j!==a.length)throw Error('Výřez se změnil.');
  return g;
 });
}
