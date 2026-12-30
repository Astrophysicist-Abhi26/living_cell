#!/bin/bash
# cs.sh SHOT... — nine evenly spaced frames of a finished 4K shot on one sheet, /tmp/cs_SHOT.jpg
FF=$(ls ~/living_cell/py/imageio_ffmpeg/binaries/ffmpeg* | head -1); X=/media/user/Elements/living_cell/film4k
for s in "$@"; do n=$(grep " $s finished" $X/progress.txt | sed 's/.*, \([0-9]*\) frames/\1/' | tail -1); st=$(( (n-1)/8 )); nice -n 10 $FF -v error -y -i $X/$s.mp4 -vf "select='not(mod(n\,$st))',scale=800:-1:flags=lanczos,tile=3x3:padding=6" -frames:v 1 -q:v 2 /tmp/cs_$s.jpg; done
