// shared math + drawing helpers (deterministic: everything is a pure function of t / seed)
const TAU = Math.PI * 2;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, u) => a + (b - a) * u;
const sm = (a, b, x) => { const u = clamp((x - a) / (b - a)); return u * u * (3 - 2 * u); };
const eio = u => (u = clamp(u), u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
const eout = u => 1 - Math.pow(1 - clamp(u), 3);
const ein = u => Math.pow(clamp(u), 3);
const eback = (u, s = 1.7) => { u = clamp(u) - 1; return 1 + (s + 1) * u * u * u + s * u * u; };
function rng(seed) { let s = seed >>> 0 || 1; return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; }
function hash(i) { i = Math.imul(i ^ 61 ^ (i >>> 16), 9); i ^= i >>> 4; i = Math.imul(i, 0x27d4eb2d); return ((i ^ (i >>> 15)) >>> 0) / 4294967296; }
// smooth periodic noise in [-1,1]
function pn(x, seed = 0) { let v = 0, a = .5, f = 1; for (let o = 0; o < 3; o++) { v += a * Math.sin(x * f * 1.7 + seed * 12.9898 + o * 4.1) * Math.cos(x * f * 1.13 + seed * 7.233 + o); a *= .5; f *= 2.03; } return v * 1.6; }
function hex(c) { c = c.replace('#', ''); return [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16), parseInt(c.slice(4, 6), 16)]; }
function mix(c1, c2, u) { const a = hex(c1), b = hex(c2); return '#' + a.map((v, i) => Math.round(lerp(v, b[i], clamp(u))).toString(16).padStart(2, '0')).join(''); }
function rgba(c, a) { const [r, g, b] = hex(c); return `rgba(${r},${g},${b},${a})`; }
// keyframe track: [[t, value], ...] (numbers or arrays), eased in-out
function track(K, t, ease = eio) {
  if (t <= K[0][0]) return K[0][1];
  for (let i = 0; i < K.length - 1; i++) {
    const [ta, a] = K[i], [tb, b] = K[i + 1];
    if (t <= tb) { const u = ease((t - ta) / Math.max(1e-6, tb - ta)); return Array.isArray(a) ? a.map((v, j) => lerp(v, b[j], u)) : lerp(a, b, u); }
  }
  return K[K.length - 1][1];
}
function poly(ctx, P, close = true) { ctx.beginPath(); ctx.moveTo(P[0][0], P[0][1]); for (let i = 1; i < P.length; i++) ctx.lineTo(P[i][0], P[i][1]); if (close) ctx.closePath(); }
// smooth closed path through points (Catmull-Rom -> bezier)
function smooth(ctx, P, close = true) {
  const n = P.length; ctx.beginPath(); ctx.moveTo(P[0][0], P[0][1]);
  const L = close ? n : n - 1;
  for (let i = 0; i < L; i++) {
    const p0 = P[(i - 1 + n) % n], p1 = P[i], p2 = P[(i + 1) % n], p3 = P[(i + 2) % n];
    const q0 = !close && i === 0 ? p1 : p0, q3 = !close && i + 2 >= n ? p2 : p3;
    ctx.bezierCurveTo(p1[0] + (p2[0] - q0[0]) / 6, p1[1] + (p2[1] - q0[1]) / 6, p2[0] - (q3[0] - p1[0]) / 6, p2[1] - (q3[1] - p1[1]) / 6, p2[0], p2[1]);
  }
  if (close) ctx.closePath();
}
function canvas(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
