"""Soundtrack for walk_test.mp4: a small comic orchestra made in code (pizzicato strings, bassoon, glockenspiel,
'wah-wah' trombone) + earshot bank SFX placed on the animation's own cue times (footsteps on every foot contact).
usage: python3 sound_mix.py   -> soundtrack.wav, cues.json, walk_test_sound.mp4"""
import json, math, subprocess, sys
VID_IN = sys.argv[1] if len(sys.argv) > 1 else "walk_test.mp4"
VID_OUT = sys.argv[2] if len(sys.argv) > 2 else "walk_test_sound.mp4"
import numpy as np
from walk_test import beat, t_walk, STEP_HZ, FPS, NF, DUR

SR = 48000
N = int(SR * DUR) + SR
rng = np.random.default_rng(2)


def load(path, a=None, b=None):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    if a is not None:
        x = x[int(a * SR):int(b * SR)]
        f = min(len(x), int(.01 * SR))
        x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f * 4:] *= np.linspace(1, 0, f * 4)[:, None]
    return x


def db(x):
    return 10 ** (x / 20)


def place(bus, x, t, gain_db=0, pan=0.):
    i = int(t * SR)
    x = x * db(gain_db) * np.array([1 - max(0, pan), 1 + min(0, pan)])
    j = min(len(bus), i + len(x))
    if j > i:
        bus[i:j] += x[:j - i]


# ---------------- the orchestra (all code) ----------------
def env(n, a, r):
    e = np.ones(n)
    ai, ri = max(1, int(a * SR)), max(1, int(r * SR))
    e[:ai] = np.linspace(0, 1, ai); e[-ri:] *= np.linspace(1, 0, ri)
    return e


def pizz(f, dur=.45):
    """Karplus-Strong plucked string + a short wooden body thump."""
    n, p = int(dur * SR), max(2, int(SR / f))
    buf = rng.uniform(-1, 1, p)
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = .5 * (buf[i % p] + buf[(i + 1) % p]) * .994
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * f * .5 * t) * np.exp(-t * 30) * .4
    return (out + body) * np.exp(-t * 7)


def reed(f, dur, glide=0., wah=False, vib=5.5):
    """Bassoon-ish double reed: band-limited saw with a nasal formant, vibrato, breath."""
    n = int(dur * SR); t = np.arange(n) / SR
    fr = f * (2 ** (glide * t / dur / 12)) * (1 + .006 * np.sin(2 * np.pi * vib * t) * np.clip(t / .25, 0, 1))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    s = np.zeros(n)
    for k in range(1, 14):
        amp = (1 / k) * (1.8 if 3 <= k <= 5 else 1.0)
        s += amp * np.sin(k * ph) * (k * fr < 9000)
    if wah:  # trombone 'wah': hand-mute opening/closing = brightness + level swell
        w = .5 - .5 * np.cos(2 * np.pi * 2.2 * t)
        s = s * (.35 + .65 * w)
    s += rng.normal(0, .02, n)
    return s / 4 * env(n, .04, .09)


def glock(f, dur=.9):
    n = int(dur * SR); t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * d) for m, a, d in ((1, 1, 4), (2.76, .4, 9), (5.4, .2, 16))) * .5


def note(name):
    names = {'C': -9, 'D': -7, 'E': -5, 'F': -4, 'G': -2, 'A': 0, 'B': 2}
    acc = 1 if '#' in name else -1 if 'b' in name[1:] else 0
    return 440 * 2 ** ((names[name[0]] + acc + 12 * (int(name[-1]) - 4)) / 12)


music = np.zeros((N, 2))
STEP = 1 / STEP_HZ                     # one pizz per footstep: the music walks with him


def mono_to(x, t, g=0., pan=0.):
    place(music, np.stack([x, x], 1), t, g, pan)


# A: lazy D-minor walk, 0 .. ~2.05 s
bass = ['D2', 'A2', 'F2', 'A2', 'D2', 'A2', 'G2', 'A2']
for k in range(6):
    mono_to(pizz(note(bass[k % 8])), k * STEP, -4, -.2)
    if k % 2 == 1:
        mono_to(pizz(note({'A2': 'F3', 'G2': 'E3'}.get(bass[k % 8], 'D3')), .3), k * STEP + STEP / 2, -10, .2)
for nm, t0, d in (('D3', .0, .38), ('F3', .38, .38), ('A3', .77, .5), ('G3', 1.27, .25), ('F3', 1.52, .5)):
    mono_to(reed(note(nm), d), t0, -6, .1)
# tape-stop on the band at the sip: slow the last 0.35 s down to a halt
i0, i1 = int(1.9 * SR), int(2.25 * SR)
seg = music[i0:i1].copy()
pos = np.cumsum(np.linspace(1, 0, len(seg)))          # playback speed 1 -> 0
pos = np.clip(pos, 0, len(seg) - 1)
music[i0:i1] = np.stack([np.interp(pos, np.arange(len(seg)), seg[:, c]) for c in (0, 1)], 1)
music[i1:int(3.0 * SR)] = 0
# B: the burn: sad trombone 'wah-wah-wahhh' while he shakes it off
for nm, t0, d, gl in (('Bb2', 3.42, .22, 0), ('A2', 3.66, .22, 0), ('Ab2', 3.9, .55, -1.5)):
    mono_to(reed(note(nm), d, glide=gl, wah=True, vib=7), t0, -3, -.1)
# C: relief, D-major bounce + glockenspiel, ~4.4 .. 6 s
t0 = 4.4
for k, nm in enumerate(['D2', 'A2', 'F#2', 'A2', 'D2', 'A2']):
    mono_to(pizz(note(nm)), t0 + k * STEP, -4, -.2)
for k, nm in enumerate(['F#5', 'A5', 'D6', 'A5', 'B5', 'D6']):
    mono_to(glock(note(nm)), t0 + .1 + k * STEP * .5 * (1 if k < 4 else 1.5), -9, .3)
for nm in ('D3', 'F#3', 'A3', 'D4'):
    mono_to(pizz(note(nm), .7), 5.72, -7)

# small hall: exponential-noise impulse response, FFT convolution (no scipy needed)
ir_n = int(1.1 * SR)
ir = rng.normal(0, 1, (ir_n, 2)) * np.exp(-np.arange(ir_n) / SR * 5.5)[:, None]
ir[0] += 1 / .18
L = 1 << int(math.ceil(math.log2(N + ir_n)))
wet = np.stack([np.fft.irfft(np.fft.rfft(music[:, c], L) * np.fft.rfft(ir[:, c], L), L)[:N] for c in (0, 1)], 1)
music = music * .75 + wet * .25 * (np.abs(music).max() / max(1e-9, np.abs(wet).max()))

# ---------------- SFX, on the animation's own cues ----------------
sfx = np.zeros((N, 2))
cues = []
steps = [load(f"sfx/step{k}.wav", 0, .3) for k in (1, 3)] + [load("sfx/step2.wav", 0, .3)]
last = 0
for i in range(NF):                     # a foot lands when the stepping counter ticks (on twos, like the legs)
    t = i / FPS
    tq = math.floor(t * 15) / 15
    k = int(STEP_HZ * t_walk(tq))
    if k > last and beat(tq)['walk'] > .3:
        place(sfx, steps[k % 3], t + .03, -9 + rng.uniform(-1.5, 1.5), pan=-.15 if k % 2 else .15)
        cues.append(round(t, 3))
    last = k
gag = [  # (file, trim a, trim b, time, gain dB, pan)
    ("sfx/straw_bubbles.wav", .2, .9, 2.38, -4, 0),      # the slurp
    ("sfx/stop_tape.wav", 0, 1.3, 1.92, -14, 0),           # band grinds to a halt under the tape-stop
    ("sfx/gasp_breath.wav", 0, .8, 2.9, -6, 0),            # the 'HHH!'
    ("sfx/timpani_hit.wav", 0, 1.6, 3.02, -8, 0),          # orchestral hit as he leaves the ground
    ("sfx/cymbal_orchestral.wav", 0, 2.0, 3.02, -16, .2),
    ("sfx/jump_spring.wav", 0, .7, 3.0, -5, 0),            # boing
    ("sfx/kettle_whistle.wav", 4.2, 5.2, 3.06, -15, 0),    # steam out of the ears
    ("sfx/swell_air.wav", 0, 1.5, 3.08, -13, 0),
    ("sfx/land_concrete.wav", 0, .33, 3.36, -6, 0),
    ("sfx/toy_squeak.wav", 0, .45, 3.55, -12, -.2),        # the shake
    ("sfx/toy_squeak.wav", 0, .45, 3.75, -14, .2),
    ("sfx/blow_puff.wav", .23, .7, 4.15, -9, 0),             # cooling the tongue
    ("sfx/blow_puff.wav", .23, .7, 4.45, -11, 0),
    ("sfx/wings_flap.wav", 0, 1.6, .5, -24, .6),            # pigeons off-screen, a bit of life
]
for f, a, b, t, g, p in gag:
    place(sfx, load(f, a, b), t, g, p)
    cues.append(round(t, 3))

mix = music * db(-3) + sfx
mix = mix[:int(DUR * SR)]
mix /= max(1e-9, np.abs(mix).max()) / .9
pcm = (np.clip(mix, -1, 1) * 32767).astype("<i2")
import wave
with wave.open("soundtrack_raw.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
json.dump(sorted(cues), open("cues.json", "w"))
# loudness to -14 LUFS, true peak -1 dBTP, then mux onto the picture
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "soundtrack_raw.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.84:level=false", "-ar", str(SR), "soundtrack.wav"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", VID_IN, "-i", "soundtrack.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", VID_OUT], check=True)
print("footsteps:", len([c for c in cues if c not in [g[3] for g in gag]]), "cues:", len(cues))
