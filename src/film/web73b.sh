#!/bin/bash
# web73b.sh — lighter page copies of all shots (2560 x 1440, 4K last frame), so that one version of the artifact stays below its 256 MB
X=/media/user/Elements/living_cell/film72; O=$X/webb; mkdir -p $O; cd ~/living_cell; FF=$(ls py/imageio_ffmpeg/binaries/ffmpeg* | head -1)
one() { s=$1; $FF -v error -y -i $X/$s.mp4 -vf "scale=2560:1440:flags=lanczos" -c:v libx264 -preset veryslow -tune film -crf 24.2 -maxrate 14M -bufsize 28M -threads 5 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart -an $O/$s.mp4; PYTHONPATH=py ~/miniforge3/bin/python -c "
import sys; from PIL import Image, ImageFile; ImageFile.MAXBLOCK=1<<26; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2],quality=83,subsampling=2,optimize=True,progressive=True)" $X/$s.last.jpg $O/$s.jpg; echo "$(date +%H:%M:%S) $s $(stat -c %s $O/$s.mp4) $(stat -c %s $O/$s.jpg)"; }
export -f one; export X O FF
echo ${@:-kinesin dynein tip er golgi endo poly clathrin mvb lysosome mito atp pore surface centrosome open whole nucleus gene nucleolus} | tr ' ' '\n' | xargs -P 4 -I{} bash -c 'one {}'; echo all done
