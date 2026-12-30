#!/bin/bash
# tests.sh OUT FRAMES CLIP... — small test frames
cd ~/living_cell/real; o=$1; fr=$2; shift 2; for c in "$@"; do ./sh8.sh $c 1280 720 32 $fr out/$o; done; echo all >> out/$o/all.log
