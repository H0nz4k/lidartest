function meshView(c,m){
 const ctx=c.getContext('2d'),v=m.vertices,lo=[Infinity,Infinity,Infinity],hi=lo.map(x=>-x);
 for(const p of v)p.forEach((x,j)=>{lo[j]=Math.min(lo[j],x);hi[j]=Math.max(hi[j],x)});
 const center=lo.map((x,j)=>(x+hi[j])/2);
 let yaw=0,tilt=.12,zoom=1,dx=0,dy=0,drag,frame,mode='solid',edges=false;
 function draw(){
  frame=0;
  const w=c.width,h=c.height,buf=ctx.createImageData(w,h),pixels=buf.data,z=new Float32Array(w*h).fill(-Infinity);
  const a=Math.cos(yaw),b=Math.sin(yaw),e=Math.cos(tilt),f=Math.sin(tilt);
  const p=v.map(t=>{
   const x=t[0]-center[0],y=t[1]-center[1],u=t[2]-center[2],d=x*b+y*a;
   return [x*a-y*b,-u*e-d*f,u*f-d*e];
  });
  let span=1e-8;
  for(const [x,y] of p)span=Math.max(span,Math.abs(x)/w,Math.abs(y)/h);
  const scale=.46*zoom/span;
  for(const t of p){t[0]=w*(.5+dx)+scale*t[0];t[1]=h*(.5+dy)+scale*t[1];t[2]*=scale}
  function put(x,y,d,r,g,b){
   if(x<0||x>=w||y<0||y>=h)return;
   const i=y*w+x;if(z[i]>d)return;
   z[i]=d;pixels[i*4]=r;pixels[i*4+1]=g;pixels[i*4+2]=b;pixels[i*4+3]=255;
  }
  m.faces.forEach(([i,j,k],id)=>{
   const [x,y,d]=p[i],q=p[j],t=p[k],u=q[0]-x,v=q[1]-y,l=q[2]-d,r=t[0]-x,s=t[1]-y,o=t[2]-d;
   const nz=u*s-v*r,nx=v*o-l*s,ny=l*r-u*o;
   if(Math.abs(nz)<1e-6)return;
   const light=.26+.74*Math.abs((-.4*nx-.5*ny+.77*nz)/Math.hypot(nx,ny,nz));
   const col=id>=m.supported?[255,162,52]:[100*light,236*light,214*light];
   const right=Math.min(w-1,Math.ceil(Math.max(x,q[0],t[0]))),bottom=Math.min(h-1,Math.ceil(Math.max(y,q[1],t[1])));
   const left=Math.max(0,Math.floor(Math.min(x,q[0],t[0]))),top=Math.max(0,Math.floor(Math.min(y,q[1],t[1])));
   for(let Y=top;Y<=bottom;Y++)for(let X=left;X<=right;X++){
    const A=((X-x)*s-(Y-y)*r)/nz,B=((Y-y)*u-(X-x)*v)/nz;
    if(A<0||B<0||A+B>1)continue;
    const g=mode==='wire'&&Math.min(A,B,1-A-B)<.045?.3:1;
    put(X,Y,d+A*l+B*o,col[0]*g,col[1]*g,col[2]*g);
   }
  });
  if(edges)for(const [i,j] of m.boundary){
   const [x,y,d]=p[i],t=p[j],n=Math.ceil(Math.hypot(t[0]-x,t[1]-y))||1;
   for(let a=0;a<=n;a++)for(let k=0;k<4;k++)put(Math.round(x+(t[0]-x)*a/n)+(k%2),Math.round(y+(t[1]-y)*a/n)+(k>>1),d+2+(t[2]-d)*a/n,255,109,141);
  }
  ctx.putImageData(buf,0,0);
 }
 function update(){if(!frame)frame=requestAnimationFrame(draw)}
 c.onpointerdown=o=>{drag=[o.clientX,o.clientY];c.setPointerCapture(o.pointerId)};
 c.onlostpointercapture=()=>drag=null;
 c.onpointermove=o=>{
  if(!drag)return;
  const x=o.clientX-drag[0],y=o.clientY-drag[1];
  if(o.shiftKey){dx+=x/c.clientWidth;dy+=y/c.clientHeight}else{yaw+=x*.01;tilt+=y*.01}
  drag=[o.clientX,o.clientY];update();
 };
 c.onwheel=o=>{o.preventDefault();zoom=Math.max(.4,Math.min(6,zoom*Math.exp(-o.deltaY*.001)));update()};
 draw();
 return (action,value)=>{
  if(action==='home'){yaw=0;tilt=.12;dx=dy=0;zoom=1}
  if(action==='mode')mode=value;
  if(action==='edges')edges=value;
  if(action==='zoom')zoom=Math.max(.4,Math.min(6,zoom*value));
  if(action==='angle'){yaw=value;tilt=.15}
  update();
 };
}
