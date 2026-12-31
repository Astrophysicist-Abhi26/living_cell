#!/bin/bash
# film73.sh GEODIR SPP SHOT... — renders the shots in 4K one after the other; can be stopped and started again, finished frames are kept
cd ~/living_cell; export GEO=$1 CLIPS=/media/user/Elements/living_cell/clips72; SPP=$2; shift 2; X=/media/user/Elements/living_cell/film72; mkdir -p $X /dev/shm/lc72; P=~/miniforge3/bin/python
for s in "$@"; do
  [ -f $X/$s.mp4 ] && continue
  n=$($P -c "import json,sys; print(json.load(open('$CLIPS/$s.json'))['n'])"); mkdir -p /dev/shm/lc72/$s $X/$s; echo "$(date +%H:%M) $s started" >> $X/progress.txt
  for f in $X/$s/*.jpg; do b=$(basename $f .jpg); [ -f $f ] && touch /dev/shm/lc72/$s/$b.jpg; done
  PYTHONPATH=py $P f72/grader72.py $s $n > $X/$s.grade.log 2>&1 & G=$!
  for try in 1 2 3 4; do blender/blender -b --factory-startup --python-exit-code 1 --python f72/shot.py -- $s 3840 2160 $SPP all /dev/shm/lc72/$s > $X/$s.log 2>&1 && break; sleep 5; done
  wait $G; cp $X/$s/${s}_$(printf %04d $((n-1))).jpg $X/$s.last.jpg; rm -rf /dev/shm/lc72/$s; [ -f $X/$s.mp4 ] && rm -rf $X/$s; echo "$(date +%H:%M) $s finished, $n frames" >> $X/progress.txt
done
echo "$(date +%H:%M) all shots finished" >> $X/progress.txt
