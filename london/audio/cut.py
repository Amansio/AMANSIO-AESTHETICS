"""VO clock: detect speech regions (-40 dB, gaps > .25 s), shrink gaps to .13 s, keep a breath before 'But this isn't', 10 ms crossfades. -> vo.wav + vo_map.json"""
import numpy as np, soundfile as sf, subprocess, json, io
SR = 44100
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "vo_raw.mp3", "-ac", "1", "-ar", str(SR), "-f", "wav", "-"], capture_output=True).stdout
x, _ = sf.read(io.BytesIO(raw))
hop = int(.01 * SR)
rms = np.sqrt(np.convolve(x ** 2, np.ones(hop * 2) / (hop * 2), 'same'))[::hop]
db = 20 * np.log10(rms + 1e-9); thr = db.max() - 40
on = db > thr
# speech regions (frames of 10 ms)
regs = []; i = 0; n = len(on)
while i < n:
    if on[i]:
        j = i
        while j < n and on[j]: j += 1
        regs.append([i, j]); i = j
    else: i += 1
merged = [regs[0]]
for a, b in regs[1:]:
    if (a - merged[-1][1]) * .01 < .25: merged[-1][1] = b
    else: merged.append([a, b])
gaps = [((merged[k][1]) * .01, merged[k + 1][0] * .01) for k in range(len(merged) - 1)]
print("regions", len(merged), "gaps", [(round(a, 2), round(b - a, 2)) for a, b in gaps])
json.dump({"regions": [[a * .01, b * .01] for a, b in merged]}, open("regions.json", "w"))

# shrink gaps: .13 s, breath before "But this isn't" kept at .45 s; 10 ms equal-power crossfades at every join
W = json.load(open("words_raw.json"))
t_but = next(w["t0"] for w in W if w["w"] == "But")
R = [[a * .01, b * .01] for a, b in merged]
XF = int(.010 * SR); PAD = .04
segs = []   # (src_a, src_b) kept pieces
for k, (a, b) in enumerate(R):
    a0 = max(0, a - PAD) if k else 0.0
    b0 = b + PAD
    if k + 1 < len(R):
        gap_next = R[k + 1][0] - b
        keep = .45 if abs(R[k + 1][0] - t_but) < .3 else .13
        b0 = b + min(gap_next, keep) - PAD if gap_next > keep else R[k + 1][0] - PAD
    else: b0 = len(x) / SR
    segs.append((a0, b0))
out = np.zeros(0); mp = []
for a, b in segs:
    piece = x[int(a * SR):int(b * SR)].copy()
    t_out = len(out) / SR - (XF / SR if len(out) else 0)
    mp.append((a, b, t_out))
    if len(out):
        w = np.linspace(0, 1, XF)
        out[-XF:] = out[-XF:] * np.sqrt(1 - w) + piece[:XF] * np.sqrt(w)
        out = np.concatenate([out, piece[XF:]])
    else: out = piece
sf.write("vo.wav", out, SR)
def remap(t):
    for a, b, o in mp:
        if t <= b: return o + max(0, t - a)
    return mp[-1][2] + t - mp[-1][0]
words = [{"w": w["w"], "t0": round(remap(w["t0"]), 3), "t1": round(remap(w["t1"]), 3)} for w in W]
json.dump(words, open("words.json", "w"), indent=0)
json.dump({"map": mp, "dur": len(out) / SR}, open("vo_map.json", "w"))
print("new duration", round(len(out) / SR, 3), "s (raw", round(len(x) / SR, 3), ")")
