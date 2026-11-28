"""Active ragdoll (2D, side/3-4 view facing +x). Position-based Verlet + constraint relaxation (Jakobsen, "Advanced
Character Physics", 2001), the approach of small Verlet ragdoll repos (lnivan/ragdoll-physics, GmasterPo/StickFigure-Physics).
Joints have one-sided limits (knee bends back, elbow bends forward) and 'muscles' that pull toward a target relative
angle with a strength that fades over time (weak legs -> kneel -> collapse -> limp). Deterministic: fixed 240 Hz step,
precomputed once, read by t."""
import math

# particles
HEAD, NECK, PELV, KN_N, AN_N, KN_F, AN_F, EL_N, HA_N, EL_F, HA_F = range(11)
NAMES = "head neck pelv kn_n an_n kn_f an_f el_n ha_n el_f ha_f".split()
# bones (local rig units; scaled by s at build)
BONES = [(PELV, NECK, 320), (NECK, HEAD, 130), (PELV, KN_N, 230), (KN_N, AN_N, 220), (PELV, KN_F, 230), (KN_F, AN_F, 220),
         (NECK, EL_N, 150), (EL_N, HA_N, 140), (NECK, EL_F, 150), (EL_F, HA_F, 140)]
RAD = {HEAD: 64, NECK: 46, PELV: 52, KN_N: 26, AN_N: 24, KN_F: 26, AN_F: 24, EL_N: 22, HA_N: 20, EL_F: 22, HA_F: 20}

def ang(a, b):           # absolute segment angle a->b: 0 = straight down, + toward +x (same convention as fk2)
    return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))
def wrap(d): return (d + 180) % 360 - 180

# joints: (name, parent segment (p0,p1) whose direction is the reference, joint particle, child particle, lo, hi)
# relative angle = angle(joint->child) - angle(parent reference); reference for hips/shoulders = torso pointing DOWN (neck->pelvis)
JOINTS = {
    "hip_n":  ((NECK, PELV), PELV, KN_N, -45, 125),
    "hip_f":  ((NECK, PELV), PELV, KN_F, -45, 125),
    "knee_n": ((PELV, KN_N), KN_N, AN_N, -165, 0),
    "knee_f": ((PELV, KN_F), KN_F, AN_F, -165, 0),
    "neck":   ((PELV, NECK), NECK, HEAD, -60, 40),       # 0 = head in line with the torso, negative = bowed forward
    "sho_n":  ((NECK, PELV), NECK, EL_N, -70, 179),
    "sho_f":  ((NECK, PELV), NECK, EL_F, -70, 179),
    "elb_n":  ((NECK, EL_N), EL_N, HA_N, -150, 150),   # 2D projection of a 3D elbow: bends either way on screen
    "elb_f":  ((NECK, EL_F), EL_F, HA_F, -150, 150),
}

def rot_about(p, c, d):
    r = math.radians(d); co, si = math.cos(r), math.sin(r); x, y = p[0] - c[0], p[1] - c[1]
    # positive d increases fk-angle (toward +x when pointing down) => rotate counter-clockwise in screen coords
    return [c[0] + x * co + y * si, c[1] - x * si + y * co]

class Ragdoll:
    def __init__(self, pts, s, ground):
        self.p = [list(q) for q in pts]; self.o = [list(q) for q in pts]
        self.s = s; self.g = ground
        self.L = [(a, b, l * s) for a, b, l in BONES]
        self.contact = [False] * len(pts)
    def rel(self, j):
        (r0, r1), jp, ch, lo, hi = JOINTS[j]
        return wrap(ang(self.p[jp], self.p[ch]) - ang(self.p[r0], self.p[r1]))
    def turn(self, j, d, share=.5):
        """rotate the child chain about the joint by d*(1-share) and the parent side by -d*share"""
        (r0, r1), jp, ch, lo, hi = JOINTS[j]
        c = self.p[jp]
        kids = {KN_N: [KN_N, AN_N], KN_F: [KN_F, AN_F], AN_N: [AN_N], AN_F: [AN_F], HEAD: [HEAD],
                EL_N: [EL_N, HA_N], EL_F: [EL_F, HA_F], HA_N: [HA_N], HA_F: [HA_F]}[ch]
        for k in kids:
            self.p[k] = rot_about(self.p[k], c, d * (1 - share))
            self.o[k] = rot_about(self.o[k], c, d * (1 - share))   # inelastic: angular corrections add no velocity
        if share:
            other = r0 if r0 != jp else r1
            self.p[other] = rot_about(self.p[other], c, -d * share)
    def relax(self, n=30):
        """settle the initial pose into the constraints without adding velocity"""
        for _ in range(n): self.constrain({}, 1)
        self.o = [q[:] for q in self.p]
    def constrain(self, musc, iters):
        for it in range(iters):
            for a, b, l in self.L:                         # bones (rigid)
                pa, pb = self.p[a], self.p[b]; dx, dy = pb[0] - pa[0], pb[1] - pa[1]; d = math.hypot(dx, dy) or 1e-6
                k = (d - l) / d * .5; pa[0] += dx * k; pa[1] += dy * k; pb[0] -= dx * k; pb[1] -= dy * k
            for j in JOINTS:                                # joint limits (hard)
                (r0, r1), jp, ch, lo, hi = JOINTS[j]
                share = 0.
                cur = self.rel(j)
                if not lo <= cur <= hi:                     # push back to the NEAREST limit (angles wrap at +-180)
                    dl, dh = wrap(lo - cur), wrap(hi - cur)
                    self.turn(j, (dl if abs(dl) < abs(dh) else dh) * .5, share)
            for i, q in enumerate(self.p):                  # ground with friction
                y0 = self.g - RAD[i] * self.s
                if q[1] > y0:
                    q[1] = y0; o = self.o[i]; vx = q[0] - o[0]
                    o[0] = q[0] if abs(vx) < 1.2 * self.s else q[0] - vx * .3     # static friction: resting parts don't creep
                    o[1] = max(o[1], y0)
                    self.contact[i] = True
                elif it == 0: self.contact[i] = False
    def step(self, dt, musc, grav=2600.):
        for i, (q, o) in enumerate(zip(self.p, self.o)):  # verlet with light damping
            vx, vy = (q[0] - o[0]) * .985, (q[1] - o[1]) * .985
            self.o[i] = q[:]; q[0] += vx; q[1] += vy + grav * self.s * dt * dt
        for j, (tgt, st) in musc.items():                 # muscles: soft pull toward the target angle, once per step
            share = 0.
            self.turn(j, wrap(tgt - self.rel(j)) * st * .09, share)
        self.constrain(musc, 12)
