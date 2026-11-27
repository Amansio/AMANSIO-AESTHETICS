// The Octopus Heist: frame(t) draws one frame. Every beat reads the ASR word clock (words.js).
const FPS = 60, DUR = 32.14;
const W = window.WORDS;
function wt(w, n = 0) { const c = W.filter(x => x.w.replace(/[.,?!]/g, '').toLowerCase() === w); return c[n].t0; }
function we(w, n = 0) { const c = W.filter(x => x.w.replace(/[.,?!]/g, '').toLowerCase() === w); return c[n].t1; }
const T = {
  female: wt('female'), mate: wt('mate'), strangle: wt('strangle'), eat: wt('eat'), male: wt('male'), so: wt('so'), close: wt('close'),
  hides: wt('hides'), crack: wt('crack'), stretches: wt('stretches'), long: wt('long'), arm: wt('arm'), called: wt('called'), hecto: wt('hectocotylus'),
  delivers: wt('delivers'), sperm: wt('sperm'), safe: wt('safe'), distance: wt('distance'), like: wt('like'), pizza: wt('pizza'), cant: wt("can't"),
  aggressive: wt('aggressive'), chihuahua: wt('chihuahua'), so2: wt('so', 1), throws: wt('throws'), pizza2: wt('pizza', 1), yard: wt('yard'),
  but: wt('but'), not: wt('not'), interested: wt('interested'), and3: wt('and', 2), grabbed: wt('grabbed'), grabbedE: we('grabbed'), eight: wt('eight'),
  wrap: wt('wrap'), around: wt('around'), him: wt('him'), and4: wt('and', 3), becomes: wt('becomes'), meal: wt('meal'),
  if2: wt('if', 1), alive: wt('alive'), few: wt('few'), months: wt('months'), later: wt('later'), gone: wt('gone'), anyway: wt('anyway'),
  thats: wt("that's"), whole: wt('whole'), love: wt('love'), story: wt('story'), you: wt('you'), dating: wt('dating'), hard: wt('hard'),
};
// shot boundaries (cuts land just before the word that motivates them)
const CUT = { B: T.so - .06, C: T.hides - .08, D1: T.called - .2, D2: T.delivers - .1, D3: T.safe - .2, E: T.like - .1, F1: T.but - .08, F2: T.interested - .06,
  F3: T.and3 - .06, F4: T.grabbed - .04, G1: T.eight, G2: T.becomes - .1, H: T.and4 + (T.if2 - T.and4) * .3 + 1.2, I: T.thats - .1, J: T.you - .1 };
CUT.H = W.find(w => w.t0 > T.meal).t0 - .08;
CUT.A2 = wt('and') - .12;                                      // after the 'strangle' boom: the chase                  // "And if he makes it out alive"
const ta = t => (t >= CUT.J ? t - DUR : t);                    // ambient clock: continuous across the loop seam

let C, X, SC, SX, TMP, TX;
function init() {
  C = document.getElementById('c'); X = C.getContext('2d');
  SC = canvas(1080, 1920); SX = SC.getContext('2d'); TMP = canvas(1080, 1920); TX = TMP.getContext('2d');
  initWorld();
}
function shake(t, ev) { let x = 0, y = 0; for (const [t0, p, d] of ev) { const u = t - t0; if (u < 0 || u > d) continue; const k = p * Math.pow(1 - u / d, 2); x += k * Math.sin(u * 71 + t0); y += k * Math.cos(u * 57 + t0 * 3); } return [x, y]; }
function camAt(x, y, z, t, sh = []) { if (window.CAMO) return Object.assign({ hx: 0, hy: 0 }, window.CAMO); const [sx, sy] = shake(t, sh), a = ta(t); return { x, y, z, hx: 1.6 * Math.sin(a * .9) + .8 * Math.sin(a * 2.3) + sx, hy: 1.3 * Math.sin(a * .7 + 1) + sy }; }

// ---------------------------------------------------------------- world pass
function world(t, cam, o, chars) {
  const a = ta(t);
  X.setTransform(1, 0, 0, 1, 0, 0); X.globalAlpha = 1; X.globalCompositeOperation = 'source-over';
  drawWater(X, cam);
  drawLayer(X, cam, L.far, .25, -1500, 820, 3600, 900);
  drawRays(X, a, o.rays ?? 1);
  drawLayer(X, cam, L.mid, .5, -2000, 760, 4200, 1000);
  drawKelp(X, cam, a, .72, '#1F5E5A', 10, 3, 700);
  // stage (rocks + characters) on its own canvas so caustics + depth tint land only on solid things
  SX.setTransform(1, 0, 0, 1, 0, 0); SX.clearRect(0, 0, 1080, 1920);
  layerXf(SX, cam, 1);
  const { x0, y0, w, h } = STAGE;
  SX.drawImage(L.stage, x0, y0, w, h);
  if (o.bg) { SX.globalAlpha = o.bg; SX.drawImage(L.stageBlur, x0, y0, w, h); SX.globalAlpha = 1; }
  if (chars && window.SIL) {     // thumbnail: backlit silhouette with a red danger rim
    const g = SX.createRadialGradient(540, 1000, 50, 540, 1000, 700); g.addColorStop(0, 'rgba(150,235,245,.75)'); g.addColorStop(1, 'rgba(150,235,245,0)');
    SX.save(); SX.setTransform(1, 0, 0, 1, 0, 0); SX.fillStyle = g; SX.fillRect(0, 0, 1080, 1920); SX.restore();
    TX.setTransform(1, 0, 0, 1, 0, 0); TX.clearRect(0, 0, 1080, 1920); TX.setTransform(SX.getTransform()); chars(TX);
    TX.setTransform(1, 0, 0, 1, 0, 0); TX.globalCompositeOperation = 'source-atop'; TX.fillStyle = '#050D14'; TX.fillRect(0, 0, 1080, 1920); TX.globalCompositeOperation = 'source-over';
    SX.save(); SX.setTransform(1, 0, 0, 1, 0, 0); SX.shadowColor = '#FF4B2B'; SX.shadowBlur = 28; SX.drawImage(TMP, 0, 0); SX.shadowBlur = 10; SX.drawImage(TMP, 0, 0); SX.restore();
  } else if (chars) chars(SX);
  drawCaustics(SX, cam, a, o.caust ?? .3);
  layerXf(SX, cam, 1); SX.globalCompositeOperation = 'source-atop';
  const dg = SX.createLinearGradient(0, 800, 0, 1950); dg.addColorStop(0, 'rgba(4,22,36,0)'); dg.addColorStop(1, 'rgba(2,12,22,.5)'); SX.fillStyle = dg; SX.fillRect(-2000, 0, 6000, 2400);
  SX.globalCompositeOperation = 'source-over';
  X.setTransform(1, 0, 0, 1, 0, 0); X.drawImage(SC, 0, 0);
  if (o.after) { layerXf(X, cam, 1); o.after(X); }
  drawKelp(X, cam, a, 1.25, '#06202A', 3, 11, 900);
  drawSnow(X, cam, a, [[.35, 40, 0, 11], [.8, 30, 1, 77], [1.8, 7, 2, 91]]);
  if (o.near !== 0) { X.globalAlpha = (o.near ?? 1) * .7; drawLayer(X, cam, L.near, 1.7, -800, 1290, 2600, 700); X.globalAlpha = 1; }
  X.setTransform(1, 0, 0, 1, 0, 0);
}

// ---------------------------------------------------------------- characters
const FEM = (o) => Object.assign({ kind: 'F', x: FHOME[0], y: FHOME[1], s: 1, yaw: .5, flip: -1, pap: .45 }, o);
const MAL = (o) => Object.assign({ kind: 'M', s: .62, yaw: .6, flip: 1, pap: .3 }, o);
function oct(ctx, o, sh = true) { if (sh) shadow(ctx, o.x, FLOOR + 8, 170 * o.s, 26 * o.s, .5); return drawOcto(ctx, o); }
function blinkAt(t, list) { let b = 0; for (const t0 of list) { const u = (t - t0) / .16; if (u > 0 && u < 1) b = Math.max(b, Math.sin(u * Math.PI)); } return b; }
const HECTO = 7;     // ring index of the male's hectocotylus (drawn on the visible side)
function hectoSpec(p, target, extra = {}) { return Object.assign({ mode: 'reach', target, p, a0: .55, approach: .02, sag: 25, wave: .03, speed: 3.5, hecto: true, restL: 4.2, w: 2.0 }, extra); }
const TIPW = [1740, 1466];      // where the hectocotylus tip ends up, near her

// male hidden in the crack: body clipped to the crack, the long arm free on the floor
function maleInCrack(ctx, t, p, extra = {}) {
  const o = MAL(Object.assign({ x: 612, y: 1340, flat: 1, rot: -.12, yaw: .9, t, pose: 'tuck', expr: 'nervous' }, extra));
  const arms = []; arms[HECTO] = hectoSpec(p, toLocal(o, extra.tip || TIPW), extra.hs || {}); o.arms = arms;
  ctx.save(); smooth(ctx, ROCK.crack); ctx.rect(668, 900, 3000, 700); ctx.clip('nonzero');
  const r = drawOcto(ctx, o); ctx.restore();
  return { o, r };
}

// ---------------------------------------------------------------- overlays (screen space)
const F_ = (sz, wgt = 700) => `${wgt} ${sz}px Poppins`;
function txt(s, x, y, sz, col, o = {}) {
  if (window.NOCAP) return;
  X.save(); X.setTransform(1, 0, 0, 1, 0, 0); X.globalAlpha = o.a ?? 1; X.translate(x, y); if (o.rot) X.rotate(o.rot); if (o.sc) X.scale(o.sc, o.sc);
  X.font = F_(sz, o.w || 700); X.textAlign = o.align || 'center'; X.textBaseline = 'middle'; if (o.ls) X.letterSpacing = o.ls + 'px';
  X.lineJoin = 'round'; X.lineWidth = o.lw ?? sz * .16; X.strokeStyle = o.ink || '#061019'; X.strokeText(s, 0, 0); X.fillStyle = col; X.fillText(s, 0, 0); X.restore();
}
function pill(s, x, y, col, a = 1, sz = 40, dot = true) {
  X.save(); X.setTransform(1, 0, 0, 1, 0, 0); X.globalAlpha = a; X.font = F_(sz); X.letterSpacing = '3px';
  const w = X.measureText(s).width + (dot ? 74 : 48), h = sz * 1.7;
  X.beginPath(); X.roundRect(x - w / 2, y - h / 2, w, h, h / 2); X.fillStyle = 'rgba(9,18,26,.9)'; X.fill(); X.lineWidth = 3; X.strokeStyle = rgba(col, .9); X.stroke();
  if (dot) { X.beginPath(); X.arc(x - w / 2 + 30, y, 9, 0, TAU); X.fillStyle = col; X.fill(); }
  X.fillStyle = '#FFFFFF'; X.textAlign = 'center'; X.textBaseline = 'middle'; X.fillText(s, x + (dot ? 14 : 0), y + 2); X.restore();
}
function stamp(s, x, y, col, t0, t, sz = 64, rot = -.1) {
  const u = t - t0; if (u < 0) return; const sc = lerp(1.35, 1, eback(clamp(u / .22), 2.5)), [jx, jy] = shake(t, [[t0 + .12, 6, .2]]);
  X.save(); X.setTransform(1, 0, 0, 1, x + jx, y + jy); X.rotate(rot); X.scale(sc, sc); X.globalAlpha = clamp(u / .08);
  X.font = F_(sz); X.letterSpacing = '6px'; const w = X.measureText(s).width + 60, h = sz * 1.55;
  X.fillStyle = 'rgba(6,14,20,.75)'; X.fillRect(-w / 2, -h / 2, w, h); X.lineWidth = 7; X.strokeStyle = col; X.strokeRect(-w / 2, -h / 2, w, h);
  X.fillStyle = col; X.textAlign = 'center'; X.textBaseline = 'middle'; X.fillText(s, 0, 4); X.restore();
}
function marker(x, y, rx, ry, t0, t, col = '#F2E35B') {      // hand-drawn circle, stroke draw-on
  const u = clamp((t - t0) / .4); if (u <= 0) return; X.save(); X.setTransform(1, 0, 0, 1, 0, 0); X.strokeStyle = col; X.lineWidth = 8; X.lineCap = 'round'; X.beginPath();
  for (let i = 0; i <= 60 * u; i++) { const a = -2 + TAU * 1.08 * i / 60, r = 1 + .06 * Math.sin(i * .4); const px = x + Math.cos(a) * rx * r, py = y + Math.sin(a) * ry * r; i ? X.lineTo(px, py) : X.moveTo(px, py); }
  X.stroke(); X.restore();
}
function scr(cam, p) { return [540 + cam.hx + (p[0] - cam.x) * cam.z, 960 + cam.hy + (p[1] - cam.y) * cam.z]; }
const DANGER = '#FF4B2B', GOLD = '#F5A623';
const KEY = { strangle: DANGER, eat: DANGER, grabbed: DANGER, eight: DANGER, wrap: DANGER, meal: DANGER, female: GOLD, octopuses: GOLD, male: '#8FD3FF', crack: GOLD, arm: GOLD,
  hectocotylus: GOLD, sperm: GOLD, distance: GOLD, pizza: GOLD, chihuahua: GOLD, yard: GOLD, alive: '#8FD3FF', months: GOLD, gone: '#B9C6D0', love: '#FF8FB5', dating: GOLD, hard: GOLD, safe: '#8FD3FF', interested: GOLD };
let CAPY = 1640;
function caption(t) {
  let cur = null;
  for (let i = 0; i < W.length; i++) { const w = W[i], nx = i + 1 < W.length ? W[i + 1].t0 : w.t1 + .6; if (t >= w.t0 && t < Math.min(nx, w.t1 + .45)) { cur = w; break; } }
  if (!cur) return;
  const raw = cur.w.replace(/[.,?!]/g, '').toLowerCase(), s = cur.w.replace(/[.,!]/g, '').toUpperCase();
  const sc = cur.t0 < .05 ? 1 : .78 + .22 * eback(clamp((t - cur.t0) / .1), 2.4), sz = s.length > 10 ? 84 : 100;
  txt(s, 540 + 4, CAPY + 7, sz, 'rgba(0,0,0,.45)', { sc, lw: 0 });
  txt(s, 540, CAPY, sz, KEY[raw] || '#FFFFFF', { sc, lw: sz * .17 });
}

// ---------------------------------------------------------------- ink cloud (censor for the meal)
function inkCloud(ctx, x, y, t0, t, R0 = 260) {
  const u = t - t0; if (u < 0) return 0; const k = eout(u / .55);
  for (let i = 0; i < 34; i++) {
    const a = hash(i * 3 + 1) * TAU, d = (.2 + hash(i * 5 + 2) * .85) * R0 * k, r = R0 * (.28 + hash(i * 7 + 3) * .35) * (.4 + .6 * k) * (1 + .15 * u);
    const px = x + Math.cos(a) * d + u * 26 + Math.sin(u * 1.3 + i) * 10, py = y + Math.sin(a) * d * .8 - u * 14 + Math.cos(u * 1.1 + i) * 8;
    const g = ctx.createRadialGradient(px, py, r * .1, px, py, r); g.addColorStop(0, 'rgba(6,10,18,.96)'); g.addColorStop(.7, 'rgba(10,16,28,.85)'); g.addColorStop(1, 'rgba(14,26,40,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(px, py, r, 0, TAU); ctx.fill();
  }
  return k;
}

// ---------------------------------------------------------------- shots
function femIdle(t, o = {}) { return FEM(Object.assign({ t: ta(t), blink: blinkAt(ta(t), [-0.8, 1.9, 4.4, 9.8, 19.0, 31.2]) }, o)); }
const CAM0 = [1985, 1215, 2.45], CAMV = [0, 0, .035];      // frame-0 framing + slow push (matched at the loop seam)

const SHOTS = [
  // A: hook. Her eye turns to camera. SHE EATS HIM by 0.0 s, zoom punch on "strangle".
  [0, CUT.A2, (t) => {
    const punch = eout((t - T.strangle) / .14) * (t > T.strangle ? 1 : 0);
    const z = CAM0[2] + CAMV[2] * t + .55 * punch, cy = CAM0[1] - 20 * punch;
    const cam = camAt(CAM0[0], cy, z, t, [[T.strangle, 14, .45]]);
    const lookU = sm(T.female + .1, T.female + .6, t);
    const pred = sm(T.strangle - .05, T.strangle + .25, t) * (1 - sm(T.male + .2, T.male + .5, t) * .6);
    const arms = []; arms[1] = { tip: lerp(-2.4, -7, pred), curl: lerp(.4, 1.2, pred) };
    const expr = exprBlend(exprBlend(exprBlend('smug', 'bored', sm(.05, .45, t)), 'cold', sm(T.mate - .3, T.mate, t)), 'predator', pred);
    expr.look = [lerp(-.8, 0, lookU), lerp(.1, 0, lookU)];
    world(t, cam, { bg: .85, caust: .25, near: 0 }, ctx => oct(ctx, femIdle(t, { expr, dark: .7 * pred, pap: .45 + .55 * pred, yaw: .45, arms })));
    CAPY = 1680;
    const hk = 1, pz = 1 + .1 * punch * (1 - clamp((t - T.strangle) / .4));
    txt('SHE EATS', 540, 250, 132, '#FFFFFF', { sc: hk * pz, ls: 4 }); txt('HIM', 540, 390, 150, DANGER, { sc: hk * pz, ls: 6 });
    pill('FEMALE OCTOPUS', 540, 520, GOLD, 1);
    if (t > T.strangle) pill('SOME SPECIES', 540, 615, '#8FD3FF', clamp((t - T.strangle) / .2), 32);
  }],
  // A2: ONE continuous travelling shot. She bolts after him across the floor, he scrambles for his rock, camera tracks with them.
  [CUT.A2, CUT.B, (t) => {
    const D = CUT.B - CUT.A2, u = clamp((t - CUT.A2) / D), s = t - CUT.A2;
    const mx = lerp(1420, 700, u), my = 1398 - 16 * Math.abs(Math.sin(s * 15));
    const fx = lerp(1930, 865, .65 * u + .35 * eio(u)), fy = 1262 + 14 * Math.sin(s * 9);
    const cam = camAt(lerp(1680, 800, u), 1300, 1.42, t, [[CUT.A2, 6, .3], [CUT.B - .25, 8, .25]]);
    world(t, cam, { caust: .3, near: .8 }, ctx => {
      // sand kicked up behind her
      for (let i = 0; i < 9; i++) { const k = ((s * 3 + i / 9) % 1), x = lerp(1980, 865, Math.max(0, u - .12 * k)) + 120, y = FLOOR - 10 - 40 * k; ctx.fillStyle = `rgba(150,200,205,${.35 * (1 - k)})`; ctx.beginPath(); ctx.arc(x + 30 * Math.sin(i * 2.3), y, 14 + 40 * k, 0, TAU); ctx.fill(); }
      const m = MAL({ x: mx, y: my, t, flip: -1, rot: -.35, yaw: .6, pose: 'swim', swimDir: 2.54, squeeze: .5 + .5 * Math.sin(s * 15), expr: 'scared' });
      shadow(ctx, mx, FLOOR + 8, 90, 16); drawOcto(ctx, m);
      const fo = FEM({ x: fx, y: fy, t: ta(t), flip: -1, rot: -.3, yaw: .55, pose: 'swim', swimDir: 2.6, squeeze: .35 + .35 * Math.sin(s * 9), expr: 'predator', dark: .9, pap: 1 });
      const a = []; a[7] = { mode: 'reach', target: toLocal(fo, [mx + 15, my - 35]), p: sm(.45, 1, u), a0: -.4, wave: .05, speed: 6 }; fo.arms = a;
      ctx.save(); ctx.globalAlpha = .18; drawOcto(ctx, Object.assign({}, fo, { x: fx + 70, alpha: .18 })); ctx.restore();     // speed ghost
      shadow(ctx, fx, FLOOR + 8, 170, 26); drawOcto(ctx, fo);
      bubbles(ctx, t, fx + 90, fy + 40, CUT.A2, 10, 41, 40, 1.4);
    });
    X.save(); X.globalCompositeOperation = 'screen';            // speed lines (world slides right as the camera travels left)
    for (let i = 0; i < 14; i++) { const y = 200 + hash(i * 3) * 1500, x = ((hash(i * 7) * 1600 + s * 2600) % 1600) - 300, w = 120 + hash(i) * 260; X.strokeStyle = `rgba(200,245,255,${.12 + .1 * hash(i * 5)})`; X.lineWidth = 3; X.beginPath(); X.moveTo(x, y); X.lineTo(x + w, y); X.stroke(); }
    X.restore();
    CAPY = 1680;
    txt('SHE EATS', 540, 250, 132, '#FFFFFF', { ls: 4 }); txt('HIM', 540, 390, 150, DANGER, { ls: 6 });
    pill('FEMALE OCTOPUS', 540, 520, GOLD, 1); pill('SOME SPECIES', 540, 615, '#8FD3FF', 1, 32);
  }],
  // B: wide. He creeps toward her, hits her danger zone, freezes, backs off.
  [CUT.B, CUT.C, (t) => {
    const u = t - CUT.B, cam = camAt(lerp(1640, 1580, u / 1.5), 1250, 1.0, t);
    const x = track([[0, 1180], [.55, 1360], [.85, 1370], [1.5, 1200]], u), fr = sm(.55, .7, u) * (1 - sm(1.0, 1.2, u));
    world(t, cam, { caust: .32 }, ctx => {
      oct(ctx, femIdle(t, { expr: 'bored', s: .95 }));
      ctx.save(); ctx.setLineDash([26, 18]); ctx.lineWidth = 7; ctx.strokeStyle = rgba(DANGER, .55 + .35 * fr); ctx.beginPath(); ctx.ellipse(FHOME[0], FHOME[1] + 60, 470, 330, 0, 0, TAU); ctx.stroke(); ctx.restore();
      oct(ctx, MAL({ x, y: 1400 - 6 * Math.abs(Math.sin(u * 9)) * (1 - fr), t: t, flip: u > 1 ? -1 : 1, expr: fr > .3 ? 'scared' : 'nervous', pose: 'idle', arms: Array(8).fill({ speed: 6 }), squeeze: .2 * fr }));
    });
    CAPY = 1650;
    const ps = scr(cam, [x, 1250]); pill('MALE', ps[0], ps[1] - 40, '#8FD3FF', clamp(u / .2), 34);
    const pd = scr(cam, [FHOME[0], FHOME[1] - 330]); if (fr > .05) pill('DANGER ZONE', Math.min(pd[0], 820), pd[1] - 80, DANGER, clamp(fr * 3), 34);
  }],
  // C: he squeezes into the crack (no bones -> flattens), then one long arm slides out
  [CUT.C, CUT.D1, (t) => {
    const u = t - CUT.C, ext = eio((t - T.stretches) / (CUT.D1 - T.stretches + .1));
    const cam = camAt(lerp(660, 1020, eio((t - T.stretches + .1) / 2.2)), lerp(1270, 1310, ext), lerp(1.45, .98, ext), t);   // widen so crack (him) + arm tip stay in frame
    const enter = sm(T.hides - .1, T.crack + .25, t);
    world(t, cam, { caust: .3 }, ctx => {
      oct(ctx, femIdle(t, { expr: 'bored', s: .95 }));
      if (enter < 1) {
        const x = lerp(860, 610, eio(enter * 1.3)), fl = sm(.5, 1, enter);
        ctx.save(); ctx.globalAlpha = 1; oct(ctx, MAL({ x, y: lerp(1410, 1370, enter), t, flat: fl, squeeze: 0, expr: 'nervous', yaw: .7, pose: 'tuck', alpha: 1 - sm(.8, 1, enter) }), enter < .6); ctx.restore();
        if (enter > .55) maleInCrack(ctx, t, .02);
      } else maleInCrack(ctx, t, Math.max(.02, ext), { expr: ext > .2 ? 'brave' : 'nervous' });
      bubbles(ctx, t, 640, 1360, T.crack, 7, 5, 20);
    });
    CAPY = 1680;
  }],
  // D1: close-up of the hectocotylus tip, labelled
  [CUT.D1, CUT.D2, (t) => {
    const u = t - CUT.D1, cam = camAt(lerp(1650, 1680, u / 2), 1420, lerp(3.0, 3.2, u / 2), t);
    let tipS;
    world(t, cam, { caust: .35, bg: .4 }, ctx => { oct(ctx, femIdle(t, { expr: 'bored', s: .95 })); const m = maleInCrack(ctx, t, 1, { expr: 'brave' }); const A = m.r.arms.find(a => a.i === HECTO); tipS = toWorld(m.o, A.P[A.P.length - 1]); });
    CAPY = 1700;
    const p = scr(cam, tipS);
    marker(p[0] - 8, p[1] - 4, 95, 70, T.hecto - .05, t);
    if (t > T.hecto - .05) { const a = clamp((t - T.hecto + .05) / .15); pill('HECTOCOTYLUS', 540, 470, GOLD, a, 48); txt('MODIFIED 3RD RIGHT ARM', 540, 565, 36, '#CFEFFF', { a, lw: 7 }); }
    if (t > T.hecto + .5) { const a = clamp((t - T.hecto - .5) / .2); txt('NO SUCKERS AT THE TIP', p[0] - 30, p[1] + 150, 34, '#FFFFFF', { a, lw: 7 }); }
  }],
  // D2: a sperm packet travels along the groove to the spoon tip
  [CUT.D2, CUT.D3, (t) => {
    const u = clamp((t - CUT.D2) / (CUT.D3 - CUT.D2)); let P = null, o = null;
    const cam0 = [lerp(1050, 1500, eio(u)), 1400, 1.9];
    const cam = camAt(cam0[0], cam0[1], cam0[2], t);
    world(t, cam, { caust: .35 }, ctx => {
      oct(ctx, femIdle(t, { expr: 'bored', s: .95 }));
      const m = maleInCrack(ctx, t, 1, { expr: 'brave' }); o = m.o; P = m.r.arms.find(a => a.i === HECTO).P;
      const k = Math.min(P.length - 2, Math.floor(lerp(3, P.length - 1, eio(u)))), f = (lerp(3, P.length - 1, eio(u))) % 1;
      const q = toWorld(o, [lerp(P[k][0], P[k + 1][0], f), lerp(P[k][1], P[k + 1][1], f)]);
      ctx.save(); ctx.translate(q[0], q[1]); ctx.rotate(Math.atan2(P[k + 1][1] - P[k][1], P[k + 1][0] - P[k][0]));
      const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 34); g.addColorStop(0, 'rgba(255,255,255,.9)'); g.addColorStop(1, 'rgba(180,240,255,0)'); ctx.fillStyle = g; ctx.fillRect(-34, -34, 68, 68);
      ctx.beginPath(); ctx.ellipse(0, -4, 16, 6, 0, 0, TAU); ctx.fillStyle = '#F4FBFF'; ctx.fill(); ctx.lineWidth = 2.5; ctx.strokeStyle = INK; ctx.stroke(); ctx.restore();
    });
    CAPY = 1700; pill('SPERM PACKET', 540, 470, '#8FD3FF', clamp((t - T.sperm) / .15), 40);
  }],
  // D3: pull back wide: the safe distance
  [CUT.D3, CUT.E, (t) => {
    const u = t - CUT.D3, cam = camAt(1260, 1230, lerp(.66, .62, u), t);
    world(t, cam, { caust: .3 }, ctx => { oct(ctx, femIdle(t, { expr: 'bored', s: .95 })); maleInCrack(ctx, t, 1, { expr: 'brave' }); });
    const a = scr(cam, [640, 1560]), b = scr(cam, [FHOME[0] - 140, 1560]), k = eout((t - T.safe) / .4);
    X.save(); X.strokeStyle = '#FFFFFF'; X.lineWidth = 6; X.beginPath(); X.moveTo(a[0], a[1] - 24); X.lineTo(a[0], a[1] + 24); X.moveTo(a[0], a[1]); X.lineTo(lerp(a[0], b[0], k), b[1]); if (k > .98) { X.moveTo(b[0], b[1] - 24); X.lineTo(b[0], b[1] + 24); } X.stroke(); X.restore();
    txt('SAFE DISTANCE', (a[0] + b[0]) / 2, a[1] + 70, 46, '#8FD3FF', { a: clamp((t - T.safe) / .2), lw: 9 });
    CAPY = 470;
  }],
  // E: pizza-guy gag (cutaway in the reef "yard"): chihuahua crab barks, box gets thrown over the fence
  [CUT.E, CUT.F1, (t) => pizzaShot(t)],
  // F1: she notices the arm tip, turns
  [CUT.F1, CUT.F2, (t) => {
    const u = t - CUT.F1, cam = camAt(lerp(1860, 1840, u), 1330, 1.55, t);
    const turn = sm(T.not - .1, T.not + .3, t);
    world(t, cam, { caust: .3, bg: .3 }, ctx => { maleInCrack(ctx, t, 1, { expr: 'brave', hs: { speed: 6, wave: .05 } }); oct(ctx, femIdle(t, { expr: exprBlend('bored', 'cold', turn), yaw: lerp(.45, .8, turn), look: [lerp(0, -.7, turn), .3 * turn] })); });
    CAPY = 1700;
  }],
  // F2: extreme close-up: her eye narrows, chromatophores flash dark, papillae rise
  [CUT.F2, CUT.F3, (t) => {
    const u = t - CUT.F2, k = sm(.0, .35, u), cam = camAt(1958, 1255, lerp(4.4, 4.8, u / .9), t, [[CUT.F2 + .02, 5, .3]]);
    const e = exprBlend('cold', 'predator', k); e.look = [-.6, .15];
    world(t, cam, { caust: .25, bg: 1, near: 0 }, ctx => oct(ctx, femIdle(t, { expr: e, yaw: .8, dark: .9 * k, pap: .45 + .55 * k })));
    CAPY = 1720;
  }],
  // F3: his side: the arm tip trembles, sweat, eyes in the crack
  [CUT.F3, CUT.F4, (t) => {
    const cam = camAt(640, 1330, 2.7, t, [[CUT.F3, 3, .4]]);
    world(t, cam, { caust: .25, bg: .7, near: 0 }, ctx => maleInCrack(ctx, t, 1, { expr: 'scared', hs: { speed: 14, wave: .06 } }));
    CAPY = 1700;
  }],
  // F4: "grabbed": she rises, arms spread wide, darkest colour; then the held breath (silence)
  [CUT.F4, CUT.G1, (t) => {
    const u = t - CUT.F4, rise = eout(u / .35), still = sm(T.grabbedE, T.grabbedE + .2, t);
    const cam = camAt(1900, 1170 - 30 * rise, lerp(1.45, 1.6, eio(u / 1.1)), t);
    world(t, cam, { caust: .25, rays: .6 }, ctx => { maleInCrack(ctx, t, 1, { expr: 'scared' }); oct(ctx, femIdle(t, { y: FHOME[1] - 120 * rise, pose: 'spread', expr: 'predator', yaw: .7, dark: 1, pap: 1, t: ta(CUT.F4) + u * lerp(1, .15, still), squeeze: -.1 * rise })); });
    X.fillStyle = `rgba(2,6,10,${.25 * still})`; X.fillRect(0, 0, 1080, 1920);
    CAPY = 1700;
  }],
  // G1: GRAB. She jets across, yanks him out, eight arms wrap in sequence, he drains pale and shrinks, ink bursts
  [CUT.G1, CUT.G2, (t) => grabShot(t)],
  // G2: silhouette inside the ink cloud (no gore, nothing shown)
  [CUT.G2, CUT.H, (t) => {
    const u = t - CUT.G2, cam = camAt(790, 1250, lerp(1.5, 1.35, u), t);
    let eyes = null;
    world(t, cam, { caust: .2, near: .6 }, ctx => {
      const f = FEM({ x: 800, y: 1300, t: ta(t), yaw: .6, flip: -1, expr: 'predator', dark: 1, pap: 1, pose: 'tuck', squeeze: .1 * Math.sin(u * 5) });
      TX.setTransform(1, 0, 0, 1, 0, 0); TX.clearRect(0, 0, 1080, 1920); TX.setTransform(ctx.getTransform()); drawOcto(TX, f);
      TX.setTransform(1, 0, 0, 1, 0, 0); TX.globalCompositeOperation = 'source-atop'; TX.fillStyle = '#040A10'; TX.fillRect(0, 0, 1080, 1920); TX.globalCompositeOperation = 'source-over';
      ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(TMP, 0, 0); ctx.restore();
      inkCloud(ctx, 790, 1330, CUT.G2 - .5, t, 330);
      eyes = [toWorld(f, [-14, -18]), toWorld(f, [20, -22])];
      bubbles(ctx, t, 780, 1180, T.meal + .1, 3, 71, 10, 2.5); bubbles(ctx, t, 820, 1150, CUT.G2, 9, 33, 70, 2.5);
    });
    for (const e of eyes) { const p = scr(cam, e); const g = X.createRadialGradient(p[0], p[1], 0, p[0], p[1], 40); g.addColorStop(0, 'rgba(255,200,120,.95)'); g.addColorStop(.3, 'rgba(255,120,60,.5)'); g.addColorStop(1, 'rgba(255,80,40,0)'); X.fillStyle = g; X.fillRect(p[0] - 40, p[1] - 40, 80, 80); }
    stamp('CENSORED BY INK', 540, 520, '#E8F4FF', CUT.G2 + .1, t, 50, -.08);
    if (t > T.meal) { const k = eback(clamp((t - T.meal - .1) / .3)); txt('*burp*', 760, 760, 60, '#CFEFFF', { a: clamp((t - T.meal - .1) / .1), sc: k, w: 500, lw: 8 }); }
    CAPY = 1700;
  }],
  // H: alternate ending: he escapes (jet propulsion), then fades with age
  [CUT.H, CUT.I, (t) => survivorShot(t)],
  // I: "That's his whole love story": three-panel comic
  [CUT.I, CUT.J, (t) => storyShot(t)],
  // J: her close-up, smug. Camera lands exactly on frame 0's pose and velocity -> hard cut loops.
  [CUT.J, DUR + 1, (t) => {
    const tt = t - DUR, cam = camAt(CAM0[0], CAM0[1], CAM0[2] + CAMV[2] * tt, t);
    const e = exprBlend('cold', 'smug', sm(CUT.J, CUT.J + .3, t)); e.look = [lerp(lerp(-.2, 0, sm(CUT.J, T.dating, t)), -.8, sm(T.hard + .05, DUR, t)), lerp(0, .1, sm(T.hard + .05, DUR, t))];
    world(t, cam, { bg: .85, caust: .25, near: 0 }, ctx => oct(ctx, femIdle(t, { expr: e, yaw: .45, arms: [undefined, { tip: -2.4, curl: .4 }] })));
    CAPY = 1680;
    if (t >= T.hard) { const pz = 1 + .12 * (1 - eout((t - T.hard) / .14)); txt('SHE EATS', 540, 250, 132, '#FFFFFF', { sc: pz, ls: 4 }); txt('HIM', 540, 390, 150, DANGER, { sc: pz, ls: 6 }); pill('FEMALE OCTOPUS', 540, 520, GOLD, 1); }
  }],
];

function pizzaShot(t) {
  const u = t - CUT.E, thr = T.throws, land = T.yard + .02;
  const bx = track([[thr - .2, -1395], [land, -830]], t, x => x), by = t < thr ? 1180 : t < land ? lerp(1180, 1462, (t - thr) / (land - thr)) - 520 * Math.sin(Math.PI * clamp((t - thr) / (land - thr))) : 1462;
  const cam = camAt(lerp(-1180, -1060, sm(thr, land, t)), 1330, 1.55, t, [[land, 9, .35]]);
  const bark = [T.aggressive, T.chihuahua, T.chihuahua + .3, T.chihuahua + .55, T.so2 - .1];
  const barkK = Math.max(...bark.map(b => (t - b > 0 && t - b < .25) ? Math.sin((t - b) / .25 * Math.PI) : 0));
  const scared = sm(T.aggressive, T.aggressive + .2, t) * (1 - sm(T.so2, T.throws, t));
  world(t, cam, { caust: .35 }, ctx => {
    // delivery octopus with cap + box
    const mx = track([[CUT.E, -1560], [T.cant, -1380], [T.aggressive, -1360], [T.aggressive + .3, -1420], [T.throws - .3, -1380]], t);
    const o = MAL({ x: mx, y: 1395, s: .7, t, yaw: .55, expr: scared > .3 ? 'scared' : t > T.so2 ? 'brave' : 'neutral', pose: 'idle', arms: Array(8).fill({ speed: 5 }) });
    const hold = t < thr + .05, wind = sm(thr - .35, thr - .05, t) * (1 - sm(thr, thr + .15, t));
    const top = [o.x + 20 - 60 * wind, o.y - 160 - 20 * wind];
    if (hold) { const a = []; a[0] = { mode: 'reach', target: toLocal(o, [top[0] - 50, top[1] + 20]), p: 1, a0: -1.2, wave: .02 }; a[7] = { mode: 'reach', target: toLocal(o, [top[0] + 50, top[1] + 20]), p: 1, a0: -1.6, wave: .02 }; o.arms = Object.assign(Array(8).fill({ speed: 5 }), a); }
    shadow(ctx, o.x, FLOOR + 8, 110, 18);
    const r = drawOcto(ctx, o);
    // cap
    const ct = toWorld(o, [-34 * o.yaw, -150]);
    ctx.save(); ctx.translate(ct[0], ct[1]); ctx.rotate(-.25); ctx.beginPath(); ctx.ellipse(0, 0, 40, 22, 0, Math.PI, 0); ctx.closePath(); ctx.fillStyle = '#2FB59A'; ctx.fill(); ctx.lineWidth = 3; ctx.strokeStyle = INK; ctx.stroke();
    ctx.beginPath(); ctx.ellipse(34, 2, 30, 8, .1, 0, TAU); ctx.fillStyle = '#23917B'; ctx.fill(); ctx.stroke(); ctx.restore();
    // pizza box
    const p = hold ? top : [bx, by], rot = hold ? 0 : (t - thr) * 9 * (t < land ? 1 : 0) + (t >= land ? .12 : 0);
    ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(rot); ctx.fillStyle = '#E9D6AE'; ctx.fillRect(-62, -16, 124, 32); ctx.lineWidth = 3.5; ctx.strokeStyle = INK; ctx.strokeRect(-62, -16, 124, 32);
    ctx.fillStyle = '#2FB59A'; ctx.font = F_(15); ctx.textAlign = 'center'; ctx.fillText('PIZZA', 0, 6); ctx.restore();
    if (t > land) { const k = t - land; for (let i = 0; i < 10; i++) { const a = Math.PI + hash(i) * Math.PI; ctx.fillStyle = `rgba(150,200,205,${.5 * clamp(1 - k)})`; ctx.beginPath(); ctx.arc(p[0] + Math.cos(a) * 60 * eout(k * 2), p[1] + 10 + Math.sin(a) * 30 * eout(k * 2), 12 + 10 * k, 0, TAU); ctx.fill(); } }
    // the "chihuahua": a tiny furious crab behind the fence
    crab(ctx, -880 + 25 * Math.sin(t * 3), 1440 - 40 * barkK, t, barkK);
  });
  if (barkK > .05) { const p = scr(cam, [-930, 1330]); txt('YIP!', p[0] + 20 * Math.sin(t * 40), p[1] - 40, 72, '#FFFFFF', { sc: .8 + .4 * barkK, rot: .15 }); }
  if (t > T.chihuahua - .1) pill('CHIHUAHUA', 760, 1170 - 330 * 0, GOLD, clamp((t - T.chihuahua + .1) / .2) * (1 - sm(T.so2, T.so2 + .2, t)), 34);
  if (t > land + .05) stamp('DELIVERED', 540, 470, '#8FD3FF', land + .05, t, 62, -.08);
  CAPY = 1700;
  txt('IT\'S LIKE…', 540, 300, 54, '#CFEFFF', { a: clamp((t - CUT.E) / .2) * (1 - sm(T.cant, T.cant + .2, t)), lw: 9 });
}
function crab(ctx, x, y, t, bark) {
  ctx.save(); ctx.translate(x, y);
  ctx.strokeStyle = INK; ctx.lineWidth = 3;
  for (const s of [-1, 1]) for (let k = 0; k < 3; k++) { ctx.beginPath(); ctx.moveTo(s * 20, 6); ctx.lineTo(s * (40 + k * 8), 14 + k * 6 - 8 * Math.abs(Math.sin(t * 20 + k))); ctx.lineTo(s * (46 + k * 10), 36); ctx.stroke(); }
  const cl = bark * .6; for (const s of [-1, 1]) { ctx.save(); ctx.translate(s * 30, -10); ctx.rotate(s * (-.6 - cl)); ctx.beginPath(); ctx.ellipse(s * 14, -18, 14, 20, 0, 0, TAU); ctx.fillStyle = '#D9A86C'; ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.moveTo(s * 14, -36); ctx.lineTo(s * 14, -18 + 10 * cl); ctx.stroke(); ctx.restore(); }
  ctx.beginPath(); ctx.ellipse(0, 0, 38, 24, 0, 0, TAU); const g = ctx.createRadialGradient(-10, -10, 4, 0, 0, 40); g.addColorStop(0, '#F2CB94'); g.addColorStop(1, '#B07A42'); ctx.fillStyle = g; ctx.fill(); ctx.stroke();
  for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(s * 10, -18); ctx.lineTo(s * 16, -42); ctx.stroke(); ctx.beginPath(); ctx.arc(s * 16, -48, 11, 0, TAU); ctx.fillStyle = '#FFFFFF'; ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.arc(s * 16 + 2, -47, 5, 0, TAU); ctx.fillStyle = '#000'; ctx.fill(); }
  ctx.beginPath(); ctx.moveTo(-12, 6); ctx.quadraticCurveTo(0, 6 + 16 * bark, 12, 6); ctx.fillStyle = '#3A0A10'; ctx.fill(); ctx.stroke();
  ctx.restore();
}

function grabShot(t) {
  const u = t - CUT.G1, lunge = eio(u / .3), M = [770, 1385];
  const fx = lerp(FHOME[0] - 140, 815, lunge), fy = lerp(FHOME[1] - 120, 1255, lunge);
  const cam = camAt(lerp(1150, 800, eout(u / .35)), lerp(1250, 1300, eout(u / .35)), lerp(1.0, 1.75, eout(u / .4)) + .08 * sm(.4, 2, u), t, [[T.eight + .25, 26, .55], [T.wrap, 8, .3]]);
  const drain = sm(.25, 1.3, u), pulled = sm(.18, .4, u);
  let fo;
  world(t, cam, { caust: .25, near: .5 }, ctx => {
    fo = FEM({ x: fx, y: fy, t: ta(t), yaw: .6, flip: -1, expr: 'predator', dark: 1, pap: 1, pose: u < .3 ? 'swim' : 'spread', swimDir: -Math.PI / 2 + 2.6, squeeze: .7 * (1 - lunge) });
    if (u > .25) {
      const arms = []; for (let i = 0; i < 8; i++) { const st = .3 + i * .12; arms[i] = { mode: 'wrap', c: toLocal(fo, M), r: 52 + (i % 3) * 10, p: eout((u - st) / .45), dir: i % 2 ? 1 : -1, a1: -1.2 + i * .9, sweep: 3.6 }; }
      fo.arms = arms; fo.pose = 'tuck';
    }
    if (u > .18) drawOcto(ctx, Object.assign({}, fo, { only: 'back' })); else oct(ctx, fo, false);
    // male yanked out of the crack, colour drains, he shrinks
    if (u < .18) maleInCrack(ctx, t, 1, { expr: 'scared' });
    else drawOcto(ctx, MAL({ x: lerp(640, M[0], pulled), y: lerp(1420, M[1] - 20, pulled), s: lerp(.5, .38, drain), t, rot: .4 * Math.sin(u * 14) * (1 - drain), expr: 'scared', pale: drain, pose: 'tuck', squeeze: .4 * drain }));
    if (u > .18) drawOcto(ctx, Object.assign({}, fo, { only: 'near' }));
    // sucker grip pops
    for (let i = 0; i < 8; i++) { const tp = CUT.G1 + .3 + i * .12 + .35; if (t > tp && t < tp + .25) { const k = (t - tp) / .25, a = i * .9; ctx.strokeStyle = `rgba(255,255,255,${1 - k})`; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(M[0] + Math.cos(a) * 60, M[1] - 20 + Math.sin(a) * 60, 10 + 30 * k, 0, TAU); ctx.stroke(); } }
    bubbles(ctx, t, 900, 1300, CUT.G1 + .1, 14, 21, 80, 1.8);
    if (u < .35) { ctx.strokeStyle = 'rgba(220,250,255,.5)'; ctx.lineWidth = 6; for (let i = 0; i < 6; i++) { ctx.beginPath(); ctx.moveTo(fx + 120 + i * 40, fy - 120 + i * 50); ctx.lineTo(fx + 400 + i * 60, fy - 120 + i * 50); ctx.stroke(); } }
    inkCloud(ctx, 790, 1320, T.and4, t, 300);
  });
  if (u < .12) { X.fillStyle = `rgba(255,240,220,${.35 * (1 - u / .12)})`; X.fillRect(0, 0, 1080, 1920); }
  const k8 = clamp((t - T.eight) / .15);
  if (t < T.and4 + .1) txt('8 ARMS', 540, 400, 110, DANGER, { a: k8 * (1 - sm(T.and4 - .1, T.and4 + .1, t)), sc: eback(k8, 2) });
  CAPY = 1700;
}

function survivorShot(t) {
  const u = t - CUT.H;
  // jet propulsion: mantle squeezes, burst, glide and slow down (sum of decaying pulses)
  const pulses = [0, .75, 1.55, 2.5].map(p => p * (1 + .15 * sm(1, 3, u)));
  let d = 0, q = 0; for (const p of pulses) { const v = u - p; if (v > 0) { d += 120 * (1 - Math.exp(-v / .3)) * (1 - .35 * sm(1.4, 3, u)); q = Math.max(q, Math.exp(-Math.pow((v - .08) / .08, 2))); } }
  const dir = [-.5, -.86], mx = 760 + dir[0] * d, my = 1150 + dir[1] * d - 30 * u;
  const age = sm(T.few - .1, T.gone + .3, t), ghost = sm(T.gone, T.gone + .35, t);
  const cam = camAt(lerp(700, mx + 30, .85), lerp(1150, my + 60, .9), 1.9, t);
  world(t, cam, { caust: .2, rays: 1.2 }, ctx => {
    const o = MAL({ x: mx, y: my - ghost * 140 * (t - T.gone), s: .62, t, rot: -.5, yaw: .6, pose: 'swim', swimDir: Math.PI / 2 + .3, squeeze: q * (1 - ghost), expr: age > .5 ? 'drained' : 'brave', pale: Math.max(age * .8, ghost), alpha: 1 - .55 * ghost, armK: 1 - .25 * age });
    drawOcto(ctx, o);
    if (ghost > .02) { const h = toWorld(o, [-30, -190]); ctx.save(); ctx.globalAlpha = ghost; ctx.lineWidth = 8; ctx.strokeStyle = '#FFF2B0'; ctx.beginPath(); ctx.ellipse(h[0], h[1], 46, 14, -.4, 0, TAU); ctx.stroke(); ctx.restore(); }
    for (const p of pulses) bubbles(ctx, t, mx + 40, my + 60, CUT.H + p + .05, 5, Math.floor(p * 10) + 3, 18, 1.2);
  });
  pill('IF HE ESCAPES…', 540, 300, '#8FD3FF', clamp(u / .2) * (1 - sm(T.few - .2, T.few, t)), 40);
  stamp('MONTHS LATER', 540, 330, '#E8F4FF', T.few, t, 66, -.07);
  if (t > T.gone) pill('MALES DIE AFTER MATING', 540, 470, '#B9C6D0', clamp((t - T.gone) / .2), 32);
  CAPY = 1700;
}

function storyShot(t) {
  const cam = camAt(1300, 1150, .7, t);
  world(t, cam, { caust: .2, bg: 1, near: 0 }, null);
  X.fillStyle = 'rgba(3,10,16,.62)'; X.fillRect(0, 0, 1080, 1920);
  txt('HIS WHOLE LOVE STORY', 540, 230, 64, '#FFFFFF', { a: clamp((t - CUT.I) / .2), lw: 11 });
  const P = [[T.thats, 'MEETS HER'], [T.whole - .05, 'ONE LONG ARM'], [T.love, 'THE END']];
  P.forEach(([t0, lab], i) => {
    const k = eback(clamp((t - t0) / .22), 1.8); if (t < t0) return;
    const y = 340 + i * 440, x = 90, w = 900, h = 400;
    X.save(); X.translate(540, y + h / 2); X.rotate((i - 1) * .025); X.scale(k, k); X.translate(-540, -(y + h / 2));
    X.beginPath(); X.roundRect(x, y, w, h, 18); X.fillStyle = ['#1D6A80', '#17576C', '#0E3344'][i]; X.fill(); X.lineWidth = 8; X.strokeStyle = '#F4F7FA'; X.stroke();
    X.save(); X.beginPath(); X.roundRect(x, y, w, h, 18); X.clip();
    if (i === 0) { drawOcto(X, MAL({ x: 330, y: y + 210, s: .75, t: t, expr: 'love', yaw: .6 })); drawOcto(X, FEM({ x: 760, y: y + 190, s: .62, t: t, expr: 'bored', yaw: .5 })); }
    if (i === 1) { X.fillStyle = '#05121A'; X.beginPath(); X.ellipse(200, y + 230, 60, 170, .1, 0, TAU); X.fill(); const o = MAL({ x: 200, y: y + 220, s: .7, t, flat: 1, yaw: .9, expr: 'brave', pose: 'tuck' }); const a = []; a[HECTO] = hectoSpec(1, toLocal(o, [900, y + 330]), { restL: 3.2 }); o.arms = a; drawOcto(X, o); }
    if (i === 2) { inkCloud(X, 470, y + 220, t0 - .4, t, 170); drawOcto(X, MAL({ x: 760, y: y + 210 - 30 * (t - t0), s: .55, t, expr: 'drained', pale: 1, alpha: .55, pose: 'swim', swimDir: Math.PI / 2 })); X.lineWidth = 6; X.strokeStyle = '#FFF2B0'; X.beginPath(); X.ellipse(745, y + 95 - 30 * (t - t0), 36, 11, -.2, 0, TAU); X.stroke(); }
    X.restore();
    X.restore();
    txt(lab, 540, y + h - 40, 40, '#FFFFFF', { lw: 8, sc: k });
  });
  CAPY = 1760;
}

function frame(t) {
  X.setTransform(1, 0, 0, 1, 0, 0); X.globalAlpha = 1; X.filter = 'none';
  const S = SHOTS.find(s => t >= s[0] && t < s[1]) || SHOTS[SHOTS.length - 1];
  S[2](t);
  X.setTransform(1, 0, 0, 1, 0, 0); X.globalAlpha = 1;
  if (!window.NOCAP) caption(t);
}
