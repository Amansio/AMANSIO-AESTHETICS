"""2D parallax street that reads as 3D (still frame). Flat layers only, each placed at a real depth Z, so a camera pan
would move them by 1/Z (true parallax). 3D cues: a perspective ground plane, side walls showing in the gaps between
houses, depth haze per layer, cast shadows sheared onto the ground, depth-of-field on the nearest and farthest layers.
Reuses the drawn street textures/props (street_world) and Toma's walk pose (walk_test). usage: python3 parallax_street.py out.png"""
import math, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import street_world as sw
from scribble_lib import Char, ellipse, bumps, mix, INK
from walk_test import toma_sprite, S as TOMA_S

W, H = 1080, 1920
F, CX, YH, CAMH = 900., 540., 1000., 1.6      # focal px, centre, horizon row, eye height (m)
HAZE = np.array([226, 190, 176], np.float32)
rng = random.Random(21)
img = Image.new("RGBA", (W, H))


def P(X, Y, Z):
    return CX + F * X / Z, YH - F * (Y - CAMH) / Z


def haze(im, Z, k=42.):
    a = np.asarray(im, np.float32).copy()
    t = 1 - math.exp(-Z / k)
    a[..., :3] = a[..., :3] * (1 - t) + HAZE * t
    return Image.fromarray(a.astype(np.uint8))


def put(layer, im, X, Z, Ybase=0., h_m=None, w_m=None, anchor='bottom'):
    """Paste a flat picture standing at depth Z, bottom-centre at world X (scale = F/Z)."""
    if h_m is not None:
        w_m = h_m * im.width / im.height
    px_w, px_h = max(1, int(F * w_m / Z)), max(1, int(F * w_m / Z * im.height / im.width))
    sp = im.resize((px_w, px_h), Image.LANCZOS)
    x, y = P(X, Ybase, Z)
    layer.alpha_composite(sp, (int(x - px_w / 2), int(y - px_h)))
    return sp, (int(x - px_w / 2), int(y - px_h))


def cast_shadow(layer, sp, pos, strength=110, squash=.28, shear=.9):
    """Sun low from the left-front: the shadow lies on the ground behind/right of the object."""
    a = sp.split()[-1]
    h = max(1, int(sp.height * squash))
    sh = a.resize((sp.width, h))
    sh = sh.transform((sp.width + int(h * shear) + 4, h), Image.AFFINE, (1, shear, -h * shear, 0, 1, 0), resample=Image.BICUBIC)
    dark = Image.new("RGBA", sh.size, (25, 15, 35, 0))
    dark.putalpha(sh.point(lambda v: v * strength // 255))
    layer.alpha_composite(dark.filter(ImageFilter.GaussianBlur(3)), (pos[0], pos[1] + sp.height - h))


# ---------------- L0 sky (Z = inf: never moves) ----------------
y = np.arange(H, dtype=np.float32)[:, None, None]
t = np.clip(y / YH, 0, 1)
sky = np.array([70, 70, 140]) * (1 - t) + np.array([255, 178, 140]) * t
img = Image.fromarray(np.broadcast_to(sky, (H, W, 3)).astype(np.uint8)).convert("RGBA")
c = Char((W, H))
c.part(ellipse(250, 860, 120, 120, n=60), (255, 222, 150, 255), shade=0, lw=7)          # low sun, behind the far blocks
for x, y_, s in ((140, 330, .8), (760, 220, .7), (930, 520, .6), (420, 600, .5)):
    c.part(bumps(x, y_, 190 * s, 56 * s, n=6, seed=x, amt=.45), (255, 214, 200, 255), shade=.25, lw=7)
for x, y_ in ((600, 400), (650, 430), (560, 440)):
    c.ink([(x - 18, y_ - 5), (x, y_ + 4), (x + 18, y_ - 7)], 5)
img.alpha_composite(c.img)
glow = Image.new("RGBA", (W, H)); ImageDraw.Draw(glow).ellipse([30, 640, 470, 1080], fill=(255, 200, 140, 120))
img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60)))

# ---------------- L1 far skyline of blocs (Z = 70) ----------------
L1 = Image.new("RGBA", (W, H)); c = Char((W, H))
x = -20.
while x < W + 20:
    w_, h_ = rng.randint(70, 150), rng.randint(140, 330)
    base = P(0, 0, 70)[1]
    c.part([(x, base + 6), (x, base - h_), (x + w_, base - h_), (x + w_, base + 6)], (120, 100, 140, 255), smooth=0, shade=0, lw=5)
    for yy in range(int(base - h_ + 14), int(base - 6), 18):
        for xx in range(int(x + 8), int(x + w_ - 10), 16):
            if rng.random() < .3:
                c.d.rectangle([xx, yy, xx + 7, yy + 9], fill=(255, 214, 130, 255))
    x += w_ + rng.randint(4, 30)
L1.alpha_composite(c.img)
img.alpha_composite(haze(L1, 70, 55).filter(ImageFilter.GaussianBlur(1.4)))

# ---------------- L2 the big bloc (Z = 22): ONE floor texture stamped, plus its side wall ----------------
L2 = Image.new("RGBA", (W, H))
bz, bx0, bx1, bh = 22., 1.5, 16., 30.
floor = sw.TIM['bloc']
fw = int(F * 6 / bz); fh = int(F * 3 / bz)
fl = floor.resize((fw, fh), Image.LANCZOS)
xa, ya = P(bx0, bh, bz); xb, yb = P(bx1, 0, bz)
for yy in range(int(ya), int(yb), fh):
    for xx in range(int(xa), int(xb), fw):
        L2.alpha_composite(fl, (xx, yy))
L2.alpha_composite(sw.TIM['kiosk'].resize((int(xb - xa), int(F * 3.6 / bz))), (int(xa), int(yb - F * 3.6 / bz)))
c = Char((W, H))
side = [P(bx0, 0, bz), P(bx0, bh, bz), P(bx0, bh, bz + 12), P(bx0, 0, bz + 12)]        # left side wall, receding to the VP
c.part(side, (120, 118, 116, 255), smooth=0, shade=0, lw=6)
for k in range(1, 10):
    c.ink([P(bx0, 3 * k, bz), P(bx0, 3 * k, bz + 12)], 3)
c.ink([P(bx0, 0, bz), P(bx0, bh, bz), P(bx1, bh, bz)], 7)
for z_ in (bz + 1, bz + 5):  # antennas on the roof
    c.ink([P(bx0 + 3, bh, z_), P(bx0 + 3, bh + 2.5, z_)], 5); c.ink([P(bx0 + 2, bh + 2, z_), P(bx0 + 4.2, bh + 2.1, z_)], 4)
L2.alpha_composite(c.img)
img.alpha_composite(haze(L2, bz, 38))

# ---------------- L3 row of houses (Z = 9) with alleys showing side walls ----------------
L3 = Image.new("RGBA", (W, H))
hz = 9.
X, i = -7.5, 0
poles = []
while X < 8.5:
    w_ = rng.choice([4.2, 5.0, 5.6]); h_ = rng.choice([5.2, 5.8, 7.4])
    tex = sw.TIM[f'house{i % 5}']
    facade = tex.resize((int(F * w_ / hz), int(F * h_ / hz)), Image.LANCZOS)
    x0, y0 = P(X, h_, hz)
    c = Char((W, H))
    # side wall on the side facing away from the centre (what you'd see of a box), receding to the VP
    sx = X if X + w_ / 2 < 0 else X + w_
    c.part([P(sx, 0, hz), P(sx, h_, hz), P(sx, h_, hz + 6), P(sx, 0, hz + 6)], (150, 132, 120, 255), smooth=0, shade=0, lw=6)
    c.part([P(X - .3, h_, hz), P(X + w_ + .3, h_, hz), P(X + w_ + .3, h_, hz + 4), P(X - .3, h_, hz + 4)], (150, 70, 60, 255), smooth=0, shade=0, lw=6)  # roof edge
    L3.alpha_composite(c.img)
    L3.alpha_composite(facade, (int(x0), int(y0)))
    c = Char((W, H)); c.ink([P(X, 0, hz), P(X, h_, hz), P(X + w_, h_, hz), P(X + w_, 0, hz)], 7); L3.alpha_composite(c.img)
    if rng.random() < .6:
        put(L3, sw.TIM['antenna'], X + w_ * .6, hz + 2, Ybase=h_, h_m=1.8)
    X += w_ + rng.choice([0, 0, 1.6])                   # some alleys -> side walls show
    i += 1
for Xp in (-5.6, 1.9):
    poles.append((Xp, 7.2))
    put(L3, sw.TIM['pole'], Xp, 7.2, h_m=8.2)
img.alpha_composite(haze(L3, hz, 45))

# ---------------- L4 ground: perspective-mapped tiles (the strongest 3D cue) ----------------
ys = np.arange(int(YH) + 1, H)
Z = (F * CAMH / (ys - YH))[:, None]
Xg = (np.arange(W)[None, :] - CX) * Z / F
ZZ = np.broadcast_to(Z, Xg.shape)
side_t = np.asarray(sw.TIM['sidewalk'].convert("RGB"), np.float32); asph = np.asarray(sw.TIM['asphalt'].convert("RGB"), np.float32)


def tex_at(t, u, v):
    th, tw = t.shape[:2]
    return t[(v * th).astype(int) % th, (u * tw).astype(int) % tw]


g = np.where((ZZ > 5.6)[..., None], tex_at(side_t, Xg / 1.6, ZZ / 1.6), tex_at(asph, Xg / 3, ZZ / 3))
g = np.where(((np.abs(ZZ - 3.7) < .07) & ((Xg % 3) < 1.6))[..., None], np.array([226, 220, 200]), g)       # faded lane dashes
g = np.where(((ZZ > 5.45) & (ZZ < 5.6))[..., None], np.array([200, 196, 186]), g)                          # curb face
g = g * (.78 + .22 * np.clip((ZZ - 1.5) / 7, 0, 1))[..., None]                                             # nearer ground a bit darker
tt = (1 - np.exp(-ZZ / 45))[..., None]
g = g * (1 - tt) + HAZE * tt
ground = Image.fromarray(g.astype(np.uint8)).convert("RGBA")
gmask = Image.new("L", (W, len(ys)), 0)
ImageDraw.Draw(gmask).rectangle([0, int(P(0, 0, hz)[1] - YH - 1), W, len(ys)], fill=255)                    # ground starts at the house fronts
img.paste(ground, (0, int(YH) + 1), gmask)


def flat(name, X, Zc, w_m, d_m):
    """A flat decal lying on the ground: width F*w/Z, foreshortened depth F*CAMH*d/Z^2."""
    im = sw.TIM[name]
    sp = im.resize((max(1, int(F * w_m / Zc)), max(1, int(F * CAMH * d_m / Zc ** 2))), Image.LANCZOS)
    x, y_ = P(X, 0, Zc)
    img.alpha_composite(sp, (int(x - sp.width / 2), int(y_ - sp.height / 2)))


flat('puddle', -2.1, 3.0, 2.6, 1.2); flat('paper', 1.8, 2.6, 2.0, 1.0); flat('pothole', 2.6, 4.2, 1.2, .8)
flat('manhole', -.3, 4.6, 1.0, 1.0); flat('oil', -3.2, 4.4, 1.6, .7); flat('butts', .9, 3.4, 1.0, .5)
flat('hopscotch', -4.6, 6.6, .9, 2.0)

# ---------------- L5 props on the sidewalk + Toma (same depth band), with cast shadows ----------------
L5 = Image.new("RGBA", (W, H))
props = [('dumpster', -4.0, 7.0, 1.45), ('bag', -3.0, 6.6, .75), ('bagblue', -2.6, 6.9, .6), ('box', -4.9, 6.4, .55),
         ('mattress', 4.6, 8.0, 1.9), ('cart', 3.2, 6.6, 1.0), ('dog', 1.0, 7.4, .55), ('tire', 5.0, 6.5, .62),
         ('pigeons', -.6, 6.2, .32), ('cone', 2.4, 5.2, .7), ('cone', 2.85, 5.0, .65), ('litter', -1.6, 5.9, .28), ('weeds', 6.2, 8.4, .4)]
for name, X, Zp, hm in sorted(props, key=lambda p: -p[2]):
    sp = sw.TIM[name].resize((max(1, int(F * hm / Zp * sw.TIM[name].width / sw.TIM[name].height)), max(1, int(F * hm / Zp))), Image.LANCZOS)
    x, y_ = P(X, .15 if Zp > 5.6 else 0, Zp)
    pos = (int(x - sp.width / 2), int(y_ - sp.height))
    cast_shadow(L5, sp, pos)
    L5.alpha_composite(sp, pos)
img.alpha_composite(haze(L5, 6.5, 55))
# cables: pole tops -> bloc
c = Char((W, H))
for Xp, Zp in poles:
    a = np.array([Xp, 7.9, Zp]); b = np.array([bx0 + 2, 9, bz])
    c.ink([P(*(a + (b - a) * u - np.array([0, .9 * math.sin(math.pi * u), 0]))) for u in np.linspace(0, 1, 24)], 4)
pa, pb = np.array([poles[0][0], 7.9, poles[0][1]]), np.array([poles[1][0], 7.9, poles[1][1]])
c.ink([P(*(pa + (pb - pa) * u - np.array([0, 1.1 * math.sin(math.pi * u), 0]))) for u in np.linspace(0, 1, 24)], 4)
img.alpha_composite(c.img)

# Toma: mid-stride pose from the walk rig, standing on the road at Z = 2.4
spr, (ax, ay), _ = toma_sprite(1.0)
TZ, TX = 2.45, -.15
k = F / (TZ * 714) / TOMA_S * 1.1
sp = spr.resize((int(spr.width * k), int(spr.height * k)), Image.LANCZOS)
fx_, fy_ = P(TX, 0, TZ)
pos = (int(fx_ - ax * k), int(fy_ - ay * k))
blob = Image.new("RGBA", (W, H)); ImageDraw.Draw(blob).ellipse([fx_ - 170, fy_ - 26, fx_ + 190, fy_ + 30], fill=(25, 15, 35, 120))
img.alpha_composite(blob.filter(ImageFilter.GaussianBlur(8)))
cast_shadow(img, sp, pos, strength=95, squash=.22, shear=1.3)
img.alpha_composite(sp, pos)

# ---------------- L6 foreground (Z = 1.1): big, soft, fastest parallax ----------------
L6 = Image.new("RGBA", (W, H))
for name, X, hm in (('bag', -.95, .75), ('bagblue', -.6, .6), ('cone', .95, .7)):
    put(L6, sw.TIM[name], X, 1.15, h_m=hm)
img.alpha_composite(L6.filter(ImageFilter.GaussianBlur(7)))

out = img.convert("RGB")
assert out.size == (W, H)
out.save(sys.argv[1] if len(sys.argv) > 1 else "parallax_street.png")
