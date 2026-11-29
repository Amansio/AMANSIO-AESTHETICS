"""Village street, Scribble Folk style, 2D parallax that reads as 3D (still, no shader).
Same rules as parallax_street: flat pictures placed at real depths Z (scale F/Z), a perspective ground plane,
side walls receding to the vanishing point, haze per depth, cast shadows, blur only on the nearest/farthest layers.
usage: python3 village.py out.png"""
import math, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import street_world as sw
from scribble_lib import Char, ellipse, bumps, limb, mix, INK
from cast import CAST, person
from walk_test import toma_sprite, S as TOMA_S

W, H = 1080, 1920
F, CX, YH, CAMH = 900., 540., 1000., 1.6
HAZE = np.array([214, 214, 200], np.float32)
rng = random.Random(33)


def P(X, Y, Z):
    return CX + F * X / Z, YH - F * (Y - CAMH) / Z


def haze(im, Z, k=55.):
    a = np.asarray(im, np.float32).copy()
    t = 1 - math.exp(-Z / k)
    a[..., :3] = a[..., :3] * (1 - t) + HAZE * t
    return Image.fromarray(a.astype(np.uint8))


def hcol(col, Z, k=55.):
    t = 1 - math.exp(-Z / k)
    return tuple(int(c * (1 - t) + h * t) for c, h in zip(col, HAZE)) + (255,)


def sprite(size, draw):
    c = Char(size, seed=len(draw.__name__)); draw(c)
    return c.img.crop(c.img.getbbox())


def shadowed(sp, strength=105, squash=.28, shear=.9):
    h = max(1, int(sp.height * squash))
    sh = sp.split()[-1].resize((sp.width, h)).transform((sp.width + int(h * shear) + 4, h), Image.AFFINE,
                                                         (1, shear, -h * shear, 0, 1, 0), resample=Image.BICUBIC)
    dark = Image.new("RGBA", sh.size, (40, 30, 20, 0)); dark.putalpha(sh.point(lambda v: v * strength // 255))
    out = Image.new("RGBA", (sh.width, sp.height + 6))
    out.alpha_composite(dark.filter(ImageFilter.GaussianBlur(3)), (0, sp.height - h))
    out.alpha_composite(sp, (0, 0))
    return out


def place(layer, sp, X, Z, h_m, Y=0., shadow=True, k=55.):
    im = sp.resize((max(1, int(F * h_m / Z * sp.width / sp.height)), max(1, int(F * h_m / Z))), Image.LANCZOS)
    im = haze(im, Z, k)
    x, y = P(X, Y, Z)
    w = im.width
    if shadow:
        im = shadowed(im)
    layer.alpha_composite(im, (int(x - w / 2), int(y - (im.height - 6 if shadow else im.height))))


# ================= village props (each drawn once) =================
ROOF = (196, 84, 56, 255)


def village_house(seed, wall):
    """6 m x 6.2 m street face: whitewashed wall, blue plinth, two shuttered windows with geraniums, wooden gable."""
    r = random.Random(seed)
    c = Char((600, 620), seed=seed)
    c.part([(300, 20), (590, 300), (10, 300)], (150, 100, 60, 255), smooth=0, shade=.15, lw=8)                 # gable boards
    for x in range(40, 580, 26):
        top = 300 - (290 - abs(x - 300)) * 280 / 290
        c.ink([(x, max(top, 30)), (x, 296)], 3, col=(110, 70, 40, 255))
    c.part(ellipse(300, 190, 30, 30), (60, 40, 30, 255), shade=0, lw=5)                                        # vent
    c.ink([(300, 230), (300, 150)], 4, col=(230, 200, 120, 255)); c.ink([(260, 190), (340, 190)], 4, col=(230, 200, 120, 255))
    c.part([(300, 0), (600, 296), (600, 322), (300, 28), (0, 322), (0, 296)], ROOF, smooth=0, shade=0, lw=9)  # tiled eaves
    for k in range(8):
        c.ink([(300 - k * 37, 12 + k * 37), (300 - k * 37 - 10, 40 + k * 37)], 3, col=(140, 50, 30, 255))
        c.ink([(300 + k * 37, 12 + k * 37), (300 + k * 37 + 10, 40 + k * 37)], 3, col=(140, 50, 30, 255))
    c.part([(20, 318), (580, 318), (580, 620), (20, 620)], wall + (255,), smooth=0, shade=.12, lw=8)
    c.part([(20, 560), (580, 560), (580, 620), (20, 620)], (70, 110, 180, 255), smooth=0, shade=0, lw=6)        # painted plinth
    for _ in range(3):
        x, y = r.randint(60, 540), r.randint(360, 540)
        c.ink([(x, y), (x + 10, y + 24), (x - 4, y + 46)], 3)
    for wx in (90, 370):                                                                                        # shuttered windows
        c.part([(wx - 40, 370), (wx, 370), (wx, 500), (wx - 40, 500)], (70, 140, 90, 255), smooth=0, shade=0, lw=5)
        c.part([(wx + 140, 370), (wx + 180, 370), (wx + 180, 500), (wx + 140, 500)], (70, 140, 90, 255), smooth=0, shade=0, lw=5)
        c.part([(wx, 370), (wx + 140, 370), (wx + 140, 500), (wx, 500)], (90, 130, 190, 255), smooth=0, shade=.2, lw=7)
        c.part([(wx + 8, 380), (wx + 50, 380), (wx + 40, 490), (wx + 8, 490)], (250, 250, 240, 255), smooth=1, shade=0, lw=3)  # lace curtain
        c.ink([(wx + 70, 370), (wx + 70, 500)], 5); c.ink([(wx, 436), (wx + 140, 436)], 5)
        c.part([(wx - 6, 500), (wx + 146, 500), (wx + 140, 524), (wx, 524)], (176, 100, 60, 255), smooth=0, shade=0, lw=5)  # flower box
        for k in range(6):
            c.part(ellipse(wx + 8 + k * 25, 496 - (k % 2) * 8, 13, 11), (226, 40, 60, 255), shade=0, lw=3)
            c.dot(wx + 2 + k * 25, 506, 7, (60, 140, 60, 255))
    return c.img


def gate(c):
    """Tall carved wooden village gate with a little shingle roof."""
    wood, dark = (166, 110, 66, 255), (120, 76, 44, 255)
    c.part([(40, 60), (560, 60), (600, 20), (0, 20)], (110, 80, 60, 255), smooth=0, shade=0, lw=8)
    c.part([(-10, 64), (610, 64), (580, 110), (20, 110)], ROOF, smooth=0, shade=0, lw=8)
    for x in (40, 520):
        c.part([(x, 100), (x + 50, 100), (x + 50, 700), (x, 700)], dark, smooth=0, shade=.2, lw=8)
    c.part([(100, 130), (500, 130), (500, 700), (100, 700)], wood, smooth=0, shade=.15, lw=8)
    for x in range(120, 500, 32):
        c.ink([(x, 140), (x, 690)], 3, col=(120, 76, 44, 255))
    c.part(ellipse(300, 260, 70, 70), (220, 180, 110, 255), shade=0, lw=6)                                       # carved sun
    for k in range(12):
        a = k * math.pi / 6
        c.ink([(300 + 78 * math.cos(a), 260 + 78 * math.sin(a)), (300 + 104 * math.cos(a), 260 + 104 * math.sin(a))], 5)
    c.ink([(300, 140), (300, 700)], 6)
    c.dot(280, 450, 9, INK)


def fence(c):
    for k in range(10):
        x = 20 + k * 50
        c.part([(x, 250), (x, 40), (x + 18, 10), (x + 36, 40), (x + 36, 250)], (176, 130, 84, 255), smooth=0, shade=.2, lw=6)
    for y in (80, 190):
        c.part([(0, y), (520, y - 6), (520, y + 14), (0, y + 20)], (140, 96, 60, 255), smooth=0, shade=0, lw=5)


def well(c):
    c.part([(60, 330), (60, 220), (300, 220), (300, 330)], (170, 165, 160, 255), smooth=1, shade=.25, lw=9)
    for y in (250, 290):
        c.ink([(60, y), (300, y)], 3)
    for x in (80, 270):
        c.part([(x, 220), (x + 18, 220), (x + 18, 60), (x, 60)], (130, 86, 50, 255), smooth=0, shade=0, lw=6)
    c.part([(30, 80), (180, 0), (330, 80), (300, 92), (180, 30), (60, 92)], ROOF, smooth=0, shade=0, lw=7)
    c.ink([(90, 120), (280, 120)], 8)
    c.part([(160, 120), (200, 120), (196, 180), (164, 180)], (120, 120, 130, 255), smooth=0, shade=.2, lw=5)  # bucket
    c.ink([(280, 120), (310, 150)], 6)


def haystack(c):
    c.part(bumps(160, 210, 150, 170, n=4, seed=3, amt=.12), (226, 190, 90, 255), shade=.25, lw=9)
    c.ink([(160, 30), (160, -20)], 7)
    for k in range(9):
        x = 50 + k * 26
        c.ink([(x, 150 + (k % 3) * 40), (x + 14, 186 + (k % 3) * 40)], 3, col=(190, 150, 60, 255))


def tree(c):
    c.part(limb([(300, 860), (290, 640), (310, 450)], [90, 66, 50]), (120, 86, 56, 255), shade=.3, lw=12)
    c.part(bumps(300, 320, 280, 250, n=9, seed=1, amt=.16), (90, 160, 80, 255), shade=.3, lw=13)
    c.part(bumps(240, 250, 100, 76, n=5, seed=2, amt=.2), (140, 200, 110, 255), shade=0, ink=False)
    for x, y in ((210, 380), (360, 300), (420, 420)):
        c.dot(x, y, 14, (220, 60, 50, 255))                                                     # apples


def church(c):
    c.part([(80, 520), (80, 300), (320, 300), (320, 520)], (246, 242, 230, 255), smooth=0, shade=.15, lw=8)
    c.part([(60, 304), (200, 230), (340, 304)], (150, 156, 170, 255), smooth=0, shade=0, lw=7)
    c.part([(150, 300), (150, 140), (250, 140), (250, 300)], (246, 242, 230, 255), smooth=0, shade=.15, lw=8)
    c.part([(140, 144), (200, -40), (260, 144)], (170, 176, 190, 255), smooth=0, shade=.2, lw=7)            # tin spire
    c.ink([(200, -40), (200, -110)], 6); c.ink([(176, -86), (224, -86)], 6)
    c.part(ellipse(200, 200, 22, 30), (70, 90, 140, 255), shade=0, lw=5)
    c.part([(176, 520), (176, 440), (224, 440), (224, 520)], (110, 70, 40, 255), smooth=0, shade=0, lw=5)


def chicken(col):
    def f(c):
        c.part(bumps(120, 120, 80, 60, n=4, seed=col[0], amt=.12), col + (255,), shade=.25, lw=7)
        c.part([(40, 90), (20, 40), (60, 60), (70, 40), (90, 80)], col + (255,), smooth=1, shade=0, lw=6)  # tail
        c.part(ellipse(185, 70, 34, 32), col + (255,), shade=.2, lw=6)
        c.part([(184, 38), (194, 22), (204, 36), (214, 24), (220, 42)], (220, 40, 40, 255), smooth=0, shade=0, lw=4)
        c.part([(214, 70), (240, 78), (214, 86)], (240, 180, 50, 255), smooth=0, shade=0, lw=4)
        c.dot(196, 64, 5, INK)
        for x in (100, 140):
            c.ink([(x, 176), (x - 4, 220), (x - 18, 226)], 5, col=(220, 150, 40, 255))
    return f


def goose(c):
    c.part(bumps(130, 170, 100, 56, n=4, seed=9, amt=.1), (248, 248, 244, 255), shade=.2, lw=7)
    c.part(limb([(200, 150), (226, 90), (220, 30)], [34, 28, 30]), (248, 248, 244, 255), shade=.2, lw=7)
    c.part(ellipse(228, 34, 26, 22), (248, 248, 244, 255), shade=0, lw=6)
    c.part([(248, 30), (286, 40), (248, 50)], (240, 140, 40, 255), smooth=0, shade=0, lw=4)
    c.dot(234, 26, 5, INK)
    for x in (110, 150):
        c.ink([(x, 222), (x, 262), (x + 16, 266)], 5, col=(240, 140, 40, 255))


def cart(c):
    c.part([(40, 140), (460, 140), (440, 230), (60, 230)], (160, 110, 64, 255), smooth=0, shade=.2, lw=8)
    for x in range(70, 440, 50):
        c.ink([(x, 146), (x, 224)], 3, col=(110, 70, 40, 255))
    c.part(bumps(250, 110, 180, 60, n=5, seed=4, amt=.2), (226, 190, 90, 255), shade=.2, lw=7)               # hay load
    for x in (140, 360):
        c.part(ellipse(x, 270, 74, 74), (0, 0, 0, 0), shade=0, lw=9)
        for k in range(6):
            a = k * math.pi / 3
            c.ink([(x, 270), (x + 70 * math.cos(a), 270 + 70 * math.sin(a))], 5)
        c.dot(x, 270, 10, INK)
    c.ink([(460, 190), (600, 250)], 9)


def woodpile(c):
    for row in range(4):
        for k in range(7 - row):
            x, y = 50 + k * 56 + row * 28, 260 - row * 50
            c.part(ellipse(x, y, 28, 26), (190, 140, 90, 255), shade=.15, lw=5)
            c.ink([(x - 10, y), (x + 10, y + 4)], 2, col=(130, 90, 50, 255))


def sunflower(c):
    c.part(limb([(100, 600), (104, 300), (96, 120)], [14, 12, 10]), (80, 140, 60, 255), shade=0, lw=5)
    for y, s in ((420, 1), (300, -1)):
        c.part([(100, y), (100 + s * 80, y - 40), (100 + s * 30, y - 10)], (80, 150, 60, 255), smooth=1, shade=0, lw=4)
    for k in range(14):
        a = k * 2 * math.pi / 14
        c.part(ellipse(100 + 58 * math.cos(a), 110 + 58 * math.sin(a), 26, 12, a), (250, 200, 40, 255), shade=0, lw=4)
    c.part(ellipse(100, 110, 42, 42), (110, 70, 30, 255), shade=0, lw=6)


def bench(c):
    c.part([(20, 80), (380, 80), (380, 110), (20, 110)], (150, 100, 60, 255), smooth=0, shade=0, lw=6)
    c.part([(30, 20), (370, 20), (370, 44), (30, 44)], (150, 100, 60, 255), smooth=0, shade=0, lw=6)
    for x in (50, 340):
        c.part([(x, 20), (x + 16, 20), (x + 16, 190), (x, 190)], (110, 70, 40, 255), smooth=0, shade=0, lw=5)


def grass_tuft(c):
    r = random.Random(4)
    for k in range(16):
        x = 20 + k * 14
        c.ink([(x, 200), (x + r.randint(-40, 40), r.randint(10, 120))], 7, col=(80, 150, 60, 255))


S = {n: sprite(sz, f) for n, sz, f in [('gate', (620, 720), gate), ('fence', (540, 260), fence), ('well', (360, 340), well),
                                        ('haystack', (330, 400), haystack), ('tree', (620, 880), tree), ('church', (400, 640), church),
                                        ('hen_w', (260, 240), chicken((248, 244, 236))), ('hen_b', (260, 240), chicken((170, 100, 60))),
                                        ('goose', (300, 280), goose), ('cart', (620, 360), cart), ('woodpile', (440, 300), woodpile),
                                        ('sunflower', (200, 620), sunflower), ('bench', (400, 200), bench), ('tuft', (280, 210), grass_tuft)]}
HOUSES = [village_house(1, (246, 244, 236)), village_house(2, (240, 220, 150)), village_house(3, (200, 220, 236))]

# ================= sky: golden afternoon =================
y = np.arange(H, dtype=np.float32)[:, None, None]
t = np.clip(y / YH, 0, 1)
img = Image.fromarray(np.broadcast_to(np.array([110, 170, 230]) * (1 - t) + np.array([255, 224, 170]) * t, (H, W, 3)).astype(np.uint8)).convert("RGBA")
c = Char((W, H), seed=2)
c.part(ellipse(180, 640, 90, 90, n=60), (255, 236, 160, 255), shade=0, lw=7)
for x, y_, s in ((300, 250, .9), (820, 360, .7), (560, 520, .5)):
    c.part(bumps(x, y_, 190 * s, 58 * s, n=6, seed=x, amt=.45), (255, 252, 244, 255), shade=.2, lw=7)
for x, y_ in ((700, 200), (740, 230), (660, 240), (780, 190)):
    c.ink([(x - 16, y_ - 4), (x, y_ + 4), (x + 16, y_ - 6)], 5)
img.alpha_composite(c.img)
g_ = Image.new("RGBA", (W, H)); ImageDraw.Draw(g_).ellipse([0, 460, 380, 840], fill=(255, 230, 160, 130))
img.alpha_composite(g_.filter(ImageFilter.GaussianBlur(60)))

# ================= far hills + forest + church (Z 40-80) =================
L = Image.new("RGBA", (W, H)); c = Char((W, H), seed=5)
base = P(0, 0, 70)[1]
c.part([(x, base - 70 - 60 * math.sin(x * .006 + 1) - 30 * math.sin(x * .015)) for x in range(-20, W + 40, 20)] + [(W + 40, H), (-20, H)],
       (150, 190, 120, 255), smooth=0, shade=0, lw=6)
for x in range(-20, W + 40, 46):  # forest line on the hill crest
    yb = base - 70 - 60 * math.sin(x * .006 + 1) - 30 * math.sin(x * .015)
    c.part(bumps(x, yb - 10, 30, 26, n=4, seed=x, amt=.2), (100, 150, 90, 255), shade=0, lw=4)
L.alpha_composite(c.img)
img.alpha_composite(haze(L, 70).filter(ImageFilter.GaussianBlur(1.2)))
L = Image.new("RGBA", (W, H))
place(L, S['church'], 1.2, 40, 9.5, Y=1.5, shadow=False)
c = Char((W, H), seed=6)
base2 = P(0, 0, 40)[1]
c.part([(x, base2 + 30 - 40 * math.sin(x * .008 + 2)) for x in range(-20, W + 40, 20)] + [(W + 40, H), (-20, H)], (130, 180, 100, 255), smooth=0, shade=0, lw=6)
L.alpha_composite(c.img)
img.alpha_composite(haze(L, 40))

# ================= trees + haystack behind the houses (Z 13-15) =================
L = Image.new("RGBA", (W, H))
for X, Z, hm in ((-7.5, 14, 7.5), (-2.4, 15, 8.2), (3.6, 14.5, 7.8), (8.5, 15, 8.0)):
    place(L, S['tree'], X, Z, hm, shadow=False)
place(L, S['haystack'], -8.6, 12.5, 2.8, shadow=False)
img.alpha_composite(haze(L, 14))

# ================= house row (Z=10): side walls, roofs receding, facades, gate, fences =================
HZ = 10.
L = Image.new("RGBA", (W, H)); c = Char((W, H), seed=7)
row = [('fence', -11.5, 2.6), ('house', -8.6, 6.0), ('fence', -2.6, 2.4), ('gate', -.2, 2.6), ('house', 2.4, 6.0), ('fence', 8.4, 3.0)]
hi = 0
for kind, X, w_ in row:
    if kind == 'house':
        hw, hh, ridge = w_, 3.2, 6.2
        sx = X if X + w_ / 2 < 0 else X + w_                       # wall side facing away from the centre
        c.part([P(sx, 0, HZ), P(sx, hh, HZ), P(sx, hh, HZ + 8), P(sx, 0, HZ + 8)], hcol((206, 196, 180), HZ), smooth=0, shade=0, lw=6)
        c.part([P(X + w_ / 2, ridge, HZ), P(sx, hh, HZ), P(sx, hh, HZ + 8), P(X + w_ / 2, ridge, HZ + 8)], hcol((176, 72, 48), HZ), smooth=0, shade=0, lw=6)
        for k in range(1, 6):                                       # tile rows on the receding roof slope
            u = k / 6
            a_ = P(X + w_ / 2 + (sx - X - w_ / 2) * u, ridge + (hh - ridge) * u, HZ)
            b_ = P(X + w_ / 2 + (sx - X - w_ / 2) * u, ridge + (hh - ridge) * u, HZ + 8)
            c.ink([a_, b_], 3, col=hcol((130, 46, 30), HZ))
        c.ink([P(X + w_ / 2 + .2, ridge + .9, HZ + 4), P(X + w_ / 2 + .2, ridge + .1, HZ + 4)], 8)  # chimney stub
L.alpha_composite(c.img)
for kind, X, w_ in row:
    if kind == 'house':
        im = HOUSES[hi % 3].resize((int(F * w_ / HZ), int(F * 6.2 / HZ)), Image.LANCZOS); hi += 1
        x0, y0 = P(X, 6.2, HZ)
        L.alpha_composite(im, (int(x0), int(y0)))
    elif kind == 'gate':
        place(L, S['gate'], X + w_ / 2, HZ, 3.0, shadow=False, k=1e9)
    else:
        n = int(w_ / 1.6) + 1
        for k in range(n):
            place(L, S['fence'], X + .8 + k * 1.6, HZ, 1.3, shadow=False, k=1e9)
for X in (-8.4, -7.4, 7.0, 7.9):
    place(L, S['sunflower'], X, HZ - .4, 2.2, shadow=False, k=1e9)
img.alpha_composite(haze(L, HZ))

# ================= ground: grass verge, ditch, dirt road (perspective-mapped) =================
ys = np.arange(int(YH) + 1, H)
Z = (F * CAMH / (ys - YH))[:, None]
Xg = (np.arange(W)[None, :] - CX) * Z / F
ZZ = np.broadcast_to(Z, Xg.shape)
r_ = np.random.default_rng(4)
def periodic_noise(n, cut):
    """Low-passed white noise via FFT: smooth AND seamless when tiled."""
    f = np.fft.fft2(r_.random((n, n)))
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n))
    x = np.real(np.fft.ifft2(f * np.exp(-(k / cut) ** 2)))
    return (x - x.min()) / (x.max() - x.min())


noise = periodic_noise(256, 10) * .65 + periodic_noise(256, 40) * .35
fine = noise[((ZZ * 40) % 256).astype(int), ((Xg * 40) % 256).astype(int)]
grass = np.stack([90 + 40 * fine, 150 + 40 * fine, 70 + 20 * fine], -1)
dirt = np.stack([196 + 30 * fine, 160 + 26 * fine, 112 + 20 * fine], -1)
g = np.where((ZZ > 7.9)[..., None], grass, dirt)
g = np.where(((ZZ > 7.6) & (ZZ < 7.9))[..., None], grass * .7, g)                                # ditch in shade
ruts = np.exp(-((ZZ - 5.1) / .22) ** 2) + np.exp(-((ZZ - 3.6) / .2) ** 2)          # soft wheel tracks
g = g * (1 - .16 * ruts[..., None])
mid = np.exp(-((ZZ - 4.3) / .3) ** 2) * np.clip((fine - .45) * 4, 0, 1)                  # grass strip between the tracks
g = g * (1 - mid[..., None]) + grass * mid[..., None]
g = g * (.82 + .18 * np.clip((ZZ - 1.5) / 7, 0, 1))[..., None]
tt = (1 - np.exp(-ZZ / 55))[..., None]
ground = Image.fromarray((g * (1 - tt) + HAZE * tt).astype(np.uint8)).convert("RGBA")
gmask = Image.new("L", (W, len(ys)), 0)
ImageDraw.Draw(gmask).rectangle([0, int(P(0, 0, HZ)[1] - YH - 1), W, len(ys)], fill=255)
img.paste(ground, (0, int(YH) + 1), gmask)


def flat(im, X, Zc, w_m, d_m):
    sp = im.resize((max(1, int(F * w_m / Zc)), max(1, int(F * CAMH * d_m / Zc ** 2))), Image.LANCZOS)
    x, y_ = P(X, 0, Zc)
    img.alpha_composite(sp, (int(x - sp.width / 2), int(y_ - sp.height / 2)))


flat(sw.TIM['puddle'], -2.4, 3.0, 2.8, 1.3); flat(sw.TIM['puddle'], 3.4, 5.0, 1.8, .9)
pebbles = Char((300, 160), seed=8)
for k in range(12):
    pebbles.part(ellipse(rng.uniform(20, 280), rng.uniform(20, 140), rng.uniform(8, 16), rng.uniform(6, 10)), (170, 160, 150, 255), shade=0, lw=3)
flat(pebbles.img, 1.6, 2.6, 1.4, .8); flat(pebbles.img, -4.2, 4.3, 1.4, .8)
c = Char((W, H), seed=9)                                                                         # grass tufts along the verge
for k in range(26):
    X = rng.uniform(-9, 9); Zt = rng.uniform(7.9, 9.6)
    x, y_ = P(X, 0, Zt)
    for j in range(5):
        c.ink([(x + j * 4, y_), (x + j * 4 + rng.randint(-10, 10), y_ - rng.randint(10, 24))], 3, col=(70, 140, 55, 255))
img.alpha_composite(c.img)

# ================= props, Nana at the gate, Toma on the road (back to front) =================
nana = Char((900, 1500), cx=450, gy=1420, s=.6, seed=40)
person(nana, dict(CAST['Nana Ilinca'], armR='cane', armL='down'), random.Random(2))
nana_sp = nana.img.crop(nana.img.getbbox())
items = [('well', -3.4, 7.4, 3.0), ('woodpile', -4.5, 8.8, 1.2), ('cart', 4.1, 7.4, 1.7), ('bench', -1.6, 8.7, .9),
         ('hen_w', .2, 5.4, .45), ('hen_b', .9, 6.0, .42), ('hen_w', -.4, 6.4, .4), ('goose', 2.6, 5.6, .7),
         ('nana', 1.0, 9.0, 1.55), ('dog', 2.1, 8.6, .55), ('cat', 4.5, HZ - .1, .42)]
L = Image.new("RGBA", (W, H))
for name, X, Zp, hm in sorted(items, key=lambda q: -q[2]):
    sp = nana_sp if name == 'nana' else (sw.TIM[name] if name in ('dog', 'cat') else S[name])
    place(L, sp, X, Zp, hm, Y=1.3 if name == 'cat' else 0., shadow=name != 'cat')
for Xp in (-6.3, 4.9):                                                                           # wooden poles + sagging wires
    place(L, sw.TIM['pole'], Xp, 8.0, 8.2, shadow=True)
img.alpha_composite(L)
c = Char((W, H), seed=10)
a, b = np.array([-6.3, 7.95, 8.0]), np.array([4.9, 7.95, 8.0])
for dy in (0, -.35):
    c.ink([P(*(a + (b - a) * u + np.array([0, dy - 1.0 * math.sin(math.pi * u), 0]))) for u in np.linspace(0, 1, 30)], 4)
c.ink([P(*(a + (np.array([-6.3, 6.5, 30.]) - a) * u - np.array([0, .4 * math.sin(math.pi * u), 0]))) for u in np.linspace(0, 1, 20)], 3)
for k, u in enumerate(np.linspace(.2, .8, 4)):                                                   # swallows on the wire
    p = a + (b - a) * u - np.array([0, 1.0 * math.sin(math.pi * u), 0])
    x, y_ = P(*p)
    c.part(ellipse(x, y_ - 9, 9, 11), (40, 40, 70, 255), shade=0, lw=3)
    c.part([(x - 4, y_ - 2), (x - 14, y_ + 12), (x + 2, y_ + 2)], (40, 40, 70, 255), smooth=0, shade=0, lw=2)
img.alpha_composite(c.img)

spr, (ax, ay), _ = toma_sprite(1.0)
TZ, TX = 2.7, -.75
k = F / (TZ * 714) / TOMA_S * 1.1
sp = spr.resize((int(spr.width * k), int(spr.height * k)), Image.LANCZOS)
fx_, fy_ = P(TX, 0, TZ)
blob = Image.new("RGBA", (W, H)); ImageDraw.Draw(blob).ellipse([fx_ - 160, fy_ - 24, fx_ + 180, fy_ + 28], fill=(60, 40, 20, 110))
img.alpha_composite(blob.filter(ImageFilter.GaussianBlur(8)))
ws = shadowed(sp, strength=95, squash=.22, shear=1.3)
img.alpha_composite(ws, (int(fx_ - ax * k), int(fy_ - ay * k)))

# ================= foreground (Z=1.2): tall grass + a sunflower, soft =================
L = Image.new("RGBA", (W, H))
for X, name, hm in ((-.95, 'tuft', .55), (-.75, 'sunflower', 1.5), (1.0, 'tuft', .6), (.82, 'tuft', .5)):
    sp = S[name].resize((max(1, int(F * hm / 1.2 * S[name].width / S[name].height)), int(F * hm / 1.2)), Image.LANCZOS)
    x, y_ = P(X, 0, 1.2)
    L.alpha_composite(sp, (int(x - sp.width / 2), int(y_ - sp.height)))
img.alpha_composite(L.filter(ImageFilter.GaussianBlur(6)))

out = img.convert("RGB")
assert out.size == (W, H)
out.save(sys.argv[1] if len(sys.argv) > 1 else "village.png")
