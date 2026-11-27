# ASIOVERSE Short: "The Octopus Heist"
9:16 1080x1920, 60fps, ~32s, loops. Inputs: `vo_cut.mp3` (32.2s, do NOT re-cut), engine zips (unzip each to its own empty dir).

**Skills:** graphify (index repo first), /caveman, /ponytail:ponytail, /asioverse-cinematic-2d-short, /asioverse-2d-cinematic-engine, /kazchart-skill (ONLY style ref), /video-director, /earshot, /animation-render-optimizer (use on EVERY render: cache static layers, half-res FX, cap particles, skip dup frames, parallel, deterministic seeded frames).
**Engagement:** before designing, read hook/retention grammar from GitHub (`vyralcontent/content-skills` viral-hooks, `kkoppenhaver/cc-skills` hook_analyzer). 10 lines -> `RESEARCH.md`. Take grammar, not content.

## Rules
- Announce each render start + ETA. Order: 4 proof stills -> low-res draft -> master.
- Never claim heard/seen what wasn't measured (stills + earshot).
- Log `DECISION: x because y`, list at end.

## Clock
Run `06_vo_pipeline` ASR on `vo_cut.mp3`. All cuts/hits/captions from real word timings. No estimates.

## Script
1 When female octopuses aren't in the mood to mate, they strangle and eat the male. 2 Yes. Really. 3 So he doesn't get close. 4 He hides in a crack, and stretches out one long arm. 5 It's called a hectocotylus. It delivers his sperm from a safe distance. Like a pizza guy who just throws the pizza into the yard because he can't get in. 6 But if she's not interested, and he gets grabbed... Eight arms wrap around him. And he becomes the meal. 7 And if he makes it out alive? A few months later, he's gone anyway. 8 That's his whole love story. 9 And you thought dating was hard.

## Hook/retention
Frame 0 = finished composition. By 3.0s "SHE EATS HIM" (>=84px, 7:1 contrast) + "OCTOPUS" on screen. New info every 2-4s, cuts accelerate to the grab, 0.3s silence before grab, hero grab at 60-85%. Last frame hard-cuts to frame 0, position+velocity match. One-word KazChart captions, off subjects.

## Characters (most time here)
Two SVG puppet rigs, same pipeline as seahorse `rig.py` (style ref only). Character sheet first (front, 3/4, side, 8 expressions), check at full size + 360px.
- Anatomy -> `PHYSICS_RESEARCH.md` w/ sources: mantle, big eyes w/ horizontal pupils (always horizontal), siphon, chromatophores (0.1-0.5s color change), papillae, no bones. 8 tapering arms, 2 sucker rows, web at base, bend anywhere, volume conserved.
- Female: big, heavy, calm/bored -> predator, warm danger color. Male: small, nervous, sweaty, brave; hectocotylus = 3rd right arm, spoon tip, no suckers at end, labeled when said.
- Motion: base-to-tip traveling bend, delayed tip curl, water drag + 2-4 frame follow-through, jet (squeeze, burst, glide), crawl, squeeze through crack.
- Grab: arms wrap in sequence, suckers grip, male drains pale + shrinks. No gore: silhouette, bubbles, ink cloud.
- Honesty: "SOME SPECIES" label on first claim. Every on-screen claim -> `FACTS.md` with source.

## Environment
Base `sea.py`, `caust*.png`, `fx.py`, `core.py`, `film.py`, `audio/`. Rocky reef, big rock with crack (male), female den far side. 7+ parallax layers (far water, far/mid rocks, swaying kelp, stage, near rocks, blurred marine snow/bubbles). Slow dolly + light rack focus, no repeated move on adjacent shots.
Physics: deeper = bluer/darker, caustics at 2 scroll speeds, god-rays, Brownian snow, wobbling rising bubbles, kelp sine phased by height, one current direction, DOF per layer.
Shading: surface rim light, AO in crack, soft shadows, wet specular, glowing arm tips, bloom only caustics/eyes, ACES grade, light grain. Cool teal/blue world; warm red/orange ONLY for danger (her + grab). Tinted darks, no pure black.

## Shots (targets, snap to ASR)
0-3 her eye to camera, SHE EATS HIM, zoom punch on "strangle" | 3-6 wide, male creeps, freezes | 6-9 backs off, hides | 9-14 crack, long arm slides out, HECTOCOTYLUS label | 14-19 pizza gag: box thrown over rock, barking crab | 19-22 she turns, arms spread, cuts speed up | 22-24 0.3s silence, GRAB (loudest hit) | 24-27 wrap, ink, silhouette | 27-29 survivor swims off, fading | 29-31 punchline | 31-32.2 smug her, hard cut to frame 0.

## Sound (/earshot to pick + verify)
Score from timeline, 80-100 BPM: minimal -> drone under crack -> stabs speeding up -> 0.3s silence -> big low hit on grab (~voice level) -> light comic outro. SFX: ambience, bubbles, sucker pops, arm slide, box thud, crab squeak, squeeze hit, ink whoosh, click-free seam. Duck music 6-10dB under VO. -14 LUFS, TP <= -1 dBTP, measured on final MP4. Place cues by measured peak.

## QA
`qa_video.py`: 1080x1920, 60fps, length = VO, no pops/flashes, loudness pass, seam match. Fresh subagent reads frames + restates story; if it fails, fix weakest shot once.

## Deliver
`Octopus_Heist.mp4`, 9:16 thumbnail (grab silhouette + text), `.srt`, `FACTS.md`, `RESEARCH.md`, `PHYSICS_RESEARCH.md`, 1 TITLE + 5-7 tags, report (DECISIONs, weakest shot, measured vs only looked at).
