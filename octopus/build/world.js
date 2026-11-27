// Reef world: cached static layers (drawn once), dynamic kelp/particles/caustics. World units = stage pixels at zoom 1.
const FLOOR = 1500;
const ROCK = { cx: 520, top: 820, crack: [[538, 1000], [582, 992], [614, 1130], [642, 1262], [676, 1392], [706, 1496], [572, 1496], [556, 1386], [542, 1252], [532, 1120]] };
const MOUTH = [668, 1440];            // crack opening where the male's arm comes out
const DEN = { cx: 2080, cy: 1330 };
const FHOME = [1985, 1318];           // female head position
const STAGE = { x0: -1750, y0: 520, w: 4600, h: 1480, K: 1.2 };
const INK = '#071521', INKW = '#0B1D2B';
let L = {};

function rockPath(ctx, R, cx, cy, rx, ry, n = 22, seed = 1, j = .12) {
  const P = []; for (let i = 0; i < n; i++) { const a = TAU * i / n; const r = 1 + (R() - .5) * j * 2; P.push([cx + Math.cos(a) * rx * r, cy + Math.sin(a) * ry * r * (Math.sin(a) > 0 ? .7 : 1)]); }
  smooth(ctx, P); return P;
}
function shadeRock(ctx, R, cx, cy, rx, ry, base, opts = {}) {
  const P = rockPath(ctx, R, cx, cy, rx, ry, opts.n || 22, 0, opts.j ?? .12);
  const g = ctx.createLinearGradient(cx - rx * .6, cy - ry, cx + rx * .4, cy + ry * .8);
  g.addColorStop(0, mix(base, '#BFE8F0', .28)); g.addColorStop(.45, base); g.addColorStop(1, mix(base, '#020A10', .55));
  ctx.fillStyle = g; ctx.fill();
  ctx.save(); smooth(ctx, P); ctx.clip();
  // texture: pores, cracks, algae dabs
  for (let i = 0; i < (opts.tex ?? 60); i++) { const x = cx + (R() - .5) * rx * 2, y = cy + (R() - .5) * ry * 2; ctx.fillStyle = rgba(R() < .5 ? '#021018' : '#8FD0C8', .08 + R() * .1); ctx.beginPath(); ctx.ellipse(x, y, 4 + R() * rx * .06, 3 + R() * ry * .04, R() * 3, 0, TAU); ctx.fill(); }
  if (opts.algae) for (let i = 0; i < 40; i++) { const x = cx + (R() - .5) * rx * 1.6, y = cy - ry * (.5 + R() * .5); ctx.fillStyle = rgba(R() < .5 ? '#3E8F6E' : '#7A5FA8', .35); ctx.beginPath(); ctx.ellipse(x, y, 6 + R() * 14, 4 + R() * 6, 0, 0, TAU); ctx.fill(); }
  // surface rim light + bottom occlusion
  ctx.translate(0, ry * .06); smooth(ctx, P); ctx.lineWidth = rx * .06; ctx.strokeStyle = 'rgba(170,240,255,.22)'; ctx.stroke(); ctx.translate(0, -ry * .06);
  const ao = ctx.createLinearGradient(0, cy + ry * .2, 0, cy + ry); ao.addColorStop(0, 'rgba(0,8,14,0)'); ao.addColorStop(1, 'rgba(0,8,14,.55)'); ctx.fillStyle = ao; ctx.fillRect(cx - rx * 1.3, cy - ry * 1.3, rx * 2.6, ry * 2.6);
  ctx.restore();
  smooth(ctx, P); ctx.lineWidth = opts.lw ?? 4; ctx.strokeStyle = opts.ink || INK; ctx.stroke();
  return P;
}

function buildStage() {
  const { x0, y0, w, h, K } = STAGE, c = canvas(Math.round(w * K), Math.round(h * K)), ctx = c.getContext('2d');
  ctx.scale(K, K); ctx.translate(-x0, -y0);
  const R = rng(42);
  // sand floor with ripples
  const fg = ctx.createLinearGradient(0, FLOOR - 40, 0, y0 + h); fg.addColorStop(0, '#3F7F8C'); fg.addColorStop(.25, '#2C6271'); fg.addColorStop(1, '#123444');
  ctx.beginPath(); ctx.moveTo(x0, FLOOR); for (let x = x0; x <= x0 + w; x += 40) ctx.lineTo(x, FLOOR - 10 * Math.sin(x * .004) - 6 * Math.sin(x * .013)); ctx.lineTo(x0 + w, y0 + h); ctx.lineTo(x0, y0 + h); ctx.closePath(); ctx.fillStyle = fg; ctx.fill();
  ctx.lineWidth = 4; ctx.strokeStyle = INK; ctx.stroke();
  for (let i = 0; i < 260; i++) { const x = x0 + R() * w, y = FLOOR + 20 + R() * (h - 30 - (FLOOR - y0)); ctx.strokeStyle = rgba(R() < .6 ? '#5FA5AE' : '#0E2C38', .25); ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(x + 20, y - 5, x + 44 + R() * 30, y); ctx.stroke(); }
  for (let i = 0; i < 90; i++) { const x = x0 + R() * w, y = FLOOR + 10 + R() * 380; shadeRock(ctx, R, x, y, 8 + R() * 20, 6 + R() * 12, '#3B6874', { tex: 3, lw: 2.5, n: 10 }); }
  // den rock (female side): big arch with dark cave
  shadeRock(ctx, R, 2400, 1180, 340, 400, '#2E5F6E', { algae: 1, tex: 120 });
  shadeRock(ctx, R, 1760, 1250, 260, 300, '#376A78', { algae: 1, tex: 90 });
  shadeRock(ctx, R, 2120, 1050, 330, 250, '#31646F', { algae: 1, tex: 100 });
  const cg = ctx.createRadialGradient(DEN.cx + 40, DEN.cy + 40, 20, DEN.cx + 40, DEN.cy + 40, 260); cg.addColorStop(0, '#02080C'); cg.addColorStop(.7, '#061820'); cg.addColorStop(1, 'rgba(6,24,32,0)');
  ctx.beginPath(); ctx.ellipse(DEN.cx + 40, DEN.cy + 60, 230, 200, 0, Math.PI, 0); ctx.lineTo(DEN.cx + 270, FLOOR); ctx.lineTo(DEN.cx - 190, FLOOR); ctx.closePath(); ctx.fillStyle = cg; ctx.fill();
  // shells / pebbles around the den (her trash pile, real octopus "midden")
  for (let i = 0; i < 16; i++) { const x = DEN.cx - 380 + R() * 700, y = FLOOR + 6 + R() * 50; ctx.save(); ctx.translate(x, y); ctx.rotate(R() * 3); ctx.beginPath(); ctx.moveTo(0, 0); for (let k = 0; k < 5; k++) ctx.lineTo(Math.cos(k * 1.2 - .5) * 16, Math.sin(k * 1.2 - .5) * 9 - 6); ctx.closePath(); ctx.fillStyle = R() < .5 ? '#D9CDB3' : '#BFA98A'; ctx.fill(); ctx.lineWidth = 2.5; ctx.strokeStyle = INK; ctx.stroke(); ctx.restore(); }
  // male rock with the crack (AO inside)
  shadeRock(ctx, R, 300, 1270, 260, 300, '#2D5C6A', { tex: 60 });
  const RP = shadeRock(ctx, R, ROCK.cx, 1170, 330, 380, '#356877', { algae: 1, tex: 140, j: .08 });
  smooth(ctx, ROCK.crack); const ag = ctx.createLinearGradient(550, 0, 650, 0); ag.addColorStop(0, '#02080D'); ag.addColorStop(.6, '#071A24'); ag.addColorStop(1, '#0E2C3A'); ctx.fillStyle = ag; ctx.fill();
  ctx.save(); smooth(ctx, ROCK.crack); ctx.clip(); ctx.strokeStyle = 'rgba(0,0,0,.6)'; ctx.lineWidth = 30; smooth(ctx, ROCK.crack); ctx.stroke(); ctx.restore();
  smooth(ctx, ROCK.crack); ctx.lineWidth = 4; ctx.strokeStyle = INK; ctx.stroke();
  // AO halo around crack on rock face
  ctx.save(); smooth(ctx, RP); ctx.clip(); ctx.strokeStyle = 'rgba(0,10,16,.35)'; ctx.lineWidth = 34; smooth(ctx, ROCK.crack); ctx.stroke(); ctx.restore();
  shadeRock(ctx, R, 900, 1420, 120, 90, '#3A6E7B', { tex: 20 });
  // anemones + coral tufts
  const anem = (x, y, s, col) => { for (let k = 0; k < 9; k++) { const a = -Math.PI / 2 + (k - 4) * .22; ctx.strokeStyle = col; ctx.lineWidth = 9 * s; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(x + Math.cos(a) * 30 * s, y + Math.sin(a) * 30 * s, x + Math.cos(a) * 52 * s, y + Math.sin(a) * 60 * s); ctx.stroke(); } ctx.beginPath(); ctx.ellipse(x, y + 6 * s, 22 * s, 12 * s, 0, 0, TAU); ctx.fillStyle = mix(col, '#000000', .4); ctx.fill(); ctx.lineWidth = 2.5; ctx.strokeStyle = INK; ctx.stroke(); };
  anem(1080, 1500, 1, '#7BD3C4'); anem(1350, 1505, .7, '#9C8BE0'); anem(260, 990, .8, '#7BD3C4'); anem(2600, 1500, 1.1, '#9C8BE0'); anem(-200, 1500, .9, '#7BD3C4');
  // ---- pizza yard (cutaway set, far left): stone fence with a gap, crab's shell house
  for (let i = 0; i < 6; i++) { const x = -1260 + i * 62; shadeRock(ctx, R, x, 1395 - (i % 2) * 12, 34, 110, '#4A7A86', { tex: 8, lw: 3.5, n: 14, j: .06 }); }
  shadeRock(ctx, R, -520, 1330, 170, 150, '#3A6A78', { tex: 40, algae: 1 });     // big shell-house rock
  ctx.save(); ctx.translate(-500, 1360); ctx.beginPath(); ctx.ellipse(0, 40, 70, 60, 0, Math.PI, 0); ctx.closePath(); ctx.fillStyle = '#02080C'; ctx.fill(); ctx.restore();
  anem(-1500, 1500, 1, '#9C8BE0'); anem(-640, 1505, .8, '#7BD3C4');
  return c;
}
function buildFar(seed, base, blur, w, h, rows, k) {
  const c = canvas(w, h), ctx = c.getContext('2d'), R = rng(seed);
  const tmp = canvas(w, h), t = tmp.getContext('2d');
  for (const [y, sy, n, col] of rows) for (let i = 0; i < n; i++) { const x = R() * w; shadeRock(t, R, x, y + R() * 40, 80 + R() * 220 * k, sy * (.6 + R() * .6), col, { tex: 10, lw: 2.5, ink: mix(col, '#000000', .45) }); }
  for (let i = 0; i < 14; i++) { const x = R() * w, hh = 200 + R() * 300; t.strokeStyle = mix(base, '#3B8A74', .3); t.lineWidth = 10; t.beginPath(); t.moveTo(x, h); t.quadraticCurveTo(x + 30, h - hh * .5, x + (R() - .5) * 60, h - hh); t.stroke(); }
  ctx.filter = `blur(${blur}px)`; ctx.drawImage(tmp, 0, 0); ctx.filter = 'none';
  // haze: attenuate toward water colour (farther = bluer, less contrast)
  ctx.globalCompositeOperation = 'source-atop'; ctx.fillStyle = rgba(base, .45); ctx.fillRect(0, 0, w, h);
  return c;
}
function buildCaustic() {
  const S = 256, c = canvas(S, S), ctx = c.getContext('2d'), im = ctx.createImageData(S, S);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const u = x / S * TAU, v = y / S * TAU;
    let a = Math.sin(u * 2 + Math.sin(v * 3) * 1.3) + Math.sin(v * 2 + Math.sin(u * 3 + 1) * 1.2) + Math.sin((u + v) * 1 + Math.sin(u * 2 - v) * .9);
    const b = Math.pow(1 - Math.abs(a) / 3, 9), k = (y * S + x) * 4;
    im.data[k] = 200; im.data[k + 1] = 255; im.data[k + 2] = 245; im.data[k + 3] = Math.min(255, b * 420);
  }
  ctx.putImageData(im, 0, 0); return c;
}
function sprite(r, col, blur) { const s = Math.ceil(r * 2 + blur * 4), c = canvas(s, s), x = c.getContext('2d'); x.filter = `blur(${blur}px)`; x.fillStyle = col; x.beginPath(); x.arc(s / 2, s / 2, r, 0, TAU); x.fill(); return c; }

function initWorld() {
  L.stage = buildStage();
  const sb = canvas(L.stage.width / 2, L.stage.height / 2), x = sb.getContext('2d'); x.filter = 'blur(5px)'; x.drawImage(L.stage, 0, 0, sb.width, sb.height); L.stageBlur = sb;
  L.far = buildFar(5, '#1C5770', 5, 3600, 900, [[700, 260, 14, '#2A6A80']], 1.2);
  L.mid = buildFar(9, '#164A5E', 2, 4200, 1000, [[760, 240, 16, '#1F5A6C'], [880, 160, 12, '#1A4E60']], 1);
  L.near = buildFar(13, '#03121A', 9, 2600, 700, [[520, 260, 7, '#0A2733']], 1.4);
  L.caust = buildCaustic();
  L.snowS = [sprite(2.2, 'rgba(220,245,255,.75)', .6), sprite(3.2, 'rgba(220,245,255,.6)', 1.5), sprite(7, 'rgba(220,245,255,.35)', 5)];
}

// ---- camera + parallax -------------------------------------------------
// layer at depth d (1 = stage): moves d x the camera offset, scales zoom^d
function layerXf(ctx, cam, d, ox, oy) {
  const Z = Math.pow(cam.z, d), cx = 1200 + (cam.x - 1200) * d, cy = 1200 + (cam.y - 1200) * d;
  ctx.setTransform(Z, 0, 0, Z, 540 + cam.hx - cx * Z, 960 + cam.hy - cy * Z);
}
function drawWater(ctx, cam) {
  const deep = clamp((cam.y - 700) / 1200);           // camera depth: lower = darker/bluer (red absorbed first)
  const g = ctx.createLinearGradient(0, 0, 0, 1920);
  g.addColorStop(0, mix('#3F93A8', '#24637A', deep)); g.addColorStop(.45, mix('#1A5A72', '#0F3C52', deep)); g.addColorStop(1, mix('#0A2A3C', '#05141E', deep));
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = g; ctx.fillRect(0, 0, 1080, 1920);
}
function drawLayer(ctx, cam, img, d, x, y, w, h) { layerXf(ctx, cam, d); ctx.drawImage(img, x, y, w, h); }
function drawRays(ctx, t, k = 1) {
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.save(); ctx.globalCompositeOperation = 'screen';
  for (let i = 0; i < 6; i++) {
    const x = -200 + i * 260 + 60 * Math.sin(t * .23 + i * 1.7), w = 70 + 40 * Math.sin(i * 2.1), a = (.05 + .03 * Math.sin(t * .5 + i)) * k;
    const g = ctx.createLinearGradient(0, 0, 0, 1700); g.addColorStop(0, `rgba(200,250,255,${a})`); g.addColorStop(1, 'rgba(200,250,255,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(x, -10); ctx.lineTo(x + w, -10); ctx.lineTo(x + w + 420, 1800); ctx.lineTo(x + 300, 1800); ctx.closePath(); ctx.fill();
  }
  ctx.restore();
}
function drawKelp(ctx, cam, t, d, col, n, seed, h0) {
  layerXf(ctx, cam, d); const R = rng(seed);
  for (let i = 0; i < n; i++) {
    const x0 = -1200 + R() * 4400, H = h0 * (.6 + R() * .6), base = FLOOR + 40 - 120 * (1 - d), ph = R() * 6;
    ctx.strokeStyle = col; ctx.lineCap = 'round';
    let px = x0, py = base;
    for (let k = 1; k <= 14; k++) {           // traveling sine, phase offset by height + current push to +x
      const s = k / 14, x = x0 + s * s * 40 + Math.sin(t * 1.1 - s * 2.6 + ph) * 34 * s, y = base - H * s;
      ctx.lineWidth = 16 * (1 - s * .6); ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(x, y); ctx.stroke();
      if (k % 3 === 0) { ctx.fillStyle = col; ctx.beginPath(); ctx.ellipse(x + 16, y, 22, 8, -.5 + .2 * Math.sin(t + k), 0, TAU); ctx.fill(); }
      px = x; py = y;
    }
  }
}
function drawSnow(ctx, cam, t, layers) {
  // marine snow: drift with the current (+x), slow Brownian wander, parallax per depth; wraps
  for (const [d, n, si, seed] of layers) {
    const Z = Math.pow(cam.z, d), spr = L.snowS[si], W = 1400, H = 2200;
    for (let i = 0; i < n; i++) {
      const bx = hash(seed + i * 3) * W, by = hash(seed + i * 3 + 1) * H, ph = hash(seed + i * 3 + 2) * 6;
      let x = bx + t * 22 * d + Math.sin(t * .7 + ph) * 18 - (cam.x - 1200) * d * Z * .9, y = by + t * 9 + Math.cos(t * .53 + ph * 1.3) * 14 - (cam.y - 1200) * d * Z * .9;
      x = ((x % W) + W) % W - 160; y = ((y % H) + H) % H - 140;
      ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(spr, x, y, spr.width * Math.min(2.5, Z * .9), spr.height * Math.min(2.5, Z * .9));
    }
  }
}
function drawCaustics(ctx, cam, t, a) {
  const pat = ctx.createPattern(L.caust, 'repeat');
  ctx.save(); ctx.globalCompositeOperation = 'source-atop';
  for (const [sc, vx, vy, al] of [[1.5, 14, 9, a * .5], [2.1, -9, 6, a * .35]]) {
    layerXf(ctx, cam, 1); ctx.translate(t * vx, t * vy); ctx.scale(sc, sc); ctx.globalAlpha = al; ctx.fillStyle = pat;
    ctx.fillRect(-1200 / sc, -200 / sc, 6000 / sc, 3000 / sc);
  }
  ctx.restore();
}
// bubbles: accelerate upward, wobble, grow slightly
function bubbles(ctx, t, x0, y0, t0, n, seed, spread = 30, life = 2.2) {
  const u = t - t0; if (u < 0 || u > life + 1) return;
  for (let i = 0; i < n; i++) {
    const d = hash(seed + i) * .6, tt = u - d; if (tt < 0 || tt > life) continue;
    const r = 3 + hash(seed + i * 7) * 9, x = x0 + (hash(seed + i * 5) - .5) * spread * 2 + Math.sin(tt * 9 + i) * r * .8 + tt * 20, y = y0 - (60 * tt + 90 * tt * tt) * (.7 + hash(seed + i * 11) * .6);
    ctx.globalAlpha = clamp((life - tt) / .5); ctx.beginPath(); ctx.arc(x, y, r * (1 + tt * .15), 0, TAU); ctx.fillStyle = 'rgba(200,245,255,.18)'; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(220,250,255,.85)'; ctx.stroke();
    ctx.beginPath(); ctx.arc(x - r * .35, y - r * .35, r * .25, 0, TAU); ctx.fillStyle = '#FFFFFF'; ctx.fill();
  }
  ctx.globalAlpha = 1;
}
function shadow(ctx, x, y, rx, ry, a = .45) { const g = ctx.createRadialGradient(x, y, 0, x, y, rx); g.addColorStop(0, `rgba(0,10,16,${a})`); g.addColorStop(1, 'rgba(0,10,16,0)'); ctx.save(); ctx.translate(x, y); ctx.scale(1, ry / rx); ctx.translate(-x, -y); ctx.fillStyle = g; ctx.fillRect(x - rx, y - rx, rx * 2, rx * 2); ctx.restore(); }
