#!/bin/bash
# web.sh — web versions of the finished shots
cd ~/living_cell; FF=$(ls py/imageio_ffmpeg/binaries/ffmpeg*); mkdir -p web
for m in movie/*.mp4; do [ -s $m ] || continue; c=$(basename $m .mp4); [ -f web/$c.mp4 ] && continue; case $m in *part*) continue;; esac
 for q in ${Q:-26} 28 30; do nice -n 12 $FF -loglevel error -y -i $m -c:v libx264 -preset slow -crf $q -profile:v high -pix_fmt yuv420p -g 48 -bf 3 -x264-params aq-mode=3:threads=10 -movflags +faststart web/$c.tmp.mp4; s=$(stat -c %s web/$c.tmp.mp4); [ $s -lt 24000000 ] && break; done; mv web/$c.tmp.mp4 web/$c.mp4; echo "$c crf $q $(stat -c %s web/$c.mp4)"; done
for m in movie/*.jpg; do [ -s $m ] || continue; c=$(basename $m .jpg); [ -f web/$c.jpg ] && continue; PYTHONPATH=py ~/miniforge3/bin/python -c "
from PIL import Image
Image.open('$m').save('web/$c.jpg', quality=88, subsampling=0, optimize=True)"; done; ls -la web | awk '{print $5,$9}'
