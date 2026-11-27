#!/bin/bash
# Downloads the FluidR3 GM orchestral samples (MIT licence, gleitz/midi-js-soundfonts) and decodes them
# into <project>/audio/bank/*.npz for the cinema score sampler. Run from <project>/audio/.
#   bash fetch_soundfont.sh
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; SF="$HERE/../sf"; mkdir -p "$SF" "$HERE/bank"
INST="acoustic_grand_piano brass_section celesta cello choir_aahs contrabass flute french_horn glockenspiel oboe orchestral_harp pad_2_warm pizzicato_strings string_ensemble_1 timpani tremolo_strings trombone tuba violin voice_oohs"
for i in $INST; do
  [ -s "$SF/$i.js" ] || curl -sSL --retry 3 -o "$SF/$i.js" "https://raw.githubusercontent.com/gleitz/midi-js-soundfonts/gh-pages/FluidR3_GM/$i-mp3.js"
done
python3 "$HERE/decode_sf.py" $INST
