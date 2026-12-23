#!/bin/sh
# missing stones (3 s each, then 8 s for those still moving), the last what-if houses, and three of the strongest earthquakes again with fallen stones let go
cd "$(dirname "$0")/../.."; export OMP_NUM_THREADS=1; P=.venv/bin/python; W=concepts/whole_house; O=out/whole_house
$P $W/missing.py 0 of 2 > $O/m0.log 2>&1 & $P $W/missing.py 1 of 2 > $O/m1.log 2>&1 & wait
$P $W/missing.py 0 of 2 long > $O/ml0.log 2>&1 & $P $W/missing.py 1 of 2 long > $O/ml1.log 2>&1 & wait
$P $W/whatif.py 1 of 2 60 1 6 45 > $O/w1b.log 2>&1 & (echo "2 .6 7"; echo "3 .6 7"; echo "1 .5 3.5") | while read a; do $P $W/quake.py $a; done > $O/quake/again.jsonl 2>&1 & wait
