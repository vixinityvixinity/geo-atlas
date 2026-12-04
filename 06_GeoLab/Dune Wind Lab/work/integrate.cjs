const assert = require('node:assert/strict');
const fs = require('node:fs');
const input = process.argv[2];
const base = fs.readFileSync(input,'utf8');
const {assets} = JSON.parse(fs.readFileSync('outputs/simulation-assets.json','utf8'));
const adjacent = assets.filter(asset => asset.placement === 'adjacent').map(asset => ({
  id: asset.id, title: asset.title, entry: asset.entry,
  nodes: asset.conceptRefs.filter(ref => ref.namespace === 'tgeo.viewer').map(ref => ref.id)
}));
const before = "  panelContent.insertAdjacentHTML('beforeend', visual(n.id));";
assert.equal(base.split(before).length,2);
assert.match(base, /\['dunes','Dunes','Morphology'/);
const addition = `
  for (const asset of atlasSimulations) {
    if (!asset.nodes.includes(n.id)) continue;
    const row = textElement('div','','actions',panelContent);
    const launch = textElement('a',asset.title + ' · Simulation','atlas-simulation',row);
    launch.href = asset.entry;
    launch.dataset.assetId = asset.id;
  }`;
const css = '.atlas-simulation{display:inline-flex;align-items:center;min-height:44px;padding:.25rem .65rem;border:1px solid currentColor;border-radius:10px;color:var(--green);font-weight:650;font-size:.88rem}';
assert.equal(base.split('function openConcept(n,').length,2);
const next = base.replace('</style>', css + '\n</style>')
  .replace('function openConcept(n,', () => 'const atlasSimulations = ' + JSON.stringify(adjacent).replace(/</g,'\\u003c') + ';\nfunction openConcept(n,')
  .replace(before, () => before + addition);
fs.writeFileSync('outputs/tgeo-atlas-with-geolab.html',next);
