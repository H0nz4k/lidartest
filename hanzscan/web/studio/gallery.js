/* Small automatic previews. No second request for the full PLY. */
window.scanGallery=function(id,points){
  const grid=document.getElementById("projections"),link=document.getElementById("inspect");
  grid.replaceChildren();
  link.href="/studio#"+id;
  if(!points.length)return;
  const range=points.filter((_,i)=>i%20===0).map(p=>Math.max(...p.slice(0,3).map(Math.abs))).sort((a,b)=>a-b);
  const radius=Math.max(.15,range[Math.floor(range.length*.995)]||1);
  for(const [key,title,axis,sign] of [
    ["top","Půdorys",2,1],["front","Zepředu",1,-1],["right","Zprava",0,1],
    ["back","Zezadu",1,1],["left","Zleva",0,-1],["density","Hustota shora",2,1]]){
    const a=document.createElement("a"),canvas=document.createElement("canvas");
    a.href=link.href+"/"+key;a.target="_blank";a.rel="noopener";a.textContent=title;
    const w=canvas.width=480,h=canvas.height=320,k=(h-10)/(2*radius);
    const ctx=canvas.getContext("2d"),im=ctx.createImageData(w,h),counts=new Uint32Array(w*h);
    for(const [x,y,z] of points){
      if((axis===0&&sign*x<0)||(axis===1&&sign*y<0))continue;
      const u=axis===2?x:axis===1?-sign*x:sign*y,v=axis===2?y:z;
      const X=Math.floor(w/2+u*k),Y=Math.floor(h/2-v*k);
      if(X>=0&&X<w&&Y>=0&&Y<h)counts[Y*w+X]++;
    }
    for(let i=0;i<counts.length;i++)if(counts[i]){
      const t=Math.min(1,Math.log2(1+counts[i])/5);
      im.data.set(key==="density"?[60+195*t,100+110*t,245-170*t,255]:[75+170*t,204+45*t,212-32*t,255],i*4);
    }
    ctx.putImageData(im,0,0);a.append(canvas);grid.append(a);
  }
};
