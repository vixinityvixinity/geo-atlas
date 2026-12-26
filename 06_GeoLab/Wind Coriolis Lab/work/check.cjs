// Browser check: node work/check.cjs  (needs playwright; NODE_PATH may be required)
const {chromium}=require('playwright'),path=require('path');
(async()=>{const b=await chromium.launch();let bad=0;
for(const [n,v] of [['desktop',{width:1200,height:760}],['phone',{width:390,height:780}],['small',{width:620,height:420}],['sq',{width:420,height:420}]]){
 const p=await b.newPage({viewport:v,deviceScaleFactor:1});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>m.type()==='error'&&errs.push(m.text()));
 await p.goto('file://'+path.join(__dirname,'../outputs/wind-coriolis-lab.html'));await p.waitForTimeout(600);
 await p.click('#chips button:nth-child(3)');await p.waitForTimeout(1500);
 const ov=await p.evaluate(()=>({sw:document.documentElement.scrollWidth,cw:innerWidth,S:window.__lab.S.fric}));
 await p.locator('canvas').scrollIntoViewIfNeeded();await p.waitForTimeout(100);
 const box=await p.locator('canvas').boundingBox();
 // drag latitude handle below equator
 const lx=box.x+box.width-62/2-8, ly=box.y+8+(box.height-54-16)*(1-(45+90)/180);
 await p.mouse.move(lx,ly);await p.mouse.down();await p.mouse.move(lx,ly+(box.height-70)*.45,{steps:6});await p.mouse.up();
 const lat=await p.evaluate(()=>window.__lab.S.lat);
 await p.screenshot({path:path.join(__dirname,n+'.png')});
 const ok=ov.sw<=ov.cw+1&&lat<0&&!errs.length;if(!ok)bad++;
 console.log(n,ok?'ok':'FAIL',JSON.stringify({ov,lat:lat.toFixed(1),errs}));}
await b.close();process.exit(bad?1:0);})();
