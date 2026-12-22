#!/bin/sh
# every case, NP (4) at a time -> out/roof_water/*.json, all.log
cd "$(dirname "$0")/../.."; export OMP_NUM_THREADS=1
{ for o in A A2 B; do echo "corner $o leak CELL=0.09375 TAG=_fine"; echo "field $o leak X=1"; done
  for z in ridge verge hallstep stack eave; do echo "$z A leak X=1"; done; echo "eave B leak X=1"
  for o in A B; do echo "field $o ice X=1"; echo "eave $o ice X=1"; for r in 8.7 25; do for s in 1 0.1; do echo "field $o age RATE=$r SHELTER=$s TAG=_${r}_$s"; done; done; done; } |
 xargs -P ${NP:-4} -L 1 sh -c 'z=$0; o=$1; w=$2; shift; shift; env "$@" timeout 1500 uv run python concepts/roof_water/water.py $z $o $w 2>&1 | tail -n 3'
