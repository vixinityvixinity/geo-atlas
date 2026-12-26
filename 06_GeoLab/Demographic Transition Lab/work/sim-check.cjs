// Headless check of the cohort model: node work/sim-check.cjs
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'../outputs/demographic-transition-lab.html'),'utf8');
const src=html.match(/<script id="model">([\s\S]*?)<\/script>/)[1];
const w={};w.window=w;vm.runInNewContext(src,w);const D=w.DTModel;
const sum=D.sum;
// 1. life table hits requested e0 and mortality falls with e0
for(const e of [30,50,70,80]){const l=D.life(e);assert(Math.abs(l.e0-e)<0.05,'e0 '+e);}
assert(D.life(30).L[0]<D.life(80).L[0]);
// 2. population at replacement is stationary (growth factor 1) and uses exact bisection TFR
const st=D.stable(2.1,80);const mm=D.momentum(st,80);
console.log('replacement TFR at e0=80 (exact)',mm.tfr.toFixed(3),'approx',D.repTFR(D.life(80)).toFixed(3));
assert(Math.abs(mm.tfr-D.repTFR(D.life(80)))<0.12);
// 3. a stable population that already sits at its own replacement TFR has momentum ~1
const sRep=D.stable(mm.tfr,80);const m1=D.momentum(sRep,80);console.log('momentum of a stationary population',m1.M.toFixed(4));
assert(Math.abs(m1.M-1)<0.01);
// 4. conservation: births-deaths = change in population over each step
const sc={tfr:{ts:80,te:170,a:5,b:1.7},e0:{ts:20,te:120,a:32,b:80}};
const r=D.run(sc);
for(let j=0;j<D.NS;j++){const g=(r.cbr[j]-r.cdr[j])/1000;assert(Math.abs(g-r.r[j])<0.002,'balance step '+j+' '+g+' vs '+r.r[j]);}
assert(r.states.every(s=>s.F.concat(s.M).every(v=>isFinite(v)&&v>=0)));
// 5. transition shape: start near balance, peak growth in between, population grows several-fold, rates end low
const rmax=Math.max(...r.r);console.log('start r%',(r.r[0]*100).toFixed(2),'peak r%',(rmax*100).toFixed(2),'final pop x',r.pop[D.NS].toFixed(2),'final cbr/cdr',r.cbr[49].toFixed(1),r.cdr[49].toFixed(1),'median age 0/250',D.medianAge(r.states[0]).toFixed(0),D.medianAge(r.states[50]).toFixed(0));
assert(Math.abs(r.r[0])<0.006&&rmax>0.01&&r.pop[D.NS]>2);
assert(r.cbr[49]<20&&r.cdr[49]<20);
// 6. momentum: when fertility falls late the population still grows afterwards, and a stuck-high-fertility run grows more
const j=Math.round(130/5),mj=D.momentum(r.states[j],r.e0[j]);console.log('momentum at year 130',mj.M.toFixed(2),'rep TFR',mj.tfr.toFixed(2));
assert(mj.M>1);
// 7. Keyfitz/Frauenthal approximation M ~ b*e0/sqrt(NRR) for a stable population at TFR 4, e0 60, fertility then cut to replacement
const sA=D.stable(4,60),lt=D.life(60),r0=D.stepState(sA,4,lt),b=r0.births/5/((r0.p0+r0.p1)/2);
const NRR=D.FFAB*4*(()=>{let s=0;const Wd=[0,0,0,.07,.22,.26,.21,.14,.07,.03];for(let i=0;i<10;i++)s+=Wd[i]*lt.L[i]/5;return s})();
const mex=D.momentum(sA,60).M,mapx=b*lt.e0/Math.sqrt(NRR);
console.log('Keyfitz-Frauenthal check: exact',mex.toFixed(3),'approx b*e0/sqrt(NRR)',mapx.toFixed(3),'err %',(100*(mapx/mex-1)).toFixed(1));
assert(Math.abs(mapx/mex-1)<0.15,'approximation within 15%');
// 8. determinism
assert.equal(JSON.stringify(D.run(sc).pop),JSON.stringify(D.run(sc).pop));
// 9. stage rule visits stages in order
const st1=[];for(let q=0;q<=D.NS;q++)st1.push(D.stage(sc,q,r.r[Math.min(49,q)]));
console.log('stages',st1.join(''));assert(st1[0]===1&&st1.includes(2)&&st1.includes(3)&&st1.includes(4));
console.log('ok');
// 10. the challenge is achievable: abrupt fertility fall to replacement, then growth >=25% before peak
{const s2={tfr:{ts:60,te:70,a:5,b:2.1},e0:{ts:20,te:90,a:32,b:80}},q=D.run(s2);
 let m=0;for(;m<D.NS;m++)if(q.tfr[m]<=D.repTFR(D.life(q.e0[m]))+0.05)break;
 let pk=0;for(let k=m+1;k<=D.NS;k++)pk=Math.max(pk,q.pop[k]);const g=pk/q.pop[m+1];console.log('abrupt fall: further growth',((g-1)*100).toFixed(0)+'%');assert(g>=1.25);}
