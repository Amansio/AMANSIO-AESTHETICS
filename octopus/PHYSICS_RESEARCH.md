# PHYSICS_RESEARCH: anatomy + motion, and how the rig uses it

| Fact | Source | How it is built |
|---|---|---|
| Arms are muscular hydrostats: no bones, bend anywhere, volume stays constant (a stretched arm gets thinner) | Kier & Smith 1985, *Zool. J. Linn. Soc.* 83 (muscular hydrostats) — from prior knowledge, not fetched in this session | `octo.js`: arm centreline = integrated curvature (bends anywhere); width x 1/sqrt(stretch) (`drawArm`, `build`) |
| Two rows of suckers, arm thick at base, tapering | [Wikipedia: Octopus](https://en.wikipedia.org/wiki/Octopus) | two staggered sucker rows, taper (1-0.9s)^0.85 |
| Web between arm bases | same | scalloped web through each arm's 20 % point |
| Hectocotylus: modified arm (right 3rd in many species), suckerless spoon-like ligula | [Wikipedia: Hectocotylus](https://en.wikipedia.org/wiki/Hectocotylus) | `hecto` arm: groove line, no suckers in the last 22 %, spoon tip; DECISION: drawn on the visible side |
| Pupils are horizontal bars kept level by the statocyst whatever the body angle | Budelmann (statocyst-oculomotor reflex) — prior knowledge, not fetched | pupil counter-rotated by body rotation in `drawEye` |
| Chromatophores change colour in a fraction of a second | Squid: 50 ms latency, 217-384 ms response ([Frontiers in Physiology 2021](https://www.frontiersin.org/articles/10.3389/fphys.2021.675252/full)); octopus 117-150 ms to full size (secondary source, unverified) | colour flash over 0.25-0.35 s on "strangle" / "interested" |
| Papillae raise skin texture | [Wikipedia: Octopus](https://en.wikipedia.org/wiki/Octopus) | `pap` parameter bumps the mantle outline + brow "horns" |
| Jet propulsion: mantle squeezes, water out of the funnel, burst, glide | Wikipedia: Octopus | survivor shot: 4 decaying pulses, squeeze peak on each |
| Female larger than male in cannibalistic cases | [Sci Am](https://blogs.scientificamerican.com/octopus-chronicles/female-octopus-strangles-mate-then-eats-him/); blue-lined females ~2x males ([PopSci](https://www.popsci.com/science/blue-lined-octopus-sex/)) | female mantle 74x92 vs male 58x70, scale 1.0 vs 0.62 |
| Arm wrap / constriction of the male | Huffard & Bartick 2015 via Sci Am | wrap arms start 0.12 s apart, sucker pops, male drains pale and shrinks |

## Water
- Light attenuation: red is absorbed first, so deeper = bluer and darker: background gradient darkens with camera depth; world tinted teal; only the female + grab carry warm red.
- Caustics: procedural tileable texture baked once, two layers scrolling at different speeds and scales, only on solid things (source-atop).
- God rays, marine snow (3 depths, drift with one current + slow wander), bubbles accelerate upward and wobble, kelp = travelling sine with phase by height, all pushed in the same +x current.
- Depth of field: far layers pre-blurred, near layer pre-blurred, rack focus by cross-fading a pre-blurred stage.
