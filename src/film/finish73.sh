#!/bin/bash
# finish73.sh — when every shot and its page copy is ready, joins the film (4K and 1080p)
W=/media/user/Elements/living_cell/film72; while [ ! -f $W/web/all.done ]; do sleep 60; done
cd ~/living_cell; PYTHONPATH=py nice -n 5 ~/miniforge3/bin/python f72/onefilm72.py > $W/onefilm.log 2>&1; echo "$(date +%H:%M) film joined, exit $?" >> $W/progress.txt
