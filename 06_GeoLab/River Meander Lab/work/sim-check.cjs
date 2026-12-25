// Headless check of the meander model: node work/sim-check.cjs
const fs=require('fs'),vm=require('vm');
const html=fs.readFileSync('outputs/river-meander-lab.html','utf8');
const src=html.match(/<script>([\s\S]*)<\/script>/)[1];
const w={document:{getElementById:()=>null}};w.window=w;vm.runInNewContext(src,w);
const M=w.MeanderModel;const assert=require('assert');
function run(o,steps){const m=new M(o);for(let i=0;i<steps;i++)m.step(0.03);return m;}
const a=new M({amp:2,seed:7});const s0=a.sinuosity();
const b=run({amp:2,seed:7,cutoff:false},2200);
console.log('sin start',s0.toFixed(3),'after 2200 steps',b.sinuosity().toFixed(3),'t',b.t.toFixed(0));
assert(b.sinuosity()>s0*1.05,'sinuosity grows');
const c=run({amp:2,seed:7,cutoff:true},5000);
console.log('with cutoff: sin',c.sinuosity().toFixed(3),'cuts',c.cuts,'pts',c.pts.length);
assert(c.cuts>=1,'oxbow forms');
assert(c.pts.every(p=>isFinite(p.x)&&isFinite(p.y)));
// straight river stays straight
const s=run({amp:0.0001,seed:1},500);assert(s.sinuosity()<1.05);
// determinism
assert.equal(run({seed:3},300).sinuosity(),run({seed:3},300).sinuosity());
// ends pinned
assert.equal(c.pts[0].x,0);assert(c.pts.at(-1).x<=110+1e-9);
// no-memory vs memory: downstream skew -> bend apex shifts downstream
function apexShift(mem){const m=new M({amp:2,seed:7,cutoff:false,mem});const y0=m.pts.map(p=>p.y);const x0=(()=>{let b=0,i0=0;m.pts.forEach((p,i)=>{if(Math.abs(p.y-30/2*0-12)>b){b=Math.abs(p.y-12);i0=i}});return m.pts[i0].x})();
 for(let i=0;i<1500;i++)m.step(0.03);let b=0,i0=0;m.pts.forEach((p,i)=>{if(Math.abs(p.y-12)>b){b=Math.abs(p.y-12);i0=i}});return m.pts[i0].x-x0;}
console.log('apex shift mem12',apexShift(12).toFixed(2));
console.log('OK');
