"""Static parallax layers rasterized ONCE to PNG (render optimizer: cached). Authored in screen space at the default camera C0.
far skyline (f .12) / mid terraces (f .4) / near shopfronts (f .8) / street (f 1) / foreground bollards blurred (f 1.5)."""
import random, os
from rend import R
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "layers"); os.makedirs(OUT, exist_ok=True)
INK = "#120C24"
LAYERS = {  # name: (x0, y0, w, h, f)  in authored screen coords
    "far": (-1100, 0, 3300, 1000, .12), "mid": (-1300, 120, 3700, 1060, .4),
    "near": (-1700, 260, 4600, 1060, .8), "street": (-2200, 1100, 5600, 1700, 1.0), "fg": (-2600, 1500, 6400, 900, 1.5)}
def svg(w, h, body, defs=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>{defs}</defs>{body}</svg>'
def win(r, x, y, w, h, lit):
    c = r.choice(["#FFC56E", "#FFB25A", "#FFD99A", "#9FD8FF"]) if lit else "#241A44"
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" opacity="{.95 if lit else 1}"/>'
    if lit: s += f'<rect x="{x}" y="{y+h*.55}" width="{w}" height="{h*.45}" fill="#000" opacity=".18"/>'
    return s
def far():
    x0, y0, W, H, _ = LAYERS["far"]; r = random.Random(1); s = ""
    defs = '<radialGradient id="moon"><stop offset="0" stop-color="#FFF4D8"/><stop offset=".08" stop-color="#FFE8B8" stop-opacity=".9"/><stop offset=".3" stop-color="#B9A0FF" stop-opacity=".18"/><stop offset="1" stop-color="#7A5CFF" stop-opacity="0"/></radialGradient>'
    s += f'<circle cx="{1900}" cy="230" r="520" fill="url(#moon)"/>'
    x = 0
    while x < W:                                   # distant skyline silhouettes
        w = r.randint(90, 220); h = r.randint(220, 520)
        s += f'<rect x="{x}" y="{900-h}" width="{w}" height="{h+100}" fill="#2A1F5C"/>'
        for k in range(r.randint(4, 14)): s += f'<rect x="{x+r.randint(8,w-12)}" y="{900-h+r.randint(10,h-20)}" width="5" height="7" fill="#FFCF80" opacity="{r.uniform(.4,.9):.2f}"/>'
        x += w + r.randint(-20, 10)
    for cx_ in (650, 2500):                         # domes
        s += f'<path d="M{cx_-120},640 Q{cx_},420 {cx_+120},640Z" fill="#33276A"/><rect x="{cx_-8}" y="440" width="16" height="40" fill="#33276A"/>'
    tx = 1250                                        # original clock tower: shaft, glowing faces, spire
    s += f'<rect x="{tx-55}" y="260" width="110" height="700" fill="#3A2D78"/><rect x="{tx-55}" y="260" width="30" height="700" fill="#4A3B8E"/>'
    s += f'<rect x="{tx-70}" y="250" width="140" height="160" fill="#3A2D78"/><circle cx="{tx}" cy="330" r="48" fill="#FFE6A8"/><circle cx="{tx}" cy="330" r="62" fill="#FFE6A8" opacity=".25"/>'
    s += f'<path d="M{tx},330 L{tx},298 M{tx},330 L{tx+22},338" stroke="#3A2D78" stroke-width="5" stroke-linecap="round"/>'
    s += f'<path d="M{tx-70},250 L{tx},40 L{tx+70},250Z" fill="#33276A"/><path d="M{tx},40 L{tx},0" stroke="#33276A" stroke-width="6"/>'
    for k in range(6): s += f'<rect x="{tx-48+k*18}" y="430" width="8" height="400" fill="#2A1F5C" opacity=".6"/>'
    s += f'<rect x="0" y="880" width="{W}" height="120" fill="#2A1F5C"/>'
    s += f'<rect width="{W}" height="{H}" fill="#6A4CFF" opacity=".08"/>'   # haze
    return svg(W, H, s, defs)
def mid():
    x0, y0, W, H, _ = LAYERS["mid"]; r = random.Random(2); s = ""; x = 0
    while x < W:                                    # terraced houses: brick, sash windows, chimneys
        w = r.randint(260, 380); top = r.randint(120, 300); col = r.choice(["#3B2650", "#43294F", "#35244E", "#4A2C52"])
        s += f'<rect x="{x}" y="{top}" width="{w}" height="{H-top}" fill="{col}"/>'
        s += f'<rect x="{x}" y="{top}" width="{w}" height="16" fill="#5A3A68"/><rect x="{x+w-14}" y="{top}" width="14" height="{H-top}" fill="#000" opacity=".2"/>'
        for c_ in range(r.randint(1, 3)): s += f'<rect x="{x+20+c_*90}" y="{top-60}" width="34" height="60" fill="{col}"/><rect x="{x+18+c_*90}" y="{top-66}" width="38" height="10" fill="#5A3A68"/>'
        for row in range(4):
            for c_ in range(3):
                s += win(r, x + 30 + c_ * (w - 60) / 3, top + 50 + row * 150, (w - 60) / 3 - 30, 90, r.random() < .45)
        x += w
    return svg(W, H, s)
def near():
    x0, y0, W, H, _ = LAYERS["near"]; r = random.Random(3); s = ""
    defs = ('<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<linearGradient id="shopL" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFD48A"/><stop offset="1" stop-color="#FF9E4A"/></linearGradient>'
            '<linearGradient id="brick" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#4E2A44"/><stop offset=".5" stop-color="#5C3148"/><stop offset="1" stop-color="#42243E"/></linearGradient>'
            '<linearGradient id="red" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#E8322E"/><stop offset=".6" stop-color="#C21E22"/><stop offset="1" stop-color="#8E1418"/></linearGradient>')
    s += f'<rect width="{W}" height="{H}" fill="url(#brick)"/>'
    for yy in range(0, H, 22):                       # brick courses
        s += f'<line x1="0" y1="{yy}" x2="{W}" y2="{yy}" stroke="#2E1A30" stroke-width="2" opacity=".35"/>'
    signs = [("CAFE", "#FF8A3D"), ("24H", "#3DE8FF"), ("BOOKS", "#FF3D9A"), ("KEBAB", "#FFD23D"), ("PHARMACY", "#3DFF9A"), ("BAR", "#FF3D9A"), ("LAUNDRY", "#3DE8FF")]
    x = 40; k = 0
    while x < W - 300:                               # shopfronts with lit windows, neon fascia, upper windows
        w = r.randint(480, 620); name, nc = signs[k % len(signs)]; k += 1
        for c_ in range(3): s += win(r, x + 40 + c_ * (w - 80) / 3, 120, (w - 80) / 3 - 40, 170, r.random() < .5)
        s += f'<rect x="{x}" y="{380}" width="{w}" height="90" fill="#1C1230"/>'
        s += f'<text x="{x+w/2}" y="{448}" text-anchor="middle" font-family="Poppins" font-weight="700" font-size="58" fill="{nc}" filter="url(#glow)" letter-spacing="6">{name}</text>'
        s += f'<rect x="{x+20}" y="{500}" width="{w-200}" height="{H-560}" fill="url(#shopL)" opacity=".85"/>'
        for sh in range(4): s += f'<rect x="{x+40}" y="{560+sh*120}" width="{w-240}" height="10" fill="#7A3E20" opacity=".55"/>'
        for it in range(14): s += f'<rect x="{x+50+r.randint(0,w-280)}" y="{520+r.randint(0,3)*120}" width="{r.randint(16,40)}" height="{r.randint(20,36)}" fill="{r.choice(["#C2442E","#3A6EA8","#E8C24A","#5A8F4E"])}" opacity=".7"/>'
        s += f'<rect x="{x+w-160}" y="{520}" width="130" height="{H-580}" fill="#2A1A2E"/><rect x="{x+w-150}" y="{530}" width="110" height="250" fill="#FFC870" opacity=".55"/>'
        s += f'<rect x="{x+20}" y="{500}" width="{w-40}" height="{H-560}" fill="none" stroke="#1C1230" stroke-width="10"/>'
        x += w + 60
    px = 2350                                        # red phone box (generic, no brand)
    s += f'<rect x="{px}" y="{H-640}" width="170" height="600" rx="10" fill="url(#red)" stroke="#5A0C10" stroke-width="5"/>'
    s += f'<path d="M{px-6},{H-640} Q{px+85},{H-700} {px+176},{H-640}Z" fill="#C21E22" stroke="#5A0C10" stroke-width="5"/>'
    s += f'<rect x="{px+20}" y="{H-610}" width="130" height="34" fill="#FFF2D0"/><text x="{px+85}" y="{H-584}" text-anchor="middle" font-family="Poppins" font-weight="700" font-size="22" fill="#222">TELEPHONE</text>'
    for rr in range(6):
        for cc in range(3): s += f'<rect x="{px+22+cc*44}" y="{H-560+rr*70}" width="36" height="60" fill="#FFE2A0" opacity=".75"/>'
    s += f'<rect width="{W}" height="{H}" fill="#3A1F7A" opacity=".18"/>'
    return svg(W, H, s, defs)
def street():
    x0, y0, W, H, _ = LAYERS["street"]; r = random.Random(4); s = ""
    defs = ('<linearGradient id="pave" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3A2F56"/><stop offset="1" stop-color="#4C3E6C"/></linearGradient>'
            '<linearGradient id="road" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1E1736"/><stop offset="1" stop-color="#120D24"/></linearGradient>'
            '<radialGradient id="lampG"><stop offset="0" stop-color="#FFE2A0" stop-opacity=".95"/><stop offset=".25" stop-color="#FFC870" stop-opacity=".35"/><stop offset="1" stop-color="#FFC870" stop-opacity="0"/></radialGradient>'
            '<filter id="rb" x="-50%" y="-10%" width="200%" height="120%"><feGaussianBlur stdDeviation="10 30"/></filter>')
    py = 50                                           # pavement back edge (screen 1150)
    s += f'<rect x="0" y="{py}" width="{W}" height="200" fill="url(#pave)"/>'
    for xx in range(0, W, 140): s += f'<path d="M{xx},{py} L{xx-60},{py+200}" stroke="#2A2244" stroke-width="3"/>'
    s += f'<line x1="0" y1="{py+100}" x2="{W}" y2="{py+100}" stroke="#2A2244" stroke-width="3"/>'
    s += f'<rect x="0" y="{py+200}" width="{W}" height="30" fill="#6A5A8A"/><rect x="0" y="{py+226}" width="{W}" height="8" fill="#1A1430"/>'
    s += f'<rect x="0" y="{py+234}" width="{W}" height="{H-py-234}" fill="url(#road)"/>'
    for xx in range(0, W, 200):                      # wet reflections of shop light / neon
        c = r.choice(["#FF8A3D", "#3DE8FF", "#FF3D9A", "#FFC870", "#FFD23D"])
        s += f'<rect x="{xx+r.randint(0,80)}" y="{py+250}" width="{r.randint(30,70)}" height="{r.randint(300,700)}" fill="{c}" opacity="{r.uniform(.12,.3):.2f}" filter="url(#rb)"/>'
    for xx in range(100, W, 520): s += f'<rect x="{xx}" y="{py+620}" width="240" height="22" fill="#E8E0C8" opacity=".55"/>'   # lane dashes
    for xx in range(-60, W, 46): s += f'<rect x="{xx}" y="{py+262}" width="26" height="8" fill="#E8D44A" opacity=".55"/>'     # yellow line
    for lx in range(500, W, 1250):                   # lamp posts on the kerb + pools of light
        s += f'<ellipse cx="{lx}" cy="{py+90}" rx="330" ry="60" fill="#FFC870" opacity=".22"/>'
        s += f'<rect x="{lx-9}" y="{py-900}" width="18" height="925" fill="#16112A"/><rect x="{lx-4}" y="{py-900}" width="5" height="925" fill="#3A2F5C"/><rect x="{lx-16}" y="{py+5}" width="32" height="22" rx="4" fill="#16112A"/>'
        s += f'<path d="M{lx},{py-900} Q{lx+10},{py-960} {lx+90},{py-960}" fill="none" stroke="#16112A" stroke-width="14"/>'
        s += f'<path d="M{lx+60},{py-965} L{lx+130},{py-965} L{lx+118},{py-930} L{lx+72},{py-930}Z" fill="#16112A"/>'
        s += f'<circle cx="{lx+95}" cy="{py-925}" r="200" fill="url(#lampG)"/>'
        s += f'<rect x="{lx+60}" y="{py+260}" width="70" height="520" fill="#FFC870" opacity=".3" filter="url(#rb)"/>'
    return svg(W, H, s, defs)
def fg():
    x0, y0, W, H, _ = LAYERS["fg"]; r = random.Random(5); s = ""
    defs = '<filter id="b" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="16"/></filter>'
    g = ""
    for bx in range(200, W, 900):                   # black bollards + railing, out of focus
        g += f'<rect x="{bx}" y="300" width="90" height="600" rx="40" fill="#0E0A1C"/><rect x="{bx+10}" y="320" width="20" height="560" fill="#4A3E70"/>'
        g += f'<rect x="{bx-10}" y="360" width="110" height="26" fill="#C9A23A"/>'
    s = f'<g filter="url(#b)">{g}</g>'
    return svg(W, H, s, defs)
if __name__ == "__main__":
    import sys
    for name, fn in (("far", far), ("mid", mid), ("near", near), ("street", street), ("fg", fg)):
        x0, y0, W, H, f = LAYERS[name]
        rr = R(W, H); rr.shot(fn(), f"{OUT}/{name}.png", transparent=True); rr.close()
        print(name, W, H)
