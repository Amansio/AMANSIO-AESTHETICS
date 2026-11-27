// character sheet: front / 3-4 / side + 8 expressions
function drawSheet(kind) {
  const c = document.getElementById('c'); c.width = 2400; c.height = 1700; const ctx = c.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 0, 1700); g.addColorStop(0, '#1F5E78'); g.addColorStop(1, '#0B2233'); ctx.fillStyle = g; ctx.fillRect(0, 0, 2400, 1700);
  ctx.fillStyle = '#FFFFFF'; ctx.font = '700 54px Poppins'; ctx.fillText(kind === 'F' ? 'FEMALE OCTOPUS  ·  calm, cold, bored -> predator' : 'MALE OCTOPUS  ·  nervous, sweaty, tiny, brave', 40, 70);
  const S = kind === 'F' ? 1.25 : 1.25 * .62 / .62;
  const views = [['FRONT', 0], ['3/4', .5], ['SIDE', 1]];
  views.forEach(([n, yaw], k) => {
    const x = 330 + k * 560, y = 470;
    ctx.fillStyle = 'rgba(0,0,0,.25)'; ctx.beginPath(); ctx.ellipse(x, y + 300, 230, 30, 0, 0, TAU); ctx.fill();
    drawOcto(ctx, { kind, x, y, s: kind === 'F' ? 1.25 : 1.5, yaw, t: 1.3, expr: kind === 'F' ? 'cold' : 'nervous', male: kind === 'M', arms: kind === 'M' ? hectoArms(yaw) : null });
    ctx.fillStyle = '#CFEFFF'; ctx.font = '700 36px Poppins'; ctx.textAlign = 'center'; ctx.fillText(n, x, 860); ctx.textAlign = 'left';
  });
  const ex = kind === 'F' ? ['neutral', 'bored', 'cold', 'curious', 'predator', 'smug', 'happy', 'drained'] : ['neutral', 'nervous', 'scared', 'brave', 'love', 'curious', 'happy', 'drained'];
  ex.forEach((e, k) => {
    const x = 150 + k * 290, y = 1260;
    ctx.save(); ctx.beginPath(); ctx.roundRect(x - 135, 960, 270, 600, 24); ctx.fillStyle = 'rgba(255,255,255,.06)'; ctx.fill(); ctx.clip();
    drawOcto(ctx, { kind, x, y, s: kind === 'F' ? 1.55 : 1.9, yaw: .35, t: 2 + k, expr: e, pale: e === 'drained' ? .7 : 0, dark: e === 'predator' ? .8 : 0, pap: e === 'predator' ? 1 : .4 });
    ctx.restore();
    ctx.fillStyle = '#FFFFFF'; ctx.font = '700 32px Poppins'; ctx.textAlign = 'center'; ctx.fillText(e.toUpperCase(), x, 1610); ctx.textAlign = 'left';
  });
}
function hectoArms(yaw) { const a = []; a[6] = { mode: 'free', a0: .3, L: 1.6, curl: .05, wave: .25, tip: .2, hecto: true, restL: 1 }; return a; }
