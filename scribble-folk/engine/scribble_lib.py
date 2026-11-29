"""Scribble Folk drawing kit: wobbly double ink, misregistered flat fills, crescent shading. Placeable via transform."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

INK = (30, 20, 32, 255)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def densify(pts, step=5, closed=True):
    out, n = [], len(pts)
    for i in range(n if closed else n - 1):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        k = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * j / k, y0 + (y1 - y0) * j / k) for j in range(k)]
    if not closed:
        out.append(pts[-1])
    return out


def chaikin(pts, it=2, closed=True):
    for _ in range(it):
        n, new = len(pts), []
        for i in (range(n) if closed else range(n - 1)):
            p, q = pts[i], pts[(i + 1) % n]
            new += [tuple(.75 * a + .25 * b for a, b in zip(p, q)), tuple(.25 * a + .75 * b for a, b in zip(p, q))]
        pts = new if closed else [pts[0]] + new + [pts[-1]]
    return pts


def wobble(pts, amp, seed):
    r = random.Random(seed)
    a, b = r.uniform(0, 6.3), r.uniform(0, 6.3)
    return [(x + amp * math.sin(i * .23 + a) + r.uniform(-.5, .5), y + amp * math.cos(i * .19 + b) + r.uniform(-.5, .5))
            for i, (x, y) in enumerate(pts)]


def ellipse(cx, cy, rx, ry, rot=0, n=40):
    c, s = math.cos(rot), math.sin(rot)
    return [(cx + rx * math.cos(t) * c - ry * math.sin(t) * s, cy + rx * math.cos(t) * s + ry * math.sin(t) * c)
            for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def bumps(cx, cy, rx, ry, n=7, seed=0, amt=.35):
    ph = random.Random(seed).uniform(0, 6)
    return [(cx + rx * k * math.cos(t), cy + ry * k * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, n * 10, endpoint=False)
            for k in [1 + amt * abs(math.sin(t * n / 2 + ph)) if math.sin(t) < .2 else .9]]


def limb(pts, widths):
    """Tapered tube polygon along a polyline."""
    P = chaikin([(x, y, w) for (x, y), w in zip(pts, widths)], 3, closed=False)
    L, R = [], []
    for i, (x, y, w) in enumerate(P):
        x0, y0, _ = P[max(i - 1, 0)]; x1, y1, _ = P[min(i + 1, len(P) - 1)]
        dx, dy = x1 - x0, y1 - y0; n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        L.append((x + nx * w / 2, y + ny * w / 2)); R.append((x - nx * w / 2, y - ny * w / 2))
    return L + R[::-1]


class Char:
    """A layer you draw local-space shapes into; (cx, gy, s, flip) places them on the canvas."""
    def __init__(self, size, cx=0, gy=0, s=1.0, flip=1, seed=100):
        self.W, self.H = size
        self.img = Image.new("RGBA", size, (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.cx, self.gy, self.s, self.flip, self.seed = cx, gy, s, flip, seed

    def T(self, pts):
        return [(self.cx + x * self.s * self.flip, self.gy + y * self.s) for x, y in pts]

    def lw(self, w):  # far characters get thinner ink, but never hairline
        return max(2, round(w * (.3 + .7 * self.s)))

    def part(self, poly, col, smooth=1, lw=9, shade=.3, ink=True):
        pts = self.T(chaikin(poly, smooth) if smooth else poly)
        k = max(self.s, .4)
        ox, oy = 6 * k, -4 * k  # fill misregistration
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        sh = int(shade * min(max(xs) - min(xs), max(ys) - min(ys))) if shade else 0
        pad = sh + 12
        x0, y0 = max(0, int(min(xs) - pad)), max(0, int(min(ys) - pad))
        x1, y1 = min(self.W, int(max(xs) + pad)), min(self.H, int(max(ys) + pad))
        if x1 > x0 and y1 > y0:
            m = Image.new("L", (x1 - x0, y1 - y0), 0)
            ImageDraw.Draw(m).polygon([(x + ox - x0, y + oy - y0) for x, y in pts], fill=255)
            self.img.paste(col, (x0, y0, x1, y1), m)
            if sh:
                mn = np.array(m) > 0
                lit = np.roll(mn, (-int(sh * .7), sh), axis=(0, 1))  # key light from upper right
                self.img.paste(mix(col, (70, 30, 90), .42), (x0, y0, x1, y1), Image.fromarray(((mn & ~lit) * 255).astype(np.uint8)))
        if ink:
            self._ink(pts, self.lw(lw), True)

    def ink(self, pts, lw=8, closed=False, col=INK):
        self._ink(self.T(pts), self.lw(lw), closed, col)

    def _ink(self, pts, w, closed, col=INK):
        dp = densify(pts, closed=closed)
        amp = 1.6 * (.4 + .6 * min(self.s, 1))
        for k in range(2):  # double pass = hand-drawn
            self.seed += 1
            wp = wobble(dp, amp + k * (.4 + .6 * min(self.s, 1)), self.seed)
            self.d.line(wp + ([wp[0]] if closed else []), fill=col, width=max(2, w - 4 * k), joint="curve")

    def dot(self, x, y, r, col):
        (X, Y), = self.T([(x, y)])
        R = max(1, r * self.s)
        self.d.ellipse([X - R, Y - R, X + R, Y + R], fill=col)


def rim(img, dx, dy, col=(255, 226, 170, 235), blur=1.4):
    """Light edge on the side facing (dx, dy)."""
    A = np.array(img)[..., 3] > 0
    r = A & ~np.roll(A, (-dy, -dx), axis=(0, 1))
    R = np.zeros(A.shape + (4,), np.uint8); R[r] = col
    return Image.alpha_composite(img, Image.fromarray(R).filter(ImageFilter.GaussianBlur(blur)))
