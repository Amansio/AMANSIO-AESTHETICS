const { chromium } = require('playwright'); const path = require('path');
(async () => { const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://' + path.join(__dirname, 'index.html'));
  const j = await p.evaluate(() => JSON.stringify({ T, CUT, DUR }));
  require('fs').writeFileSync(path.join(__dirname, '../audio/timeline.json'), j); console.log(j.slice(0, 300)); await b.close(); })();
