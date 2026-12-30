#!/bin/bash
# pg.sh NAME WxH steps... — page test on this GPU
cd ~/living_cell; n=$1; s=$2; shift 2; ROOT=~/living_cell/real/web/page timeout 300 blender-5.2.6-linux-x64/5.2/python/bin/python3.13 gput.py $s 1 "$@" > out/pt/$n.log 2>&1; echo finished >> out/pt/$n.log
