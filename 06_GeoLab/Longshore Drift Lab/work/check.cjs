// Browser check: node work/check.cjs (needs playwright)
const {chromium}=require('playwright');const path=require('path');const assert=require('assert');
(async()=>{
 const b=await chromium.launch();
 for(const [name,vp,mobile] of [['phone',{width:390,height:844},true],['desktop',{width:1280,height:800},false],['small',{width:560,height:420},false]]){
  const ctx=await b.newContext({viewport:vp,deviceScaleFactor:1,hasTouch:mobile,isMobile:mobile});
  const pg=await ctx.newPage();const errs=[];pg.on('pageerror',e=>errs.push(e.message));pg.on('console',m=>m.type()==='error'&&errs.push(m.text()));
  await pg.goto('file://'+path.resolve(__dirname,'../outputs/longshore-drift-lab.html'));
  await pg.$eval('#c',e=>e.scrollIntoView({block:'center'}));await pg.waitForTimeout(100);
  const box=await pg.$eval('#c',e=>{const r=e.getBoundingClientRect();return{x:r.x,y:r.y,w:r.width,h:r.height}});
  assert(box.h>=150,name+' stage height '+box.h);
  // tap shore near the left third to add a groyne
  const geo=await pg.evaluate(()=>{const c=document.getElementById('c');return{base:c.getBoundingClientRect().height*0.62}});
  await pg.mouse.click(box.x+box.w*0.5,box.y+geo.base+20);
  assert.equal(await pg.evaluate(()=>LongshoreLab.m.groynes.length),1,name+' groyne added');
  await pg.$eval('#speed',e=>{e.value=4;e.dispatchEvent(new Event('input'))});
  await pg.waitForTimeout(6000);
  const st=await pg.evaluate(()=>LongshoreLab.m.stats());
  assert(st.gain>1000&&st.loss>1000,name+' gain/loss '+JSON.stringify(st));assert(st.err<1e-6,'budget');
  const over=await pg.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1);assert(!over,name+' overflow');
  // drag wave handle
  const hp=await pg.evaluate(()=>{const c=document.getElementById('c').getBoundingClientRect();const cy=Math.max(c.height*0.22,50),R=Math.min(c.height*0.26,90);const a=LongshoreLab.m.angle*Math.PI/180;return{x:c.width/2-Math.sin(a)*R/2,y:cy-Math.cos(a)*R/2}});
  await pg.mouse.move(box.x+hp.x,box.y+hp.y);await pg.mouse.down();await pg.mouse.move(box.x+hp.x+60,box.y+hp.y,{steps:5});await pg.mouse.up();
  const ang=await pg.evaluate(()=>LongshoreLab.m.angle);assert(ang<20,name+' angle after drag '+ang);
  await pg.evaluate(()=>document.getElementById('play').click());assert.equal(await pg.textContent('#play'),'Play');
  await pg.click('.gl-grip');await pg.waitForTimeout(700);const sizes=await pg.$$eval('button,input[type=range]',els=>els.filter(e=>e.getBoundingClientRect().height>0).map(e=>e.getBoundingClientRect().height));assert(sizes.length>=5&&sizes.every(h=>h>=43),'touch '+sizes);
  assert(!errs.length,errs.join('|'));
  await pg.screenshot({path:path.resolve(__dirname,`longshore-${name}.png`)});
  console.log(name,'ok gain',st.gain|0,'loss',st.loss|0,'angle',ang);
  await ctx.close();
 }
 await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
