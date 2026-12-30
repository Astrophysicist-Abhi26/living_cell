#!/bin/bash
# redo.sh — rebuilds crowd, membranes, strands and relief after the scene changed
cd ~/living_cell/real; P=~/miniforge3/bin/python; export PYTHONPATH=../py
$P crowd8.py > crowd.log 2>&1; [ "$1" = all ] && $P geo8.py > geo8.log 2>&1; $P prep8.py bowls tubes > prep8.log 2>&1; $P relief8.py > relief.log 2>&1; $P fixmix.py >> relief.log 2>&1; echo done >> relief.log
