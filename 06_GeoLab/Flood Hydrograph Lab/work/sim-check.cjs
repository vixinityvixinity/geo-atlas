// Model-only checks. Usage: node work/sim-check.cjs
const fs=require('fs'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'../outputs/flood-hydrograph-lab.html'),'utf8');
const src=html.split('/*MODEL*/')[1].split('/*END MODEL*/')[0];
const MODEL=new Function(src+';return MODEL;')();
let bad=0;const ok=(c,m)=>{console.log((c?'ok   ':'FAIL ')+m);if(!c)bad++;};
const base={e:2,u:.25,i:12,d:6};
const r=MODEL.run(base);
ok(Math.abs(r.vol/r.volExpected-1)<1e-6,`volume conserved (${(r.vol/r.volExpected).toFixed(8)})`);
// single pulse limit: tiny dt, single pulse -> peak should approach 0.2083*A*Q/Tp
const s=MODEL.run({e:2,u:.9,i:900,d:0.1},0.002);
ok(Math.abs(s.peak/s.qpFormula-1)<0.05,`peak ~ 484 formula for single pulse (${s.peak.toFixed(2)} vs ${s.qpFormula.toFixed(2)})`);
// monotonic effects
const f=(o)=>MODEL.run({...base,...o});
ok(f({u:.9}).peak>f({u:.1}).peak,'more urban -> higher peak');
ok(f({u:.9}).d.lag<f({u:.1}).d.lag,'more urban -> shorter lag');
ok(f({e:5}).d.lag>f({e:1}).d.lag,'longer basin -> longer lag');
ok(f({e:5}).peak<f({e:1}).peak,'longer basin -> lower peak');
ok(f({i:30}).peak>f({i:10}).peak,'more rain -> higher peak');
ok(f({i:2,d:1}).Q===0,'light rain -> no runoff (below initial abstraction)');
ok(f({i:30}).Q/f({i:30}).P>f({i:10}).Q/f({i:10}).P,'runoff ratio rises with rain depth');
let worst=0;for(const e of[.8,2,6])for(const u of[0,.5,1])for(const i of[5,20,40])for(const d of[1,6,24]){if(i*d>300)continue;const q=MODEL.run({e,u,i,d});if(q.volExpected>0)worst=Math.max(worst,Math.abs(q.vol/q.volExpected-1));}
ok(worst<1e-6,`volume conserved over parameter grid (worst ${worst.toExponential(1)})`);
// CN known value: P=100mm CN=75 -> S=84.67, Ia=16.93, Q=(83.07)^2/(83.07+84.67)=41.14
ok(Math.abs(MODEL.runoffDepth(100,75)-41.14)<0.05,`CN75, P100 -> ${MODEL.runoffDepth(100,75).toFixed(2)} mm (hand calc 41.14)`);
console.log('base: peak',r.peak.toFixed(1),'m3/s Q',r.Q.toFixed(1),'mm lag',r.d.lag.toFixed(2),'h');
process.exit(bad?1:0);
