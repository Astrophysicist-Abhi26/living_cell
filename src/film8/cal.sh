#!/bin/bash
# cal.sh N — renders the calibration view and adjusts the colours around the window, N times
cd ~/living_cell/real; mkdir -p out/cal; rm -f out/cal/*.exr out/cal/*.jpg
for i in $(seq 1 $1); do rm -f out/cal/cal_0000.exr; ../blender/blender -b --factory-startup --python-exit-code 1 --python wide8.py -- cal 1920 1080 48 0 out/cal > out/cal/cal$i.log 2>&1; PYTHONPATH=../py ~/miniforge3/bin/python match8.py out/cal/cal_0000.exr > out/cal/match$i.log 2>&1; done
PYTHONPATH=../py ~/miniforge3/bin/python ../grade.py out/cal/cal_0000.exr >> out/cal/cal$1.log 2>&1; echo done >> out/cal/match$1.log
