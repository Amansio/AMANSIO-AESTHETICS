"""Wide shot: painterly, real-life-ish wet old-town alley at sunset (true 1-point perspective) + Scribble Folk cast."""
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scribble_lib import Char, rim, bumps, ellipse
from cast import CAST, person

W, H = 1080, 1920
F, CX, CY, CAMH = 700.0, 540.0, 1150.0, 1.6   # focal, vanishing point, camera height (m)
XW, ZEND = 4.2, 30.0                           # alley half-width, where the alley opens
HAZE = np.array([236, 168, 150], np.float32)
SUNP = (540, CY - 70)
rng = random.Random(4)
nrng = np.random.default_rng(4)


def proj(X, h, Z):
    return (CX + F * X / Z, CY + F * (CAMH - h) / Z)


def fbm(shape, scales, seed):
    r = np.random.default_rng(seed)
    out = np.zeros(shape, np.float32)
    for k, s in enumerate(scales):
        small = r.random((max(2, shape[0] // s), max(2, shape[1] // s))).astype(np.float32)
        out += np.array(Image.fromarray((small * 255).astype(np.uint8)).resize(shape[::-1], Image.BICUBIC), np.float32) / 255 / (k + 1)
    return out / sum(1 / (k + 1) for k in range(len(scales)))


TEX = fbm((512, 512), (64, 16, 4), 1)  # plaster texture in wall (h, Z) space


def hazed(col, Z, amt=1.0):
    t = (1 - math.exp(-Z / 38)) * amt
    return np.array(col, np.float32) * (1 - t) + HAZE * t


def bbox_mask(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0 = max(0, int(min(xs)) - 1), max(0, int(min(ys)) - 1)
    x1, y1 = min(W, int(max(xs)) + 2), min(H, int(max(ys)) + 2)
    if x1 <= x0 or y1 <= y0:
        return None
    m = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in pts], fill=255)
    return x0, y0, x1, y1, np.array(m, np.float32) / 255


def fill(tgt, pts, col, a=1.0, add=False):
    b = bbox_mask(pts)
    if b is None:
        return
    x0, y0, x1, y1, m = b
    m = (m * a)[..., None]
    reg = tgt[y0:y1, x0:x1]
    reg[:] = reg + m * np.array(col, np.float32) if add else reg * (1 - m) + m * np.array(col, np.float32)


def quad_wall(X, z0, z1, h0, h1):
    return [proj(X, h0, z0), proj(X, h1, z0), proj(X, h1, z1), proj(X, h0, z1)]


# ================= SKY + FAR END =================
img = np.zeros((H, W, 3), np.float32)
E = np.zeros((H, W, 3), np.float32)  # emissive light (bloomed later)
ys = np.arange(H, dtype=np.float32)[:, None]
stops = [(0, (34, 52, 104)), (500, (96, 92, 160)), (850, (214, 128, 140)), (1060, (255, 176, 112)), (CY, (255, 214, 150))]
for (y0, c0), (y1, c1) in zip(stops, stops[1:]):
    t = np.clip((ys - y0) / (y1 - y0), 0, 1)[..., None]
    sel = ((ys >= y0) & (ys <= y1))[..., None]
    img = np.where(sel, np.array(c0) + (np.array(c1) - np.array(c0)) * t, img)
img = np.broadcast_to(img, (H, W, 3)).copy()
cl = fbm((H, W), (220, 90, 30), 7)  # soft sunset clouds
cmask = np.clip((cl - .55) * 5, 0, 1)[..., None] * (ys < CY - 120)[..., None]
cloud_col = np.where(ys[..., None] > 700, np.array([255, 150, 130]), np.array([150, 110, 180]))
img = img * (1 - cmask * .55) + cloud_col * cmask * .55
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
d_sun = np.hypot(xx - SUNP[0], yy - SUNP[1])
img += (np.exp(-d_sun / 120)[..., None] * np.array([255, 200, 140]) * .55 + np.exp(-d_sun / 420)[..., None] * np.array([255, 160, 110]) * .35)
E += (d_sun < 40)[..., None] * np.array([255, 240, 200], np.float32) * .3

# distant town silhouette beyond the alley mouth (dome + towers), hazed
far = [(300, CY + 4), (300, CY - 60), (360, CY - 70), (380, CY - 110), (410, CY - 110), (420, CY - 80), (470, CY - 85),
       (478, CY - 200), (490, CY - 215), (502, CY - 200), (510, CY - 90), (520, CY - 120)]
far += [(520 + 46 * (1 - math.cos(t)), CY - 120 - 52 * math.sin(t)) for t in np.linspace(0, math.pi, 14)]
far += [(612, CY - 120), (612, CY - 95), (660, CY - 95), (670, CY - 130), (700, CY - 130), (712, CY - 70), (780, CY - 65), (780, CY + 4)]
fill(img, far, (178, 112, 136))
fill(img, [(564, CY - 172), (568, CY - 205), (572, CY - 172)], (178, 112, 136))
for _ in range(16):
    x, y = rng.randint(330, 760), rng.randint(int(CY - 90), int(CY - 10))
    fill(E, ellipse(x, y, 2.2, 2.2, n=8), (255, 200, 120), .8, add=True)

# ================= GROUND (per pixel: wet cobbles, puddles) =================
gy_ = np.arange(int(CY) + 1, H)
Zg = (F * CAMH / (gy_ - CY))[:, None].astype(np.float32)
Xg = ((np.arange(W) - CX)[None, :] * Zg / F).astype(np.float32)
row = np.floor(Zg / .17)
off = (row % 2) * .12
u = (Xg + off) / .24
col_ = np.floor(u)
fu, fv = u - col_, Zg / .17 - row
hsh = (np.sin(row * 12.9898 + col_ * 78.233) * 43758.5453) % 1  # per-stone hash
dist = np.maximum(np.abs(fu - .5), np.abs(fv - .5))
stone = .78 + .3 * hsh + .14 * (.5 - fv)                 # varied stones, domed (lit far edge)
mortar = np.clip((dist - .40) * 12, 0, 1)
pix = F * .17 / Zg                                       # stone size in pixels -> fade detail when tiny
w_ = np.clip((pix - 2) / 6, 0, 1)
tone = (stone * (1 - mortar * .55)) * w_ + .9 * (1 - w_)
base = np.array([74, 64, 78], np.float32) * tone[..., None]
pud_n = fbm((len(gy_), W), (90, 30), 3)
ZZ = np.broadcast_to(Zg, Xg.shape)
puddle = np.clip((pud_n - .56) * 9, 0, 1) * (ZZ < 22)
gutter = np.exp(-(Xg / .25) ** 2) * .25
base *= (1 - gutter)[..., None]
img[int(CY) + 1:] = base

# ================= WALLS =================
PAL = [(214, 168, 104), (196, 112, 82), (226, 200, 140), (204, 140, 132), (140, 158, 120), (120, 142, 170), (230, 214, 186), (180, 120, 150)]
SHUT = [(60, 110, 80), (120, 70, 50), (70, 90, 130), (150, 60, 60)]
AWN = [(170, 40, 50), (30, 90, 80), (40, 50, 110), (190, 120, 30)]
POPF = [(255, 90, 110), (255, 220, 80), (255, 255, 255), (200, 120, 255)]

segs = []
for sd in (-1, 1):
    z = 1.2
    while z < ZEND:
        dz = rng.uniform(3.2, 5.8)
        segs.append(dict(sd=sd, z0=z, z1=min(z + dz, ZEND), X=sd * (XW + rng.uniform(0, .25)), hgt=rng.uniform(9, 15),
                         col=rng.choice(PAL), shop=rng.random() < .6, ivy=rng.random() < .25))
        z += dz
segs.sort(key=lambda s: -s['z0'])  # painter: far to near


def facade(s):
    sd, X, z0, z1, hgt = s['sd'], s['X'], s['z0'], s['z1'], s['hgt']
    b = bbox_mask(quad_wall(X, z0, z1, 0, hgt))
    if b is None:
        return
    x0, y0, x1, y1, m = b
    Y, Xp = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = Xp - CX
    dx = np.where(np.abs(dx) < 1, 1, dx)
    Z = np.clip(F * X / dx, .5, 200)
    h = CAMH - (Y - CY) * Z / F
    tex = TEX[(np.abs(h) * 38).astype(int) % 512, (Z * 38).astype(int) % 512]
    c = np.array(s['col'], np.float32)
    light = (.58 + .3 * np.clip(h / hgt, 0, 1)) * (.72 + .28 * np.clip(h / 1.2, 0, 1)) * (.86 + .28 * tex)
    streak = TEX[(Z * 9).astype(int) % 512, 7] * np.clip((h - hgt * .55) / hgt, 0, 1)  # rain stains from the top
    col = c * (light - streak * .35)[..., None]
    if sd > 0:  # low sun from the far-left grazes the upper right wall
        sun_line = 6 + .14 * Z + .8 * np.sin(Z * .7)
        lit = np.clip((h - sun_line) * 2, 0, 1)
        col = col * (1 - lit[..., None] * .2) + lit[..., None] * np.array([255, 170, 110]) * .45
    else:
        col *= np.array([.86, .9, 1.06])  # left wall in cool shade
    if s['ivy']:
        iv = fbm((y1 - y0, x1 - x0), (24, 8), int(z0 * 10))
        ivm = np.clip((iv - .58 + .22 * (1 - np.clip(h / 7, 0, 1))) * 6, 0, 1)
        col = col * (1 - ivm[..., None]) + ivm[..., None] * np.array([60, 110, 60]) * (.7 + .6 * iv[..., None])
    t = (1 - np.exp(-Z / 38))[..., None]
    col = col * (1 - t) + HAZE * t
    mm = m[..., None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - mm) + col * mm


def window(s, zc, fh, lit):
    sd, X, Zm = s['sd'], s['X'], zc + .4
    fill(img, quad_wall(X, zc - .08, zc + .93, fh - .08, fh + 1.68), hazed((70, 56, 60), Zm))  # recess frame
    if lit:
        warm = (255, 196, 120) if rng.random() < .7 else (255, 230, 180)
        fill(img, quad_wall(X, zc, zc + .85, fh, fh + 1.6), hazed(warm, Zm, .5))
        fill(E, quad_wall(X, zc, zc + .85, fh, fh + 1.6), np.array(warm) * .55, add=True)
        fill(img, quad_wall(X, zc, zc + .22, fh, fh + 1.6), hazed((240, 150, 110), Zm, .5))  # curtain
    else:
        fill(img, quad_wall(X, zc, zc + .85, fh, fh + 1.6), hazed((62, 70, 104), Zm))
        fill(img, quad_wall(X, zc, zc + .85, fh + .9, fh + 1.6), hazed((110, 110, 150), Zm))  # sky glint
    fill(img, quad_wall(X, zc + .40, zc + .45, fh, fh + 1.6), hazed((50, 40, 46), Zm))
    fill(img, quad_wall(X, zc - .1, zc + .95, fh - .16, fh - .05), hazed((235, 225, 210), Zm))  # sill
    if rng.random() < .45:
        sc = rng.choice(SHUT)
        for za in (zc - .42, zc + .87):
            fill(img, quad_wall(X, za, za + .38, fh, fh + 1.6), hazed(sc, Zm))
            for k in range(5):
                fill(img, quad_wall(X, za, za + .38, fh + .15 + k * .3, fh + .19 + k * .3), hazed(np.array(sc) * .7, Zm))


def balcony(s, zc, fh):
    sd, X = s['sd'], s['X']
    Xo = X - sd * .6
    fill(img, [proj(X, fh, zc - .3), proj(Xo, fh, zc - .3), proj(Xo, fh, zc + 1.15), proj(X, fh, zc + 1.15)], hazed((60, 50, 56), zc))
    fill(img, [proj(Xo, fh - .15, zc - .3), proj(Xo, fh, zc - .3), proj(Xo, fh, zc + 1.15), proj(Xo, fh - .15, zc + 1.15)], hazed((200, 190, 180), zc))
    for zz in np.arange(zc - .3, zc + 1.2, .14):  # railing bars
        fill(img, [proj(Xo, fh, zz), proj(Xo, fh + .9, zz), proj(Xo, fh + .9, zz + .025), proj(Xo, fh, zz + .025)], hazed((40, 34, 40), zz))
    fill(img, [proj(Xo, fh + .86, zc - .3), proj(Xo, fh + .92, zc - .3), proj(Xo, fh + .92, zc + 1.15), proj(Xo, fh + .86, zc + 1.15)], hazed((40, 34, 40), zc))
    for k in range(2):  # flower pots spilling over
        zp = zc + k * .9
        x, y = proj(Xo + sd * .1, fh + .5, zp)
        r = F * .35 / zp
        fill(img, bumps(x, y, r, r * .7, n=6, seed=int(zp * 10)), hazed((60, 120, 70), zp))
        for _ in range(5):
            fill(img, ellipse(x + rng.uniform(-r, r) * .8, y + rng.uniform(-r, r) * .5, r * .12, r * .12, n=8), hazed(rng.choice(POPF), zp))


def shopfront(s):
    sd, X, z0, z1 = s['sd'], s['X'], s['z0'], s['z1']
    za, zb = z0 + .5, z1 - 1.6
    if zb - za < 1:
        return
    Zm = (za + zb) / 2
    fill(img, quad_wall(X, za - .1, zb + .1, .3, 2.6), hazed((50, 36, 40), Zm))
    glow = rng.choice([(255, 196, 120), (255, 214, 150), (255, 170, 110)])
    fill(img, quad_wall(X, za, zb, .4, 2.5), hazed(glow, Zm, .4))
    fill(E, quad_wall(X, za, zb, .4, 2.5), np.array(glow) * .32, add=True)
    for zz in np.arange(za + .9, zb, .9):  # mullions + shelves of goods
        fill(img, quad_wall(X, zz, zz + .06, .4, 2.5), hazed((50, 36, 40), Zm))
    for k in range(int((zb - za) / .25)):
        zz = za + .1 + k * .25
        fill(img, quad_wall(X, zz, zz + .16, .5, .5 + rng.uniform(.2, .6)), hazed(rng.choice(POPF + PAL), Zm, .6))
    fill(img, quad_wall(X, z1 - 1.35, z1 - .45, 0, 2.3), hazed((84, 52, 40), Zm))  # door
    fill(img, quad_wall(X, z1 - 1.25, z1 - .55, 1.3, 2.15), hazed((255, 200, 130), Zm, .4))
    fill(E, quad_wall(X, z1 - 1.25, z1 - .55, 1.3, 2.15), (120, 90, 50), add=True)
    ac = rng.choice(AWN)
    zz, k = za - .2, 0
    while zz < zb + .2:  # striped awning tilting into the street
        c = ac if k % 2 == 0 else (236, 226, 210)
        fill(img, [proj(X, 3.0, zz), proj(X - sd * 1.1, 2.45, zz), proj(X - sd * 1.1, 2.45, zz + .3), proj(X, 3.0, zz + .3)], hazed(c, zz))
        fill(img, [proj(X - sd * 1.1, 2.45, zz), proj(X - sd * 1.1, 2.25, zz), proj(X - sd * 1.1, 2.25, zz + .3), proj(X - sd * 1.1, 2.45, zz + .3)], hazed(np.array(c) * .75, zz))
        zz += .3; k += 1
    if rng.random() < .7:  # hanging sign, perpendicular to the wall
        zs = z0 + .3
        sc = rng.choice([(40, 120, 110), (150, 40, 60), (230, 180, 60), (60, 60, 120)])
        fill(img, [proj(X, 3.5, zs), proj(X - sd * 1.0, 3.5, zs), proj(X - sd * 1.0, 3.55, zs), proj(X, 3.55, zs)], hazed((40, 30, 36), zs))
        fill(img, [proj(X - sd * .2, 2.8, zs), proj(X - sd * .9, 2.8, zs), proj(X - sd * .9, 3.4, zs), proj(X - sd * .2, 3.4, zs)], hazed(sc, zs))
        if rng.random() < .5:
            fill(E, [proj(X - sd * .3, 2.95, zs), proj(X - sd * .8, 2.95, zs), proj(X - sd * .8, 3.25, zs), proj(X - sd * .3, 3.25, zs)], (255, 120, 160), .7, add=True)


def roofline(s):
    sd, X, z0, z1, hgt = s['sd'], s['X'], s['z0'], s['z1'], s['hgt']
    if rng.random() < .6:
        zc = rng.uniform(z0 + .5, z1 - 1)
        fill(img, [proj(X + sd * 1.5, hgt, zc), proj(X + sd * 1.5, hgt + 1.6, zc), proj(X + sd * 1.5, hgt + 1.6, zc + .6), proj(X + sd * 1.5, hgt, zc + .6)],
             hazed((120, 80, 80), zc))
    Xe = X - sd * .5
    fill(img, [proj(X, hgt, z0), proj(Xe, hgt + .1, z0), proj(Xe, hgt + .1, z1), proj(X, hgt, z1)], hazed((60, 40, 40), z0))
    fill(img, [proj(Xe, hgt + .1, z0), proj(Xe, hgt + .38, z0), proj(Xe, hgt + .38, z1), proj(Xe, hgt + .1, z1)], hazed((166, 80, 56), z0))
    fill(img, quad_wall(X, z0, z1, hgt - .5, hgt - .35), hazed(np.array(s['col']) * 1.1, z0))  # cornice
    fill(img, quad_wall(X, z1 - .14, z1, 0, hgt), hazed(np.array(s['col']) * .8, z1))       # pilaster edge
    fill(img, quad_wall(X, z1 - .3, z1 - .24, 0, hgt), hazed((70, 70, 76), z1))             # drainpipe


for s in segs:
    facade(s)
    fh = 3.6
    while fh + 1.6 < s['hgt'] - .8:
        zc = s['z0'] + .6
        while zc + .9 < s['z1'] - .4:
            window(s, zc, fh, rng.random() < .35)
            if rng.random() < .18:
                balcony(s, zc, fh)
            zc += 1.75
        fh += 3.1
    if s['shop']:
        shopfront(s)
    else:
        window(s, s['z0'] + .7, .9, rng.random() < .5)
        fill(img, quad_wall(s['X'], s['z1'] - 1.4, s['z1'] - .5, 0, 2.3), hazed((70, 46, 40), s['z1']))
    roofline(s)
    if rng.random() < .45:  # wall lantern
        zl = s['z1'] - .1
        x, y = proj(s['X'] - s['sd'] * .45, 3.3, zl)
        x0, y0 = proj(s['X'], 3.5, zl)
        fill(img, [(x0, y0), (x, y - 2), (x, y + 2), (x0, y0 + 4)], hazed((40, 30, 36), zl))
        r = F * .14 / zl
        fill(img, ellipse(x, y + r, r * .6, r, n=12), (255, 226, 160))
        fill(E, ellipse(x, y + r, r * 1.6, r * 1.8, n=16), (255, 190, 110), .9, add=True)

# string lights + laundry across the alley
for zl in (4.6, 7.8, 11.5, 16, 22):
    pts = [proj(Xs, 5.3 - .75 * (1 - (Xs / XW) ** 2), zl) for Xs in np.linspace(-XW, XW, 40)]
    ImageDraw.Draw(im_ := Image.new("L", (W, H), 0)).line(pts, fill=255, width=max(1, int(F * .015 / zl)))
    a = (np.array(im_, np.float32) / 255)[..., None]
    img = img * (1 - a) + a * hazed((40, 30, 40), zl)
    for k, Xs in enumerate(np.arange(-XW + .2, XW, .45)):
        x, y = proj(Xs, 5.3 - .75 * (1 - (Xs / XW) ** 2) - .08, zl)
        r = max(1.2, F * .05 / zl)
        c = (255, 230, 170) if k % 3 else (255, 170, 120)
        fill(img, ellipse(x, y, r, r, n=10), c)
        fill(E, ellipse(x, y, r * 1.6, r * 1.6, n=10), np.array(c) * .9, add=True)
lz = 9.5
pts = [proj(Xs, 8.4 - .5 * (1 - (Xs / XW) ** 2), lz) for Xs in np.linspace(-XW, XW, 30)]
ImageDraw.Draw(im_ := Image.new("L", (W, H), 0)).line(pts, fill=255, width=2)
a = (np.array(im_, np.float32) / 255)[..., None]
img = img * (1 - a) + a * hazed((50, 40, 50), lz)
for Xs in np.arange(-XW + .6, XW - .4, .7):
    hh = 8.4 - .5 * (1 - (Xs / XW) ** 2)
    w_, d_ = rng.uniform(.35, .55), rng.uniform(.45, .8)
    fill(img, [proj(Xs, hh, lz), proj(Xs + w_, hh, lz), proj(Xs + w_, hh - d_, lz), proj(Xs, hh - d_, lz)], hazed(rng.choice(POPF + [(90, 160, 220), (120, 200, 140)]), lz))

# ================= WET REFLECTIONS (mirror each column about its wall-bottom line) =================
bg = img.copy() + E * .6
yb = CY + CAMH * np.abs(np.arange(W) - CX) / XW
src_y = (2 * yb[None, :] - np.arange(int(CY) + 1, H)[:, None])
rip = (np.sin(np.arange(int(CY) + 1, H)[:, None] * .5 + fbm((len(gy_), W), (40,), 9) * 6) * 1.5).astype(np.float32)
src_x = np.clip(np.arange(W)[None, :] + rip * (.4 + puddle), 0, W - 1).astype(int)
valid = (src_y >= 0)
refl = bg[np.clip(src_y, 0, H - 1).astype(int), src_x] * valid[..., None]
refl = np.array(Image.fromarray(np.clip(refl, 0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(2)), np.float32)
wet = (.14 + .55 * puddle)[..., None]
ground = img[int(CY) + 1:]
vis = (np.arange(int(CY) + 1, H)[:, None] > yb[None, :])[..., None]  # only floor pixels not covered by walls
newg = ground * (1 - wet) + refl * wet * np.array([.85, .85, .95])
t = (1 - np.exp(-ZZ / 38))[..., None]
newg = newg * (1 - t) + HAZE * t
img[int(CY) + 1:] = np.where(vis, newg, ground)
# manhole
x, y = proj(.8, 0, 5.2)
fill(img, ellipse(x, y, F * .35 / 5.2, F * .35 * .3 / 5.2, n=30), (50, 44, 52))

# ================= PAINTERLY PASS on the set (before the cast) =================
lowE = np.array(Image.fromarray(np.clip(E, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(8)), np.float32)
bloom = np.array(Image.fromarray(np.clip(E, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(40)), np.float32)
img = img + lowE * .45 + bloom * .8
pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.ModeFilter(5))
canvas = fbm((H, W), (3, 1), 11)  # canvas tooth
img = np.array(pil, np.float32) * (.94 + .12 * canvas[..., None])

# soft god rays from the alley mouth
rays = Image.new("L", (W, H), 0)
rd = ImageDraw.Draw(rays)
for k in range(9):
    a = math.radians(rng.uniform(205, 335)); sp = math.radians(rng.uniform(1.5, 3.5))
    rd.polygon([SUNP, (SUNP[0] + 2600 * math.cos(a - sp), SUNP[1] - 2600 * abs(math.sin(a - sp))),
                (SUNP[0] + 2600 * math.cos(a + sp), SUNP[1] - 2600 * abs(math.sin(a + sp)))], fill=40)
for k in range(7):
    a = math.radians(rng.uniform(20, 160)); sp = math.radians(rng.uniform(2, 4))
    rd.polygon([SUNP, (SUNP[0] + 2600 * math.cos(a - sp), SUNP[1] + 2600 * math.sin(a - sp)),
                (SUNP[0] + 2600 * math.cos(a + sp), SUNP[1] + 2600 * math.sin(a + sp))], fill=26)
ra = np.array(rays.filter(ImageFilter.GaussianBlur(24)), np.float32)[..., None] / 255
img = img + ra * np.array([255, 200, 150]) * .55
mist = np.exp(-((ys - CY - 40) / 120) ** 2)[..., None] * .22
img = img * (1 - mist) + HAZE * mist

# ================= CAST =================
scene = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
placements = [('Vera', 1.4, 12, -1), ('Bruno', 2.6, 8.5, -1), ('Nana Ilinca', -2.5, 8.0, 1),
              ('Momo', -2.0, 4.0, 1), ('Pip', 1.8, 3.5, -1), ('Toma (protagonist)', -.2, 3.0, 1)]
for name, X, Z, flip in placements:
    cx, gy = proj(X, 0, Z)
    s = F * 1.75 / (Z * 1250)
    c = Char((W, H), cx=cx, gy=gy, s=s, flip=flip, seed=int(Z * 100))
    person(c, CAST[name], random.Random(int(Z * 7)))
    k = max(3, int(14 * s))
    c.img = rim(c.img, int(math.copysign(k, SUNP[0] - cx)), -k, (255, 214, 160, 235), 1.2)
    a = np.array(c.img, np.float32)
    t = (1 - math.exp(-Z / 38)) * .9
    a[..., :3] = a[..., :3] * np.array([.94, .92, .98]) * (1 - t) + HAZE * t  # sit them in the same air
    cimg = Image.fromarray(a.astype(np.uint8))
    # contact shadow + wet reflection mirrored about the feet line
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([cx - 210 * s, gy - 24 * s, cx + 230 * s, gy + 28 * s], fill=(20, 10, 30, 150))
    scene = Image.alpha_composite(scene, sh.filter(ImageFilter.GaussianBlur(6)))
    iy = int(round(gy))
    rf = np.zeros_like(a)
    n_ = min(H - iy, iy)
    rf[iy:iy + n_] = a[iy - 1:iy - 1 - n_:-1] if iy - 1 - n_ >= 0 else a[iy - 1::-1][:n_]
    fade = np.clip(1 - (np.arange(H) - iy) / (1250 * s * .45), 0, 1)  # reflection dies out away from the feet
    rf[..., 3] *= .24 * fade[:, None]
    rf[..., :3] *= .8
    scene = Image.alpha_composite(scene, Image.fromarray(rf.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5)))
    scene = Image.alpha_composite(scene, cimg)

# ================= FOREGROUND: soft out-of-focus leaves in the corners (depth) =================
fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
fd = ImageDraw.Draw(fg)
for cx_, cy_ in ((-30, 1900), (60, 1960), (1100, 1880), (1010, 1960)):
    for _ in range(14):
        a_ = rng.uniform(0, 2 * math.pi); r_ = rng.uniform(40, 170)
        x, y = cx_ + r_ * math.cos(a_), cy_ + r_ * math.sin(a_) * .7
        fd.polygon(ellipse(x, y, rng.uniform(40, 70), rng.uniform(16, 26), a_, n=16), fill=(28 + rng.randint(0, 20), 52 + rng.randint(0, 30), 44, 255))
scene = Image.alpha_composite(scene, fg.filter(ImageFilter.GaussianBlur(9)))

# grade: vignette, saturation, grain
o = np.array(scene.convert("RGB"), np.float32)
v = 1 - .45 * (((xx - W / 2) / (W * .75)) ** 2 + ((yy - H * .55) / (H * .65)) ** 2)
o *= np.clip(v, .4, 1)[..., None]
m_ = o.mean(-1, keepdims=True); o = m_ + (o - m_) * 1.1
o += nrng.normal(0, 5, (H, W, 1))
out = Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))
assert out.size == (W, H)
out.save(sys.argv[1] if len(sys.argv) > 1 else "wide_alley.png")
