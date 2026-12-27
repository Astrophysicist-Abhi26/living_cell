#!/bin/bash
# night.sh — renders every shot of the film at 2560x1440, encodes it, then a 3840x2160 still of its last frame
cd ~/living_cell; mkdir -p movie frames; PY=~/miniforge3/bin/python
for c in ${@:-open kinesin dynein atp endo pore golgi mito gene er whole surface nucleus centrosome clathrin tip mvb lysosome nucleolus poly}; do
  if [ ! -f movie/$c.mp4 ]; then
    free=$(df --output=avail -m / | tail -1); if [ $free -lt 3500 ]; then echo "$(date +%T) stop: only $free MB free"; exit 1; fi
    mkdir -p frames/$c; echo "$(date +%T) $c start"
    for try in 1 2 3; do blender/blender -b --factory-startup --python-exit-code 1 --python shot.py -- $c 2560 1440 ${SPP:-48} all frames/$c > frames/$c.log 2>&1 && break; echo "$(date +%T) $c try $try failed"; sleep 5; done
    n=$(ls frames/$c/*.exr 2>/dev/null | grep -vc tmp); want=$($PY -c "import json;print(json.load(open('clips/$c.json'))['n'])")
    if [ "$n" = "$want" ]; then PYTHONPATH=py $PY finish.py $c frames/$c movie/$c.mp4 && rm -rf frames/$c; else echo "$(date +%T) $c has $n of $want frames"; fi
  fi
  if [ ! -f movie/$c.jpg ]; then last=$($PY -c "import json;print(json.load(open('clips/$c.json'))['n']-1)"); mkdir -p frames/still; blender/blender -b --factory-startup --python-exit-code 1 --python shot.py -- $c 3840 2160 128 $last frames/still > frames/still_$c.log 2>&1; PYTHONPATH=py $PY grade.py frames/still/${c}_*.exr && mv frames/still/${c}_*.jpg movie/$c.jpg; rm -f frames/still/${c}_*; fi
  echo "$(date +%T) $c done $(ls -la movie/$c.* | awk '{printf "%s %.1fMB  ", $9, $5/1e6}')"
done
echo "$(date +%T) all done"
