"""Delfi in the ocean: Scribble Folk style, flat layers at depth (parallax-ready), water haze per layer, no shader.
usage: python3 ocean.py out.png"""
import math, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scribble_lib import Char, ellipse, bumps, limb, mix, INK
from dolphin import dolphin

W, H = 1080, 1920
WATER = np.array([34, 96, 150], np.float32)           # what distance fades into
rng = random.Random(8)


def haze(im, t):
    a = np.asarray(im, np.float32).copy()
    a[..., :3] = a[..., :3] * (1 - t) + WATER * t
    return Image.fromarray(a.astype(np.uint8))


# ---------------- water column + surface (the sky only exists as the bright surface) ----------------
y = np.arange(H, dtype=np.float32)[:, None, None]
t = np.clip(y / 1500, 0, 1)
img = Image.fromarray(np.broadcast_to(np.array([132, 214, 232]) * (1 - t) + np.array([28, 82, 140]) * t, (H, W, 3)).astype(np.uint8)).convert("RGBA")
c = Char((W, H), seed=3)
surf = [(x, 150 + 14 * math.sin(x * .02) + 8 * math.sin(x * .053 + 1)) for x in range(-20, W + 40, 20)]
c.part(surf + [(W + 40, -40), (-20, -40)], (196, 240, 250, 255), smooth=0, shade=0, lw=7)
for k in range(9):  # light ripples on the underside of the surface
    x0 = rng.randint(0, W); y0 = rng.randint(185, 300)
    c.ink([(x0 + i * 22, y0 + 6 * math.sin(i)) for i in range(5)], 4, col=(220, 250, 255, 255))
img.alpha_composite(c.img)
sun = Image.new("RGBA", (W, H)); ImageDraw.Draw(sun).ellipse([620, -120, 980, 240], fill=(255, 255, 220, 170))
img.alpha_composite(sun.filter(ImageFilter.GaussianBlur(40)))
rays = Image.new("L", (W, H)); rd = ImageDraw.Draw(rays)
for k in range(10):  # god rays fanning down from the sun
    x = 560 + k * 52 + rng.uniform(-20, 20); sp = rng.uniform(30, 70); ang = rng.uniform(-.35, -.05)
    rd.polygon([(x - sp * .3, 150), (x + sp * .3, 150), (x + sp + 1500 * ang + 200, H), (x - sp + 1500 * ang - 60, H)], fill=40)
ra = np.asarray(rays.filter(ImageFilter.GaussianBlur(18)), np.float32)[..., None] / 255
a = np.asarray(img, np.float32); a[..., :3] = a[..., :3] + ra * np.array([210, 250, 255]) * .5
img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

# ---------------- far: reef silhouettes + a far school (deepest haze, slight blur) ----------------
L = Image.new("RGBA", (W, H)); c = Char((W, H), seed=4)
for x, w_, h_ in ((-60, 380, 260), (260, 300, 180), (520, 420, 300), (880, 320, 220)):
    c.part(bumps(x + w_ / 2, 1420, w_ / 2, h_, n=5, seed=x, amt=.25), (70, 120, 150, 255), shade=0, lw=5)
for _ in range(40):  # far school of tiny fish
    fx, fy = rng.uniform(80, 520), rng.uniform(560, 760)
    c.part([(fx - 12, fy), (fx, fy - 5), (fx + 10, fy), (fx, fy + 5)], (60, 110, 150, 255), smooth=0, shade=0, ink=False)
    c.part([(fx + 9, fy), (fx + 17, fy - 5), (fx + 17, fy + 5)], (60, 110, 150, 255), smooth=0, shade=0, ink=False)
L.alpha_composite(c.img)
img.alpha_composite(haze(L, .6).filter(ImageFilter.GaussianBlur(1.6)))

# ---------------- seabed: sand in perspective with ripples + caustics ----------------
HZ = 1380
ys = np.arange(HZ, H)
depth = 1 / ((ys - HZ + 30) / 540)[:, None]                                 # 1/row distance, like a ground plane
sand = np.zeros((len(ys), W, 3), np.float32) + np.array([226, 206, 160])
xs = np.arange(W)[None, :]
rip = np.sin((xs * .02 * depth ** -.2) + (ys[:, None] * .9 / np.maximum(depth, .5)) * 1.0)    # ripples tighter with distance
sand *= (.9 + .06 * rip)[..., None]
ca = np.asarray(Image.fromarray((np.random.default_rng(3).random((70, 120)) * 255).astype(np.uint8)).resize((W, len(ys)), Image.BICUBIC), np.float32) / 255
sand += (np.clip((ca - .62) * 6, 0, 1) * 40)[..., None]                    # caustic light
tt = np.clip(.65 - (ys[:, None] - HZ) / 900, 0, .65)[..., None]
sand = sand * (1 - tt) + WATER * tt
seabed = Image.fromarray(np.clip(sand, 0, 255).astype(np.uint8)).convert("RGBA")
c = Char((W, len(ys)), seed=5)
c.ink([(x, 6 + 8 * math.sin(x * .013)) for x in range(-20, W + 40, 30)], 6)
seabed.alpha_composite(c.img)
img.alpha_composite(seabed, (0, HZ))

# ---------------- mid reef: rocks, corals, kelp, anemones (light haze) ----------------
L = Image.new("RGBA", (W, H)); c = Char((W, H), seed=6)
c.part(bumps(170, 1440, 210, 120, n=5, seed=1, amt=.25), (120, 116, 140, 255), shade=.3, lw=9)
c.part(bumps(900, 1460, 230, 140, n=5, seed=2, amt=.25), (110, 112, 136, 255), shade=.3, lw=9)
for x0, col in ((60, (240, 110, 120)), (300, (250, 170, 70)), (820, (190, 110, 230)), (1010, (240, 110, 120))):
    for b in range(5):  # branching coral
        ang = -math.pi / 2 + (b - 2) * .35
        p1 = (x0, 1400); p2 = (x0 + 70 * math.cos(ang), 1400 + 90 * math.sin(ang)); p3 = (p2[0] + 40 * math.cos(ang - .3), p2[1] + 60 * math.sin(ang - .3))
        c.part(limb([p1, p2, p3], [20, 14, 10]), col + (255,), shade=.25, lw=6)
c.part(ellipse(700, 1330, 90, 110), (250, 200, 90, 255), shade=.25, lw=8)                      # sea fan
for k in range(7):
    c.ink([(700, 1440), (700 + (k - 3) * 26, 1240 + abs(k - 3) * 14)], 4, col=(200, 140, 50, 255))
c.part(bumps(520, 1450, 80, 50, n=6, seed=7, amt=.35), (120, 200, 150, 255), shade=.25, lw=7)    # anemone
for k in range(8):
    c.ink([(460 + k * 17, 1430), (450 + k * 19, 1380 - (k % 3) * 12)], 6, col=(140, 230, 170, 255))
for x0 in (420, 610, 760):  # kelp
    pts = [(x0 + 30 * math.sin(i * .7 + x0), 1460 - i * 60) for i in range(11)]
    c.part(limb(pts, [26] * 11), (80, 150, 90, 255), shade=.25, lw=7)
for (sx, sy, col) in ((330, 1640, (250, 140, 80)), (760, 1720, (240, 90, 110))):  # starfish on the sand
    c.part([(sx + (44 if k % 2 == 0 else 18) * math.cos(-math.pi / 2 + k * math.pi / 5), sy + (44 if k % 2 == 0 else 18) * .6 * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)],
           col + (255,), smooth=0, shade=.2, lw=6)
c.part(ellipse(560, 1800, 40, 18), (250, 230, 220, 255), shade=.2, lw=6)                          # shell
L.alpha_composite(c.img)
img.alpha_composite(haze(L, .22))

# ---------------- mid fish (a few, coloured) ----------------
L = Image.new("RGBA", (W, H)); c = Char((W, H), seed=9)
for fx, fy, s, col in ((250, 420, 1, (250, 200, 60)), (330, 470, .8, (250, 200, 60)), (900, 1120, 1.1, (90, 200, 220)), (840, 560, .9, (250, 120, 90))):
    c.part(ellipse(fx, fy, 46 * s, 26 * s), col + (255,), shade=.3, lw=6)
    c.part([(fx + 40 * s, fy), (fx + 74 * s, fy - 24 * s), (fx + 74 * s, fy + 24 * s)], col + (255,), smooth=0, shade=0, lw=6)
    c.dot(fx - 26 * s, fy - 6 * s, 6 * s, INK)
    c.ink([(fx - 8 * s, fy - 20 * s), (fx - 8 * s, fy + 20 * s)], 4)
L.alpha_composite(c.img)
img.alpha_composite(haze(L, .12))

# ---------------- Delfi (hero layer): tired, coffee bubbling ----------------
c = Char((1500, 1000), seed=31)
dolphin(c, 'tired', steam=False)
d = c.img.crop(c.img.getbbox())
d = d.resize((960, int(960 * d.height / d.width)), Image.LANCZOS)
dx, dy = 60, 760
shadow = Image.new("RGBA", (W, H)); ImageDraw.Draw(shadow).ellipse([dx + 120, 1560, dx + 860, 1640], fill=(20, 50, 80, 90))
img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(20)))                      # soft shadow on the sand far below
img.alpha_composite(d, (dx, dy))
c = Char((W, H), seed=10)
bx, by = dx + 960 * (930 - 222) / (1306 - 222), dy - 20                               # bubbles from the blowhole
for k, (ox, oy, r) in enumerate(((0, 0, 14), (-20, -60, 10), (10, -120, 18), (-6, -200, 12), (16, -270, 8))):
    c.part(ellipse(bx + ox, by + oy, r, r), (200, 236, 250, 255), shade=0, lw=4); c.dot(bx + ox - r * .3, by + oy - r * .3, r * .25, (255, 255, 255, 255))
img.alpha_composite(c.img)

# ---------------- foreground kelp + rock, big and soft (closest layer) ----------------
L = Image.new("RGBA", (W, H)); c = Char((W, H), seed=12)
for x0, ph in ((-30, 0), (60, 1.4), (1060, 2.2)):
    pts = [(x0 + 50 * math.sin(i * .55 + ph), H + 40 - i * 150) for i in range(10)]
    c.part(limb(pts, [70] * 10), (40, 110, 70, 255), shade=.25, lw=12)
c.part(bumps(980, 1980, 260, 200, n=5, seed=4, amt=.2), (70, 70, 96, 255), shade=.25, lw=12)
for _ in range(14):
    x, y_, r = rng.uniform(40, W - 40), rng.uniform(300, 1800), rng.uniform(6, 20)
    c.part(ellipse(x, y_, r, r), (200, 236, 250, 255), shade=0, lw=3)
L.alpha_composite(c.img)
img.alpha_composite(L.filter(ImageFilter.GaussianBlur(5)))

out = img.convert("RGB")
assert out.size == (W, H)
out.save(sys.argv[1] if len(sys.argv) > 1 else "ocean.png")
