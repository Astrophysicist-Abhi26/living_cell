#!/bin/bash
# build_all.sh [scene] — the whole model from the scan to the recorded motion, on the workstation; "scene" keeps the membranes
B=/media/user/Elements/living_cell/build/v8; cd $B || exit 1; P=~/miniforge3/bin/python; export PYTHONPATH=~/living_cell/py; R=~/living_cell/real; rm -f build.done
{ [ -f fields.npz ] || $P geo.py; } && { [ "$1" = scene ] || { $P mem.py && $P mem16.py && cp mem16.npz geo2.json $R/; }; } && $P scene8.py && $P paths8.py && $P out8.py && ~/living_cell/pw/playwright/driver/node rec8.bundle.mjs rec && mkdir -p $R/clips && cp rec/film/clips/* $R/clips/ && cp film_scene.npz film_tubes.npz film_mem.npz crowd_in.npz crowd.json lib8.json live8.json $R/ && echo ok > build.done
