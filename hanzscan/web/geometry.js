(function(root){
  "use strict";
  const rad = Math.PI/180;
  function xyz(point,yawDeg,cal){
    const t=(cal.thetaSign*point[0]/100+cal.thetaZero)*rad, yaw=yawDeg*rad, r=point[1]/1000;
    const radial=r*Math.cos(t)+cal.pivot[0], tangent=cal.pivot[1];
    return [radial*Math.cos(yaw)-tangent*Math.sin(yaw),
            radial*Math.sin(yaw)+tangent*Math.cos(yaw),
            r*Math.sin(t)+cal.pivot[2],point[2]];
  }
  function ply(points){
    return ["ply","format ascii 1.0","comment HanzScan coordinate units: metres",
      "element vertex "+points.length,"property float x","property float y","property float z",
      "property uchar intensity","end_header",
      ...points.map(p=>p.slice(0,3).map(v=>v.toFixed(5)).join(" ")+" "+p[3]),""].join("\n");
  }
  function demo(){
    const cloud=[];
    for(let yaw=0;yaw<180;yaw+=2){
      for(let t=0;t<360;t+=2){
        const d=xyz([t*100,1000,0],yaw,{thetaSign:1,thetaZero:0,pivot:[0,0,0]});
        const r=Math.min(3/Math.max(Math.abs(d[0]),1e-8),2.6/Math.max(Math.abs(d[1]),1e-8),
          (d[2]>0?1.8:1.1)/Math.max(Math.abs(d[2]),1e-8));
        cloud.push([r*d[0],r*d[1],r*d[2],180]);
      }
    }
    return cloud;
  }
  const api={xyz,ply,demo};
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
  else root.HanzGeometry=api;
})(typeof window!=="undefined"?window:this);
