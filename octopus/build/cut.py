"""Cut VO gaps: every pause -> 0.20 s, except the breath before the grab (kept 0.42 s). Writes vo.wav + vo_map.json."""
import numpy as np, soundfile as sf, json
x, sr = sf.read('audio/vo_raw.wav'); w = int(.01 * sr)
db = 20 * np.log10(np.sqrt(np.convolve(x**2, np.ones(w)/w, 'same'))[::w] + 1e-9); sp = db > db.max() - 38
reg, i = [], 0
while i < len(sp):
    if sp[i]:
        j = i
        while j < len(sp) and sp[j]: j += 1
        reg.append([i/100, j/100]); i = j
    else: i += 1
m = [reg[0]]
for a, b in reg[1:]:
    if a - m[-1][1] < .12: m[-1][1] = b
    else: m.append([a, b])
m = [r for r in m if r[1] - r[0] > .04]
PAD, KEEP = .045, {11: .42}          # gap after region 11 ("...gets grabbed") = the breath
out, vmap, t = [], [], 0.0
for k, (a, b) in enumerate(m):
    a0 = max(0, a - PAD); b0 = min(len(x)/sr, b + PAD)
    seg = x[int(a0*sr):int(b0*sr)].copy()
    fi, fo = int(.03*sr), int(.045*sr); seg[:fi] *= np.linspace(0, 1, fi); seg[-fo:] *= np.linspace(1, 0, fo)
    vmap.append(dict(src=[a0, b0], dst=t)); out.append(seg); t += len(seg)/sr
    if k + 1 < len(m):
        g = min(m[k+1][0] - b, KEEP.get(k, .20)) - 2*PAD
        if g > 0: out.append(np.zeros(int(g*sr))); t += g
y = np.concatenate(out); sf.write('audio/vo.wav', y, sr)
json.dump(vmap, open('audio/vo_map.json', 'w')); print('dur', round(len(y)/sr, 3))
