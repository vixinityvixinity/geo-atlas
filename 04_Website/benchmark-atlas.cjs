const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');

const sizes = [71,200,500,1000,1900,5000];
const devices = [
  ['desktop',{viewport:{width:1440,height:900},deviceScaleFactor:1}],
  ['mobile',{viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:3}]
];
const html = path.resolve(process.argv[2] || path.join(__dirname,'dist','index.html'));
const samples = Number(process.env.ATLAS_BENCH_RUNS || 3);
const percentile = (series,p) => {
  const sorted = [...series].sort((a,b)=>a-b);
  return sorted[Math.ceil(sorted.length*p)-1];
};
const round = n => Math.round(n*100)/100;

async function trial(page, count) {
  await page.waitForFunction(() => !raf);
  return page.evaluate(async count => {
    const fixture=structuredClone(original);
    const branches=fixture.clusters.filter(c=>!c.parent_cluster);
    const first=fixture.concepts.length;
    const added=count-first;
    const strengths=[null,0,.2,.5,.8,1];
    for (let i=0;i<added;i++) {
      const id='BENCH-'+i;
      const branch=branches[i%branches.length];
      fixture.concepts.push({id,label:{en:'Synthetic topic '+i,th:'หัวข้อ '+i},type:'concept'});
      fixture.spatial_memberships.push({concept_id:id,cluster_id:branch.id,placement:'primary'});
      fixture.navigation.push({parent:branch.anchor,child:id});
      for (const offset of [1,7,31]) {
        const source=i>=offset ? 'BENCH-'+(i-offset) : branches[(i+offset)%branches.length].anchor;
        fixture.relationships.push({
          id:'BENCH-R-'+i+'-'+offset, from:source,to:id,type:'modulates',
          visibility:'provisional',scientific_status:'pending',strength:strengths[(offset+i)%strengths.length]
        });
      }
    }
    const settle=()=>new Promise(resolve=>requestAnimationFrame(resolve));
    const start=performance.now();
    showProvisional=true;
    install(fixture);
    const installed=performance.now();
    await settle();
    const ready=performance.now();
    const target=sceneNodes.get(added ? 'BENCH-'+Math.floor(added/2) : 'G000015');
    const home=[target.hx,target.hy];
    const graphSize=nodes.length;
    const farCount=visibleCount;
    let maxShown=0;
    async function gesture(steps) {
      const draw=[], intervals=[];
      let previous=await settle();
      for (let i=0;i<steps;i++) {
        camera.x+=2/camera.z;
        if (i%5===0) zoomAt(1.015,W*.55,H*.42);
        invalidate();
        const now=await settle();
        intervals.push(now-previous);
        draw.push(renderMs);
        maxShown=Math.max(maxShown,visibleCount);
        previous=now;
      }
      return {draw,intervals};
    }
    const far=await gesture(20);
    camera.x=target.x;
    camera.y=target.y;
    camera.z=2.5;
    invalidate();
    await settle();
    const nearCount=visibleCount;
    const includesTarget=paintedNodes.includes(target);
    const near=await gesture(20);
    const stable=home[0]===target.x && home[1]===target.y;
    const noLabelOverlap=typeof labelHits==='undefined' || labelHits.every(({box:a},i)=>
      labelHits.slice(i+1).every(({box:b})=> a.x+a.w<=b.x || b.x+b.w<=a.x || a.y+a.h<=b.y || b.y+b.h<=a.y));
    return {count:graphSize,farCount,nearCount,maxShown,includesTarget,stable,noLabelOverlap,
      relationships:fixture.relationships.length,installMs:installed-start,readyMs:ready-start,far,near};
  }, count);
}

(async () => {
  assert.ok(Number.isInteger(samples) && samples>0,'ATLAS_BENCH_RUNS must be a positive integer');
  const browser=await chromium.launch({executablePath:process.env.ATLAS_CHROME || undefined});
  const rows=[];
  try {
    for (const [device,settings] of devices) {
      const page=await browser.newPage(settings);
      const errors=[];
      page.on('pageerror',error=>errors.push(error.message));
      for (const count of sizes) {
        const trials=[];
        for (let i=0;i<samples;i++) {
          await page.goto(pathToFileURL(html).href);
          const result=await trial(page,count);
          assert.equal(result.count,count);
          assert.ok(result.includesTarget && result.stable && result.noLabelOverlap);
          assert.ok(result.maxShown<=520);
          trials.push(result);
        }
        if (process.env.ATLAS_BENCH_SCREENSHOTS && [71,5000].includes(count)) {
          const prefix=path.join(process.env.ATLAS_BENCH_SCREENSHOTS,device+'-'+count);
          await page.screenshot({path:prefix+'-detail.png'});
          await page.evaluate(()=>go(null));
          await page.waitForFunction(()=>!raf);
          await page.screenshot({path:prefix+'-overview.png'});
        }
        const {farCount,nearCount,relationships}=trials[0];
        const ms = (key,p) => round(percentile(trials.map(t=>t[key]),p));
        const p95 = (scope,metric) => round(percentile(trials.flatMap(t=>t[scope][metric]),.95));
        rows.push({device,count,relationships,farCount,nearCount,installMedian:ms('installMs',.5),
          readyMedian:ms('readyMs',.5),farDrawP95:p95('far','draw'),nearDrawP95:p95('near','draw'),
          farFrameP95:p95('far','intervals'),nearFrameP95:p95('near','intervals')});
      }
      assert.deepEqual(errors,[]);
      await page.close();
    }
    const report={browser:browser.version(),node:process.version,platform:process.platform,
      cpu:require('node:os').cpus()[0].model,trials:samples,devices:Object.fromEntries(devices),rows};
    if (process.env.ATLAS_BENCH_JSON) fs.writeFileSync(process.env.ATLAS_BENCH_JSON,JSON.stringify(report,null,2)+'\n');
    console.table(rows);
  } finally {
    await browser.close();
  }
})().catch(error=>{console.error(error);process.exitCode=1});
