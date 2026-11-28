import sys, os
from film import *
from film import ROOT, DUR, BEATS, frame, layer_files
if True:   # proof: python3 proof.py 0.5 3.95 9 ...
    import sys
    from rend import R
    from PIL import Image
    out = f"{ROOT}/proof"; os.makedirs(out, exist_ok=True)
    ts = [float(x) for x in sys.argv[1:]]
    r = R(1080, 1920, layer_files())
    for tt in ts: r.shot(frame(tt), f"{out}/f_{tt:05.2f}.jpg", q=88)
    r.close()
    ims = [Image.open(f"{out}/f_{tt:05.2f}.jpg").resize((270, 480)) for tt in ts]
    o = Image.new("RGB", (270 * min(6, len(ims)), 480 * ((len(ims) + 5) // 6)))
    for k, im in enumerate(ims): o.paste(im, ((k % 6) * 270, (k // 6) * 480))
    o.save(f"{out}/contact.jpg", quality=85); print("contact ok", DUR, "beats", len(BEATS))


