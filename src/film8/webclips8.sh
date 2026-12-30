#!/bin/bash
# webclips8.sh — as soon as a 4K shot is finished, makes the lighter clip for the page (2560 x 1440) and a 4K still
X=/media/user/Elements/living_cell/film4k; O=$X/web; mkdir -p $O; FF=$(ls ~/living_cell/py/imageio_ffmpeg/binaries/ffmpeg* | head -1)
declare -A T=([kinesin]=6.2 [dynein]=5 [pore]=5 [gene]=4 [nucleus]=4 [poly]=4 [er]=4 [golgi]=5 [clathrin]=3 [centrosome]=4.5 [mito]=4 [atp]=5 [tip]=4 [lysosome]=4 [endo]=5.5 [glide]=6 [whole]=9.5 [dive]=7 [back]=12.5)
while :; do left=0
  for s in kinesin dynein pore gene nucleus poly er golgi clathrin centrosome mito atp tip lysosome endo glide whole dive back; do
    [ -f $O/$s.done ] && continue
    if ! grep -q " $s finished" $X/progress.txt 2>/dev/null; then left=1; continue; fi
    nice -n 15 $FF -v error -y -i $X/$s.mp4 -vf "scale=2560:1440:flags=lanczos" -c:v libx264 -preset slow -crf 21 -maxrate 18M -bufsize 36M -threads 6 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart -an $O/$s.mp4 && nice -n 15 $FF -v error -y -ss ${T[$s]} -i $X/$s.mp4 -frames:v 1 /dev/shm/$s.still.png && PYTHONPATH=../py ~/miniforge3/bin/python -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert(chr(82)+chr(71)+chr(66)).save(sys.argv[2],quality=91,subsampling=0,optimize=True)" /dev/shm/$s.still.png $O/$s.jpg && rm /dev/shm/$s.still.png && touch $O/$s.done
  done
  [ $left = 0 ] && break; sleep 30
done
echo allweb > $O/all.done
