#!/bin/bash
# draft: every 2nd frame (30 fps), 3 workers; frames i with i%6 in {0,2,4} split across workers
FR=$1; t0=$(date +%s)
for k in 0 2 4; do node render.js frames $k 6 $FR > $FR/log$k.txt 2>&1 & done; wait
echo "draft frames done in $(( $(date +%s)-t0 ))s"
ls $FR/*.jpg | wc -l
