"""The boy (from the Rapunzel Short), re-dressed: red zip jacket, grey tee, black jeans, white sneakers.
Frontal rig, feet at (0,0), ~1040 px tall. Pregnancy belly is a pressure shape (belly 0..2)."""
import math
from rig import fk2, ik2, limb, clamp, lerp
from faces_rog import boy_face, ROG_EXPR

BOY_DEFS = '''
 <radialGradient id="skinR" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#F2C29E"/><stop offset=".7" stop-color="#D99A72"/><stop offset="1" stop-color="#B07450"/></radialGradient>
 <linearGradient id="jacket" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9E1C1C"/><stop offset=".45" stop-color="#E23B32"/><stop offset=".6" stop-color="#D3302A"/><stop offset="1" stop-color="#8A1616"/></linearGradient>
 <linearGradient id="jeans" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#121218"/><stop offset=".5" stop-color="#2E2E3A"/><stop offset="1" stop-color="#101016"/></linearGradient>
 <linearGradient id="tee" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7E828E"/><stop offset=".5" stop-color="#A9ADB8"/><stop offset="1" stop-color="#70747F"/></linearGradient>
 <radialGradient id="bellyG" cx=".38" cy=".32" r=".75"><stop offset="0" stop-color="#C4C8D2"/><stop offset=".7" stop-color="#9A9EAA"/><stop offset="1" stop-color="#6E727C"/></radialGradient>
'''
BOY_BASE = dict(lean=0, tilt=0, look=0, blink=0, expr="neutral", talk=0, t=0.0,
                armL=(20, -20), armR=(-20, 20), legL=(8, -6), legR=(-8, 6), hipDrop=0, belly=0.0, sway=0.0, handL=None, handR=None)
JINK = "#3A0A0A"

_CID = [0]
def slimb(p0, p1, p2, r0, r1, r2, fill, stroke, sw=3):
    """limb + seahorse-style shading, clipped to the limb so joints never double up."""
    _CID[0] += 1; cid = f"lc{_CID[0]}"
    base = limb(p0, p1, p2, r0, r1, r2, fill, stroke, sw)
    clip = limb(p0, p1, p2, r0, r1, r2, "#000", "none", 0)
    xs = [p0[0], p1[0], p2[0]]; ys = [p0[1], p1[1], p2[1]]; m = max(r0, r1) + 4
    x0, y0, w, h = min(xs) - m, min(ys) - m, max(xs) - min(xs) + 2 * m, max(ys) - min(ys) + 2 * m
    return (base + f'<clipPath id="{cid}">{clip}</clipPath><g clip-path="url(#{cid})">'
            f'<rect x="{x0:.0f}" y="{y0:.0f}" width="{w:.0f}" height="{h:.0f}" fill="url(#sh3d)" opacity=".75"/>'
            f'<rect x="{x0:.0f}" y="{y0:.0f}" width="{w:.0f}" height="{h:.0f}" fill="url(#hl3d)" opacity=".7"/></g>')

def hand(el, ha, side=1):
    a = math.degrees(math.atan2(ha[1] - el[1], ha[0] - el[0])) - 90
    return (f'<g transform="translate({ha[0]:.1f} {ha[1]:.1f}) rotate({a:.1f})">'
            f'<path d="M-17,-6 Q-20,18 -12,30 Q-2,36 8,32 Q18,24 17,-4 Z" fill="url(#skinR)" stroke="#4A2416" stroke-width="2.5"/>'
            f'<path d="M-6,30 L-7,42 M2,32 L2,45 M10,28 L11,40" stroke="#4A2416" stroke-width="7" stroke-linecap="round"/>'
            f'<path d="M-6,30 L-7,42 M2,32 L2,45 M10,28 L11,40" stroke="#E2AE88" stroke-width="4.5" stroke-linecap="round"/>'
            f'<path d="M{17*side},2 Q{26*side},10 {22*side},22" stroke="#4A2416" stroke-width="9" stroke-linecap="round" fill="none"/>'
            f'<path d="M{17*side},2 Q{26*side},10 {22*side},22" stroke="#E2AE88" stroke-width="6" stroke-linecap="round" fill="none"/>'
            f'<ellipse cx="-4" cy="6" rx="8" ry="10" fill="#fff" opacity=".2"/></g>')

def sneaker(an, ang, fl):
    return (f'<g transform="translate({an[0]:.1f} {an[1]:.1f}) rotate({-ang*0.6:.1f})">'
            f'<path d="M-26,-26 L-24,4 Q{-30-fl*8},22 {fl*36},24 L{30+fl*14},24 Q{34+fl*10},4 22,-6 L22,-26Z" fill="#F4F4F0" stroke="#2A2A30" stroke-width="3"/>'
            f'<path d="M{-30-fl*8},18 L{30+fl*14},18 L{30+fl*14},26 L{-30-fl*8},26Z" fill="#D8D8D0" stroke="#2A2A30" stroke-width="2"/>'
            f'<path d="M-14,-14 l20,6 M-12,-4 l20,6" stroke="#C83030" stroke-width="3"/></g>')

def backhead(p):
    """back of the head (lying face-down): hair mass, ears, bandana band + knot tails"""
    return ('<path d="M-36,-836 L-30,-800 L30,-800 L36,-836Z" fill="url(#skinR)" stroke="#4A2416" stroke-width="2.5"/>'
            '<ellipse cx="-68" cy="-904" rx="9" ry="16" fill="url(#skinR)" stroke="#4A2416" stroke-width="2.5"/><ellipse cx="68" cy="-904" rx="9" ry="16" fill="url(#skinR)" stroke="#4A2416" stroke-width="2.5"/>'
            '<path d="M-66,-900 Q-76,-1030 0,-1040 Q76,-1030 66,-900 Q60,-846 30,-830 Q0,-822 -30,-830 Q-60,-846 -66,-900Z" fill="#3A2214" stroke="#1A0E06" stroke-width="3"/>'
            '<path d="M-40,-1000 Q-30,-930 -36,-860 M0,-1030 Q6,-940 0,-846 M40,-1000 Q34,-930 38,-862" stroke="#5A3A24" stroke-width="5" fill="none" opacity=".8"/>'
            '<path d="M-72,-966 Q0,-990 74,-966 L74,-944 Q0,-968 -72,-944Z" fill="#C8302A" stroke="#6A1410" stroke-width="3"/>'
            '<path d="M-10,-968 Q0,-984 12,-966 Q0,-950 -10,-968Z" fill="#B0281F" stroke="#6A1410" stroke-width="2.5"/>'
            '<path d="M0,-962 Q-14,-930 -22,-896 Q-6,-910 2,-930 Q10,-906 22,-892 Q16,-930 4,-962Z" fill="#B0281F" stroke="#6A1410" stroke-width="2.5"/>')

def beanie():
    return ('<path d="M-74,-950 Q-80,-1060 0,-1066 Q80,-1060 74,-950 Z" fill="#2E6A4A" stroke="#0E2A1C" stroke-width="4"/>'
            '<path d="M-78,-958 L78,-958 L76,-930 L-76,-930Z" fill="#245A3C" stroke="#0E2A1C" stroke-width="4"/><circle cx="0" cy="-1068" r="16" fill="#E8E2D0" stroke="#0E2A1C" stroke-width="3"/>')
def glasses():
    return ''.join(f'<circle cx="{ex}" cy="-914" r="20" fill="#AEE0FF" fill-opacity=".18" stroke="#1A1A22" stroke-width="5"/>' for ex in (-28, 26)) + '<path d="M-8,-916 Q0,-922 6,-916" stroke="#1A1A22" stroke-width="5" fill="none"/>'

def balaclava(p):
    """black knit ski mask: covers head and neck, one eye slit, knit ribs"""
    o = ('<path d="M-78,-900 Q-90,-1060 0,-1066 Q90,-1060 80,-900 Q78,-846 52,-812 L56,-780 L-56,-780 L-52,-812 Q-78,-846 -78,-900Z" fill="#17171E" stroke="#050508" stroke-width="4"/>'
         '<path d="M-60,-936 Q0,-950 62,-936 L60,-896 Q0,-886 -60,-896Z" fill="url(#skinR)" stroke="#050508" stroke-width="3"/>')
    for ex in (-28, 28):
        o += f'<ellipse cx="{ex}" cy="-916" rx="13" ry="9" fill="#F2EEE8" stroke="#050508" stroke-width="2.5"/><circle cx="{ex+2}" cy="-915" r="5.5" fill="#0A0A0E"/>'
        o += f'<path d="M{ex-16},{-934+(6 if ex<0 else 0)} L{ex+16},{-934+(0 if ex<0 else 6)}" stroke="#050508" stroke-width="7" stroke-linecap="round"/>'   # angry brow line through the slit
    for k in range(9): o += f'<path d="M{-60+k*15},-1040 Q{-62+k*15},-980 {-58+k*15},-950" stroke="#2A2A34" stroke-width="3" fill="none" opacity=".8"/>'
    o += '<path d="M-56,-800 L56,-800" stroke="#2A2A34" stroke-width="6"/><path d="M-50,-1040 Q-10,-1062 30,-1050" stroke="#3A3A46" stroke-width="6" fill="none" opacity=".7"/>'
    return o

def boy(p):
    p = {**BOY_BASE, **p}
    s = []; S = s.append
    hd = p["hipDrop"]; bl = p["belly"]; sw = p["sway"]
    q = p.get("q", 0.0); qs = 1 - .2 * q          # q: 3/4 turn toward +x (narrower body, legs/arms swing along x, toes forward)
    hipL, hipR = (34 - 22 * q, -470 + hd), (-34 + 18 * q, -470 + hd)
    for (hp, (a1, a2), fl) in [(hipL, p["legL"], 1), (hipR, p["legR"], -1)]:
        if p.get("footL") is not None and not p.get("sit"):   # IK legs: feet planted on targets (local coords, ground y=0)
            ft = p["footL"] if fl == 1 else p["footR"]
            tgt = (ft[0], ft[1] - 26)
            kn, an = ik2(hp, tgt, 230, 220, bend=-.55 * fl)
            S(slimb(hp, kn, an, 32, 26, 21, "url(#jeans)", "#050508", 3))
        elif p.get("kneel"):   # kneeling, frontal: knees on the ground, shins/feet tucked behind (foreshortened)
            kn = (fl * 50, -34); an = (fl * 58, -12)
            S(slimb(hp, kn, an, 32, 27, 20, "url(#jeans)", "#050508", 3))
            S(f'<ellipse cx="{kn[0]:.1f}" cy="{kn[1]+6:.1f}" rx="30" ry="14" fill="#2E2E3A" stroke="#050508" stroke-width="3"/>')
            S(f'<path d="M{hp[0]+fl*18:.1f},{hp[1]+20:.1f} L{kn[0]+fl*16:.1f},{kn[1]:.1f}" stroke="#4A4A5C" stroke-width="2.5" fill="none" stroke-dasharray="7 5" opacity=".8"/>')
            continue
        elif p.get("sit"):   # seated, frontal: short foreshortened thigh toward camera, shin down to the floor
            kn = (hp[0] + fl * (26 + 10 * bl), hp[1] + 70); an = (hp[0] + fl * (20 + 8 * bl), -26)
            S(slimb(hp, kn, an, 36, 34, 21, "url(#jeans)", "#050508", 3))
            S(f'<ellipse cx="{kn[0]:.1f}" cy="{kn[1]-6:.1f}" rx="34" ry="26" fill="#2E2E3A" stroke="#050508" stroke-width="3"/><ellipse cx="{kn[0]-8:.1f}" cy="{kn[1]-14:.1f}" rx="14" ry="8" fill="#fff" opacity=".18"/>')
        else:
            kn, an = fk2(hp, a1 + fl * 4 * bl, 230, a2, 220)
            S(slimb(hp, kn, an, 32, 26, 21, "url(#jeans)", "#050508", 3))
        S(f'<path d="M{hp[0]+fl*18:.1f},{hp[1]+20:.1f} L{kn[0]+fl*16:.1f},{kn[1]:.1f} L{an[0]+fl*13:.1f},{an[1]-36:.1f}" stroke="#4A4A5C" stroke-width="2.5" fill="none" stroke-dasharray="7 5" opacity=".8"/>')   # side seam
        if not p.get("sit"): S(f'<path d="M{kn[0]-14:.1f},{kn[1]-6:.1f} q14,10 28,0" stroke="#4A4A58" stroke-width="3" fill="none" opacity=".8"/>')   # knee crease
        S(f'<path d="M{an[0]-22:.1f},{an[1]-34:.1f} l44,0" stroke="#3A3A48" stroke-width="5"/>')   # rolled hem
        S(sneaker(an, a1 + a2, 1 if q > .5 else fl))
    S(f'<g transform="rotate({p["lean"] + sw:.2f} 0 {-470+hd}) translate({8*q:.1f} {hd}) scale({qs:.3f} 1)">')
    shL, shR = (80, -790), (-80, -790)
    elR, haR = fk2(shR, p["armR"][0], 150, p["armR"][1], 140)
    if p["handR"]: elR, haR = p["handR"]
    S(slimb(shR, elR, haR, 28, 23, 19, "url(#jacket)", JINK, 3))
    S(f'<path d="M{elR[0]-14:.1f},{elR[1]-8:.1f} q10,10 26,2 M{elR[0]-10:.1f},{elR[1]+8:.1f} q8,8 20,2" stroke="#7A1010" stroke-width="3" fill="none"/>')   # elbow folds
    S(f'<path d="M{haR[0]-18:.1f},{haR[1]-20:.1f} l36,0" stroke="#7A1010" stroke-width="10"/>')   # cuff
    S(hand(elR, haR, -1))
    S('<path d="M-96,-800 Q-110,-870 -60,-890 Q0,-905 60,-890 Q110,-870 96,-800 Q60,-830 0,-832 Q-60,-830 -96,-800Z" fill="#8A1616" stroke="#3A0A0A" stroke-width="3"/>')   # hood
    # tee + belly (the belly pushes the jacket open)
    bw = 62 + 44 * bl; bh = 80 + 46 * bl; bcy = -590 + 14 * bl
    S('<path d="M-76,-800 Q0,-818 76,-800 L70,-600 Q64,-520 62,-470 L-62,-470 Q-64,-520 -70,-600Z" fill="url(#tee)" stroke="#3A3C44" stroke-width="3"/>')
    S('<path d="M-24,-806 Q0,-780 24,-806" stroke="#3A3C44" stroke-width="5" fill="none"/>')   # tee collar
    op = 18 + 50 * bl
    for sg in (-1, 1):   # jacket halves
        x0 = sg * op
        S(f'<path d="M{sg*86},-804 Q{sg*50},-822 {sg*26},-810 L{x0:.0f},-640 Q{x0+sg*4:.0f},-540 {x0+sg*6:.0f},-440 L{sg*(104+18*bl):.0f},-440 Q{sg*(100+14*bl):.0f},-600 {sg*86},-804Z" fill="url(#jacket)" stroke="{JINK}" stroke-width="3"/>')
        S(f'<path d="M{x0+sg*6:.0f},-800 L{x0+sg*2:.0f},-446" stroke="#7A1010" stroke-width="4"/>')   # zipper tape
        S(f'<path d="M{sg*56},-560 L{sg*92},-556 L{sg*94},-500 L{sg*58},-504Z" fill="#B82620" stroke="{JINK}" stroke-width="2.5"/>')   # pocket
        S(f'<path d="M{sg*30},-470 L{sg*102},-470" stroke="#7A1010" stroke-width="12"/>')   # hem band
        S(f'<path d="M{sg*70},-760 Q{sg*60},-680 {sg*66},-600" stroke="#F25A4E" stroke-width="5" fill="none" opacity=".55"/>')   # light fold
    S(f'<path d="M-96,-804 Q0,-826 96,-804 L104,-440 L-104,-440Z" fill="url(#sh3d)" opacity=".55"/><path d="M-96,-804 Q0,-826 96,-804 L104,-440 L-104,-440Z" fill="url(#hl3d)" opacity=".6"/>')
    S('<path d="M-70,-470 Q0,-452 70,-470 L70,-440 L-70,-440Z" fill="#05050A" opacity=".35"/>')   # AO under the hem
    if bl > .02:
        S(f'<ellipse cx="0" cy="{bcy+bh*.9:.0f}" rx="{bw*.8:.0f}" ry="{bh*.18:.0f}" fill="#000" opacity=".25" filter="url(#b6)"/>')
        S(f'<ellipse cx="0" cy="{bcy:.0f}" rx="{bw:.0f}" ry="{bh:.0f}" fill="url(#bellyG)" stroke="#3A3C44" stroke-width="3"/>')
        S(f'<path d="M{-bw*.55:.0f},{bcy+bh*.55:.0f} Q0,{bcy+bh*.9:.0f} {bw*.55:.0f},{bcy+bh*.55:.0f}" stroke="#5A5E68" stroke-width="3" fill="none" opacity=".6"/>')
        S(f'<ellipse cx="{-bw*.3:.0f}" cy="{bcy-bh*.35:.0f}" rx="{bw*.25:.0f}" ry="{bh*.18:.0f}" fill="#fff" opacity=".25"/>')
        if bl > .5: S(f'<circle cx="0" cy="{bcy+bh*.15:.0f}" r="5" fill="#5A5E68"/>')   # navel through the shirt
        if bl > 1.1:   # the tee rides up: a crescent of belly skin
            k = clamp(bl - 1.1)
            S(f'<path d="M{-bw*.62:.0f},{bcy+bh*.62:.0f} Q0,{bcy+bh*(.62+.5*k):.0f} {bw*.62:.0f},{bcy+bh*.62:.0f} Q0,{bcy+bh*(.98):.0f} {-bw*.62:.0f},{bcy+bh*.62:.0f}Z" fill="url(#skinR)" stroke="#4A2416" stroke-width="2.5"/>')
        if p.get("popNavel"):   # thumbnail: tee stretched to the limit, belly skin out, popped navel
            for k2 in range(4):
                yy = bcy - bh * .55 + k2 * bh * .22
                S(f'<path d="M{-bw*.7:.0f},{yy:.0f} Q{-bw*.35:.0f},{yy-bh*.08:.0f} {-bw*.15:.0f},{yy+bh*.02:.0f} M{bw*.7:.0f},{yy+bh*.05:.0f} Q{bw*.4:.0f},{yy-bh*.04:.0f} {bw*.2:.0f},{yy+bh*.06:.0f}" stroke="#7A7E88" stroke-width="2.5" fill="none" opacity=".7"/>')
            S(f'<path d="M{-bw*.86:.0f},{bcy+bh*.3:.0f} Q0,{bcy+bh*.05:.0f} {bw*.86:.0f},{bcy+bh*.3:.0f} Q{bw*.8:.0f},{bcy+bh*.85:.0f} 0,{bcy+bh*.99:.0f} Q{-bw*.8:.0f},{bcy+bh*.85:.0f} {-bw*.86:.0f},{bcy+bh*.3:.0f}Z" fill="url(#skinR)" stroke="#4A2416" stroke-width="3"/>')
            S(f'<path d="M{-bw*.86:.0f},{bcy+bh*.3:.0f} Q0,{bcy+bh*.05:.0f} {bw*.86:.0f},{bcy+bh*.3:.0f}" stroke="#9A9EA8" stroke-width="9" fill="none"/>')
            S(f'<ellipse cx="{-bw*.3:.0f}" cy="{bcy+bh*.45:.0f}" rx="{bw*.22:.0f}" ry="{bh*.1:.0f}" fill="#fff" opacity=".3"/>')
            S(f'<circle cx="0" cy="{bcy+bh*.55:.0f}" r="9" fill="#C98A68" stroke="#4A2416" stroke-width="2.5"/><circle cx="-2" cy="{bcy+bh*.55-3:.0f}" r="3" fill="#fff" opacity=".5"/>')
    st_ = p.get("stain", 0)
    if st_ > .01 and not p.get("back"):   # blood soaking the jacket under the hand (dark on red: no wound shown)
        S(f'<path d="M{36-44*st_:.0f},-560 Q{36-40*st_:.0f},{-560-70*st_:.0f} 36,{-560-74*st_:.0f} Q{36+46*st_:.0f},{-560-60*st_:.0f} {36+42*st_:.0f},-560 '
          f'Q{36+40*st_:.0f},{-560+80*st_:.0f} {40+6*st_:.0f},{-560+120*st_:.0f} Q{30:.0f},{-560+70*st_:.0f} {36-44*st_:.0f},-560Z" fill="#4A0710" opacity=".85"/>')
        S(f'<ellipse cx="{36-12*st_:.0f}" cy="{-580-20*st_:.0f}" rx="{14*st_:.0f}" ry="{9*st_:.0f}" fill="#FF8A8A" opacity=".25"/>')
    if p.get("back"):
        S(f'<path d="M-100,-806 Q0,-828 100,-806 L106,-440 L-106,-440Z" fill="url(#jacket)" stroke="{JINK}" stroke-width="3"/>')
        S(f'<path d="M0,-800 L0,-470" stroke="#7A1010" stroke-width="3" opacity=".7"/><path d="M-102,-470 L102,-470" stroke="#7A1010" stroke-width="12"/>')
        S('<path d="M-70,-812 Q-80,-740 0,-720 Q80,-740 70,-812 Q0,-836 -70,-812Z" fill="#8A1616" stroke="#3A0A0A" stroke-width="3"/>')   # hood lying on the back
        S('<path d="M-100,-806 Q0,-828 100,-806 L106,-440 L-106,-440Z" fill="url(#sh3d)" opacity=".5"/>')
    S(f'<path d="M-34,-812 Q0,-842 34,-812 L30,-790 Q0,-808 -30,-790Z" fill="#B82620" stroke="{JINK}" stroke-width="3"/>')   # collar
    S('<path d="M-24,-796 Q0,-786 24,-796 L22,-780 Q0,-772 -22,-780Z" fill="#000" opacity=".25"/>')   # collar AO
    for sg in (-1, 1):
        S(f'<path d="M{sg*(op+18):.0f},-800 Q{sg*(op+22):.0f},-740 {sg*(op+14):.0f},{-700+8*math.sin(p["t"]*4+sg):.0f}" stroke="#F2F2F2" stroke-width="4" fill="none"/><circle cx="{sg*(op+14):.0f}" cy="{-700+8*math.sin(p["t"]*4+sg):.0f}" r="5" fill="#D8D8D8" stroke="#2A2A30" stroke-width="1.5"/>')   # drawstrings
    zx = op + 6
    S(f'<rect x="{zx-5:.0f}" y="{-700-30*bl:.0f}" width="10" height="26" rx="4" fill="#D8D8E0" stroke="#2A2A30" stroke-width="2" transform="rotate({8*math.sin(p["t"]*5):.1f} {zx:.0f} {-700-30*bl:.0f})"/>')   # zip pull swings
    S('<path d="M-24,-836 L-26,-796 Q0,-786 26,-796 L24,-836Z" fill="url(#skinR)"/>')
    S(f'<g transform="scale({1/qs:.4f} 1) rotate({p["tilt"]:.2f} 0 -830) translate(0 -830) scale(1.14) translate(0 830)">{backhead(p) if p.get("backhead") else boy_face(p)}{balaclava(p) if p.get("mask") else ""}{beanie() if p.get("beanie") else ""}{glasses() if p.get("glasses") else ""}'
      '<path d="M-62,-920 Q-66,-1000 0,-1006 Q66,-1000 64,-920 Q62,-866 36,-830 Q10,-806 -16,-812 Q-50,-830 -62,-880Z" fill="url(#sh3d)" opacity=".35"/>'
      '<path d="M-62,-920 Q-66,-1000 0,-1006 Q66,-1000 64,-920 Q62,-866 36,-830 Q10,-806 -16,-812 Q-50,-830 -62,-880Z" fill="url(#hl3d)" opacity=".45"/>'
      '<path d="M-40,-1010 Q-10,-1036 30,-1020" stroke="#7A5038" stroke-width="6" fill="none" stroke-linecap="round" opacity=".8"/></g>')
    elL, haL = fk2(shL, p["armL"][0], 150, p["armL"][1], 140)
    if p["handL"]: elL, haL = p["handL"]
    S(slimb(shL, elL, haL, 28, 23, 19, "url(#jacket)", JINK, 3))
    S(f'<path d="M{elL[0]-14:.1f},{elL[1]-8:.1f} q10,10 26,2 M{elL[0]-10:.1f},{elL[1]+8:.1f} q8,8 20,2" stroke="#7A1010" stroke-width="3" fill="none"/>')
    S(f'<path d="M{haL[0]-18:.1f},{haL[1]-20:.1f} l36,0" stroke="#7A1010" stroke-width="10"/>')
    S(hand(elL, haL, 1))
    S('</g>')
    return "".join(s)

def boy_at(x, y, s, p, flip=False, rim=True, shadow=True):
    g = boy(p)
    rimg = f'<g filter="url(#rimCool)" opacity=".45" style="mix-blend-mode:screen">{g}</g>' if rim else ""
    sh = '<ellipse cx="0" cy="18" rx="170" ry="30" fill="url(#aoG)"/>' if shadow else ""
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({s*(-1 if flip else 1):.4f} {s:.4f})">{sh}{g}{rimg}</g>'

def walk(t, speed=1.0, waddle=0.0):
    """walk cycle angles (planted-looking FK) + hip bob; waddle widens stance and adds sway."""
    ph = t * 2 * math.pi * speed
    a = 22 * (1 - .5 * waddle)
    return dict(legL=(a * math.sin(ph) - 4 * waddle, -18 * max(0, math.sin(ph + 1.2)) - 4), legR=(-a * math.sin(ph) + 4 * waddle, -18 * max(0, -math.sin(ph + 1.2)) + 4),
                armL=(-18 * math.sin(ph) + 22, -24), armR=(18 * math.sin(ph) - 22, 24), hipDrop=-8 * abs(math.cos(ph)), sway=6 * waddle * math.sin(ph))

# --------------------------------------------------------------------- better kangaroo (side view, facing right, feet at 0,0)
def kangaroo2(x, y, s, t, hop=0.0):
    from common import smooth, ribbon
    INKK = "#2A1608"
    h = abs(math.sin(hop * math.pi)); st = 1 + .08 * h
    tail = ribbon([(-100, -110), (-210, -70), (-320, -30), (-430, -5 + 10 * math.sin(t * 3))], [74, 52, 30, 8])
    body = smooth([(-120, -120), (-140, -230), (-112, -340), (-46, -410), (24, -446), (62, -440), (74, -398), (72, -330), (84, -250), (88, -170), (64, -100), (20, -66), (-60, -58)], True)
    belly = smooth([(40, -380), (66, -330), (78, -250), (80, -170), (58, -110), (30, -120), (40, -200), (36, -300)], True)
    thigh = smooth([(-134, -104), (-116, -196), (-40, -214), (22, -150), (30, -70), (-20, -28), (-104, -36)], True)
    foot = smooth([(-84, -32), (-40, -44), (60, -22), (118, -10), (112, 4), (-84, 4)], True)
    head = smooth([(26, -432), (32, -494), (68, -528), (122, -524), (168, -503), (198, -484), (188, -466), (152, -458), (110, -450), (68, -438)], True)
    ear = lambda bx, tx, ty, sk: (f'<path d="M{bx-16},{-514} Q{tx-26},{ty+40} {tx},{ty} Q{tx+20},{ty+46} {bx+18},{-512}Z" fill="url(#kgB)" stroke="{INKK}" stroke-width="6" transform="rotate({sk:.1f} {bx} -514)"/>'
                                  f'<path d="M{bx-6},{-520} Q{tx-10},{ty+48} {tx},{ty+14} Q{tx+8},{ty+48} {bx+8},{-518}Z" fill="#E8A8A0"/>')
    o = ('<defs><radialGradient id="kgB" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#E2A468"/><stop offset=".7" stop-color="#B8763E"/><stop offset="1" stop-color="#8A5428"/></radialGradient></defs>'
         f'<path d="{tail}" fill="url(#kgB)" stroke="{INKK}" stroke-width="7"/>'
         f'<path d="{foot}" fill="#9A6030" stroke="{INKK}" stroke-width="7"/>'
         f'<path d="{body}" fill="url(#kgB)" stroke="{INKK}" stroke-width="8"/>'
         f'<path d="{belly}" fill="#F0CFA4" opacity=".9"/>'
         f'<path d="M34,-200 Q62,-170 82,-196" stroke="{INKK}" stroke-width="5" fill="none"/>'   # pouch lip
         # joey peeking out of the pouch
         f'<g transform="translate(58 -214) rotate({6*math.sin(t*2):.1f})"><path d="M-10,-30 Q-18,-62 -4,-66 Q6,-50 4,-30Z M8,-30 Q12,-64 26,-60 Q26,-44 18,-26Z" fill="#C8884A" stroke="{INKK}" stroke-width="4"/>'
         f'<ellipse cx="6" cy="-14" rx="26" ry="22" fill="#D89A5A" stroke="{INKK}" stroke-width="5"/><circle cx="16" cy="-18" r="5" fill="{INKK}"/><circle cx="18" cy="-20" r="1.8" fill="#fff"/>'
         f'<ellipse cx="30" cy="-8" rx="6" ry="4" fill="{INKK}"/></g>'
         f'<path d="{thigh}" fill="url(#kgB)" stroke="{INKK}" stroke-width="7"/>'
         f'<path d="M-90,-170 Q-50,-200 -10,-160" stroke="#F4C890" stroke-width="7" fill="none" opacity=".6"/>'
         f'<path d="M52,-344 Q92,-300 108,{-262+6*math.sin(t*3):.0f}" stroke="{INKK}" stroke-width="30" fill="none" stroke-linecap="round"/>'
         f'<path d="M52,-344 Q92,-300 108,{-262+6*math.sin(t*3):.0f}" stroke="#C8884A" stroke-width="20" fill="none" stroke-linecap="round"/>'
         + ear(62, 40, -612, -8 + 4 * math.sin(t * 2)) + ear(92, 96, -606, 6) +
         f'<path d="{head}" fill="url(#kgB)" stroke="{INKK}" stroke-width="8"/>'
         f'<path d="M128,-470 Q160,-462 186,-470" stroke="#F0CFA4" stroke-width="10" fill="none" opacity=".7"/>'
         f'<ellipse cx="118" cy="-498" rx="12" ry="14" fill="#fff" stroke="{INKK}" stroke-width="4"/><circle cx="122" cy="-497" r="7" fill="{INKK}"/><circle cx="125" cy="-500" r="2.4" fill="#fff"/>'
         f'<path d="M104,-516 Q118,-524 132,-514" stroke="{INKK}" stroke-width="4" fill="none"/>'
         f'<ellipse cx="192" cy="-482" rx="10" ry="8" fill="{INKK}"/><path d="M178,-466 Q166,-458 152,-464" stroke="{INKK}" stroke-width="4" fill="none"/>')
    return f'<g transform="translate({x:.1f} {y - 160*h:.1f}) scale({s/st:.3f} {s*st:.3f})">{o}</g>'


def gait(dist, speed=1.0, waddle=0.0, stride=190.0, lift=46.0, t=0.0):
    """planted-foot gait for the frontal rig moving sideways.
    dist = distance travelled along +x in RIG-LOCAL units (world distance / scale; sign = direction).
    Each foot stays fixed in the world during stance and arcs forward during swing (no sliding).
    Returns params for boy(): footL/footR targets, hipDrop (bob), sway, arms in opposition."""
    d = abs(dist); sg = 1 if dist >= 0 else -1
    w = 34 + 26 * waddle                      # stance width grows when pregnant
    L = stride * (1 - .35 * waddle)
    out = {}
    bob = 0.0
    for name, side, ph0 in (("footL", 1, 0.0), ("footR", -1, .5)):
        ph = (d / L + ph0) % 1.0               # 0..1 over one full cycle of this foot
        if ph < .6:                            # stance: foot fixed in world -> moves backward in local space
            u = ph / .6; x = (.5 - u) * L * .6; y = 0.0
        else:                                  # swing: arcs forward
            u = (ph - .6) / .4; e = .5 - .5 * math.cos(u * math.pi)
            x = (-.5 + e) * L * .6; y = -lift * (1 - waddle * .5) * math.sin(u * math.pi)
            bob += math.sin(u * math.pi)
        out[name] = (side * w + sg * x, y)
    ph = (d / L) % 1.0
    out["hipDrop"] = 14 * abs(math.cos(ph * 2 * math.pi)) - 6 + 4 * waddle
    out["sway"] = (5 + 9 * waddle) * math.sin(ph * 2 * math.pi)
    out["lean"] = -sg * 3 * (1 - waddle) - 6 * waddle
    a = 26 * (1 - .5 * waddle) * math.sin(ph * 2 * math.pi)
    out["armL"] = (22 - a, -20 - .4 * a); out["armR"] = (-22 - a, 20 - .4 * a)
    out["tilt"] = 3 * math.sin(ph * 2 * math.pi + .6)
    return out
