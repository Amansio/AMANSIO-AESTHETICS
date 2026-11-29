# Scribble Folk — animation kit

Hand-drawn 2D characters (wobbly double ink, colour offset from the line, crescent shading) in 2D parallax worlds that read as 3D.
Everything is plain Python: Pillow + numpy + ffmpeg. Run every script from inside `engine/`.

## Quick start
```bash
cd scribble-folk/engine
python3 expressions.py out.png        # Toma's 30 expressions sheet
python3 village.py out.png            # village street still
python3 parallax_anim.py . --video    # 6 s city-street animation -> parallax_anim.mp4
python3 sound_mix.py parallax_anim.mp4 final.mp4   # music + SFX, -14 LUFS
```

## Files in `engine/`
| File | What it is |
|---|---|
| `scribble_lib.py` | The drawing kit: `Char` layer, `part()` (fill + shade + double ink), `ink()`, `limb()`, `bumps()`, `ellipse()`, `rim()` light |
| `cast.py` | One parametric body → all characters (`CAST`: Toma, Bruno, Nana Ilinca, Pip, Vera, Momo). Arms: `down, pocket, cup, wave, balloon, phone, cane, hip, free` (`free` = rig angles `armL_free/armR_free=(shoulder°, elbow°)`), `cup_lift` 0..1 lifts the cup to the mouth |
| `expressions.py` | 30 exaggerated expressions for Toma; `spec(name, **overrides)` returns a ready `person()` spec |
| `cast_sheet.py` | Line-up sheet of the whole cast |
| `walk_test.py` | Walk rig (rigid torso + rubber-hose legs, bob, sway, limbs on twos) + the "coffee too hot" gag timeline (`beat()`), `toma_sprite(t)` |
| `sound_mix.py` | Code-made comic orchestra (pizzicato, bassoon, sad trombone, glockenspiel) + SFX on the animation's own cues, loudness to -14 LUFS |
| `sfx/` | Sound effects rendered with earshot (footsteps, slurp, gasp, boing, timpani, steam…) |
| `street_world.py` | Run-down city street: texture kit (houses, bloc, kiosk), props (bins, bags, cones, dog, cat…), 3D Mario-64-style rasteriser |
| `parallax_street.py` | City street still, 2D parallax look |
| `parallax_anim.py` | Same street animated: layers baked once, slid by depth per frame (~0.55 s/frame) |
| `village.py` | Village street still (houses, gate, well, chickens, goose, cart, Nana) |
| `dolphin.py` / `ocean.py` | Delfi the dolphin (4 expressions) and the underwater scene |
| `n64_world.py`, `stage_world.py`, `wide_alley.py`, `scribble_folk_v4.py` | Earlier experiments (3D low-poly world, stage-prop world, painted alley, first style frame) |

## Style rules (keep them, the look depends on it)
1. Double wobbly ink line on everything; fill offset (6, -4) px from the line; one hard crescent shade, light from upper right.
2. Faces tired and lopsided (eye bags, stubble), expressions pushed hard.
3. Worlds = flat pictures at real depths Z (scale F/Z). 3D comes from: perspective ground, side walls receding to the vanishing point, haze by depth, cast shadows, blur only on nearest/farthest layers.
4. No post shader (looks better clean).

## Renders
`renders/sheets` (expressions, cast, dolphin), `renders/stills` (worlds, JPEG), `renders/videos` (720x1280 H.264 animations with sound).

Needs: Python 3, `pip install pillow numpy`, `ffmpeg`. `earshot` only if you want to make new sounds.
