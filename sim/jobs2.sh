#!/bin/bash
# step 2 runs on a many-core machine: jobs2.sh PYTHON CORES
cd "$(dirname "$0")"; PY=$1; mkdir -p run2; gcc -O3 -march=native -o bd bd.c -lm; rm -f run2/list
for phi in 0.05 0.10 0.20 0.30; do $PY make_input.py mono $phi 800 run2/m$phi.txt >/dev/null; for s in 1 2 3 4; do
 echo "./bd run2/m$phi.txt $s 0.000078125 2.5 25 0.125 8 32 - > run2/mono_${phi}_0.025_$s.out" >> run2/list
 echo "./bd run2/m$phi.txt 1$s 0.00001953125 2.5 25 0.125 8 32 - > run2/mono_${phi}_0.0125_$s.out" >> run2/list; done; done
for v in A B; do for p in P PR PRF; do for s in 1 2 3 4 5 6; do $PY make_input.py hela $v $p 16 $s run2/h$v$p$s.txt >/dev/null
 echo "./bd run2/h$v$p$s.txt $s 0.00031523 2.5 25 0.125 20 80 - > run2/hela_${v}_${p}_0.05_$s.out" >> run2/list
 echo "./bd run2/h$v$p$s.txt 1$s 0.0000788075 2.5 25 0.125 20 80 - > run2/hela_${v}_${p}_0.025_$s.out" >> run2/list; done; done; done
nice -n 10 xargs -P $2 -I{} sh -c "{}" < run2/list; echo done > run2/DONE
