"""ASR word clock (faster-whisper, word timestamps). usage: asr.py in.wav out.json"""
import sys, json
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8")
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
x, sr = sf.read(sys.argv[1]); x = x.mean(1) if x.ndim > 1 else x
x = resample_poly(x, 16000, sr).astype(np.float32)
segs, _ = m.transcribe(x, word_timestamps=True, beam_size=5, initial_prompt="octopus, hectocotylus, octopuses")
W = [dict(w=w.word.strip(), t0=round(w.start, 3), t1=round(w.end, 3), p=round(w.probability, 2)) for s in segs for w in s.words]
json.dump(W, open(sys.argv[2], "w"), indent=0)
print(" ".join(f"{w['w']}@{w['t0']}" for w in W))
