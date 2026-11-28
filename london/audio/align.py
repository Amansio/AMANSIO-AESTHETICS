"""pocketsphinx forced alignment of the known script on the raw VO -> words_raw.json"""
import json, subprocess, re
from pocketsphinx import Decoder
TEXT = """You're walking down a street in London when, out of nowhere, someone stabs you.
At first, you might not even realize how badly you're injured. Your heart starts pounding, your breathing gets faster, and your hands begin to shake.
As you lose more blood, your skin becomes cold and sweaty. Your vision starts to blur, your legs feel weak, and even staying awake becomes difficult.
You might feel extremely thirsty, disoriented, and strangely exhausted, like all you want to do is to sleep.
But this isn't ordinary tiredness. Your brain is struggling to get enough oxygen.
Without emergency treatment, you can lose consciousness, your vital organs can begin to fail, and eventually, your heart can stop."""
toks = re.findall(r"[A-Za-z']+", TEXT)
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", "vo_raw.mp3", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
d = Decoder(samprate=16000, bestpath=False)
d.set_align_text(" ".join(t.lower() for t in toks))
d.start_utt(); d.process_raw(pcm, full_utt=True); d.end_utt()
seg = [(s.word, s.start_frame / 100, (s.end_frame + 1) / 100) for s in d.seg() if s.word not in ("<s>", "</s>", "<sil>", "[NOISE]")]
print(len(seg), len(toks))
out = [{"w": toks[i], "t0": a, "t1": b} for i, (w, a, b) in enumerate(seg)]
json.dump(out, open("words_raw.json", "w"), indent=0)
print(" ".join(f"{o['w']}@{o['t0']:.2f}" for o in out))
