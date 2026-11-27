// Playwright driver. node render.js sheet F out.png | still out.jpg t | frames k n outdir [a b] | probe
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const [mode, ...A] = process.argv.slice(2);
  const b = await chromium.launch({ args: ['--disable-gpu', '--disable-web-security', '--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('console', m => console.log('[page]', m.text())); p.on('pageerror', e => console.log('[err]', e.message));
  await p.goto('file://' + path.join(__dirname, 'index.html')); await p.evaluate(async () => { await document.fonts.load('700 60px Poppins'); await document.fonts.load('500 40px Poppins'); });
  const save = async (out, q) => { const d = await p.evaluate(q => document.getElementById('c').toDataURL(q ? 'image/jpeg' : 'image/png', q || undefined), q); fs.writeFileSync(out, Buffer.from(d.split(',')[1], 'base64')); };
  if (mode === 'sheet') { await p.evaluate(k => drawSheet(k), A[0]); await save(A[1]); }
  else {
    if (process.env.NOCAP) await p.evaluate(c => { window.NOCAP = true; window.SIL = !!c; if (c) window.CAMO = JSON.parse(c); }, process.env.CAMO || '');
    await p.evaluate(() => init());
    if (mode === 'still') { for (const t of A.slice(1)) { await p.evaluate(t => frame(+t), t); await save(A[0].replace('%', (+t).toFixed(2)), .9); } }
    else if (mode === 'frames') {
      const [k, n, out, a0, b0] = A; const FPS = await p.evaluate(() => FPS), DUR = await p.evaluate(() => DUR);
      const N = Math.round(DUR * FPS), t0 = Date.now(); let done = 0;
      for (let i = +k; i < N; i += +n) { const t = i / FPS; if (a0 && (t < +a0 || t >= +b0)) continue;
        const f = path.join(out, String(i).padStart(5, '0') + '.jpg');
        await p.evaluate(t => frame(t), t); await save(f, .93); done++;
        if (done % 60 === 0) console.log(k, i, ((Date.now() - t0) / done).toFixed(0) + 'ms/f'); }
    }
  }
  await b.close();
})();
