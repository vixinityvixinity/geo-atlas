// Browser check: node work/check.cjs  (needs playwright; run from the lab folder)
const {chromium}=require('playwright');const path=require('path');const assert=require('assert');
(async()=>{
 const b=await chromium.launch();
 for(const [name,vp,mobile] of [['phone',{width:390,height:844},true],['desktop',{width:1280,height:800},false],['small-window',{width:640,height:480},false]]){
  const ctx=await b.newContext({viewport:vp,deviceScaleFactor:1,hasTouch:mobile,isMobile:mobile});
  const pg=await ctx.newPage();const errs=[];pg.on('pageerror',e=>errs.push(e.message));pg.on('console',m=>m.type()==='error'&&errs.push(m.text()));
  await pg.goto('file://'+path.resolve(__dirname,'../outputs/demographic-transition-lab.html'));
  assert(!await pg.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),name+' horizontal overflow');
  // drag the fertility end handle left by 40 px and down: ramp end year and level change
  const h=await pg.$('#h-tfrB');const bb=await h.boundingBox();
  const before=await h.getAttribute('aria-valuetext');
  await pg.mouse.move(bb.x+22,bb.y+22);await pg.mouse.down();await pg.mouse.move(bb.x-18,bb.y+50,{steps:6});await pg.mouse.up();
  const after=await h.getAttribute('aria-valuetext');assert(before!==after,name+' handle did not move: '+after);
  // keyboard on a handle
  await pg.focus('#h-e0B');const k0=await pg.getAttribute('#h-e0B','aria-valuenow');await pg.keyboard.press('ArrowDown');assert((await pg.getAttribute('#h-e0B','aria-valuenow'))!==k0,name+' key');
  // playhead: click near the middle of the timeline
  await (await pg.$('#time')).scrollIntoViewIfNeeded();const tb=await (await pg.$('#time')).boundingBox();await pg.mouse.click(tb.x+tb.width*0.62,tb.y+tb.height*0.9);
  const y=await pg.textContent('#yr');assert(/year (1\d\d)/.test(y),name+' playhead '+y);
  // play runs to the end
  await pg.click('#play');await pg.waitForFunction(()=>document.getElementById('play').textContent==='Play',null,{timeout:30000});
  assert((await pg.textContent('#yr')).includes('250'),name+' end');
  // preset resets and challenge text exists
  await pg.click('.gl-grip');await pg.waitForTimeout(600);await pg.click('[data-preset=fast]');assert((await pg.textContent('#chal')).length>5);
  const over=await pg.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1);assert(!over,name+' overflow after');
  assert(!errs.length,errs.join('|'));
  const sizes=await pg.$$eval('button,.h',els=>els.map(e=>[e.getBoundingClientRect().width,e.getBoundingClientRect().height]));
  assert(sizes.every(([w,hh])=>hh>=43&&w>=43||0),name+' touch targets '+JSON.stringify(sizes.filter(([w,hh])=>hh<43||w<43)));
  await pg.click('[data-preset=europe]');await pg.click('.gl-grip');await pg.waitForTimeout(600);await pg.mouse.click(20,20).catch(()=>{});
  await pg.screenshot({path:`work/dt-${name}.png`,fullPage:true});
  console.log(name,'ok',await pg.textContent('#chal'));
  await ctx.close();
 }
 await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
