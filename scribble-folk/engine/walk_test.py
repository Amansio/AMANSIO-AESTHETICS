"""Rick-Clips-style walk test: flat 2D Toma walking toward the camera through the 3D street.
Physics borrowed from the references: rigid upper body (head+torso+arms move as one block), rubber-hose legs,
bob up on the passing pose, side-to-side sway, limbs animated on twos (15 fps) while the camera runs at 30 fps,
big squash/stretch only on the gag. Beat: walk -> sip -> TOO HOT (hop, steam, shake) -> tongue out -> content walk.
usage: python3 walk_test.py OUTDIR"""
import math, sys, os, time, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import street_world as sw
from scribble_lib import Char, rim, ellipse, limb, INK
from cast import person
from expressions import spec

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
FPS, DUR = 30, 6.0
NF = int(FPS * DUR)
S = .6                                 # sprite drawing scale (local units -> px)
CW, CH, FX, FY = 1000, 1900, 500, 1800  # sprite canvas, feet anchor
PANT, SHOE = (58, 64, 92, 255), (232, 230, 220, 255)
STEP_HZ = 2.6                          # brisk little steps


def ss(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def beat(t):
    """Everything about Toma at time t (already quantised to twos)."""
    walk = 1 - ss(1.9, 2.25, t) + ss(4.0, 4.4, t)
    lift = ss(1.95, 2.5, t) - ss(3.05, 3.25, t) * .8 - ss(4.0, 4.4, t) * .2
    if t < 2.35:
        ex, over = 'tired', {}
    elif t < 3.0:
        ex, over = 'sipping', {}
    elif t < 4.1:
        ex, over = 'too hot!', {}
    elif t < 4.9:
        ex, over = 'too hot!', dict(tint=.75 * (1 - ss(4.1, 4.9, t)), eye_scale=1.8 - .6 * ss(4.1, 4.9, t), fx=('sweat',))
    else:
        ex, over = 'content', {}
    hop = 140 * max(0, math.sin(math.pi * (t - 3.02) / .34)) if 3.02 < t < 3.36 else 0
    sq = 1.0
    if 2.94 < t < 3.04:
        sq = .82                       # anticipation squash
    elif 3.04 <= t < 3.3:
        sq = 1.14                      # stretch in the air
    elif 3.34 <= t < 3.46:
        sq = .8                        # landing squash
    shake = 10 * math.sin(t * 90) if 3.46 < t < 4.0 else 0
    lean = -7 * ss(2.0, 2.5, t) * (1 - ss(2.95, 3.1, t))   # tip back while sipping
    return dict(walk=walk, lift=max(0, min(1, lift)), ex=ex, over=over, hop=hop, sq=sq, shake=shake, lean=lean)


BODY = {}


def body_img(ex, over, lift):
    key = (ex, tuple(sorted((k, round(v, 2) if isinstance(v, float) else v) for k, v in over.items())), round(lift, 2))
    if key not in BODY:                # cache: the rigid block is only redrawn when the face or cup changes
        c = Char((CW, CH), cx=FX, gy=FY, s=S, seed=7)
        person(c, spec(ex, no_legs=True, cup_lift=lift, **over), random.Random(3))
        BODY[key] = c.img
    return BODY[key]


def legs_img(phase, amp, hop):
    c = Char((CW, CH), cx=FX, gy=FY, s=S, seed=int(phase * 10) % 97)
    bob = 22 * abs(math.sin(phase)) * amp
    hip = -370 - bob - hop
    for side in (-1, 1):
        ph = phase + (0 if side < 0 else math.pi)
        up = max(0, math.sin(ph)) * amp
        fx_, fy_ = side * (80 + 14 * up), -hop - 80 * up
        knee = (side * (90 + 55 * up), (hip + fy_) / 2 - 25 * up)
        c.part(limb([(side * 60, hip + 10), knee, (fx_, fy_ - 18)], [84, 66, 56]), PANT, shade=.3)
        c.part(ellipse(fx_ + side * 18, fy_ - 4, 90, 36, side * .25 * up), SHOE, shade=.3)
        c.ink([(fx_ + side * 18 - 80, fy_ + 6), (fx_ + side * 18 + 80, fy_ + 10)], 6)
    return c.img, bob


def toma_sprite(t):
    b = beat(t)
    phase = math.pi * STEP_HZ * t_walk(t)
    legs, bob = legs_img(phase, b['walk'], b['hop'])
    body = body_img(b['ex'], b['over'], b['lift'])
    sway = -4.0 * math.sin(phase) * b['walk']
    pivot = (FX, FY - (370 + bob + b['hop']) * S)
    body = body.transform(body.size, Image.AFFINE, (1, 0, 0, 0, 1, (bob + b['hop']) * S), resample=Image.BICUBIC)  # ride the bob
    body = body.rotate(sway + b['lean'], resample=Image.BICUBIC, center=pivot)
    im = legs.copy(); im.alpha_composite(body)
    if b['sq'] != 1:                   # squash/stretch about the feet
        w, h = int(CW / b['sq']), int(CH * b['sq'])
        sc = im.resize((w, h), Image.BICUBIC)
        im = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        im.alpha_composite(sc.crop((max(0, (w - CW) // 2), max(0, h - CH), max(0, (w - CW) // 2) + min(w, CW), h)),
                           (max(0, (CW - w) // 2), max(0, CH - h)))
    im = rim(im, 9, -9, (255, 226, 180, 235), 1.2)
    bb = im.getbbox()
    return im.crop(bb), (FX - bb[0] + b['shake'], FY - bb[1]), b


# walking distance only accrues while walking (so he stops for the gag)
_TS = np.linspace(0, DUR, 2000)
_W = np.array([beat(x)['walk'] for x in _TS])
_D = np.concatenate([[0], np.cumsum((_W[1:] + _W[:-1]) / 2 * np.diff(_TS))])


def t_walk(t):
    return float(np.interp(t, _TS, _D))


SPEED = 1.0                            # m/s while fully walking
Z0 = 7.5


def frame(i):
    t = i / FPS
    tq = math.floor(t * 15) / 15       # limbs + face on twos
    zt = Z0 - SPEED * t_walk(t)        # world position stays smooth (camera too)
    xt = .15
    cam_pos = np.array([xt - .5 + .25 * math.sin(t * .6), 1.55, zt - 3.2 + .25 * math.sin(t * .5)])
    cam = sw.camera(cam_pos, np.array([xt * .5, 2.2, zt + 30]))
    cb, zb = sw.render(cam)
    img = Image.fromarray((np.clip(cb, 0, 1) * 255).astype(np.uint8)).resize((sw.W, sw.H), Image.BICUBIC).convert("RGBA")
    zfull = np.asarray(Image.fromarray(zb).resize((sw.W, sw.H), Image.NEAREST))
    ov = Char((sw.W, sw.H))
    for a, b in sw.CABLES:
        pts = []
        for u in np.linspace(0, 1, 24):
            p = a + (b - a) * u - np.array([0, (1.2 if a[1] < 6 else .9) * math.sin(math.pi * u), 0])
            v = sw.to_view(p[None], cam)[0]
            if v[2] > sw.NEAR:
                pts.append(sw.proj_full(v))
        if len(pts) > 1:
            ov.ink(pts, 4)
    spr, (ax, ay), b = toma_sprite(tq)
    v = sw.to_view(np.array([[xt, 0, zt]]), cam)[0]
    k = ((sw.W / sw.RW) * sw.FPX / 714 / v[2]) / S * sw.CHAR_BOOST
    shrink = 1 - .35 * b['hop'] / 140                                    # blob shadow shrinks when he leaves the ground
    ring = sw.to_view(np.array([[xt + .62 * shrink * math.cos(a), .02, zt + .48 * shrink * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 20)]), cam)
    ImageDraw.Draw(ov.img).polygon([sw.proj_full(q) for q in ring], fill=(30, 20, 30, 120))
    img.alpha_composite(ov.img)
    sp = spr.resize((max(1, int(spr.width * k)), max(1, int(spr.height * k))), Image.LANCZOS)
    X, Y = sw.proj_full(v)
    X, Y = int(X - ax * k), int(Y - ay * k)
    a = np.array(sp)
    x0, y0 = max(X, 0), max(Y, 0); x1, y1 = min(X + sp.width, sw.W), min(Y + sp.height, sw.H)
    a = a[y0 - Y:y1 - Y, x0 - X:x1 - X].copy()
    a[..., 3] = np.where(zfull[y0:y1, x0:x1] < v[2] - .4, 0, a[..., 3])
    img.alpha_composite(Image.fromarray(a), (x0, y0))
    return shader(sw.grade(img.convert("RGB"), i))


# ---------- light post shader: all C-speed PIL ops on tables built once ----------
from PIL import ImageChops
_r = np.random.default_rng(5)
_paper = Image.fromarray((_r.random((sw.H // 8, sw.W // 8)) * 255).astype(np.uint8)).resize((sw.W, sw.H), Image.BICUBIC)
PAPER = Image.merge("RGB", [_paper.point(lambda v: int(240 + 15 * v / 255))] * 3)          # soft paper tooth (multiply)
_l = [v / 255 for v in range(256)]
SPLIT = ([int(min(255, max(0, v - (1 - l) * 10 + l * 12))) for v, l in zip(range(256), _l)] +
         [int(min(255, max(0, v + 4))) for v in range(256)] +
         [int(min(255, max(0, v + (1 - l) * 14 - l * 10))) for v, l in zip(range(256), _l)])    # teal shadows, warm highlights
BRIGHT = [int(v * .45 * min(1, max(0, (v - 170) / 60))) for v in range(256)] * 3             # what blooms, pre-scaled


def shader(im):
    im = im.point(SPLIT)
    glow = im.reduce(4).point(BRIGHT).filter(ImageFilter.GaussianBlur(6)).resize(im.size, Image.BILINEAR)  # bloom at 1/4 res
    return ImageChops.add(ImageChops.multiply(im, PAPER), glow)


if __name__ == "__main__":
    _g = sw.grade(Image.new('RGB', (sw.W, sw.H)), 0); t_s = time.time()
    for _ in range(5): shader(_g)
    print(f'shader: {(time.time() - t_s) / 5 * 1000:.0f} ms/frame')
    t0 = time.time(); f = frame(int(3.1 * FPS)); per = time.time() - t0
    f.save(os.path.join(OUT, "walk_test_hot.png"))
    frame(int(1.0 * FPS)).save(os.path.join(OUT, "walk_test_walk.png"))
    frame(int(2.7 * FPS)).save(os.path.join(OUT, "walk_test_sip.png"))
    print(f"frame: {per:.2f}s  -> {NF} frames, estimate ~{per * NF / 4 * 1.2:.0f}s on 4 cores")
    if "--video" in sys.argv:
        from multiprocessing import Pool
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{sw.W}x{sw.H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                               os.path.join(OUT, "walk_test.mp4")], stdin=subprocess.PIPE)
        t1 = time.time()
        with Pool(4) as pool:
            for im in pool.imap(frame, range(NF)):
                ff.stdin.write(im.tobytes())
        ff.stdin.close(); ff.wait()
        print(f"video: {NF} frames in {time.time() - t1:.1f}s")
