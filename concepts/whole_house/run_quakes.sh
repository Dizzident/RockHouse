#!/bin/sh
# the earthquake set: five records at friction 0.6, three at 0.5 -> out/whole_house/quake/*.jsonl
cd "$(dirname "$0")/../.."; export OMP_NUM_THREADS=1; D=out/whole_house/quake
for q in 0 1 2 3 4; do echo "$q .6 1 2.1 3.5 5 7"; done > $D/list; for q in 0 1 2; do echo "$q .5 1 2.1 3.5"; done >> $D/list
xargs -P 2 -L 1 sh -c '.venv/bin/python concepts/whole_house/quake.py "$0" "$@" > out/whole_house/quake/r$0_mu$1.jsonl 2>&1' < $D/list
