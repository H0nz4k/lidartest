const assert=require("node:assert/strict");
const g=require("../web/geometry.js");
const cal={thetaSign:1,thetaZero:0,pivot:[0,0,0]};
function near(a,b){assert(Math.abs(a-b)<1e-8)}
let p=g.xyz([0,2000,235],0,cal);near(p[0],2);near(p[1],0);near(p[2],0);assert.equal(p[3],235);
p=g.xyz([0,1000,1],90,cal);near(p[0],0);near(p[1],1);
p=g.xyz([9000,2000,1],35,cal);near(p[2],2);
p=g.xyz([27000,2000,1],0,cal);near(p[2],-2);
p=g.xyz([0,1000,1],90,{thetaSign:1,thetaZero:0,pivot:[.1,.2,.3]});
near(p[0],-.2);near(p[1],1.1);near(p[2],.3);
p=g.xyz([9000,1000,1],0,{thetaSign:-1,thetaZero:0,pivot:[0,0,0]});near(p[2],-1);
const demo=g.demo();assert(demo.length>10000);assert(demo.every(p=>p.every(Number.isFinite)));
const ply=g.ply([[1,2,3,200]]);assert(ply.includes("element vertex 1"));assert(ply.includes("1.00000 2.00000 3.00000 200"));
console.log("PASS: XYZ axes, offsets, calibration, demo and PLY");
