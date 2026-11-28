"""render worker k of n: python3 render.py k n fps scale outdir  (frames after the hard cut are one shared black frame: skipped)"""
import sys, os, shutil
import film
from rend import R
from PIL import Image, ImageStat
k, n, fps, sc, out = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
os.makedirs(out, exist_ok=True)
N = int(round(film.DUR * fps)); r = R(1080, 1920, film.layer_files(), scale=sc); black = None
TMAX = float(sys.argv[6]) if len(sys.argv) > 6 else 1e9
for i in range(k, N, n):
    if i / fps > TMAX: break
    t = i / fps; p = f"{out}/{i:05d}.jpg"
    if False:
        if black is None: Image.new("RGB", (int(1080 * sc), int(1920 * sc))).save(f"{out}/black_{k}.jpg", quality=95); black = f"{out}/black_{k}.jpg"
        shutil.copy(black, p); continue
    for attempt in range(3):
        r.shot(film.frame(t), p, q=93)
        if ImageStat.Stat(Image.open(p).convert("L")).stddev[0] > 3: break
    if i % (n * 60) == k: print(k, i, "/", N, flush=True)
r.close()
