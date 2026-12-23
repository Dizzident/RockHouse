#!/bin/sh
# after the earthquakes: one stone missing (2 workers), then imperfect stones
cd "$(dirname "$0")/../.."; export OMP_NUM_THREADS=1; P=.venv/bin/python; W=concepts/whole_house
while pgrep -f run_quakes.sh > /dev/null; do sleep 10; done
$P $W/missing.py 0 of 2 > out/whole_house/m0.log 2>&1 & $P $W/missing.py 1 of 2 > out/whole_house/m1.log 2>&1 & wait
for s in 1 2 3; do echo .6 $s .8 1.6 3.2; done | xargs -P 2 -L 1 sh -c '.venv/bin/python concepts/whole_house/imperfect.py $0 "$@" > out/whole_house/imperfect_$1.jsonl 2>&1'
$P $W/imperfect.py .6 0 0 > out/whole_house/imperfect_0.jsonl 2>&1
# many houses in many earthquakes
$P $W/whatif.py 0 of 2 60 > out/whole_house/w0.log 2>&1 & $P $W/whatif.py 1 of 2 60 > out/whole_house/w1.log 2>&1 & wait
