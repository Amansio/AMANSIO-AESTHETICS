"""Scribble Folk cast: one parametric body (local space: feet at 0,0; up is -y) + 6 characters."""
import math, random
import numpy as np
from PIL import ImageFont
from scribble_lib import INK, mix, ellipse, limb, bumps

FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 40)

WHITE = (252, 248, 238, 255)

BASE = dict(L=370, T=340, sw=130, hw=115, belly=0, hr=215, head_w=1.0, lean=0, hem=40, tilt=0,
            legw=1.0, armw=1.0, shoe=1.0, neckw=1.0, neck=0, stance='stand', top='tee', skirt=None,
            hair='mop', eyes=(.34, .21), lid=False, brows='tired', nose='bulb', mouth='crooked', look=(.25, .2),
            armL='down', armR='down', extras=(), balloon=(230, 60, 80), cap=(220, 60, 60),
            eye_scale=1.0, pupil=1.0, eye_mode='open', tint=0.0, tint_col=(235, 70, 60), fx=(), no_legs=False, cup_lift=0.0, mouth_scale=1.0, brow_amp=1.0, fx_scale=1.0, armL_free=(10, 0), armR_free=(10, 0),
            SKIN=(240, 196, 158), TOP=(214, 120, 52), PANT=(58, 64, 92), SHOE=(232, 230, 220), HAIR=(58, 36, 32))


def person(c, spec, rng=None):
    g = dict(BASE); g.update(spec)
    rng = rng or random.Random(7)
    a = lambda k: tuple(g[k]) + (255,)
    SK, TOP, PANT, SHOE, HAIR = a('SKIN'), a('TOP'), a('PANT'), a('SHOE'), a('HAIR')
    L, Tl, sw, hw, hr, hx = g['L'], g['T'], g['sw'], g['hw'], g['hr'], g['lean']
    hip = -L; sh = hip - Tl; hy = sh - hr * 1.12 + g['neck']
    ex = tuple(g['extras']) + tuple(g['fx'])
    fxs = ex
    SKH = mix(SK, g['tint_col'], g['tint']) if g['tint'] else SK
    bare = g['top'] == 'tank'

    # ---- back hair
    if g['hair'] == 'long':
        c.part([(hx - hr * 1.15, hy - hr * .3), (hx, hy - hr * 1.12), (hx + hr * 1.15, hy - hr * .3), (hx + hr * 1.22, sh + 150),
                (hx + hr * .6, sh + 185), (hx - hr * .6, sh + 180), (hx - hr * 1.22, sh + 160)], HAIR, smooth=2, lw=10, shade=.2)

    # ---- legs + shoes
    lwid = [v * g['legw'] for v in (96, 74, 64)]
    if g['stance'] == 'relaxed':
        legs = [[(-70, hip + 10), (-78, hip * .5), (-90, -20)], [(70, hip + 10), (125, hip * .48), (160, -30)]]
        shoes = [(-105, -4, -.04), (185, -16, .12)]
    else:
        legs = [[(-62, hip + 10), (-70, hip * .5), (-78, -20)], [(62, hip + 10), (70, hip * .5), (78, -20)]]
        shoes = [(-98, -4, -.05), (98, -4, .05)]
    for lg in ([] if g['no_legs'] else legs):
        c.part(limb(lg, lwid), SK if g['skirt'] else PANT)
    for x, y, r in ([] if g['no_legs'] else shoes):
        k = g['shoe']
        c.part(ellipse(x, y, 88 * k, 36 * k, r), SHOE)
        c.ink([(x - 78 * k, y + 8), (x + 78 * k, y + 12)], 6)

    if g['skirt']:
        c.part([(-hw * 1.15, hip - 30), (hw * 1.15, hip - 30), (hw * 1.7, hip + g['skirt'][1]), (-hw * 1.7, hip + g['skirt'][1] + 6)],
               tuple(g['skirt'][0]) + (255,), smooth=1, lw=9, shade=.25)
        for k in range(3):  # pleats
            xk = -hw * .6 + k * hw * .6
            c.ink([(xk, hip + 20), (xk * 1.4, hip + g['skirt'][1] - 10)], 4)

    # ---- neck + torso
    c.part(limb([(hx * .5, hy + hr * .7), (0, sh + 20)], [70 * g['neckw'], 76 * g['neckw']]), SK, shade=.25)
    b, hem = g['belly'], g['hem']
    torso = [(-.38 * sw, sh - 15), (-sw, sh + 30 + g['tilt']), (-sw * 1.18, sh + 120), (-(sw * .95 + b), sh + Tl * .74),
             (-(hw * 1.35 + b * .5), hip + hem), (hw * 1.25 + b * .5, hip + hem - 10), (sw * .95 + b, sh + Tl * .72),
             (sw * 1.05, sh + 110), (sw * .88, sh + 12), (.28 * sw, sh - 22)]
    c.part(torso, TOP, smooth=3, lw=10, shade=.28)
    top = g['top']
    if top == 'hoodie':
        c.ink([(-hw * 1.28, hip + hem - 32), (hw * 1.18, hip + hem - 42)], 5)
        c.part(ellipse(-5 + hx * .2, sh - 5, sw * .86, 44, -.05), mix(TOP, (90, 40, 40), .25), shade=0)
        for x0, x1 in ((-32, -45), (20, 32)):
            c.ink([(x0, sh + 20), (x1 + 3, sh + 70), (x1, sh + 120)], 5)
            c.dot(x1, sh + 124, 7, INK)
    elif top in ('coat', 'cardigan'):
        c.ink([(-.3 * sw, sh - 10), (0, sh + Tl * .45), (.3 * sw, sh - 10)], 7)  # lapel V
        for k in range(4 if top == 'coat' else 3):
            c.dot(10, sh + Tl * .5 + k * (Tl * .5 + hem) / 4, 9, INK)
        if top == 'coat':
            c.ink([(-sw * .9, hip - 10), (sw * .9, hip - 18)], 6)  # belt line
    elif top == 'tank':
        for s_ in (-1, 1):
            c.ink([(s_ * sw * .55, sh - 5), (s_ * sw * .6, sh + 90)], 6)
    else:  # tee collar
        c.ink([(-.32 * sw, sh - 12), (0, sh + 40), (.3 * sw, sh - 16)], 6)

    if 'scarf' in ex:
        sc = tuple(g.get('scarf_col', (230, 90, 80))) + (255,)
        c.part(limb([(sw * .35, sh + 5), (sw * .45, sh + 100), (sw * .35, sh + 190)], [50, 46, 40]), sc, shade=.25)
        c.part(ellipse(hx * .3, sh - 10, sw * .85, 42), sc, shade=.2)
        for k in range(3):
            c.ink([(sw * .2 + k * 14, sh + 192), (sw * .2 + k * 14, sh + 215)], 4)

    # ---- arms + hands + props
    u_ = min(max(g['cup_lift'], 0), 1)
    CUP = {'t': u_ * u_ * (3 - 2 * u_), 'ang': 0.0}
    def arm(side, pose):
        sx, sy = side * sw * .9, sh + 38
        o = -side  # toward body centre
        P = {'down':   [(sx, sy), (side * sw * 1.22, sh + Tl * .5), (side * sw * 1.08, hip + 40)],
             'pocket': [(sx, sy), (side * sw * 1.25, sh + Tl * .48), (side * sw * .72, hip - 50)],
             'cup':    [(sx, sy), (sx + side * 68, sy + 162), (sx + side * 12, sy + 272)],
             'wave':   [(sx, sy), (sx + side * 95, sy - 40), (sx + side * 80, sy - 250)],
             'balloon': [(sx, sy), (sx + side * 90, sy - 30), (sx + side * 70, sy - 230)],
             'phone':  [(sx, sy), (sx + side * 40, sy + 200), (side * 25, sy + 115)],
             'cane':   [(sx, sy), (sx + side * 60, sy + 150), (sx + side * 95, hip + 20)],
             'hip':    [(sx, sy), (sx + side * 115, sy + 150), (side * hw * 1.15, hip - 30)]}.get(pose)
        if pose == 'free':  # rig-driven arm: (shoulder, elbow) degrees from hanging straight down, + = away from the body / up
            a1, a2 = g['armL_free' if side < 0 else 'armR_free']
            r1, r2 = math.radians(a1), math.radians(a1 + a2)
            el = (sx + side * 150 * math.sin(r1), sy + 150 * math.cos(r1))
            P = [(sx, sy), el, (el[0] + side * 150 * math.sin(r2), el[1] + 150 * math.cos(r2))]
        if pose == 'cup':
            u = CUP['t']
            mxp, myp = hx + .2 * hr, hy + .74 * hr               # mouth
            ang = -.55 * u * (-side)
            ox, oy = (-side) * 62, -100                          # rim centre relative to wrist, then tilted
            rx_, ry_ = ox * math.cos(ang) - oy * math.sin(ang), ox * math.sin(ang) + oy * math.cos(ang)
            tgt = [(sx, sy), (sx + side * 125, sy + 30), (mxp - rx_ - 10, myp + 30 - ry_)]
            P = [(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u) for a, b in zip(P, tgt)]
            CUP['ang'] = ang
        sleeve = SK if bare else TOP
        aw = [v * g['armw'] for v in (70, 62, 56)]
        if pose == 'cane':
            wx, wy = P[-1]
            c.part(limb([(wx + side * 8, wy - 30), (wx + side * 22, wy + 120), (wx + side * 30, -6)], [18, 16, 16]), (120, 70, 40, 255), shade=.2, lw=6)
            c.ink([(wx + side * 8, wy - 30), (wx + side * 4, wy - 62), (wx - side * 26, wy - 60), (wx - side * 34, wy - 34)], 12)
        c.part(limb(P, aw), sleeve, shade=.3)
        if top == 'tee':  # forearm is skin; redraw from elbow down
            c.part(limb(P[1:], aw[1:]), SK, shade=.3)
            c.part(limb([P[0], ((P[0][0] + P[1][0]) / 2, (P[0][1] + P[1][1]) / 2)], [aw[0] * 1.25, aw[0] * 1.2]), TOP, shade=.3)
        wx, wy = P[-1]
        hk = g['armw']
        if pose == 'down':
            for k in range(3):
                c.part(ellipse(wx + (-18 + k * 18) * hk, wy + 70 * hk, 12 * hk, 26 * hk), SK, shade=.2, lw=6)
            c.part(ellipse(wx, wy + 28 * hk, 44 * hk, 48 * hk), SK, shade=.3)
            c.part(ellipse(wx + o * 40 * hk, wy + 36 * hk, 14 * hk, 26 * hk, .3 * o), SK, shade=.2, lw=6)
        elif pose == 'pocket' and top != 'hoodie':
            c.part([(wx - 55, wy - 30), (wx + 55, wy - 34), (wx + 60, wy + 40), (wx - 60, wy + 44)], mix(TOP, (255, 230, 200), .12), lw=7, shade=.2)
        elif pose == 'cup':
            ang = CUP['ang']
            R = lambda pts: [(wx + (x - wx) * math.cos(ang) - (y - wy) * math.sin(ang), wy + (x - wx) * math.sin(ang) + (y - wy) * math.cos(ang)) for x, y in pts]
            cup = [(wx + o * 12, wy - 82), (wx + o * 112, wy - 82), (wx + o * 100, wy + 52), (wx + o * 24, wy + 52)]
            c.part(R(cup), (240, 236, 226, 255), smooth=0, lw=7, shade=.18)
            c.part(R([(wx + o * 16, wy - 38), (wx + o * 108, wy - 38), (wx + o * 104, wy + 2), (wx + o * 20, wy + 2)]), (150, 90, 60, 255), smooth=0, lw=5, shade=0)
            c.part(R([(wx + o * 4, wy - 100), (wx + o * 120, wy - 100), (wx + o * 116, wy - 78), (wx + o * 8, wy - 78)]), (70, 50, 50, 255), smooth=0, lw=6, shade=0)
            c.part(R(ellipse(wx, wy, 52, 48)), SK, shade=.3)
            for k in range(3):
                c.part(R(ellipse(wx + o * 54, wy - 38 + k * 30, 40, 15, .08 * o)), SK, shade=.22, lw=7)
            c.part(R(ellipse(wx + o * 34, wy - 68, 30, 14, -.5 * o)), SK, shade=.2, lw=7)
            if CUP['t'] < .2:
                for k in range(2):
                    c.ink([(wx + o * (42 + k * 35) + 14 * math.sin(t * 1.3 + k), wy - 110 - t * 26) for t in np.linspace(0, 4, 16)], 5, col=(255, 250, 240, 170))
        elif pose in ('wave', 'balloon'):
            if pose == 'balloon':
                bx, by = wx + side * 50, wy - 430
                c.ink([(wx, wy - 20), (wx + side * 30, wy - 150), (wx + side * 10, wy - 280), (bx, by + 92)], 4)
                c.part(ellipse(bx, by, 72, 88), tuple(g['balloon']) + (255,), shade=.3, lw=8)
                c.part([(bx - 10, by + 86), (bx + 10, by + 86), (bx, by + 102)], tuple(g['balloon']) + (255,), smooth=0, shade=0, lw=5)
                c.part(ellipse(bx + 24, by - 34, 12, 22, .4), (255, 255, 255, 255), shade=0, ink=False)
                c.part(ellipse(wx, wy - 10, 42, 40), SK, shade=.3)
            else:
                for k, ang in enumerate((-125, -100, -75)):
                    r_ = math.radians(ang)
                    c.part(ellipse(wx + 62 * math.cos(r_), wy - 20 + 62 * math.sin(r_), 13, 30, r_ + math.pi / 2), SK, shade=.2, lw=6)
                c.part(ellipse(wx, wy - 18, 46, 46), SK, shade=.3)
                c.part(ellipse(wx + o * 48, wy - 10, 28, 13, -.6 * o), SK, shade=.2, lw=6)
                for k in range(3):  # motion ticks
                    c.ink([(wx + side * 70 + k * side * 8, wy - 80 + k * 30), (wx + side * 95 + k * side * 8, wy - 90 + k * 30)], 5)
        elif pose == 'phone':
            c.part([(wx - 30, wy - 105), (wx + 30, wy - 105), (wx + 30, wy + 5), (wx - 30, wy + 5)], (40, 40, 50, 255), smooth=0, lw=6, shade=0)
            c.part([(wx - 21, wy - 95), (wx + 21, wy - 95), (wx + 21, wy - 5), (wx - 21, wy - 5)], (150, 220, 255, 255), smooth=0, shade=0, ink=False)
            c.part(ellipse(wx, wy + 10, 46, 40), SK, shade=.3)
            c.part(ellipse(wx + o * 40, wy - 30, 13, 26, .2), SK, shade=.2, lw=6)
        elif pose == 'free':  # open cartoon hand pointing along the forearm, fingers fanned
            dx_, dy_ = side * math.sin(r2), math.cos(r2)
            ang = math.atan2(dy_, dx_)
            for k, sp_ in enumerate((-.45, 0, .45)):
                fa = ang + sp_ * .8
                c.part(ellipse(wx + 62 * math.cos(fa), wy + 62 * math.sin(fa), 30, 13, fa), SK, shade=.2, lw=6)
            c.part(ellipse(wx + 22 * dx_, wy + 22 * dy_, 44, 40), SK, shade=.3)
            ta = ang - side * 1.3
            c.part(ellipse(wx + 40 * math.cos(ta), wy + 40 * math.sin(ta), 26, 12, ta), SK, shade=.2, lw=6)
        else:  # fist (cane / hip)
            c.part(ellipse(wx, wy, 44, 42), SK, shade=.3)
            c.ink([(wx - 24, wy - 4), (wx + 22, wy - 8)], 5)

    # pocketed arm first, then the kangaroo pocket over its hand, then the free arm on top
    late = [(s_, p_) for s_, p_ in ((-1, g['armL']), (1, g['armR'])) if p_ == 'cup' and CUP['t'] > .3]
    pocket_done = top != 'hoodie'
    for side, pose in sorted(((-1, g['armL']), (1, g['armR'])), key=lambda p: p[1] != 'pocket'):
        if (side, pose) in late:
            continue
        if not pocket_done and pose != 'pocket':  # the hoodie pocket always exists, under any free arm
            c.part([(-95, hip - 80), (85, hip - 90), (125, hip + 15), (-120, hip + 22)], mix(TOP, (255, 200, 120), .12), lw=7, shade=.2)
            pocket_done = True
        arm(side, pose)
        if pose == 'pocket' and top == 'hoodie':
            c.part([(-95, hip - 80), (85, hip - 90), (125, hip + 15), (-120, hip + 22)], mix(TOP, (255, 200, 120), .12), lw=7, shade=.2)
            pocket_done = True
    if not pocket_done:
        c.part([(-95, hip - 80), (85, hip - 90), (125, hip + 15), (-120, hip + 22)], mix(TOP, (255, 200, 120), .12), lw=7, shade=.2)

    # ---- head
    c.part(ellipse(hx - hr * .95, hy + hr * .21, hr * .19, hr * .26, .2), SKH, shade=.3, lw=8)
    c.ink([(hx - hr, hy + hr * .09), (hx - hr * .93, hy + hr * .21), (hx - hr * .99, hy + hr * .33)], 5)
    if 'earring' in ex:
        c.part(ellipse(hx - hr * .97, hy + hr * .5, 12, 12), (255, 210, 60, 255), shade=0, lw=4)
    if g['hair'] == 'bun':
        c.part(bumps(hx + hr * .1, hy - hr * 1.08, hr * .33, hr * .3, n=5, seed=3, amt=.15), HAIR, shade=.25, lw=9)
    head = []
    for t in np.linspace(0, 2 * math.pi, 70, endpoint=False):
        r = 1 + .05 * math.sin(2 * t + 1) + .03 * math.sin(3 * t + .4)
        head.append((hx + hr * g['head_w'] * r * math.cos(t), hy + hr * .95 * r * math.sin(t) * (1.06 if math.sin(t) > 0 else .95)))
    c.part(head, SKH, smooth=0, lw=10, shade=.18)
    if 'beard' in ex:
        bd = [(hx + hr * 1.02 * math.cos(t), hy + hr * 1.08 * math.sin(t)) for t in np.linspace(math.radians(8), math.radians(172), 24)]
        bd += [(hx - hr * .7, hy + hr * .45), (hx - hr * .2, hy + hr * .58), (hx + hr * .3, hy + hr * .55), (hx + hr * .8, hy + hr * .42)]
        c.part(bd[:24] + [(hx - hr * .95, hy + hr * .2)] + bd[24:][::1][::-1][::-1], HAIR, smooth=1, lw=9, shade=.2)
    if 'stubble' in ex:
        for _ in range(45):
            t, r = rng.uniform(.15, 2.9), rng.uniform(.82, .97)
            c.dot(hx + hr * .93 * r * math.cos(t) + 25, hy + hr * .88 * r * math.sin(t) + 12, 2, (90, 60, 60, 255))

    # ---- face (expression-driven)
    fx = hx + .12 * hr
    eL, eR = g['eyes']
    es = g['eye_scale']
    E = [(fx - eL * hr - .03 * hr, hy + .07 * hr, eL * hr * es), (fx + eR * hr + .2 * hr, hy + .10 * hr, eR * hr * es)]
    em = g['eye_mode']
    lx, ly = g['look']
    for i, (x, y, r) in enumerate(E):
        rr = max(r, .12 * hr)
        if em in ('open', 'squint', 'wide'):
            # lids cut the white instead of painting skin over it (no patches on the shaded side)
            top = y - r * 1.1 if em != 'squint' and not (g['lid'] and i == 0) else y - r * (.05 if em == 'squint' else .28)
            bot = y + r * (1.1 if em != 'squint' else .5)
            c.part([(px_, min(max(py_, top), bot)) for px_, py_ in ellipse(x, y, r, r * 1.1, n=48)], WHITE, smooth=0, shade=0, lw=8)
            pr = max(r * .33 * g['pupil'], 6)
            px_, py_ = x + lx * r * .45, min(max(y + ly * r * .45, top + pr * .9), bot - pr * .9)
            c.dot(px_, py_, pr, INK)
            c.dot(px_ - pr * .35, py_ - pr * .4, max(pr * .3, 3), (255, 255, 255, 255))
            if top > y - r:
                c.ink([(x - r * 1.05, top + r * .02), (x, top - r * .06), (x + r * 1.05, top + r * .02)], 9)
        elif em == 'happy':
            c.ink([(x - rr, y + rr * .25), (x, y - rr * .5), (x + rr, y + rr * .25)], 10)
        elif em == 'shut':
            c.ink([(x - rr, y + rr * .05), (x + rr, y + rr * .12)], 10)
        elif em == 'cry':
            c.ink([(x - rr, y - rr * .15), (x, y + rr * .45), (x + rr, y - rr * .15)], 10)
        elif em == 'x':
            c.ink([(x - rr * .8, y - rr * .8), (x + rr * .8, y + rr * .8)], 10); c.ink([(x + rr * .8, y - rr * .8), (x - rr * .8, y + rr * .8)], 10)
        elif em == 'spiral':
            c.part(ellipse(x, y, rr, rr * 1.1), WHITE, shade=0, lw=7)
            c.ink([(x + rr * (t_ / 12) * .9 * math.cos(t_ * (1 if i else -1)), y + rr * (t_ / 12) * .9 * math.sin(t_)) for t_ in np.linspace(0, 12, 40)], 5)
        elif em == 'heart':
            hp = [(x + rr * 1.1 * 16 * math.sin(a) ** 3 / 16, y - rr * 1.1 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16) for a in np.linspace(0, 2 * math.pi, 30, endpoint=False)]
            c.part(hp, (235, 50, 80, 255), smooth=0, shade=.15, lw=7)
        elif em == 'star':
            sp_ = [(x + rr * (1.2 if k % 2 == 0 else .5) * math.sin(k * math.pi / 5), y - rr * (1.2 if k % 2 == 0 else .5) * math.cos(k * math.pi / 5)) for k in range(10)]
            c.part(sp_, (255, 214, 50, 255), smooth=0, shade=.15, lw=7)
        elif em == 'dots':
            c.dot(x + lx * 8, y + ly * 8, max(.06 * hr, 7), INK)
    if 'glasses' in ex:
        for x, y, r in E:
            R = max(r * 1.3, .2 * hr)
            c.ink(ellipse(x, y, R, R * .95), 7, closed=True)
        (x0, y0, r0), (x1, y1, r1) = E
        c.ink([(x0 + max(r0 * 1.3, .2 * hr), y0), (x1 - max(r1 * 1.3, .2 * hr), y1)], 6)
        c.ink([(x0 - max(r0 * 1.3, .2 * hr), y0), (hx - hr * .93, y0 + 10)], 6)
    br = g['brows']
    for i, (x, y, r) in enumerate(E):
        rb = max(r / es, .14 * hr)
        y = y - (r - r / es) * .9          # brows ride up with bigger eyes
        if br == 'tired':
            pts = [(x - rb * .95, y - rb * .75), (x, y - rb * .7), (x + rb * .8, y - rb * .55)] if i == 0 else \
                  [(x - rb * .93, y - rb * 1.6), (x, y - rb * 2.05), (x + rb * 1.09, y - rb * 1.7)]
        elif br == 'angry':
            pts = [(x - rb, y - rb * 1.35), (x + rb, y - rb * .8)] if i == 0 else [(x - rb, y - rb * .8), (x + rb, y - rb * 1.35)]
        elif br == 'worried':
            pts = [(x - rb, y - rb * 1.0), (x + rb, y - rb * 1.5)] if i == 0 else [(x - rb, y - rb * 1.5), (x + rb, y - rb * 1.0)]
        elif br == 'flat':
            pts = [(x - rb, y - rb * 1.2), (x + rb, y - rb * 1.15)]
        elif br == 'raised':  # one up, one down
            pts = [(x - rb, y - rb * .9), (x + rb, y - rb * .85)] if i == 0 else [(x - rb, y - rb * 1.7), (x, y - rb * 2.1), (x + rb, y - rb * 1.75)]
        elif br == 'high':
            pts = [(x - rb, y - rb * 1.7), (x, y - rb * 2.15), (x + rb, y - rb * 1.7)]
        else:  # happy
            pts = [(x - rb, y - rb * 1.25), (x, y - rb * 1.6), (x + rb, y - rb * 1.25)]
        ba = g['brow_amp']
        c.ink([(px_, y - (y - py_) * ba) for px_, py_ in pts], 13)
    if (br == 'tired' or 'bags' in ex) and em not in ('heart', 'star', 'spiral', 'x'):
        for x, y, r in E:
            rb_ = max(r, .13 * hr)
            c.ink([(x - rb_ * .75, y + rb_ * 1.25), (x, y + rb_ * 1.45), (x + rb_ * .7, y + rb_ * 1.25)], 5)
            c.ink([(x - rb_ * .45, y + rb_ * 1.55), (x + rb_ * .35, y + rb_ * 1.55)], 3)

    n = g['nose']
    if n == 'bulb':
        c.ink([(fx + .04 * hr, hy + .19 * hr), (fx + .08 * hr, hy + .41 * hr)], 6)
        c.part(ellipse(fx + .15 * hr, hy + .47 * hr, .17 * hr, .13 * hr, .2), mix(SKH, (230, 110, 100), .3), shade=.3, lw=8)
    elif n == 'long':
        c.part([(fx + .02 * hr, hy + .1 * hr), (fx + .38 * hr, hy + .5 * hr), (fx + .05 * hr, hy + .54 * hr)], SKH, smooth=0, shade=.3, lw=7)
    else:
        c.part(ellipse(fx + .12 * hr, hy + .45 * hr, .09 * hr, .07 * hr), mix(SKH, (230, 120, 120), .25), shade=.2, lw=6)

    if 'mustache' in ex:
        c.part(bumps(fx + .08 * hr, hy + .62 * hr, .3 * hr, .08 * hr, n=4, seed=1, amt=.2), HAIR, shade=0, lw=6)
    hv = hr * g['mouth_scale']
    m, mx, my, mw = g['mouth'], fx + .08 * hr, hy + .74 * hr, .6 * hv
    MD, TG = (90, 30, 40, 255), (235, 110, 125, 255)
    if m == 'crooked':
        c.ink([(fx - .21 * hv, hy + .735 * hv), (fx + .023 * hv, hy + .77 * hv), (fx + .256 * hv, hy + .735 * hv), (fx + .39 * hv, hy + .8 * hv)], 8)
        c.ink([(fx - .02 * hv, hy + .85 * hv), (fx + .14 * hv, hy + .86 * hv)], 4)
    elif m == 'smile':
        c.ink([(mx - mw / 2, my - .04 * hv), (mx - mw / 4, my + .08 * hv), (mx + mw / 4, my + .08 * hv), (mx + mw / 2, my - .06 * hv)], 8)
    elif m == 'grin':
        c.part([(mx - mw / 2, my - .03 * hv), (mx + mw / 2, my - .05 * hv), (mx + mw / 3, my + .2 * hv), (mx - mw / 3, my + .2 * hv)], MD, smooth=1, lw=8, shade=0)
        c.part([(mx - mw / 2 + .05 * hv, my - .02 * hv), (mx + mw / 2 - .05 * hv, my - .04 * hv), (mx + mw / 2 - .09 * hv, my + .05 * hv), (mx - mw / 2 + .09 * hv, my + .06 * hv)], WHITE, smooth=0, shade=0, ink=False)
    elif m == 'frown':
        c.ink([(mx - mw / 2, my + .06 * hv), (mx - mw / 4, my - .03 * hv), (mx + mw / 4, my - .03 * hv), (mx + mw / 2, my + .07 * hv)], 8)
    elif m == 'open':
        c.part(ellipse(mx, my + .04 * hv, mw * .26, .12 * hv), MD, shade=0, lw=7)
        c.part(ellipse(mx + .02 * hv, my + .1 * hv, mw * .15, .05 * hv), TG, shade=0, ink=False)
    elif m == 'o':
        c.part(ellipse(mx, my + .02 * hv, .07 * hv, .09 * hv), MD, shade=0, lw=7)
    elif m == 'kiss':
        c.part(ellipse(mx, my, .09 * hv, .07 * hv), (230, 110, 120, 255), shade=.2, lw=7)
        c.ink([(mx - .05 * hv, my), (mx + .05 * hv, my)], 4)
    elif m in ('scream', 'laugh'):
        c.part([(mx - mw * .55, my - .08 * hv), (mx + mw * .55, my - .1 * hv), (mx + mw * .35, my + .32 * hv), (mx - mw * .35, my + .32 * hv)], MD, smooth=2, lw=9, shade=0)
        c.part([(mx - mw * .45, my - .06 * hv), (mx + mw * .45, my - .08 * hv), (mx + mw * .42, my + .02 * hv), (mx - mw * .42, my + .03 * hv)], WHITE, smooth=0, shade=0, ink=False)
        c.part(ellipse(mx, my + .24 * hv, mw * .25, .07 * hv), TG, shade=0, ink=False)
    elif m == 'teeth':
        c.part([(mx - mw * .5, my - .06 * hv), (mx + mw * .5, my - .07 * hv), (mx + mw * .48, my + .12 * hv), (mx - mw * .48, my + .12 * hv)], WHITE, smooth=0, shade=0, lw=8)
        c.ink([(mx - mw * .48, my + .03 * hv), (mx + mw * .48, my + .02 * hv)], 4)
        for k in range(1, 5):
            xk = mx - mw * .5 + k * mw * .2
            c.ink([(xk, my - .06 * hv), (xk, my + .12 * hv)], 4)
    elif m == 'wavy':
        c.ink([(mx - mw * .45 + k * mw * .15, my + (.05 if k % 2 else -.03) * hv) for k in range(7)], 8)
    elif m == 'tongue':
        c.ink([(mx - mw / 2, my - .02 * hv), (mx, my + .06 * hv), (mx + mw / 2, my - .04 * hv)], 8)
        c.part([(mx + .02 * hv, my + .04 * hv), (mx + .2 * hv, my + .03 * hv), (mx + .2 * hv, my + .22 * hv), (mx + .11 * hv, my + .28 * hv), (mx + .02 * hv, my + .22 * hv)], TG, smooth=2, shade=.2, lw=7)
        c.ink([(mx + .11 * hv, my + .06 * hv), (mx + .11 * hv, my + .18 * hv)], 4)
    elif m == 'smirk':
        c.ink([(mx - mw * .35, my + .03 * hv), (mx + mw * .1, my + .05 * hv), (mx + mw * .45, my - .09 * hv)], 8)
    elif m == 'sad_open':
        c.part([(mx - mw * .4, my + .12 * hv), (mx - mw * .2, my - .04 * hv), (mx + mw * .2, my - .04 * hv), (mx + mw * .4, my + .12 * hv)], MD, smooth=2, lw=8, shade=0)
    elif m == 'puff':
        for s_ in (-1, 1):
            c.part(ellipse(fx + s_ * .55 * hv + .05 * hv, hy + .55 * hv, .26 * hv, .22 * hv), mix(SKH, (240, 120, 120), .3), shade=.2, lw=7)
        c.part(ellipse(mx, my + .02 * hv, .06 * hv, .05 * hv), MD, shade=0, lw=6)
    else:
        c.ink([(mx - mw * .4, my), (mx + mw * .4, my + .02 * hv)], 8)

    # ---- expression overlays (cartoon physics of feelings)
    def txt(x, y, s_, size, col):
        (X, Y), = c.T([(x, y)])
        c.d.text((X, Y), s_, fill=col, font=FONT.font_variant(size=max(8, int(size * c.s))))
    hf = hr * g['fx_scale']
    BLUE = (110, 190, 250, 255)
    if 'sweat' in fxs:
        x0, y0 = hx + .9 * hf, hy - .35 * hf
        c.part([(x0, y0 - .2 * hf), (x0 + .1 * hf, y0), (x0 + .08 * hf, y0 + .1 * hf), (x0 - .08 * hf, y0 + .1 * hf), (x0 - .1 * hf, y0)], BLUE, smooth=2, shade=0, lw=6)
    if 'tears' in fxs:
        for x, y, r in E:
            c.part(limb([(x, y + .15 * hf), (x - .03 * hf, y + .5 * hf), (x + .02 * hf, y + .95 * hf)], [.09 * hf, .1 * hf, .12 * hf]), BLUE, shade=0, lw=5)
    if 'tear' in fxs:
        x, y, r = E[1]
        c.part([(x, y + r + .02 * hf), (x + .07 * hf, y + r + .18 * hf), (x, y + r + .25 * hf), (x - .07 * hf, y + r + .18 * hf)], BLUE, smooth=2, shade=0, lw=5)
    if 'vein' in fxs:
        vx, vy = hx + .55 * hf, hy - .6 * hf
        for a in range(4):
            ang = a * math.pi / 2 + math.pi / 4
            c.ink([(vx + .05 * hf * math.cos(ang), vy + .05 * hf * math.sin(ang)), (vx + .16 * hf * math.cos(ang + .5), vy + .16 * hf * math.sin(ang + .5)),
                   (vx + .16 * hf * math.cos(ang - .5), vy + .16 * hf * math.sin(ang - .5))], 7, col=(220, 40, 50, 255))
    if 'steam' in fxs:
        for s_ in (-1, 1):
            for k in range(3):
                c.part(bumps(hx + s_ * (1.05 + .25 * k) * hf, hy - (.1 + .35 * k) * hf, (.16 + .05 * k) * hf, (.12 + .04 * k) * hf, n=5, seed=k + s_, amt=.35),
                       (250, 250, 250, 255), shade=.2, lw=6)
    if 'sparkle' in fxs:
        for k, (sx_, sy_) in enumerate(((-1.25, -.9), (1.3, -1.0), (1.45, .1), (-1.4, .2))):
            x, y, s2 = hx + sx_ * hf, hy + sy_ * hf, .13 * hf * (1 - .2 * (k % 2))
            c.part([(x, y - s2), (x + s2 * .25, y - s2 * .25), (x + s2, y), (x + s2 * .25, y + s2 * .25), (x, y + s2), (x - s2 * .25, y + s2 * .25), (x - s2, y), (x - s2 * .25, y - s2 * .25)],
                   (255, 220, 70, 255), smooth=0, shade=0, lw=5)
    if 'zzz' in fxs:
        txt(hx + .9 * hf, hy - 1.5 * hf, "Z", 120, (255, 255, 255, 255)); txt(hx + 1.3 * hf, hy - 1.85 * hf, "z", 90, (255, 255, 255, 255))
    if 'question' in fxs:
        txt(hx + .75 * hf, hy - 1.75 * hf, "?", 200, (255, 230, 80, 255))
    if 'exclaim' in fxs:
        txt(hx + .8 * hf, hy - 1.8 * hf, "!", 210, (255, 70, 70, 255))
    if 'gloom' in fxs:
        for k in range(6):
            x = hx - .55 * hf + k * .2 * hf
            c.ink([(x, hy - .9 * hf), (x, hy - .4 * hf)], 6, col=(110, 90, 170, 255))
    if 'drool' in fxs:
        c.part(limb([(mx + mw * .35, my + .02 * hf), (mx + mw * .38, my + .2 * hf)], [.05 * hf, .09 * hf]), BLUE, shade=0, lw=4)
    if 'hearts' in fxs:
        for k, (sx_, sy_) in enumerate(((-1.2, -1.1), (1.2, -1.25))):
            x, y = hx + sx_ * hf, hy + sy_ * hf
            c.part([(x + .14 * hf * 16 * math.sin(a) ** 3 / 16, y - .14 * hf * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16)
                    for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)], (235, 60, 100, 255), smooth=0, shade=0, lw=5)

    if 'blush' in ex:
        for x, y, r in E:
            c.part(ellipse(x + .02 * hr, y + max(r, .12 * hr) + .14 * hr, .13 * hr, .06 * hr), mix(SKH, (240, 110, 120), .5), shade=0, ink=False)
    if 'freckles' in ex:
        for _ in range(14):
            c.dot(fx + rng.uniform(-.45, .55) * hr, hy + rng.uniform(.3, .5) * hr, 3, mix(SK, (120, 60, 40), .5))

    # ---- hair (front)
    h = g['hair']
    if h == 'mop':
        hair, n_ = [], 26
        for i in range(n_ + 1):
            t = math.pi * .9 + math.pi * 1.25 * i / n_
            rr = hr * 1.03 + (70 if i % 2 else 22) * hr / 215 + rng.uniform(-14, 14)
            hair.append((hx + rr * math.cos(t), hy + rr * .95 * math.sin(t)))
        k = hr / 215
        bangs = [(hx + 215 * k, hy - 60 * k), (hx + 150 * k, hy - 95 * k), (hx + 120 * k, hy - 40 * k), (hx + 85 * k, hy - 110 * k), (hx + 30 * k, hy - 70 * k),
                 (hx - 10 * k, hy - 120 * k), (hx - 70 * k, hy - 85 * k), (hx - 105 * k, hy - 125 * k), (hx - 160 * k, hy - 90 * k), (hx - 205 * k, hy - 20 * k)]
        c.part(hair + bangs, HAIR, smooth=0, lw=10, shade=0)
        for j in range(5):
            a_ = math.radians(220 + j * 22)
            x0, y0 = hx + 1.25 * hr * math.cos(a_), hy + 1.2 * hr * math.sin(a_)
            c.ink([(x0, y0), (x0 + rng.randint(-30, 30), y0 - rng.randint(30, 60)), (x0 + rng.randint(-40, 40), y0 - rng.randint(60, 90))], 6)
    elif h == 'bald':
        c.part(ellipse(hx + .35 * hr, hy - .62 * hr, .2 * hr, .07 * hr, -.45), mix(SK, (255, 255, 255), .55), shade=0, ink=False)
        for s_ in (-1, 1):
            c.part(bumps(hx + s_ * .93 * hr, hy - .05 * hr, .12 * hr, .18 * hr, n=4, seed=s_ + 5), HAIR, shade=0, lw=7)
    elif h in ('bun', 'long', 'cap', 'curly'):
        arc = [(hx + hr * 1.06 * math.cos(t), hy + hr * 1.02 * math.sin(t)) for t in np.linspace(math.pi * .97, math.pi * 2.03, 26)]
        if h == 'bun':
            inner = [(hx + .98 * hr, hy - .05 * hr), (hx + .5 * hr, hy - .42 * hr), (hx, hy - .5 * hr), (hx - .5 * hr, hy - .4 * hr), (hx - .98 * hr, hy - .05 * hr)]
            c.part(arc + inner, HAIR, smooth=1, lw=10, shade=.15)
            for k in range(3):
                c.ink([(hx - .6 * hr + k * .45 * hr, hy - .55 * hr), (hx - .4 * hr + k * .45 * hr, hy - .9 * hr)], 4)
        elif h == 'long':
            inner = [(hx + 1.05 * hr, hy + .65 * hr), (hx + .55 * hr, hy + .3 * hr), (hx + .15 * hr, hy), (hx - .3 * hr, hy - .3 * hr),
                     (hx - .65 * hr, hy - .42 * hr), (hx - 1.0 * hr, hy - .05 * hr)]
            c.part(arc + inner, HAIR, smooth=1, lw=10, shade=.12)
            for k in range(3):
                c.ink([(hx + (.1 + k * .25) * hr, hy - .55 * hr), (hx + (.5 + k * .2) * hr, hy + (.1 + k * .15) * hr)], 4, col=(80, 70, 100, 255))
        elif h == 'cap':
            cap = tuple(g['cap']) + (255,)
            for s_ in (-1, 1):
                c.part(bumps(hx + s_ * .9 * hr, hy - .15 * hr, .14 * hr, .16 * hr, n=4, seed=s_ + 9), HAIR, shade=0, lw=7)
            dome = [(hx + hr * 1.05 * math.cos(t), hy - .1 * hr + hr * 1.0 * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 22)]
            c.part(dome + [(hx + 1.0 * hr, hy - .28 * hr), (hx - 1.0 * hr, hy - .28 * hr)], cap, smooth=1, lw=10, shade=.25)
            c.part([(hx - .1 * hr, hy - .34 * hr), (hx + 1.35 * hr, hy - .3 * hr), (hx + 1.3 * hr, hy - .16 * hr), (hx, hy - .2 * hr)], mix(cap, (60, 20, 30), .3), smooth=1, lw=9, shade=0)
            c.dot(hx, hy - 1.1 * hr, 14, mix(cap, (60, 20, 30), .3))
        else:  # curly
            inner = [(hx + 1.0 * hr, hy - .05 * hr), (hx + .5 * hr, hy - .35 * hr), (hx, hy - .42 * hr), (hx - .5 * hr, hy - .35 * hr), (hx - 1.0 * hr, hy - .05 * hr)]
            c.part(arc + inner, HAIR, smooth=1, lw=6, shade=0)
            for t in np.linspace(math.pi * .88, math.pi * 2.12, 15):
                c.part(ellipse(hx + hr * 1.08 * math.cos(t), hy + hr * 1.05 * math.sin(t), .24 * hr, .22 * hr), HAIR, shade=.15, lw=7)
            for t in np.linspace(math.pi * 1.15, math.pi * 1.85, 5):
                c.part(ellipse(hx + hr * .7 * math.cos(t), hy + hr * .7 * math.sin(t), .2 * hr, .18 * hr), HAIR, shade=0, lw=6)

    for side, pose in late:
        arm(side, pose)

CAST = {
    'Toma (protagonist)': dict(top='hoodie', hair='mop', armL='cup', armR='pocket', stance='relaxed', lid=True, extras=('stubble',)),
    'Bruno': dict(L=330, T=380, sw=185, hw=165, belly=45, hr=185, top='tee', TOP=(70, 150, 100), PANT=(110, 80, 60), SHOE=(70, 55, 55),
                  SKIN=(205, 145, 105), HAIR=(50, 35, 30), hair='bald', eyes=(.11, .09), brows='happy', mouth='grin', armL='hip', armR='hip',
                  legw=1.3, armw=1.35, extras=('beard',)),
    'Nana Ilinca': dict(L=280, T=290, sw=110, hw=125, hr=180, lean=-25, top='cardigan', TOP=(150, 90, 170), skirt=((90, 60, 110), 230),
                        SKIN=(236, 202, 182), SHOE=(110, 60, 50), HAIR=(205, 205, 215), hair='bun', eyes=(.16, .14), brows='happy',
                        nose='long', mouth='smile', armL='down', armR='cane', legw=.55, extras=('glasses', 'blush', 'scarf'), scarf_col=(230, 120, 60)),
    'Pip': dict(L=190, T=200, sw=95, hw=90, hr=200, top='coat', TOP=(245, 200, 40), PANT=(60, 90, 170), SHOE=(210, 50, 50), hem=60,
                SKIN=(250, 212, 178), HAIR=(130, 75, 40), hair='cap', cap=(60, 120, 220), eyes=(.30, .26), brows='happy', nose='button',
                mouth='open', armL='down', armR='balloon', balloon=(235, 60, 80), legw=.75, armw=.8, shoe=.85, extras=('freckles', 'blush')),
    'Vera': dict(L=480, T=380, sw=110, hw=100, hr=175, neck=-35, neckw=.8, top='coat', TOP=(40, 125, 135), hem=210, PANT=(40, 35, 55),
                 SHOE=(30, 30, 40), SKIN=(226, 182, 152), HAIR=(32, 26, 40), hair='long', eyes=(.24, .2), lid=True, brows='flat',
                 nose='long', mouth='flat', armL='phone', armR='down', legw=.75, armw=.85, extras=('earring',)),
    'Momo': dict(L=330, T=320, sw=120, hw=115, hr=205, top='tee', TOP=(240, 90, 130), PANT=(110, 125, 75), SHOE=(250, 250, 250),
                 SKIN=(150, 96, 72), HAIR=(32, 22, 24), hair='curly', eyes=(.22, .26), brows='happy', nose='button', mouth='grin',
                 armL='down', armR='wave', stance='relaxed', extras=('earring',)),
}
