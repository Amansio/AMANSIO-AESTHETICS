"""Shared helpers for the Rapunzel What-If stills (ASIOVERSE premium 2D)."""
import math, random

W, H = 1080, 1920

def attrs(a):
    return " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in a.items())

def poly(pts, **a):
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {attrs(a)}/>'

def path(d, **a):
    return f'<path d="{d}" {attrs(a)}/>'

def smooth(pts, closed=False):
    """Catmull-Rom -> cubic bezier path string."""
    p = pts[:]
    if closed: p = [p[-1]] + p + [p[0], p[1]]
    else: p = [p[0]] + p + [p[-1]]
    d = f"M{p[1][0]:.1f},{p[1][1]:.1f}"
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d + (" Z" if closed else "")

def ribbon(center, widths):
    """closed outline of a variable-width ribbon along a polyline (for hair / tails)."""
    L, Rr = [], []
    for i, (x, y) in enumerate(center):
        a = center[max(i - 1, 0)]; b = center[min(i + 1, len(center) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n; w = widths[i] / 2
        L.append((x + nx * w, y + ny * w)); Rr.append((x - nx * w, y - ny * w))
    return smooth(L + Rr[::-1], closed=True)

DEFS = '''
 <filter id="b1" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.2"/></filter>
 <filter id="b3" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>
 <filter id="b6" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
 <filter id="b12" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="12"/></filter>
 <filter id="b24" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="24"/></filter>
 <filter id="b50" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="50"/></filter>
 <filter id="ao" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="8"/></filter>
 <filter id="grit" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="3" seed="9" result="n"/>
  <feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .28 0"/>
  <feComposite in2="SourceGraphic" operator="in"/></filter>
 <filter id="stone" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency=".035 .06" numOctaves="4" seed="3" result="n"/>
  <feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .55 -.12"/>
  <feComposite in2="SourceGraphic" operator="in"/></filter>
 <filter id="rimWarm" x="-10%" y="-10%" width="120%" height="120%">
  <feOffset in="SourceAlpha" dx="-8" dy="4" result="o"/><feComposite in="SourceAlpha" in2="o" operator="out" result="e"/>
  <feGaussianBlur in="e" stdDeviation="1.5" result="eb"/><feFlood flood-color="#FFD58A"/><feComposite in2="eb" operator="in"/></filter>
 <filter id="rimCool" x="-10%" y="-10%" width="120%" height="120%">
  <feOffset in="SourceAlpha" dx="7" dy="2" result="o"/><feComposite in="SourceAlpha" in2="o" operator="out" result="e"/>
  <feGaussianBlur in="e" stdDeviation="1.8" result="eb"/><feFlood flood-color="#9FC2FF"/><feComposite in2="eb" operator="in"/></filter>
 <linearGradient id="hair" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFE38A"/>
  <stop offset=".45" stop-color="#F6C343"/><stop offset="1" stop-color="#D98F1C"/></linearGradient>
 <linearGradient id="hairD" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E8A21E"/><stop offset="1" stop-color="#B8730F"/></linearGradient>
 <linearGradient id="capBox" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#120C24" stop-opacity=".78"/>
  <stop offset="1" stop-color="#120C24" stop-opacity=".62"/></linearGradient>
'''

def caption(lines, y, sizes, cols, box=True):
    """lines: list of list of (text,color) runs; centered."""
    out = []
    total = sum(sizes) * 1.08
    if box:
        out.append(f'<rect x="70" y="{y - sizes[0]*.95:.0f}" width="940" height="{total + 6:.0f}" rx="28" fill="url(#capBox)"/>')
    yy = y
    for runs, s in zip(lines, sizes):
        spans = "".join(f'<tspan fill="{c}">{t}</tspan>' for t, c in runs)
        out.append(f'<text x="540" y="{yy:.0f}" font-family="Poppins" font-weight="700" font-size="{s}" text-anchor="middle" '
                   f'stroke="#0B0716" stroke-width="10" style="paint-order:stroke" letter-spacing="1">{spans}</text>')
        yy += s * 1.08
    return "".join(out)
