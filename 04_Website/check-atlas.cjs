const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const baseCount = require('../03_Atlas_Core/data/concepts.json').length;
const url = pathToFileURL(path.join(__dirname,'dist','index.html')).href;
const points = (x,y,id) => ({x,y,id});
const send = (cdp,type,touchPoints) => cdp.send('Input.dispatchTouchEvent',{type,touchPoints});
const idle = page => page.waitForFunction(() => !raf && !moving.size && !sheet.frame);

async function check(page, touch) {
  const errors = [];
  page.on('pageerror',error => { console.error(error); errors.push(error.message); });
  page.setDefaultTimeout(8000);
  await page.goto(url);
  await idle(page);
  assert.equal(await page.locator('#count').textContent(),`${baseCount} concepts · 6 branches`);
  assert.equal(await page.evaluate(() => links.some(link=>link.kind==='provisional')),false);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth>innerWidth),false);
  const frameCount = await page.evaluate(() => frames);
  await page.waitForTimeout(120);
  assert.equal(await page.evaluate(() => frames),frameCount);

  const opening = await page.evaluate(() => ({...camera}));
  if (touch) await page.locator('#sheetToggle').tap();
  const overview = page.getByRole('button',{name:'Lightweight overview'});
  assert.equal(await overview.getAttribute('aria-pressed'),'false');
  assert.match(await page.locator('#overviewHint').textContent(),/only the main branches/);
  await overview.click();
  await idle(page);
  assert.equal(await page.evaluate(() => paintedNodes.length),6);
  assert.equal(await overview.getAttribute('aria-pressed'),'true');
  await overview.click();
  await idle(page);
  assert.deepEqual(await page.evaluate(() => ({...camera})),opening);
  assert.equal(await page.evaluate(() => nodes.length),baseCount);
  assert.equal(await page.evaluate(() => contourGroups.filter(group=>group.path instanceof Path2D).length),6);
  assert.ok(await page.evaluate(() => labelHits.filter(({n})=>n.kind==='cluster').length>=5));
  const contour=await page.evaluate(() => {
    const n=sceneNodes.get(aliases.get('agriculture'));
    const group=contourGroups.find(g=>g.items.includes(n));
    const index=group.items.indexOf(n);
    return new Promise(resolve=>{
      const pattern=group.pigment;
      const tinted=group.paints[index].fill===dotPaint(n).fill;
      const originalX=camera.x;
      camera.x+=1;
      invalidate();
      requestAnimationFrame(()=>{
        camera.x=originalX;
        invalidate();
        resolve({tinted,cached:pattern===group.pigment,hasGradient:pattern instanceof CanvasPattern});
      });
    });
  });
  assert.deepEqual(contour,{tinted:true,cached:true,hasGradient:true});
  await idle(page);
  const model = await page.evaluate(() => {
    const id=aliases.get('agriculture'), p=semanticPositions().get(id);
    const anchor=semanticPositions().get(clusters.get('cluster-physical').anchor);
    const originDistance=Math.hypot(p.hx-anchor.x,p.hy-anchor.y);
    return {
      towardPhysical:Math.hypot(p.x-anchor.x,p.y-anchor.y)<originDistance,
      classifiedAsHuman:semantic.classification.get(id)==='cluster-human',
      position:[p.x,p.y],distinct:nodes.filter(n=>n.id===id).length===1,
      strong:equilibriumDistance(.8), weak:equilibriumDistance(.2),
      unknown:assessedWeight({}), zero:assessedWeight({strength:0}),
      importance:semantic.scores.get(id).status
    };
  });
  assert.ok(model.towardPhysical && model.classifiedAsHuman && model.distinct);
  assert.ok(model.strong < model.weak);
  assert.equal(model.unknown,null);
  assert.equal(model.zero,0);
  assert.equal(model.importance,'provisional');
  const swatches=await page.evaluate(() => {
    const n=sceneNodes.get(aliases.get('agriculture'));
    const branch=semantic.classification.get(n.id);
    const root=sceneNodes.get(clusters.get(branch).anchor);
    const original=dotPaint(n);
    const {x,y}=n;
    const zoom=camera.z;
    camera.z*=1.8;
    const zoomed=dotPaint(n);
    camera.z=zoom;
    moving.add(n);
    n.x=root.x; n.y=root.y;
    const close=dotPaint(n);
    n.x=root.x+250; n.y=root.y;
    const distant=dotPaint(n);
    n.x=x; n.y=y;
    moving.delete(n);
    return {original,zoomed,close,distant,primary:n.color,root:dotPaint(root)};
  });
  assert.notEqual(swatches.original.fill,swatches.primary);
  assert.deepEqual(swatches.original,swatches.zoomed);
  assert.equal(swatches.root.fill,swatches.primary);
  assert.ok(swatches.close.alpha>swatches.distant.alpha && swatches.distant.alpha>=.6);

  if (process.env.ATLAS_SCREENSHOT && touch && page.viewportSize().width === 390) {
    await page.waitForFunction(() => !sheet.frame);
    await page.screenshot({path:process.env.ATLAS_SCREENSHOT});
  }
  if (touch) await page.waitForFunction(() => !sheet.frame);
  const continuity = await page.evaluate(() => {
    const n=sceneNodes.get(aliases.get('agriculture'));
    const edges=sceneEdges.get(n.id);
    go('cluster-physical');
    return sceneNodes.get(n.id)===n && sceneEdges.get(n.id)===edges && nodes.length===original.concepts.length;
  });
  assert.ok(continuity);
  await idle(page);
  assert.equal(await page.evaluate(() => focus),'cluster-physical');
  await page.evaluate(() => go('cluster-human'));
  assert.deepEqual(await page.evaluate(() => {
    const p=nodes.find(n=>n.id===aliases.get('agriculture'));
    return [p.x,p.y];
  }),model.position);
  await page.locator('#reset').click();
  await idle(page);
  assert.deepEqual(await page.evaluate(() => ({fullAtlas,focus,selected,count:nodes.length})),
    {fullAtlas:true,focus:null,selected:null,count:baseCount});
  assert.deepEqual(await page.evaluate(() => ({...camera})),opening);
  const viewport=page.viewportSize();
  const homes=await page.evaluate(() => nodes.map(n=>[n.id,n.hx,n.hy]));
  await page.setViewportSize({width:viewport.height,height:viewport.width});
  await idle(page);
  assert.deepEqual(await page.evaluate(() => nodes.map(n=>[n.id,n.hx,n.hy])),homes);
  await page.setViewportSize(viewport);
  await idle(page);
  if (touch) await page.locator('#sheetToggle').tap();
  await page.locator('#cross').click();
  assert.equal(await page.locator('#cross').getAttribute('aria-pressed'),'true');
  assert.ok(await page.evaluate(() => links.some(link=>link.kind==='provisional')));
  await page.locator('#darkMode').click();
  await page.reload();
  assert.equal(await page.locator('html').getAttribute('data-theme'),'dark');

  await page.locator('#searchTrigger').click();
  const input = page.getByRole('searchbox');
  await input.fill('dunes');
  await input.press('Enter');
  await page.getByRole('heading',{name:'Dune',exact:true}).waitFor();
  assert.equal(await page.evaluate(() => selected),'G000015');
  const category = await page.evaluate(() => {
    const membership=original.memberships.find(m=>m.concept_id===selected && m.role==='primary');
    return {label:original.categories.find(c=>c.id===membership.category_id).label,
      color:color(semantic.classification.get(selected))};
  });
  assert.equal(await page.locator('.classification-tag').textContent(),category.label);
  assert.equal(await page.locator('.classification-tag').evaluate(el=>el.style.getPropertyValue('--tag-color')),category.color);
  assert.equal(await page.locator('.visual svg').count(),1);
  const lab = page.getByRole('button',{name:'Open Dune Wind Lab'});
  await lab.click();
  const iframe = page.frameLocator('#labFrame');
  await iframe.getByRole('heading',{name:'Dune Wind Lab',exact:true}).waitFor();
  const before = await iframe.locator('#dp').textContent();
  await iframe.locator('input[type="range"]').first().focus();
  const ranges = iframe.locator('input[type="range"]');
  for (let i=0;i<await ranges.count();i++) {
    if (await ranges.nth(i).isVisible()) await ranges.nth(i).press('End');
  }
  assert.notEqual(await iframe.locator('#dp').textContent(),before);
  await iframe.getByText('Optional challenges',{exact:true}).click();
  await iframe.locator('#check').click();
  assert.ok((await iframe.locator('#feedback').textContent()).trim());
  await page.getByRole('button',{name:'Back to atlas'}).click();
  assert.equal(await page.locator('#labDialog').evaluate(el=>el.open),false);
  assert.equal(await page.evaluate(() => selected),'G000015');

  if (touch) await page.locator('#sheetToggle').tap();
  await page.locator('#fit').click();
  await idle(page);
  const p = await page.evaluate(() => {
    const n = nodes.find(n=>n.id==='G000015'), r=canvas.getBoundingClientRect();
    const {x,y}=screen(n);
    return {x:x+r.left,y:y+r.top};
  });
  const cdp = touch && await page.context().newCDPSession(page);
  if (touch) {
    await send(cdp,'touchStart',[p]);
    await send(cdp,'touchMove',[{x:p.x+48,y:p.y+20}]);
  } else {
    await page.mouse.move(p.x,p.y); await page.mouse.down();
    await page.mouse.move(p.x+48,p.y+20,{steps:3});
  }
  await page.waitForFunction(() => drag?.n?.id==='G000015' && drag.moved);
  if (touch) await send(cdp,'touchEnd',[]);
  else await page.mouse.up();
  await idle(page);
  assert.equal(await page.evaluate(() => nodes.every(n=>n.x===n.hx && n.y===n.hy)),true);

  if (touch) {
    const rect = await page.locator('#map').boundingBox();
    const y = Math.round(rect.y+rect.height*.36), x = Math.round(rect.x+rect.width/2);
    const z = await page.evaluate(() => camera.z);
    await send(cdp,'touchStart',[points(x-35,y,1),points(x+35,y,2)]);
    await send(cdp,'touchMove',[points(x-65,y,1),points(x+65,y,2)]);
    await send(cdp,'touchEnd',[]);
    assert.ok((await page.evaluate(() => camera.z))>z);
    const pan = await page.evaluate(() => {
      const rect=canvas.getBoundingClientRect();
      for (let y=64;y<H-140;y+=22) for (let x=24;x<W-70;x+=22) {
        if (!hit(x,y) && document.elementFromPoint(rect.x+x,rect.y+y)===canvas) {
          return {x:rect.x+x,y:rect.y+y};
        }
      }
      throw new Error('No empty canvas area available for the pan check');
    });
    const position = await page.evaluate(() => camera.x);
    await send(cdp,'touchStart',[pan]);
    await send(cdp,'touchMove',[{x:pan.x+42,y:pan.y}]);
    await send(cdp,'touchEnd',[]);
    assert.notEqual(await page.evaluate(() => camera.x),position);
  }

  await page.goto(url+'#dunes');
  await page.getByRole('heading',{name:'Dune',exact:true}).waitFor();
  await page.locator('#searchTrigger').click();
  const thai = await page.evaluate(() => concepts.get('G000015').label.th);
  await input.fill(thai);
  assert.ok(await page.getByRole('button',{name:/^Dune /}).count());
  console.log(touch?'Mobile integration passed':'Desktop integration passed');
  for (const size of [1000,5000,10000]) {
    const stats=await page.evaluate(size => {
      const fixture=structuredClone(original);
      const cluster={id:'stress-only',label:'Stress only',anchor:'S0',parent_cluster:null};
      fixture.clusters.push(cluster);
      for (let i=0;i<size;i++) {
        const id='S'+i;
        fixture.concepts.push({id,label:{en:'Synthetic '+i},type:'concept',exam_relevance:i===2?.9:null});
        fixture.spatial_memberships.push({concept_id:id,cluster_id:cluster.id,placement:'primary'});
        if (!i) continue;
        fixture.navigation.push({parent:'S'+(i-1),child:id});
        fixture.relationships.push({
          id:'synthetic-relation-'+i,from:'S'+(i-1),to:id,type:'modulates',
          visibility:'provisional',scientific_status:'pending',strength:[null,.2,.5,.8,1][i%5]
        });
      }
      const start=performance.now();
      fullAtlas=false;
      showProvisional=true;
      install(fixture);
      const targetBefore=sceneNodes.get('S'+Math.floor(size/2));
      go(cluster.id);
      const browseCount=browseNodes().length, latency=performance.now()-start;
      const sameWorld=sceneNodes.get(targetBefore.id)===targetBefore && nodes.length===size+original.concepts.length;
      fullAtlas=true;
      go(null);
      const fullCount=nodes.length, fullDraws=[];
      const farCount=candidates(56,{overview:true}).length;
      const unfilteredFarCount=candidates(56).length;
      for (let i=0;i<20;i++) {
        camera.x+=12/camera.z;
        cancelAnimationFrame(raf);
        draw(performance.now());
        fullDraws.push({ms:renderMs,visible:visibleCount});
      }
      const target=nodes.find(n=>n.id==='S'+Math.floor(size/2));
      const home=[target.x,target.y];
      camera.z=4;
      camera.x=target.x;
      camera.y=target.y;
      const nearby=candidates(56,{overview:true});
      const withinBounds=nodes.filter(n=>inBounds(n,viewportBounds(56)));
      const nearbyMatches=nearby.length===withinBounds.length &&
        withinBounds.every(n=>nearby.includes(n));
      const containsTarget=nearby.includes(target);
      const stable=target.x===home[0] && target.y===home[1];
      camera.x=1000000;
      camera.y=1000000;
      const emptyOutside=candidates(56,{overview:true}).length===0;
      const percentile=series=>series.map(x=>x.ms).sort((a,b)=>a-b)[Math.ceil(series.length*.95)-1];
      return {fullCount,farCount,unfilteredFarCount,nearCount:nearby.length,nearbyMatches,containsTarget,stable,emptyOutside,browseCount,sameWorld,latency,
        fullP95:percentile(fullDraws),
        maxShown:Math.max(...fullDraws.map(x=>x.visible)),exam:semantic.scores.get('S2').exam};
    },size);
    assert.equal(stats.fullCount,size+baseCount);
    assert.equal(stats.browseCount,size);
    assert.ok(stats.sameWorld);
    assert.ok(stats.nearbyMatches && stats.containsTarget && stats.stable && stats.emptyOutside);
    assert.ok(stats.nearCount<size/2);
    if (size===10000) assert.ok(stats.farCount<stats.unfilteredFarCount/2);
    assert.ok(stats.maxShown<=520);
    assert.equal(stats.exam,.9);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({touch,size,...stats}));
  }
}

(async () => {
  const browser = await chromium.launch({executablePath:process.env.ATLAS_CHROME||undefined});
  try {
    const desktop = await browser.newPage({viewport:{width:1440,height:900}});
    await check(desktop,false);
    await desktop.close();
    for (const viewport of [{width:390,height:844},{width:320,height:568}]) {
      const mobile = await browser.newPage({viewport,isMobile:true,hasTouch:true,deviceScaleFactor:3});
      await check(mobile,true);
      await mobile.close();
    }
  } finally {
    await browser.close();
  }
})().catch(error=>{console.error(error);process.exitCode=1});









