// Octopus puppet rig (canvas 2D, ink outline + fake-3D shading). Arms = muscular hydrostats:
// centreline built by integrating curvature (traveling bend base->tip, delayed tip curl), width tapers,
// volume conserved (stretched arm gets thinner: w ~ 1/sqrt(stretch)). Pupils stay horizontal whatever the body rotation.
const PAL = {
  F: { base: '#D9482B', light: '#FF8F63', dark: '#7E1E16', spot: '#6A140E', belly: '#F2A07C', sucker: '#FFE0CC', ring: '#A9503A', ink: '#1E0B0F', iris: '#F6B83C', rim: '#9FE9FF', glow: '#FF9C6B', web: '#B23A22' },
  M: { base: '#79B2E2', light: '#D2EAFF', dark: '#2C5A8A', spot: '#28507E', belly: '#B6D8F6', sucker: '#EEF6FF', ring: '#5A84B2', ink: '#0B1626', iris: '#EAD27C', rim: '#D6F8FF', glow: '#B4E8FF', web: '#5E93C4' },
};
const PALE = '#DCE4E8';
// expressions: lidT/lidB 0..1 closure, tilt (+ = angry, inner corner down), pup = pupil height factor, look, brow -1 worried..+1 angry,
// mouth: flat|smile|smirk|frown|wavy|o|grin, sweat, blush
const EXPR = {
  neutral: { lidT: .18, lidB: .05, tilt: 0, pup: .34, look: [0, 0], brow: 0, mouth: 'flat' },
  bored: { lidT: .52, lidB: .12, tilt: -.05, pup: .26, look: [.3, .1], brow: -.1, mouth: 'flat' },
  cold: { lidT: .42, lidB: .2, tilt: .12, pup: .22, look: [0, 0], brow: .3, mouth: 'flat' },
  predator: { lidT: .4, lidB: .26, tilt: .38, pup: .5, look: [.2, 0], brow: 1, mouth: 'grin', horn: 1 },
  smug: { lidT: .46, lidB: .1, tilt: -.1, pup: .3, look: [0, 0], brow: .2, browAsym: 1, mouth: 'smirk' },
  curious: { lidT: .08, lidB: 0, tilt: -.1, pup: .4, look: [.3, -.1], brow: -.3, mouth: 'o' },
  nervous: { lidT: .12, lidB: .05, tilt: -.28, pup: .3, look: [.3, 0], brow: -1, mouth: 'wavy', sweat: 1 },
  scared: { lidT: 0, lidB: 0, tilt: -.35, pup: .18, look: [0, 0], brow: -1, mouth: 'o', sweat: 1, small: 1 },
  brave: { lidT: .2, lidB: .12, tilt: .22, pup: .36, look: [.4, 0], brow: .7, mouth: 'flat', sweat: .6 },
  love: { lidT: .1, lidB: 0, tilt: -.15, pup: .4, look: [.3, -.1], brow: -.4, mouth: 'smile', blush: 1, heart: 1 },
  drained: { lidT: .5, lidB: .1, tilt: -.25, pup: .2, look: [0, .3], brow: -.8, mouth: 'frown' },
  happy: { lidT: .1, lidB: .25, tilt: -.1, pup: .38, look: [0, 0], brow: -.2, mouth: 'smile' },
};
function exprBlend(a, b, u) {
  const A = EXPR[a] || a, B = EXPR[b] || b, o = {};
  for (const k of new Set([...Object.keys(A), ...Object.keys(B)])) {
    const x = A[k], y = B[k];
    if (Array.isArray(x) || Array.isArray(y)) { const xa = x || [0, 0], ya = y || [0, 0]; o[k] = [lerp(xa[0], ya[0], u), lerp(xa[1], ya[1], u)]; }
    else if (typeof x === 'number' || typeof y === 'number') o[k] = lerp(x || 0, y || 0, u);
    else o[k] = u < .5 ? (x ?? y) : (y ?? x);
  }
  return o;
}

function Col(o) {
  const p = PAL[o.kind], pale = o.pale || 0, dk = o.dark || 0;
  return k => { let c = p[k]; if (k !== 'ink' && k !== 'iris' && k !== 'rim') { c = mix(c, PALE, pale * (k === 'sucker' ? .3 : .85)); c = mix(c, k === 'dark' || k === 'spot' ? '#1A0606' : p.dark, dk * .55); } return c; };
}

// ---- arm geometry -------------------------------------------------------
const NSEG = 24;
function armFree(b, a0, L, sp, t) {
  const P = [[b[0], b[1]]]; let a = a0, x = b[0], y = b[1];
  const ds = L / NSEG, w = sp.speed ?? 2.2, ph = sp.phase || 0, lag = sp.lag ?? .14;
  const curlT = (sp.tip ?? 2.4) * (1 + .35 * Math.sin((t - lag) * w * .8 + ph));
  for (let k = 1; k <= NSEG; k++) {
    const s = k / NSEG;
    const kap = (sp.curl || 0) + (sp.wave ?? .9) * Math.sin(TAU * s * (sp.k ?? 1.1) - t * w + ph) * (.25 + s) + curlT * sm(.55, 1, s);
    a += kap * (Math.PI / NSEG) * (sp.dir || 1);
    x += Math.cos(a) * ds; y += Math.sin(a) * ds; P.push([x, y]);
  }
  return P;
}
function bez(p0, p1, p2, p3, u) { const v = 1 - u; return [v * v * v * p0[0] + 3 * v * v * u * p1[0] + 3 * v * u * u * p2[0] + u * u * u * p3[0], v * v * v * p0[1] + 3 * v * v * u * p1[1] + 3 * v * u * u * p2[1] + u * u * u * p3[1]]; }
function resample(P, n) {
  const d = [0]; for (let i = 1; i < P.length; i++) d.push(d[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
  const L = d[d.length - 1], out = []; let j = 0;
  for (let k = 0; k <= n; k++) { const s = L * k / n; while (j < P.length - 2 && d[j + 1] < s) j++; const u = (s - d[j]) / Math.max(1e-6, d[j + 1] - d[j]); out.push([lerp(P[j][0], P[j + 1][0], u), lerp(P[j][1], P[j + 1][1], u)]); }
  return { P: out, L };
}
// reach: arm extends along a bezier toward a target (local coords), progress p, with a small traveling wave
function armReach(b, a0, sp, t) {
  const T = sp.target, d = Math.hypot(T[0] - b[0], T[1] - b[1]);
  const p1 = [b[0] + Math.cos(a0) * d * .35, b[1] + Math.sin(a0) * d * .35];
  const ap = sp.approach ?? Math.atan2(T[1] - b[1], T[0] - b[0]);
  const p2 = [T[0] - Math.cos(ap) * d * .3, T[1] - Math.sin(ap) * d * .3 + (sp.sag || 0)];
  const pr = clamp(sp.p ?? 1), raw = [];
  for (let k = 0; k <= 40; k++) raw.push(bez(b, p1, p2, T, pr * k / 40));
  const { P, L } = resample(raw, NSEG);
  const amp = (sp.wave ?? .035) * L, w = sp.speed ?? 3;
  for (let k = 1; k <= NSEG; k++) {      // lateral traveling wave
    const s = k / NSEG, i0 = Math.max(0, k - 1), dx = P[k][0] - P[i0][0], dy = P[k][1] - P[i0][1], n = Math.hypot(dx, dy) || 1;
    const off = amp * Math.sin(TAU * s * 1.4 - t * w + (sp.phase || 0)) * Math.sin(Math.PI * s);
    P[k][0] += -dy / n * off; P[k][1] += dx / n * off;
  }
  if (sp.tipCurl) { // curl the last 20% around
    let a = Math.atan2(P[NSEG - 5][1] - P[NSEG - 6][1], P[NSEG - 5][0] - P[NSEG - 6][0]), x = P[NSEG - 5][0], y = P[NSEG - 5][1], ds = L / NSEG;
    for (let k = NSEG - 4; k <= NSEG; k++) { a += sp.tipCurl * .45; x += Math.cos(a) * ds; y += Math.sin(a) * ds; P[k] = [x, y]; }
  }
  return P;
}
// wrap: base -> entry point on circle (c, r) -> sweep around it by p*sweep
function armWrap(b, a0, sp) {
  const [cx, cy] = sp.c, r = sp.r, a1 = sp.a1 ?? Math.atan2(b[1] - cy, b[0] - cx) + (sp.dir || 1) * .9;
  const E = [cx + Math.cos(a1) * r, cy + Math.sin(a1) * r], d = Math.hypot(E[0] - b[0], E[1] - b[1]);
  const tg = a1 + (sp.dir || 1) * Math.PI / 2;
  const raw = [];
  for (let k = 0; k <= 20; k++) raw.push(bez(b, [b[0] + Math.cos(a0) * d * .4, b[1] + Math.sin(a0) * d * .4], [E[0] - Math.cos(tg) * d * .35, E[1] - Math.sin(tg) * d * .35], E, k / 20));
  const sw = (sp.sweep ?? 4.4) * clamp(sp.p ?? 1);
  for (let k = 1; k <= 30; k++) { const a = a1 + (sp.dir || 1) * sw * k / 30, rr = r * (1 - .18 * k / 30); raw.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]); }
  if (sp.p !== undefined && sp.p < 1e-3) raw.length = 21;
  return resample(raw, NSEG).P;
}

function drawArm(ctx, P, w0, C, o, sp, depth) {
  const n = P.length - 1, lw = 2.8 / o.s, hect = sp.hecto;
  const W = [], N = [];
  for (let k = 0; k <= n; k++) {
    const s = k / n, a = P[Math.max(0, k - 1)], b = P[Math.min(n, k + 1)], dx = b[0] - a[0], dy = b[1] - a[1], m = Math.hypot(dx, dy) || 1;
    N.push([-dy / m, dx / m]);
    W.push(Math.max(.9 / o.s * 1.6, w0 * Math.pow(1 - (hect ? .55 : .9) * s, .85) * (hect && s > .86 ? 1 + .5 * Math.sin((s - .86) / .14 * Math.PI) : 1)));
  }
  const Ls = P.map((p, k) => [p[0] + N[k][0] * W[k] / 2, p[1] + N[k][1] * W[k] / 2]), Rs = P.map((p, k) => [p[0] - N[k][0] * W[k] / 2, p[1] - N[k][1] * W[k] / 2]);
  const shape = [...Ls, ...Rs.reverse()];
  const back = depth < 0;
  ctx.save();
  smooth(ctx, shape); ctx.fillStyle = back ? mix(C('base'), C('dark'), .45) : C('base'); ctx.fill();
  ctx.clip();
  // tube shading: dark underside, light top, per segment
  const sg = sp.side || 1;
  ctx.lineCap = 'round';
  for (let k = 0; k < n; k++) {
    const q = (P, f) => [P[k][0] + N[k][0] * W[k] * f * sg, P[k][1] + N[k][1] * W[k] * f * sg], r = (f) => [P[k + 1][0] + N[k + 1][0] * W[k + 1] * f * sg, P[k + 1][1] + N[k + 1][1] * W[k + 1] * f * sg];
    ctx.strokeStyle = rgba(C('dark'), back ? .5 : .42); ctx.lineWidth = W[k] * .42;
    let a = q(P, -.42), b = r(-.42); ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
    ctx.strokeStyle = rgba(C('light'), back ? .18 : .4); ctx.lineWidth = W[k] * .2;
    a = q(P, .26); b = r(.26); ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
  }
  // wet specular streak
  if (!back) { ctx.strokeStyle = 'rgba(255,255,255,.5)'; ctx.lineWidth = Math.max(1 / o.s, w0 * .07); ctx.beginPath(); for (let k = 1; k < n * .7; k++) { const p = [P[k][0] + N[k][0] * W[k] * .3 * sg, P[k][1] + N[k][1] * W[k] * .3 * sg]; k === 1 ? ctx.moveTo(...p) : ctx.lineTo(...p); } ctx.stroke(); }
  // chromatophore dots
  const R = rng(sp.seed || 7);
  ctx.fillStyle = rgba(C('spot'), .35 + .4 * (o.dark || 0));
  for (let k = 1; k < n - 2; k += 1) if (R() < .6) { const f = (R() - .3) * .7 * sg; ctx.beginPath(); ctx.arc(P[k][0] + N[k][0] * W[k] * f, P[k][1] + N[k][1] * W[k] * f, W[k] * (.06 + R() * .06), 0, TAU); ctx.fill(); }
  ctx.restore();
  // suckers: two staggered rows on the underside edge (none near the hectocotylus tip)
  if (!back || o.s * w0 > 14) {
    for (let k = 2; k < n; k++) {
      const s = k / n; if (hect && s > .78) continue;
      for (const row of [0, 1]) {
        const rr = W[k] * .17; if (rr * o.s < 1.3) continue;
        const kk = k + row * .5, i = Math.min(n, Math.floor(kk));
        const f = -(.36 + row * .14) * sg, px = P[i][0] + N[i][0] * W[i] * f, py = P[i][1] + N[i][1] * W[i] * f;
        ctx.beginPath(); ctx.arc(px, py, rr, 0, TAU); ctx.fillStyle = back ? mix(C('sucker'), C('dark'), .4) : C('sucker'); ctx.fill();
        ctx.lineWidth = lw * .6; ctx.strokeStyle = C('ring'); ctx.stroke();
        ctx.beginPath(); ctx.arc(px, py, rr * .4, 0, TAU); ctx.fillStyle = C('ring'); ctx.fill();
      }
    }
  }
  smooth(ctx, shape); ctx.lineWidth = lw; ctx.lineJoin = 'round'; ctx.strokeStyle = C('ink'); ctx.stroke();
  if (hect) { // spermatophoric groove + spoon-shaped ligula
    ctx.strokeStyle = rgba(C('dark'), .8); ctx.lineWidth = lw * .8; ctx.beginPath();
    for (let k = 3; k < n - 2; k++) { const p = [P[k][0] + N[k][0] * W[k] * .1 * sg, P[k][1] + N[k][1] * W[k] * .1 * sg]; k === 3 ? ctx.moveTo(...p) : ctx.lineTo(...p); } ctx.stroke();
    const e = P[n], dx = P[n][0] - P[n - 2][0], dy = P[n][1] - P[n - 2][1], a = Math.atan2(dy, dx);
    ctx.save(); ctx.translate(e[0], e[1]); ctx.rotate(a);
    const sw = w0 * .95;
    ctx.beginPath(); ctx.ellipse(-sw * .3, 0, sw * 1.05, sw * .62, 0, 0, TAU); ctx.fillStyle = C('light'); ctx.fill(); ctx.lineWidth = lw; ctx.strokeStyle = C('ink'); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(-sw * .2, sw * .05, sw * .7, sw * .32, 0, 0, TAU); ctx.fillStyle = rgba(C('dark'), .55); ctx.fill();
    ctx.restore();
  }
  // subsurface glow at thin tips
  if (!back && sp.glow !== 0) { const e = P[n]; ctx.save(); ctx.globalCompositeOperation = 'screen'; const g = ctx.createRadialGradient(e[0], e[1], 0, e[0], e[1], w0 * .9); g.addColorStop(0, rgba(C('glow'), .55)); g.addColorStop(1, rgba(C('glow'), 0)); ctx.fillStyle = g; ctx.fillRect(e[0] - w0, e[1] - w0, w0 * 2, w0 * 2); ctx.restore(); }
  return P;
}

// ---- body --------------------------------------------------------------
function blobPts(cx, cy, rx, ry, rot, pap, seed, n = 56) {
  const P = [];
  for (let i = 0; i < n; i++) {
    const a = TAU * i / n, bump = 1 + pap * (.035 * Math.sin(a * 19 + seed) + .025 * Math.sin(a * 31 + seed * 3)) + (i % 7 === 0 ? pap * .05 : 0);
    const x = Math.cos(a) * rx * bump, y = Math.sin(a) * ry * bump;
    P.push([cx + x * Math.cos(rot) - y * Math.sin(rot), cy + x * Math.sin(rot) + y * Math.cos(rot)]);
  }
  return P;
}
function shadeBlob(ctx, P, C, o, cx, cy, rx, ry, seed, spots = 34) {
  const lw = 2.8 / o.s;
  smooth(ctx, P); const g = ctx.createRadialGradient(cx - rx * .35, cy - ry * .45, rx * .1, cx, cy, Math.max(rx, ry) * 1.15);
  g.addColorStop(0, C('light')); g.addColorStop(.45, C('base')); g.addColorStop(1, C('dark')); ctx.fillStyle = g; ctx.fill();
  ctx.save(); smooth(ctx, P); ctx.clip();
  const R = rng(seed); ctx.fillStyle = rgba(C('spot'), .3 + .45 * (o.dark || 0));
  for (let i = 0; i < spots; i++) { const a = R() * TAU, d = Math.sqrt(R()) * .95; ctx.beginPath(); ctx.ellipse(cx + Math.cos(a) * rx * d, cy + Math.sin(a) * ry * d, rx * (.03 + R() * .05), ry * (.025 + R() * .04), R() * 3, 0, TAU); ctx.fill(); }
  // rim light from the surface (top edge), then specular
  ctx.translate(0, ry * .1); smooth(ctx, P); ctx.lineWidth = rx * .12; ctx.strokeStyle = rgba(C('rim'), .38); ctx.stroke(); ctx.translate(0, -ry * .1);
  ctx.beginPath(); ctx.ellipse(cx - rx * .38, cy - ry * .5, rx * .26, ry * .13, -.5, 0, TAU); ctx.fillStyle = 'rgba(255,255,255,.42)'; ctx.fill();
  ctx.beginPath(); ctx.ellipse(cx - rx * .45, cy - ry * .55, rx * .08, ry * .05, -.5, 0, TAU); ctx.fillStyle = 'rgba(255,255,255,.9)'; ctx.fill();
  ctx.restore();
  smooth(ctx, P); ctx.lineWidth = lw; ctx.strokeStyle = C('ink'); ctx.stroke();
}

function drawEye(ctx, ex, ey, re, C, o, E, near, side) {
  const lw = 2.6 / o.s;
  // socket bulge
  ctx.beginPath(); ctx.arc(ex, ey, re * 1.18, 0, TAU); ctx.fillStyle = C('base'); ctx.fill(); ctx.lineWidth = lw; ctx.strokeStyle = C('ink'); ctx.stroke();
  ctx.save(); ctx.beginPath(); ctx.arc(ex, ey, re, 0, TAU); ctx.clip();
  ctx.fillStyle = '#F5EFD9'; ctx.fillRect(ex - re, ey - re, re * 2, re * 2);
  const lk = E.look || [0, 0], lx = (o.look ? o.look[0] : lk[0]) * o.flip, ly = o.look ? o.look[1] : lk[1];
  // look is given in screen space -> rotate into body space so the gaze stays world-correct
  const cr = Math.cos(-o.rot), sr = Math.sin(-o.rot);
  const ix = ex + (lx * cr - ly * sr) * re * .34 * o.flip, iy = ey + (lx * sr + ly * cr) * re * .34;
  const ir = re * .74;
  const ig = ctx.createRadialGradient(ix, iy, ir * .2, ix, iy, ir); ig.addColorStop(0, mix(C('iris'), '#FFFFFF', .25)); ig.addColorStop(1, mix(C('iris'), '#6A3A00', .45));
  ctx.beginPath(); ctx.arc(ix, iy, ir, 0, TAU); ctx.fillStyle = ig; ctx.fill();
  // horizontal rectangular pupil: counter-rotate so it stays level with the horizon
  ctx.save(); ctx.translate(ix, iy); ctx.rotate(-o.rot * o.flip);
  const pw = ir * 1.25, ph = ir * 2 * (E.pup ?? .34);
  ctx.beginPath(); ctx.roundRect(-pw / 2, -ph / 2, pw, ph, ph / 2); ctx.fillStyle = '#0A0608'; ctx.fill();
  ctx.restore();
  ctx.beginPath(); ctx.arc(ix - ir * .38, iy - ir * .42, ir * .2, 0, TAU); ctx.fillStyle = '#FFFFFF'; ctx.fill();
  ctx.beginPath(); ctx.arc(ix + ir * .3, iy + ir * .3, ir * .08, 0, TAU); ctx.fill();
  // lids (skin), tilted by expression (inner corner = toward face centre)
  const bl = clamp((o.blink || 0)), lt = lerp(E.lidT ?? .15, 1.02, bl), lb = lerp(E.lidB ?? .05, 0, bl);
  const tilt = (E.tilt || 0) * side;
  const yT = ey - re + 2 * re * lt * .5 * (1 + 0) , yB = ey + re - 2 * re * lb * .5;
  ctx.fillStyle = C('base');
  ctx.beginPath(); ctx.moveTo(ex - re * 1.3, ey - re * 1.3); ctx.lineTo(ex + re * 1.3, ey - re * 1.3); ctx.lineTo(ex + re * 1.3, yT * 1 + re * tilt * 1.1 * 1); ctx.lineTo(ex - re * 1.3, yT - re * tilt * 1.1); ctx.closePath(); ctx.fill();
  ctx.beginPath(); ctx.moveTo(ex - re * 1.3, yT - re * tilt * 1.1); ctx.lineTo(ex + re * 1.3, yT + re * tilt * 1.1); ctx.lineWidth = lw * 1.3; ctx.strokeStyle = C('ink'); ctx.stroke();
  if (lb > .01) { ctx.beginPath(); ctx.moveTo(ex - re * 1.3, ey + re * 1.3); ctx.lineTo(ex + re * 1.3, ey + re * 1.3); ctx.lineTo(ex + re * 1.3, yB); ctx.lineTo(ex - re * 1.3, yB); ctx.closePath(); ctx.fill(); ctx.beginPath(); ctx.moveTo(ex - re * 1.3, yB); ctx.lineTo(ex + re * 1.3, yB); ctx.lineWidth = lw; ctx.stroke(); }
  ctx.restore();
  ctx.beginPath(); ctx.arc(ex, ey, re, 0, TAU); ctx.lineWidth = lw; ctx.strokeStyle = C('ink'); ctx.stroke();
  if (o.kind === 'F' && near) { // three lash flicks on the upper lid
    const yy = yT; ctx.lineWidth = lw * 1.1; ctx.lineCap = 'round';
    for (let i = 0; i < 3; i++) { const x0 = ex + re * (.1 + i * .3) * side, y0 = yy + re * tilt * 1.1 * ((x0 - ex) / (re * 1.3)) * side; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x0 + re * .28 * side, y0 - re * .32); ctx.stroke(); }
  }
  // supraocular papilla "horn" = expressive brow
  const br = E.brow || 0, asym = (E.browAsym || 0) * (side > 0 ? 1 : -.4), hh = re * (.45 + .35 * (E.horn || 0) + .25 * Math.max(0, asym));
  const bx = ex, by = ey - re * 1.12;
  const inX = bx - re * .55 * side, outX = bx + re * .55 * side;
  const inY = by + re * .42 * br - re * .3 * asym, outY = by - re * .3 * br - re * .3 * asym;
  ctx.beginPath(); ctx.moveTo(inX, inY); ctx.quadraticCurveTo(bx, by - hh * .5 - re * .1, outX, outY); ctx.quadraticCurveTo(bx + re * .1 * side, by - hh * .2, inX, inY);
  ctx.fillStyle = C('base'); ctx.fill(); ctx.lineWidth = lw; ctx.strokeStyle = C('ink'); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(inX, inY + re * .06); ctx.lineTo(outX, outY + re * .06); ctx.lineWidth = lw * 3.2; ctx.lineCap = 'round'; ctx.strokeStyle = C('ink'); ctx.stroke();
  // eye bloom (specular glint)
  ctx.save(); ctx.globalCompositeOperation = 'screen'; const g = ctx.createRadialGradient(ix - ir * .38, iy - ir * .42, 0, ix - ir * .38, iy - ir * .42, re * .8); g.addColorStop(0, 'rgba(255,255,255,.35)'); g.addColorStop(1, 'rgba(255,255,255,0)'); ctx.fillStyle = g; ctx.fillRect(ex - re * 2, ey - re * 2, re * 4, re * 4); ctx.restore();
}

function drawMouth(ctx, mx, my, mw, C, o, kind) {
  ctx.lineWidth = 4.6 / o.s; ctx.strokeStyle = C('ink'); ctx.lineCap = 'round'; ctx.beginPath();
  if (kind === 'smile') { ctx.moveTo(mx - mw, my - mw * .2); ctx.quadraticCurveTo(mx, my + mw * .7, mx + mw, my - mw * .2); }
  else if (kind === 'smirk') { ctx.moveTo(mx - mw * .8, my + mw * .1); ctx.quadraticCurveTo(mx + mw * .2, my + mw * .35, mx + mw, my - mw * .35); }
  else if (kind === 'frown') { ctx.moveTo(mx - mw * .8, my + mw * .3); ctx.quadraticCurveTo(mx, my - mw * .3, mx + mw * .8, my + mw * .3); }
  else if (kind === 'wavy') { ctx.moveTo(mx - mw, my); for (let i = 1; i <= 6; i++) ctx.lineTo(mx - mw + i * mw / 3, my + (i % 2 ? -1 : 1) * mw * .18); }
  else if (kind === 'o') { ctx.ellipse(mx, my + mw * .1, mw * .32, mw * .42, 0, 0, TAU); ctx.fillStyle = '#2A0A12'; ctx.fill(); }
  else if (kind === 'grin') { ctx.moveTo(mx - mw, my - mw * .15); ctx.quadraticCurveTo(mx, my + mw * .55, mx + mw, my - mw * .15); ctx.closePath(); ctx.fillStyle = '#2A0A12'; ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.fillStyle = '#FFF4E6'; for (let i = 0; i < 4; i++) { const x = mx - mw * .7 + i * mw * .45; ctx.moveTo(x, my - mw * .05); ctx.lineTo(x + mw * .2, my + mw * .22); ctx.lineTo(x + mw * .38, my - mw * .02); } ctx.fill(); return; }
  else { ctx.moveTo(mx - mw * .7, my); ctx.lineTo(mx + mw * .7, my); }
  ctx.stroke();
}

// default arm pose generators. Returns spec for arm i with ring position info
function poseArm(pose, i, f, z, o) {
  const t = o.t, sx = f >= 0 ? 1 : -1, ph = i * 1.7;
  if (pose === 'spread') return { mode: 'free', a0: Math.PI / 2 - f * 2.5, L: 1.05, curl: -sx * .2, wave: .5, tip: -sx * 2.6 * -1, speed: 2.6, phase: ph, dir: 1 };
  if (pose === 'swim') { const d = o.swimDir ?? Math.PI / 2; return { mode: 'free', a0: d + f * .45, L: 1.12, curl: -f * .15, wave: .55, tip: f * .6, speed: 4.2, phase: ph * .4 }; }
  if (pose === 'tuck') return { mode: 'free', a0: Math.PI / 2 + f * .5, L: .7, curl: -f * .8, wave: .3, tip: f * 2, speed: 2, phase: ph };
  // idle sitting: arms go down, flow out along the floor, tips curl back
  return { mode: 'free', a0: Math.PI / 2 - f * 1.1, L: .86 + .22 * hash(i * 7 + 3), curl: -sx * (.35 + .4 * Math.abs(f)), wave: .55, tip: -sx * 2.4, speed: 1.6, phase: ph };
}

function drawOcto(ctx, o) {
  o = Object.assign({ s: 1, rot: 0, yaw: .5, flip: 1, t: 0, pose: 'idle', blink: 0, squeeze: 0, flat: 0, pale: 0, dark: 0, pap: .4, alpha: 1 }, o);
  const C = Col(o), E = typeof o.expr === 'string' ? EXPR[o.expr] : (o.expr || EXPR.neutral);
  const F = o.kind === 'F';
  const mr = F ? [74, 92] : [58, 70];             // mantle radii (female heavier)
  const armL = F ? 230 : 175, armW = F ? 36 : 25;
  const yaw = o.yaw, q = o.squeeze, fl = o.flat;
  const breathe = 1 + .03 * Math.sin(o.t * 2.1) + .12 * q;
  ctx.save(); ctx.translate(o.x, o.y); ctx.rotate(o.rot); ctx.scale(o.s * o.flip, o.s);
  if (o.alpha < 1) ctx.globalAlpha = o.alpha;
  // soft contact shadow is drawn by the world; here: body
  const mrx = mr[0] * (1 - .32 * q) * (1 + .45 * fl), mry = mr[1] * (1 + .2 * q) * (1 - .55 * fl) * breathe;
  const mcx = -34 * yaw, mcy = -mry * .82 - 20 * (1 - fl), mrot = -.55 * yaw * (1 - fl) - .1 * q;
  const hx = 4 * yaw, hy = 6 * (1 - fl), hrx = (F ? 64 : 52) * (1 + .3 * fl), hry = (F ? 44 : 38) * (1 - .35 * fl);
  // arms: ring under the head; yaw rotates the ring
  const arms = [];
  for (let i = 0; i < 8; i++) {
    const phi = TAU * (i + .5) / 8 + yaw * Math.PI / 2;
    const f = Math.sin(phi) * .9, z = Math.cos(phi);
    let sp = Object.assign(poseArm(o.pose, i, f, z, o), (o.arms && o.arms[i]) || {});
    const b = [hx + f * hrx * .72 * (1 - .35 * yaw), hy + hry * .55 + z * 8];
    arms.push({ i, f, z, b, sp });
  }
  arms.sort((a, b) => a.z - b.z);
  const lenK = o.armK || 1;
  const build = A => {
    const sp = A.sp, L = armL * (sp.L ?? 1) * lenK, a0 = sp.a0;
    let P = sp.mode === 'reach' ? armReach(A.b, a0, sp, o.t) : sp.mode === 'wrap' ? armWrap(A.b, a0, sp) : armFree(A.b, a0, L, sp, o.t);
    let Lr = 0; for (let k = 1; k < P.length; k++) Lr += Math.hypot(P[k][0] - P[k - 1][0], P[k][1] - P[k - 1][1]);
    const stretch = Lr / (armL * (sp.restL ?? 1));
    const w = armW * (sp.w ?? 1) * (1 + .2 * fl) / Math.sqrt(Math.max(.6, stretch));   // volume conservation
    return { P, w };
  };
  const far = arms.filter(a => a.z < -.15), near = arms.filter(a => a.z >= -.15);
  const DB = o.only !== 'near', DN = o.only !== 'back'; let eNear = [0, 0], eFar = [0, 0];
  if (DB) for (const A of far) { const g = build(A); A.P = drawArm(ctx, g.P, g.w, C, o, Object.assign({ seed: A.i * 13 + 1, side: A.f >= 0 ? 1 : -1 }, A.sp), -1); }
  if (DB) {
  // mantle (behind head)
  const MP = blobPts(mcx, mcy, mrx, mry, mrot, o.pap, F ? 3 : 9);
  shadeBlob(ctx, MP, C, o, mcx, mcy, mrx, mry, F ? 5 : 11, 40);
  // siphon (funnel) on the side
  if (yaw > .3) {
    const sx = hx - hrx * .85, sy = hy + hry * .25, sq = 1 + .6 * q;
    ctx.save(); ctx.translate(sx, sy); ctx.rotate(.5 + .3 * q);
    ctx.beginPath(); ctx.ellipse(0, 0, 18 * sq, 11, 0, 0, TAU); ctx.fillStyle = C('base'); ctx.fill(); ctx.lineWidth = 2.6 / o.s; ctx.strokeStyle = C('ink'); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(-12 * sq, 0, 4, 6, 0, 0, TAU); ctx.fillStyle = C('dark'); ctx.fill(); ctx.restore();
  }
  if (E.heart) { const hx2 = mcx + 50, hy2 = mcy - mry - 10, hs = 22; ctx.beginPath(); ctx.moveTo(hx2, hy2 + hs * .9); ctx.bezierCurveTo(hx2 - hs * 1.6, hy2 - hs * .2, hx2 - hs * .6, hy2 - hs * 1.3, hx2, hy2 - hs * .4); ctx.bezierCurveTo(hx2 + hs * .6, hy2 - hs * 1.3, hx2 + hs * 1.6, hy2 - hs * .2, hx2, hy2 + hs * .9); ctx.fillStyle = '#FF7AA8'; ctx.fill(); ctx.lineWidth = 3 / o.s; ctx.strokeStyle = C('ink'); ctx.stroke(); }
  }
  // near arms geometry first (web needs it)
  const nearG = near.map(A => build(A));
  const wp = nearG.map((g, k) => ({ b: near[k].b, p: g.P[5], w: g.w })).sort((a, b) => a.b[0] - b.b[0]);
  if (DB && wp.length > 1) {
    ctx.beginPath(); ctx.moveTo(wp[0].b[0], wp[0].b[1] - 14);
    for (let k = 0; k < wp.length; k++) { const p = wp[k].p; ctx.lineTo(p[0], p[1]); if (k < wp.length - 1) { const q = wp[k + 1].p; ctx.quadraticCurveTo((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 - armW * .55, q[0], q[1]); } }
    ctx.lineTo(wp[wp.length - 1].b[0], wp[wp.length - 1].b[1] - 14); ctx.closePath();
    const wg = ctx.createLinearGradient(0, hy, 0, hy + hry + 60); wg.addColorStop(0, C('web')); wg.addColorStop(1, rgba(C('dark'), .85));
    ctx.fillStyle = wg; ctx.fill(); ctx.lineWidth = 2 / o.s; ctx.strokeStyle = rgba(C('ink'), .7); ctx.stroke();
  }
  if (DB) {
  // head
  const HP = blobPts(hx, hy, hrx, hry, 0, o.pap * .5, F ? 2 : 4, 44);
  shadeBlob(ctx, HP, C, o, hx, hy, hrx, hry, F ? 6 : 12, 14);
  // eyes: front view = two symmetric; side view = near eye big + far eye peeking
  const re = F ? 25 : 29, ey = hy - hry * .42 - (1 - fl) * 4;
  eFar = [hx + lerp(-re * 1.3, 30, yaw), ey - 4 * yaw]; eNear = [hx + lerp(re * 1.3, 6, yaw), ey];
  const sideFar = yaw > .5 ? 1 : -1;
  if (yaw > .65) { ctx.save(); ctx.translate(eFar[0], eFar[1]); ctx.scale(lerp(1, .55, (yaw - .65) / .35), 1); drawEye(ctx, 0, 0, re * .92, C, o, E, false, 1); ctx.restore(); }
  else drawEye(ctx, eFar[0] - 2 * yaw, eFar[1], re, C, o, E, true, -1);
  drawEye(ctx, eNear[0], eNear[1], re * (1 + .08 * yaw), C, o, E, true, 1);
  // mouth (cartoon license; real beak hides under the arms)
  drawMouth(ctx, hx + lerp(0, 20, yaw), hy + hry * .38, F ? 20 : 17, C, o, E.mouth || 'flat');
  if (E.blush) { ctx.fillStyle = 'rgba(255,120,150,.45)'; for (const e of [eNear, eFar]) { ctx.beginPath(); ctx.ellipse(e[0], e[1] + re * 1.35, re * .5, re * .2, 0, 0, TAU); ctx.fill(); } }
  }
  // near arms
  if (DN) near.forEach((A, k) => { const g = nearG[k]; A.P = drawArm(ctx, g.P, g.w, C, o, Object.assign({ seed: A.i * 13 + 1, side: A.f >= 0 ? 1 : -1 }, A.sp), 1); });
  // sweat drops (male nerves)
  const sw = DB ? (E.sweat || 0) * (o.sweat ?? 1) : 0;
  if (sw > .05) {
    for (let k = 0; k < 3; k++) {
      const u = ((o.t * .9 + k * .37) % 1), x = mcx + (k - 1) * mrx * .6 + 8, y = mcy - mry * .3 + u * 60;
      ctx.globalAlpha = o.alpha * sw * (1 - u);
      ctx.beginPath(); ctx.moveTo(x, y - 14); ctx.quadraticCurveTo(x + 9, y + 2, x, y + 6); ctx.quadraticCurveTo(x - 9, y + 2, x, y - 14);
      ctx.fillStyle = '#E8FBFF'; ctx.fill(); ctx.lineWidth = 2 / o.s; ctx.strokeStyle = '#0B1626'; ctx.stroke();
    }
    ctx.globalAlpha = o.alpha;
  }
  ctx.restore();
  return { arms, eyes: [eNear, eFar] };
}

function toLocal(o, w) { const dx = w[0] - o.x, dy = w[1] - o.y, c = Math.cos(o.rot || 0), s = Math.sin(o.rot || 0); return [(dx * c + dy * s) / (o.s * (o.flip || 1)), (-dx * s + dy * c) / o.s]; }
function toWorld(o, p) { const x = p[0] * o.s * (o.flip || 1), y = p[1] * o.s, c = Math.cos(o.rot || 0), s = Math.sin(o.rot || 0); return [o.x + x * c - y * s, o.y + x * s + y * c]; }
