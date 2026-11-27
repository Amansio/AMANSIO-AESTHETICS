"""Snap ASR word onsets to the measured VO energy onset for words that follow a pause (Whisper starts run late)."""
import json, numpy as np, soundfile as sf
x, sr = sf.read('audio/vo.wav'); w = int(.01 * sr)
db = 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'same'))[::w] + 1e-9)
W = json.load(open('audio/words.json'))
for i, wd in enumerate(W):
    prev = W[i - 1]['t1'] if i else -1
    if wd['t0'] - prev < .1: continue
    a = max(int((wd['t0'] - .15) * 100), int(prev * 100) + 1, 0); b = int((wd['t0'] + .06) * 100)
    on = next((k for k in range(a, b) if db[k] > -38), None)
    if on is not None and abs(on / 100 - wd['t0']) > .015: print(wd['w'], wd['t0'], '->', on / 100); wd['t0'] = on / 100
json.dump(W, open('audio/words.json', 'w'), indent=0)
