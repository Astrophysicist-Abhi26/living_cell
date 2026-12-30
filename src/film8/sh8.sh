#!/bin/bash
# sh8.sh CLIP W H SPP FRAMES OUT — renders frames of a shot and grades them
cd ~/living_cell/real; mkdir -p $6; ../blender/blender -b --factory-startup --python-exit-code 1 --python shot8.py -- "$@" > $6/$1.log 2>&1; PYTHONPATH=../py ~/miniforge3/bin/python ../grade.py $6/$1_*.exr >> $6/$1.log 2>&1; rm -f $6/$1_*.exr; echo done >> $6/$1.log
