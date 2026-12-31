#!/bin/bash
# web73.sh — as soon as a 4K shot is finished, makes the lighter clip for the page (2560 x 1440) and its last frame as a 4K picture
X=/media/user/Elements/living_cell/film72; O=$X/web; mkdir -p $O; FF=$(ls ~/living_cell/py/imageio_ffmpeg/binaries/ffmpeg* | head -1); S="kinesin dynein tip er golgi endo poly clathrin mvb lysosome mito atp pore surface centrosome open whole nucleus gene nucleolus"
while :; do left=0
  for s in $S; do
    [ -f $O/$s.done ] && continue
    if ! grep -q " $s finished" $X/progress.txt 2>/dev/null; then left=1; continue; fi
    nice -n 15 $FF -v error -y -i $X/$s.mp4 -vf "scale=2560:1440:flags=lanczos" -c:v libx264 -preset slow -crf 21 -maxrate 18M -bufsize 36M -threads 6 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart -an $O/$s.mp4 && { [ -f $X/$s.last.jpg ] || nice $FF -v error -y -sseof -0.3 -i $X/$s.mp4 -update 1 -q:v 2 $X/$s.last.jpg; PYTHONPATH=~/living_cell/py ~/miniforge3/bin/python -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2],quality=91,subsampling=0,optimize=True)" $X/$s.last.jpg $O/$s.jpg; } && touch $O/$s.done
  done
  [ $left = 0 ] && break; sleep 30
done
echo allweb > $O/all.done
