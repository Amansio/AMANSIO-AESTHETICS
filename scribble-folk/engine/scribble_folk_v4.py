"""Scribble Folk v2: shaped body, big hands, shape-following shading, contrapposto, richer layered world. 9:16."""
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
rng = random.Random(11)
INK = (30, 20, 32, 255)
OFF = (6, -4)  # fill misregistration vs ink line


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
        rng_ = range(n) if closed else range(n - 1)
        for i in rng_:
            p, q = pts[i], pts[(i + 1) % n]
            new += [tuple(0.75 * a + 0.25 * b for a, b in zip(p, q)), tuple(0.25 * a + 0.75 * b for a, b in zip(p, q))]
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


def limb(pts, widths):
    """Tapered tube polygon along a polyline (knees/elbows read as bends)."""
    P = chaikin([(x, y, w) for (x, y), w in zip(pts, widths)], 3, closed=False)
    L, R = [], []
    for i, (x, y, w) in enumerate(P):
        x0, y0, _ = P[max(i - 1, 0)]; x1, y1, _ = P[min(i + 1, len(P) - 1)]
        dx, dy = x1 - x0, y1 - y0; n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        L.append((x + nx * w / 2, y + ny * w / 2)); R.append((x - nx * w / 2, y - ny * w / 2))
    return L + R[::-1]


class Char:
    """Character layer. Every part: misregistered flat fill + crescent shade that follows its silhouette + double wobbly ink."""
    def __init__(self):
        self.img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.seed = 100

    def part(self, poly, col, smooth=1, lw=9, shade=0.3, ink=True):
        pts = chaikin(poly, smooth) if smooth else poly
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(x + OFF[0], y + OFF[1]) for x, y in pts], fill=255)
        self.img.paste(col, mask=m)
        if shade:
            mn = np.array(m) > 0
            ys, xs = np.nonzero(mn)
            if len(xs):
                s = shade * min(np.ptp(xs), np.ptp(ys))
                lit = np.roll(mn, (-int(s * .7), int(s)), axis=(0, 1))  # key light from upper right
                sm = Image.fromarray(((mn & ~lit) * 255).astype(np.uint8))
                self.img.paste(mix(col, (70, 30, 90), .42), mask=sm)
        if ink:
            self.ink(pts, lw, closed=True)

    def ink(self, pts, lw=8, closed=False):
        dp = densify(pts, closed=closed)
        for k in range(2):  # double pass = hand-drawn
            self.seed += 1
            w = wobble(dp, 1.6 + k, self.seed)
            self.d.line(w + ([w[0]] if closed else []), fill=INK, width=max(2, lw - 4 * k), joint="curve")

    def dot(self, x, y, r, col):
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=col)


# ================= WORLD =================
SUN = (560, 690)
sky = np.zeros((H, W, 3), np.float32)
stops = [(0, (16, 22, 72)), (.28, (70, 40, 140)), (.5, (232, 84, 132)), (.66, (255, 168, 92)), (1, (150, 70, 110))]
for y in range(H):
    t = y / H
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t0 <= t <= t1:
            sky[y] = np.array(c0) + (np.array(c1) - np.array(c0)) * (t - t0) / (t1 - t0)
img = Image.fromarray(sky.astype(np.uint8)).convert("RGBA")


def over(L, blur=0):
    global img
    img = Image.alpha_composite(img, L.filter(ImageFilter.GaussianBlur(blur)) if blur else L)


def new():
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    return L, ImageDraw.Draw(L)


def fog(L, amt, col=(250, 170, 160)):
    """Atmospheric depth: push a whole layer (ink included) toward the haze colour."""
    a = np.array(L).astype(np.float32)
    a[..., :3] = a[..., :3] * (1 - amt) + np.array(col) * amt
    return Image.fromarray(a.astype(np.uint8))


def bumps(cx, cy, rx, ry, n=7, seed=0, amt=.35):
    """Cloud/bush outline: lumpy on top, flat-ish bottom."""
    ph = random.Random(seed).uniform(0, 6)
    pts = []
    for t in np.linspace(0, 2 * math.pi, n * 10, endpoint=False):
        k = 1 + amt * abs(math.sin(t * n / 2 + ph)) if math.sin(t) < .2 else .9
        pts.append((cx + rx * k * math.cos(t), cy + ry * k * math.sin(t)))
    return pts


PAL = [(58, 176, 170), (246, 204, 84), (236, 104, 132), (84, 132, 220), (126, 208, 140), (172, 112, 214), (98, 200, 220), (246, 160, 190)]
ROOF = [(196, 52, 72), (40, 70, 150), (132, 40, 112), (24, 120, 118), (230, 120, 40)]
POP = [(255, 80, 110), (255, 214, 60), (70, 210, 190), (120, 150, 255), (255, 255, 255), (180, 120, 255)]

# hand-drawn sparkle stars in the caption zone (some coloured)
L, d = new()
for _ in range(30):
    x, y, s_ = rng.randint(20, W - 20), rng.randint(30, 560), rng.uniform(4, 11)
    col = rng.choice([(255, 240, 210), (255, 220, 120), (170, 230, 255), (255, 180, 220)]) + (220,)
    d.line([(x - s_, y + rng.uniform(-2, 2)), (x + s_, y)], fill=col, width=3)
    d.line([(x + rng.uniform(-2, 2), y - s_), (x, y + s_)], fill=col, width=3)
over(L)

# soft sun glow + god rays stay painterly (light, not objects)
L, d = new()
for r in range(620, 0, -16):
    d.ellipse([SUN[0] - r, SUN[1] - r, SUN[0] + r, SUN[1] + r], fill=(255, 190, 120, int(4 + (1 - r / 620) ** 2 * 60)))
over(L, 40)
L, d = new()
for k in range(12):
    a = math.radians(k * 30 + rng.uniform(-8, 8)); sp = math.radians(rng.uniform(2, 5))
    d.polygon([SUN, (SUN[0] + 3000 * math.cos(a - sp), SUN[1] + 3000 * math.sin(a - sp)),
               (SUN[0] + 3000 * math.cos(a + sp), SUN[1] + 3000 * math.sin(a + sp))], fill=(255, 220, 170, 20))
over(L, 20)

# scribbled sun disc behind the head
s = Char()
s.part(ellipse(*SUN, 255, 255, n=64), (255, 214, 120, 255), shade=0, lw=7)
over(fog(s.img, .15, (255, 200, 150)))

# candy-coloured clouds, kept clear of the head
s = Char()
for cx_, cy_, rx_, ry_, col in ((150, 430, 170, 62, (255, 150, 180)), (930, 380, 190, 66, (150, 170, 255)),
                                 (930, 640, 120, 44, (255, 180, 150)), (90, 760, 110, 40, (200, 150, 255))):
    s.part(bumps(cx_, cy_, rx_, ry_, seed=cx_), col + (255,), shade=.3, lw=5)
over(fog(s.img, .2, (220, 140, 190)))

# birds + a runaway red balloon (life in the sky)
s = Char()
for bx, by, bs in ((220, 250, 1), (290, 300, .8), (180, 330, .7), (820, 220, .9)):
    s.ink([(bx - 22 * bs, by - 8 * bs), (bx, by + 4 * bs), (bx + 22 * bs, by - 10 * bs)], 5)
s.part(ellipse(870, 520, 36, 44), (240, 50, 70, 255), shade=.3, lw=6)
s.ink([(870, 566), (860, 600), (878, 640), (866, 680)], 3)
over(s.img)


def ridge_pts(base, amp, seed, freq):
    r = random.Random(seed); ph = r.uniform(0, 9)
    pts = [(x, base - amp * (.6 * math.sin(x * freq + ph) + .4 * math.sin(x * freq * 2.7 + ph * 2))) for x in range(-40, W + 60, 24)]
    return pts + [(W + 60, H + 60), (-40, H + 60)]


# mountains: cool blues/violets against the warm sky = contrast
s = Char(); s.part(ridge_pts(1130, 120, 1, .005), (110, 120, 210, 255), smooth=0, shade=.18, lw=5)
over(fog(s.img, .35))
s = Char(); s.part(ridge_pts(1215, 90, 2, .008), (120, 80, 180, 255), smooth=0, shade=.18, lw=6)
over(fog(s.img, .18))


def town():
    s = Char()
    x, base, i = -30, 1400, 0
    tops = []
    while x < W + 20:
        w = rng.randint(100, 175); h = rng.randint(170, 400); lean = rng.randint(-18, 18); roof = rng.randint(50, 110)
        col = PAL[i % len(PAL)] + (255,); rc = rng.choice(ROOF) + (255,); i += 3
        top, peak = base - h, x + w * rng.uniform(.35, .65) + lean
        if rng.random() < .6:  # crooked chimney with smoke puff
            cx_ = x + lean + w * .72
            s.part([(cx_, top), (cx_ + 4, top - roof * .7 - 42), (cx_ + 26, top - roof * .7 - 46), (cx_ + 24, top)], rc, smooth=0, shade=.2, lw=5)
            s.part(bumps(cx_ + 22, top - roof * .7 - 80, 22, 16, n=5, seed=i), (250, 230, 240, 255), shade=.2, lw=4)
        s.part([(x, base + 10), (x + lean, top), (x + w + lean, top), (x + w, base + 10)], col, smooth=0, shade=.22, lw=7)
        s.part([(x + lean - 12, top + 8), (peak, top - roof), (x + w + lean + 12, top + 8)], rc, smooth=0, shade=.25, lw=8)
        if rng.random() < .35:  # TV antenna
            s.ink([(peak, top - roof), (peak + 4, top - roof - 50)], 4)
            s.ink([(peak - 20, top - roof - 40), (peak + 26, top - roof - 44)], 4)
        for _ in range(rng.randint(2, 4)):
            wx, wy = x + rng.randint(16, max(17, w - 40)), base - rng.randint(110, max(120, h - 40))
            s.part([(wx, wy), (wx + 24, wy + 2), (wx + 24, wy + 32), (wx - 2, wy + 30)],
                   (255, 214, 110, 255) if rng.random() < .75 else (40, 40, 90, 255), smooth=0, shade=0, lw=4)
            s.ink([(wx + 11, wy + 1), (wx + 11, wy + 31)], 3)  # window cross
            if rng.random() < .45:  # flower box
                s.part([(wx - 6, wy + 32), (wx + 30, wy + 32), (wx + 28, wy + 42), (wx - 4, wy + 42)], rc, smooth=0, shade=0, lw=3)
                for f in range(4):
                    s.dot(wx - 2 + f * 9, wy + 30 - rng.randint(0, 6), 4, rng.choice(POP) + (255,))
        if rng.random() < .55:  # striped shop awning over the door
            ax, ay = x + w * .5, base - 95
            for k_ in range(6):
                xa = ax - 60 + k_ * 20
                s.part([(xa, ay), (xa + 20, ay), (xa + 24, ay + 34), (xa + 2, ay + 34)],
                       (255, 250, 240, 255) if k_ % 2 else rng.choice(POP[:4]) + (255,), smooth=0, shade=0, lw=3)
        dx = x + w * .5
        s.part([(dx - 20, base + 10), (dx - 18, base - 56), (dx + 18, base - 58), (dx + 20, base + 10)], rc, smooth=0, shade=.2, lw=4)
        s.dot(dx + 10, base - 20, 3, (255, 220, 100, 255))
        tops.append((x + lean + w / 2, top - 20))
        x += w + rng.randint(-10, 14)
    # wires with bunting flags, one with laundry
    for j, ((x0, y0), (x1, y1)) in enumerate(zip(tops, tops[1:])):
        wire = [(x0 + (x1 - x0) * t, y0 + 30 + (y1 - y0) * t + 55 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 14)]
        s.ink(wire, 4)
        for k_, (fx_, fy_) in enumerate(wire[1:-1:2]):
            if j % 3 == 1:  # laundry
                c_ = rng.choice(POP) + (255,)
                s.part([(fx_ - 14, fy_), (fx_ + 14, fy_), (fx_ + 16, fy_ + 40), (fx_ - 12, fy_ + 42)], c_, smooth=0, shade=.2, lw=4)
            else:
                s.part([(fx_ - 10, fy_), (fx_ + 10, fy_), (fx_, fy_ + 24)], POP[(k_ + j) % len(POP)] + (255,), smooth=0, shade=0, lw=3)
    # a cat on the 3rd roof
    cx_, cy_ = tops[2][0] + 10, tops[2][1] - 4
    s.part([(cx_ - 22, cy_ + 20), (cx_ - 20, cy_ - 18), (cx_ - 14, cy_ - 36), (cx_ - 6, cy_ - 22), (cx_ + 6, cy_ - 22), (cx_ + 14, cy_ - 36),
            (cx_ + 18, cy_ - 16), (cx_ + 24, cy_ + 20)], (30, 20, 40, 255), smooth=0, shade=0, lw=4)
    s.ink([(cx_ + 22, cy_ + 16), (cx_ + 46, cy_ + 4), (cx_ + 50, cy_ - 22)], 5)
    s.dot(cx_ - 8, cy_ - 10, 3, (255, 230, 80, 255)); s.dot(cx_ + 8, cy_ - 10, 3, (255, 230, 80, 255))
    return s.img


over(fog(town(), .06))

# warm haze strip behind crowd so silhouettes read
L, d = new()
d.rectangle([0, 1350, W, 1440], fill=(255, 180, 130, 70))
over(L, 30)


def crowd():
    s = Char()
    for i in range(8):
        cx = 30 + i * 140 + rng.randint(-30, 30); base = 1458 + rng.randint(-6, 6); k = rng.uniform(.75, 1.0)
        hunch = rng.uniform(-10, 10)
        for sx in (-1, 1):
            s.ink([(cx, base - 60 * k), (cx + sx * rng.uniform(8, 20) * k, base - 30 * k), (cx + sx * rng.uniform(10, 22) * k, base)], 7)
        s.part(limb([(cx + hunch, base - 125 * k), (cx, base - 58 * k)], [30 * k, 26 * k]), rng.choice(PAL + POP[:4]) + (255,), shade=.25, lw=5)
        for sx in (-1, 1):
            s.ink([(cx + hunch * .6, base - 112 * k), (cx + sx * 20 * k, base - 90 * k), (cx + sx * 24 * k, base - 66 * k)], 6)
        s.part(ellipse(cx + hunch, base - 145 * k, 19 * k, 20 * k), (60, 36, 64, 255), shade=0, lw=5)
        if rng.random() < .4:  # beanie / cap
            s.part([(cx + hunch - 20 * k, base - 150 * k), (cx + hunch, base - 172 * k), (cx + hunch + 20 * k, base - 150 * k)], rng.choice(POP) + (255,), smooth=1, shade=0, lw=4)
    return s.img


over(fog(crowd(), .05))

# street lamp + potted plants + bench (street furniture)
s = Char()
s.part(limb([(905, 1462), (902, 1200), (915, 1110), (950, 1090)], [20, 18, 16, 14]), (40, 90, 110, 255), shade=0, lw=5)
s.part([(926, 1078), (980, 1076), (968, 1112), (938, 1114)], (40, 90, 110, 255), smooth=0, shade=0, lw=5)
s.part(ellipse(953, 1118, 14, 10), (255, 236, 160, 255), shade=0, lw=4)
for px in (70, 760, 1010):  # terracotta pots with plants
    s.part(bumps(px, 1400, 34, 40, n=6, seed=px, amt=.4), (60, 170, 110, 255), shade=.3, lw=5)
    for f in range(4):
        s.dot(px - 22 + f * 15, 1385 - rng.randint(0, 24), 5, rng.choice(POP) + (255,))
    s.part([(px - 30, 1420), (px + 30, 1420), (px + 22, 1468), (px - 22, 1468)], (214, 110, 70, 255), smooth=0, shade=.3, lw=5)
s.part([(770, 1440), (880, 1436), (876, 1450), (772, 1454)], (220, 80, 90, 255), smooth=0, shade=0, lw=4)  # bench seat
s.ink([(780, 1452), (778, 1478)], 5); s.ink([(868, 1450), (872, 1476)], 5)
over(s.img)
L, d = new()
d.ellipse([873, 1040, 1033, 1200], fill=(255, 220, 140, 160))
over(L, 30)

# street: warm-violet slab, cobbles faded in, puddle reflecting the sky
STREET = (96, 56, 104)
s = Char(); s.part([(-40, 1460), (W + 40, 1450), (W + 40, H + 40), (-40, H + 40)], STREET + (255,), smooth=0, shade=0, lw=7)
over(s.img)
s = Char()
for row in range(9):
    y = 1480 + row ** 1.6 * 14; sz = 10 + row * 6
    for x in range(-40 + (row % 2) * sz, W + 40, int(sz * 2.5)):
        s.ink(ellipse(x + sz, y + sz * .35, sz * .9, sz * .35, n=14), 3 + row // 3, closed=True)
over(fog(s.img, .5, STREET))
s = Char()
s.part(bumps(830, 1610, 130, 34, n=5, seed=3, amt=.15), (255, 150, 170, 255), shade=0, lw=5)
s.part(ellipse(810, 1606, 60, 12), (150, 170, 255, 255), smooth=0, shade=0, ink=False)
over(s.img)
L, d = new()
d.ellipse([330, 1500, 820, 1900], fill=(255, 170, 120, 60))
over(L, 50)

# long shadow cast toward camera (sun behind the character)
L, d = new()
d.polygon([(330, 1700), (660, 1690), (560, H), (90, H)], fill=(25, 10, 30, 110))
over(L, 14)

# ================= CHARACTER =================
c = Char()
SKIN, HOOD, PANTS, SHOE, HAIR = (240, 196, 158, 255), (214, 120, 52, 255), (58, 64, 92, 255), (232, 230, 220, 255), (58, 36, 32, 255)
gy = 1700

# legs: weight on left leg (straight), right leg relaxed & bent; baggy pants
c.part(limb([(380, 1330), (372, 1520), (360, gy - 20)], [96, 74, 64]), PANTS)
c.part(limb([(520, 1330), (575, 1510), (610, gy - 30)], [96, 72, 62]), PANTS)
# big chunky sneakers, mismatched angle
c.part(ellipse(345, gy - 4, 88, 36, -.04), SHOE)
c.ink([(270, gy + 4), (420, gy + 8)], 6)
c.part(ellipse(635, gy - 16, 84, 34, .12), SHOE)
c.ink([(560, gy - 10), (705, gy + 8)], 6)

# neck first, so the hood covers its base
c.part(limb([(445, 900), (442, 990)], [70, 76]), SKIN, shade=.25)
# hoodie torso: slouched, left shoulder lower (contrapposto), flared hem
torso = [(400, 975), (318, 1022), (290, 1110), (312, 1250), (290, 1372), (590, 1360), (565, 1240), (582, 1090), (560, 1002), (485, 968)]
c.part(torso, HOOD, smooth=3, lw=10, shade=.28)
c.ink([(300, 1338), (580, 1328)], 5)  # rib hem
# hood rolled behind the neck
c.part(ellipse(445, 985, 112, 44, -.05), mix(HOOD, (90, 40, 40), .25), shade=0)
# drawstrings
for x0, x1 in ((418, 405), (470, 482)):
    c.ink([(x0, 1010), (x1 + 3, 1060), (x1, 1110)], 5)
    c.dot(x1, 1114, 7, INK)

# back arm, hand buried in the pocket
c.part(limb([(560, 1020), (610, 1180), (545, 1278)], [70, 62, 58]), HOOD, shade=.3)
# kangaroo pocket covers the hand
c.part([(355, 1250), (535, 1240), (575, 1345), (330, 1352)], mix(HOOD, (255, 200, 120), .12), smooth=1, lw=7, shade=.2)

# front arm holding a coffee cup with a BIG hand
c.part(limb([(330, 1028), (262, 1190), (318, 1300)], [70, 62, 56]), HOOD, shade=.3)
cup = [(330, 1218), (430, 1218), (418, 1352), (342, 1352)]
c.part(cup, (240, 236, 226, 255), smooth=0, lw=7, shade=.18)
c.part([(334, 1262), (426, 1262), (422, 1302), (338, 1302)], (150, 90, 60, 255), smooth=0, lw=5, shade=0)
c.part([(322, 1200), (438, 1200), (434, 1222), (326, 1222)], (70, 50, 50, 255), smooth=0, lw=6, shade=0)
c.part(ellipse(318, 1300, 52, 48), SKIN, shade=.3)  # palm
for k in range(3):  # 3 fat fingers wrapping the cup
    c.part(ellipse(372, 1262 + k * 30, 40, 15, .08), SKIN, shade=.22, lw=7)
c.part(ellipse(352, 1232, 30, 14, -.5), SKIN, shade=.2, lw=7)  # thumb
# steam
L, d = new()
for k, x0 in enumerate((360, 395)):
    pts = [(x0 + 14 * math.sin(t * 1.3 + k), 1190 - t * 26) for t in np.linspace(0, 5, 30)]
    d.line(pts, fill=(255, 250, 240, 150), width=6, joint="curve")
c.img = Image.alpha_composite(c.img, L.filter(ImageFilter.GaussianBlur(2))); c.d = ImageDraw.Draw(c.img)

# head: lumpy egg, big
hx, hy = 450, 760
c.part(ellipse(hx - 205, hy + 45, 40, 56, .2), SKIN, shade=.3, lw=8)  # ear (3/4 view, only the left one shows)
c.ink([(hx - 215, hy + 20), (hx - 200, hy + 45), (hx - 212, hy + 72)], 5)
head = []
for t in np.linspace(0, 2 * math.pi, 70, endpoint=False):
    r = 1 + .05 * math.sin(2 * t + 1) + .03 * math.sin(3 * t + .4)
    head.append((hx + 215 * r * math.cos(t), hy + 205 * r * math.sin(t) * (1.06 if math.sin(t) > 0 else .95)))
c.part(head, SKIN, smooth=0, lw=10, shade=.18)

# face, turned slightly right
fx = hx + 25
c.part(ellipse(fx - 80, hy + 15, 74, 82), (252, 248, 238, 255), shade=0, lw=8)   # big tired eye
c.part(ellipse(fx + 88, hy + 22, 46, 50), (252, 248, 238, 255), shade=0, lw=8)   # small eye
c.dot(fx - 66, hy + 30, 24, INK); c.dot(fx - 74, hy + 20, 7, (255, 255, 255, 255))
c.dot(fx + 95, hy + 30, 16, INK); c.dot(fx + 90, hy + 24, 5, (255, 255, 255, 255))
# heavy lid: cuts the big eye flat
lid = [(fx - 168, hy - 12), (fx + 2, hy - 2), (fx + 2, hy - 90), (fx - 168, hy - 90)]
c.part(lid, SKIN, smooth=0, ink=False, shade=0)
c.ink([(fx - 160, hy - 14), (fx - 80, hy - 4), (fx - 2, hy - 6)], 9)
c.ink([(fx - 150, hy - 55), (fx - 80, hy - 52), (fx - 20, hy - 40)], 12)        # heavy flat brow
c.ink([(fx + 45, hy - 52), (fx + 90, hy - 74), (fx + 138, hy - 58)], 10)        # raised brow
c.ink([(fx - 135, hy + 104), (fx - 82, hy + 118), (fx - 30, hy + 100)], 5)       # eye bags
c.ink([(fx + 55, hy + 84), (fx + 90, hy + 92), (fx + 122, hy + 82)], 5)
# bulb nose pointing right, red tip
c.ink([(fx + 8, hy + 40), (fx + 18, hy + 88)], 6)
c.part(ellipse(fx + 32, hy + 102, 36, 28, .2), mix(SKIN, (230, 110, 100), .3), shade=.3, lw=8)
# crooked mouth, one corner down
c.ink([(fx - 45, hy + 158), (fx + 5, hy + 166), (fx + 55, hy + 158), (fx + 84, hy + 172)], 8)
c.ink([(fx - 5, hy + 182), (fx + 30, hy + 184)], 4)
for _ in range(45):  # stubble
    a, r = rng.uniform(.15, 2.9), rng.uniform(.82, .97)
    c.dot(hx + 200 * r * math.cos(a) + 25, hy + 190 * r * math.sin(a) + 12, 2, (90, 60, 60, 255))

# messy mop of hair
hair, n = [], 26
for i in range(n + 1):
    t = math.pi * .9 + (math.pi * 1.25) * i / n
    rr = 222 + (70 if i % 2 else 22) + rng.uniform(-14, 14)
    hair.append((hx + rr * math.cos(t), hy + rr * .95 * math.sin(t)))
bangs = [(hx + 215, hy - 60), (hx + 150, hy - 95), (hx + 120, hy - 40), (hx + 85, hy - 110), (hx + 30, hy - 70),
         (hx - 10, hy - 120), (hx - 70, hy - 85), (hx - 105, hy - 125), (hx - 160, hy - 90), (hx - 205, hy - 20)]
c.part(hair + bangs, HAIR, smooth=0, lw=10, shade=0)
for k in range(5):  # loose strands
    a = math.radians(220 + k * 22)
    x0, y0 = hx + 270 * math.cos(a), hy + 260 * math.sin(a)
    c.ink([(x0, y0), (x0 + rng.randint(-30, 30), y0 - rng.randint(30, 60)), (x0 + rng.randint(-40, 40), y0 - rng.randint(60, 90))], 6)

# rim light toward the sun (upper right) on the whole silhouette
A = np.array(c.img)[..., 3] > 0
rim = A & ~np.roll(A, (8, -8), axis=(0, 1))
R = np.zeros((H, W, 4), np.uint8); R[rim] = (255, 226, 170, 235)
c.img = Image.alpha_composite(c.img, Image.fromarray(R).filter(ImageFilter.GaussianBlur(1.4)))
over(c.img)

# ================= FOREGROUND (scribbled, thick ink, slightly soft = closest plane) =================
s = Char()
s.part(limb([(-60, 1715), (120, 1748), (300, 1790)], [34, 34, 34]), (60, 170, 170, 255), shade=.3, lw=13)  # painted rail
for k, x in enumerate((-30, 85, 200)):  # crooked turquoise fence posts, paint chipped
    top = 1580 + k * 50 + rng.randint(-20, 20)
    tilt = rng.randint(-14, 14)
    s.part([(x, H + 40), (x + 4 + tilt, top), (x + 42 + tilt, top - 34), (x + 82 + tilt, top), (x + 86, H + 40)], (70, 190, 186, 255), smooth=0, shade=.3, lw=13)
    s.part(ellipse(x + 40 + tilt, top + 120, 16, 24, .3), (180, 120, 90, 255), shade=0, lw=4)  # chipped spot
s.part(limb([(1040, H + 40), (1035, 1300), (1030, 880)], [64, 60, 56]), (50, 70, 140, 255), shade=.3, lw=13)  # near pole
s.part([(1000, 1120), (1075, 1110), (1080, 1210), (1004, 1218)], (255, 214, 70, 255), smooth=0, shade=.2, lw=8)  # poster
s.ink([(1015, 1150), (1060, 1146)], 5); s.ink([(1015, 1180), (1050, 1178)], 5)
for i in range(7):  # leafy bush with flowers, bottom right
    s.part(bumps(880 + i * 40 + rng.randint(-20, 20), 1790 + rng.randint(-60, 60), 90, 55, seed=i), (40, 140, 110, 255), shade=.3, lw=12)
for _ in range(14):
    s.dot(rng.randint(800, 1080), rng.randint(1720, 1900), rng.randint(7, 11), rng.choice(POP) + (255,))
over(fog(s.img, .22, (22, 10, 28)), 2.5)

# dust: some sharp (mid), some big & blurry (front)
for blur, n_, rmax in ((1.2, 60, 5), (6, 12, 16)):
    L, d = new()
    for _ in range(n_):
        x, y, r = rng.randint(0, W), rng.randint(450, 1850), rng.uniform(2, rmax)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 220, 170, rng.randint(60, 170)))
    over(L, blur)

# grade: vignette + grain
a = np.array(img).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W]
v = 1 - .5 * (((xx - W * .45) / (W * .8)) ** 2 + ((yy - H * .55) / (H * .65)) ** 2)
a[..., :3] *= np.clip(v, .35, 1)[..., None]
m_ = a[..., :3].mean(-1, keepdims=True); a[..., :3] = m_ + (a[..., :3] - m_) * 1.12
a[..., :3] += np.random.default_rng(1).normal(0, 6, (H, W, 1))
out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGB")
assert out.size == (W, H)
out.save(sys.argv[1] if len(sys.argv) > 1 else "scribble_folk_v2.png")
