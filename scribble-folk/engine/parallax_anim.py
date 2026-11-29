"""Animated 2D parallax street (same look as parallax_street.png, no shader).
Every flat layer is baked ONCE, wide enough for the whole pan; a frame only slides each layer by F*camX/Z.
Per frame we redraw only what perspective changes: building side walls/roof edges, poles+cables, props (sorted
with Toma by depth), Toma himself (walk rig + gag from walk_test) and his cast shadow.
usage: python3 parallax_anim.py OUTDIR [--video]"""
import math, sys, os, time, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import street_world as sw
from scribble_lib import Char, ellipse, bumps
from walk_test import toma_sprite, t_walk, S as TOMA_S, FPS, DUR, NF

W, H = 1080, 1920
F, CX, YH, CAMH = 900., 540., 1000., 1.6
HAZE = np.array([226, 190, 176], np.float32)
PAN0, PAN1 = -1.1, 1.3                      # camera X range (m) over the shot
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
rng = random.Random(21)


def P(X, Y, Z, cam=0.):
    return CX + F * (X - cam) / Z, YH - F * (Y - CAMH) / Z


def margin(Z):
    return int(F * max(abs(PAN0), abs(PAN1)) / Z) + 8


def wide(Z):
    m = margin(Z)
    return Image.new("RGBA", (W + 2 * m, H)), m


def haze(im, Z, k=42.):
    a = np.asarray(im, np.float32).copy()
    t = 1 - math.exp(-Z / k)
    a[..., :3] = a[..., :3] * (1 - t) + HAZE * t
    return Image.fromarray(a.astype(np.uint8))


def hcol(col, Z, k=42.):
    t = 1 - math.exp(-Z / k)
    return tuple(int(c * (1 - t) + h * t) for c, h in zip(col, HAZE)) + (255,)


def sprite_at(im, h_m, Z):
    return im.resize((max(1, int(F * h_m / Z * im.width / im.height)), max(1, int(F * h_m / Z))), Image.LANCZOS)


def with_shadow(sp, strength=110, squash=.28, shear=.9):
    """Object + its ground shadow (low sun from the left: shadow falls back/right), one cached image."""
    h = max(1, int(sp.height * squash))
    sh = sp.split()[-1].resize((sp.width, h)).transform((sp.width + int(h * shear) + 4, h), Image.AFFINE,
                                                         (1, shear, -h * shear, 0, 1, 0), resample=Image.BICUBIC)
    dark = Image.new("RGBA", sh.size, (25, 15, 35, 0)); dark.putalpha(sh.point(lambda v: v * strength // 255))
    out = Image.new("RGBA", (sh.width, sp.height + 6))
    out.alpha_composite(dark.filter(ImageFilter.GaussianBlur(3)), (0, sp.height - h))
    out.alpha_composite(sp, (0, 0))
    return out


t0 = time.time()
# ---------------- L0 sky: static ----------------
y = np.arange(H, dtype=np.float32)[:, None, None]
t = np.clip(y / YH, 0, 1)
SKY = Image.fromarray(np.broadcast_to(np.array([70, 70, 140]) * (1 - t) + np.array([255, 178, 140]) * t, (H, W, 3)).astype(np.uint8)).convert("RGBA")
c = Char((W, H))
c.part(ellipse(250, 860, 120, 120, n=60), (255, 222, 150, 255), shade=0, lw=7)
for x, y_, s in ((140, 330, .8), (760, 220, .7), (930, 520, .6), (420, 600, .5)):
    c.part(bumps(x, y_, 190 * s, 56 * s, n=6, seed=x, amt=.45), (255, 214, 200, 255), shade=.25, lw=7)
SKY.alpha_composite(c.img)
g_ = Image.new("RGBA", (W, H)); ImageDraw.Draw(g_).ellipse([30, 640, 470, 1080], fill=(255, 200, 140, 120))
SKY.alpha_composite(g_.filter(ImageFilter.GaussianBlur(60)))

LAYERS = []                                   # (image, margin, Z) slid by F*cam/Z each frame

# ---------------- L1 far skyline (Z=70) ----------------
L1, m1 = wide(70); c = Char(L1.size)
x = -20.
base = P(0, 0, 70)[1]
while x < L1.width + 20:
    w_, h_ = rng.randint(70, 150), rng.randint(140, 330)
    c.part([(x, base + 6), (x, base - h_), (x + w_, base - h_), (x + w_, base + 6)], (120, 100, 140, 255), smooth=0, shade=0, lw=5)
    for yy in range(int(base - h_ + 14), int(base - 6), 18):
        for xx in range(int(x + 8), int(x + w_ - 10), 16):
            if rng.random() < .3:
                c.d.rectangle([xx, yy, xx + 7, yy + 9], fill=(255, 214, 130, 255))
    x += w_ + rng.randint(4, 30)
L1.alpha_composite(c.img)
LAYERS.append((haze(L1, 70, 55).filter(ImageFilter.GaussianBlur(1.4)), m1, 70.))

# ---------------- L2 big bloc (Z=22): one floor texture stamped ----------------
BZ, BX0, BX1, BH = 22., 1.5, 18., 30.
L2, m2 = wide(BZ)
fw, fh = int(F * 6 / BZ), int(F * 3 / BZ)
fl = sw.TIM['bloc'].resize((fw, fh), Image.LANCZOS)
xa, ya = P(BX0, BH, BZ); xb, yb = P(BX1, 0, BZ)
xa, xb = xa + m2, xb + m2
for yy in range(int(ya), int(yb), fh):
    for xx in range(int(xa), int(xb), fw):
        L2.alpha_composite(fl, (xx, yy))
L2.alpha_composite(sw.TIM['kiosk'].resize((int(xb - xa), int(F * 3.6 / BZ))), (int(xa), int(yb - F * 3.6 / BZ)))
c = Char(L2.size, cx=m2)   # cx shifts world->wide-layer coordinates
c.ink([(P(BX0, 0, BZ)[0], P(0, 0, BZ)[1]), (P(BX0, BH, BZ)[0], P(0, BH, BZ)[1]), (P(BX1, BH, BZ)[0], P(0, BH, BZ)[1])], 7)
L2.alpha_composite(c.img)
LAYERS.append((haze(L2, BZ, 38), m2, BZ))

# ---------------- L3 houses (Z=9): facades + antennas baked; side walls are per-frame ----------------
HZ = 9.
L3, m3 = wide(HZ)
HOUSES = []
X, i = -9.5, 0
while X < 10.5:
    w_ = rng.choice([4.2, 5.0, 5.6]); h_ = rng.choice([5.2, 5.8, 7.4])
    facade = sw.TIM[f'house{i % 5}'].resize((int(F * w_ / HZ), int(F * h_ / HZ)), Image.LANCZOS)
    x0, y0 = P(X, h_, HZ)
    L3.alpha_composite(facade, (int(x0) + m3, int(y0)))
    c = Char(L3.size, cx=m3); c.ink([(P(X, 0, HZ)[0], P(0, 0, HZ)[1]), (P(X, h_, HZ)[0], P(0, h_, HZ)[1]), (P(X + w_, h_, HZ)[0], P(0, h_, HZ)[1]),
                                     (P(X + w_, 0, HZ)[0], P(0, 0, HZ)[1])], 7)
    L3.alpha_composite(c.img)
    if rng.random() < .6:
        sp = sprite_at(sw.TIM['antenna'], 1.8, HZ + 2)
        ax_, ay_ = P(X + w_ * .6, h_, HZ + 2)
        L3.alpha_composite(sp, (int(ax_ - sp.width / 2) + m3, int(ay_ - sp.height)))
    HOUSES.append((X, w_, h_))
    X += w_ + rng.choice([0, 0, 1.6])
    i += 1
L3 = haze(L3, HZ, 45)
SIDE_COL, ROOF_COL, BLOC_SIDE = hcol((150, 132, 120), HZ, 45), hcol((150, 70, 60), HZ, 45), hcol((120, 118, 116), BZ, 38)

# ---------------- L4 ground: perspective tiles baked once on a wide strip, per-row slide at render ----------------
YG0 = int(P(0, 0, HZ)[1])
ys = np.arange(YG0, H)
Zr = F * CAMH / (ys - YH)
MG = int(F * max(abs(PAN0), abs(PAN1)) / Zr.min()) + 8
GW = W + 2 * MG
Xg = (np.arange(GW)[None, :] - MG - CX) * Zr[:, None] / F
ZZ = np.broadcast_to(Zr[:, None], Xg.shape)
side_t = np.asarray(sw.TIM['sidewalk'].convert("RGB"), np.float32); asph = np.asarray(sw.TIM['asphalt'].convert("RGB"), np.float32)


def tex_at(tx, u, v):
    th, tw = tx.shape[:2]
    return tx[(v * th).astype(int) % th, (u * tw).astype(int) % tw]


g = np.where((ZZ > 5.6)[..., None], tex_at(side_t, Xg / 1.6, ZZ / 1.6), tex_at(asph, Xg / 3, ZZ / 3))
g = np.where(((np.abs(ZZ - 3.7) < .07) & ((Xg % 3) < 1.6))[..., None], np.array([226, 220, 200]), g)
g = np.where(((ZZ > 5.45) & (ZZ < 5.6))[..., None], np.array([200, 196, 186]), g)
g = g * (.78 + .22 * np.clip((ZZ - 1.5) / 7, 0, 1))[..., None]
tt = (1 - np.exp(-ZZ / 45))[..., None]
GROUND = Image.fromarray((g * (1 - tt) + HAZE * tt).astype(np.uint8)).convert("RGBA")


def flat(name, X, Zc, w_m, d_m):
    sp = sw.TIM[name].resize((max(1, int(F * w_m / Zc)), max(1, int(F * CAMH * d_m / Zc ** 2))), Image.LANCZOS)
    x, y_ = P(X, 0, Zc)
    GROUND.alpha_composite(sp, (int(x - sp.width / 2) + MG, int(y_ - sp.height / 2) - YG0))


for args in (('puddle', -2.1, 3.0, 2.6, 1.2), ('paper', 1.8, 2.6, 2.0, 1.0), ('pothole', 2.6, 4.2, 1.2, .8), ('manhole', -.3, 4.6, 1.0, 1.0),
             ('oil', -3.2, 4.4, 1.6, .7), ('butts', .9, 3.4, 1.0, .5), ('hopscotch', -4.6, 6.6, .9, 2.0), ('paper', -1.4, 7.4, 1.4, .6)):
    flat(*args)
GA = np.asarray(GROUND.convert("RGB"))
SHIFT_ROW = F / Zr                              # px per metre of camera X, per ground row

# ---------------- props, poles (per-frame paste, cached sprite+shadow) ----------------
PROPS = []
for name, X, Zp, hm in [('dumpster', -4.0, 7.0, 1.45), ('bag', -3.0, 6.6, .75), ('bagblue', -2.6, 6.9, .6), ('box', -4.9, 6.4, .55),
                        ('mattress', 4.6, 8.0, 1.9), ('cart', 3.2, 6.6, 1.0), ('dog', 1.6, 7.6, .55), ('tire', 5.0, 6.5, .62),
                        ('pigeons', -1.6, 6.2, .32), ('cone', 2.4, 5.2, .7), ('cone', 2.85, 5.0, .65), ('litter', -1.9, 5.9, .28),
                        ('weeds', 6.2, 8.4, .4), ('bag', 6.4, 6.8, .75), ('tv', -6.2, 7.0, .55)]:
    sp = haze(sprite_at(sw.TIM[name], hm, Zp), Zp, 55)
    PROPS.append((with_shadow(sp), sp.width, sp.height, X, Zp, .15 if Zp > 5.6 else 0.))
POLES = [(-5.6, 7.2), (1.9, 7.2), (9.0, 7.2)]
for Xp, Zp in POLES:
    sp = sprite_at(sw.TIM['pole'], 8.2, Zp)
    PROPS.append((sp, sp.width, sp.height, Xp, Zp, .15))

# ---------------- foreground (Z=1.15), blur baked once ----------------
FZ = 1.15
L6, m6 = wide(FZ)
for name, X, hm in (('bag', -1.0, .75), ('bagblue', -.65, .6), ('cone', 1.05, .7), ('bag', 2.3, .7)):
    sp = sprite_at(sw.TIM[name], hm, FZ)
    x_, y_ = P(X, 0, FZ)
    L6.alpha_composite(sp, (int(x_ - sp.width / 2) + m6, int(y_ - sp.height)))
L6 = L6.filter(ImageFilter.GaussianBlur(7))
BUILD = time.time() - t0


def ease(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)


def toma_state(t):
    Z = max(2.3, 5.4 - .75 * t_walk(t))
    return 0.15, Z, (.15 if Z > 5.6 else 0.)


def frame(i):
    t = i / FPS
    cam = PAN0 + (PAN1 - PAN0) * ease(t / DUR)
    img = SKY.copy()
    for L, m, Z in LAYERS:                                 # slide baked layers: parallax = F*cam/Z
        dx = int(round(F * cam / Z))
        img.alpha_composite(L, (0, 0), (m + dx, 0, m + dx + W, H))
    c = Char((W, H), seed=11)                              # side walls & roof edges: perspective depends on the camera
    c.part([P(BX0, 0, BZ, cam), P(BX0, BH, BZ, cam), P(BX0, BH, BZ + 12, cam), P(BX0, 0, BZ + 12, cam)], BLOC_SIDE, smooth=0, shade=0, lw=6)
    for k in range(1, 10):
        c.ink([P(BX0, 3 * k, BZ, cam), P(BX0, 3 * k, BZ + 12, cam)], 3)
    img.alpha_composite(c.img)
    c = Char((W, H), seed=12)
    for X, w_, h_ in HOUSES:
        sx = X if X + w_ / 2 < cam else X + w_
        c.part([P(sx, 0, HZ, cam), P(sx, h_, HZ, cam), P(sx, h_, HZ + 6, cam), P(sx, 0, HZ + 6, cam)], SIDE_COL, smooth=0, shade=0, lw=6)
        c.part([P(X - .3, h_, HZ, cam), P(X + w_ + .3, h_, HZ, cam), P(X + w_ + .3, h_, HZ + 4, cam), P(X - .3, h_, HZ + 4, cam)], ROOF_COL, smooth=0, shade=0, lw=6)
    img.alpha_composite(c.img)
    dx3 = int(round(F * cam / HZ))
    img.alpha_composite(L3, (0, 0), (m3 + dx3, 0, m3 + dx3 + W, H))
    # ground: each row slides by its own depth (a real perspective floor from one baked strip)
    cols = (np.arange(W)[None, :] + MG + np.round(SHIFT_ROW * cam)[:, None]).astype(int)
    gnd = GA[np.arange(len(Zr))[:, None], cols]
    img.paste(Image.fromarray(gnd), (0, YG0))
    # props + poles + Toma, back to front
    items = [(Zp, 'prop', (im, sw_, hgt, X, Yb)) for im, sw_, hgt, X, Zp, Yb in PROPS]
    TX, TZ, TY = toma_state(t)
    items.append((TZ, 'toma', None))
    for Z, kind, data in sorted(items, key=lambda q: -q[0]):
        if kind == 'prop':
            im, sw_, hgt, X, Yb = data
            x_, y_ = P(X, Yb, Z, cam)
            if -im.width < x_ < W + im.width:
                img.alpha_composite(im, (int(x_ - sw_ / 2), int(y_ - hgt)))
        else:
            spr, (ax, ay), b = toma_sprite(math.floor(t * 15) / 15)
            k = F / (TZ * 714) / TOMA_S * 1.1
            sp = spr.resize((max(1, int(spr.width * k)), max(1, int(spr.height * k))), Image.LANCZOS)
            fx_, fy_ = P(TX, TY, TZ, cam)
            blob = Image.new("RGBA", (int(400 * k) + 40, int(70 * k) + 40))
            ImageDraw.Draw(blob).ellipse([20, 20, blob.width - 20, blob.height - 20], fill=(25, 15, 35, int(120 * (1 - .35 * b['hop'] / 140))))
            img.alpha_composite(blob.filter(ImageFilter.GaussianBlur(6)), (int(fx_ - blob.width / 2), int(fy_ - blob.height / 2)))
            ws = with_shadow(sp, strength=95, squash=.22, shear=1.3)
            img.alpha_composite(ws, (int(fx_ - ax * k), int(fy_ - ay * k)))
    c = Char((W, H), seed=13)                              # cables
    for (xa_, za_), (xb_, zb_) in zip(POLES, POLES[1:]):
        a, b2 = np.array([xa_, 8.05, za_]), np.array([xb_, 8.05, zb_])
        c.ink([P(*(a + (b2 - a) * u - np.array([0, 1.1 * math.sin(math.pi * u), 0])), cam) for u in np.linspace(0, 1, 24)], 4)
    for xa_, za_ in POLES[:2]:
        a, b2 = np.array([xa_, 8.05, za_]), np.array([BX0 + 2, 9, BZ])
        c.ink([P(*(a + (b2 - a) * u - np.array([0, .9 * math.sin(math.pi * u), 0])), cam) for u in np.linspace(0, 1, 24)], 4)
    img.alpha_composite(c.img)
    dx6 = int(round(F * cam / FZ))
    img.alpha_composite(L6, (0, 0), (m6 + dx6, 0, m6 + dx6 + W, H))
    return img.convert("RGB")


if __name__ == "__main__":
    print(f"build (once): {BUILD:.1f}s")
    t1 = time.time(); f = frame(int(1.0 * FPS)); per = time.time() - t1
    f.save(os.path.join(OUT, "parallax_anim_walk.png"))
    frame(int(3.1 * FPS)).save(os.path.join(OUT, "parallax_anim_hot.png"))
    print(f"frame: {per:.2f}s -> {NF} frames, estimate ~{per * NF / 4 * 1.3 + 5:.0f}s on 4 cores")
    if "--video" in sys.argv:
        from multiprocessing import Pool
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                               os.path.join(OUT, "parallax_anim.mp4")], stdin=subprocess.PIPE)
        t2 = time.time()
        with Pool(4) as pool:
            for im in pool.imap(frame, range(NF)):
                ff.stdin.write(im.tobytes())
        ff.stdin.close(); ff.wait()
        print(f"video: {NF} frames in {time.time() - t2:.1f}s")
