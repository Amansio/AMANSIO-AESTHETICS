"""'Stage-prop' cartoon world (Mario-64 trick): every prop is ONE cached sprite stamped many times,
every surface is ONE small tile repeated like wallpaper, the sky only exists in front of the camera.
Layers are baked once; a video frame is just crop + composite of cached layers (parallax pan).
usage: python3 stage_world.py OUTDIR [--video]"""
import math, random, sys, time, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scribble_lib import Char, rim, bumps, ellipse, limb, mix, INK
from cast import CAST, person

W, H, PAN = 1080, 1920, 240
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
rng = random.Random(64)
t0 = time.time()
STAMPS = []  # (factor, box, kind) for the "reveal the trick" debug view


def sprite(size, draw):
    """Draw once into its own canvas, crop to content. This is the only time a prop is ever drawn."""
    c = Char(size)
    draw(c)
    return c.img.crop(c.img.getbbox())


def tile(size, base, draw):
    im = Image.new("RGBA", size, base + (255,))
    draw(ImageDraw.Draw(im))
    return im


# ---------------- sprite + tile cache (built once) ----------------
def _tree(c):
    c.part(limb([(300, 800), (292, 600), (305, 430)], [80, 60, 48]), (140, 86, 50, 255), shade=.35, lw=12)
    c.part(bumps(300, 300, 250, 225, n=9, seed=1, amt=.17), (82, 190, 92, 255), shade=.32, lw=13)
    c.part(bumps(250, 240, 90, 70, n=5, seed=2, amt=.2), (140, 222, 120, 255), shade=0, ink=False)  # highlight
    for x, y in ((180, 330), (330, 210), (400, 340), (260, 400)):
        c.ink([(x, y), (x + 18, y + 14)], 7)


def _pine(c):
    c.part(limb([(200, 820), (200, 640)], [50, 44]), (130, 80, 50, 255), shade=.3, lw=10)
    for k in range(3):
        y = 640 - k * 170
        c.part([(200 - 190 + k * 40, y), (200, y - 260 + k * 20), (200 + 190 - k * 40, y)], (40, 150, 110, 255), smooth=1, shade=.3, lw=12)


def _bush(c):
    c.part(bumps(220, 160, 200, 100, n=7, seed=3, amt=.3), (60, 170, 80, 255), shade=.3, lw=11)
    for _ in range(6):
        c.dot(rng.randint(80, 360), rng.randint(90, 190), 10, rng.choice([(255, 90, 110, 255), (255, 230, 80, 255), (255, 255, 255, 255)]))


def _cloud(c):
    c.part(bumps(260, 140, 230, 80, n=6, seed=4, amt=.45), (255, 255, 255, 255), shade=.22, lw=9)


def _flower(col):
    def f(c):
        c.ink([(40, 120), (42, 80), (38, 50)], 6, col=(40, 120, 50, 255))
        for k in range(5):
            a = k * 2 * math.pi / 5
            c.part(ellipse(40 + 16 * math.cos(a), 40 + 16 * math.sin(a), 11, 11), col + (255,), shade=0, lw=4)
        c.part(ellipse(40, 40, 8, 8), (255, 220, 60, 255), shade=0, lw=3)
    return f


def _post(c):
    c.part([(20, 200), (18, 30), (45, 8), (72, 30), (70, 200)], (200, 150, 90, 255), smooth=0, shade=.3, lw=9)


def _rock(c):
    c.part(bumps(120, 80, 100, 55, n=4, seed=5, amt=.15), (170, 165, 175, 255), shade=.35, lw=10)


SPR = {k: sprite(sz, f) for k, sz, f in [('tree', (600, 860), _tree), ('pine', (420, 860), _pine), ('bush', (460, 280), _bush),
                                          ('cloud', (540, 260), _cloud), ('post', (100, 220), _post), ('rock', (260, 160), _rock)]}
FLOWERS = [sprite((90, 130), _flower(c)) for c in ((255, 90, 120), (255, 255, 255), (140, 120, 255), (255, 160, 60))]


def _grass(d):
    r = random.Random(1)
    for _ in range(9):
        x, y = r.randint(8, 86), r.randint(10, 86)
        d.line([(x, y), (x - 4, y - 12)], fill=(60, 150, 60, 255), width=3)
        d.line([(x + 6, y), (x + 9, y - 10)], fill=(60, 150, 60, 255), width=3)


def _stones(d):
    for x, y, rx in ((30, 22, 26), (88, 50, 30), (100, 10, 18)):
        d.ellipse([x - rx, y - rx * .6, x + rx, y + rx * .6], fill=(214, 182, 128, 255), outline=INK, width=3)


def _brick(d):
    for y in (0, 20):
        d.line([(0, y), (64, y)], fill=(150, 130, 130, 255), width=3)
    for x, y in ((0, 0), (32, 0), (16, 20), (48, 20)):
        d.line([(x, y), (x, y + 20)], fill=(150, 130, 130, 255), width=3)


TILES = {'grass': tile((96, 96), (112, 204, 82), _grass), 'path': tile((120, 70), (236, 208, 150), _stones),
         'brick': tile((64, 40), (226, 214, 200), _brick)}


def wallpaper(name, size, tint=None):
    """One tile stamped across the whole surface: the cheapest texture there is."""
    t = np.array(TILES[name], np.float32)
    big = np.tile(t, (size[1] // t.shape[0] + 1, size[0] // t.shape[1] + 1, 1))[:size[1], :size[0]]
    if tint is not None:
        big[..., :3] = big[..., :3] * (1 - tint[1]) + np.array(tint[0]) * tint[1]
    return Image.fromarray(big.astype(np.uint8))


def new_layer(f):
    return Image.new("RGBA", (W + int(PAN * f) + 4, H), (0, 0, 0, 0))


def stamp(L, f, name, x, ybase, s, flip=False, kind='billboard'):
    """Paste a cached sprite with its bottom-centre at (x, ybase)."""
    sp = SPR[name] if isinstance(name, str) else name
    sp = sp.resize((max(1, int(sp.width * s)), max(1, int(sp.height * s))), Image.LANCZOS)
    if flip:
        sp = sp.transpose(Image.FLIP_LEFT_RIGHT)
    box = (int(x - sp.width / 2), int(ybase - sp.height))
    L.alpha_composite(sp, box)
    STAMPS.append((f, (box[0], box[1], box[0] + sp.width, box[1] + sp.height), kind))


def surface(L, f, poly, tex, tint=None, shade=.25):
    """Fill a polygon with wallpaper + a vertical light falloff, ink only the top edge."""
    m = Image.new("L", L.size, 0)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    wp = wallpaper(tex, L.size, tint)
    a = np.array(wp, np.float32)
    ys = np.arange(L.size[1], dtype=np.float32)[:, None, None]
    top = min(p[1] for p in poly)
    a[..., :3] *= 1 - shade * np.clip((ys - top) / 500, 0, 1)
    L.paste(Image.fromarray(a.astype(np.uint8)), (0, 0), m)
    c = Char(L.size)
    edge = [p for p in poly if p[1] < H - 5]
    c.ink(edge, 9)
    L.alpha_composite(c.img)
    return np.array(m) > 0


def crest(x0, x1, base, amp, freq, ph, step=30):
    return [(x, base - amp * (.6 * math.sin(x * freq + ph) + .4 * math.sin(x * freq * 2.3 + ph * 1.7))) for x in range(x0, x1 + step, step)]


GRASS_MASKS = []

# ---------------- L0 sky: only the front exists (static, no parallax) ----------------
sky = np.zeros((H, W, 3), np.float32)
yy = np.arange(H, dtype=np.float32)[:, None]
t = np.clip(yy / 1150, 0, 1)[..., None]
sky[:] = np.array([60, 140, 236]) * (1 - t) + np.array([190, 236, 255]) * t
L0 = Image.fromarray(sky.astype(np.uint8)).convert("RGBA")
c = Char((W, H))
for k in range(12):  # chunky sun rays
    a = k * math.pi / 6
    c.part([(860 + 120 * math.cos(a - .12), 300 + 120 * math.sin(a - .12)), (860 + 185 * math.cos(a), 300 + 185 * math.sin(a)),
            (860 + 120 * math.cos(a + .12), 300 + 120 * math.sin(a + .12))], (255, 214, 70, 255), smooth=0, shade=0, lw=6)
c.part(ellipse(860, 300, 105, 105, n=48), (255, 232, 90, 255), shade=.08, lw=9)
L0.alpha_composite(c.img)
for x, y, s in ((170, 330, .7), (560, 190, .5), (420, 560, .45), (1000, 640, .6), (120, 760, .4)):
    stamp(L0, 0, 'cloud', x, y, s, rng.random() < .5)

# ---------------- L1 far mountains ----------------
F1 = .08; L1 = new_layer(F1)
c = Char(L1.size)
for px, py, w_ in ((150, 760, 380), (520, 690, 460), (930, 780, 360), (1180, 740, 300)):
    c.part([(px - w_, 1150), (px - w_ * .3, py + 120), (px, py), (px + w_ * .35, py + 110), (px + w_, 1150)], (124, 140, 214, 255), smooth=1, shade=.3, lw=8)
    c.part([(px - w_ * .22, py + 90), (px, py), (px + w_ * .25, py + 85), (px + w_ * .1, py + 110), (px - w_ * .05, py + 95)], (250, 250, 255, 255), smooth=1, shade=0, lw=6)
L1.alpha_composite(c.img)

# ---------------- L2 castle hill ----------------
F2 = .18; L2 = new_layer(F2)
CXC = 640
c = Char(L2.size)
brick = wallpaper('brick', L2.size, ((255, 240, 230), .1))
walls = [[(CXC - 170, 1200), (CXC - 170, 820), (CXC + 170, 820), (CXC + 170, 1200)]]
towers = [(CXC - 190, 70, 760), (CXC + 190, 70, 780), (CXC, 95, 660)]
for x, w_, top in towers:
    walls.append([(x - w_, 1200), (x - w_, top), (x + w_, top), (x + w_, 1200)])
for poly in walls:  # brick wallpaper inside each wall
    m = Image.new("L", L2.size, 0); ImageDraw.Draw(m).polygon(poly, fill=255)
    L2.paste(brick, (0, 0), m)
    c.ink(poly + [poly[0]], 8)
for x, w_, top in towers:
    c.part([(x - w_ - 18, top + 4), (x, top - w_ * 2.3), (x + w_ + 18, top + 4)], (226, 70, 80, 255), smooth=0, shade=.3, lw=9)
    c.ink([(x, top - w_ * 2.3), (x, top - w_ * 2.3 - 70)], 5)
    c.part([(x, top - w_ * 2.3 - 70), (x + 55, top - w_ * 2.3 - 55), (x, top - w_ * 2.3 - 40)], (255, 214, 60, 255), smooth=0, shade=0, lw=4)
    for k in range(2):
        c.part(ellipse(x, top + 60 + k * 90, 16, 26), (60, 50, 90, 255), shade=0, lw=5)
c.part([(CXC - 50, 1060), (CXC - 50, 960), (CXC, 925), (CXC + 50, 960), (CXC + 50, 1060)], (130, 80, 50, 255), smooth=1, shade=.2, lw=7)
for k in range(9):  # battlements
    x = CXC - 165 + k * 40
    c.part([(x, 822), (x, 792), (x + 24, 792), (x + 24, 822)], (226, 214, 200, 255), smooth=0, shade=0, lw=5)
L2.alpha_composite(c.img)
hill = crest(-10, L2.width + 10, 1075, 30, .004, 1.2)
hill = [(x, y + (0 if abs(x - CXC) < 260 else 40 * min(1, (abs(x - CXC) - 260) / 200))) for x, y in hill] + [(L2.width + 10, H), (-10, H)]
GRASS_MASKS.append((F2, surface(L2, F2, hill, 'grass', ((170, 220, 255), .35))))
for x in (120, 260, 900, 1010, 1130):
    stamp(L2, F2, 'pine' if x % 2 else 'tree', x, 1075 + rng.randint(-15, 15), .16)

# ---------------- L3 rolling mid hills ----------------
F3 = .38; L3 = new_layer(F3)
hills3 = crest(-10, L3.width + 10, 1260, 70, .007, 3.1) + [(L3.width + 10, H), (-10, H)]
GRASS_MASKS.append((F3, surface(L3, F3, hills3, 'grass', ((200, 240, 160), .15))))
for x in range(40, L3.width, 150):
    yb = 1268 - 70 * (.6 * math.sin(x * .007 + 3.1) + .4 * math.sin(x * .0161 + 5.27)) + rng.randint(25, 60)
    stamp(L3, F3, rng.choice(['tree', 'tree', 'pine', 'bush']), x + rng.randint(-30, 30), yb, rng.uniform(.26, .36), rng.random() < .5)

# ---------------- L4 main ground: path, fence, flowers, cast ----------------
F4 = .7; L4 = new_layer(F4)
OFF4 = int(PAN * F4 / 2)  # cast placed so they are framed at mid-pan
ground = crest(-10, L4.width + 10, 1420, 30, .005, .3) + [(L4.width + 10, H), (-10, H)]
GRASS_MASKS.append((F4, surface(L4, F4, ground, 'grass', None, shade=.18)))
pathL = [(OFF4 + 380 - 60 * math.sin(y * .006), y) for y in range(1430, H + 40, 40)]
pathR = [(OFF4 + 700 + 90 * (y - 1430) / 490 - 60 * math.sin(y * .006), y) for y in range(1430, H + 40, 40)]
pathL = [(x + (1 - (y - 1430) / 490) * 150, y) for x, y in pathL]
path = pathL + pathR[::-1]
m = Image.new("L", L4.size, 0); ImageDraw.Draw(m).polygon(path, fill=255)
L4.paste(wallpaper('path', L4.size), (0, 0), m)
c = Char(L4.size); c.ink(pathL, 8); c.ink(pathR, 8); L4.alpha_composite(c.img)
c = Char(L4.size)  # fence rails drawn once, then one post sprite stamped
for dy in (40, 80):
    c.part(limb([(0, 1500 - dy), (560, 1536 - dy)], [16, 16]), (200, 150, 90, 255), shade=.3, lw=7)
L4.alpha_composite(c.img)
for k in range(9):
    stamp(L4, F4, 'post', 30 + k * 62, 1500 + k * 4, .55, kind='post')
stamp(L4, F4, 'rock', OFF4 + 960, 1520, .55)
stamp(L4, F4, 'bush', OFF4 + 1000, 1470, .45, True)
for _ in range(40):
    x, y = rng.randint(0, L4.width), rng.randint(1450, H)
    if not m.getpixel((min(x, L4.width - 1), min(y, H - 1))):
        stamp(L4, F4, rng.choice(FLOWERS), x, y, rng.uniform(.35, .6), kind='flower')

LC = new_layer(F4)
placements = [('Vera', 660, 1446, .16, -1), ('Nana Ilinca', 330, 1478, .2, 1), ('Bruno', 885, 1505, .23, -1),
              ('Momo', 215, 1650, .3, 1), ('Pip', 840, 1715, .34, -1), ('Toma (protagonist)', 540, 1790, .41, 1)]
for name, x, gy, s, flip in placements:
    ch = Char(L4.size, cx=x + OFF4, gy=gy, s=s, flip=flip, seed=gy)
    person(ch, CAST[name], random.Random(gy))
    sh = Image.new("RGBA", L4.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([x + OFF4 - 220 * s, gy - 22 * s, x + OFF4 + 240 * s, gy + 26 * s], fill=(30, 60, 20, 120))
    LC.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    k = max(3, int(14 * s))
    LC.alpha_composite(rim(ch.img, k, -k, (255, 240, 190, 235), 1.2))

# ---------------- L5 foreground: pre-blurred once (never blurred per frame) ----------------
F5 = 1.15; L5 = new_layer(F5)
for x, y, s in ((-20, 1990, 1.1), (180, 2010, .8), (W + 140, 1990, 1.0), (W + 300, 2000, 1.2)):
    stamp(L5, F5, 'bush', x, y, s, x > W, kind='fg')
L5 = L5.filter(ImageFilter.GaussianBlur(7))

LAYERS = [(F1, L1), (F2, L2), (F3, L3), (F4, L4), ('cast', LC), (F5, L5)]
build = time.time() - t0

# ---------------- per-frame: crop + composite only ----------------
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1 - .35 * (((XX - W / 2) / (W * .8)) ** 2 + ((YY - H * .55) / (H * .7)) ** 2), .55, 1)[..., None]
GRAIN = [np.random.default_rng(i).normal(0, 4, (H, W, 1)).astype(np.float32) for i in range(3)]  # precomputed, cycled


def frame(p, i=0, under_cast=None):
    f = L0.copy()
    for fac, L in LAYERS:
        if fac == 'cast':
            if under_cast is not None:
                f.alpha_composite(under_cast)
            fac = F4
        x0 = int(round(p * PAN * fac))
        f.alpha_composite(L, (0, 0), (x0, 0, x0 + W, H))
    a = np.asarray(f.convert("RGB"), np.float32) * VIG + GRAIN[i % 3]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def reveal(p):
    """Behind-the-scenes view: tile grid, billboard poles, the missing sky."""
    a = np.zeros((H, W, 4), np.uint8)
    for fac, mask in GRASS_MASKS:
        x0 = int(round(p * PAN * fac))
        mk = mask[:, x0:x0 + W]
        xs = (np.arange(W) + x0) % 96 < 3
        ys_ = np.arange(H) % 96 < 3
        a[mk & (xs[None, :] | ys_[:, None])] = (255, 40, 200, 150)
    ov = Image.fromarray(a)
    d = ImageDraw.Draw(ov)
    for fac, (x0, y0, x1, y1), kind in STAMPS:
        if kind in ('flower',):
            continue
        dx = int(round(p * PAN * fac))
        d.rectangle([x0 - dx, y0, x1 - dx, y1], outline=(255, 230, 0, 255), width=3)
        if kind == 'billboard':
            cx = (x0 + x1) / 2 - dx
            d.line([(cx, y0), (cx, y1)], fill=(255, 40, 40, 255), width=4)  # the invisible pole you actually bump into
    for y, txt, col in ((20, "SKY: only the part in front of you exists", (255, 255, 255, 255)),
                        (100, "GRASS: 1 tile stamped 1000x", (255, 90, 220, 255)),
                        (180, "TREES: flat pictures on an invisible pole", (255, 230, 0, 255))):
        d.rounded_rectangle([16, y, 16 + 22 * len(txt) + 30, y + 64], 14, fill=(0, 0, 0, 190))
        d.text((32, y + 10), txt, fill=col, font_size=40)
    return frame(p, under_cast=ov)


t1 = time.time(); still = frame(.5); per = time.time() - t1
assert still.size == (W, H)
still.save(os.path.join(OUT, "stage_world.png"))
reveal(.5).save(os.path.join(OUT, "stage_world_reveal.png"))
print(f"build (once): {build:.2f}s   per frame: {per * 1000:.0f} ms")

if "--video" in sys.argv:  # 3 s parallax pan, eased; frames piped straight to ffmpeg (no temp PNGs)
    N = 90
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                           os.path.join(OUT, "stage_world_pan.mp4")], stdin=subprocess.PIPE)
    t2 = time.time()
    for i in range(N):
        e = i / (N - 1)
        ff.stdin.write(frame(e * e * (3 - 2 * e), i).tobytes())
    ff.stdin.close(); ff.wait()
    print(f"video: {N} frames in {time.time() - t2:.1f}s ({(time.time() - t2) / N * 1000:.0f} ms/frame)")
