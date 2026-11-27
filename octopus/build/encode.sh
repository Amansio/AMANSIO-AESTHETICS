#!/bin/bash
# grade (ACES-like filmic curves, teal-tinted blacks, vignette, light grain) + mux; usage: encode.sh framesdir out.mp4
ffmpeg -v error -y -framerate 60 -i $1/%05d.jpg -i audio/out/mix.wav -filter_complex "[0:v]format=gbrp,curves=r='0/0.03 0.25/0.21 0.5/0.5 0.75/0.79 1/0.97':g='0/0.045 0.25/0.23 0.5/0.51 0.75/0.79 1/0.98':b='0/0.06 0.25/0.26 0.5/0.52 0.75/0.78 1/0.96',eq=saturation=1.06,vignette=angle=PI/6:mode=forward,noise=alls=3:allf=t,format=yuv420p[v]" -map "[v]" -map 1:a -c:v libx264 -crf 18 -preset veryfast -r 60 -c:a aac -b:a 256k -ar 48000 -movflags +faststart -shortest $2
