'use strict';
const gpu = process.env.ATLAS_GPU === '1', canvas = process.env.ATLAS_GPU === '0';
const launch = gpu ? { args: process.platform === 'win32' ? ['--enable-gpu','--use-angle=d3d11'] : ['--enable-gpu'] } : {};
async function navigate(page, url, regions = true, ready = () => window.__atlas?.world.state.N) {
  if (!regions || (!gpu && !canvas)) return page.goto(url, { timeout: 120000 });
  const target = new URL(url);
  if (canvas) target.searchParams.set('gpu', '0');
  await page.goto(target.href, { timeout: 120000 });
  await page.waitForFunction(ready, null, { timeout: 120000 });
  if (await page.evaluate(() => !!__atlas.world.state.gpu) !== gpu) throw Error('Unexpected map backend');
}
module.exports = { gpu, launch, navigate };
