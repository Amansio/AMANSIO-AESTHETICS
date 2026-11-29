"""Lineup sheet of the Scribble Folk cast (quick visual check)."""
import sys
from PIL import Image, ImageDraw
from scribble_lib import Char, rim
from cast import CAST, person

W, H = 2160, 1080
img = Image.new("RGBA", (W, H), (250, 226, 196, 255))
d = ImageDraw.Draw(img)
for y in range(0, H, 60):  # height chart lines
    d.line([(0, y), (W, y)], fill=(236, 206, 172, 255), width=2)
d.rectangle([0, 960, W, H], fill=(226, 180, 150, 255))
for i, (name, spec) in enumerate(CAST.items()):
    c = Char((W, H), cx=190 + i * 356, gy=960, s=.55)
    person(c, spec)
    img = Image.alpha_composite(img, rim(c.img, 6, -6))
    ImageDraw.Draw(img).text((190 + i * 356 - 60, 1000), name, fill=(60, 30, 40, 255), font_size=34)
img.convert("RGB").save(sys.argv[1] if len(sys.argv) > 1 else "cast_sheet.png")
