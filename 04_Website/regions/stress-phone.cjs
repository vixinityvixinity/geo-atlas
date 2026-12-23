// Copies the test maps into one folder that can be published as a private page and opened on a phone.
//   node stress-phone.cjs <fixtures folder> <new folder>
'use strict';
const fs = require('node:fs'), path = require('node:path');
const [, , from, out] = process.argv, here = path.join(__dirname, 'stress-phone');
fs.mkdirSync(out);
for (const name of ['index.html', 'run.js']) fs.copyFileSync(path.join(here, name), path.join(out, name));
// Concept text comes in many small files, so every map keeps its inspector text and stays far below the 32 MiB file limit.
const FILES = /<script id="atlas-evidence"[^>]*data-files="([^"]*)"/;
for (const name of ['5k', '10k', '20k', '35k', '50k']) {
  let html = fs.readFileSync(path.join(from, name + '.html'), 'utf8');
  fs.copyFileSync(path.join(from, name + '-contours.js'), path.join(out, name + '-contours.js'));
  for (const file of (html.match(FILES) || [, ''])[1].split(',').filter(Boolean)) fs.copyFileSync(path.join(from, file), path.join(out, file));
  fs.writeFileSync(path.join(out, name + '.html'), html.replace('</head>', () => '<script src="run.js"></script></head>'));
}
