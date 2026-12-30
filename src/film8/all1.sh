#!/bin/bash
# scene from the scan, then crowd, membranes, motion of every shot
/media/user/Elements/living_cell/build/v8/build_all.sh $1 > ~/living_cell/real/build.log 2>&1; [ -f /media/user/Elements/living_cell/build/v8/build.done ] || exit 1
cd ~/living_cell/real; ./redo.sh all; rm -f /media/user/Elements/living_cell/motion/*; PYTHONPATH=../py ~/miniforge3/bin/python bd8.py kinesin dynein tip endo poly er golgi clathrin gene pore atp nucleus centrosome mito lysosome glide > bd.log 2>&1; echo alldone >> bd.log
