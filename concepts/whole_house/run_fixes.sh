#!/bin/sh
# the four stone fixes (params stone_fixes) through all four analyses again, then the cracked house. Four at a time on the GPU.
cd "$(dirname "$0")/../.."; export OMP_NUM_THREADS=1 WH_OUT=${WH_OUT:-$PWD/out/whole_house/fixed}; W=.venv/bin/python\ concepts/whole_house; O=$WH_OUT; mkdir -p $O/quake
$W/geometry.py > $O/geo.log 2>&1
$W/imperfect.py .6 0 0 > $O/imperfect_0.jsonl 2>&1 & (echo "import sys; sys.path.insert(0,'concepts/whole_house'); import sim; sim.settled(.6); sim.settled(.5)" | .venv/bin/python -) > $O/settle.log 2>&1 & wait
{ for s in 1 2 3; do echo "$W/imperfect.py .6 $s 3.2:.4 3.2:.8 .8 1.6 3.2 > $O/imperfect_$s.jsonl"; done
  echo "$W/quake.py 0 .6 1 2.1 3.5 5 7 > $O/quake/r0_mu.6.jsonl"; for k in 0 1 2 3; do echo "$W/missing.py $k of 4 > $O/m$k.log"; done
  for q in 1 2 3 4; do echo "$W/quake.py $q .6 1 2.1 3.5 5 7 > $O/quake/r${q}_mu.6.jsonl"; done; for q in 0 1 2; do echo "$W/quake.py $q .5 1 2.1 3.5 > $O/quake/r${q}_mu.5.jsonl"; done
  for k in 0 1 2 3; do echo "$W/whatif.py $k of 4 60 > $O/w$k.log"; done; } > $O/jobs
xargs -P 4 -I{} sh -c '{} 2>&1' < $O/jobs
# broken stones: at rest, then in the 1-in-10,000-year shaking and past it
$W/cracked.py > $O/crack.log 2>&1; mkdir -p $O/cracked/quake; cp -p $O/dem.so $O/cracked/
WH_CRACK=$O/crack.json WH_OUT=$O/cracked $W/geometry.py > $O/cracked/geo.log 2>&1
for a in "0 .6 2.1 5" "1 .5 2.1 3.5"; do set -- $a; WH_OUT=$O/cracked $W/quake.py $a > $O/cracked/quake/r$1_mu$2.jsonl 2>&1 & done; wait
