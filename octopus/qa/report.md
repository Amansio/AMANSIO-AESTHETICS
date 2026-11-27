# QA: Octopus_Heist.mp4

1080x1920 @ 60.000 fps, 32.13 s, audio: True

| level | check | detail |
|---|---|---|
| PASS | frame 0 | mean 60.0, contrast 32.9; still confirm it's a finished composition |
| PASS | single-frame flashes | none |
| PASS | pops | none |
| FAIL | cuts vs plan | max error 4.02 f; missing []; unplanned [] |
| FAIL | loop seam | seam 1.932/255 = 2.7x median step (<=2, or <0.5/255), speed in/out ratio 0.92 (0.5-2) |
| PASS | loudness | -14.3 LUFS (target -14.0 +/-1), true peak -1.6 dBTP (<= -1.0) |
| INFO | loudest moment | loudest 100 ms at 24.25 s (-6.5 dBFS); is this the payoff? |
| WARN | silence before peak | silences >= 0.4 s below -30.0 dBFS: [] |

Sheets: qa/beats_sheet.jpg, qa/phone_sheet.jpg, qa/hook_sheet.jpg
Look at all three: numbers catch broken, not bad. The hook sheet is the muted test.
