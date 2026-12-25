// Model checks: node work/sim-check.cjs
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(__dirname+'/../outputs/longshore-drift-lab.html','utf8');
const src=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]).find(x=>x.includes('class LongshoreModel'));
const w={};w.window=w;vm.runInNewContext(src,w);const M=w.LongshoreModel;
function run(o,groynes,years){const m=new M(o);for(const g of groynes)m.addGroyne(g[0],g[1]);const dt=0.05;for(let t=0;t<years;t+=dt)m.step(dt);return m}
// straight beach under oblique waves stays straight, flux = Q0 sin2a
let m=run({angle:20},[],20);assert(Math.max(...m.y.map(Math.abs))<1e-9,'straight stays straight');
// groyne: accretion updrift, erosion downdrift, mass budget closes
m=run({angle:20},[[1000,60]],6);const f=m.faceOf(m.groynes[0]);
assert(m.y[f-1]>2,'updrift gains '+m.y[f-1]);assert(m.y[f]<-2,'downdrift loses '+m.y[f]);
const s=m.stats();console.log('gain',s.gain.toFixed(0),'loss',s.loss.toFixed(0),'budget err',s.err.toExponential(2));
assert(s.err<1e-9,'budget closes');assert(isFinite(s.gain));
// mirror symmetry: negative angle reverses sides
const m2=run({angle:-20},[[1000,60]],6);assert(m2.y[f]>2&&m2.y[f-1]<-2,'mirror');
for(let i=0;i<m.n;i++)assert(Math.abs(m.y[i]-m2.y[m.n-1-i])<1e-6,'mirror symmetric');
// pelnard-considere: accretion at groyne ~ analytic for a long groyne, early time (semi-infinite diffusion)
const a=20*Math.PI/180,eps=2*m.Q0*Math.cos(2*a)/m.D;const t=2;const mm=run({angle:20},[[1000,500]],t);
// shoreline at the groyne: y = tan(a)*2*sqrt(eps t/pi)
const an=Math.tan(a)*2*Math.sqrt(eps*t/Math.PI);console.log('groyne face y',mm.y[mm.faceOf(mm.groynes[0])-1].toFixed(2),'analytic',an.toFixed(2));
assert(Math.abs(mm.y[mm.faceOf(mm.groynes[0])-1]-an)/an<0.15,'matches diffusion solution');
// bypass: long run lets sand through
const lg=run({angle:20},[[1000,25]],25);assert(lg.stats().expect>0);
console.log('ok');
