"""Expression system: shared eye / brow / mouth / extras builders + per-character expression tables.
Rapunzel 24, Rogue 24, Guard Horse 22 expressions. Every expression is a parameter set, so
expressions can be blended over time with rig.kf (numeric fields interpolate, shapes switch at 50%)."""
import math
from rig import clamp, lerp, capsule

def chsmooth(pts, closed=False):
    p = pts[:]
    p = ([p[-1]] + p + [p[0], p[1]]) if closed else ([p[0]] + p + [p[-1]])
    d = f"M{p[1][0]:.1f},{p[1][1]:.1f}"
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d + (" Z" if closed else "")

INK = "#3A1A10"

# ------------------------------------------------------------------ primitives
def eye(ex, ey, rx, ry, ir, pr, iris, lidcol, ink, lid=0., low=0., lx=0., ly=0., side=1, lash=True, sparkle=False, pup=1.0, white="#fff"):
    s = []
    if lid >= .97:   # closed: soft curve (happy-closed if low>0.3 → arch up)
        if low > .3:
            s.append(f'<path d="M{ex-rx},{ey+2} Q{ex},{ey-ry*.8:.1f} {ex+rx},{ey+2}" stroke="{ink}" stroke-width="{ry*.22:.1f}" fill="none" stroke-linecap="round"/>')
        else:
            s.append(f'<path d="M{ex-rx},{ey} Q{ex},{ey+ry*.5:.1f} {ex+rx},{ey}" stroke="{ink}" stroke-width="{ry*.22:.1f}" fill="none" stroke-linecap="round"/>')
        if lash: s.append(f'<path d="M{ex+side*rx*.9:.1f},{ey} l{side*rx*.35:.1f},{-ry*.25:.1f}" stroke="{ink}" stroke-width="{ry*.13:.1f}" stroke-linecap="round"/>')
        return "".join(s)
    cid = f"e{abs(hash((round(ex,1), round(ey,1), rx)))%10**8}"
    s.append(f'<clipPath id="{cid}"><ellipse cx="{ex}" cy="{ey}" rx="{rx}" ry="{ry}"/></clipPath>')
    s.append(f'<ellipse cx="{ex}" cy="{ey}" rx="{rx}" ry="{ry}" fill="{white}" stroke="{ink}" stroke-width="{max(1.5, ry*.08):.1f}"/>')
    g = [f'<g clip-path="url(#{cid})">']
    ix, iy = ex + lx * rx * .45, ey + ly * ry * .35 + ry * .08
    g.append(f'<circle cx="{ix:.1f}" cy="{iy:.1f}" r="{ir*pup:.1f}" fill="{iris}"/><circle cx="{ix:.1f}" cy="{iy:.1f}" r="{pr*pup:.1f}" fill="#140804"/>')
    if sparkle:
        k = ir * .55
        g.append(f'<path d="M{ix-ir*.35:.1f},{iy-ir*.75:.1f} l{k*.18:.1f},{k*.5:.1f} l{k*.5:.1f},{k*.18:.1f} l{-k*.5:.1f},{k*.18:.1f} l{-k*.18:.1f},{k*.5:.1f} l{-k*.18:.1f},{-k*.5:.1f} l{-k*.5:.1f},{-k*.18:.1f} l{k*.5:.1f},{-k*.18:.1f}Z" fill="#fff"/>')
    else:
        g.append(f'<circle cx="{ix-ir*.4:.1f}" cy="{iy-ir*.45:.1f}" r="{ir*.32:.1f}" fill="#fff"/><circle cx="{ix+ir*.45:.1f}" cy="{iy+ir*.4:.1f}" r="{ir*.15:.1f}" fill="#fff" opacity=".8"/>')
    top = ey - ry - 2 + lid * ry * 2.05
    g.append(f'<path d="M{ex-rx-4},{ey-ry-6} L{ex+rx+4},{ey-ry-6} L{ex+rx+4},{top:.1f} Q{ex},{top+ry*.25:.1f} {ex-rx-4},{top:.1f}Z" fill="{lidcol}"/>')
    if low > 0:
        bot = ey + ry + 2 - low * ry * 1.6
        g.append(f'<path d="M{ex-rx-4},{ey+ry+6} L{ex+rx+4},{ey+ry+6} L{ex+rx+4},{bot:.1f} Q{ex},{bot-ry*.3:.1f} {ex-rx-4},{bot:.1f}Z" fill="{lidcol}"/>')
    g.append('</g>')
    s += g
    s.append(f'<path d="M{ex-rx-2},{top+1:.1f} Q{ex},{top-ry*.32:.1f} {ex+rx+2},{top+1:.1f}" stroke="{ink}" stroke-width="{ry*.2:.1f}" fill="none" stroke-linecap="round"/>')
    if lash:
        s.append(f'<path d="M{ex+side*rx*.92:.1f},{top-1:.1f} l{side*rx*.38:.1f},{-ry*.3:.1f}" stroke="{ink}" stroke-width="{ry*.12:.1f}" stroke-linecap="round"/>')
    if low > .15:
        bot = ey + ry + 2 - low * ry * 1.6
        s.append(f'<path d="M{ex-rx*.8:.1f},{bot:.1f} Q{ex},{bot-ry*.25:.1f} {ex+rx*.8:.1f},{bot:.1f}" stroke="{ink}" stroke-width="{ry*.08:.1f}" fill="none" opacity=".6"/>')
    return "".join(s)

def brow(ex, ey, w, inner, outer, side, col, sw, arch=0.):
    xi, xo = ex - side * w * .45, ex + side * w * .55
    mid = ey + (inner + outer) / 2 - 6 - arch
    return f'<path d="M{xo:.1f},{ey+outer:.1f} Q{ex:.1f},{mid:.1f} {xi:.1f},{ey+inner:.1f}" stroke="{col}" stroke-width="{sw}" fill="none" stroke-linecap="round"/>'

def mouth(kind, cx, cy, w, ink, lip="#7A2A1A", inner="#6A1410", tongue="#E06A6A", op=0., teeth="#fff"):
    h = w * .5
    if kind == "smile":
        return f'<path d="M{cx-w},{cy-h*.2:.1f} Q{cx},{cy+h*.9:.1f} {cx+w},{cy-h*.2:.1f}" stroke="{lip}" stroke-width="{w*.17:.1f}" fill="none" stroke-linecap="round"/>'
    if kind == "bigsmile":
        return (f'<path d="M{cx-w*1.1:.1f},{cy-h*.3:.1f} Q{cx},{cy+h*2:.1f} {cx+w*1.1:.1f},{cy-h*.3:.1f}Z" fill="{inner}" stroke="{ink}" stroke-width="{w*.13:.1f}" stroke-linejoin="round"/>'
                f'<path d="M{cx-w*.95:.1f},{cy-h*.2:.1f} Q{cx},{cy+h*.35:.1f} {cx+w*.95:.1f},{cy-h*.2:.1f}Z" fill="{teeth}"/>'
                f'<ellipse cx="{cx}" cy="{cy+h*.95:.1f}" rx="{w*.5:.1f}" ry="{h*.35:.1f}" fill="{tongue}"/>')
    if kind == "grin":
        return f'<path d="M{cx-w},{cy-h*.3:.1f} Q{cx},{cy+h*1.3:.1f} {cx+w},{cy-h*.3:.1f} Q{cx},{cy+h*.3:.1f} {cx-w},{cy-h*.3:.1f}Z" fill="{teeth}" stroke="{ink}" stroke-width="{w*.13:.1f}"/>'
    if kind in ("open", "O", "o", "scream"):
        rx = {"open": w * .85, "O": w * .6, "o": w * .4, "scream": w * 1.0}[kind]
        ry = {"open": h * .8, "O": h * 1.1, "o": h * .55, "scream": h * 1.6}[kind] * (1 + op)
        out = f'<ellipse cx="{cx}" cy="{cy+ry*.3:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{inner}" stroke="{ink}" stroke-width="{w*.13:.1f}"/>'
        out += f'<ellipse cx="{cx}" cy="{cy+ry*.85:.1f}" rx="{rx*.55:.1f}" ry="{ry*.3:.1f}" fill="{tongue}"/>'
        if kind == "scream": out += f'<path d="M{cx-rx*.7:.1f},{cy-ry*.45:.1f} Q{cx},{cy-ry*.62:.1f} {cx+rx*.7:.1f},{cy-ry*.45:.1f}" stroke="{teeth}" stroke-width="{w*.22:.1f}" fill="none"/>'
        return out
    if kind == "flat":
        return f'<path d="M{cx-w*.75:.1f},{cy} L{cx+w*.8:.1f},{cy-1}" stroke="{lip}" stroke-width="{w*.16:.1f}" stroke-linecap="round"/>'
    if kind == "smirk":
        return f'<path d="M{cx-w*.8:.1f},{cy} Q{cx+w*.1:.1f},{cy+h*.5:.1f} {cx+w},{cy-h*.6:.1f}" stroke="{lip}" stroke-width="{w*.16:.1f}" fill="none" stroke-linecap="round"/>'
    if kind == "frown":
        return f'<path d="M{cx-w*.85:.1f},{cy+h*.4:.1f} Q{cx},{cy-h*.6:.1f} {cx+w*.85:.1f},{cy+h*.4:.1f}" stroke="{lip}" stroke-width="{w*.16:.1f}" fill="none" stroke-linecap="round"/>'
    if kind == "wavy":
        return f'<path d="M{cx-w*.9:.1f},{cy} q{w*.3:.1f},{-h*.5:.1f} {w*.6:.1f},0 t{w*.6:.1f},0 t{w*.6:.1f},0" stroke="{lip}" stroke-width="{w*.14:.1f}" fill="none" stroke-linecap="round"/>'
    if kind == "grit":
        return (f'<rect x="{cx-w:.1f}" y="{cy-h*.45:.1f}" width="{w*2:.1f}" height="{h*.9:.1f}" rx="{h*.3:.1f}" fill="{teeth}" stroke="{ink}" stroke-width="{w*.12:.1f}"/>'
                f'<path d="M{cx-w:.1f},{cy} L{cx+w:.1f},{cy} M{cx-w*.35:.1f},{cy-h*.45:.1f} L{cx-w*.35:.1f},{cy+h*.45:.1f} M{cx+w*.35:.1f},{cy-h*.45:.1f} L{cx+w*.35:.1f},{cy+h*.45:.1f}" stroke="{ink}" stroke-width="{w*.05:.1f}"/>')
    if kind == "pout":
        return f'<path d="M{cx-w*.45:.1f},{cy} Q{cx},{cy-h*.5:.1f} {cx+w*.45:.1f},{cy} Q{cx},{cy+h*.45:.1f} {cx-w*.45:.1f},{cy}Z" fill="{lip}"/>'
    if kind == "tongue":
        return (f'<path d="M{cx-w*.7:.1f},{cy} Q{cx},{cy+h*.6:.1f} {cx+w*.7:.1f},{cy}" stroke="{lip}" stroke-width="{w*.14:.1f}" fill="none" stroke-linecap="round"/>'
                f'<path d="M{cx},{cy+h*.2:.1f} Q{cx+w*.1:.1f},{cy+h*1.6:.1f} {cx+w*.5:.1f},{cy+h*1.2:.1f} Q{cx+w*.55:.1f},{cy+h*.4:.1f} {cx+w*.35:.1f},{cy+h*.1:.1f}Z" fill="{tongue}" stroke="{ink}" stroke-width="{w*.08:.1f}"/>')
    if kind == "teeth":   # nervous clenched smile
        return (f'<path d="M{cx-w},{cy-h*.2:.1f} Q{cx},{cy+h*.7:.1f} {cx+w},{cy-h*.2:.1f} L{cx+w*.9:.1f},{cy-h*.55:.1f} Q{cx},{cy+h*.1:.1f} {cx-w*.9:.1f},{cy-h*.55:.1f}Z" fill="{teeth}" stroke="{ink}" stroke-width="{w*.12:.1f}"/>')
    return ""

def extras(e, anchors, ink):
    """sweat, tears, blush, vein, gloom, dizzy, sparkles, question mark."""
    s = []
    if e.get("sweat", 0) > 0:
        x, y, k = anchors["sweat"]; k *= e["sweat"]
        s.append(f'<path d="M{x},{y} Q{x+8*k:.1f},{y+18*k:.1f} {x},{y+26*k:.1f} Q{x-8*k:.1f},{y+18*k:.1f} {x},{y}Z" fill="#9FD8FF" stroke="#3A7AB0" stroke-width="2"/>')
    if e.get("tears", 0) > 0:
        for (x, y) in anchors["tears"]:
            L = 40 * e["tears"]
            s.append(f'<path d="M{x-4},{y} Q{x-6},{y+L*.6:.1f} {x},{y+L:.1f} Q{x+6},{y+L*.6:.1f} {x+4},{y}Z" fill="#9FD8FF" opacity=".85"/>')
    if e.get("vein", 0) > 0:
        x, y, k = anchors["vein"]
        s.append(f'<path d="M{x-10*k:.1f},{y-3*k:.1f} q{6*k:.1f},{-8*k:.1f} {10*k:.1f},0 M{x+3*k:.1f},{y-10*k:.1f} q{8*k:.1f},{6*k:.1f} 0,{10*k:.1f} M{x+10*k:.1f},{y+3*k:.1f} q{-6*k:.1f},{8*k:.1f} {-10*k:.1f},0 M{x-3*k:.1f},{y+10*k:.1f} q{-8*k:.1f},{-6*k:.1f} 0,{-10*k:.1f}" stroke="#E0302A" stroke-width="{3*k:.1f}" fill="none"/>')
    if e.get("gloom", 0) > 0:
        x0, x1, y, k = anchors["gloom"]
        for i in range(5):
            x = lerp(x0, x1, i / 4)
            s.append(f'<line x1="{x:.1f}" y1="{y}" x2="{x:.1f}" y2="{y+40*k:.1f}" stroke="#5A4A8A" stroke-width="{3*k:.1f}" opacity="{.6*e["gloom"]:.2f}"/>')
    if e.get("dizzy", 0) > 0:
        x, y, k = anchors["dizzy"]
        for j in range(3):
            a = e.get("t", 0) * 4 + j * 2.09
            sx, sy = x + math.cos(a) * 60 * k, y + math.sin(a) * 18 * k
            s.append(f'<path d="M{sx:.1f},{sy-12*k:.1f} l{4*k:.1f},{8*k:.1f} l{9*k:.1f},{1*k:.1f} l{-7*k:.1f},{6*k:.1f} l{2*k:.1f},{9*k:.1f} l{-8*k:.1f},{-5*k:.1f} l{-8*k:.1f},{5*k:.1f} l{2*k:.1f},{-9*k:.1f} l{-7*k:.1f},{-6*k:.1f} l{9*k:.1f},{-1*k:.1f}Z" fill="#FFE04A" stroke="#7A5A0A" stroke-width="1.5"/>')
    if e.get("q", 0) > 0:
        x, y, k = anchors["q"]
        s.append(f'<text x="{x}" y="{y}" font-family="Poppins" font-weight="700" font-size="{60*k:.0f}" fill="#fff" stroke="{ink}" stroke-width="4" style="paint-order:stroke">?</text>')
    if e.get("hearts", 0) > 0:
        x, y, k = anchors["q"]
        s.append(f'<path d="M{x},{y} c{-20*k:.1f},{-20*k:.1f} {-40*k:.1f},{5*k:.1f} 0,{30*k:.1f} c{40*k:.1f},{-25*k:.1f} {20*k:.1f},{-50*k:.1f} 0,{-30*k:.1f}Z" fill="#FF5A7A"/>')
    return "".join(s)

# ------------------------------------------------------------------ RAPUNZEL (24)
# bi/bo = brow inner/outer y offset (− up), lid/low = top/bottom lid, pup = iris scale, wink = 'L'/'R'
RAP_EXPR = {
    "neutral":    dict(bi=0, bo=0, lid=.15, low=0, mouth="smile"),
    "happy":      dict(bi=-4, bo=0, lid=.1, low=.25, mouth="bigsmile", blush=.6),
    "joy":        dict(bi=-8, bo=-2, lid=1, low=.5, mouth="bigsmile", blush=.8),
    "excited":    dict(bi=-10, bo=-4, lid=0, low=0, mouth="open", sparkle=1, pup=1.1),
    "curious":    dict(bi=-8, bo=2, lid=.05, low=0, mouth="o", ly=-.4, lx=.5),
    "dreamy":     dict(bi=-6, bo=2, lid=.45, low=.15, mouth="smile", ly=-.7, blush=.7, sparkle=1),
    "awe":        dict(bi=-12, bo=-2, lid=0, low=0, mouth="O", sparkle=1, ly=-.6, pup=1.15),
    "fierce":     dict(bi=8, bo=-4, lid=.35, low=.1, mouth="smirk"),
    "determined": dict(bi=10, bo=-2, lid=.3, low=.15, mouth="flat"),
    "proud":      dict(bi=-2, bo=2, lid=.45, low=.1, mouth="grin", blush=.4),
    "smug":       dict(bi=2, bo=-6, lid=.55, low=.1, mouth="smirk"),
    "deadpan":    dict(bi=2, bo=2, lid=.58, low=0, mouth="flat"),
    "unimpressed": dict(bi=0, bo=6, lid=.62, low=.1, mouth="frown", lx=-.6),
    "scared":     dict(bi=-12, bo=6, lid=0, low=0, mouth="wavy", pup=.75, sweat=1),
    "terrified":  dict(bi=-16, bo=8, lid=0, low=0, mouth="scream", pup=.55, sweat=1.3),
    "shock":      dict(bi=-14, bo=-2, lid=0, low=0, mouth="O", pup=.65),
    "surprised":  dict(bi=-12, bo=-4, lid=0, low=0, mouth="o", pup=.9),
    "sad":        dict(bi=-10, bo=8, lid=.35, low=0, mouth="frown", ly=.4),
    "crying":     dict(bi=-12, bo=8, lid=.4, low=.2, mouth="wavy", tears=1),
    "worried":    dict(bi=-10, bo=6, lid=.15, low=0, mouth="wavy", sweat=.7),
    "angry":      dict(bi=12, bo=-6, lid=.3, low=.2, mouth="grit", vein=1),
    "embarrassed": dict(bi=-8, bo=4, lid=.3, low=.2, mouth="teeth", blush=1, sweat=.6, lx=.6),
    "confused":   dict(bi=-10, bo=0, bi2=6, lid=.2, low=0, mouth="wavy", q=1, lx=-.5),
    "wink":       dict(bi=-4, bo=0, lid=.1, low=.2, mouth="grin", wink="R", blush=.5),
    "thinking":   dict(bi=-6, bo=2, bi2=6, lid=.3, low=0, mouth="pout", ly=-.6, lx=.6),
}

def rap_face(p):
    E = dict(RAP_EXPR.get(p["expr"], RAP_EXPR["neutral"]))
    for k in ("bi", "bo", "lid", "low", "blush", "sweat", "tears"):
        if f"x_{k}" in p: E[k] = p[f"x_{k}"]
    s = []; S = s.append
    S(f'<path d="M-76,-940 Q-80,-1024 0,-1028 Q80,-1024 76,-940 Q74,-878 32,-842 Q0,-826 -32,-842 Q-74,-878 -76,-940Z" fill="url(#skin)" stroke="{INK}" stroke-width="3"/>')
    bl = .35 + .45 * E.get("blush", 0)
    S(f'<ellipse cx="-48" cy="-884" rx="19" ry="10" fill="#FF7A8A" opacity="{bl:.2f}"/><ellipse cx="48" cy="-884" rx="19" ry="10" fill="#FF7A8A" opacity="{bl:.2f}"/>')
    for (fx, fy) in [(-22, -900), (-14, -894), (-30, -892), (22, -900), (14, -894), (30, -892), (-6, -904), (6, -904)]:
        S(f'<circle cx="{fx}" cy="{fy}" r="1.8" fill="#B8704A" opacity=".7"/>')
    lx = clamp(E.get("lx", 0) + p.get("look", 0), -1, 1); ly = E.get("ly", 0)
    for (ex, sg, sideName) in [(-34, -1, "R"), (34, 1, "L")]:
        lid = E["lid"] if E.get("wink") != sideName else 1.0
        lid = clamp(lid + p.get("blink", 0) * (1 - lid))
        low = E.get("low", 0) if E.get("wink") != sideName else .5
        S(eye(ex, -920, 21, 24, 15, 7, "url(#iris)", "#F2B89A", "#2A1206", lid, low, lx, ly, sg, True, E.get("sparkle", 0) > .5, E.get("pup", 1)))
        inner = E["bi"] if sg > 0 or "bi2" not in E else E["bi2"]
        S(brow(ex, -956, 44, inner, E["bo"], sg, "#B8730F", 6))
    S('<path d="M0,-906 Q7,-888 -3,-884" stroke="#B9765E" stroke-width="2.5" fill="none" stroke-linecap="round"/>')
    talk = p.get("talk", 0)
    mk = E["mouth"]
    if talk > .08 and mk in ("smile", "flat", "smirk", "frown", "pout", "grin", "teeth", "wavy"):
        S(mouth("open", 2, -866, 18, INK, op=talk - .5))
    else:
        S(mouth(mk, 2, -866, 24, INK, op=talk))
    S(extras(E, {"sweat": (64, -980, 1), "tears": [(-34, -892), (34, -892)], "vein": (52, -1000, 1),
                 "gloom": (-60, 60, -1030, 1), "dizzy": (0, -1060, 1), "q": (84, -1000, 1)}, INK))
    sw = p.get("hairSway", 0)
    S('<path d="M-80,-936 Q-92,-1026 -14,-1050 Q60,-1062 94,-1006 Q100,-966 84,-926 Q66,-974 30,-990 Q0,-956 -54,-948 Q-64,-926 -68,-896Z" fill="url(#hair)" stroke="#9A5E0E" stroke-width="3"/>')
    S('<path d="M-42,-1026 Q20,-1036 70,-996 M-20,-1010 Q30,-1014 60,-980" stroke="#FFF2B8" stroke-width="3" fill="none" opacity=".8"/>')
    S(f'<path d="M-72,-926 Q{-90+sw*.4:.0f},-826 {-80+sw:.0f},-716 Q{-74+sw:.0f},-666 {-54+sw:.0f},-636 L{-40+sw:.0f},-646 Q{-56+sw*.6:.0f},-726 -54,-826 Q-54,-886 -60,-918Z" fill="url(#hair)" stroke="#9A5E0E" stroke-width="2.5"/>')
    S(f'<path d="M76,-926 Q94,-846 {92+sw*.4:.0f},-766 Q{90+sw:.0f},-716 {70+sw:.0f},-686 L{56+sw:.0f},-696 Q{72+sw*.6:.0f},-766 66,-846 Q64,-886 66,-914Z" fill="url(#hair)" stroke="#9A5E0E" stroke-width="2.5"/>')
    if p.get("flower", True):
        for k in range(5):
            a = k / 5 * math.tau
            S(f'<circle cx="{74+9*math.cos(a):.0f}" cy="{-1014+9*math.sin(a):.0f}" r="6" fill="#FF7A9A"/>')
        S('<circle cx="74" cy="-1014" r="4" fill="#FFD24A"/>')
    return "".join(s)

# ------------------------------------------------------------------ ROGUE (24)
ROG_EXPR = {
    "neutral":  dict(bi=0, bo=0, lid=.2, mouth="flat"),
    "smug":     dict(bi=4, bo=-6, bi2=-6, lid=.38, mouth="smirk"),
    "charming": dict(bi=-4, bo=-2, lid=.3, low=.15, mouth="grin", sparkle=1),
    "wink":     dict(bi=-2, bo=-4, lid=.25, mouth="grin", wink="L"),
    "sly":      dict(bi=6, bo=-4, lid=.55, low=.1, mouth="smirk", lx=-.7),
    "happy":    dict(bi=-6, bo=-2, lid=.1, low=.3, mouth="bigsmile"),
    "panic":    dict(bi=-14, bo=4, lid=0, mouth="scream", pup=.6, sweat=1.2),
    "scream":   dict(bi=-16, bo=6, lid=0, mouth="scream", pup=.5, sweat=1.4),
    "scared":   dict(bi=-12, bo=6, lid=0, mouth="wavy", pup=.7, sweat=1),
    "worried":  dict(bi=-10, bo=6, lid=.15, mouth="teeth", sweat=.8),
    "grit":     dict(bi=10, bo=-2, lid=.25, low=.2, mouth="grit", sweat=.6),
    "pain":     dict(bi=-8, bo=8, lid=.85, low=.3, mouth="grit", sweat=.8),
    "wince":    dict(bi=10, bo=6, lid=.85, low=.4, mouth="grit"),
    "ko":       dict(bi=0, bo=0, lid=1, mouth="tongue", ko=1, dizzy=1),
    "dizzy":    dict(bi=-6, bo=4, lid=.3, mouth="wavy", spiral=1, dizzy=1),
    "sigh":     dict(bi=-6, bo=6, lid=.65, mouth="frown"),
    "defeated": dict(bi=-10, bo=10, lid=.6, mouth="frown", gloom=1, ly=.6),
    "annoyed":  dict(bi=8, bo=0, lid=.5, low=.15, mouth="flat", vein=.8),
    "angry":    dict(bi=14, bo=-6, lid=.3, low=.25, mouth="grit", vein=1),
    "eyeroll":  dict(bi=-6, bo=2, lid=.4, mouth="flat", ly=-1, lx=.3),
    "thumb":    dict(bi=-24, bo=8, lid=0, mouth="scream", pup=.32, sweat=1.6, es=1.35),
    "shock":    dict(bi=-14, bo=-4, lid=0, mouth="O", pup=.6),
    "surprised": dict(bi=-12, bo=-2, lid=0, mouth="o"),
    "confused": dict(bi=-12, bo=0, bi2=8, lid=.2, mouth="wavy", q=1),
    "sheepish": dict(bi=-8, bo=6, lid=.3, low=.2, mouth="teeth", sweat=.8, blush=1, lx=-.5),
}

def rog_face(p):
    E = ROG_EXPR.get(p["expr"], ROG_EXPR["neutral"])
    s = []; S = s.append
    S('<path d="M-62,-920 Q-66,-1000 0,-1006 Q66,-1000 64,-920 Q62,-866 36,-830 Q10,-806 -16,-812 Q-50,-830 -62,-880Z" fill="url(#skinR)" stroke="#4A2416" stroke-width="3"/>')
    S('<path d="M-56,-880 Q-40,-826 -12,-814 Q14,-808 38,-832 Q50,-850 56,-874 Q30,-850 0,-852 Q-30,-852 -56,-880Z" fill="#6A4A3A" opacity=".35"/>')
    if E.get("blush", 0) > 0:
        S('<ellipse cx="-38" cy="-878" rx="16" ry="8" fill="#FF6A6A" opacity=".45"/><ellipse cx="40" cy="-878" rx="16" ry="8" fill="#FF6A6A" opacity=".45"/>')
    S('<ellipse cx="66" cy="-904" rx="9" ry="16" fill="url(#skinR)" stroke="#4A2416" stroke-width="2.5"/>')
    lx = clamp(E.get("lx", 0) + p.get("look", 0), -1, 1); ly = E.get("ly", 0)
    for (ex, sg, nm) in [(-28, -1, "R"), (26, 1, "L")]:
        if E.get("ko"):
            S(f'<path d="M{ex-12},-924 L{ex+12},-904 M{ex+12},-924 L{ex-12},-904" stroke="#2A140C" stroke-width="5" stroke-linecap="round"/>')
        elif E.get("spiral"):
            a = p.get("t", 0) * 8
            pts = " ".join(f"{ex+math.cos(a+i*.5)*i*.9:.1f},{-914+math.sin(a+i*.5)*i*.9:.1f}" for i in range(16))
            S(f'<circle cx="{ex}" cy="-914" r="15" fill="#fff" stroke="#2A140C" stroke-width="2"/><polyline points="{pts}" stroke="#2A140C" stroke-width="2.5" fill="none"/>')
        else:
            lid = 1.0 if E.get("wink") == nm else E["lid"]
            lid = clamp(lid + p.get("blink", 0) * (1 - lid))
            es = E.get("es", 1); S(eye(ex, -914 - (es - 1) * 6, 15 * es, 13 * es, 8.5 * es, 4 * es, "#5A3A20", "#D9A07E", "#2A140C", lid, E.get("low", 0) + (.4 if E.get("wink") == nm else 0), lx, ly, sg, False, E.get("sparkle", 0) > .5, E.get("pup", 1)))
        inner = E["bi"] if (sg < 0 or "bi2" not in E) else E["bi2"]
        S(brow(ex, -940, 40, inner, E["bo"], -sg if False else sg, "#2A1408", 8))
    S('<path d="M-2,-906 Q-12,-874 -4,-868 Q4,-866 8,-870" stroke="#8A4A30" stroke-width="3" fill="none" stroke-linecap="round"/>')
    talk = p.get("talk", 0); mk = E["mouth"]
    if talk > .08 and mk in ("smirk", "flat", "frown", "grin", "teeth", "wavy"):
        S(mouth("open", 2, -846, 15, "#2A140C", "#5A2A1A", "#5A1410", op=talk - .5))
    else:
        S(mouth(mk, 2, -846, 20, "#2A140C", "#5A2A1A", "#5A1410", op=talk))
    S(extras({**E, "t": p.get("t", 0)}, {"sweat": (56, -970, 1), "tears": [(-28, -900), (26, -900)], "vein": (40, -1000, 1),
              "gloom": (-60, 60, -1050, 1), "dizzy": (0, -1060, 1), "q": (76, -1000, 1)}, "#2A140C"))
    # hair + bandana
    S('<path d="M-70,-930 Q-80,-1010 -20,-1030 Q40,-1048 72,-1000 Q84,-970 70,-936 Q60,-972 30,-976 Q10,-950 -20,-968 Q-40,-950 -58,-950 Q-64,-940 -70,-930Z" fill="#3A2214" stroke="#1A0E06" stroke-width="3"/>')
    S('<path d="M-40,-1010 Q-30,-1050 -6,-1040 M10,-1030 Q30,-1062 46,-1030 M-60,-990 Q-86,-1010 -80,-976" stroke="#3A2214" stroke-width="12" stroke-linecap="round" fill="none"/>')
    S('<path d="M-72,-966 Q0,-1000 74,-972 L74,-950 Q0,-976 -72,-944Z" fill="#C8302A" stroke="#6A1410" stroke-width="3"/>')
    S('<path d="M-60,-962 Q0,-990 60,-966" stroke="#F06A5A" stroke-width="2" fill="none" opacity=".8"/>')
    kt = math.sin(p.get("t", 0) * 7) * 6 * p.get("wind", 0)
    S(f'<path d="M-72,-956 Q-100,-950 {-112+kt:.0f},-926 Q-96,-934 -84,-932 Q{-96+kt:.0f},-916 {-98+kt*1.4:.0f},-896 Q-80,-918 -70,-944Z" fill="#B0281F" stroke="#6A1410" stroke-width="2.5"/>')
    if p.get("sparkle", 0) > 0:
        k = p["sparkle"]; x, y = 30, -870
        S(f'<path d="M{x},{y-26*k:.1f} L{x+5*k:.1f},{y-5*k:.1f} L{x+26*k:.1f},{y} L{x+5*k:.1f},{y+5*k:.1f} L{x},{y+26*k:.1f} L{x-5*k:.1f},{y+5*k:.1f} L{x-26*k:.1f},{y} L{x-5*k:.1f},{y-5*k:.1f}Z" fill="#FFFFFF"/>')
        S(f'<circle cx="{x}" cy="{y}" r="{30*k:.1f}" fill="#FFF4C0" opacity=".5"/>')
    return "".join(s)

# ------------------------------------------------------------------ GUARD HORSE: realistic white stallion, side view facing left (22)
# brow = brow-ridge angle (+ = angry/down at inner front), lid/low lids, ears = ear angle (− back/flat, + forward/alert),
# nost = nostril flare, mouth: closed | grin | neigh | sneer | open | chew | pout, lip = upper-lip curl
HORSE_EXPR = {
    "neutral":   dict(brow=0, lid=.2, low=0, ears=6, nost=0, mouth="closed"),
    "alert":     dict(brow=-4, lid=0, low=0, ears=16, nost=.3, mouth="closed", pup=.9),
    "suspicious": dict(brow=10, lid=.5, low=.3, ears=4, nost=.2, mouth="closed", lx=-.7),
    "glare":     dict(brow=16, lid=.45, low=.35, ears=-6, nost=.6, mouth="closed", lx=-1),
    "angry":     dict(brow=20, lid=.35, low=.3, ears=-22, nost=1, mouth="sneer"),
    "rage":      dict(brow=26, lid=.25, low=.35, ears=-30, nost=1.3, mouth="neigh", pup=.6, vein=1),
    "snort":     dict(brow=14, lid=.55, low=.2, ears=-10, nost=1.4, mouth="closed", puff=1),
    "smug":      dict(brow=4, lid=.55, low=.15, ears=8, nost=.2, mouth="grin"),
    "proud":     dict(brow=-2, lid=.5, low=.1, ears=14, nost=.4, mouth="closed", chin=1),
    "triumphant": dict(brow=-6, lid=.3, low=.2, ears=14, nost=.6, mouth="grin", sparkle=1),
    "happy":     dict(brow=-8, lid=.2, low=.35, ears=12, nost=.2, mouth="open"),
    "surprised": dict(brow=-14, lid=0, low=0, ears=18, nost=.6, mouth="open", pup=.8),
    "shock":     dict(brow=-18, lid=0, low=0, ears=22, nost=1, mouth="neigh", pup=.55),
    "scared":    dict(brow=-14, lid=0, low=0, ears=-14, nost=1, mouth="open", pup=.6, sweat=1),
    "confused":  dict(brow=-8, lid=.15, low=0, ears=2, nost=.2, mouth="pout", q=1, tilt=8),
    "sniff":     dict(brow=6, lid=.65, low=.25, ears=10, nost=1.4, mouth="closed", lx=1, ly=.6),
    "determined": dict(brow=14, lid=.3, low=.2, ears=10, nost=.6, mouth="closed"),
    "annoyed":   dict(brow=10, lid=.6, low=.1, ears=-8, nost=.4, mouth="pout", lx=.6),
    "disgusted": dict(brow=8, lid=.55, low=.4, ears=-12, nost=.8, mouth="sneer", lip=1),
    "sad":       dict(brow=-12, lid=.4, low=0, ears=-24, nost=0, mouth="pout", ly=.5),
    "sleepy":    dict(brow=-2, lid=.8, low=.1, ears=-6, nost=0, mouth="closed"),
    "neigh":     dict(brow=12, lid=.3, low=.2, ears=-18, nost=1.2, mouth="neigh"),
}

def _horse_head(e, t):
    """head drawn around the poll at (0,0); hangs down-left at its natural ~50 deg angle. muzzle ~(-236,270)."""
    s = []; S = s.append
    tilt = e.get("tilt", 0) + (-10 if e.get("chin") else 0)
    S(f'<g transform="rotate({tilt:.1f})">')
    for (ex, ey, off, col) in [(22, 0, 6, "#D5D8E4"), (-4, -6, 0, "#F4F5FA")]:      # ears
        a = -e["ears"] * .9 + off
        S(f'<g transform="rotate({a:.1f} {ex} {ey})"><path d="M{ex-16},{ey+4} Q{ex-14},{ey-58} {ex+2},{ey-80} Q{ex+18},{ey-56} {ex+16},{ey+4}Z" fill="{col}" stroke="#4A4E60" stroke-width="3"/>'
          f'<path d="M{ex-7},{ey-4} Q{ex-6},{ey-48} {ex+2},{ey-62} Q{ex+10},{ey-44} {ex+8},{ey-4}Z" fill="#D9B4B8" opacity=".75"/></g>')
    head = "M34,4 Q0,-16 -58,6 L-194,174 Q-226,204 -238,236 Q-248,270 -224,292 Q-200,306 -178,290 Q-156,262 -122,238 Q-58,226 -22,196 Q24,158 38,98 Q46,40 34,4Z"
    S(f'<path d="{head}" fill="url(#horseHead)" stroke="#4A4E60" stroke-width="3.5"/>')
    S('<path d="M-22,196 Q-60,150 -40,110 Q-10,80 26,96 Q30,150 -22,196Z" fill="#C6CADA" opacity=".6"/>')        # jowl
    S('<path d="M-70,14 Q-140,96 -200,176" stroke="#FFFFFF" stroke-width="12" fill="none" opacity=".85" stroke-linecap="round"/>')   # face-plane highlight
    S('<path d="M-30,90 Q-80,150 -120,170" stroke="#B4B8CA" stroke-width="3" fill="none" opacity=".7"/>')         # facial crest
    S('<path d="M-196,176 Q-226,204 -238,236 Q-248,270 -224,292 Q-200,306 -178,290 Q-176,232 -196,176Z" fill="#A8ACBE" opacity=".5"/>')   # soft muzzle
    n = e["nost"]
    S(f'<path d="M-214,{214-n*6:.1f} Q{-236-n*8:.1f},222 -226,{242+n*6:.1f} Q-210,236 -206,224Z" fill="#3A3A48"/>')
    S(f'<path d="M-206,{204-n*6:.1f} Q-188,214 -194,{240+n*3:.1f}" stroke="#7A7E92" stroke-width="3" fill="none"/>')
    if e.get("puff"):
        for i in range(3):
            k = ((t * 2 + i * .33) % 1)
            S(f'<circle cx="{-250-k*70:.1f}" cy="{236+k*16:.1f}" r="{8+k*18:.1f}" fill="#FFFFFF" opacity="{.6*(1-k):.2f}"/>')
    m = e["mouth"]; lip = e.get("lip", 0)
    if m == "closed":
        S('<path d="M-238,270 Q-214,280 -184,272" stroke="#4A4E60" stroke-width="3.5" fill="none" stroke-linecap="round"/>')
    elif m == "pout":
        S('<path d="M-240,268 Q-214,262 -186,276" stroke="#4A4E60" stroke-width="3.5" fill="none" stroke-linecap="round"/><path d="M-232,280 Q-214,294 -194,286" stroke="#4A4E60" stroke-width="2.5" fill="none"/>')
    elif m == "grin":
        S('<path d="M-242,264 Q-212,292 -170,262 L-174,276 Q-212,304 -240,280Z" fill="#FFFDF2" stroke="#4A4E60" stroke-width="3"/>')
        for i in range(5): S(f'<line x1="{-232+i*13}" y1="{270}" x2="{-232+i*13}" y2="{288-abs(i-2)*3}" stroke="#B8B4A0" stroke-width="1.5"/>')
    elif m in ("open", "neigh"):
        op = 1 if m == "neigh" else .55
        S(f'<path d="M-244,266 Q-214,{266+80*op:.0f} -168,{276+12*op:.0f} Q-188,262 -210,264Z" fill="#5A1A20" stroke="#4A4E60" stroke-width="3"/>')
        S('<path d="M-240,266 L-206,264 L-204,274 L-238,276Z" fill="#FFFDF2"/>')
        S(f'<path d="M-232,{266+56*op:.0f} Q-206,{266+46*op:.0f} -184,{276+14*op:.0f}" stroke="#FFFDF2" stroke-width="7" fill="none"/>')
        S(f'<ellipse cx="-208" cy="{284+34*op:.0f}" rx="18" ry="{8*op+2:.0f}" fill="#D86A7A"/>')
    elif m == "sneer":
        S(f'<path d="M-244,{266-lip*10:.0f} Q-214,{250-lip*8:.0f} -186,268 L-188,278 Q-216,266 -240,278Z" fill="#FFFDF2" stroke="#4A4E60" stroke-width="3"/>')
        S('<path d="M-236,282 Q-210,286 -180,274" stroke="#4A4E60" stroke-width="3" fill="none"/>')
    # big expressive eye (on the side of the head) + brow ridge
    S('<ellipse cx="-50" cy="62" rx="40" ry="32" fill="#CDD1DF" opacity=".6"/>')
    S(eye(-50, 64, 27, 22, 15, 8, "url(#horseIris)", "#E9EBF2", "#2A2C38", e["lid"], e.get("low", 0), e.get("lx", 0), e.get("ly", 0), -1, True, e.get("sparkle", 0) > .5, e.get("pup", 1)))
    b = e["brow"]
    S(f'<path d="M-92,{38+b*.9:.1f} Q-56,{22-b*.25:.1f} -16,{30-b*.55:.1f}" stroke="#80849A" stroke-width="10" fill="none" stroke-linecap="round"/>')
    S(f'<path d="M-92,{38+b*.9:.1f} Q-56,{22-b*.25:.1f} -16,{30-b*.55:.1f}" stroke="#F6F7FB" stroke-width="4" fill="none" stroke-linecap="round" opacity=".75"/>')
    S(extras({**e, "t": t}, {"sweat": (6, 10, 1.2), "tears": [(-50, 86)], "vein": (-6, 20, 1.1),
              "gloom": (-110, 10, -40, 1), "dizzy": (-40, -40, 1.2), "q": (20, -40, 1.1)}, "#2A2C38"))
    # bridle: crownpiece, cheekpiece to bit ring, noseband, browband + royal plume
    S('<path d="M30,14 Q-20,120 -122,192 M-158,150 Q-126,180 -110,226 M-122,192 L-176,262 M4,4 L-26,26" stroke="#3A2416" stroke-width="7" fill="none" stroke-linecap="round"/>')
    for (x, y) in [(-176, 262), (-122, 192), (-26, 26)]:
        S(f'<circle cx="{x}" cy="{y}" r="7.5" fill="url(#gold)" stroke="#6A4A0A" stroke-width="2"/>')
    S('<path d="M14,-4 Q4,-90 46,-128 Q38,-88 54,-66 Q34,-58 26,-6Z" fill="#2E4FB8" stroke="#16245A" stroke-width="2.5"/>')
    S('<path d="M20,-16 Q14,-80 42,-114" stroke="#7A9AFF" stroke-width="3" fill="none"/>')
    fw = math.sin(t * 4.3) * 5    # forelock, stops above the eye
    S(f'<path d="M14,-8 Q-14,-10 -34,8 Q{-52+fw:.0f},20 {-60+fw:.0f},34 Q{-40+fw*.5:.0f},28 -28,22 Q{-34+fw:.0f},34 {-36+fw:.0f},42 Q-18,26 -4,12 Q6,6 16,4Z" fill="url(#mane)" stroke="#8A8EA4" stroke-width="2.5"/>')
    S('</g>')
    return "".join(s)

def horse(p):
    """realistic white guard stallion, side view facing left. local origin = ground under hind hooves.
    p: rear (0..1), t, expr, walk (gait phase speed), headTurn"""
    e = dict(HORSE_EXPR.get(p.get("expr", "neutral"), HORSE_EXPR["neutral"]))
    r = p.get("rear", 0); t = p.get("t", 0)
    s = []; S = s.append
    hip = (170, -430)
    ang = 34 * r
    # far-side legs first (darker), then body, then near legs
    def leg(base, segs, angs, widths, col, hoofcol="#4A4652"):
        pts = [base]; a = 0
        for L, da in zip(segs, angs):
            a += da; rr = math.radians(a)
            pts.append((pts[-1][0] + math.sin(rr) * L, pts[-1][1] + math.cos(rr) * L))
        out = ""
        for i in range(len(pts) - 1):
            out += capsule(pts[i], pts[i + 1], widths[i] + 1.8, widths[i + 1] + 1.8, fill="#4A4E60")
        for i in range(len(pts) - 1):
            out += capsule(pts[i], pts[i + 1], widths[i], widths[i + 1], fill=col)
        h = pts[-1]
        out += f'<circle cx="{pts[-2][0]:.1f}" cy="{pts[-2][1]:.1f}" r="{widths[-2]*1.15:.1f}" fill="{col}" stroke="#4A4E60" stroke-width="2"/>'   # fetlock
        out += f'<path d="M{h[0]-26:.1f},{h[1]-14:.1f} L{h[0]+20:.1f},{h[1]-14:.1f} L{h[0]+26:.1f},{h[1]+16:.1f} L{h[0]-32:.1f},{h[1]+16:.1f}Z" fill="{hoofcol}" stroke="#2A2830" stroke-width="2.5"/>'
        out += f'<path d="M{h[0]-28:.1f},{h[1]-14:.1f} Q{h[0]-2:.1f},{h[1]-30:.1f} {h[0]+22:.1f},{h[1]-14:.1f}" stroke="#E8EAF2" stroke-width="6" fill="none" opacity=".8"/>'  # feathering
        return out, pts
    wk = p.get("walk", 0)
    def gait(ph): return math.sin(t * wk * math.tau + ph) if wk else 0
    # hind legs: stifle -> hock (angled back) -> fetlock -> hoof. crouch when rearing; body sinks to keep hooves planted
    hind_out = []; sink = 0
    for (dx, ph, col) in [(-24, math.pi, "#C7CAD8"), (16, 0, "url(#horseLeg)")]:
        g = gait(ph)
        base = (hip[0] + dx, hip[1] + 80)
        angs = [18 + g * 14 - r * 34, -46 + r * 46 - g * 8, 6 - r * 6 + g * 6, 14]
        out, pts = leg(base, [130, 115, 95, 36], angs, [56, 32, 19, 16, 18], col)
        hind_out.append(out); sink = max(sink, -pts[-1][1])
    S(f'<g transform="translate(0 {sink:.1f})">')
    S("".join(hind_out))
    S(f'<g transform="rotate({ang:.2f} {hip[0]} {hip[1]}) translate(0 90)">')
    # tail
    tw = math.sin(t * 3.1) * 12 + r * 30
    S(f'<path d="M250,-600 Q330,-560 {340+tw*.5:.0f},-450 Q{352+tw:.0f},-330 {320+tw*1.4:.0f},-230 Q{300+tw:.0f},-180 {286+tw*1.5:.0f},-150 Q{290+tw*.6:.0f},-300 268,-420 Q256,-500 236,-560Z" fill="url(#mane)" stroke="#8A8EA4" stroke-width="3"/>')
    S(f'<path d="M262,-560 Q{318+tw*.5:.0f},-470 {316+tw:.0f},-300" stroke="#FFFFFF" stroke-width="4" fill="none" opacity=".7"/>')
    # front legs: shoulder -> forearm -> knee -> cannon -> fetlock -> pastern/hoof ; fold when rearing (with kicking motion)
    for (dx, ph, col) in [(-24, 1.0, "#C7CAD8"), (14, 0.0, "url(#horseLeg)")]:
        g = gait(ph + math.pi / 2)
        kick = math.sin(t * 9 + ph * 2) * 18 * r
        base = (-250 + dx, -470)
        angs = [lerp(-2 + g * 16, -96 + kick, r), lerp(2 - g * 10, 120 - kick * .6, r), lerp(4 + max(0, -g) * 30, 40, r), 10]
        out, pts = leg(base, [140, 120, 90, 36], angs, [50, 30, 19, 16, 18], col)
        S(out)
    # body: chest, withers, back, croup, belly — muscular silhouette
    S('<path d="M-300,-560 Q-318,-640 -276,-690 Q-230,-722 -170,-712 Q-110,-690 -30,-686 Q60,-690 140,-712 Q210,-724 252,-680 Q286,-640 270,-570 '
      'Q260,-500 222,-462 Q170,-430 110,-440 Q20,-410 -90,-416 Q-180,-420 -230,-440 Q-286,-470 -300,-560Z" fill="url(#horse)" stroke="#4A4E60" stroke-width="3.5"/>')
    # muscle shading: shoulder, forearm, hip/stifle, belly shadow, rim
    S('<path d="M-200,-690 Q-150,-600 -190,-480 Q-232,-520 -244,-600Z" fill="#C2C6D6" opacity=".55"/>')
    S('<path d="M160,-700 Q250,-650 236,-540 Q200,-480 140,-470 Q190,-560 160,-700Z" fill="#C2C6D6" opacity=".5"/>')
    S('<path d="M-210,-440 Q-60,-410 120,-440 Q170,-446 210,-468 Q140,-420 30,-412 Q-120,-404 -210,-440Z" fill="#9EA2B6" opacity=".6"/>')
    S('<path d="M-276,-690 Q-170,-720 -60,-690 Q60,-694 150,-714 Q220,-722 250,-690" stroke="#FFFFFF" stroke-width="7" fill="none" opacity=".85"/>')
    for (x, y, rr) in [(-120, -560, 26), (-40, -520, 20), (40, -580, 24), (120, -530, 18), (190, -600, 22), (-190, -540, 16), (80, -470, 14)]:
        S(f'<circle cx="{x}" cy="{y}" r="{rr}" fill="#D8DBE6" opacity=".45"/>')   # subtle dapples
    # royal guard tack: saddle pad (blue + gold trim + key), saddle, girth, breastplate
    S('<path d="M-150,-704 Q-40,-716 80,-700 L92,-530 Q-30,-516 -160,-532Z" fill="#2E4FB8" stroke="#16245A" stroke-width="3"/>')
    S('<path d="M-160,-548 Q-30,-532 92,-546 L92,-528 Q-30,-514 -160,-530Z" fill="#E8C24A"/>')
    S('<g transform="translate(-34 -620)"><circle cx="0" cy="-14" r="17" fill="none" stroke="#E8C24A" stroke-width="7"/><rect x="-4" y="0" width="8" height="48" fill="#E8C24A"/><rect x="4" y="30" width="15" height="7" fill="#E8C24A"/><rect x="4" y="16" width="10" height="7" fill="#E8C24A"/></g>')
    S('<path d="M-130,-708 Q-40,-746 60,-708 L50,-686 Q-40,-716 -120,-686Z" fill="#6A3A1E" stroke="#2A140A" stroke-width="3"/>')
    S('<path d="M-40,-530 Q-44,-470 -38,-420" stroke="#3A2416" stroke-width="12"/>')
    S('<path d="M-150,-650 Q-250,-560 -292,-560" stroke="#3A2416" stroke-width="9" fill="none"/><circle cx="-282" cy="-566" r="10" fill="url(#gold)" stroke="#6A4A0A" stroke-width="2"/>')
    # neck: thick arched crest, throat line
    S('<path d="M-300,-560 Q-352,-650 -386,-770 Q-406,-860 -384,-940 Q-352,-992 -290,-980 Q-214,-940 -186,-836 Q-156,-740 -110,-700 Q-200,-680 -276,-690Z" fill="url(#horse)" stroke="#4A4E60" stroke-width="3.5"/>')
    S('<path d="M-370,-760 Q-352,-680 -300,-600" stroke="#9EA2B6" stroke-width="5" fill="none" opacity=".7"/>')
    S('<path d="M-300,-960 Q-240,-920 -214,-840" stroke="#FFFFFF" stroke-width="6" fill="none" opacity=".8"/>')
    # mane: full flowing mass along the crest (wavy edge, secondary motion)
    mw = math.sin(t * 3.7) * 8
    def crest(u):
        P = [(-305, -980), (-226, -936), (-184, -820), (-128, -706)]
        x = (1-u)**3*P[0][0] + 3*(1-u)**2*u*P[1][0] + 3*(1-u)*u*u*P[2][0] + u**3*P[3][0]
        y = (1-u)**3*P[0][1] + 3*(1-u)**2*u*P[1][1] + 3*(1-u)*u*u*P[2][1] + u**3*P[3][1]
        return x, y
    top, edge = [], []
    for i in range(15):
        u = i / 14; x, y = crest(u); x2, y2 = crest(min(1, u + .02)); dx, dy = x2 - x, y2 - y; n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n     # points toward lower-left (onto the neck)
        w = 46 + 16 * math.sin(i * 1.9 + t * 3) + (10 if i % 2 else -6)
        top.append((x + ny * 6, y - nx * 6)); edge.append((x - nx * w + mw * (1 - u), y - ny * w * .6 + abs(mw) * .3))
    pts = top + edge[::-1]
    S(f'<path d="{chsmooth(pts, True)}" fill="url(#mane)" stroke="#8A8EA4" stroke-width="2.5"/>')
    for k in range(4):
        f = .3 + k * .17
        line = [(lerp(a2[0], b2[0], f), lerp(a2[1], b2[1], f)) for a2, b2 in zip(top, edge)]
        S(f'<path d="{chsmooth(line)}" stroke="{["#FFFFFF","#B8BDD0","#FFFFFF","#A6ABC0"][k]}" stroke-width="2.5" fill="none" opacity=".7"/>')
    # head at the poll
    ht = p.get("headTurn", 0)
    S(f'<g transform="translate(-340 -972) rotate({ht:.1f})">{_horse_head(e, t)}</g>')
    S('</g></g>')
    return "".join(s)


def boy_face(p):
    E = ROG_EXPR.get(p["expr"], ROG_EXPR["neutral"])
    s = []; S = s.append
    S('<path d="M-62,-920 Q-66,-1000 0,-1006 Q66,-1000 64,-920 Q62,-866 36,-830 Q10,-806 -16,-812 Q-50,-830 -62,-880Z" fill="url(#skinR)" stroke="#4A2416" stroke-width="3"/>')
    S('<path d="M-56,-880 Q-40,-826 -12,-814 Q14,-808 38,-832 Q50,-850 56,-874 Q30,-850 0,-852 Q-30,-852 -56,-880Z" fill="#6A4A3A" opacity=".35"/>')
    if E.get("blush", 0) > 0:
        S('<ellipse cx="-38" cy="-878" rx="16" ry="8" fill="#FF6A6A" opacity=".45"/><ellipse cx="40" cy="-878" rx="16" ry="8" fill="#FF6A6A" opacity=".45"/>')
    S('<ellipse cx="66" cy="-904" rx="9" ry="16" fill="url(#skinR)" stroke="#4A2416" stroke-width="2.5"/>')
    lx = clamp(E.get("lx", 0) + p.get("look", 0), -1, 1); ly = E.get("ly", 0)
    for (ex, sg, nm) in [(-28, -1, "R"), (26, 1, "L")]:
        if E.get("ko"):
            S(f'<path d="M{ex-12},-924 L{ex+12},-904 M{ex+12},-924 L{ex-12},-904" stroke="#2A140C" stroke-width="5" stroke-linecap="round"/>')
        elif E.get("spiral"):
            a = p.get("t", 0) * 8
            pts = " ".join(f"{ex+math.cos(a+i*.5)*i*.9:.1f},{-914+math.sin(a+i*.5)*i*.9:.1f}" for i in range(16))
            S(f'<circle cx="{ex}" cy="-914" r="15" fill="#fff" stroke="#2A140C" stroke-width="2"/><polyline points="{pts}" stroke="#2A140C" stroke-width="2.5" fill="none"/>')
        else:
            lid = 1.0 if E.get("wink") == nm else E["lid"]
            lid = clamp(lid + p.get("blink", 0) * (1 - lid))
            es = E.get("es", 1); S(eye(ex, -914 - (es - 1) * 6, 15 * es, 13 * es, 8.5 * es, 4 * es, "#5A3A20", "#D9A07E", "#2A140C", lid, E.get("low", 0) + (.4 if E.get("wink") == nm else 0), lx, ly, sg, False, E.get("sparkle", 0) > .5, E.get("pup", 1)))
        inner = E["bi"] if (sg < 0 or "bi2" not in E) else E["bi2"]
        S(brow(ex, -940, 40, inner, E["bo"], -sg if False else sg, "#2A1408", 8))
    S('<path d="M-2,-906 Q-12,-874 -4,-868 Q4,-866 8,-870" stroke="#8A4A30" stroke-width="3" fill="none" stroke-linecap="round"/>')
    talk = p.get("talk", 0); mk = E["mouth"]
    if talk > .08 and mk in ("smirk", "flat", "frown", "grin", "teeth", "wavy"):
        S(mouth("open", 2, -846, 15, "#2A140C", "#5A2A1A", "#5A1410", op=talk - .5))
    else:
        S(mouth(mk, 2, -846, 20, "#2A140C", "#5A2A1A", "#5A1410", op=talk))
    S(extras({**E, "t": p.get("t", 0)}, {"sweat": (56, -970, 1), "tears": [(-28, -900), (26, -900)], "vein": (40, -1000, 1),
              "gloom": (-60, 60, -1050, 1), "dizzy": (0, -1060, 1), "q": (76, -1000, 1)}, "#2A140C"))
    # hair + bandana
    S('<path d="M-70,-930 Q-80,-1010 -20,-1030 Q40,-1048 72,-1000 Q84,-970 70,-936 Q60,-972 30,-976 Q10,-950 -20,-968 Q-40,-950 -58,-950 Q-64,-940 -70,-930Z" fill="#3A2214" stroke="#1A0E06" stroke-width="3"/>')
    S('<path d="M-40,-1010 Q-30,-1050 -6,-1040 M10,-1030 Q30,-1062 46,-1030 M-60,-990 Q-86,-1010 -80,-976" stroke="#3A2214" stroke-width="12" stroke-linecap="round" fill="none"/>')
    S('<path d="M-70,-968 Q-40,-990 0,-984 Q40,-994 72,-970 L66,-944 Q40,-960 18,-948 Q0,-962 -22,-946 Q-44,-958 -64,-940Z" fill="#3A2214" stroke="#1A0E06" stroke-width="3"/>')
    if p.get("bandana"):
        S('<path d="M-72,-966 Q0,-1000 74,-972 L74,-950 Q0,-976 -72,-944Z" fill="#C8302A" stroke="#6A1410" stroke-width="3"/>')
        S('<path d="M-60,-962 Q0,-990 60,-966" stroke="#F06A5A" stroke-width="2" fill="none" opacity=".8"/>')
        kt = math.sin(p.get("t", 0) * 7) * 6 * p.get("wind", 0)
        S(f'<path d="M-72,-956 Q-100,-950 {-112+kt:.0f},-926 Q-96,-934 -84,-932 Q{-96+kt:.0f},-916 {-98+kt*1.4:.0f},-896 Q-80,-918 -70,-944Z" fill="#B0281F" stroke="#6A1410" stroke-width="2.5"/>')
    if p.get("sparkle", 0) > 0:
        k = p["sparkle"]; x, y = 30, -870
        S(f'<path d="M{x},{y-26*k:.1f} L{x+5*k:.1f},{y-5*k:.1f} L{x+26*k:.1f},{y} L{x+5*k:.1f},{y+5*k:.1f} L{x},{y+26*k:.1f} L{x-5*k:.1f},{y+5*k:.1f} L{x-26*k:.1f},{y} L{x-5*k:.1f},{y-5*k:.1f}Z" fill="#FFFFFF"/>')
        S(f'<circle cx="{x}" cy="{y}" r="{30*k:.1f}" fill="#FFF4C0" opacity=".5"/>')
    return "".join(s)

