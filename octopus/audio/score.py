"""Score + SFX + ambience on the ASR clock (timeline.json), ducked under the VO -> out/premix.wav.
Score: FluidR3 GM sampler (MIT samples), D minor, ~90 BPM feel. SFX: earshot bank takes, placed by measured peak."""
import os, json, math, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
os.chdir(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open('timeline.json')); T, CUT, DUR = J['T'], J['CUT'], J['DUR']
SR = 44100; N = int((DUR + .5) * SR)
rng = np.random.default_rng(7)
def lp(x, f, o=2): return sosfilt(butter(o, min(f, 21000), 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
def put(buf, x, t, g=1., pan=0.):
    i = int(round(t * SR))
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), buf.shape[1] - i)
    if n <= 0: return
    l, r = math.cos((pan + 1) * math.pi / 4) * 1.414, math.sin((pan + 1) * math.pi / 4) * 1.414
    buf[0, i:i + n] += x[:n] * g * l; buf[1, i:i + n] += x[:n] * g * r
def wav(p):
    x, sr = sf.read(p, dtype='float64'); x = x.mean(1) if x.ndim > 1 else x
    return np.interp(np.arange(int(len(x) * SR / sr)) / SR, np.arange(len(x)) / sr, x) if sr != SR else x
def peak_t(x):     # measured peak time (5 ms RMS envelope), used to place cues by peak, not by file start
    w = int(.005 * SR); e = np.sqrt(np.convolve(x * x, np.ones(w) / w, 'same')); return np.argmax(e) / SR
SFX = {}
def S(name):
    if name not in SFX: SFX[name] = wav(f'sfx/{name}.wav')
    return SFX[name]
def cue(buf, name, t, g, pan=0., f=None, align='peak'):
    x = S(name); x = lp(x, f) if f else x
    put(buf, x, t - (peak_t(x) if align == 'peak' else 0), g, pan)
BANK = {}
SUST = {'string_ensemble_1', 'cello', 'contrabass', 'tremolo_strings', 'choir_aahs', 'pad_2_warm', 'voice_oohs'}
def note(inst, m, dur, att=.3, rel=1.):
    if inst not in BANK: BANK[inst] = {int(k): v.astype(np.float64) for k, v in np.load(f'cinema/bank/{inst}.npz').items()}
    bk = BANK[inst]; m = min(max(m, min(bk)), max(bk)); s = bk[m]
    if inst in SUST:
        need = int((dur + rel) * SR); out = s[:int(2.7 * SR)].copy(); loop = s[int(.45 * SR):int(2.7 * SR)]; xf = int(.5 * SR)
        while len(out) < need: w = np.linspace(0, 1, xf); out = np.concatenate([out[:-xf], out[-xf:] * np.sqrt(1 - w) + loop[:xf] * np.sqrt(w), loop[xf:]])
        out = out[:need].copy(); A = max(1, int(att * SR)); out[:A] *= np.linspace(0, 1, A)
    else:
        out = s[:int((dur + rel) * SR)].copy()
    R = min(len(out) - 1, int(rel * SR)); out[-R:] *= np.linspace(1, 0, R) ** 2
    return out
mus = np.zeros((2, N)); sfx = np.zeros((2, N)); amb = np.zeros((2, N))
def Nn(t, inst, m, dur, v=.5, pan=0., att=None, rel=None):
    put(mus, note(inst, m, dur, att if att is not None else (.35 if inst in SUST else .003), rel if rel is not None else (1. if inst in SUST else .5)), t, v, pan)
D2, F2, A2, D3, E3, F3, G3, A3, Bb3, C4, D4, E4, F4, A4, D5 = 38, 41, 45, 50, 52, 53, 55, 57, 58, 60, 62, 64, 65, 69, 74
BEAT = 60 / 90

# 1 hook: minimal. low D pedal, celesta ping on "female", hit + low brass stab on "strangle"
Nn(0, 'contrabass', D2, CUT['B'], .32, att=.02)
Nn(0, 'pad_2_warm', D3, CUT['B'], .08, att=.4)
Nn(T['female'], 'celesta', A4, .8, .16, .3)
for k, m in enumerate([D3, F3, A3]): Nn(T['mate'] - .45 + k * BEAT / 2, 'pizzicato_strings', m, .3, .22, -.2)
Nn(T['strangle'], 'timpani', D2, 1.6, .7); Nn(T['strangle'], 'brass_section', D3 - 12, .9, .38, att=.01); Nn(T['strangle'], 'string_ensemble_1', D3, 1.5, .25, att=.01)
t = CUT['A2']; k = 0                      # chase ostinato: low 16ths, D / Eb rub
while t < CUT['B'] - .05: Nn(t, 'cello', [D2 + 12, D2 + 13][k % 2], .1, .2, att=.003, rel=.06); t += BEAT / 4; k += 1
# 2 sneaking: pizzicato walk on the beat (he creeps, freezes, backs off)
walk = [D3, F3, A3, G3, F3, E3, D3, A2]
t = CUT['B']; k = 0
while t < CUT['C'] + 1.2:
    if not (T['close'] - .25 < t < T['close'] + .2): Nn(t, 'pizzicato_strings', walk[k % 8], .25, .26, .25 * (-1) ** k)
    t += BEAT / 2; k += 1
# 3 crack + long arm: tension drone (tremolo + low cello), celesta sparkle on the word
Nn(CUT['C'] + .3, 'tremolo_strings', D3, CUT['E'] - CUT['C'] - .3, .12, -.3, att=1.2)
Nn(CUT['C'] + .8, 'tremolo_strings', E3 + 1, CUT['E'] - CUT['C'] - .8, .08, .3, att=1.6)          # Eb: minor-2nd rub
Nn(CUT['C'] + .3, 'cello', D2 + 12, CUT['E'] - CUT['C'] - .3, .2, att=1.)
for k, m in enumerate([A4, D5, F4 + 12]): Nn(T['hecto'] + k * .12, 'celesta', m, .6, .18, .2)
Nn(T['safe'], 'orchestral_harp', D4, 1.2, .2)
# 4 pizza gag: light comic (pizzicato bounce + glockenspiel), cut to silence for the throw, button on "yard"
bounce = [D4, A3, F3, A3, E4, A3, F3, A3]
t = CUT['E']; k = 0
while t < T['throws'] - .3:
    Nn(t, 'pizzicato_strings', bounce[k % 8], .22, .24, .2 * (-1) ** k)
    if k % 4 == 0: Nn(t, 'contrabass', D2 if k % 8 == 0 else A2, .3, .25, att=.005, rel=.2)
    t += BEAT / 2; k += 1
Nn(T['throws'], 'glockenspiel', A4, .3, .12); Nn(T['throws'] + .3, 'glockenspiel', D5, .3, .12); Nn(T['throws'] + .6, 'glockenspiel', F4 + 12, .4, .12)
Nn(T['yard'], 'pizzicato_strings', D3, .3, .3); Nn(T['yard'], 'timpani', D2, .5, .3)
# 5 acceleration: string stabs on each cut, 8ths -> 16ths -> 32nds toward the grab
for c in ('F1', 'F2', 'F3', 'F4'): Nn(CUT[c], 'string_ensemble_1', D3, .25, .3, att=.005, rel=.2); Nn(CUT[c], 'timpani', D2, .4, .4)
t = CUT['F1']; step = BEAT / 2
while t < T['grabbedE'] + .25:
    Nn(t, 'cello', D2 + 12, .12, .18, att=.003, rel=.08); t += step; step = max(.085, step * .9)
Nn(CUT['F4'], 'tremolo_strings', D4, T['eight'] - CUT['F4'], .12, att=.3)
# 6 GRAB: one big low hit (timpani + contrabass + brass), then pulsing dread under the wrap
Nn(T['eight'], 'timpani', D2, 2.5, 1.0); Nn(T['eight'], 'contrabass', D2 - 2, 2.6, .55, att=.005)
Nn(T['eight'], 'brass_section', D3 - 12, 1.3, .5, att=.005); Nn(T['eight'], 'string_ensemble_1', D3, 2.6, .3, att=.01)
for k in range(5): Nn(T['eight'] + .9 + k * BEAT * .75, 'timpani', D2, .4, .3)
Nn(T['and4'], 'choir_aahs', D3, CUT['H'] - T['and4'], .14, att=.3)
# 7 survivor: thin, sad, descending celesta + harp (aging)
for k, m in enumerate([A4, F4, E4, D4, A3]): Nn(CUT['H'] + .1 + k * .55, 'celesta', m, .5, .16, -.2 + .1 * k)
Nn(CUT['H'], 'pad_2_warm', D3, CUT['I'] - CUT['H'], .07, att=.6)
Nn(T['gone'], 'orchestral_harp', D5, 1.2, .15); Nn(T['gone'] + .1, 'voice_oohs', A4, 1.2, .07, att=.3)
# 8 punchline: light comic outro, one sting per comic panel, button cadence before the loop seam
for k, c in enumerate([T['thats'], T['whole'] - .05, T['love']]): Nn(c, 'glockenspiel', [D5, F4 + 12, A4 + 12][k], .4, .13); Nn(c, 'pizzicato_strings', [D3, F3, A3][k], .3, .28)
t = CUT['J']; k = 0
for m in [D4, A3, F3, A3, D4]:
    Nn(t, 'pizzicato_strings', m, .25, .25); t += BEAT / 2
Nn(T['hard'], 'pizzicato_strings', D3, .25, .32); Nn(T['hard'], 'contrabass', D2, .3, .3, att=.005, rel=.15); Nn(T['hard'] + .17, 'pizzicato_strings', A2, .2, .28)
# real silence before the grab: music cut to zero 0.3 s before "eight"
i0, i1 = int((T['eight'] - .32) * SR), int((T['eight'] - .004) * SR)
mus[:, i0 - 2200:i0] *= np.linspace(1, 0, 2200); mus[:, i0:i1] = 0
mus = lp(mus, 11000)

# ---------------- SFX on the same clock
cue(sfx, 'cut_hit_punch', T['strangle'], .5); cue(sfx, 'whoosh_fast_tight', T['strangle'], .25)
# the chase (continuous travelling shot): she bolts, he scrambles, her arm lunges right before the cut
cue(sfx, 'whoosh_fast_heavy', CUT['A2'] + .08, .45, .3, f=2500); cue(sfx, 'whoosh_fast_whip', CUT['B'] - .18, .32, -.3)
for k in range(8): cue(sfx, 'drip_bubble', CUT['A2'] + .1 + k * .17, .16, .4 - .1 * k)
for k in range(9): cue(sfx, 'fit_hit_bamboo_tok', CUT['A2'] + .05 + k * .16, .12, -.2, f=1500, align='onset')   # his scrambling taps
for tt in (CUT['C'] + .4, T['crack'] + .1): cue(sfx, 'whoosh_fast_sleeve', tt, .22, -.3, f=3000)
cue(sfx, 'whoosh_fast_sleeve', T['stretches'] + .4, .3, .2, f=2500)                  # arm slides out
for k in range(6): cue(sfx, 'drip_bubble', T['crack'] + .05 + k * .13, .2, -.2)
cue(sfx, 'ui_pop_wide', T['hecto'], .3); cue(sfx, 'ui_pop_soft', T['sperm'], .25); cue(sfx, 'drip_plink', T['delivers'] + .3, .2)
cue(sfx, 'ui_pop_soft', T['safe'], .25)
# pizza gag: crab yips (pitched chirps), throw whip, box thud
def yip():
    n = int(.11 * SR); tt = np.arange(n) / SR; f = 1400 - 4000 * tt + 300 * np.sin(tt * 90)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) + .3 * bp(rng.standard_normal(n), 1500, 4000)) * np.sin(np.pi * tt / .11) ** .7
for b in [T['aggressive'], T['chihuahua'], T['chihuahua'] + .3, T['chihuahua'] + .55, T['so2'] - .1]: put(sfx, yip(), b + .02, .22, .3); cue(sfx, 'pro_pop_chirp', b + .06, .12, .3)
cue(sfx, 'whoosh_fast_whip', T['throws'] + .15, .3, -.2)
cue(sfx, 'impact_punch', T['yard'] + .02, .35, .2, f=700, align='onset'); cue(sfx, 'fit_hit_bamboo_tok', T['yard'] + .02, .45, .2, align='onset')
cue(sfx, 'ui_pop_wide', T['yard'] + .07, .25)
# cuts in the acceleration
for c in ('F2', 'F3'): cue(sfx, 'cut_hit_sub', CUT[c], .3)
cue(sfx, 'reverse_swell_dark', T['eight'] - .33, .22)          # its peak lands just before the silence
# GRAB: loudest non-voice moment
cue(sfx, 'impact_deep', T['eight'], .9, f=1800); cue(sfx, 'sub_drop_punch', T['eight'], .7, align='onset'); cue(sfx, 'whoosh_fast_heavy', T['eight'] - .05, .4, -.3)
for k in range(10): cue(sfx, 'drip_bloop', T['eight'] + .1 + k * .09, .15, .3 * math.sin(k))
for i in range(8): cue(sfx, 'pro_pop_thup' if i % 2 else 'fit_pop_lip_pop', CUT['G1'] + .65 + i * .12, .38, .4 * math.sin(i * 1.7), align='onset')   # sucker grips
cue(sfx, 'whoosh_big_deep', T['and4'] + .15, .55, f=2500)                  # ink burst
cue(sfx, 'whoosh_big_swell', T['becomes'], .25, f=1500)
for k in range(4): cue(sfx, 'drip_bloop', T['meal'] + .1 + k * .15, .22)
# survivor: jet bursts + bubbles; ghost chime
for p in [0, .75, 1.55, 2.5]: cue(sfx, 'whoosh_fast_heavy', CUT['H'] + p * 1.1 + .1, .18, f=1200); cue(sfx, 'drip_bubble', CUT['H'] + p * 1.1 + .15, .15)
cue(sfx, 'ui_pop_wide', T['few'], .3); cue(sfx, 'drip_plink', T['gone'] + .05, .2)
cue(sfx, 'ui_pop_wide', CUT['G2'] + .1, .25)
for c in [T['thats'], T['whole'] - .05, T['love']]: cue(sfx, 'ui_pop_soft', c, .3)

# ---------------- ambience: deep-water bed (low filtered noise, slow swell) + sparse distant bubbles
bed = lp(rng.standard_normal(N), 260, 4) * (.75 + .25 * np.sin(np.arange(N) / SR * .5))
amb[0] += bed * .05; amb[1] += np.roll(bed, 900) * .05
for k in range(16): cue(amb, 'drip_bubble', .7 + k * 2.03 + rng.uniform(0, .6), .05, rng.uniform(-.8, .8))
# silence before the grab applies to everything except the voice
i0, i1 = int((T['eight'] - .32) * SR), int((T['eight'] - .004) * SR)
for b in (amb, sfx):
    pre = b[:, :i1].copy(); b[:, i0 - 2200:i0] *= np.linspace(1, 0, 2200); b[:, i0:i1] = 0
    b[:, i1:i1 + 220] *= np.linspace(0, 1, 220)

# ---------------- mix: VO on top, music ducked ~8 dB under speech
vo = wav('vo.wav'); vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]; vo = vo / np.max(np.abs(vo)) * .8
w = int(.05 * SR); env = np.sqrt(np.convolve(vo ** 2, np.ones(w) / w, 'same')); env = np.convolve(env, np.ones(int(.15 * SR)) / int(.15 * SR), 'same')
spk = np.clip(env / (np.percentile(env[env > 1e-4], 60) + 1e-9), 0, 1)
duck = 10 ** (-8 * spk / 20)                       # 0 dB in gaps, -8 dB under speech
mix = np.vstack([vo, vo]) * .95 + mus * duck * .55 + sfx * (10 ** (-3 * spk / 20)) + amb
L_ = int(DUR * SR); mix = mix[:, :L_]
f = int(.012 * SR); mix[:, :f] *= np.linspace(0, 1, f); mix[:, -f:] *= np.linspace(1, 0, f)      # click-free loop seam
mix = mix / np.max(np.abs(mix)) * .7
os.makedirs('out', exist_ok=True); sf.write('out/premix.wav', mix.T, SR)
for nm, b in (('music', mus * duck), ('sfx', sfx)): sf.write(f'out/stem_{nm}.wav', b[:, :L_].T / (np.max(np.abs(mix)) + 1e-9) * .7 / .7, SR)
s_ = (sfx + mus * duck * .55)[:, :L_].mean(0); w = int(.1 * SR); r = np.sqrt(np.convolve(s_ ** 2, np.ones(w) / w, 'same'))
print('premix ok', round(L_ / SR, 3), 's; loudest non-VO moment at', round(np.argmax(r) / SR, 2), 's; grab at', T['eight'])
