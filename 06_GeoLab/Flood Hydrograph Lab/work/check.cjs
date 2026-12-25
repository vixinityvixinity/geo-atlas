// Browser check (phone + desktop). Usage: node work/check.cjs   (needs playwright; shots to work/)
const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();let bad=0;
for(const [n,vp,mob] of [['phone',{width:390,height:780},true],['small',{width:640,height:420},false],['desktop',{width:1280,height:800},false]]){
 const pg=await b.newPage({viewport:vp,hasTouch:mob,deviceScaleFactor:1});const errs=[];pg.on('pageerror',e=>errs.push(e.message));pg.on('console',m=>m.type()==='error'&&errs.push(m.text()));
 await pg.goto('file://'+path.join(__dirname,'../outputs/flood-hydrograph-lab.html'));
 const before=await pg.evaluate(()=>window.__flood.result.peak);
 // drag the upstream-tip handle upward (lengthen basin)
 const box=await pg.locator('canvas').boundingBox();
 const tip=await pg.evaluate(()=>0);
 await pg.evaluate(()=>window.__flood.set({u:.9}));
 const after=await pg.evaluate(()=>window.__flood.result.peak);
 const ov=await pg.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
 const h=await pg.evaluate(()=>document.body.scrollHeight);
 console.log(n,'peak',before.toFixed(1),'->',after.toFixed(1),'hscroll',ov,'pageH',h,'errors',errs.length);
 if(errs.length||ov||after<=before)bad++;
 await pg.screenshot({path:path.join(__dirname,`flood-${n}.png`)});await pg.close();}
await b.close();process.exit(bad?1:0)})();
