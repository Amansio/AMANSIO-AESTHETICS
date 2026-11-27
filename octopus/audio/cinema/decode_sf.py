import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__))          # <project>/audio
BUILD = _os.path.join(HERE, '..', 'build')                     # <project>/build (build.py, scene.json)
SF = _os.path.join(HERE, '..', 'sf')                           # <project>/sf (FluidR3 *.js from fetch_soundfont.sh)
import re, base64, subprocess, numpy as np, sys, os
from concurrent.futures import ThreadPoolExecutor
SR = 44100
names = sys.argv[1:]
NOTE = {'C':0,'Db':1,'D':2,'Eb':3,'E':4,'F':5,'Gb':6,'G':7,'Ab':8,'A':9,'Bb':10,'B':11}
def midi(n):
    m = re.match(r'([A-G]b?)(-?\d)', n); return NOTE[m.group(1)] + (int(m.group(2)) + 1) * 12
def dec(b):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-f', 'f32le', '-ac', '1', '-ar', str(SR), 'pipe:1'], input=b, capture_output=True)
    return np.frombuffer(p.stdout, dtype=np.float32)
for nm in names:
    out = _os.path.join(HERE, 'bank', f'{nm}.npz')
    _os.makedirs(_os.path.dirname(out), exist_ok=True)
    if os.path.exists(out): continue
    js = open(_os.path.join(SF, f'{nm}.js')).read()
    items = [(midi(k), base64.b64decode(v)) for k, v in re.findall(r'"([A-G]b?-?\d)":\s*"data:audio/mp3;base64,([^"]+)"', js)]
    items = [(m, b) for m, b in items if 21 <= m <= 100]
    with ThreadPoolExecutor(4) as ex: arrs = list(ex.map(lambda mb: dec(mb[1]), items))
    np.savez_compressed(out, **{str(m): a for (m, _), a in zip(items, arrs)})
    print(nm, len(items), 'dur', round(len(arrs[len(arrs)//2]) / SR, 2))
