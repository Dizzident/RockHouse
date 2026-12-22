#!/bin/sh
# the house as built since 2026-12-22 (option H, all-stone roof): every leak, ice and wear case, and the glass boards -> out/roof_water/*_H*.json, boards.json
cd "$(dirname "$0")/../.."; export OMP_NUM_THREADS=1; PY=${PY:-.venv/bin/python}
{ echo "field age RATE=8.7 SHELTER=0.1 TAG=_8.7_0.1"; echo "field age RATE=25 SHELTER=0.1 TAG=_25_0.1"; echo "field age RATE=8.7 SHELTER=1 TAG=_8.7_1"; for z in field ridge verge hallstep stack eave; do echo "$z leak X=1"; done; echo "corner leak CELL=0.09375 TAG=_fine"; for z in field eave; do echo "$z ice X=1"; done; echo "boards"; } |
 xargs -P ${NP:-4} -L 1 sh -c 'if [ $0 = boards ]; then '$PY' concepts/roof_water/boards.py; else z=$0; w=$1; shift; env "$@" timeout 1500 '$PY' concepts/roof_water/water.py $z H $w; fi 2>&1 | tail -n 3'
