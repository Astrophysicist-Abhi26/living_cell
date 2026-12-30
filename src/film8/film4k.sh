#!/bin/bash
# film4k.sh SPP SHOT... — renders the shots in 4K one after the other; can be stopped and started again, finished frames are kept
cd ~/living_cell/real; SPP=$1; shift; X=/media/user/Elements/living_cell/film4k; mkdir -p $X /dev/shm/lc4k; P=~/miniforge3/bin/python; export PYTHONPATH=../py
for s in "$@"; do
  [ -f $X/$s.mp4 ] && continue
  n=$($P -c "import json,sys; W={'whole':288,'dive':240,'back':336}; s=sys.argv[1]; print(W[s] if s in W else json.load(open('clips/'+s+'.json'))['n'])" $s); mkdir -p /dev/shm/lc4k/$s $X/$s
  for f in $X/$s/*.jpg; do b=$(basename $f .jpg); [ -f $f ] && touch /dev/shm/lc4k/$s/$b.jpg; done
  $P grader.py $s $n > $X/$s.grade.log 2>&1 & G=$!
  case $s in whole|dive|back) py=wide8.py;; *) py=shot8.py;; esac
  for try in 1 2 3 4; do ../blender/blender -b --factory-startup --python-exit-code 1 --python $py -- $s 3840 2160 $SPP all /dev/shm/lc4k/$s > $X/$s.log 2>&1 && break; sleep 5; done
  wait $G; echo "$(date +%H:%M) $s finished, $n frames" >> $X/progress.txt; rm -rf /dev/shm/lc4k/$s; [ -f $X/$s.mp4 ] && rm -rf $X/$s
done
echo "$(date +%H:%M) all shots finished" >> $X/progress.txt
