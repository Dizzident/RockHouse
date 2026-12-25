#!/usr/bin/env bash
# Builds v3 (the house under C$10M, concepts/v3_house) to stand beside v2 in the game, at V3_DX ft (landscape/world.py), in out/house_v3:
# its model, viewer files and textures, its loose stones and its light bake. setup.sh runs this; RH_V3=0 leaves v3 out.
# V3=/path/to/another/checkout takes the v3 code from there.
# Steps already done are skipped; delete out/house_v3 (or the file a step makes) to redo. The final light bake takes about 50 minutes on a 16 GB GPU; QUALITY=draft about 5.
# ./build_v3.sh v4 builds v4 the same way in out/house_v4: v3's stones, plan, doors and lamps with plainer finishes (RH_FINISH=plain).
set -euo pipefail; cd "$(dirname "$0")"; R=$PWD; V3=${V3:-$R}; PY=$R/.venv/bin/python; export RH_MAIN=$R
case "${1:-v3}" in v3) N=v3; export RH_FINISH= ;; v4) N=v4; export RH_FINISH=plain ;; *) echo "usage: $0 [v3|v4]"; exit 1 ;; esac
D=$R/out/house_$N; export RH_OUT=$D
[ -e "$V3/concepts/v3_house/game.py" ] || { echo "no v3 code in $V3: set V3 to the checkout that has it"; exit 1; }
[ -e out/textures/noise.png ] || { echo "run ./build.sh first: v3 takes v2's textures"; exit 1; }
mkdir -p "$D"
[ -e "$D/viewer/layout.json" ] || "$PY" "$V3/concepts/v3_house/game.py" > "$D/build.log" 2>&1
"$PY" -c 'import json, hashlib, sys; J = json.load(open(sys.argv[1])); h = hashlib.sha1(); [h.update(n.encode() + b"\0" + open(sys.argv[2] + "/" + n, "rb").read() + b"\0") for n in J["source_files"]]; sys.exit(J["source"] != h.hexdigest())' \
    "$D/pieces/pieces.json" "$R/out" 2> /dev/null || "$PY" "$V3/concepts/v3_house/pieces.py"            # remade whenever the stones change
[ -e "$D/lightmaps/ready.json" ] || blender -b --python-exit-code 1 "$D/rockhouse_v3.blend" -P "$V3/blender/bake_light.py" -- --house "$D" --quality "${QUALITY:-final}" > "$D/bake.log" 2>&1
echo "$N ready in $D"
