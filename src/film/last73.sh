#!/bin/bash
# last73.sh — makes the last piece of the film again, joins the film, and makes a smaller 1080p copy for the website (below 100 MB)
cd ~/living_cell; W=/media/user/Elements/living_cell/film72; export PYTHONPATH=py; FF=$(ls py/imageio_ffmpeg/binaries/ffmpeg* | head -1)
~/miniforge3/bin/python f72/onefilm72.py whole && ~/miniforge3/bin/python -c "import sys; sys.path.insert(0,'f72'); import onefilm72 as o; o.join([o.OUT+f'{k:02d}_{s}.mp4' for k,s in enumerate(o.ORDER)])" || exit 1
V="-vf scale=1920:1080:flags=lanczos -c:v libx264 -preset slow -b:v 5000k -maxrate 12M -bufsize 24M -passlogfile $W/film/p2"
$FF -v error -y -i "$W/film/The Living Cell 4K.mp4" $V -pass 1 -an -f null /dev/null && $FF -v error -y -i "$W/film/The Living Cell 4K.mp4" $V -pass 2 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart -an $W/film/web1080.mp4 && rm -f $W/film/p2*
echo "$(date +%H:%M) last piece, join and web copy done"
