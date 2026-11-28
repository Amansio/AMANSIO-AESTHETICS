"""London stab Short: ONE continuous take, frame(t) -> SVG. VO clock = audio/words.json (gaps cut).
Space: authored screen coords at the default camera (540, 960, zoom 1). Parallax layer f: scale zoom**f, offset (cam-C0)*f."""
import json, math, random, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
from layers import LAYERS
W_ = json.load(open(f"{ROOT}/audio/words.json"))
DUR = round(json.load(open(f"{ROOT}/audio/vo_map.json"))["dur"], 3)
FPS = 60
INK = "#120C24"

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def lerp(a, b, u): return a + (b - a) * u
def e_io(u): u = clamp(u); return u * u * (3 - 2 * u)
def e_out(u): u = clamp(u); return 1 - (1 - u) ** 3
def e_in(u): u = clamp(u); return u ** 3
def e_back(u, s=1.7): u = clamp(u); return 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2
def keys(K, t, ease=e_io):
    if t <= K[0][0]: return K[0][1]
    for (ta, a), (tb, b) in zip(K, K[1:]):
        if t <= tb:
            u = ease((t - ta) / max(1e-6, tb - ta))
            return tuple(lerp(x, y, u) for x, y in zip(a, b)) if isinstance(a, tuple) else lerp(a, b, u)
    return K[-1][1]
def wt(word, nth=0): return [w for w in W_ if w["w"].strip(".,").lower() == word.lower()][nth]["t0"]

# ---- events from the VO clock
T = dict(out=wt("out"), someone=wt("someone"), stab=wt("stabs"), first=wt("first"), realize=wt("realize"), injured=wt("injured"), heart=wt("heart"),
         pounding=wt("pounding"), breathing=wt("breathing"), faster=wt("faster"), hands=wt("hands"), shake=wt("shake"), blood=wt("blood"), cold=wt("cold"), sweaty=wt("sweaty"),
         blur=wt("blur"), vision=wt("vision"), legs=wt("legs"), weak=wt("weak"), awake=wt("awake"), difficult=wt("difficult"), thirsty=wt("thirsty"),
         disoriented=wt("disoriented"), exhausted=wt("exhausted"), sleep=wt("sleep"), but=wt("But"), brain=wt("brain"), oxygen=wt("oxygen"),
         without=wt("Without"), conscious=wt("consciousness"), organs=wt("organs"), fail=wt("fail"), heart2=wt("heart", 1), stop=wt("stop"))
T_CUT = T["stop"]                      # hard cut to black on the last word
T_EYE_IN, T_NET0, T_NET1, T_EYE_OUT = T["but"] + .05, T["but"] + 1.0, T["oxygen"] + .45, T["without"]

# ---- heart: bpm curve -> beat times (shared with the audio)
BPM = [(0, 82), (T["stab"], 100), (T["pounding"], 138), (T["shake"], 146), (T["legs"], 150), (T["thirsty"], 122), (T["sleep"], 96),
       (T["brain"], 78), (T["conscious"], 58), (T["fail"], 44), (T["heart2"], 36)]
def beats():
    out, t, ph = [], 0.0, 0.0
    while t < T["heart2"] - .45:
        ph += keys(BPM, t) / 60 / 600; t += 1 / 600
        if ph >= 1: ph -= 1; out.append(round(t, 4))
    return [b for b in out if b > .2] + [T["heart2"]]
BEATS = beats()

# ---- cast: the boy rig (frontal FK/IK puppet, feet at 0,0, ~1060 px) for YOU, the masked attacker and passers-by
import sys as _sys; _sys.path.insert(0, f"{HERE}/boyrig")
from boy import boy, BOY_DEFS, gait
from rig import ik2, fk2
GY = 1290.0
SH, SA, SP = .56, .58, .40                 # hero / attacker / passer scale
def stride(dist, amp=20., cycle=616., kb=48.):
    """3/4 walk: thighs swing along +x (walking direction), swing-leg knee bends, arms counter-swing.
    hipDrop is solved so the lower foot touches the ground (natural bob, no floating)."""
    ph = 2 * math.pi * dist / cycle
    legs = []
    for o in (0, math.pi):
        a1 = amp * math.sin(ph + o); a2 = -4 - kb * clamp(math.cos(ph + o)) ** 1.5
        legs.append((a1, a2))
    ank = max(-470 + 230 * math.cos(math.radians(a1)) + 220 * math.cos(math.radians(a1 + a2)) for a1, a2 in legs)
    return dict(footL=None, footR=None, legL=legs[0], legR=legs[1], hipDrop=-26 - ank, q=1.0,
                armL=(-amp * .9 * math.sin(ph), 18), armR=(amp * .9 * math.sin(ph), 18), lean=-2, sway=0, tilt=2 * math.sin(2 * ph))
def hero_x(t):
    v = 210.0; t_stop = T["stab"]
    if t < t_stop - .3: return 120 + v * t
    return 120 + v * (t_stop - .3) + v * .3 * e_out(clamp((t - (t_stop - .3)) / .45))
T_KNEEL = T["weak"] + .75                   # knees hit the pavement
T_F0, T_LAND = T["exhausted"] + .1, T["exhausted"] + .62    # kneeling -> falls onto the belly
def dlerp(a, b, u):
    return {k: (tuple(lerp(x, y, u) for x, y in zip(a[k], b[k])) if isinstance(a[k], tuple) else lerp(a[k], b[k], u)) if k in b and isinstance(a[k], (int, float, tuple)) and not isinstance(a[k], bool) else a[k] for k in a}
CLUTCH = ((128, -640), (26, -572))          # left hand pressed to the side (local coords)
def hero_expr(t):
    seq = [(0, "neutral"), (T["stab"], "panic"), (T["stab"] + .55, "shock"), (T["realize"], "scared"), (T["heart"], "scared"), (T["blood"], "pain"),
           (T["blur"], "scared"), (T["weak"], "pain"), (T["thirsty"], "sigh"), (T["disoriented"], "dizzy"), (T["exhausted"] - .3, "sigh")]
    e = "neutral"
    for tk, n in seq:
        if t >= tk: e = n
    return e
def spring(t, t0, amp, w=11., z=.28):
    """damped oscillation after an impact at t0 (ragdoll follow-through)"""
    if t < t0: return 0.
    d = t - t0; return amp * math.exp(-z * w * d) * math.sin(w * d)
KNEEL_LEGS = ((18, -108), (6, -100))       # 3/4 kneel facing right: thighs down, shins folded back along the pavement
LIE_LEGS = ((2, -12), (8, -38))            # lying on the belly: one knee a bit bent (relaxed, not a plank)
def hero_params(t):
    x = hero_x(t); walkw = 1 - e_io((t - (T["stab"] - .3)) / .35)
    # always 3/4 toward the walking direction (no turn to the camera): FK legs everywhere, grounded by body_pts
    STAND = ((3, -5), (-3, -8))
    w = stride((x - 120) / SH)
    p = dict(w); p["armL"], p["armR"] = (lerp(20, w["armL"][0], walkw), lerp(-14, w["armL"][1], walkw)), (lerp(-16, w["armR"][0], walkw), lerp(12, w["armR"][1], walkw))
    p["legL"] = tuple(lerp(STAND[0][i], w["legL"][i], walkw) for i in (0, 1)); p["legR"] = tuple(lerp(STAND[1][i], w["legR"][i], walkw) for i in (0, 1))
    p.update(q=1.0, footL=None, footR=None, hipDrop=0, lean=w["lean"] * walkw, tilt=w["tilt"] * walkw, sway=0)
    p.update(expr=hero_expr(t), bandana=True, wind=.5, t=t, look=.5, handL=None, handR=None, kneel=False, back=False,
             stain=e_out(clamp((t - T["stab"] - .3) / 9)))
    trem = 0 if t < T["pounding"] else 3 + 9 * e_io((t - T["shake"]) / .4) * (1 - e_io((t - T["exhausted"]) / 1.5))
    tr = (trem * math.sin(t * 57), trem * math.cos(t * 49))
    if t >= T["stab"] - .05:
        u = e_out((t - (T["stab"] - .05)) / .14); el, ha = CLUTCH
        p["handL"] = ((lerp(140, el[0], u), lerp(-660, el[1], u)), (lerp(150, ha[0], u) + tr[0] * .4, lerp(-520, ha[1], u) + tr[1] * .4))
        recoil = e_out((t - T["stab"]) / .1) * (1 - e_io((t - T["stab"] - .1) / .5))
        p["lean"] = -9 * recoil + 6 * e_io((t - T["first"]) / .8) + 3 * math.sin(t * 1.7) * e_io((t - T["blood"]) / 2)   # doubles over a little
        p["tilt"] = 8 * recoil + 10 * e_io((t - T["realize"]) / .5) * (1 - .6 * e_io((t - T["heart"]) / .5))        # looks down at the wound
        p["armR"] = (lerp(-16, -40, recoil), lerp(12, 50, recoil))
        p["handR"] = ik2((-80, -790), (-120 + tr[0], -560 + tr[1]), 150, 140, bend=-1) if t > T["shake"] - .3 else None
        p["sway"] = 3 * math.sin(t * 1.3) * e_io((t - T["blood"]) / 2)
        bend = e_io((t - T["blood"]) / 1.5)                               # knees soften as blood goes
        p["legL"] = (lerp(STAND[0][0], 9, bend), lerp(STAND[0][1], -24, bend)); p["legR"] = (lerp(STAND[1][0], 4, bend), lerp(STAND[1][1], -18, bend))
    if t >= T["weak"]:
        k = e_in(clamp((t - T["weak"]) / (T_KNEEL - T["weak"])))           # knees buckle with gravity
        bent = ((9, -24), (4, -18))
        p["legL"] = tuple(lerp(bent[0][i], KNEEL_LEGS[0][i], k) for i in (0, 1)); p["legR"] = tuple(lerp(bent[1][i], KNEEL_LEGS[1][i], k) for i in (0, 1))
        p["lean"] = 6 + 8 * k + spring(t, T_KNEEL, 6)                        # knees hit: upper body jolts forward
        p["tilt"] = 6 + 4 * k + spring(t, T_KNEEL, 9, 9)
    if t >= T_KNEEL:                                        # kneeling: swaying, hand on the pavement in front
        p["lean"] = 14 + 4 * math.sin(t * .9) + 2 * math.sin(t * 2.3) + spring(t, T_KNEEL, 6)
        p["tilt"] = 8 + 8 * math.sin(t * .7) + spring(t, T_KNEEL, 9, 9)
        p["handR"] = ik2((-80, -790), (90 + tr[0] * .5, -300 + tr[1] * .4), 150, 140, bend=1)
    if t >= T_F0:                                           # the fall: tips forward over the knees, arms reach to catch
        u = clamp((t - T_F0) / (T_LAND - T_F0)); r = 90 * e_in(u) ** .8
        p["handL"] = p["handR"] = None
        a1n = lerp(KNEEL_LEGS[0][0], LIE_LEGS[0][0], e_io(u)); a1f = lerp(KNEEL_LEGS[1][0], LIE_LEGS[1][0], e_io(u))
        p["legL"] = (a1n, lerp(KNEEL_LEGS[0][1], LIE_LEGS[0][1], e_io(u)) if u < 1 else LIE_LEGS[0][1])
        p["legR"] = (a1f, lerp(KNEEL_LEGS[1][1], LIE_LEGS[1][1], e_io(u)) if u < 1 else LIE_LEGS[1][1])
        p["lean"] = lerp(14, 0, e_io(u)); p["tilt"] = lerp(8, -14, u)
        p["armL"] = (lerp(20, 165, e_out(u)), lerp(-20, -50, u)); p["armR"] = (lerp(-20, 150, e_out(u)), lerp(20, -30, u))
        p["expr"] = "pain"; p["back"] = u > .6
        if t > T_LAND:                                      # ragdoll settle: limbs and head keep moving after the body stops
            d = t - T_LAND; k = e_io(d / .7)
            p["armL"] = (lerp(165, 150, k) + spring(t, T_LAND, 22, 10), lerp(-50, -70, k) + spring(t, T_LAND, -30, 12))   # bent beside the head
            p["armR"] = (lerp(150, 12, e_io(d / .9)) + spring(t, T_LAND, -18, 9), lerp(-30, 24, k))                       # flops back along the body
            p["legL"] = (LIE_LEGS[0][0] + spring(t, T_LAND, 8, 8), LIE_LEGS[0][1] + spring(t, T_LAND, -14, 10))
            p["legR"] = (LIE_LEGS[1][0] + spring(t, T_LAND + .05, 10, 7), LIE_LEGS[1][1] + spring(t, T_LAND + .05, -22, 9))
            p["tilt"] = -14 + spring(t, T_LAND, 16, 13) - 4 * e_io((t - T["conscious"]) / 1.5)
            p["expr"] = "sigh"
            p["sway"] = .8 * math.sin(t * 2.2) * (1 - e_io((t - T["conscious"]) / 1.2))
    lidk = e_io((t - T["sleep"] + .4) / 1.2) * .55 + e_io((t - T["conscious"]) / .8) * .45
    if t > T_NET0: lidk = max(lidk, .55)
    p["blink"] = max(lidk, 0)
    for bt in (1.6, 6.9, 10.4, 14.2, 16.9, 21.0, 23.9):
        if 0 <= t - bt < .14: p["blink"] = max(p["blink"], math.sin(math.pi * (t - bt) / .14))
    return p
def fall_rot(t):
    if t < T_F0: return 0.
    u = (t - T_F0) / (T_LAND - T_F0)
    if u < 1: return 90 * e_in(u) ** .8                                # falls forward, to the right (walking direction)
    return 90 + spring(t, T_LAND, -4, 14, .35)                       # chest bounces once on the pavement
def rot2(pt, r):
    c, s_ = math.cos(math.radians(r)), math.sin(math.radians(r)); return (pt[0] * c - pt[1] * s_, pt[0] * s_ + pt[1] * c)
def body_pts(p):
    """local points of the actual pose (FK legs or planted feet + upper body rotated by lean) for grounding / pivot"""
    hd = p.get("hipDrop", 0); q = p.get("q", 0); qs = 1 - .2 * q; hy = -470 + hd
    pts = []; knees = []
    if p.get("footL") is not None:
        pts += [(p["footL"][0], 0), (p["footR"][0], 0)]
    else:
        for hx_, (a1, a2) in ((34 - 22 * q, p["legL"]), (-34 + 18 * q, p["legR"])):
            kn, an = fk2((hx_, hy), a1, 230, a2, 220)
            knees.append(kn); pts += [(kn[0], kn[1] + 26), (an[0], an[1] + 22)]
    up = [(-104 * qs, -450), (104 * qs, -450), (-112 * qs, -800), (112 * qs, -800), (0, -1060), (-70, -930), (70, -930)]
    lr = p.get("lean", 0) + p.get("sway", 0)
    for ux, uy in up:
        v = rot2((ux + 8 * q, uy + 470), lr); pts.append((v[0], v[1] + hy))
    return pts, knees
_KX = {}
def anim_state(t):
    p = hero_params(t); r = 0.; x = hero_x(t)
    pts, knees = body_pts(p)
    if False and knees:          # (keyframed fall replaced by the ragdoll) where it touched down while the body tips over it
        if "kx" not in _KX:
            p0 = hero_params(T_F0); _, k0 = body_pts(p0); _KX["kx"] = x + k0[0][0] * SH
        tx = _KX["kx"] - rot2((knees[0][0] * SH, knees[0][1] * SH), r)[0]
    else: tx = x
    ty = GY - max(rot2(q_, r)[1] * SH for q_ in pts)
    hd = p.get("hipDrop", 0)
    lr = p.get("lean", 0) + p.get("sway", 0)
    def W(q_):
        v = rot2((q_[0] * SH, q_[1] * SH), r); return (tx + v[0], ty + v[1])
    def U(q_):  # point on the upper body (rotated by lean about the hip)
        v = rot2((q_[0], q_[1] + 470), lr); return W((v[0], v[1] - 470 + hd))
    return dict(p=p, r=r, tx=tx, ty=ty, head=U((0, -930)), eye=U((30, -926)), center=W((0, -520 + hd)), x=x)
def hero_svg(t, st):
    p, r = st["p"], st["r"]; ly = clamp(r / 90)
    sh = f'<ellipse cx="{st["center"][0] if ly > .5 else st["x"]:.1f}" cy="{GY+6:.1f}" rx="{lerp(110, 330, ly):.0f}" ry="{lerp(20, 28, ly):.0f}" fill="#05030C" opacity=".5"/>'
    g = boy(p)
    rim = f'<g filter="url(#rimCool)" opacity=".5" style="mix-blend-mode:screen">{g}</g>' if t < T_NET0 else ""
    return sh + f'<g transform="translate({st["tx"]:.1f} {st["ty"]:.1f}) rotate({r:.2f}) scale({SH})">{g}{rim}</g>'
def rnd(seed): return random.Random(seed)
def recolor(s, m):
    for a, b in m: s = s.replace(a, b)
    return s
ATT = [("url(#jacket)", "url(#jacketA)"), ("url(#tee)", "url(#teeA)"), ("url(#jeans)", "url(#jeansA)"), ("#B82620", "#2E2E38"), ("#7A1010", "#16161C"),
       ("#8A1616", "#24242C"), ("#F25A4E", "#3E3E4A"), ("#3A0A0A", "#050508"), ("#C83030", "#55555F"), ("#F4F4F0", "#2A2A30"), ("#D8D8D0", "#1A1A1E"),
       ("#F2F2F2", "#3A3A44"), ("#E2AE88", "#1C1C22"), ('fill="url(#skinR)" stroke="#4A2416" stroke-width="2.5"', 'fill="#1C1C22" stroke="#050508" stroke-width="2.5"')]
def walker(t, x0, v, outfit, seed):
    """background passer-by: same rig, smaller, different clothes; walks left and ignores you"""
    x = x0 + v * t; g = stride(-(v * t) / SP + seed * 200)
    p = dict(g, expr="neutral", t=t, look=.5)
    p.update(beanie=outfit == "P1", glasses=outfit == "P2")
    svg = recolor(boy(p), [("url(#jacket)", f"url(#jacket{outfit})"), ("#B82620", "#33506A" if outfit == "P1" else "#6A5A2A"), ("#8A1616", "#2A3A50" if outfit == "P1" else "#5A4A22"),
                           ("url(#skinR)", f"url(#skin{outfit})"), ("#3A2214", "#141012" if outfit == "P1" else "#C89A4A"), ("#E2AE88", "#8A5A3A" if outfit == "P1" else "#F2D2B8")])
    return f'<ellipse cx="{x:.1f}" cy="{GY-70+4:.1f}" rx="80" ry="12" fill="#05030C" opacity=".4"/><g transform="translate({x:.1f} {GY-70:.1f}) scale({-SP} {SP})">{svg}</g>'
def attacker(t):
    """masked attacker: same proportions/rig as the boy, different clothes. Rushes in, a jab hidden by the flash, keeps walking. No blade, no wound."""
    a, b = T["stab"] - 2.2, T["stab"] + 2.4
    if not a < t < b: return "", ""
    xm = hero_x(T["stab"]) - 150; v = 520.0
    x = xm + v * (t - T["stab"]) if t < T["stab"] else xm + 160 * (t - T["stab"]) + 360 * max(0, t - T["stab"] - .35) ** 1.0
    if t > T["stab"]: x = xm + (v * .25) * min(t - T["stab"], .35) + 480 * max(0, t - T["stab"] - .35)
    g = stride((x - xm) / SA + 400, amp=30, cycle=900, kb=75)
    p = dict(g, expr="angry", mask=True, t=t, look=.8)
    j = math.exp(-((t - T["stab"] + .04) / .09) ** 2)                   # the jab: arm snaps forward then back
    if j > .02: p["handL"] = ik2((80, -790), (lerp(150, 330, j), lerp(-560, -600, j)), 150, 140, bend=1)
    p["lean"] = -6 * j + g.get("lean", 0)
    svg = recolor(boy(p), ATT)
    sh = ""
    return f'<ellipse cx="{x:.1f}" cy="{GY+36:.1f}" rx="120" ry="20" fill="#05030C" opacity=".5"/><g transform="translate({x:.1f} {GY+30:.1f}) scale({SA})">{svg}</g>', sh
CAST_DEFS = BOY_DEFS + (
 '<radialGradient id="skinP1" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#9A6A48"/><stop offset=".7" stop-color="#7A4E32"/><stop offset="1" stop-color="#5A3622"/></radialGradient>'
 '<radialGradient id="skinP2" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#FFE2CC"/><stop offset=".7" stop-color="#F2C8A8"/><stop offset="1" stop-color="#D8A888"/></radialGradient>' 
 '<radialGradient id="hl3d" cx=".32" cy=".22" r=".6"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".6"/><stop offset=".5" stop-color="#FFFFFF" stop-opacity=".14"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>'
 '<radialGradient id="sh3d" cx=".78" cy=".8" r=".8"><stop offset="0" stop-color="#0A0830" stop-opacity=".6"/><stop offset=".6" stop-color="#0A0830" stop-opacity=".2"/><stop offset="1" stop-color="#0A0830" stop-opacity="0"/></radialGradient>'
 '<radialGradient id="aoG" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#05102A" stop-opacity=".55"/><stop offset="1" stop-color="#05102A" stop-opacity="0"/></radialGradient>'
 '<filter id="b6" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>'
 '<filter id="rimCool" x="-10%" y="-10%" width="120%" height="120%"><feOffset in="SourceAlpha" dx="7" dy="2" result="o"/><feComposite in="SourceAlpha" in2="o" operator="out" result="e"/><feGaussianBlur in="e" stdDeviation="1.8" result="eb"/><feFlood flood-color="#9FE8FF"/><feComposite in2="eb" operator="in"/></filter>'
 '<linearGradient id="jacketA" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#16161C"/><stop offset=".5" stop-color="#33333E"/><stop offset="1" stop-color="#121218"/></linearGradient>'
 '<linearGradient id="teeA" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0E0E12"/><stop offset="1" stop-color="#1E1E24"/></linearGradient>'
 '<linearGradient id="jeansA" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0A0A0E"/><stop offset=".5" stop-color="#22222A"/><stop offset="1" stop-color="#08080C"/></linearGradient>'
 '<linearGradient id="jacketP1" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1E3A56"/><stop offset=".5" stop-color="#3A6A90"/><stop offset="1" stop-color="#1A3048"/></linearGradient>'
 '<linearGradient id="jacketP2" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5A4A1E"/><stop offset=".5" stop-color="#8E7A3A"/><stop offset="1" stop-color="#4A3C18"/></linearGradient>')

# ---- camera (cx, cy, zoom, rot) — one take, keyed to words; whip-pans get directional motion blur from velocity
def cam_base(t, st):
    """shot list on the VO clock: wide / mid / close, joined by short whip-cuts (0.14 s, motion-blurred by velocity)"""
    hx, hy = st["head"]; hxw = hero_x(t); eye = st["eye"]; C = st["center"]
    W_ = wound(t)[0]
    P = sim_at(t) if t >= T_SIM else rig_world(t)
    kn, hf = P[RD.KN_N], P[RD.HA_F]
    WC = .14                                                         # whip-cut length
    K = [(0.0, (hxw + 70, 930, 1.12, 0)), (T["out"], (hxw + 70, 930, 1.12, 0)),
         (T["out"] + .32, (hxw - 560, 980, 1.02, -2)), (T["someone"] - .35, (hxw - 420, 960, 1.05, -1)),
         (T["someone"] + .05, (hxw + 10, 920, 1.22, 0)), (T["stab"], (hxw + 10, 900, 1.3, 0)),
         (T["stab"] + .12, (hxw + 10, hy + 250, 1.9, 0)),                                   # crash-zoom: MID
         (T["realize"] - WC, (hx + 10, hy + 230, 1.95, -1)), (T["realize"], (hx, hy + 30, 3.0, -2)),        # CLOSE face
         (T["injured"] - .2, (hx, hy + 40, 3.1, -2)), (T["injured"] + .35, (W_[0], W_[1] - 40, 3.0, 1)),   # tilt down: CLOSE wound
         (T["heart"] - WC, (W_[0], W_[1] - 40, 3.05, 1)), (T["heart"], (hx - 140, hy + 250, 1.85, 0)),     # MID (heart inset left)
         (T["hands"] - WC, (hx - 140, hy + 250, 1.9, 0)), (T["hands"], (hf[0] + 20, hf[1] - 70, 3.2, 2)),  # CLOSE trembling hand
         (T["blood"] - WC, (hf[0] + 20, hf[1] - 70, 3.25, 2)), (T["blood"], (C[0] + 170, C[1] - 70, 1.45, 0)),   # WIDE-MID (cards)
         (T["cold"], (C[0] + 170, C[1] - 80, 1.6, 0)),
         (T["vision"] - WC, (C[0] - 170, C[1] - 90, 1.65, 0)), (T["vision"], (hx, hy + 30, 2.8, 3)),        # CLOSE face, blur
         (T["legs"] - WC, (hx, hy + 30, 2.85, 3)), (T["legs"], (kn[0] + 20, GY - 190, 2.5, 0)),             # LOW CLOSE: knees buckle
         (T_KNEEL + .3, (kn[0] + 20, GY - 170, 2.5, 0)),
         (T["awake"] - WC, (kn[0] + 20, GY - 170, 2.55, 0)), (T["awake"], (hx + 30, hy + 210, 1.9, 2)),     # MID kneeling
         (T["thirsty"] - WC, (hx + 30, hy + 210, 1.95, 2)), (T["thirsty"], (hx, hy + 30, 3.0, -2)),         # CLOSE face
         (T["exhausted"] - WC, (hx, hy + 30, 3.05, -2)), (T["exhausted"], (C[0] + 120, GY - 330, 1.35, 0)), # WIDE: the fall
         (T["sleep"] - .1, (C[0] + 100, GY - 300, 1.5, 2)), (T_EYE_IN - .02, (eye[0], eye[1] + 30, 2.0, 1))]
    if t < T_EYE_IN: return keys(K, t)
    if t < T_EYE_OUT:                                                 # slow push on the face, then a straight cut to the brain
        u = e_io((t - T_EYE_IN) / (T_NET0 - T_EYE_IN)); return (eye[0], eye[1] + 20, lerp(2.4, 3.4, u), 0)
    if t < T_CUT:
        u = e_io((t - T_EYE_OUT) / (T_CUT - T_EYE_OUT))
        z = 3.4 * (0.85 / 3.4) ** e_out((t - T_EYE_OUT) / (T_CUT - T_EYE_OUT))
        return (lerp(eye[0], C[0], u), lerp(eye[1], GY - 300, u), z, lerp(0, -3, u))
    u = e_in(clamp((t - T_CUT) / .42))                                # loop: whip-pan back to the opening framing (motion-blurred)
    return (lerp(C[0], hero_x(0) + 70, u), lerp(GY - 300, 930, u), lerp(.85, 1.12, u), lerp(-3, 0, u))
def shake(t):
    sx = sy = 0.
    for te, a, d in ((T["stab"], 26, .5), (T["pounding"], 5, .3)):
        if 0 <= t - te < d:
            k = (1 - (t - te) / d) ** 2 * a; sx += k * math.sin((t - te) * 90); sy += k * math.cos((t - te) * 77)
    for b in BEATS:                                    # each heartbeat nudges the camera a little (felt, not seen)
        if T["pounding"] < b and 0 <= t - b < .12 and b < T_EYE_IN: k = (1 - (t - b) / .12) * 3.0; sy += k
    hh = 2.2 + 3.5 * e_io((t - T["blood"]) / 3) * (1 - e_io((t - T_EYE_IN) / .5))
    return sx + hh * math.sin(t * 1.3) + hh * .5 * math.sin(t * 3.1), sy + hh * .8 * math.sin(t * 1.1 + 1)
def cam(t, st):
    cx, cy, z, r = cam_base(t, st); sx, sy = shake(t)
    if T["thirsty"] < t < T_EYE_IN:                     # underwater sway
        k = e_io((t - T["thirsty"]) / 1.2); r += 3.2 * k * math.sin(t * .9); cx += 30 * k * math.sin(t * .6)
    return cx, cy, z, r, sx, sy

def layer_xf(f, c):
    cx, cy, z, r, sx, sy = c
    return f'translate({540+sx:.2f} {960+sy:.2f}) rotate({r:.3f}) scale({z**f:.5f}) translate({-(540+(cx-540)*f):.2f} {-(960+(cy-960)*f):.2f})'
def lay(name, c):
    x0, y0, w, h, f = LAYERS[name]
    return f'<g transform="{layer_xf(f, c)}"><use href="#L_{name}" x="{x0}" y="{y0}"/></g>'
def layer_files():
    d = os.path.join(ROOT, "layers")
    return {f"L_{n}": (f"{d}/{n}.png", v[2], v[3]) for n, v in LAYERS.items()}

def rain(t, c, depth, n, ln, wdt, op, seed, v):
    cx, cy, z, r, sx, sy = c; R_ = rnd(seed); s = ""
    for i in range(n):
        x0, y0 = R_.uniform(0, 1400), R_.uniform(0, 2200)
        x = (x0 - cx * depth + t * 60 * depth) % 1400 - 160; y = (y0 + t * v - cy * depth) % 2200 - 140
        s += f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x-ln*.18:.0f}" y2="{y+ln:.0f}"/>'
    return f'<g stroke="#C9D6FF" stroke-width="{wdt}" opacity="{op}" stroke-linecap="round">{s}</g>'

# ---- look evolution: vivid -> desaturated cold -> near monochrome
def sat(t): return keys([(0, 1.18), (T["blood"], 1.1), (T["cold"] + .5, .78), (T["blur"], .62), (T["thirsty"], .45), (T["sleep"], .32), (T_EYE_OUT, .2), (T_CUT, .06), (T_CUT + .42, 1.18)], t)
def blur(t): return keys([(0, 0), (T["blur"] - .2, 0), (T["blur"] + .3, 3.2), (T["blur"] + 1.0, 1.6), (T["awake"], 3.4), (T["difficult"] + .6, 1.8), (T["sleep"], 2.6), (T_EYE_IN, 0), (T_EYE_OUT + .5, 0), (T_CUT, 2.0), (T_CUT + .42, 0)], t)
def vig(t): return keys([(0, .62), (T["blood"], .55), (T["blur"], .42), (T["sleep"], .32), (T_EYE_OUT, .36), (T_CUT, .2), (T_CUT + .42, .62)], t)

def network(t):
    """inside the head: geometric brain + neuron network; nodes go dark as oxygen runs out (stylized, SCHEMATIC)"""
    R_ = rnd(9); s = ""
    if not T_NET0 <= t < T_EYE_OUT: return ""                     # hard cut in, hard cut out
    o = 1.0
    nodes = []
    while len(nodes) < 64:
        x, y = R_.uniform(-330, 330), R_.uniform(-250, 250)
        if (x / 340) ** 2 + (y / 260) ** 2 < 1 and abs(x) > 14: nodes.append((540 + x, 900 + y, R_.random()))
    s += f'<rect width="1080" height="1920" fill="#060A1C"/><circle cx="540" cy="900" r="560" fill="url(#brainGlow)"/>'
    s += ('<path d="M250,1180 Q200,980 240,800 Q300,520 560,470 Q820,470 900,700 Q930,800 890,860 L940,960 Q900,990 880,1000 L890,1060 Q870,1090 850,1100 '
          'Q860,1160 800,1170 L700,1170 Q680,1250 690,1330" fill="none" stroke="#3A5A8A" stroke-width="10" stroke-linecap="round" opacity=".8"/>')   # head profile (facing right)
    s += '<path d="M540,640 C380,600 220,700 210,860 C200,1000 300,1120 430,1150 C470,1160 510,1140 540,1120 C570,1140 610,1160 650,1150 C780,1120 880,1000 870,860 C860,700 700,600 540,640Z" fill="#0E1A3A" stroke="#3DE8FF" stroke-width="4" opacity=".7"/>'
    s += '<path d="M540,650 L540,1120" stroke="#3DE8FF" stroke-width="3" opacity=".4"/>'
    for k in range(5): s += f'<path d="M{300+k*10},{760+k*60} Q{420},{720+k*70} 530,{780+k*55}" stroke="#2A6A9A" stroke-width="3" fill="none" opacity=".5"/><path d="M{780-k*10},{760+k*60} Q{660},{720+k*70} 550,{780+k*55}" stroke="#2A6A9A" stroke-width="3" fill="none" opacity=".5"/>'
    dead = e_io((t - T["brain"]) / (T["oxygen"] + .3 - T["brain"])) * .78
    for i, (x, y, r_) in enumerate(nodes):
        for j, (x2, y2, _) in enumerate(nodes):
            if i < j and (x - x2) ** 2 + (y - y2) ** 2 < 120 ** 2:
                alive = (r_ > dead) and (_ > dead)
                s += f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{"#3DE8FF" if alive else "#2A3550"}" stroke-width="{2.4 if alive else 1.4}" opacity="{.6 if alive else .4}"/>'
    for x, y, r_ in nodes:
        alive = r_ > dead; flick = alive and r_ - dead < .06
        col = "#E8FBFF" if alive else "#3A4560"
        if alive: s += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="18" fill="#3DE8FF" opacity="{.25 + .2*math.sin(t*6+r_*20):.2f}"/>'
        s += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{7 if alive else 5}" fill="{col}" opacity="{(.4+.6*abs(math.sin(t*40))) if flick else 1:.2f}"/>'
    o2 = 1 - e_io((t - T["brain"]) / 2.2) * .85          # oxygen particles drifting in, fewer and fewer
    for k in range(40):
        if R_.random() > o2: continue
        u = (t * .25 + k / 40) % 1; x = 540 + 260 * math.sin(k * 2.3) * (1 - u); y = 1500 - u * 560
        s += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="6" fill="#9FD8FF" opacity="{.8*(1-u):.2f}"/>'
    s += '<text x="540" y="1290" text-anchor="middle" font-family="Poppins" font-weight="700" font-size="30" fill="#5A7AA8" letter-spacing="6">SCHEMATIC</text>'
    return f'<g opacity="{o:.3f}">{s}</g>'

def hud(t):
    """heart icon + BPM + ECG strip (screen space). Red = the heartbeat, the film's one accent."""
    o = e_io((t - T["heart"]) / .3) * (1 - e_io((t - T_EYE_IN) / .3)) + e_io((t - T_EYE_OUT) / .4)
    if o <= 0 or t >= T_CUT: return ""
    last = [b for b in BEATS if b <= t]; bpm = 0 if t > T["heart2"] + .6 else keys(BPM, t)
    pulse = 1 + .18 * math.exp(-((t - last[-1]) / .08) ** 2) if last else 1
    s = f'<g opacity="{clamp(o):.2f}">'
    s += f'<g transform="translate(150 226) scale({pulse:.3f})"><path d="M0,22 C-46,-8 -30,-46 0,-24 C30,-46 46,-8 0,22Z" fill="#FF3B3B" stroke="#0A0612" stroke-width="5"/></g>'
    s += f'<text x="206" y="246" font-family="Poppins" font-weight="700" font-size="60" fill="#FFFFFF" stroke="#0A0612" stroke-width="9" style="paint-order:stroke">{bpm:.0f}</text>'
    s += f'<text x="{206+38*len(str(int(bpm)))+14}" y="246" font-family="Poppins" font-weight="700" font-size="30" fill="#FF8A8A" stroke="#0A0612" stroke-width="6" style="paint-order:stroke">BPM</text>'
    pts = []
    for i in range(121):
        tau = t - 2.4 + i * .02; v = 0
        for b in BEATS:
            if b > t: break
            d = tau - b
            v += -70 * math.exp(-(d / .012) ** 2) + 22 * math.exp(-((d - .03) / .015) ** 2) + -14 * math.exp(-((d - .2) / .05) ** 2)
        pts.append(f"{560+i*3.6:.1f},{226+v:.1f}")
    s += f'<polyline points="{" ".join(pts)}" fill="none" stroke="#0A0612" stroke-width="10" stroke-linejoin="round"/><polyline points="{" ".join(pts)}" fill="none" stroke="#FF3B3B" stroke-width="5" stroke-linejoin="round"/>'
    return s + "</g>"

KEYW = {"stabs": "#FF3B3B", "london": "#FFC870", "pounding": "#FF3B3B", "blood": "#FF3B3B", "cold": "#9FD8FF", "sweaty": "#9FD8FF", "blur": "#3DE8FF",
        "shake": "#FFC870", "weak": "#FFC870", "thirsty": "#FFC870", "sleep": "#B9A0FF", "exhausted": "#B9A0FF", "brain": "#3DE8FF", "oxygen": "#3DE8FF",
        "heart": "#FF3B3B", "stop": "#FF3B3B", "consciousness": "#B9A0FF", "fail": "#FF3B3B"}
def caption(t):
    if t >= T_CUT: return ""
    cur = None
    for i, w in enumerate(W_):
        nxt = W_[i + 1]["t0"] if i + 1 < len(W_) else w["t1"] + .5
        if w["t0"] <= t < min(nxt, w["t1"] + .4): cur = w; break
    if not cur: return ""
    raw = cur["w"].strip(".,").lower(); txt = cur["w"].strip(".,").upper()
    col = KEYW.get(raw, "#FFFFFF"); fs = 96 if len(txt) < 11 else 80
    sc = .8 + .2 * e_back(clamp((t - cur["t0"]) / .09), 2.2)
    dis = e_io((t - T["thirsty"]) / .6) * (1 - e_io((t - T["but"]) / .3))   # beat 4: words dissolve
    u = clamp((t - cur["t0"]) / max(.2, cur["t1"] - cur["t0"] + .3))
    op = 1 - dis * .75 * u; dy = -dis * 26 * u; fb = dis * 5 * u
    flt = f' filter="url(#capblur)"' if fb > .3 else ""
    return (f'<g transform="translate(540 {1520+dy:.1f}) scale({sc:.3f})" opacity="{op:.2f}"{flt}><text font-family="Poppins" font-weight="700" font-size="{fs}" text-anchor="middle" fill="#000" opacity=".45" transform="translate(5 7)">{txt}</text>'
            f'<text font-family="Poppins" font-weight="700" font-size="{fs}" text-anchor="middle" fill="{col}" stroke="#0A0612" stroke-width="13" stroke-linejoin="round" style="paint-order:stroke">{txt}</text></g>'), fb
def hook(t):
    o = 1 - e_io((t - 2.2) / .35)
    if o <= 0: return ""
    s = f'<g opacity="{o:.2f}">'
    for i, line in enumerate(("WHAT BLEEDING OUT", "FEELS LIKE")):
        s += f'<text x="540" y="{250+i*100}" text-anchor="middle" font-family="Poppins" font-weight="700" font-size="86" fill="{"#FFFFFF" if i == 0 else "#FF3B3B"}" stroke="#0A0612" stroke-width="14" stroke-linejoin="round" style="paint-order:stroke">{line}</text>'
    return s + "</g>"

GRAD = ('<radialGradient id="brainGlow"><stop offset="0" stop-color="#1E4A8A" stop-opacity=".55"/><stop offset="1" stop-color="#060A1C" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="hoodG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#C85410"/><stop offset=".45" stop-color="#FF7A1A"/><stop offset=".8" stop-color="#FF9A3E"/><stop offset="1" stop-color="#FFC27A"/></linearGradient>'
        '<linearGradient id="rimG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3DE8FF" stop-opacity=".55"/><stop offset=".12" stop-color="#3DE8FF" stop-opacity="0"/><stop offset="1" stop-color="#3DE8FF" stop-opacity="0"/></linearGradient>'
        '<radialGradient id="skinG" cx=".65" cy=".35" r=".8"><stop offset="0" stop-color="#F4C49A"/><stop offset=".6" stop-color="#D99A6C"/><stop offset="1" stop-color="#A86A44"/></radialGradient>'
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#140E3A"/><stop offset=".6" stop-color="#2E2272"/><stop offset="1" stop-color="#4A2E86"/></linearGradient>'
        '<radialGradient id="vg" cx=".5" cy=".45" r=".75"><stop offset="0" stop-color="#000" stop-opacity="0"/><stop offset="VG" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#05030C" stop-opacity=".92"/></radialGradient>'
        '<radialGradient id="edgeM" cx=".5" cy=".45" r=".7"><stop offset=".35" stop-color="#000"/><stop offset="1" stop-color="#FFF"/></radialGradient>'
        '<linearGradient id="warm" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FF9A4A" stop-opacity=".35"/><stop offset=".5" stop-color="#808080" stop-opacity="0"/><stop offset="1" stop-color="#2A4AFF" stop-opacity=".3"/></linearGradient>'
        '<filter id="capblur"><feGaussianBlur stdDeviation="4"/></filter>')

def frame(t):
    kend = e_in(clamp((t - T_CUT) / .42))                              # loop: the look returns to the opening state
    st = hero_state(t); c = cam(t, st)
    c2 = cam(t + 1 / FPS, st); vx = (c2[0] - c[0]) * c[2]; vy = (c2[1] - c[1]) * c[2]
    mbx, mby = min(45, abs(vx) * .5), min(30, abs(vy) * .5)
    att, att_sh = attacker(t)
    world = lay("far", c) + lay("mid", c)
    world += f'<g transform="{layer_xf(.8, c)}"><use href="#L_near" x="{LAYERS["near"][0]}" y="{LAYERS["near"][1]}"/>{att_sh}</g>'
    world += rain(t, c, .6, 70, 26, 1.6, .35, 1, 1500)
    world += lay("street", c)
    if t < T["stab"] + 6:   # passers-by in the back, ignoring you
        world += f'<g transform="{layer_xf(.95, c)}">' + walker(t, 1450, -120, "P1", 1) + walker(t, 1950, -105, "P2", 2) + "</g>"
    world += f'<g transform="{layer_xf(1, c)}">{blood_svg(t)}{hero_svg(t, st)}{att}</g>'
    world += rain(t, c, 1.0, 60, 44, 2.4, .42, 2, 1900)
    if c[2] < 2.4: world += lay("fg", c)
    world += rain(t, c, 1.5, 22, 90, 4.5, .3, 3, 2500)
    b = blur(t); s_ = sat(t)
    defs = PUD_DEFS + PIX + CAST_DEFS + GRAD.replace('offset="VG"', f'offset="{vig(t):.3f}"')
    defs += '<filter id="attb" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9 4"/></filter>'
    # ONE filter graph (render optimizer): the world is blurred once; soft edges and double-vision ghosts are built from that result
    edge = (e_io((t - T["cold"]) / 2) * (1 - e_io((t - T_EYE_IN) / .4)) + e_io((t - T_EYE_OUT) / 2) * .6) * (1 - kend)
    dv = e_io((t - T["thirsty"]) / 1.0) * (1 - e_io((t - T_EYE_IN) / .3))
    bx, by = b + mbx, b + mby
    g = (f'<feGaussianBlur in="SourceGraphic" stdDeviation="{bx:.2f} {by:.2f}" edgeMode="duplicate" result="b0"/>' if max(bx, by) > .05 else "")
    g += f'<feColorMatrix in="{"b0" if g else "SourceGraphic"}" type="saturate" values="{s_:.3f}" result="A"/>'
    merge = '<feMergeNode in="A"/>'
    if edge > .02:
        eb = math.sqrt(max(1., 256 - b * b))
        g += (f'<feGaussianBlur in="A" stdDeviation="{eb:.2f}" edgeMode="duplicate" result="eb"/><feFlood x="280" y="400" width="520" height="860" flood-color="#fff" result="fl"/><feGaussianBlur in="fl" stdDeviation="220" result="flb"/>'
              f'<feComponentTransfer in="flb" result="mk"><feFuncA type="table" tableValues="1 0"/></feComponentTransfer><feComposite in="eb" in2="mk" operator="in" result="e1"/>'
              f'<feComponentTransfer in="e1" result="E"><feFuncA type="linear" slope="{clamp(edge):.3f}"/></feComponentTransfer>')
        merge += '<feMergeNode in="E"/>'
    if dv > .02:
        for k, (dx, op) in enumerate(((22, .32), (44, .16))):
            ox = dx * math.sin(t * 1.4 + k) * dv; oy = dx * .3 * math.cos(t * 1.1) * dv
            g += f'<feOffset in="A" dx="{ox:.1f}" dy="{oy:.1f}" result="o{k}"/><feComponentTransfer in="o{k}" result="G{k}"><feFuncA type="linear" slope="{op*dv:.3f}"/></feComponentTransfer>'
            merge += f'<feMergeNode in="G{k}"/>'
    defs += f'<filter id="look" x="0" y="0" width="1080" height="1920" filterUnits="userSpaceOnUse">{g}<feMerge>{merge}</feMerge></filter>'
    defs += '<rect id="edgeMR" width="1080" height="1920" fill="url(#edgeM)"/>'
    defs += f'<g id="W"><rect width="1080" height="1920" fill="url(#sky)"/>{world}</g>'
    body = '<use href="#W" filter="url(#look)"/>'
    mzd, mzb = mosaic(t, c); defs += mzd; body += mzb             # censor on top of everything (ghosts never show the wound)
    ov = '<rect width="1080" height="1920" fill="url(#warm)" style="mix-blend-mode:soft-light" opacity="{:.2f}"/>'.format(1 - e_io((t - T["blood"]) / 6) * .8 * (1 - kend))
    cold = e_io((t - T["blood"]) / 6) * (1 - kend)
    if cold > .01: ov += f'<rect width="1080" height="1920" fill="#4A6AA8" style="mix-blend-mode:soft-light" opacity="{.55*cold:.2f}"/>'
    if T["but"] < t < T_CUT:                         # very far siren light on the wall (approaches, never arrives)
        k = e_io((t - T["organs"]) / 3) * .5 * (.5 + .5 * math.sin(t * 9))
        if k > .01: ov += f'<rect width="1080" height="1920" fill="#2A5AFF" style="mix-blend-mode:screen" opacity="{k*.25:.2f}"/>'
    ov += '<rect width="1080" height="1920" fill="url(#vg)"/>'
    # eye -> pupil -> network (match cut by shape) and back
    ov += network(t)
    if 0 <= t - T["stab"] < .12: ov += f'<rect width="1080" height="1920" fill="#FFF6F0" opacity="{.85*(1-(t-T["stab"])/.12):.2f}"/>'
    ov += hud(t) + explainers(t)
    cap = caption(t)
    if cap: ov += cap[0]
    ov += puddle(t) + hook(t)
    bri = 1 - e_io((t - T["fail"]) / 2) * .35 * (1 - kend)
    if bri < .99: ov += f'<rect width="1080" height="1920" fill="#000" opacity="{1-bri:.2f}"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920"><defs>{defs}</defs>'
            f'<rect width="1080" height="1920" fill="#140E3A"/>{body}{ov}</svg>')

# ======================= active ragdoll from the knee-buckle to the end (whole body physics) =======================
import ragdoll as RD
T_SIM = T["weak"] - .05
SIM_HZ = 240
def rig_world(t):
    """world positions of the ragdoll particles from the keyframed rig at time t (r = 0)"""
    st = anim_state(t); p = st["p"]; q = p.get("q", 0); qs = 1 - .2 * q; hd = p.get("hipDrop", 0); hy = -470 + hd
    lr = p.get("lean", 0) + p.get("sway", 0)
    def U(v):   # upper-body local (group coords) -> figure local
        w = rot2((8 * q + v[0] * qs, v[1] + 470), lr); return (w[0], w[1] + hy)
    def W(v): return (st["tx"] + v[0] * SH, st["ty"] + v[1] * SH)
    P = [None] * 11
    P[RD.PELV] = W((0, hy)); P[RD.NECK] = W(U((0, -790))); P[RD.HEAD] = W(U((0, -925)))
    for hx_, (a1, a2), kn, an in ((34 - 22 * q, p.get("legL", (0, 0)), RD.KN_N, RD.AN_N), (-34 + 18 * q, p.get("legR", (0, 0)), RD.KN_F, RD.AN_F)):
        k_, a_ = fk2((hx_, hy), a1, 230, a2, 220); P[kn] = W(k_); P[an] = W(a_)
    for sh, arm, hand, el, ha in (((80, -790), p["armL"], p["handL"], RD.EL_N, RD.HA_N), ((-80, -790), p["armR"], p["handR"], RD.EL_F, RD.HA_F)):
        e_, h_ = hand if hand else fk2(sh, arm[0], 150, arm[1], 140)
        nk = (0, -790)   # arms hang from the neck particle in the sim: keep their offset from the shoulder
        P[el] = W(U((e_[0] - sh[0] + nk[0], e_[1] - sh[1] + nk[1]))); P[ha] = W(U((h_[0] - sh[0] + nk[0], h_[1] - sh[1] + nk[1])))
    return P
def pull_k(t):
    """how hard the body follows the keyframed animation (1 = glued, 0 = pure ragdoll)"""
    return .22 * (1 - e_io((t - T_F0) / .12))
CORE = (RD.PELV, RD.NECK, RD.KN_N, RD.KN_F, RD.AN_N, RD.AN_F)
def muscles(t):
    if t < T_F0: return {}
    if t < T_KNEEL + .05:      # legs give way: knees fold, upper body tries to stay up, one hand on the wound
        u = clamp((t - T_SIM) / .6)
        return {"hip_n": (lerp(5, 14, u), .3), "hip_f": (lerp(2, 10, u), .3), "knee_n": (-125, lerp(.25, .02, u)), "knee_f": (-115, lerp(.25, .02, u)),
                "neck": (-18, .3), "sho_n": (28, .35), "elb_n": (125, .45), "sho_f": (40, .25), "elb_f": (25, .2)}
    if t < T_F0:               # kneeling: sways, wound hand, other hand down to the pavement
        w = math.sin(t * .9) * 5 + math.sin(t * 2.3) * 2
        return {"hip_n": (12 + w, .34), "hip_f": (8 + w, .34), "knee_n": (-112, .3), "knee_f": (-104, .3), "neck": (-22 + 10 * math.sin(t * .7), .22),
                "sho_n": (28, .3), "elb_n": (125, .4), "sho_f": (45, .22), "elb_f": (20, .2)}
    d = t - T_F0               # gone: tips forward as one tired mass (some tone left), arms half-reach, then limp and still
    if d < .9: return {"hip_n": (18, .06), "hip_f": (14, .06), "knee_n": (-105, .08), "knee_f": (-98, .08), "neck": (-15, .05),
                       "sho_n": (100, .02), "sho_f": (120, .02), "elb_n": (85, .06), "elb_f": (95, .06)}   # elbows give way: no rigid strut
    if d < 4.0: return {"sho_n": (150, .012), "elb_n": (35, .012), "sho_f": (8, .015), "elb_f": (8, .015)}   # legs: gravity only      # one arm by the head, one along the body
    return {}
def _simulate():
    rd = RD.Ragdoll(rig_world(T_SIM), SH, GY); rd.relax()
    out = []; n = int((DUR - T_SIM) * SIM_HZ) + 2; ev = {}
    for i in range(n):
        t = T_SIM + i / SIM_HZ
        if abs(t - T_F0) < .5 / SIM_HZ:                        # the final tip: a small forward push on the chest/head
            for k in (RD.NECK, RD.HEAD): rd.o[k][0] -= 2.2 * SH
        rd.step(1 / SIM_HZ, muscles(t))
        k = pull_k(t)
        if k > 1e-3:                                          # animation-driven: springs to the keyframed pose (core firm, hands/head lag)
            A = rig_world(min(t, T_F0 - .01))
            for j, (q, a) in enumerate(zip(rd.p, A)):
                kk = k if j in CORE else k * .35
                q[0] += (a[0] - q[0]) * kk; q[1] += (a[1] - q[1]) * kk
        if "kneel" not in ev and (rd.contact[RD.KN_N] or rd.contact[RD.KN_F]): ev["kneel"] = t
        if t > T_F0 and "land" not in ev and (rd.contact[RD.NECK] or rd.contact[RD.HEAD]): ev["land"] = t
        out.append([tuple(q) for q in rd.p])
    return out, ev
SIM, SIM_EV = _simulate()
LAND = SIM_EV.get("land", T_LAND); SETTLE = .6
def _raw(t):
    fr = (min(t, DUR) - T_SIM) * SIM_HZ; i = int(clamp(fr, 0, len(SIM) - 2)); u = clamp(fr - i)
    return [(lerp(a[0], b[0], u), lerp(a[1], b[1], u)) for a, b in zip(SIM[i], SIM[i + 1])]
def _rest():
    """relaxed prone rest pose on the pavement, built where the body actually landed"""
    P = _raw(LAND + .25); s = SH; sg = 1 if P[RD.NECK][0] > P[RD.PELV][0] else -1; px = P[RD.PELV][0]
    R = [None] * 11
    R[RD.PELV] = (px, GY - 52 * s); R[RD.NECK] = (px + sg * 318 * s, GY - 46 * s); R[RD.HEAD] = (R[RD.NECK][0] + sg * 126 * s, GY - 64 * s)
    R[RD.KN_N] = (px - sg * 228 * s, GY - 26 * s); R[RD.AN_N] = (R[RD.KN_N][0] - sg * 218 * s, GY - 24 * s)
    R[RD.KN_F] = (px - sg * 215 * s, GY - 30 * s); R[RD.AN_F] = (R[RD.KN_F][0] - sg * 190 * s, GY - 110 * s)      # one calf resting a bit raised
    R[RD.EL_N] = (R[RD.NECK][0] + sg * 140 * s, GY - 26 * s); R[RD.HA_N] = (R[RD.EL_N][0] + sg * 120 * s, GY - 40 * s)   # arm past the head
    R[RD.EL_F] = (R[RD.NECK][0] - sg * 148 * s, GY - 24 * s); R[RD.HA_F] = (R[RD.EL_F][0] - sg * 136 * s, GY - 22 * s)   # arm along the body
    return R
REST = _rest()
def sim_at(t):
    if t <= LAND: return _raw(t)
    u = e_io((t - LAND) / SETTLE)                                  # impact bounce, then settles into the rest pose
    return [(lerp(a[0], b[0], u), lerp(a[1], b[1], u)) for a, b in zip(_raw(min(t, LAND + SETTLE)), REST)]
def hero_state(t):
    """keyframed until the knees buckle, then the ragdoll drives the whole rig (legs FK, hands IK, head tilt, body rotation)"""
    if t < T_SIM: 
        st = anim_state(t); return st
    P = sim_at(t); pel, nek, hed = P[RD.PELV], P[RD.NECK], P[RD.HEAD]
    r = math.degrees(math.atan2(nek[0] - pel[0], -(nek[1] - pel[1])))
    o = rot2((0, -470 * SH), r); tx, ty = pel[0] - o[0], pel[1] - o[1]
    def L(Q): return rot2(((Q[0] - tx) / SH, (Q[1] - ty) / SH), -r)
    p = hero_params(t)
    q = 1.0; qs = .8
    for key, hx_, kn, an in (("legL", 12, RD.KN_N, RD.AN_N), ("legR", -16, RD.KN_F, RD.AN_F)):
        K, A = L(P[kn]), L(P[an]); a1 = RD.ang((hx_, -470), K); a2 = RD.wrap(RD.ang(K, A) - a1)
        p[key] = (a1, a2)
    N = L(nek)
    for key, sh, el, ha in (("handL", (72, -790), RD.EL_N, RD.HA_N), ("handR", (-56, -790), RD.EL_F, RD.HA_F)):
        E, H = L(P[el]), L(P[ha])
        g = lambda Q: ((sh[0] + Q[0] - N[0] - 8) / qs, sh[1] + Q[1] - N[1])
        p[key] = (g(E), g(H))
    p.update(q=q, footL=None, footR=None, hipDrop=0, lean=0, sway=0, kneel=False, look=.5,
             tilt=-RD.wrap(RD.ang(nek, hed) - RD.ang(pel, nek)) * .9, back=False)
    if t > T_F0: p["expr"] = "pain" if t < SIM_EV.get("land", T_LAND) + .3 else "sigh"
    return dict(p=p, r=r, tx=tx, ty=ty, head=hed, eye=(hed[0] + 10 * SH, hed[1]), center=((pel[0] + nek[0]) / 2, (pel[1] + nek[1]) / 2), x=pel[0])

# ======================= blood (stylized + censored): drips while kneeling, spreading pool after the fall =======================
from functools import lru_cache
DRIP0, DRIP_DT = T["blood"] + .4, .42
def hand_world(t):
    return sim_at(t)[RD.HA_N] if t >= T_SIM else rig_world(t)[RD.HA_N]
@lru_cache(maxsize=None)
def drip(i):
    te = DRIP0 + i * DRIP_DT + .13 * math.sin(i * 7.1); hx, hy = hand_world(te)
    fall = math.sqrt(max(1, 2 * (GY - hy) / 2600)); return te, hx + 3 * math.sin(i * 3.3), hy + 20, te + fall ** .5 * .25 + .05
def blood_svg(t):
    s = ""; land = SIM_EV.get("land", T_LAND)
    n = int((min(t, land) - DRIP0) / DRIP_DT) + 1 if t > DRIP0 else 0
    for i in range(max(0, n)):
        te, x0, y0, tl = drip(i)
        if t < tl:     # falling drop
            u = (t - te) / (tl - te); y = lerp(y0, GY - 4, u * u)
            s += f'<ellipse cx="{x0:.1f}" cy="{y:.1f}" rx="5" ry="8" fill="#6A0A14"/>'
        else:          # splat on the wet pavement
            r_ = 10 + 6 * math.sin(i * 1.7) ** 2
            s += f'<ellipse cx="{x0:.1f}" cy="{GY+4:.1f}" rx="{r_*1.6:.1f}" ry="{r_*.45:.1f}" fill="#4A0710" opacity=".9"/>'
    if t > land:       # pool spreading from under the chest, pixelated (mosaic) + CENSORED tag
        cx = lerp(sim_at(land)[RD.PELV][0], sim_at(land)[RD.NECK][0], .55)
        g = math.sqrt(clamp((t - land) / 9)); R = 40 + 380 * g
        blob = " ".join(f"{cx + R * (1 + .18 * math.sin(k * 2.7 + 1)) * math.cos(a):.1f},{GY + 26 + R * .26 * (1 + .15 * math.cos(k * 1.9)) * math.sin(a):.1f}"
                        for k, a in enumerate([j * math.pi / 9 for j in range(18)]))
        s += f'<g filter="url(#poolB)"><polygon points="{blob}" fill="#5A0814"/><ellipse cx="{cx-R*.25:.1f}" cy="{GY+10:.1f}" rx="{R*.4:.1f}" ry="{R*.05:.1f}" fill="#E06070" opacity=".45"/></g>'
    return s
PIX = ('<filter id="poolB" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="7"/></filter>'
       '<filter id="pix" x="0" y="0" width="100%" height="100%"><feFlood x="5" y="5" width="9" height="9"/><feComposite width="18" height="18"/>'
       '<feTile result="a"/><feComposite in="SourceGraphic" in2="a" operator="in"/><feMorphology operator="dilate" radius="9"/></filter>')

# ======================= mosaic censor that tracks the wound (hand on the side), then the body + pool after the fall =======================
def w2s(P, c):
    """world (f = 1 layer) -> screen"""
    cx, cy, z, r, sx, sy = c
    x, y = (P[0] - cx) * z, (P[1] - cy) * z
    rr = math.radians(r); return (540 + sx + x * math.cos(rr) - y * math.sin(rr), 960 + sy + x * math.sin(rr) + y * math.cos(rr))
def wound(t):
    """world centre + radius of the censored area: a fixed point on the torso (the stab site, side of the belly), never the face"""
    P = sim_at(t) if t >= T_SIM else rig_world(t)
    pel, nek = P[RD.PELV], P[RD.NECK]
    ux, uy = nek[0] - pel[0], nek[1] - pel[1]; L = math.hypot(ux, uy) or 1; ux, uy = ux / L, uy / L
    fx, fy = -uy, ux                                               # torso 'front' (toward +x when upright, toward the ground when prone)
    return (pel[0] + ux * L * .32 + fx * 34 * SH, pel[1] + uy * L * .32 + fy * 34 * SH), 72 * SH
def mosaic(t, c):
    if not (T["stab"] + .08 < t < T_CUT) or T_NET0 - .05 < t < T_EYE_OUT + .1: return "", ""
    P, R = wound(t); x, y = w2s(P, c); rs = R * c[2]
    if x + rs < 0 or x - rs > 1080 or y + rs < 0 or y - rs > 1920: return "", ""
    bs = max(10, min(46, 16 * c[2] ** .6))                     # block size grows a little with the zoom
    x0, y0 = x - rs * 1.15, y - rs * .8
    flt = (f'<filter id="mz" filterUnits="userSpaceOnUse" x="{x0:.0f}" y="{y0:.0f}" width="{rs*2.3:.0f}" height="{rs*1.6:.0f}">'
           f'<feFlood x="{x0+bs/2:.1f}" y="{y0+bs/2:.1f}" width="2" height="2"/><feComposite width="{bs:.1f}" height="{bs:.1f}"/><feTile result="a"/>'
           f'<feComposite in="SourceGraphic" in2="a" operator="in"/><feMorphology operator="dilate" radius="{bs/2:.1f}"/><feColorMatrix type="saturate" values="{sat(t):.3f}"/></filter>'
           f'<clipPath id="mzc"><ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rs*1.1:.1f}" ry="{rs*.8:.1f}"/></clipPath>')
    return flt, '<g clip-path="url(#mzc)"><use href="#W" filter="url(#mz)"/></g>'

# ======================= explainer graphics (screen space, KazChart cards) + loop seam =======================
FONT = 'font-family="Poppins" font-weight="700"'
def _txt(x, y, s, size, col="#FFFFFF", anchor="middle", sw=8):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" {FONT} font-size="{size}" fill="{col}" stroke="#0A0612" stroke-width="{sw}" stroke-linejoin="round" style="paint-order:stroke">{s}</text>'
def _card(t, t0, t1):
    """pop-in / fade-out envelope -> (opacity, scale)"""
    if not t0 - .01 < t < t1: return 0, 0
    return clamp((t - t0) / .18) * clamp((t1 - t) / .25), .85 + .15 * e_back(clamp((t - t0) / .3), 2.0)
LOST = [(0, 0), (T["stab"], 0), (T["heart"], 8), (T["blood"], 15), (T["cold"], 20), (T["blur"], 27), (T["weak"], 31), (T["disoriented"], 35),
        (T["exhausted"], 40), (T["brain"], 42), (T["fail"], 45), (T["heart2"], 48)]
def stage(p):
    return ("HEART SPEEDS UP" if p < 30 else "CONFUSION, BP DROPS" if p < 40 else "LIFE-THREATENING")
def blood_card(t):
    """silhouette with the remaining blood draining + % lost (ATLS hemorrhage classes, approx.)"""
    o, sc = _card(t, T["blood"] - .1, T_EYE_IN - .15)
    o2, sc2 = _card(t, T_EYE_OUT + .2, T["organs"] - .35)
    if o2 > o: o, sc = o2, sc2
    if o <= 0: return ""
    lost = keys(LOST, t); lvl = 1 - lost / 100
    body = ("M0,-250 a46,46 0 1 1 0.1,0 Z M-62,-190 Q0,-206 62,-190 L74,-40 L54,-36 L46,-140 L40,30 L36,200 L8,200 L0,60 L-8,200 L-36,200 L-40,30 L-46,-140 L-54,-36 L-74,-40 Z")
    top, bot = -296, 200; y_l = bot - (bot - top) * lvl
    s = f'<g opacity="{o:.2f}" transform="translate(900 640) scale({sc:.3f})">'
    s += f'<rect x="-160" y="-375" width="320" height="720" rx="26" fill="#0E0A1E" opacity=".78" stroke="#FFFFFF" stroke-opacity=".25" stroke-width="3"/>'
    s += f'<clipPath id="bodyc"><path d="{body}"/></clipPath><path d="{body}" fill="#2A2440"/>'
    s += f'<g clip-path="url(#bodyc)"><rect x="-90" y="{y_l:.1f}" width="180" height="{bot-y_l+10:.1f}" fill="#E02A3A"/>'
    s += f'<path d="M-90,{y_l:.1f} Q-45,{y_l-8*math.sin(t*4):.1f} 0,{y_l:.1f} T90,{y_l:.1f}" fill="none" stroke="#FF8A96" stroke-width="5"/></g>'
    s += f'<path d="{body}" fill="none" stroke="#FFFFFF" stroke-width="5"/>'
    s += _txt(0, -318, "BLOOD LOST", 42, "#FFFFFF") + _txt(0, 270, f"{lost:.0f}%", 76, "#FF4A5A")
    s += _txt(0, 318, stage(lost), 27, "#FFD2D6", sw=6)
    return s + "</g>"
def heart_card(t):
    o, sc = _card(t, T["heart"] - .05, T["hands"] - .2)
    if o <= 0: return ""
    last = [b for b in BEATS if b <= t]; k = 1 + .2 * math.exp(-((t - last[-1]) / .07) ** 2) if last else 1
    s = f'<g opacity="{o:.2f}" transform="translate(250 640) scale({sc:.3f})"><circle r="170" fill="#0E0A1E" opacity=".8" stroke="#FF4A5A" stroke-width="5"/>'
    s += f'<g transform="scale({k:.3f})"><path d="M0,70 C-130,-10 -90,-120 0,-60 C90,-120 130,-10 0,70Z" fill="#E02A3A" stroke="#0A0612" stroke-width="6"/>'
    s += '<path d="M-10,-62 Q-14,-110 10,-118 M14,-66 Q30,-112 54,-104" stroke="#E02A3A" stroke-width="16" fill="none" stroke-linecap="round"/>'
    s += '<path d="M-36,-30 Q-50,0 -30,26" stroke="#FF9AA6" stroke-width="7" fill="none" opacity=".7"/></g>'
    s += _txt(0, 232, "PUMPING FASTER", 46, "#FFFFFF") + _txt(0, 278, "to keep blood moving", 30, "#FFD2D6", sw=6)
    return s + "</g>"
def vaso_card(t):
    """why you go cold: vessels in the arms and legs tighten, blood is pulled to the core"""
    o, sc = _card(t, T["cold"] - .25, T["vision"] - .2)
    if o <= 0: return ""
    u = e_io((t - T["cold"]) / 1.0)
    s = f'<g opacity="{o:.2f}" transform="translate(250 600) scale({sc:.3f})"><rect x="-200" y="-330" width="400" height="700" rx="26" fill="#0E0A1E" opacity=".8" stroke="#9FD8FF" stroke-opacity=".5" stroke-width="3"/>'
    s += '<path d="M0,-250 a46,46 0 1 1 0.1,0 Z" fill="#2A2440" stroke="#fff" stroke-width="4"/>'
    s += '<path d="M-62,-190 Q0,-206 62,-190 L54,30 L-54,30Z" fill="#E02A3A" stroke="#fff" stroke-width="4"/>'
    for sg in (-1, 1):
        col = f'#{int(lerp(0xE0, 0x6A, u)):02X}{int(lerp(0x2A, 0xB8, u)):02X}{int(lerp(0x3A, 0xFF, u)):02X}'
        s += f'<path d="M{62*sg},-185 L{130*sg},-20 L{150*sg},40" fill="none" stroke="#fff" stroke-width="30" stroke-linecap="round"/><path d="M{62*sg},-185 L{130*sg},-20 L{150*sg},40" fill="none" stroke="{col}" stroke-width="22" stroke-linecap="round"/>'
        s += f'<path d="M{30*sg},30 L{40*sg},240" fill="none" stroke="#fff" stroke-width="34" stroke-linecap="round"/><path d="M{30*sg},30 L{40*sg},240" fill="none" stroke="{col}" stroke-width="26" stroke-linecap="round"/>'
        for (ax, ay) in ((140 * sg, 30), (40 * sg, 230)):         # arrows: blood flows back to the core
            k = (t * .9 + (.5 if sg > 0 else 0)) % 1; px, py = lerp(ax, 0, k), lerp(ay, -80, k)
            s += f'<circle cx="{px:.0f}" cy="{py:.0f}" r="9" fill="#FF6A7A" opacity="{u*(1-k):.2f}"/>'
    s += _txt(0, -280, "COLD, PALE SKIN", 40, "#9FD8FF") + _txt(0, 300, "blood is pulled", 30, "#FFFFFF", sw=6) + _txt(0, 336, "to your vital organs", 30, "#FFFFFF", sw=6)
    return s + "</g>"
def organs_card(t):
    o, sc = _card(t, T["organs"] - .3, T_CUT)
    if o <= 0: return ""
    s = f'<g opacity="{o:.2f}" transform="translate(540 470) scale({sc:.3f})"><rect x="-420" y="-120" width="840" height="250" rx="26" fill="#0E0A1E" opacity=".78"/>'
    items = [("BRAIN", T["conscious"]), ("KIDNEYS", T["organs"] + .5), ("HEART", T["heart2"])]
    for i, (nm, td) in enumerate(items):
        x = -280 + i * 280; d = e_io((t - td) / .5); col = "#FF4A5A" if d < .5 else "#55506A"
        g = f'<g transform="translate({x} -10)" opacity="{1-.55*d:.2f}">'
        if nm == "BRAIN": g += f'<path d="M-60,10 Q-70,-60 0,-62 Q70,-60 60,10 Q40,40 0,34 Q-40,40 -60,10Z" fill="{col}" stroke="#fff" stroke-width="4"/><path d="M0,-58 L0,30 M-36,-30 Q-20,-10 -36,10 M36,-30 Q20,-10 36,10" stroke="#0A0612" stroke-width="4" fill="none"/>'
        elif nm == "KIDNEYS": g += ''.join(f'<path d="M{sx*20},-50 Q{sx*70},-60 {sx*60},0 Q{sx*70},50 {sx*20},40 Q{sx*40},0 {sx*20},-50Z" fill="{col}" stroke="#fff" stroke-width="4"/>' for sx in (-1, 1))
        else: g += f'<path d="M0,40 C-80,-10 -55,-75 0,-38 C55,-75 80,-10 0,40Z" fill="{col}" stroke="#fff" stroke-width="4"/>'
        if d > .6: g += '<path d="M-40,-40 L40,30 M40,-40 L-40,30" stroke="#FFFFFF" stroke-width="7" stroke-linecap="round" opacity=".8"/>'
        s += g + "</g>" + _txt(x, 104, nm, 38, "#FFFFFF" if d < .5 else "#8A8AA0", sw=7)
    return s + "</g>"
def o2_bar(t):
    if not (T_NET0 + .2 < t < T_NET1 - .2): return ""
    o = clamp((t - T_NET0 - .2) / .3) * clamp((T_NET1 - .2 - t) / .3); v = 1 - .75 * e_io((t - T["brain"]) / (T["oxygen"] + .3 - T["brain"]))
    col = "#3DE8FF" if v > .5 else "#FFB347" if v > .3 else "#FF4A5A"
    return (f'<g opacity="{o:.2f}" transform="translate(240 1380)">' + _txt(0, -20, "BRAIN OXYGEN", 36, "#FFFFFF", "start") +
            f'<rect x="0" y="0" width="600" height="34" rx="17" fill="#0A0F1C" stroke="#FFFFFF" stroke-width="3"/><rect x="5" y="5" width="{590*v:.0f}" height="24" rx="12" fill="{col}"/>'
            + _txt(600, -20, f"{v*100:.0f}%", 36, col, "end") + "</g>")
def puddle(t):
    return ""
    """the loop seam: a wet-pavement close-up (neon reflections + rain rings). Identical at t = 0 and t = DUR."""
    tm = t % DUR
    if t < .75: o = 1 - e_io((t - .35) / .4); dy = 900 * e_in(clamp((t - .35) / .4))
    elif t > T_CUT + .1: o = e_io((t - T_CUT - .1) / .4); dy = -900 * (1 - e_out(clamp((t - T_CUT - .1) / .45)))
    else: return ""
    if o <= 0: return ""
    s = f'<g opacity="{o:.3f}" transform="translate(0 {dy:.0f})"><rect width="1080" height="1920" fill="url(#pudG)"/>'
    for x, c, w in ((180, "#FF8A3D", 120), (420, "#3DE8FF", 80), (640, "#FF3D9A", 140), (880, "#FFC870", 90)):
        s += f'<rect x="{x-w/2}" y="0" width="{w}" height="1920" fill="{c}" opacity=".22" filter="url(#pudB)"/>'
    R_ = random.Random(11)
    for k in range(14):
        x0, y0, ph = R_.uniform(60, 1020), R_.uniform(200, 1800), R_.uniform(0, 1)
        a = (tm / 1.3 + ph) % 1
        s += f'<ellipse cx="{x0:.0f}" cy="{y0:.0f}" rx="{20+160*a:.0f}" ry="{6+48*a:.0f}" fill="none" stroke="#DDE6FF" stroke-width="3" opacity="{.6*(1-a):.2f}"/>'
    return s + "</g>"
PUD_DEFS = ('<linearGradient id="pudG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1C1638"/><stop offset="1" stop-color="#0C0A1C"/></linearGradient>'
            '<filter id="pudB" x="-50%" y="-10%" width="200%" height="120%"><feGaussianBlur stdDeviation="30 60"/></filter>')
def explainers(t): return heart_card(t) + vaso_card(t) + blood_card(t) + organs_card(t) + o2_bar(t)
