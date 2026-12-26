// Stills for the atlas: one light and one dark 800x500 poster per lab, taken from the lab's own stage after it has run for a moment.
// Usage: node poster.cjs  (needs playwright and python3 with Pillow). Writes 06_GeoLab/<lab>/outputs/<entry>.poster-{light,dark}.webp
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const root = path.resolve(__dirname, '..');
(async () => {
  const browser = await chromium.launch();
  for (const dir of fs.readdirSync(root)) {
    const out = path.join(root, dir, 'outputs'), manifest = path.join(out, 'simulation-assets.json');
    if (!fs.existsSync(manifest)) continue;
    for (const lab of JSON.parse(fs.readFileSync(manifest, 'utf8').replace(/^\uFEFF/, '')).assets) {
      const page0 = path.join(out, lab.entry); if (!fs.existsSync(page0)) continue;
      for (const scheme of ['light', 'dark']) {
        const ctx = await browser.newContext({ viewport: { width: 1280, height: 760 }, colorScheme: scheme, reducedMotion: 'no-preference' }), page = await ctx.newPage();
        await page.goto('file://' + page0); await page.waitForTimeout(3500);
        const tmp = '/tmp/gen/' + lab.entry + '.' + scheme + '.png';
        const box = await page.evaluate(() => { const big = [...document.querySelectorAll('.gl-stage canvas, .gl-stage svg')].map(e => e.getBoundingClientRect()).filter(r => r.width > 200 && r.height > 120).sort((a, b) => b.width * b.height - a.width * a.height)[0]; const r = big || (document.querySelector('.gl-stage') || document.body).getBoundingClientRect(), x = Math.max(0, r.left), y = Math.max(0, r.top); return { x, y, width: Math.min(innerWidth, r.right) - x, height: Math.min(innerHeight, r.bottom) - y }; });
        await page.screenshot({ path: tmp, clip: box }); // the part of the stage in view, not the whole scrolled stage
        execFileSync('python3', ['-c', `
from PIL import Image
im = Image.open("${tmp}").convert("RGB"); w, h = im.size; t = 16 / 10
cw, ch = (w, int(w / t)) if w / h < t else (int(h * t), h)
x, y = (w - cw) // 2, (h - ch) // 2
im.crop((x, y, x + cw, y + ch)).resize((800, 500), Image.LANCZOS).save("${path.join(out, lab.entry.replace(/\.html$/, ''))}.poster-${scheme}.webp", quality=72, method=6)`]);
        await ctx.close();
      }
      console.log('poster', lab.entry);
    }
  }
  await browser.close();
})();
