#!/bin/bash
# redo4k.sh PID SHOT... — when the running film4k.sh (PID) is through, renders the named shots once more and refreshes their clips for the page
p=$1; shift; X=/media/user/Elements/living_cell/film4k; cd ~/living_cell/real
while kill -0 $p 2>/dev/null; do sleep 20; done
mkdir -p $X/old
for s in "$@"; do [ -f $X/$s.mp4 ] && mv $X/$s.mp4 $X/old/; rm -rf $X/$s /dev/shm/lc4k/$s $X/web/$s.*; sed -i "/ $s finished/d" $X/progress.txt; done
pgrep -f "bash ./webclips8.sh" > /dev/null || { ./webclips8.sh > webclips8b.log 2>&1 & }
./film4k.sh 40 "$@"
