"""Toma's expression library (30) + a sheet. Each expression is just a few person() keys."""
import sys, random
from PIL import Image, ImageDraw
from scribble_lib import Char
from cast import CAST, person, FONT

T = ('stubble', 'bags')   # tired signature kept on every face
N = dict(lid=False, brows='flat', mouth='flat', eye_mode='open', eye_scale=1.0, pupil=1.0, look=(.25, .2), tint=0.0, fx=(), extras=T,
         mouth_scale=1.0, brow_amp=1.0, fx_scale=1.0, eyes=(.34, .21))
EXPR = {
    'tired':         dict(lid=True, brows='tired', mouth='crooked', look=(.1, .4)),
    'happy':         dict(eye_mode='happy', brows='happy', mouth='grin', mouth_scale=1.45, brow_amp=1.4),
    'laughing':      dict(eye_mode='happy', brows='high', mouth='laugh', mouth_scale=1.8, brow_amp=1.5, fx=('tears', 'sparkle'), fx_scale=1.2),
    'surprised':     dict(eye_scale=1.5, pupil=.45, eyes=(.36, .3), brows='high', brow_amp=1.6, mouth='o', mouth_scale=1.8, look=(0, 0)),
    'shocked':       dict(eye_scale=1.8, pupil=.22, eyes=(.36, .26), brows='high', brow_amp=1.9, mouth='scream', mouth_scale=1.9, look=(0, 0), fx=('sweat', 'exclaim'), fx_scale=1.35),
    'angry':         dict(brows='angry', brow_amp=1.8, mouth='teeth', mouth_scale=1.6, tint=.45, fx=('vein',), fx_scale=1.5, look=(0, .1), eye_scale=.85, pupil=1.3),
    'boiling':       dict(brows='angry', brow_amp=2.0, mouth='teeth', mouth_scale=1.7, tint=.85, tint_col=(140, 60, 200), fx=('steam', 'vein'), fx_scale=1.4, eye_mode='squint'),
    'sad':           dict(brows='worried', brow_amp=1.9, mouth='frown', mouth_scale=1.6, look=(0, .7), eye_scale=1.2, fx=('tear',), fx_scale=1.5),
    'crying':        dict(eye_mode='cry', brows='worried', brow_amp=2.0, mouth='sad_open', mouth_scale=1.9, fx=('tears',), fx_scale=1.6),
    'in love':       dict(eye_mode='heart', eye_scale=1.5, eyes=(.34, .3), brows='happy', brow_amp=1.5, mouth='smile', mouth_scale=1.4, extras=T + ('blush',), fx=('hearts',), fx_scale=1.6),
    'dizzy':         dict(eye_mode='spiral', eye_scale=1.35, eyes=(.34, .3), brows='worried', brow_amp=1.6, mouth='wavy', mouth_scale=1.6, tint=.35, tint_col=(140, 200, 120)),
    'KO':            dict(eye_mode='x', eye_scale=1.4, eyes=(.34, .3), brows='flat', mouth='tongue', mouth_scale=1.7),
    'disgusted':     dict(eye_mode='squint', brows='angry', brow_amp=1.7, mouth='wavy', mouth_scale=1.7, tint=.55, tint_col=(120, 190, 80)),
    'suspicious':    dict(eye_mode='squint', brows='raised', brow_amp=1.9, mouth='smirk', mouth_scale=1.5, look=(.9, 0)),
    'smug':          dict(lid=True, brows='raised', brow_amp=1.9, mouth='smirk', mouth_scale=1.6, look=(.7, .1)),
    'bored':         dict(lid=True, brows='flat', mouth='flat', mouth_scale=1.3, look=(-.6, .6), eye_scale=.9),
    'asleep':        dict(eye_mode='shut', brows='flat', mouth='o', mouth_scale=1.4, fx=('zzz', 'drool'), fx_scale=1.4),
    'confused':      dict(brows='raised', brow_amp=2.0, mouth='wavy', mouth_scale=1.5, eyes=(.4, .16), look=(-.7, -.6), fx=('question',), fx_scale=1.3),
    'scared':        dict(eye_scale=1.6, pupil=.3, eyes=(.36, .3), brows='worried', brow_amp=2.0, mouth='teeth', mouth_scale=1.7, fx=('sweat', 'gloom'), fx_scale=1.4, tint=.35, tint_col=(150, 170, 230)),
    'too hot!':      dict(eye_scale=1.8, pupil=.22, eyes=(.36, .28), brows='high', brow_amp=1.9, mouth='tongue', mouth_scale=1.9, tint=.75, fx=('steam', 'sweat'), fx_scale=1.5),
    'sipping':       dict(eye_mode='happy', brows='happy', brow_amp=1.4, mouth='kiss', mouth_scale=1.6),
    'content':       dict(eye_mode='happy', brows='happy', brow_amp=1.3, mouth='smile', mouth_scale=1.5, extras=T + ('blush',)),
    'embarrassed':   dict(brows='worried', brow_amp=1.8, mouth='wavy', mouth_scale=1.4, look=(-.9, .5), extras=T + ('blush',), fx=('sweat',), fx_scale=1.5, tint=.45, tint_col=(240, 120, 140)),
    'excited':       dict(eye_mode='star', eye_scale=1.5, eyes=(.34, .3), brows='high', brow_amp=1.7, mouth='laugh', mouth_scale=1.8, fx=('sparkle',), fx_scale=1.4),
    'cheeks puffed': dict(eye_mode='shut', brows='worried', brow_amp=1.6, mouth='puff', mouth_scale=1.5, tint=.5),
    'depressed':     dict(eye_mode='dots', brows='worried', brow_amp=1.8, mouth='frown', mouth_scale=1.3, fx=('gloom',), fx_scale=1.3, tint=.3, tint_col=(130, 130, 190)),
    'yelling':       dict(eye_mode='squint', brows='angry', brow_amp=2.0, mouth='scream', mouth_scale=2.0, tint=.5, fx=('vein', 'exclaim'), fx_scale=1.5),
    'proud':         dict(eye_mode='happy', brows='raised', brow_amp=1.8, mouth='smirk', mouth_scale=1.6, fx=('sparkle',), fx_scale=1.3),
    'sick':          dict(eye_mode='dots', brows='worried', brow_amp=1.8, mouth='wavy', mouth_scale=1.5, tint=.65, tint_col=(130, 200, 100), fx=('sweat',), fx_scale=1.4),
    'thinking':      dict(brows='raised', brow_amp=1.9, mouth='smirk', mouth_scale=1.2, look=(.6, -.9), eyes=(.36, .22)),
}


def spec(name, **over):
    s = dict(CAST['Toma (protagonist)']); s.update(N); s.update(EXPR[name]); s.update(over)
    return s


if __name__ == "__main__":
    COLS, ROWS, CW, CH = 6, 5, 360, 420
    sheet = Image.new("RGBA", (COLS * CW, ROWS * CH), (250, 228, 198, 255))
    d = ImageDraw.Draw(sheet)
    for i, name in enumerate(EXPR):
        c = Char((900, 1500), cx=450, gy=1420, s=.6)
        person(c, spec(name, no_legs=True), random.Random(3))
        bust = c.img.crop((150, 500, 750, 1010))            # same window for every face -> same scale
        k = min((CW - 12) / bust.width, (CH - 64) / bust.height)
        bust = bust.resize((int(bust.width * k), int(bust.height * k)), Image.LANCZOS)
        cx, cy = (i % COLS) * CW, (i // COLS) * CH
        d.rounded_rectangle([cx + 6, cy + 6, cx + CW - 6, cy + CH - 6], 18, fill=(255, 240, 220, 255), outline=(220, 190, 160, 255), width=3)
        sheet.alpha_composite(bust, (cx + (CW - bust.width) // 2, cy + CH - 58 - bust.height))
        d.text((cx + 18, cy + CH - 52), f"{i + 1}. {name}", fill=(60, 30, 40, 255), font=FONT.font_variant(size=30))
    assert len(EXPR) == 30
    sheet.convert("RGB").save(sys.argv[1] if len(sys.argv) > 1 else "expressions.png")
