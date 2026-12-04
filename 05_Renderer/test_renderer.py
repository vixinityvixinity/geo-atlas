from playwright.sync_api import sync_playwright
from pathlib import Path
from statistics import median
import time, json
root=Path(__file__).parent
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for w,h in [(320,568),(390,844),(1280,800)]:
  page=b.new_page(viewport={'width':w,'height':h},device_scale_factor=2,has_touch=w<500,is_mobile=w<500)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.set_content((root/'index.html').read_text());page.wait_for_timeout(150)
  m=page.evaluate('atlasRenderer.metrics()');assert m['concepts']==71 and m['visible']==6 and m['width']>250 and m['height']>200,m
  x=page.evaluate("atlasRenderer.nodePosition('G000027')"); r=page.locator('canvas').bounding_box();(page.touchscreen.tap if w<500 else page.mouse.click)(r['x']+x['x'],r['y']+x['y']);page.wait_for_timeout(80);assert page.evaluate('atlasRenderer.metrics().focus')=='cluster-physical'
  page.locator('#search').fill('Dune');page.wait_for_timeout(150);page.locator('#results button').filter(has_text='Dune').first.click();page.wait_for_timeout(100);assert page.locator('#panel').is_visible();page.locator('#close').click()
  page.evaluate("atlasRenderer.locate('dunes')");page.wait_for_timeout(60);assert page.evaluate('atlasRenderer.metrics().selected')=='G000015';page.locator('#close').click()
  x=page.evaluate("atlasRenderer.nodePosition('G000015')");r=page.locator('canvas').bounding_box();page.mouse.move(r['x']+x['x'],r['y']+x['y']);page.mouse.down();page.mouse.move(r['x']+x['x']+45,r['y']+x['y']+20,steps=6);page.mouse.up();page.wait_for_timeout(120);assert abs(page.evaluate("atlasRenderer.nodePosition('G000015').dx"))>1;page.wait_for_timeout(2300);assert abs(page.evaluate("atlasRenderer.nodePosition('G000015').dx"))<2
  page.locator('#demo').click();page.wait_for_timeout(100);m=page.evaluate('atlasRenderer.metrics()');assert m['concepts']==10071 and m['scene']==106,m
  page.evaluate("atlasRenderer.locate('S009999')");page.wait_for_timeout(120);m=page.evaluate('atlasRenderer.metrics()');assert m['selected']=='S009999' and m['scene']<=97,m
  page.locator('#close').click();samples=[]
  for i in range(12):
   page.locator('#fit').click();page.wait_for_timeout(35);samples.append(page.evaluate('atlasRenderer.metrics().renderMs'))
  before=page.evaluate('atlasRenderer.metrics().frames');page.wait_for_timeout(250);after=page.evaluate('atlasRenderer.metrics().frames');assert after==before,(before,after)
  assert not errors,errors
  if w==390:
   page.locator('#demo').click();page.wait_for_timeout(80);page.screenshot(path=str(root/'mobile-preview.png'))
  print(f'{w}×{h}: initial graph, navigation, search, alias, drag/settle, 10k index, grouping, idle rendering PASS; median sampled canvas draw {median(samples):.2f} ms; errors {len(errors)}')
  page.close()
 b.close()
