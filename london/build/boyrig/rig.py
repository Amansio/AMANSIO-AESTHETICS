"""Deterministic animation helpers: easing, keyframe tracks, lagged secondary motion, limb drawing."""
import math

def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def lerp(a, b, t): return a + (b - a) * t

# ---- easing
def e_lin(t): return t
def e_in(t): return t * t * t
def e_out(t): return 1 - (1 - t) ** 3
def e_io(t): return 4 * t * t * t if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
def e_back(t, s=1.4):   # ease-out with one overshoot
    t -= 1; return t * t * ((s + 1) * t + s) + 1
def e_spring(t, z=.45, w=14.0):   # damped spring settle (closed form), 0->1
    if t <= 0: return 0.0
    if t >= 1: return 1.0
    T = t * 1.0
    wd = w * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * T) * (math.cos(wd * T) + z / math.sqrt(1 - z * z) * math.sin(wd * T))
def e_snap(t): return 1 - (1 - t) ** 5
EASE = {"lin": e_lin, "in": e_in, "out": e_out, "io": e_io, "back": e_back, "spring": e_spring, "snap": e_snap}

def _mix(a, b, u):
    if isinstance(a, dict):
        return {k: _mix(a[k], b.get(k, a[k]), u) for k in a}
    if isinstance(a, (tuple, list)):
        return type(a)(_mix(x, y, u) for x, y in zip(a, b))
    if isinstance(a, str):
        return a if u < .5 else b
    return a + (b - a) * u

def kf(t, keys):
    """keys: [(t, value[, ease])]; ease applies to the segment ending at that key."""
    if t <= keys[0][0]: return keys[0][1]
    for i in range(1, len(keys)):
        if t <= keys[i][0]:
            t0, v0 = keys[i - 1][0], keys[i - 1][1]
            t1, v1 = keys[i][0], keys[i][1]
            ez = EASE[keys[i][2] if len(keys[i]) > 2 else "io"]
            u = clamp((t - t0) / (t1 - t0)) if t1 > t0 else 1
            return _mix(v0, v1, ez(u))
    return keys[-1][1]

def pose(t, keys, base):
    """keyframed partial poses merged over a base dict; missing keys inherit from previous keyframe."""
    full = []; cur = dict(base)
    for k in keys:
        cur = {**cur, **k[1]}
        full.append((k[0], dict(cur)) + tuple(k[2:]))
    return kf(t, full)

def wobble(t, f=1.0, a=1.0, ph=0.0):
    return a * math.sin(t * f * math.tau + ph)

def noise1(t, seed=0):
    """smooth deterministic 1-D noise (sum of sines)"""
    return (math.sin(t * 1.3 + seed) * .5 + math.sin(t * 2.7 + seed * 1.7) * .3 + math.sin(t * 5.1 + seed * 2.3) * .2)

# ---- geometry
def rot(p, a, o=(0, 0)):
    c, s = math.cos(a), math.sin(a)
    x, y = p[0] - o[0], p[1] - o[1]
    return (o[0] + x * c - y * s, o[1] + x * s + y * c)

def fk2(sh, a1, l1, a2, l2):
    """2-bone FK. angles in degrees, 0 = straight down, positive = toward +x(rotating CCW in screen coords)."""
    r1 = math.radians(a1)
    el = (sh[0] + math.sin(r1) * l1, sh[1] + math.cos(r1) * l1)
    r2 = math.radians(a1 + a2)
    ha = (el[0] + math.sin(r2) * l2, el[1] + math.cos(r2) * l2)
    return el, ha

def ik2(sh, target, l1, l2, bend=1):
    """2-bone IK: returns elbow, end (end clamped to reach)."""
    dx, dy = target[0] - sh[0], target[1] - sh[1]
    d = max(1e-3, min(math.hypot(dx, dy), l1 + l2 - .01))
    a = math.atan2(dy, dx)
    c = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
    b = math.acos(c) * bend
    el = (sh[0] + math.cos(a + b) * l1, sh[1] + math.sin(a + b) * l1)
    end = (sh[0] + math.cos(a) * d, sh[1] + math.sin(a) * d)
    return el, end

def capsule(p0, p1, r0, r1, **a):
    """tapered capsule between two points as a closed path (smooth joints when stacked)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    a0 = math.atan2(ny, nx)
    d = (f"M{p0[0]+nx*r0:.1f},{p0[1]+ny*r0:.1f} L{p1[0]+nx*r1:.1f},{p1[1]+ny*r1:.1f} "
         f"A{r1:.1f},{r1:.1f} 0 0 0 {p1[0]-nx*r1:.1f},{p1[1]-ny*r1:.1f} "
         f"L{p0[0]-nx*r0:.1f},{p0[1]-ny*r0:.1f} A{r0:.1f},{r0:.1f} 0 0 0 {p0[0]+nx*r0:.1f},{p0[1]+ny*r0:.1f}Z")
    at = " ".join(f'{k.replace("_","-")}="{v}"' for k, v in a.items())
    return f'<path d="{d}" {at}/>'

def limb(p0, p1, p2, r0, r1, r2, fill, stroke, sw=3):
    """two-segment limb drawn as one silhouette (outline under, fill over -> no seams)."""
    out = capsule(p0, p1, r0 + sw * .5, r1 + sw * .5, fill=stroke) + capsule(p1, p2, r1 + sw * .5, r2 + sw * .5, fill=stroke)
    out += capsule(p0, p1, r0, r1, fill=fill) + capsule(p1, p2, r1, r2, fill=fill)
    return out
