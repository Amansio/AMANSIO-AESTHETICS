"""Real 3D world built the Super Mario 64 way, characters stay 2D.
- low-poly meshes, ONE small tiled texture per triangle, colour/light baked into vertices (Gouraud)
- trees = billboards that turn to face the camera (alpha-tested flat pictures)
- sky = a panorama sampled only where the camera looks; distance fog; round blob shadows
- world rasterised at half res (N64-style), 2D cast composited crisp at full res with depth test
usage: python3 n64_world.py OUTDIR [--video]"""
import math, random, sys, os, time, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scribble_lib import Char, rim, bumps, ellipse, limb, INK
from cast import CAST, person

W, H = 1080, 1920
RW, RH = W // 2, H // 2
FPX = (RW / 2) / math.tan(math.radians(30))          # 60 deg horizontal FOV
NEAR = .1
SUN = np.array([-.4, .75, -.55]); SUN /= np.linalg.norm(SUN)
FOG = np.array([196, 232, 255], np.float32) / 255
FOG0, FOG1 = 45., 420.
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
rng = random.Random(64)


# ================= textures: tiny tiles, drawn once =================
def tex_from(img):
    return np.asarray(img.convert("RGBA"), np.float32) / 255


def tile(size, base, draw):
    im = Image.new("RGBA", size, base + (255,)); draw(ImageDraw.Draw(im)); return tex_from(im)


def _grass(d):
    r = random.Random(1)
    for _ in range(7):
        x, y = r.randint(6, 58), r.randint(10, 60)
        d.line([(x, y), (x - 3, y - 9)], fill=(70, 160, 60, 255), width=2)
        d.line([(x + 4, y), (x + 6, y - 8)], fill=(70, 160, 60, 255), width=2)


def _path(d):
    for x, y, rx in ((16, 14, 13), (46, 34, 15), (14, 50, 11), (52, 6, 9)):
        d.ellipse([x - rx, y - rx * .7, x + rx, y + rx * .7], fill=(214, 182, 128, 255), outline=(60, 40, 40, 255), width=2)


def _brick(d):
    for y in (0, 16, 32, 48):
        d.line([(0, y), (64, y)], fill=(150, 128, 128, 255), width=2)
        for x in ((0, 32) if y % 32 == 0 else (16, 48)):
            d.line([(x, y), (x, y + 16)], fill=(150, 128, 128, 255), width=2)


def _roof(d):
    for y in range(0, 64, 12):
        for x in range(-6 if y % 24 else 0, 64, 12):
            d.arc([x, y - 6, x + 12, y + 6], 0, 180, fill=(140, 30, 40, 255), width=2)


TEX = {'grass': tile((64, 64), (112, 204, 82), _grass), 'path': tile((64, 64), (236, 208, 150), _path),
       'brick': tile((64, 64), (226, 214, 200), _brick), 'roof': tile((64, 64), (226, 72, 80), _roof),
       'white': np.ones((2, 2, 4), np.float32)}


def sprite_tex(size, draw, w):
    c = Char(size); draw(c)
    im = c.img.crop(c.img.getbbox())
    return tex_from(im.resize((w, int(im.height * w / im.width)), Image.LANCZOS))


def _tree(c):
    c.part(limb([(300, 800), (292, 600), (305, 430)], [80, 60, 48]), (140, 86, 50, 255), shade=.35, lw=12)
    c.part(bumps(300, 300, 250, 225, n=9, seed=1, amt=.17), (82, 190, 92, 255), shade=.32, lw=13)
    c.part(bumps(250, 240, 90, 70, n=5, seed=2, amt=.2), (140, 222, 120, 255), shade=0, ink=False)


def _pine(c):
    c.part(limb([(200, 820), (200, 640)], [50, 44]), (130, 80, 50, 255), shade=.3, lw=10)
    for k in range(3):
        y = 640 - k * 170
        c.part([(200 - 190 + k * 40, y), (200, y - 260 + k * 20), (200 + 190 - k * 40, y)], (40, 150, 110, 255), smooth=1, shade=.3, lw=12)


def _bush(c):
    c.part(bumps(220, 160, 200, 100, n=7, seed=3, amt=.3), (60, 170, 80, 255), shade=.3, lw=11)
    for k in range(6):
        c.dot(90 + k * 50, 120 + (k % 2) * 40, 11, [(255, 90, 110, 255), (255, 230, 80, 255), (255, 255, 255, 255)][k % 3])


TEX['tree'] = sprite_tex((600, 860), _tree, 160)
TEX['pine'] = sprite_tex((420, 860), _pine, 120)
TEX['bush'] = sprite_tex((460, 280), _bush, 140)
TEXL = list(TEX)                                     # texture id <-> name
TID = {k: i for i, k in enumerate(TEXL)}


# ================= world =================
CASTLE = np.array([0., 0., 46.])


def height(x, z):
    r = np.hypot(x - CASTLE[0], z - CASTLE[2])
    plateau = 7 * np.clip((30 - r) / 20, 0, 1) ** 2 * (3 - 2 * np.clip((30 - r) / 20, 0, 1))
    side = 5 * np.exp(-((x + 30) ** 2 + (z - 18) ** 2) / 160) + 4 * np.exp(-((x - 32) ** 2 + (z - 10) ** 2) / 140)
    return .6 * np.sin(x * .2) * np.cos(z * .17) + plateau + side


TRIS = []   # each: dict(P=(3,3) world, uv=(3,2), col=(3,3), tex, gid, alpha)


def lam(n):
    return .5 + .62 * max(0., float(np.dot(n, SUN)))


def add_tri(P, uv, col, tex, gid, alpha=False):
    TRIS.append((np.array(P, np.float64), np.array(uv, np.float64), np.array(col, np.float64), TID[tex], gid, alpha))


def add_quad(a, b, c, d, uvs, col, tex, gid):
    add_tri([a, b, c], uvs[:3], [col] * 3, tex, gid)
    add_tri([a, c, d], [uvs[0], uvs[2], uvs[3]], [col] * 3, tex, gid)


# terrain: one 64px grass tile repeated every 2 m, vertex-lit
N, X0, X1, Z0, Z1 = 44, -66., 66., -24., 110.
gx, gz = np.meshgrid(np.linspace(X0, X1, N), np.linspace(Z0, Z1, N))
gy = height(gx, gz)
dzx = np.gradient(gy, gx[0], axis=1); dzz = np.gradient(gy, gz[:, 0], axis=0)
nrm = np.dstack([-dzx, np.ones_like(gy), -dzz]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
patch = np.array(Image.fromarray((np.random.default_rng(3).random((8, 8)) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32) / 255
for i in range(N - 1):
    for j in range(N - 1):
        idx = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
        P = [(gx[a], gy[a], gz[a]) for a in idx]
        uv = [(gx[a] / 1.3, gz[a] / 1.3) for a in idx]
        col = [np.array([1, 1, 1]) * lam(nrm[a]) * (.85 + .25 * patch[a]) for a in idx]  # N64: variation via vertex colour
        add_tri([P[0], P[1], P[2]], uv[:3], col[:3], 'grass', 1)
        add_tri([P[0], P[2], P[3]], [uv[0], uv[2], uv[3]], [col[0], col[2], col[3]], 'grass', 1)

# winding path (its own strip, nudged above the grass)
zs = np.arange(-22, 33, 1.5)
for k in range(len(zs) - 1):
    q = []
    for z in (zs[k], zs[k + 1]):
        x = 2.4 * math.sin(z * .09)
        for s in (-1, 1):
            xx = x + s * 1.35
            q.append((xx, float(height(xx, z)) + .14, z))
    a, b, c, d = q[0], q[1], q[3], q[2]
    add_quad(a, b, c, d, [(0, a[2] / 1.4), (2, b[2] / 1.4), (2, c[2] / 1.4), (0, d[2] / 1.4)], (lam(np.array([0, 1, 0])),) * 3, 'path', 2)


def box(c, sz, tex, gid, tile_m=1.5, tint=(1, 1, 1)):
    cx, cy, cz = c; sx, sy, sz_ = sz
    v = lambda dx, dy, dz: (cx + dx * sx / 2, cy + dy * sy, cz + dz * sz_ / 2)
    faces = [((0, 0, -1), [v(-1, 0, -1), v(-1, 1, -1), v(1, 1, -1), v(1, 0, -1)], sx), ((0, 0, 1), [v(1, 0, 1), v(1, 1, 1), v(-1, 1, 1), v(-1, 0, 1)], sx),
             ((-1, 0, 0), [v(-1, 0, 1), v(-1, 1, 1), v(-1, 1, -1), v(-1, 0, -1)], sz_), ((1, 0, 0), [v(1, 0, -1), v(1, 1, -1), v(1, 1, 1), v(1, 0, 1)], sz_),
             ((0, 1, 0), [v(-1, 1, -1), v(-1, 1, 1), v(1, 1, 1), v(1, 1, -1)], sx)]
    for n, q, wdt in faces:
        col = np.array(tint) * lam(np.array(n, float))
        u1, v1 = wdt / tile_m, (sy if n[1] == 0 else sz_) / tile_m
        add_quad(*q, [(0, v1), (0, 0), (u1, 0), (u1, v1)], col, tex, gid)


def prism(c, r, hgt, sides, tex, gid, tile_m=1.5):
    cx, cy, cz = c
    for k in range(sides):
        a0, a1 = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
        p0, p1 = (cx + r * math.sin(a0), cz - r * math.cos(a0)), (cx + r * math.sin(a1), cz - r * math.cos(a1))
        am = (a0 + a1) / 2
        n = np.array([math.sin(am), 0, -math.cos(am)])
        w_ = 2 * r * math.sin(math.pi / sides) / tile_m
        add_quad((p0[0], cy, p0[1]), (p0[0], cy + hgt, p0[1]), (p1[0], cy + hgt, p1[1]), (p1[0], cy, p1[1]),
                 [(0, hgt / tile_m), (0, 0), (w_, 0), (w_, hgt / tile_m)], lam(n) * np.ones(3), tex, gid)


def cone(c, r, hgt, sides, tex, gid, apex_col=None):
    cx, cy, cz = c
    for k in range(sides):
        a0, a1 = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
        am = (a0 + a1) / 2
        n = np.array([math.sin(am), r / hgt, -math.cos(am)]); n /= np.linalg.norm(n)
        cl = lam(n) * np.ones(3)
        ap = cl if apex_col is None else np.array(apex_col)
        add_tri([(cx + r * math.sin(a0), cy, cz - r * math.cos(a0)), (cx, cy + hgt, cz), (cx + r * math.sin(a1), cy, cz - r * math.cos(a1))],
                [(0, 2), (.5, 0), (1, 2)], [cl, ap, cl], tex, gid)


# castle on the plateau: boxes + 8-sided towers, brick & roof tiles
cb = float(height(CASTLE[0], CASTLE[2])) - .5
box((0, cb, 46), (14, 9, 9), 'brick', 10)
box((0, cb, 47), (7, 14, 6), 'brick', 11)
for k in range(8):
    box((-6.3 + k * 1.8, cb + 9, 41.6), (1, 1, .6), 'brick', 12)
box((0, cb, 41.4), (3.2, 4.2, .3), 'path', 13, tint=(.55, .38, .3))          # door
for gid, (x, z, r, hh) in enumerate(((-8, 42, 2.2, 12), (8, 42, 2.2, 12), (-8, 50, 2, 11), (8, 50, 2, 11)), 20):
    prism((x, cb, z), r, hh, 8, 'brick', gid)
    cone((x, cb + hh, z), r + .6, 5, 8, 'roof', gid + 10)
cone((0, cb + 14, 47), 4.3, 7, 8, 'roof', 40)

# far mountains: untextured, vertex colours with white peaks (Gouraud does the snow gradient)
for k in range(11):
    a = math.radians(-75 + k * 15)
    d = rng.uniform(150, 185)
    x, z = CASTLE[0] + d * math.sin(a), CASTLE[2] + d * math.cos(a) * .8 + 40
    cone((x, -2, z), rng.uniform(30, 45), rng.uniform(45, 70), 7, 'white', 50 + k, apex_col=(1.05, 1.05, 1.1))
    for t in TRIS[-7:]:
        t[2][0] = t[2][0] * np.array([.5, .58, .9]); t[2][2] = t[2][2] * np.array([.5, .58, .9])

# fence: one post box repeated along the path
for z in np.arange(-20, 8, 2.2):
    x = 2.4 * math.sin(z * .09) - 2.6
    box((x, float(height(x, z)) - .1, z), (.25, 1.1, .25), 'path', 60, tile_m=.5, tint=(.9, .62, .4))

# billboards (trees/bushes): anchor + size; re-oriented to the camera every frame
BILL = []
while len(BILL) < 46:
    x, z = rng.uniform(-50, 50), rng.uniform(-14, 75)
    if abs(x - 2.4 * math.sin(z * .09)) < 4.5 or math.hypot(x - CASTLE[0], z - CASTLE[2]) < 15 or (abs(x) < 7 and z < 2):
        continue
    kind = rng.choice(['tree', 'tree', 'pine', 'bush'])
    s = {'tree': 5.5, 'pine': 6.5, 'bush': 1.6}[kind] * rng.uniform(.8, 1.2)
    BILL.append((np.array([x, float(height(x, z)) - .05, z]), kind, s))

# pre-pack static triangles into arrays (allocate once)
SP = np.array([t[0] for t in TRIS]); SUV = np.array([t[1] for t in TRIS]); SCOL = np.array([t[2] for t in TRIS])
STEX = np.array([t[3] for t in TRIS]); SGID = np.array([t[4] for t in TRIS])

# ================= sky panorama: only the slice the camera faces is ever sampled =================
PW, PH = 3600, 1100            # 360 deg x (-10..+75 deg)
EL0, EL1 = math.radians(-10), math.radians(75)
pan = np.zeros((PH, PW, 3), np.float32)
el = np.linspace(EL1, EL0, PH)[:, None]
t = np.clip(el / math.radians(60), 0, 1)
pan[:] = (np.array([196, 232, 255])[None, None] * (1 - t[..., None]) + np.array([64, 140, 236])[None, None] * t[..., None])
skyimg = Image.fromarray(pan.astype(np.uint8)).convert("RGBA")
c = Char((PW, PH))
for x, y, s in ((300, 700, 1), (900, 520, .8), (1500, 760, .7), (1850, 600, 1.1), (2400, 680, .9), (3100, 560, 1), (3400, 780, .6)):
    c.part(bumps(x, y, 150 * s, 52 * s, n=6, seed=x, amt=.45), (255, 255, 255, 255), shade=.22, lw=9)
sx_ = 1450
for k in range(12):
    a = k * math.pi / 6
    c.part([(sx_ + 110 * math.cos(a - .12), 330 + 110 * math.sin(a - .12)), (sx_ + 170 * math.cos(a), 330 + 170 * math.sin(a)),
            (sx_ + 110 * math.cos(a + .12), 330 + 110 * math.sin(a + .12))], (255, 214, 70, 255), smooth=0, shade=0, lw=6)
c.part(ellipse(sx_, 330, 95, 95, n=48), (255, 232, 90, 255), shade=.08, lw=9)
skyimg.alpha_composite(c.img)
SKY = np.asarray(skyimg.convert("RGB"), np.float32) / 255


# ================= cast: 2D sprites, never turned into 3D =================
def cast_sprite(name, flip):
    c = Char((900, 1500), cx=450, gy=1420, s=.6, flip=flip, seed=len(name))
    person(c, CAST[name], random.Random(len(name)))
    c.img = rim(c.img, 8, -8, (255, 244, 200, 235), 1.2)
    bb = c.img.getbbox()
    return c.img.crop(bb), (450 - bb[0], 1420 - bb[1])


CAST_POS = [('Toma (protagonist)', .4, -6.6, 1), ('Pip', 2.6, -4.6, -1), ('Momo', -2.7, -4.2, 1),
            ('Bruno', 3.6, -1.0, -1), ('Nana Ilinca', -3.4, .5, 1), ('Vera', 1.4, 3.5, -1)]
CSPR = {n: cast_sprite(n, f) for n, _, _, f in CAST_POS}


# ================= rasteriser =================
def camera(pos, tgt):
    f = tgt - pos; f /= np.linalg.norm(f)
    r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r)
    u = np.cross(f, r)
    return pos, r, u, f


def to_view(P, cam):
    pos, r, u, f = cam
    d = P - pos
    return np.stack([d @ r, d @ u, d @ f], -1)


def clip_near(V, A):
    """Sutherland-Hodgman against z=NEAR. V: (3,3) view verts, A: (3,k) attrs -> list of (V,A) triangles."""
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
    return (tex[Y0, X0] * (1 - fx) * (1 - fy) + tex[Y0, X1] * fx * (1 - fy) + tex[Y1, X0] * (1 - fx) * fy + tex[Y1, X1] * fx * fy)


def raster(V, A, tex, gid, alpha, zb, cb, ib):
    """V: view verts (3,3). A: attrs (3,5)=u,v,r,g,b. Perspective-correct, z-buffered."""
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
    t = sample(TEX[TEXL[tex]], att[:, 0], att[:, 1], not alpha)
    if alpha:  # alpha test, like the N64 cutout trees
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
    keep = (Vall[:, :, 2].max(1) > NEAR) & (Vall[:, :, 2].min(1) < 400)
    # cull triangles fully outside the side frustum planes
    sx_all = Vall[:, :, 0] / np.maximum(Vall[:, :, 2], NEAR)
    keep &= ~((sx_all > RW / 2 / FPX * 1.05).all(1) | (sx_all < -RW / 2 / FPX * 1.05).all(1))
    for i in np.nonzero(keep)[0]:
        V = Vall[i]
        A = np.hstack([SUV[i], SCOL[i]])
        if (V[:, 2] < NEAR).any():
            for v_, a_ in clip_near(V, A):
                raster(v_, a_, STEX[i], SGID[i], False, zb, cb, ib)
        else:
            raster(V, A, STEX[i], SGID[i], False, zb, cb, ib)
    # billboards: rebuilt to face the camera each frame (cylindrical, like N64 trees)
    pos, r, u, f = cam
    rr = np.array([r[0], 0, r[2]]); rr /= np.linalg.norm(rr)
    for k, (P, kind, s) in enumerate(BILL):
        tx = TEX[kind]
        wdt = s * tx.shape[1] / tx.shape[0]
        a, b = P - rr * wdt / 2, P + rr * wdt / 2
        up = np.array([0, s, 0])
        Q = to_view(np.array([a, a + up, b + up, b]), cam)
        if Q[:, 2].min() < NEAR:
            continue
        c1 = [1, 1, 1]
        raster(Q[[0, 1, 2]], np.array([[0, 1, *c1], [0, 0, *c1], [1, 0, *c1]]), TID[kind], 100 + k, True, zb, cb, ib)
        raster(Q[[0, 2, 3]], np.array([[0, 1, *c1], [1, 0, *c1], [1, 1, *c1]]), TID[kind], 100 + k, True, zb, cb, ib)
    # sky: sample the panorama only where nothing was drawn
    sky = ~np.isfinite(zb)
    yaw = math.atan2(f[0], f[2]); pitch = math.asin(f[1])
    ys, xs = np.nonzero(sky)
    az = yaw + np.arctan((xs + .5 - RW / 2) / FPX)
    elv = pitch + np.arctan((RH / 2 - ys - .5) / FPX)
    pu = ((az / (2 * math.pi)) % 1 * PW).astype(int) % PW
    pv = np.clip(((EL1 - elv) / (EL1 - EL0) * PH).astype(int), 0, PH - 1)
    cb[ys, xs] = SKY[pv, pu]
    # distance fog (N64 RDP blender did this per pixel)
    fz = np.clip((np.where(sky, 0, zb) - FOG0) / (FOG1 - FOG0), 0, 1)[..., None]
    cb = cb * (1 - fz * .85) + FOG * fz * .85
    # toon ink: object-id or depth breaks -> outline (ties the 3D set to the drawn cast)
    zf = np.where(sky, 1e4, zb)
    e = np.zeros((RH, RW), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a_, b_ = ib[:RH - dy, :RW - dx], ib[dy:, dx:]
        za, zb2 = zf[:RH - dy, :RW - dx], zf[dy:, dx:]
        brk = ((a_ != b_) & ~((a_ == 1) & (b_ == 2) | (a_ == 2) & (b_ == 1)) & (a_ < 100) & (b_ < 100)) | (np.maximum(za, zb2) / np.minimum(za, zb2) > 1.25)
        e[:RH - dy, :RW - dx] |= brk
    e[1:, :] |= e[:-1, :]; e[:, 1:] |= e[:, :-1]  # 2px ink at render res
    ink = (e * (1 - fz[..., 0] * .9))[..., None]
    cb = cb * (1 - ink * .85) + np.array([30, 20, 32]) / 255 * ink * .85
    return cb, zb


def frame(campos, tgt):
    cam = camera(np.array(campos, float), np.array(tgt, float))
    cb, zb = render(cam)
    img = Image.fromarray((np.clip(cb, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).convert("RGBA")
    zfull = np.asarray(Image.fromarray(zb).resize((W, H), Image.NEAREST))
    pos, r, u, f = cam
    # blob shadows (Mario 64 style), then 2D cast with a per-sprite depth test
    order = sorted(CAST_POS, key=lambda p: -to_view(np.array([[p[1], 0, p[2]]]), cam)[0, 2])
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for name, x, z, _ in order:
        g = float(height(x, z))
        ring = to_view(np.array([[x + .55 * math.cos(a), g + .05, z + .4 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 20)]), cam)
        if ring[:, 2].min() < NEAR:
            continue
        d.polygon([(2 * (RW / 2 + FPX * v[0] / v[2]), 2 * (RH / 2 - FPX * v[1] / v[2])) for v in ring], fill=(20, 40, 20, 110))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(4)))
    for name, x, z, _ in order:
        g = float(height(x, z))
        v = to_view(np.array([[x, g, z]]), cam)[0]
        if v[2] < NEAR:
            continue
        spr, (fx, fy) = CSPR[name]
        k = (2 * FPX / 714 / v[2]) / .6                # local units -> pixels at this depth
        sp = spr.resize((max(1, int(spr.width * k)), max(1, int(spr.height * k))), Image.LANCZOS)
        X, Y = 2 * (RW / 2 + FPX * v[0] / v[2]) - fx * k, 2 * (RH / 2 - FPX * v[1] / v[2]) - fy * k
        X, Y = int(X), int(Y)
        a = np.array(sp)
        x0, y0 = max(X, 0), max(Y, 0); x1, y1 = min(X + sp.width, W), min(Y + sp.height, H)
        if x1 <= x0 or y1 <= y0:
            continue
        a = a[y0 - Y:y1 - Y, x0 - X:x1 - X].copy()
        a[..., 3] = np.where(zfull[y0:y1, x0:x1] < v[2] - .3, 0, a[..., 3])   # hidden behind nearer world geometry
        layer.alpha_composite(Image.fromarray(a), (x0, y0))
    img = Image.alpha_composite(img, layer)
    return img.convert("RGB")


YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1 - .3 * (((XX - W / 2) / (W * .8)) ** 2 + ((YY - H * .55) / (H * .7)) ** 2), .6, 1)[..., None]


def grade(im, i=0):
    a = np.asarray(im, np.float32) * VIG + np.random.default_rng(i % 3).normal(0, 3, (H, W, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


TOMA = np.array([.4, float(height(.4, -6.6)), -6.6])


def shot(p):
    """Lakitu-style orbit around Toma, always looking up the path to the castle."""
    a = math.radians(-22 + 44 * p)
    pos = TOMA + np.array([4.6 * math.sin(a), 2.2, -4.6 * math.cos(a)])
    return pos, np.array([-.6, 4.5, 30])


if __name__ == "__main__":
    print(f"triangles: {len(TRIS)}  billboards: {len(BILL)}")
    t0 = time.time()
    still = grade(frame(*shot(.5)))
    per = time.time() - t0
    assert still.size == (W, H)
    still.save(os.path.join(OUT, "n64_world.png"))
    print(f"frame: {per:.2f}s")
    if "--video" in sys.argv:
        from multiprocessing import Pool
        N = 90
        print(f"rendering {N} frames on 4 cores, estimate ~{per * N / 4 + 5:.0f}s")

        def job(i):
            e = i / (N - 1)
            return grade(frame(*shot(e * e * (3 - 2 * e))), i).tobytes()
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                               os.path.join(OUT, "n64_world_orbit.mp4")], stdin=subprocess.PIPE)
        t1 = time.time()
        with Pool(4) as pool:
            for b in pool.imap(job, range(N)):
                ff.stdin.write(b)
        ff.stdin.close(); ff.wait()
        print(f"video: {N} frames in {time.time() - t1:.1f}s")
