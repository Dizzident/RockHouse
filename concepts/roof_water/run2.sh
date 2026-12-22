#!/bin/sh
# the candidate fixes: A2 (gutter 1 in) and D (A2 plus one loose strip behind the lap)
cd "$(dirname "$0")/../.."; export OMP_NUM_THREADS=1
{ echo "field D leak X=1"; echo "corner D leak CELL=0.09375 TAG=_fine"; for z in ridge eave verge hallstep stack; do echo "$z A2 leak X=1"; done; echo "eave D leak X=1"; echo "stack A leak X=1"
  for o in A A2 D; do echo "field $o ice X=1"; done; for o in A2 D; do for r in 8.7 25; do echo "field $o age RATE=$r SHELTER=0.1 TAG=_${r}_0.1"; done; done; echo "field A2 age RATE=8.7 SHELTER=1 TAG=_8.7_1"; echo "field D age RATE=8.7 SHELTER=1 TAG=_8.7_1"; } |
 xargs -P ${NP:-4} -L 1 sh -c 'z=$0; o=$1; w=$2; shift; shift; env "$@" timeout 1500 uv run python concepts/roof_water/water.py $z $o $w 2>&1 | tail -n 3'
