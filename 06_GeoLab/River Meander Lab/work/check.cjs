// Browser check: node work/check.cjs  (needs playwright)
const {chromium}=require('playwright');const path=require('path');const assert=require('assert');
(async()=>{
 const b=await chromium.launch();
 for(const [name,vp,mobile] of [['phone',{width:390,height:844},true],['desktop',{width:1280,height:800},false]]){
  const ctx=await b.newContext({viewport:vp,deviceScaleFactor:1,hasTouch:mobile,isMobile:mobile});
  const pg=await ctx.newPage();const errs=[];pg.on('pageerror',e=>errs.push(e.message));pg.on('console',m=>m.type()==='error'&&errs.push(m.text()));
  await pg.goto('file://'+path.resolve('outputs/river-meander-lab.html'));
  await pg.fill('#speed','12').catch(()=>{});await pg.$eval('#speed',e=>{e.value=12;e.dispatchEvent(new Event('input'))});
  await pg.waitForTimeout(14000);
  const sin=+await pg.textContent('#m-sin');
  const over=await pg.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
  assert(sin>=1.0,name+' sinuosity '+sin);assert(!over,name+' horizontal overflow');assert(!errs.length,errs.join('|'));
  await pg.click('#play');assert.equal(await pg.textContent('#play'),'Play');
  await pg.screenshot({path:`work/meander-${name}.png`,fullPage:true});
  console.log(name,'sinuosity',sin,'oxbows',await pg.textContent('#m-ox'));
  const sizes=await pg.$$eval('button,input[type=range]',els=>els.map(e=>e.getBoundingClientRect().height));
  assert(sizes.every(h=>h>=43),'touch targets '+sizes);
  await ctx.close();
 }
 await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
