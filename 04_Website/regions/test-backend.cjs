'use strict';
const gpu = process.env.ATLAS_GPU === '1';
const launch = gpu ? { args: process.platform === 'win32' ? ['--enable-gpu','--use-angle=d3d11'] : ['--enable-gpu'] } : {};
async function navigate(page, url, regions = true) {
  if (!gpu || !regions) return page.goto(url, { timeout: 120000 });
  await page.goto(url + (url.includes('?') ? '&' : '?') + 'gpu=1', { timeout: 120000 });
  await page.waitForFunction(() => window.__atlas?.world.state.N, null, { timeout: 120000 });
  if (!await page.evaluate(() => !!__atlas.world.state.gpu)) throw Error('GPU test fell back to Canvas');
}
module.exports = { gpu, launch, navigate };
