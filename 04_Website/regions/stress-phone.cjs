// Copies the test maps into one folder that can be published as a private page and opened on a phone.
//   node stress-phone.cjs <fixtures folder> <new folder>
'use strict';
const fs = require('node:fs'), path = require('node:path');
const [, , from, out] = process.argv, here = path.join(__dirname, 'stress-phone');
fs.mkdirSync(out);
for (const name of ['index.html', 'run.js']) fs.copyFileSync(path.join(here, name), path.join(out, name));
// Larger evidence files pass the 32 MiB limit for one published file, so those maps go without inspector text.
const LIMIT = 32 * 1024 * 1024, EVIDENCE = /<script id="atlas-evidence"[^>]*><\/script>/;
for (const name of ['5k', '10k', '20k', '35k', '50k']) {
  let html = fs.readFileSync(path.join(from, name + '.html'), 'utf8');
  fs.copyFileSync(path.join(from, name + '-contours.js'), path.join(out, name + '-contours.js'));
  const evidence = name + '-evidence.js', fits = fs.statSync(path.join(from, evidence)).size < LIMIT;
  if (fits) fs.copyFileSync(path.join(from, evidence), path.join(out, evidence)); else html = html.replace(EVIDENCE, '');
  fs.writeFileSync(path.join(out, name + '.html'), html.replace('</head>', () => '<script src="run.js"></script></head>'));
}
