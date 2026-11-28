"""Score + SFX + street ambience on the VO clock (same events as the picture), ducked under the VO -> out/premix.wav"""
import sys, os, math
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, f"{HERE}/../build")
import film as F
T = F.T; SR = 44100; DUR = F.DUR; N = int((DUR + .5) * SR)
rng = np.random.default_rng(7)
def lp(x, f, o=2): return sosfilt(butter(o, min(f, 21000), 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
def put(buf, x, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= buf.shape[1] or len(x) == 0: return
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), buf.shape[1] - i); l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    buf[0, i:i + n] += x[:n] * g * l * 1.414; buf[1, i:i + n] += x[:n] * g * r * 1.414
def wav(p):
    x, sr = sf.read(p, dtype="float64")
    if x.ndim > 1: x = x.mean(1)
    if sr != SR: x = np.interp(np.arange(int(len(x) * SR / sr)) / SR, np.arange(len(x)) / sr, x)
    return x / (np.max(np.abs(x)) + 1e-9)
def S(n): return wav(f"{HERE}/sfx/{n}.wav")
def env(n, a, r):
    e = np.ones(n); A = max(1, int(a * SR)); R = max(1, int(r * SR)); e[:A] = np.linspace(0, 1, A); e[-R:] *= np.linspace(1, 0, R); return e
def tone(f, d, kind="sine", a=.01, r=.3, det=0.):
    n = int(d * SR); t = np.arange(n) / SR
    if kind == "saw": x = sum(((t * f * (1 + det * k)) % 1 * 2 - 1) for k in (-1, 0, 1)) / 3
    else: x = np.sin(2 * np.pi * f * t)
    return x * env(n, a, r)
def pluck(f, d=1.2, damp=.996):
    n = int(d * SR); p = int(SR / f); buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n): out[i] = buf[i % p]; buf[i % p] = damp * .5 * (buf[i % p] + buf[(i + 1) % p])
    return out * env(n, .002, .2)
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
mus = np.zeros((2, N)); sfx = np.zeros((2, N)); amb = np.zeros((2, N)); hits = np.zeros((2, N))   # hits: never ducked
tb = np.arange(N) / SR

# ---------- music: warm/curious -> tense -> cold -> silence
# deep drone all the way (D1 + A1), slowly darkening
dr = lp(tone(mtof(26), DUR, "saw", .8, 1.5, .004) * .6 + tone(mtof(33), DUR, "saw", 1.5, 1.5, .003) * .35, 260) + tone(mtof(38), DUR, "sine", 2, 2) * .25
put(mus, dr, 0, .5)
# playful plucks/arpeggio only while walking, then slowed + detuned (he weakens)
arp = [62, 66, 69, 74, 69, 66]
t = 0.0; k = 0
while t < T["stab"] - .1:
    put(mus, pluck(mtof(arp[k % 6] + 12)), t, .22, .3 * math.sin(k)); t += .2; k += 1
for j, m in enumerate([74, 69, 66, 62, 57]):          # the arp slows and sinks after the stab
    x = pluck(mtof(m) * (1 - .015 * j), 2.0, .998); put(mus, lp(x, 2500 - 300 * j), T["first"] + j * .9, .18 - .025 * j)
# ambient synth pad (spacey) in the confusion section + brain section
def pad(ms, t0, t1, g, cut=1200):
    d = t1 - t0; x = sum(tone(mtof(m), d, "saw", 1.5, 1.5, .006) for m in ms) / len(ms)
    put(mus, lp(x, cut), t0, g)
pad([50, 57, 62], T["blood"], T["thirsty"], .16, 900)
pad([50, 53, 57, 62], T["thirsty"], T["but"], .18, 700)
pad([45, 52, 57], T["but"], T["without"] + .5, .22, 1500)
# soft orchestral-ish strings, slow legato descending (emotional) over the ending
for (t0, ms) in [(T["but"], [62, 69]), (T["brain"], [60, 67]), (T["without"], [58, 65]), (T["organs"], [57, 64]), (T["eventually"] if "eventually" in T else T["fail"] + .5, [55, 62])]:
    x = sum(tone(mtof(m), 3.2, "saw", .9, 1.4, .005) for m in ms) / 2
    put(mus, lp(x, 1800), t0, .14)
mus = lp(mus, 9000)
# heartbeat drum: real lub-dub on every BEAT (same list as the HUD)
def lubdub():
    n = int(.42 * SR); t_ = np.arange(n) / SR
    a = np.sin(2 * np.pi * (58 - 18 * t_) * t_) * np.exp(-t_ / .045)
    b = np.zeros(n); o = int(.16 * SR); t2 = t_[:n - o]; b[o:] = np.sin(2 * np.pi * (52 - 14 * t2) * t2) * np.exp(-t2 / .04) * .7
    return lp(a + b, 180)
for bt in F.BEATS:
    if bt < T["heart"] - .3: g = .25
    elif bt < T["but"]: g = .55
    else: g = .45
    if F.T_NET0 - .3 < bt < F.T_EYE_OUT: g *= .6
    put(sfx, lubdub(), bt - .01, g)
# ---------- SFX (earshot bank) on picture events
step = S("step_concrete")
x = 120.; t = 0.0
while t < T["stab"] - .3:                                 # hero steps (each heel strike)
    put(sfx, lp(step, 5000), t, .22, -.1); t += .82
for k in range(9):                                        # attacker running in
    put(sfx, lp(step, 4000), T["stab"] - 1.6 + k * .2, .16 + .02 * k, -.4)
put(sfx, S("whoosh_heavy"), T["out"] - .05, .35, -.5)     # whip-pan to the attacker
put(sfx, S("whoosh_airy"), T["someone"] - .38, .3, .4)    # whip back
put(sfx, S("cymbal_reverse"), T["stab"] - 1.5, .18)
put(hits, S("punch_body"), T["stab"] - .06, .7)              # the stab: body impact + sub boom + a short low thud (no blade sound)
put(hits, lp(S("boom_heavy"), 400), T["stab"] - .04, .7)
n_ = int(.25 * SR); put(hits, lp(rng.standard_normal(n_), 300) * np.exp(-np.arange(n_) / (.04 * SR)) * 2.5, T["stab"] - .05, .5)
put(sfx, S("gasp_breath"), T["stab"] + .12, .35, .1)
# fast breathing (filtered noise breaths) from 'breathing' to 'cold'
t = T["breathing"]; rate = .62
while t < T["cold"] + .5:
    n = int(.28 * SR); br = bp(rng.standard_normal(n), 400, 2400) * np.sin(np.linspace(0, np.pi, n)) ** 2
    put(sfx, br, t, .06); t += rate; rate = max(.38, rate * .97)
# tinnitus: thin high tone, from 'blur' to the brain, fading
n = int((F.T_NET0 - T["blur"]) * SR); tt = np.arange(n) / SR
put(sfx, np.sin(2 * np.pi * 3900 * tt) * np.minimum(1, tt / 1.5) * np.minimum(1, (n / SR - tt) / 1.0) * .02, T["blur"], 1.0)
kneel_t = F.SIM_EV.get("kneel", F.T_KNEEL); land_t = F.SIM_EV.get("land", F.T_LAND)
fall = S("person_fall")
put(sfx, lp(fall[:int(.5 * SR)], 1500), kneel_t - .02, .4)  # knees hit the pavement
put(hits, lp(fall, 3000), land_t - .05, .75)                  # body hits the ground
put(hits, lp(S("boom_heavy"), 250), land_t, .45)
put(hits, lubdub() * 1.6, F.BEATS[-1] - .01, .9)               # the last heartbeat
n_ = int((F.T_CUT - F.BEATS[-1] - .45) * SR)
if n_ > 0: put(hits, np.sin(2 * np.pi * 1000 * np.arange(n_) / SR) * np.minimum(1, np.arange(n_) / (.05 * SR)) * .05, F.BEATS[-1] + .45, 1.0)   # flatline, quiet
put(hits, S("whoosh_heavy"), F.T_CUT + .05, .4)                # loop whip-pan
# distant siren from 'organs': approaches but never arrives (low-passed, quiet, rising a little)
si = lp(S("siren_pass"), 1400); put(sfx, si * np.linspace(.3, 1, len(si)), T["organs"] - .3, .09, .2)
# ---------- street ambience: rain + distant traffic, progressively low-passed (hearing goes)
rain = hp(rng.standard_normal(N), 1500) * .05 + lp(rng.standard_normal(N), 800) * .03
car = lp(S("pass_car"), 3000)
for k, t0 in enumerate([0.5, 6.0, 12.5]): put(amb, car, t0, .12 - .03 * k, .6 - .5 * k)
amb[0] += rain; amb[1] += np.roll(rain, 1500)
cut = np.interp(tb, [0, T["stab"], T["pounding"], T["blur"], T["thirsty"], F.T_NET0, DUR], [12000, 12000, 3000, 1500, 700, 300, 250])
segs = np.zeros_like(amb); hop = SR // 10                    # time-varying low-pass in 100 ms blocks
for i in range(0, N, hop):
    f = cut[min(i, N - 1)]; blk = slice(max(0, i - 2048), min(N, i + hop))
    y = lp(amb[:, blk], f); segs[:, i:i + hop] = y[:, (i - blk.start):(i - blk.start) + hop][:, :segs[:, i:i + hop].shape[1]]
amb0 = amb.copy()
amb = segs * np.interp(tb, [0, T["thirsty"], F.T_NET0, F.T_NET1, DUR], [1, .8, .25, .25, .35])
# ---------- mix: VO on top, music ducked, total silence after the hard cut except the last word
vo = wav(f"{HERE}/vo.wav") * .9; vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
e = np.sqrt(np.convolve(vo ** 2, np.ones(SR // 20) / (SR // 20), 'same')); e = np.convolve(e, np.ones(SR // 8) / (SR // 8), 'same')
duck = 1 - .55 * np.clip(e / (np.percentile(e[e > 1e-4], 70) + 1e-9), 0, 1)
# speech first: music -10 dB, the whole bed ducked 9 dB under the voice (impacts live in the VO gaps)
duck2 = 1 - .65 * np.clip(e / (np.percentile(e[e > 1e-4], 70) + 1e-9), 0, 1)
bed = (mus * duck * .32 + sfx * .5 + amb * .5) * duck2
c0 = int(F.T_CUT * SR); bed[:, c0:] = 0                      # after the last word: only the street comes back (loop seam = start ambience)
n_ = N - c0; rain_back = amb0[:, :n_] * .5 * np.linspace(0, 1, n_) ** 1.5; bed[:, c0:] += rain_back
mix = np.vstack([vo, vo]) + bed + hits
for nm, st in (("stem_vo", np.vstack([vo, vo])), ("stem_music", mus * duck * .32 * duck2), ("stem_sfx", sfx * .5 * duck2), ("stem_amb", amb * .5 * duck2), ("stem_bed", bed)):
    sf.write(f"{HERE}/../out/{nm}.wav", st[:, :int(DUR * SR)].T, SR)
mix = mix[:, :int(DUR * SR)]; mix = mix / np.max(np.abs(mix)) * .7
os.makedirs(f"{HERE}/../out", exist_ok=True); sf.write(f"{HERE}/../out/premix.wav", mix.T, SR)
s_ = (sfx + mus)[:, :c0].mean(0); w = SR // 10; r = np.sqrt(np.convolve(s_ ** 2, np.ones(w) / w, 'same'))
print("premix ok; loudest non-VO at", round(np.argmax(r) / SR, 2), "land", round(land_t, 2), "kneel", round(kneel_t, 2))
