"""Run-down neighbourhood street in the Scribble Folk style, built with Mario-64 economy:
few hand-drawn textures reused/tiled (a bloc is ONE floor module repeated), props are camera-facing
billboards, litter is flat decals, sky panorama sampled only in front, mipmaps for distance.
Cast (Toma, Vera, Nana) stays 2D. usage: python3 street_world.py OUTDIR [--video]"""
import math, random, sys, os, time, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scribble_lib import Char, rim, bumps, ellipse, limb, mix, INK
from cast import CAST, person

W, H = 1080, 1920
SC = .75                                   # world raster scale (cast is composited at full res)
RW, RH = int(W * SC), int(H * SC)
FPX = (RW / 2) / math.tan(math.radians(31))
NEAR = .1
SUN = np.array([.55, .6, -.55]); SUN /= np.linalg.norm(SUN)
FOG = np.array([222, 196, 170], np.float32) / 255          # warm city smog
FOG0, FOG1, FOGMAX = 25., 150., .75
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
rng = random.Random(13)
DARK = (60, 30, 50)


# ================= texture kit (drawn once, mip-mapped once) =================
def canvas(size, col):
    c = Char(size)
    c.img = Image.new("RGBA", size, tuple(col) + (255,)); c.d = ImageDraw.Draw(c.img)
    return c


def mips(im):
    lv = [np.asarray(im.convert("RGBA"), np.float32) / 255]
    while min(lv[-1].shape[:2]) > 4:
        h, w = lv[-1].shape[:2]
        lv.append(np.asarray(Image.fromarray((lv[-1] * 255).astype(np.uint8)).resize((max(1, w // 2), max(1, h // 2)), Image.BOX), np.float32) / 255)
    return lv


def graffiti(c, x, y, s, r):
    col = r.choice([(240, 60, 120), (60, 200, 240), (250, 210, 40), (120, 230, 90), (170, 90, 250)])
    pts = [(x + i * 26 * s + r.uniform(-8, 8) * s, y + 30 * s * math.sin(i * 1.3 + r.random() * 2)) for i in range(r.randint(5, 8))]
    c.ink(pts, int(20 * s)); c.ink(pts, int(11 * s), col=col + (255,))
    for _ in range(2):
        bx, by = r.choice(pts)
        c.part(ellipse(bx, by, 22 * s, 30 * s, r.uniform(-.5, .5)), col + (255,), shade=0, lw=6)


def window(c, x, y, w, h, r, kind):
    c.part([(x - 10, y - 10), (x + w + 10, y - 10), (x + w + 10, y + h + 10), (x - 10, y + h + 10)], (214, 206, 190, 255), smooth=0, shade=0, lw=7)
    c.part([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], (66, 80, 108, 255), smooth=0, shade=.25, lw=5)
    if kind == 'boarded':
        for k in range(3):
            yy = y + 20 + k * h / 3
            c.part([(x - 14, yy + r.uniform(-8, 8)), (x + w + 14, yy + r.uniform(-8, 8)), (x + w + 14, yy + 34), (x - 14, yy + 30)], (150, 104, 66, 255), smooth=0, shade=0, lw=5)
            c.dot(x + 6, yy + 16, 4, INK); c.dot(x + w - 6, yy + 16, 4, INK)
    else:
        c.ink([(x + w / 2, y), (x + w / 2, y + h)], 5); c.ink([(x, y + h * .45), (x + w, y + h * .45)], 5)
        if kind == 'broken':
            cx, cy = x + w * .3, y + h * .3
            for a in range(6):
                c.ink([(cx, cy), (cx + 50 * math.cos(a), cy + 50 * math.sin(a))], 3, col=(230, 236, 245, 255))
        if kind == 'curtain':
            c.part([(x + 4, y + 4), (x + w * .45, y + 4), (x + w * .3, y + h - 4), (x + 4, y + h - 4)], (230, 150, 140, 255), smooth=1, shade=0, lw=4)
    c.part([(x - 18, y + h + 10), (x + w + 18, y + h + 10), (x + w + 14, y + h + 24), (x - 14, y + h + 24)], (190, 184, 170, 255), smooth=0, shade=0, lw=5)
    if r.random() < .35:  # AC unit
        c.part([(x + w - 60, y + h + 30), (x + w + 20, y + h + 30), (x + w + 20, y + h + 85), (x + w - 60, y + h + 85)], (226, 226, 220, 255), smooth=0, shade=.25, lw=5)
        c.part(ellipse(x + w - 20, y + h + 57, 18, 18), (150, 150, 150, 255), shade=0, lw=3)


def house_tex(seed, col):
    r = random.Random(seed)
    c = canvas((800, 640), col)
    d = ImageDraw.Draw(c.img)
    for _ in range(9):  # grime + streaks
        x = r.randint(0, 800)
        d.polygon(bumps(x, r.randint(120, 600), r.randint(40, 120), r.randint(30, 90), n=5, seed=r.random() * 99, amt=.4),
                  fill=mix(col, (70, 60, 50), r.uniform(.12, .25)))
        d.rectangle([x, 40, x + r.randint(4, 14), 40 + r.randint(80, 260)], fill=mix(col, (70, 60, 50), .2))
    for _ in range(2):  # peeled plaster -> bricks
        x, y = r.randint(80, 700), r.randint(200, 560)
        c.part(bumps(x, y, 70, 46, n=5, seed=x, amt=.3), (176, 100, 80, 255), shade=0, lw=5)
        for k in range(3):
            c.ink([(x - 50, y - 25 + k * 24), (x + 50, y - 25 + k * 24)], 3, col=(130, 70, 60, 255))
    for _ in range(3):
        x, y = r.randint(40, 760), r.randint(60, 300)
        c.ink([(x, y), (x + 12, y + 30), (x - 6, y + 60), (x + 10, y + 95)], 4)
    for k in range(3):  # upper floor
        window(c, 70 + k * 250, 80, 140, 170, r, r.choice(['plain', 'boarded', 'broken', 'curtain']))
    shop = r.random() < .5
    if shop:  # rolling shutter, tagged
        c.part([(60, 380), (520, 380), (520, 640), (60, 640)], (150, 154, 160, 255), smooth=0, shade=.15, lw=8)
        for yy in range(395, 640, 22):
            c.ink([(60, yy), (520, yy)], 3, col=(110, 112, 120, 255))
        graffiti(c, 120, 520, 1.2, r)
    else:
        window(c, 100, 390, 150, 160, r, r.choice(['plain', 'boarded', 'curtain']))
        graffiti(c, 300, 560, 1.0, r)
    c.part([(600, 360), (720, 360), (720, 640), (600, 640)], (96, 78, 70, 255) if r.random() < .5 else (110, 120, 130, 255), smooth=0, shade=.2, lw=8)
    c.dot(705, 510, 7, (200, 180, 60, 255))
    for _ in range(2):  # torn posters
        x, y = r.randint(260, 560), r.randint(320, 420)
        c.part([(x, y), (x + 70, y + 4), (x + 66, y + 96), (x + 6, y + 90)], r.choice([(250, 240, 200, 255), (250, 210, 80, 255), (240, 240, 240, 255)]), smooth=0, shade=0, lw=4)
        for k in range(3):
            c.ink([(x + 10, y + 20 + k * 22), (x + 56, y + 20 + k * 22)], 3)
    c.part(limb([(770, 640), (772, 300), (765, 30)], [20, 20, 20]), (130, 134, 140, 255), shade=.3, lw=5)  # drain pipe
    c.part([(0, 0), (800, 0), (800, 34), (0, 30)], mix(col, (60, 40, 40), .3), smooth=0, shade=0, lw=7)  # cornice
    return c.img


def bloc_tex():
    """ONE floor of a communist block (6 m x 3 m). The whole 10-storey bloc is this, tiled."""
    r = random.Random(3)
    c = canvas((600, 300), (178, 176, 168))
    d = ImageDraw.Draw(c.img)
    d.rectangle([0, 0, 600, 6], fill=(120, 118, 114)); d.rectangle([0, 0, 6, 300], fill=(120, 118, 114))  # panel seams (tile edges)
    d.rectangle([60, 210, 70, 300], fill=(150, 146, 140))
    window(c, 50, 60, 170, 140, r, 'curtain')
    # enclosed balcony, mismatched glazing, rusty bottom
    c.part([(300, 40), (580, 40), (580, 280), (300, 280)], (210, 206, 196, 255), smooth=0, shade=.2, lw=7)
    c.part([(300, 180), (580, 180), (580, 280), (300, 280)], (170, 110, 80, 255), smooth=0, shade=.2, lw=6)
    for k in range(4):
        c.part([(310 + k * 68, 52), (366 + k * 68, 52), (366 + k * 68, 168), (310 + k * 68, 168)], (80, 96, 120, 255) if k != 2 else (120, 140, 160, 255), smooth=0, shade=0, lw=4)
    c.part(ellipse(540, 120, 30, 34, .4), (240, 240, 236, 255), shade=.3, lw=5)  # satellite dish
    c.ink([(540, 120), (566, 104)], 4)
    for k in range(5):
        c.ink([(310 + k * 56, 190), (310 + k * 56, 270)], 3, col=(120, 70, 50, 255))
    return c.img


def kiosk_tex():
    r = random.Random(9)
    c = canvas((600, 380), (190, 186, 176))
    c.part([(20, 40), (580, 40), (580, 110), (20, 110)], (250, 250, 245, 255), smooth=0, shade=0, lw=7)
    c.d.text((70, 48), "NON-STOP", fill=(210, 40, 50, 255), font_size=54)
    c.part([(30, 140), (330, 140), (330, 380), (30, 380)], (148, 152, 158, 255), smooth=0, shade=.15, lw=7)
    for yy in range(155, 380, 20):
        c.ink([(30, yy), (330, yy)], 3, col=(110, 112, 120, 255))
    graffiti(c, 60, 300, 1.0, r)
    c.part([(380, 150), (560, 150), (560, 330), (380, 330)], (255, 214, 140, 255), smooth=0, shade=0, lw=7)  # lit shop window
    for k in range(5):
        c.part([(395 + k * 32, 300 - r.randint(30, 90)), (418 + k * 32, 300 - r.randint(30, 90)), (418 + k * 32, 300), (395 + k * 32, 300)],
               r.choice([(230, 60, 60, 255), (60, 140, 230, 255), (250, 200, 60, 255)]), smooth=0, shade=0, lw=3)
    return c.img


def ground_tex(kind):
    r = random.Random(kind)
    if kind == 'asphalt':
        im = Image.new("RGBA", (256, 256), (84, 82, 88, 255)); d = ImageDraw.Draw(im)
        for _ in range(500):
            x, y = r.randint(0, 255), r.randint(0, 255)
            d.point((x, y), fill=(110, 108, 112, 255) if r.random() < .5 else (64, 62, 68, 255))
        d.rectangle([40, 150, 120, 220], fill=(80, 78, 84, 255))  # faint patch (repeats every tile)
        c = Char((256, 256)); c.img = im; c.d = d
        c.ink([(150, 20), (170, 60), (160, 100), (190, 140)], 3); c.ink([(10, 80), (50, 96)], 3)
        return c.img
    im = Image.new("RGBA", (256, 256), (176, 170, 160, 255)); d = ImageDraw.Draw(im)
    for _ in range(300):
        d.point((r.randint(0, 255), r.randint(0, 255)), fill=(150, 146, 138, 255))
    c = Char((256, 256)); c.img = im; c.d = d
    c.ink([(0, 2), (256, 2)], 5); c.ink([(2, 0), (2, 256)], 5)         # slab seams on the tile edges
    c.ink([(60, 40), (90, 90), (80, 140)], 3)
    c.part(bumps(200, 220, 16, 10, n=4, seed=2), (90, 150, 70, 255), shade=0, lw=3)  # weed in a crack
    return c.img


def sprite_im(size, draw):
    c = Char(size); draw(c)
    return c.img.crop(c.img.getbbox())


def S_bag(col):
    def f(c):
        c.part(bumps(150, 190, 120, 100, n=5, seed=col[0], amt=.18), col + (255,), shade=.32, lw=10)
        c.part([(130, 100), (170, 100), (185, 60), (150, 75), (115, 60)], col + (255,), smooth=1, shade=0, lw=8)
        c.part(ellipse(110, 160, 24, 12, -.6), mix(col, (255, 255, 255), .45), shade=0, ink=False)
    return f


def S_dumpster(c):
    c.part(bumps(230, 120, 190, 70, n=6, seed=4, amt=.3), (46, 46, 52, 255), shade=.3, lw=10)          # overflowing bags
    c.part(bumps(120, 100, 50, 40, n=4, seed=5), (60, 110, 190, 255), shade=.3, lw=8)
    c.part([(300, 40), (380, 40), (380, 120), (300, 120)], (196, 150, 96, 255), smooth=0, shade=.3, lw=8)  # box sticking out
    c.part([(40, 150), (420, 150), (400, 420), (60, 420)], (40, 120, 80, 255), smooth=0, shade=.28, lw=11)
    c.part([(30, 150), (430, 150), (440, 122), (20, 122)], (30, 96, 64, 255), smooth=0, shade=0, lw=9)
    for x in (90, 370):
        c.part(ellipse(x, 430, 26, 26), (30, 30, 34, 255), shade=0, lw=6)
    c.ink([(120, 240), (340, 240)], 5); c.ink([(120, 300), (330, 300)], 5)


def S_tire(c):
    c.part(ellipse(150, 150, 120, 120, n=48), (40, 40, 44, 255), shade=.25, lw=10)
    c.part(ellipse(150, 150, 55, 55, n=36), (110, 110, 110, 255), shade=0, lw=8)


def S_box(c):
    c.part([(30, 120), (250, 100), (270, 300), (40, 310)], (196, 150, 96, 255), smooth=0, shade=.3, lw=9)
    c.part([(30, 120), (90, 40), (230, 30), (250, 100)], (176, 130, 80, 255), smooth=0, shade=0, lw=8)
    c.ink([(140, 110), (150, 300)], 6, col=(220, 200, 150, 255))


def S_litter(c):
    for k in range(5):  # cans + bottles
        x = 40 + k * 60
        if k % 2:
            c.part([(x, 220), (x + 26, 220), (x + 26, 140), (x + 20, 120), (x + 6, 120), (x, 140)], (140, 210, 190, 255), smooth=0, shade=.2, lw=5)
        else:
            c.part(ellipse(x + 15, 205, 22, 14, .3), random.Random(k).choice([(220, 40, 50, 255), (220, 220, 230, 255), (60, 90, 200, 255)]), shade=.3, lw=5)
    c.part([(20, 230), (320, 230), (300, 246), (30, 246)], (240, 236, 220, 255), smooth=1, shade=0, lw=4)


def S_cart(c):
    c.part([(40, 60), (300, 60), (270, 220), (70, 220)], (0, 0, 0, 0), smooth=0, shade=0, lw=8)
    for x in range(60, 300, 30):
        c.ink([(x, 60), (x + (150 - x) * .12, 220)], 4)
    for y in (100, 140, 180):
        c.ink([(48, y), (292, y)], 4)
    c.ink([(300, 60), (340, 20), (380, 20)], 7)
    c.ink([(70, 220), (80, 280), (260, 280), (270, 220)], 6)
    for x in (100, 250):
        c.part(ellipse(x, 296, 16, 16), (40, 40, 44, 255), shade=0, lw=5)
    c.part(bumps(170, 50, 90, 40, n=4, seed=7), (46, 46, 52, 255), shade=.3, lw=8)   # a bag dumped in it


def S_mattress(c):
    c.part([(40, 40), (240, 20), (260, 600), (60, 620)], (226, 220, 196, 255), smooth=1, shade=.25, lw=10)
    for k in range(4):
        c.part(bumps(120 + (k % 2) * 60, 140 + k * 120, 40, 30, n=4, seed=k, amt=.3), (196, 170, 110, 255), shade=0, ink=False)  # stains
    for y in range(80, 600, 70):
        c.dot(150, y, 5, (160, 150, 130, 255))


def S_dog(c):
    c.part(bumps(200, 150, 150, 60, n=4, seed=8, amt=.12), (190, 140, 90, 255), shade=.3, lw=9)
    c.part(ellipse(70, 150, 58, 48), (190, 140, 90, 255), shade=.3, lw=9)
    c.part([(40, 110), (52, 60), (78, 104)], (150, 100, 60, 255), smooth=0, shade=0, lw=6)
    c.ink([(50, 150), (70, 156)], 5); c.dot(30, 172, 7, INK)       # sleeping eye + nose
    c.ink([(345, 160), (380, 140), (390, 165)], 8)
    c.d.text((120, 40), "z z", fill=(255, 255, 255, 255), font_size=40)


def S_pigeons(c):
    for k, x in enumerate((60, 180, 290)):
        c.part(ellipse(x, 110, 44, 28, .1 * k), (130, 130, 150, 255), shade=.3, lw=6)
        c.part(ellipse(x - 40, 84 + k * 6, 18, 18), (110, 110, 140, 255), shade=0, lw=5)
        c.part([(x - 58, 84 + k * 6), (x - 74, 90 + k * 6), (x - 58, 94 + k * 6)], (230, 170, 60, 255), smooth=0, shade=0, lw=3)
        c.ink([(x, 136), (x - 4, 156)], 4); c.ink([(x + 12, 136), (x + 14, 156)], 4)


def S_lamp(c):
    c.part(limb([(150, 1200), (150, 300), (175, 120), (280, 90)], [30, 24, 20, 16]), (90, 96, 104, 255), shade=.3, lw=8)
    c.part([(250, 80), (330, 80), (320, 110), (260, 110)], (70, 74, 80, 255), smooth=0, shade=0, lw=6)
    c.part(ellipse(290, 116, 22, 10), (255, 236, 170, 255), shade=0, lw=4)
    c.part([(110, 600), (190, 600), (190, 700), (110, 700)], (250, 240, 210, 255), smooth=0, shade=0, lw=5)   # stapled flyer
    c.ink([(125, 630), (175, 630)], 3); c.ink([(125, 660), (170, 660)], 3)


def S_pole(c):
    c.part(limb([(100, 1600), (100, 60)], [44, 36]), (150, 120, 90, 255), shade=.3, lw=8)
    c.part([(10, 120), (190, 110), (190, 130), (10, 140)], (120, 96, 70, 255), smooth=0, shade=0, lw=6)
    for x in (24, 176):
        c.part(ellipse(x, 104, 10, 12), (230, 230, 220, 255), shade=0, lw=3)
    c.part([(70, 500), (130, 500), (130, 580), (70, 580)], (200, 200, 190, 255), smooth=0, shade=.2, lw=5)   # meter box


def S_weeds(c):
    for k in range(7):
        x = 30 + k * 24
        c.ink([(x, 120), (x + random.Random(k).randint(-30, 30), random.Random(k).randint(10, 60))], 6, col=(70, 140, 60, 255))


def S_antenna(c):
    c.ink([(100, 300), (100, 20)], 8)
    for y in (60, 110, 160):
        c.ink([(30, y), (170, y + 10)], 6)


def S_cone(c):
    c.part([(40, 300), (260, 300), (250, 270), (50, 270)], (60, 60, 64, 255), smooth=0, shade=0, lw=7)
    c.part([(70, 270), (230, 270), (165, 30), (135, 30)], (250, 120, 40, 255), smooth=0, shade=.28, lw=8)
    for y0, y1 in ((110, 140), (190, 220)):
        c.part([(150 - (y0 - 20) * .27, y0), (150 + (y0 - 20) * .27, y0), (150 + (y1 - 20) * .27, y1), (150 - (y1 - 20) * .27, y1)], (250, 250, 245, 255), smooth=0, shade=0, lw=4)


def S_sign(c):
    c.part(limb([(160, 900), (160, 120)], [16, 16]), (150, 156, 164, 255), shade=.3, lw=6)
    c.part([(20, 40), (300, 40), (300, 120), (20, 120)], (40, 80, 170, 255), smooth=0, shade=0, lw=7)
    c.d.text((40, 56), "STR. PLOPILOR", fill=(250, 250, 250, 255), font_size=34)
    c.part([(110, 160), (210, 160), (210, 260), (110, 260)], (250, 250, 250, 255), smooth=0, shade=0, lw=6)
    c.part(ellipse(160, 210, 40, 40), (220, 40, 50, 255), shade=0, lw=4)
    c.ink([(132, 210), (188, 210)], 8, col=(250, 250, 250, 255))
    graffiti(c, 120, 190, .5, random.Random(4))


def S_shoes(c):
    c.ink([(80, 10), (110, 90)], 4); c.ink([(150, 10), (130, 100)], 4)
    c.part([(70, 90), (140, 80), (150, 120), (60, 130)], (240, 240, 236, 255), smooth=1, shade=.3, lw=6)
    c.part([(110, 100), (180, 96), (190, 136), (100, 142)], (220, 60, 60, 255), smooth=1, shade=.3, lw=6)


def S_cat(c):
    c.part(bumps(120, 160, 70, 80, n=4, seed=9, amt=.1), (36, 30, 40, 255), shade=0, lw=7)
    c.part(ellipse(120, 70, 50, 44), (36, 30, 40, 255), shade=0, lw=7)
    c.part([(78, 50), (84, 10), (108, 36)], (36, 30, 40, 255), smooth=0, shade=0, lw=5)
    c.part([(132, 36), (156, 10), (162, 50)], (36, 30, 40, 255), smooth=0, shade=0, lw=5)
    c.dot(102, 70, 7, (250, 220, 60, 255)); c.dot(140, 70, 7, (250, 220, 60, 255))
    c.ink([(180, 220), (230, 200), (240, 150)], 9)


def S_crow(c):
    c.part(ellipse(100, 80, 60, 36, -.2), (40, 36, 50, 255), shade=0, lw=6)
    c.part(ellipse(50, 50, 26, 24), (40, 36, 50, 255), shade=0, lw=5)
    c.part([(28, 46), (0, 56), (28, 60)], (90, 80, 70, 255), smooth=0, shade=0, lw=4)
    c.dot(46, 44, 4, (250, 250, 250, 255))
    c.ink([(90, 112), (88, 140)], 4); c.ink([(112, 110), (116, 140)], 4)


def S_plasticbag(c):
    c.part(bumps(120, 110, 90, 70, n=5, seed=11, amt=.25), (245, 245, 240, 255), shade=.25, lw=6)
    c.part([(70, 50), (90, 10), (100, 50)], (245, 245, 240, 255), smooth=0, shade=0, lw=5)
    c.part([(140, 50), (160, 8), (170, 52)], (245, 245, 240, 255), smooth=0, shade=0, lw=5)
    for k in range(3):
        c.ink([(230 + k * 10, 80 + k * 30), (270 + k * 10, 74 + k * 30)], 4)   # wind ticks


def S_tv(c):
    c.part([(20, 40), (300, 30), (310, 250), (30, 260)], (90, 80, 76, 255), smooth=0, shade=.3, lw=9)
    c.part([(50, 70), (230, 64), (236, 220), (56, 226)], (120, 150, 150, 255), smooth=1, shade=0, lw=7)
    c.ink([(90, 90), (140, 150), (120, 200)], 4, col=(240, 250, 250, 255)); c.ink([(140, 150), (200, 130)], 4, col=(240, 250, 250, 255))
    for y in (100, 150):
        c.part(ellipse(270, y, 14, 14), (200, 200, 190, 255), shade=0, lw=4)


def S_laundry(col):
    def f(c):
        c.part([(20, 20), (220, 20), (230, 60), (180, 60), (190, 300), (50, 300), (60, 60), (10, 60)], col + (255,), smooth=1, shade=.25, lw=7)
        c.dot(60, 18, 8, (200, 160, 100, 255)); c.dot(180, 18, 8, (200, 160, 100, 255))
    return f


def D_manhole(c):
    c.part(ellipse(120, 120, 110, 110, n=40), (70, 66, 72, 255), shade=0, lw=7)
    for k in range(5):
        c.ink([(40, 50 + k * 34), (200, 50 + k * 34)], 4)


def D_hopscotch(c):
    for k, (x, y) in enumerate(((100, 40), (100, 140), (40, 240), (160, 240), (100, 340), (40, 440), (160, 440))):
        c.ink([(x - 50, y), (x + 50, y), (x + 50, y + 90), (x - 50, y + 90)], 6, closed=True, col=(250, 240, 250, 255))
        c.d.text((x - 12, y + 22), str(k + 1), fill=(250, 200, 230, 255), font_size=40)


def D_butts(c):
    r = random.Random(8)
    for _ in range(14):
        x, y = r.randint(20, 280), r.randint(20, 130)
        c.part(ellipse(x, y, 12, 4, r.random() * 3), (240, 220, 180, 255), shade=0, lw=2)
    for _ in range(6):
        c.part(ellipse(r.randint(20, 280), r.randint(20, 130), 9, 9), (190, 40, 40, 255), shade=0, lw=3)  # bottle caps


def decal(size, draw):
    c = Char(size); draw(c)
    return c.img


def D_puddle(c):
    c.part(bumps(200, 100, 170, 70, n=5, seed=1, amt=.2), (120, 140, 170, 255), shade=0, lw=5)
    c.part(ellipse(160, 80, 60, 14, .1), (200, 214, 236, 255), shade=0, ink=False)


def D_pothole(c):
    c.part(bumps(130, 90, 110, 60, n=6, seed=2, amt=.3), (44, 40, 46, 255), shade=0, lw=7)
    for a in range(5):
        c.part(ellipse(130 + 125 * math.cos(a * 1.3), 90 + 70 * math.sin(a * 1.3), 12, 8, a), (110, 106, 110, 255), shade=0, lw=3)


def D_paper(c):
    r = random.Random(5)
    for k in range(6):
        x, y = r.randint(40, 340), r.randint(40, 180)
        c.part([(x, y), (x + 60, y + 6), (x + 54, y + 44), (x - 4, y + 38)], r.choice([(240, 236, 220, 255), (250, 220, 90, 255), (230, 80, 80, 255), (120, 180, 240, 255)]),
               smooth=0, shade=0, lw=4)
    for k in range(10):
        x, y = r.randint(20, 360), r.randint(20, 200)
        c.part(ellipse(x, y, 12, 6, r.random() * 3), (170, 110, 50, 255), shade=0, lw=3)  # dead leaves


def D_oil(c):
    c.part(bumps(150, 70, 130, 50, n=5, seed=3, amt=.3), (54, 50, 60, 255), shade=0, ink=False)
    c.part(ellipse(130, 60, 40, 10), (120, 90, 160, 255), shade=0, ink=False)


def D_dash(c):
    c.part([(10, 10), (60, 10), (60, 290), (10, 290)], (230, 226, 210, 255), smooth=0, shade=0, ink=False)


TIM = {'asphalt': ground_tex('asphalt'), 'sidewalk': ground_tex('sidewalk'), 'bloc': bloc_tex(), 'kiosk': kiosk_tex(),
       'curb': Image.new("RGBA", (16, 16), (196, 192, 184, 255)), 'sidewall': Image.new("RGBA", (16, 16), (160, 150, 140, 255))}
for k, col in enumerate([(206, 184, 120), (196, 146, 132), (146, 156, 132), (126, 146, 166), (210, 170, 110)]):
    TIM[f'house{k}'] = house_tex(k, col)
SPRITES = {'bag': (S_bag((44, 44, 50)), (300, 300), .75), 'bagblue': (S_bag((60, 110, 190)), (300, 300), .6), 'dumpster': (S_dumpster, (460, 470), 1.45),
           'tire': (S_tire, (300, 300), .62), 'box': (S_box, (300, 330), .55), 'litter': (S_litter, (360, 260), .28), 'cart': (S_cart, (400, 330), 1.0),
           'mattress': (S_mattress, (300, 640), 1.9), 'dog': (S_dog, (420, 230), .55), 'pigeons': (S_pigeons, (350, 170), .32),
           'lamp': (S_lamp, (360, 1230), 6.2), 'pole': (S_pole, (200, 1620), 8.2), 'weeds': (S_weeds, (220, 130), .4), 'antenna': (S_antenna, (200, 320), 2.0),
           'cone': (S_cone, (300, 320), .7), 'sign': (S_sign, (330, 920), 2.9), 'shoes': (S_shoes, (220, 160), .5), 'cat': (S_cat, (260, 250), .45),
           'crow': (S_crow, (180, 160), .35), 'plasticbag': (S_plasticbag, (300, 200), .45), 'tv': (S_tv, (340, 280), .55),
           'laundry0': (S_laundry((230, 90, 110)), (250, 320), .9), 'laundry1': (S_laundry((90, 160, 230)), (250, 320), .8), 'laundry2': (S_laundry((250, 220, 90)), (250, 320), .85)}
for k, (fn, sz, hm) in SPRITES.items():
    TIM[k] = sprite_im(sz, fn)
DECALS = {'puddle': (D_puddle, (400, 200)), 'pothole': (D_pothole, (270, 190)), 'paper': (D_paper, (400, 240)), 'oil': (D_oil, (300, 150)), 'dash': (D_dash, (70, 300)), 'manhole': (D_manhole, (240, 240)), 'hopscotch': (D_hopscotch, (220, 540)), 'butts': (D_butts, (300, 150))}
for k, (fn, sz) in DECALS.items():
    TIM[k] = decal(sz, fn)
TEXL = list(TIM)
TID = {k: i for i, k in enumerate(TEXL)}
TEXM = [mips(TIM[k]) for k in TEXL]


# ================= world geometry =================
TRIS = []
GROUND = 1      # gid family < 10 never gets ink between its members


def lam(n):
    return .52 + .6 * max(0., float(np.dot(n, SUN)))


def quad(a, b, c, d, uvs, tex, gid, alpha=False, col=None, n=(0, 1, 0)):
    cl = np.ones(3) * lam(np.array(n, float)) if col is None else np.array(col)
    TRIS.append((np.array([a, b, c]), np.array(uvs[:3]), np.array([cl] * 3), TID[tex], gid, alpha))
    TRIS.append((np.array([a, c, d]), np.array([uvs[0], uvs[2], uvs[3]]), np.array([cl] * 3), TID[tex], gid, alpha))


ROAD, SIDE, ZA, ZB, STEP = 3.6, 6.2, -14., 130., 2.
for z in np.arange(ZA, ZB, STEP):      # strips so each triangle gets a sensible mip level
    z1 = z + STEP
    quad((-ROAD, 0, z), (-ROAD, 0, z1), (ROAD, 0, z1), (ROAD, 0, z), [(-ROAD / 3, z / 3), (-ROAD / 3, z1 / 3), (ROAD / 3, z1 / 3), (ROAD / 3, z / 3)], 'asphalt', GROUND)
    for s in (-1, 1):
        xa, xb = s * ROAD, s * SIDE
        quad((xa, .16, z), (xa, .16, z1), (xb, .16, z1), (xb, .16, z), [(xa / 1.6, z / 1.6), (xa / 1.6, z1 / 1.6), (xb / 1.6, z1 / 1.6), (xb / 1.6, z / 1.6)], 'sidewalk', GROUND + 1)
        quad((xa, 0, z), (xa, .16, z), (xa, .16, z1), (xa, 0, z1), [(0, 1), (0, 0), (1, 0), (1, 1)], 'curb', GROUND + 2, n=(-s, 0, 0))


def facade(s, z0, z1, hgt, tex, gid, umod=None, vmod=None, y0=0.):
    X = s * SIDE
    u1 = (z1 - z0) / umod if umod else 1
    v1 = (hgt - y0) / vmod if vmod else 1
    a, b, c, d = (X, y0, z0), (X, hgt, z0), (X, hgt, z1), (X, y0, z1)
    uv = [(0, v1), (0, 0), (u1, 0), (u1, v1)] if s < 0 else [(u1, v1), (u1, 0), (0, 0), (0, v1)]
    quad(a, b, c, d, uv, tex, gid, n=(-s, 0, 0))


# left: row of tired houses (5 textures reused, with side walls where heights step)
z, k, gid, prev_h = -16., 0, 20, 0
ROOF = []
while z < 120:
    w_ = rng.choice([8, 8, 9, 10]); hgt = rng.choice([6.4, 6.4, 7, 9.5])
    tex = f'house{rng.randint(0, 4)}'
    facade(-1, z, z + w_, hgt, tex, gid, vmod=6.4 if hgt > 7 else None)
    if hgt != prev_h:  # exposed side wall at the step
        hh = max(hgt, prev_h)
        quad((-SIDE, 0, z), (-SIDE, hh, z), (-SIDE - 6, hh, z), (-SIDE - 6, 0, z), [(0, hh / 3), (0, 0), (2, 0), (2, hh / 3)], 'sidewall', gid + 1, n=(0, 0, -1))
    ROOF.append((-SIDE - .8, hgt, z + w_ * rng.uniform(.3, .7)))
    prev_h, z, gid = hgt, z + w_, gid + 2

# right: a 10-storey bloc = one floor texture tiled, kiosk at street level, then more houses
facade(1, -16, 40, 3.6, 'kiosk', 70, umod=6)
facade(1, -16, 40, 30, 'bloc', 71, umod=6, vmod=3, y0=3.6)
quad((SIDE, 0, -16), (SIDE, 30, -16), (SIDE + 12, 30, -16), (SIDE + 12, 0, -16), [(0, 10), (0, 0), (2, 0), (2, 10)], 'bloc', 72, n=(0, 0, -1))
z, gid = 40., 80
while z < 120:
    w_ = rng.choice([8, 9, 10]); hgt = rng.choice([6.4, 7, 9.5])
    facade(1, z, z + w_, hgt, f'house{rng.randint(0, 4)}', gid, vmod=6.4 if hgt > 7 else None)
    ROOF.append((SIDE + .8, hgt, z + w_ * .5))
    z, gid = z + w_, gid + 1
quad((SIDE, 3.6, 40), (SIDE, 30, 40), (SIDE + 12, 30, 40), (SIDE + 12, 3.6, 40), [(0, 9), (0, 0), (4, 0), (4, 9)], 'bloc', 73, n=(0, 0, 1))
quad((-ROAD - 4, 0, ZB), (-ROAD - 4, 14, ZB), (ROAD + 4, 14, ZB), (ROAD + 4, 0, ZB), [(0, 2), (0, 0), (2, 0), (2, 2)], 'bloc', 74, n=(0, 0, -1))  # street end

# decals on the ground (flat, alpha): litter, potholes, puddles, faded lane dashes
for z in np.arange(-10, 120, 6):
    quad((-.12, .01, z), (-.12, .01, z + 3), (.12, .01, z + 3), (.12, .01, z), [(0, 1), (0, 0), (1, 0), (1, 1)], 'dash', GROUND + 3, True)


def ground_decal(tex, x, z, w_, d_, y=.012, rot=0):
    cs, sn = math.cos(rot), math.sin(rot)
    P = [(x + px * cs - pz * sn, y, z + px * sn + pz * cs) for px, pz in ((-w_ / 2, -d_ / 2), (-w_ / 2, d_ / 2), (w_ / 2, d_ / 2), (w_ / 2, -d_ / 2))]
    quad(*P, [(0, 1), (0, 0), (1, 0), (1, 1)], tex, GROUND + 3, True)


for _ in range(26):
    kind = rng.choice(['paper', 'paper', 'oil', 'puddle', 'pothole'])
    side = rng.random() < .3
    x = rng.uniform(-ROAD + 1, ROAD - 1) if not side else rng.choice([-1, 1]) * rng.uniform(ROAD + .6, SIDE - .6)
    ground_decal(kind, x, rng.uniform(-6, 70), 2.2 if kind != 'pothole' else 1.4, 1.1, y=.17 if side else .012, rot=rng.uniform(-.4, .4))
ground_decal('manhole', 1.2, 7.5, 1.0, 1.0); ground_decal('hopscotch', -4.9, 8.5, .9, 2.2, y=.17); ground_decal('butts', -.9, 1.8, 1.0, .5)
ground_decal('butts', 4.6, 2.6, 1.2, .6, y=.17); ground_decal('puddle', -1.6, 1.5, 3, 1.5); ground_decal('pothole', 1.8, 4.5, 1.6, 1.1); ground_decal('paper', .6, -2.5, 2.4, 1.3)

SP = np.array([t[0] for t in TRIS]); SUV = np.array([t[1] for t in TRIS]); SCOL = np.array([t[2] for t in TRIS])
STEX = np.array([t[3] for t in TRIS]); SGID = np.array([t[4] for t in TRIS]); SALPHA = np.array([t[5] for t in TRIS])

# billboard props: (anchor, sprite, height m)
BILL = []


def prop(kind, x, z, y=None, s=1.0):
    BILL.append((np.array([x, (.16 if abs(x) > ROAD else 0) if y is None else y, z]), kind, SPRITES[kind][2] * s))


for z in np.arange(-6, 120, 17):
    prop('pole', -ROAD - .45, z)
for z in (2, 26, 52, 80):
    prop('lamp', ROAD + .4, z)
prop('dumpster', -5.2, 3.2); prop('bag', -4.3, 2.4); prop('bagblue', -4.6, 4.6); prop('bag', -5.6, 5.2, s=.9); prop('box', -4.1, 3.9)
prop('mattress', -5.9, 10.5); prop('tire', -5.0, 12.5); prop('tire', -5.3, 13.1, s=.9); prop('dog', -4.8, 7.4)
prop('cart', 4.9, 7.2); prop('pigeons', 2.2, 1.0); prop('litter', -2.2, 3.6); prop('litter', 1.0, 8.0); prop('litter', 4.4, 3.4)
prop('dumpster', 5.0, 15.5); prop('bag', 4.2, 14.4); prop('bagblue', 4.3, 16.8); prop('box', 5.6, 17.2)
for _ in range(14):
    s = rng.choice([-1, 1])
    prop(rng.choice(['bag', 'bagblue', 'box', 'tire', 'litter', 'weeds']), s * rng.uniform(ROAD + .5, SIDE - .5), rng.uniform(18, 110))
for z in np.arange(-10, 110, 3.4):
    prop('weeds', rng.choice([-1, 1]) * (SIDE - .25), z + rng.uniform(-1, 1))
for x, hgt, z in ROOF:
    if rng.random() < .6:
        prop('antenna', x, z, y=hgt)
for z in (-8, 10, 28):
    prop('antenna', SIDE + 3, z, y=30, s=1.4)
# small life details
prop('cone', 2.6, 6.6); prop('cone', 3.0, 7.4, s=.9); prop('sign', -ROAD - .5, 9.2); prop('tv', -5.5, 6.0); prop('cat', -5.2, 3.0, y=1.62)
prop('crow', -ROAD - .45, 11, y=8.15); prop('crow', -ROAD - .45, 28, y=8.15, s=.9); prop('plasticbag', -2.6, 14, y=4.2)
prop('shoes', -ROAD - .45, 2.5, y=7.0 - .5)
LAUNDRY = (np.array([-SIDE, 5.6, 12.]), np.array([SIDE, 6.6, 14.]))
for k, tt in enumerate(np.linspace(.15, .85, 6)):
    p_ = LAUNDRY[0] + (LAUNDRY[1] - LAUNDRY[0]) * tt
    yy_ = p_[1] - 1.2 * math.sin(math.pi * tt)
    kind = f'laundry{k % 3}'
    prop(kind, p_[0], p_[2], y=yy_ - SPRITES[kind][2])

# cables: pole tops + across to the bloc (drawn after raster, as wobbly ink)
POLE_TOPS = [np.array([-ROAD - .45, 7.9, z]) for z in np.arange(-6, 120, 17)]
CABLES = [(a, b) for a, b in zip(POLE_TOPS, POLE_TOPS[1:])] + [(a, np.array([SIDE, 9.5, a[2] + 3])) for a in POLE_TOPS[:3]]
CABLES.append(LAUNDRY)

# ================= sky: front-facing panorama only (dusk smog, distant blocs) =================
PW, PH = 3600, 1100
EL0, EL1 = math.radians(-8), math.radians(75)
el = np.linspace(EL1, EL0, PH)[:, None, None]
t = np.clip(el / math.radians(45), 0, 1)
pan = np.array([255, 200, 150]) * (1 - t) + np.array([110, 120, 170]) * t
pan = np.broadcast_to(pan, (PH, PW, 3)).astype(np.uint8)
sky = Image.fromarray(pan).convert("RGBA")
c = Char((PW, PH))
hy = int((EL1 - 0) / (EL1 - EL0) * PH)
x = 0
while x < PW:  # distant blocs on the horizon (only seen through the street gap)
    w_, h_ = rng.randint(90, 200), rng.randint(60, 190)
    c.part([(x, hy + 20), (x, hy - h_), (x + w_, hy - h_), (x + w_, hy + 20)], (150, 130, 150, 255), smooth=0, shade=0, lw=5)
    for yy in range(hy - h_ + 15, hy, 22):
        for xx in range(x + 10, x + w_ - 10, 22):
            if rng.random() < .25:
                c.d.rectangle([xx, yy, xx + 8, yy + 10], fill=(255, 210, 130, 255))
    x += w_ + rng.randint(5, 40)
for x, y, s in ((300, 620, .8), (1000, 480, .7), (1700, 640, .9), (2300, 520, .6), (2900, 600, .8)):
    c.part(bumps(x, y, 170 * s, 50 * s, n=6, seed=x, amt=.45), (250, 226, 214, 255), shade=.25, lw=8)
for x, y in ((1750, 300), (1810, 330), (1700, 350)):
    c.ink([(x - 20, y - 6), (x, y + 4), (x + 20, y - 8)], 5)
sky.alpha_composite(c.img)
SKY = np.asarray(sky.convert("RGB"), np.float32) / 255


# ================= the three 2D actors =================
def cast_sprite(name, flip):
    c = Char((900, 1500), cx=450, gy=1420, s=.6, flip=flip, seed=len(name))
    person(c, CAST[name], random.Random(len(name)))
    c.img = rim(c.img, 8, -8, (255, 226, 180, 235), 1.2)
    bb = c.img.getbbox()
    return c.img.crop(bb), (450 - bb[0], 1420 - bb[1])


CAST_POS = [('Toma (protagonist)', .2, 0., 1), ('Nana Ilinca', -3.95, 3.9, 1), ('Vera', 4.4, 5.6, -1)]
CSPR = {n: cast_sprite(n, f) for n, _, _, f in CAST_POS}
CHAR_BOOST = 1.3   # stylised: actors read bigger than the set
gy_of = lambda x: .16 if abs(x) > ROAD else 0.


# ================= rasteriser (same as n64_world + mipmaps + per-tri alpha) =================
def camera(pos, tgt):
    f = tgt - pos; f /= np.linalg.norm(f)
    r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r)
    return pos, r, np.cross(f, r), f


def to_view(P, cam):
    pos, r, u, f = cam
    d = P - pos
    return np.stack([d @ r, d @ u, d @ f], -1)


def clip_near(V, A):
    poly = []
    for i in range(3):
        a, b = i, (i + 1) % 3
        ina, inb = V[a, 2] >= NEAR, V[b, 2] >= NEAR
        if ina:
            poly.append((V[a], A[a]))
        if ina != inb:
            t = (NEAR - V[a, 2]) / (V[b, 2] - V[a, 2])
            poly.append((V[a] + (V[b] - V[a]) * t, A[a] + (A[b] - A[a]) * t))
    return [(np.array([poly[0][0], poly[k][0], poly[k + 1][0]]), np.array([poly[0][1], poly[k][1], poly[k + 1][1]])) for k in range(1, len(poly) - 1)]


def sample(tex, u, v, wrap):
    th, tw = tex.shape[:2]
    x = u * tw - .5; y = v * th - .5
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    if wrap:
        X0, X1, Y0, Y1 = x0 % tw, (x0 + 1) % tw, y0 % th, (y0 + 1) % th
    else:
        X0, X1, Y0, Y1 = np.clip(x0, 0, tw - 1), np.clip(x0 + 1, 0, tw - 1), np.clip(y0, 0, th - 1), np.clip(y0 + 1, 0, th - 1)
    return tex[Y0, X0] * (1 - fx) * (1 - fy) + tex[Y0, X1] * fx * (1 - fy) + tex[Y1, X0] * (1 - fx) * fy + tex[Y1, X1] * fx * fy


def raster(V, A, tex, gid, alpha, zb, cb, ib):
    iz = 1 / V[:, 2]
    sx = RW / 2 + FPX * V[:, 0] * iz
    sy = RH / 2 - FPX * V[:, 1] * iz
    x0, x1 = max(int(sx.min()), 0), min(int(sx.max()) + 1, RW)
    y0, y1 = max(int(sy.min()), 0), min(int(sy.max()) + 1, RH)
    if x0 >= x1 or y0 >= y1:
        return
    area = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0])
    if abs(area) < 1e-9:
        return
    lv = TEXM[tex]
    th, tw = lv[0].shape[:2]
    uva = abs((A[1, 0] - A[0, 0]) * (A[2, 1] - A[0, 1]) - (A[2, 0] - A[0, 0]) * (A[1, 1] - A[0, 1])) * tw * th
    lod = int(np.clip(round(.5 * math.log2(max(uva, 1e-9) / abs(area))), 0, len(lv) - 1))  # mip pick per triangle
    py, px = np.mgrid[y0:y1, x0:x1]
    px = px + .5; py = py + .5
    w0 = ((sx[1] - px) * (sy[2] - py) - (sx[2] - px) * (sy[1] - py)) / area
    w1 = ((sx[2] - px) * (sy[0] - py) - (sx[0] - px) * (sy[2] - py)) / area
    w2 = 1 - w0 - w1
    m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
    if not m.any():
        return
    w0, w1, w2 = w0[m], w1[m], w2[m]
    zi = w0 * iz[0] + w1 * iz[1] + w2 * iz[2]
    z = 1 / zi
    yy, xx = py[m].astype(int), px[m].astype(int)
    ok = z < zb[yy, xx]
    if not ok.any():
        return
    w0, w1, w2, z, zi, yy, xx = w0[ok], w1[ok], w2[ok], z[ok], zi[ok], yy[ok], xx[ok]
    att = (np.outer(w0, A[0] * iz[0]) + np.outer(w1, A[1] * iz[1]) + np.outer(w2, A[2] * iz[2])) / zi[:, None]
    t = sample(lv[lod], att[:, 0], att[:, 1], not alpha)
    if alpha:
        keep = t[:, 3] > .5
        t, att, z, yy, xx = t[keep], att[keep], z[keep], yy[keep], xx[keep]
    zb[yy, xx] = z
    cb[yy, xx] = t[:, :3] * att[:, 2:5]
    ib[yy, xx] = gid


def render(cam):
    zb = np.full((RH, RW), np.inf, np.float32)
    cb = np.zeros((RH, RW, 3), np.float32)
    ib = np.zeros((RH, RW), np.int32)
    Vall = to_view(SP.reshape(-1, 3), cam).reshape(-1, 3, 3)
    sxa = Vall[:, :, 0] / np.maximum(Vall[:, :, 2], NEAR); lim = RW / 2 / FPX * 1.05
    keep = (Vall[:, :, 2].max(1) > NEAR) & ~((sxa > lim).all(1) | (sxa < -lim).all(1))
    order = np.nonzero(keep)[0]
    order = order[np.argsort(Vall[order, :, 2].min(1))]          # front-to-back: early z rejects hidden pixels
    for i in order:
        V = Vall[i]
        A = np.hstack([SUV[i], SCOL[i]])
        for v_, a_ in (clip_near(V, A) if (V[:, 2] < NEAR).any() else [(V, A)]):
            raster(v_, a_, STEX[i], SGID[i], SALPHA[i], zb, cb, ib)
    pos, r, u, f = cam
    rr = np.array([r[0], 0, r[2]]); rr /= np.linalg.norm(rr)
    for k, (P, kind, s) in enumerate(BILL):     # camera-facing props
        tx = TEXM[TID[kind]][0]
        wdt = s * tx.shape[1] / tx.shape[0]
        a, b = P - rr * wdt / 2, P + rr * wdt / 2
        up = np.array([0, s, 0])
        Q = to_view(np.array([a, a + up, b + up, b]), cam)
        if Q[:, 2].min() < NEAR:
            continue
        c1 = [lam(-f)] * 3
        raster(Q[[0, 1, 2]], np.array([[0, 1, *c1], [0, 0, *c1], [1, 0, *c1]]), TID[kind], 1000 + k, True, zb, cb, ib)
        raster(Q[[0, 2, 3]], np.array([[0, 1, *c1], [1, 0, *c1], [1, 1, *c1]]), TID[kind], 1000 + k, True, zb, cb, ib)
    sky = ~np.isfinite(zb)
    yaw = math.atan2(f[0], f[2]); pitch = math.asin(f[1])
    ys, xs = np.nonzero(sky)
    az = yaw + np.arctan((xs + .5 - RW / 2) / FPX)
    elv = pitch + np.arctan((RH / 2 - ys - .5) / FPX)
    cb[ys, xs] = SKY[np.clip(((EL1 - elv) / (EL1 - EL0) * PH).astype(int), 0, PH - 1), ((az / (2 * math.pi)) % 1 * PW).astype(int) % PW]
    fz = np.clip((np.where(sky, 0, zb) - FOG0) / (FOG1 - FOG0), 0, 1)[..., None] * FOGMAX
    cb = cb * (1 - fz) + FOG * fz
    zf = np.where(sky, 1e4, zb)
    e = np.zeros((RH, RW), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a_, b_ = ib[:RH - dy, :RW - dx], ib[dy:, dx:]
        za, zb2 = zf[:RH - dy, :RW - dx], zf[dy:, dx:]
        brk = ((a_ != b_) & ~((a_ < 10) & (b_ < 10)) & (a_ < 1000) & (b_ < 1000)) | (np.maximum(za, zb2) / np.minimum(za, zb2) > 1.3)
        e[:RH - dy, :RW - dx] |= brk
    e[1:, :] |= e[:-1, :]
    ink = (e * (1 - fz[..., 0]))[..., None]
    cb = cb * (1 - ink * .85) + np.array(DARK) / 255 * ink * .85
    return cb, zb


def proj_full(v):
    return (W / RW) * (RW / 2 + FPX * v[0] / v[2]), (H / RH) * (RH / 2 - FPX * v[1] / v[2])


def frame(campos, tgt):
    cam = camera(np.array(campos, float), np.array(tgt, float))
    cb, zb = render(cam)
    img = Image.fromarray((np.clip(cb, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).convert("RGBA")
    zfull = np.asarray(Image.fromarray(zb).resize((W, H), Image.NEAREST))
    ov = Char((W, H))
    for a, b in CABLES:  # sagging wires, ink only
        pts = []
        for t in np.linspace(0, 1, 24):
            p = a + (b - a) * t - np.array([0, (1.2 if a[1] < 6 else .9) * math.sin(math.pi * t), 0])
            v = to_view(p[None], cam)[0]
            if v[2] > NEAR:
                pts.append(proj_full(v))
        if len(pts) > 1:
            ov.ink(pts, 4)
    sh = ImageDraw.Draw(ov.img)
    order = sorted(CAST_POS, key=lambda p: -to_view(np.array([[p[1], 0, p[2]]]), cam)[0, 2])
    for name, x, z, _ in order:  # blob shadows
        ring = to_view(np.array([[x + .65 * math.cos(a), gy_of(x) + .02, z + .5 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 20)]), cam)
        if ring[:, 2].min() > NEAR:
            sh.polygon([proj_full(v) for v in ring], fill=(30, 20, 30, 120))
    img = Image.alpha_composite(img, ov.img)
    for name, x, z, _ in order:
        v = to_view(np.array([[x, gy_of(x), z]]), cam)[0]
        if v[2] < NEAR:
            continue
        spr, (fx, fy) = CSPR[name]
        k = ((W / RW) * FPX / 714 / v[2]) / .6 * CHAR_BOOST
        sp = spr.resize((max(1, int(spr.width * k)), max(1, int(spr.height * k))), Image.LANCZOS)
        X, Y = proj_full(v)
        X, Y = int(X - fx * k), int(Y - fy * k)
        a = np.array(sp)
        x0, y0 = max(X, 0), max(Y, 0); x1, y1 = min(X + sp.width, W), min(Y + sp.height, H)
        if x1 <= x0 or y1 <= y0:
            continue
        a = a[y0 - Y:y1 - Y, x0 - X:x1 - X].copy()
        a[..., 3] = np.where(zfull[y0:y1, x0:x1] < v[2] - .4, 0, a[..., 3])
        img.alpha_composite(Image.fromarray(a), (x0, y0))
    return img.convert("RGB")


YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1 - .35 * (((XX - W / 2) / (W * .8)) ** 2 + ((YY - H * .55) / (H * .7)) ** 2), .55, 1)[..., None]
GRAIN = [np.random.default_rng(i).normal(0, 3, (H, W, 1)).astype(np.float32) for i in range(3)]


def grade(im, i=0):
    return Image.fromarray(np.clip(np.asarray(im, np.float32) * VIG + GRAIN[i % 3], 0, 255).astype(np.uint8))


def shot(p):
    """Slow dolly up the street behind Toma, slight drift."""
    return np.array([-.7 + 1.0 * p, 1.6, -4.4 + 1.3 * p]), np.array([-.2 + .4 * p, 2.3, 40])


if __name__ == "__main__":
    print(f"triangles: {len(TRIS)}  billboards: {len(BILL)}  textures: {len(TEXL)}")
    t0 = time.time()
    still = grade(frame(*shot(.5)))
    per = time.time() - t0
    assert still.size == (W, H)
    still.save(os.path.join(OUT, "street_world.png"))
    print(f"frame: {per:.2f}s")
    if "--video" in sys.argv:
        from multiprocessing import Pool
        N = 90
        print(f"rendering {N} frames on 4 cores, estimate ~{per * N / 4 * 1.3 + 3:.0f}s")

        def job(i):
            e = i / (N - 1)
            return grade(frame(*shot(e * e * (3 - 2 * e))), i).tobytes()
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                               os.path.join(OUT, "street_world_dolly.mp4")], stdin=subprocess.PIPE)
        t1 = time.time()
        with Pool(4) as pool:
            for b in pool.imap(job, range(N)):
                ff.stdin.write(b)
        ff.stdin.close(); ff.wait()
        print(f"video: {N} frames in {time.time() - t1:.1f}s")
