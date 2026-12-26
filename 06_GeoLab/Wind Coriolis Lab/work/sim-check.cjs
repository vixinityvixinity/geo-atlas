// Physics checks (plain node): node work/sim-check.cjs
const fs=require('fs'),path=require('path');
const h=fs.readFileSync(path.join(__dirname,'../outputs/wind-coriolis-lab.html'),'utf8');
const src=h.split('/*PHYS*/')[1].split('/*ENDPHYS*/')[0];
const P=new Function(src+';return {wind,coriolis,pressureGrad,OMEGA};')();
let bad=0;const ok=(c,m)=>{console.log((c?'ok   ':'FAIL ')+m);if(!c)bad++;};
const L=[{x:1500,y:1000,a:-12,s:400}];
const pt=(dx,dy)=>[1500+dx,1000+dy];
// east of low, NH, low friction: geostrophic -> wind to north (counterclockwise)
let f=P.coriolis(45,1),w=P.wind(L,...pt(400,0),f,1e-6);
ok(w.v>0&&Math.abs(w.u)<0.1*Math.abs(w.v),'NH low: counterclockwise, along isobars (north of east side)');
f=P.coriolis(-45,1);w=P.wind(L,...pt(400,0),f,1e-6);ok(w.v<0,'SH low: clockwise');
// geostrophic speed = |G|/f
f=P.coriolis(45,1);w=P.wind(L,...pt(400,0),f,1e-6);const G=Math.hypot(w.Gx,w.Gy);ok(Math.abs(Math.hypot(w.u,w.v)-G/f)/(G/f)<.01,'low-friction speed equals |G|/f');
// friction angle atan(k/f)
const k=f*0.5;w=P.wind(L,...pt(400,0),f,k);const s=Math.hypot(w.u,w.v);const ang=Math.asin((w.u*w.Gx+w.v*w.Gy)/(G*s))*180/Math.PI;
ok(Math.abs(ang-Math.atan(0.5)*180/Math.PI)<.01,'cross-isobar angle = atan(k/f) = '+ang.toFixed(2)+' deg');
// inflow toward low with friction
ok(w.u*(-1)>0,'friction gives inflow toward low (east side u<0)');
// force balance residual
const r=Math.hypot(w.Gx+w.cx+w.fx,w.Gy+w.cy+w.fy);ok(r<1e-12,'forces sum to zero');
// equator: no turning
w=P.wind(L,...pt(400,0),0,1e-4);ok(Math.abs(w.v)<1e-9&&w.u<0,'equator: wind straight down gradient');
// Coriolis deflects right in NH: wind eastward -> Coriolis acc southward
process.exit(bad?1:0);
