"""Scribble Folk dolphin ('Delfi'): same ink/fill/shade language as Toma, tired face, holds a coffee.
dolphin(c, expr) draws in a 1500x1000 local frame (facing right). Sheet: 4 expressions.
usage: python3 dolphin.py out.png"""
import math, sys, random
import numpy as np
from PIL import Image, ImageDraw
from scribble_lib import Char, ellipse, mix, limb, bumps, INK
from cast import FONT

BLUE, BELLY, DARK = (112, 156, 206, 255), (226, 234, 242, 255), (80, 118, 170, 255)
WHITE = (252, 248, 238, 255)


def dolphin(c, expr='tired', steam=True):
    r = random.Random(4)
    # tail flukes + dorsal fin behind the body
    c.part([(400, 505), (318, 452), (250, 380), (222, 398), (258, 478), (292, 520), (256, 578), (214, 652), (246, 664), (322, 594), (402, 545)], DARK, smooth=1, shade=.2, lw=11)
    c.part([(700, 372), (742, 262), (800, 232), (792, 262), (840, 352)], DARK, smooth=1, shade=.2, lw=11)
    body = [(390, 505), (480, 452), (620, 388), (780, 338), (900, 304), (1000, 292), (1090, 312), (1152, 362), (1176, 428), (1186, 466),
            (1262, 474), (1306, 494), (1300, 516), (1262, 526), (1186, 530), (1152, 582), (1062, 640), (900, 680), (720, 668), (560, 612), (452, 560), (390, 536)]
    c.part(body, BLUE, smooth=2, shade=.12, lw=12)
    c.part([(1184, 534), (1150, 586), (1062, 644), (900, 684), (720, 672), (560, 616), (470, 570), (600, 590), (760, 622), (920, 628), (1060, 592), (1150, 540)],
           BELLY, smooth=2, shade=0, lw=6)
    c.part(bumps(860, 352, 130, 22, n=4, seed=2, amt=.2), mix(BLUE, (255, 255, 255), .4), shade=0, ink=False)    # back highlight
    c.ink([(912, 300), (930, 286), (948, 300)], 7)                                                                  # blowhole
    for _ in range(16):                                                                                             # stubble on the beak
        c.dot(r.uniform(1200, 1285), r.uniform(484, 512), 3, mix(BLUE, (40, 40, 70), .5))
    ex, ey, er = 1080, 408, 50
    E = expr
    if E == 'happy':
        c.ink([(ex - er, ey + 10), (ex, ey - 30), (ex + er, ey + 10)], 13)
        c.part(ellipse(ex + 30, ey + 72, 34, 15), mix(BLUE, (240, 120, 140), .65), shade=0, ink=False)
    else:
        rr = er * (1.6 if E == 'shocked' else 1.0)
        top = ey - rr * 1.1 if E == 'shocked' else ey - rr * (.25 if E == 'tired' else .02)
        bot = ey + rr * 1.1
        c.part([(x, min(max(y, top), bot)) for x, y in ellipse(ex, ey, rr, rr * 1.1, n=48)], WHITE, smooth=0, shade=0, lw=10)
        pr = rr * (.18 if E == 'shocked' else .4)
        py = min(max(ey + 8, top + pr), bot - pr)
        c.dot(ex + 10, py, pr, INK); c.dot(ex + 10 - pr * .35, py - pr * .4, max(pr * .3, 3), (255, 255, 255, 255))
        if top > ey - rr:
            c.ink([(ex - rr * 1.05, top + 2), (ex, top - 5), (ex + rr * 1.05, top + 2)], 11)
        if E != 'shocked':
            c.ink([(ex - 36, ey + 66), (ex, ey + 76), (ex + 34, ey + 64)], 6)
            c.ink([(ex - 22, ey + 84), (ex + 16, ey + 84)], 4)
    brow = {'tired': [(ex - 52, ey - 40), (ex + 52, ey - 30)], 'happy': [(ex - 52, ey - 58), (ex, ey - 80), (ex + 52, ey - 58)],
            'shocked': [(ex - 64, ey - 118), (ex, ey - 146), (ex + 64, ey - 120)], 'annoyed': [(ex - 54, ey - 54), (ex + 52, ey - 18)]}[E]
    c.ink(brow, 14)
    if E == 'shocked':
        c.part([(1186, 526), (1290, 514), (1262, 584), (1194, 600)], (90, 30, 40, 255), smooth=2, lw=9, shade=0)
        c.part(ellipse(1228, 580, 34, 11), (235, 110, 125, 255), shade=0, ink=False)
        for k in range(4):
            c.part([(1200 + k * 20, 524), (1212 + k * 20, 522), (1206 + k * 20, 538)], WHITE, smooth=0, shade=0, lw=3)
        c.part([(1210, 300), (1224, 336), (1210, 350), (1196, 336)], (110, 190, 250, 255), smooth=2, shade=0, lw=5)
        c.d.text(c.T([(1250, 170)])[0], "!", fill=(255, 70, 70, 255), font=FONT.font_variant(size=int(160 * c.s)))
    elif E == 'happy':
        c.ink([(1302, 510), (1230, 528), (1176, 530), (1146, 508), (1140, 486)], 9)    # big curling dolphin smile
        c.ink([(1134, 482), (1150, 470)], 6)
    elif E == 'annoyed':
        c.ink([(1300, 512), (1186, 530)], 9)
        for k in range(3):
            c.part(bumps(940 + k * 34, 240 - k * 60, 32 + k * 9, 24 + k * 7, n=5, seed=k, amt=.35), (250, 250, 250, 255), shade=.2, lw=6)
    else:  # tired: lopsided half-smile
        c.ink([(1300, 512), (1240, 526), (1190, 530), (1166, 522)], 9)
    cx_, cy_ = 1010, 720                                   # pectoral fin bent forward, gripping a paper coffee cup
    c.part([(cx_ - 38, cy_ - 96), (cx_ + 52, cy_ - 96), (cx_ + 42, cy_ + 42), (cx_ - 28, cy_ + 42)], (240, 236, 226, 255), smooth=0, shade=.18, lw=9)
    c.part([(cx_ - 34, cy_ - 52), (cx_ + 48, cy_ - 52), (cx_ + 45, cy_ - 12), (cx_ - 31, cy_ - 12)], (150, 90, 60, 255), smooth=0, shade=0, lw=5)
    c.part([(cx_ - 46, cy_ - 116), (cx_ + 60, cy_ - 116), (cx_ + 56, cy_ - 94), (cx_ - 42, cy_ - 94)], (70, 50, 50, 255), smooth=0, shade=0, lw=6)
    if False:  # cup bubbles crossed the face (read as tears); blowhole bubbles carry the gag instead
        for k, (bx, by, br) in enumerate(((cx_ + 4, cy_ - 150, 14), (cx_ + 30, cy_ - 200, 10), (cx_ + 8, cy_ - 250, 17), (cx_ + 36, cy_ - 310, 8))):
            c.part(ellipse(bx, by, br, br), (200, 236, 250, 255), shade=0, lw=4); c.dot(bx - br * .3, by - br * .3, br * .25, (255, 255, 255, 255))
    if E != 'shocked' and steam:
        for k in range(2):
            c.ink([(cx_ + k * 30 + 12 * math.sin(t * 1.3 + k), cy_ - 126 - t * 24) for t in np.linspace(0, 4, 16)], 5, col=(255, 255, 255, 190))
    c.part([(940, 626), (910, 672), (930, 724), (1036, 730), (1044, 690), (992, 664)], DARK, smooth=2, shade=.2, lw=10)


EXPRS = ['tired', 'happy', 'shocked', 'annoyed']

if __name__ == "__main__":
    CW, CH = 1080, 760
    sheet = Image.new("RGBA", (2 * CW, 2 * CH), (210, 236, 246, 255))
    d = ImageDraw.Draw(sheet)
    for i, e in enumerate(EXPRS):
        c = Char((1500, 1000), seed=30 + i)
        dolphin(c, e)
        im = c.img.crop((170, 120, 1370, 800)).resize((CW - 40, int((CW - 40) * 680 / 1200)), Image.LANCZOS)
        x0, y0 = (i % 2) * CW, (i // 2) * CH
        d.rounded_rectangle([x0 + 10, y0 + 10, x0 + CW - 10, y0 + CH - 10], 24, fill=(232, 246, 252, 255), outline=(170, 210, 230, 255), width=4)
        for k in range(4):  # little water lines
            wy = y0 + 640 + k * 18
            d.line([(x0 + 60 + k * 40, wy), (x0 + 300 + k * 40, wy)], fill=(150, 200, 230, 255), width=4)
        sheet.alpha_composite(im, (x0 + 20, y0 + 60))
        d.text((x0 + 40, y0 + CH - 80), f"Delfi - {e}", fill=(40, 60, 90, 255), font=FONT.font_variant(size=44))
    sheet.convert("RGB").save(sys.argv[1] if len(sys.argv) > 1 else "dolphin.png")
