#!/usr/bin/env bash
# Make the playable house from a fresh clone:  ./setup.sh [engine folder]
# Needs an NVIDIA RTX or similar card, Blender 5.x, uv and about 10 GB of disk. Fetches CC0 scans. No window opens.
# Steps already done are skipped; delete the folder named in a step to redo it. RH_STAGES=level rebuilds part of the Unreal content.
set -euo pipefail; HERE=$(cd "$(dirname "$0")" && pwd); cd "$HERE/../.."; export UE_ROOT=${1:-${UE_ROOT:-/games/Projects/UnrealEngine/UE_5.9}} XR_RUNTIME_JSON=/dev/null
step() { [ -e "$1" ] && { echo "have $1"; return; }; echo "== making $1"; shift; "$@"; }
B="blender -b --python-exit-code 1"; mkdir -p out
[ -e out/viewer/house.glb ] || ./build.sh
step out/textures_photo/P_soapstone.jpg uv run python -m rockhouse.photo_textures                   # the 4K scans and the heater's soapstone (2026-12-20)
step out/landscape/placement.json landscape/build.sh
step out/sounds uv run python "$HERE/Scripts/sounds.py"
uv run python -m rockhouse.pieces --if-stale                                                   # remade whenever the house changes: in ray traced mode the game shows them as the skin
step out/look/agx_lut.exr $B -P "$HERE/Scripts/look_lut.py"                                 # Blender's AgX look as a grading LUT
step out/lightmaps/ready.json $B out/rockhouse.blend -P blender/bake_light.py -- --quality "${QUALITY:-final}" --work out/lightmaps/work      # final: about 50 minutes; QUALITY=draft: about 5
[ "${RH_V1:-1}" = 0 ] || step out/house_v1/out/lightmaps/ready.json ./build_v1.sh                # the original v1 beside it, from git tag v1: about the same again
[ "${RH_V3:-1}" = 0 ] || ./build_v3.sh                                                        # v3, the smaller house, west of v2
[ "${RH_V3:-1}" = 0 ] || [ "${RH_V4:-1}" = 0 ] || ./build_v3.sh v4                           # v4, v3 with plainer finishes, in v3's place
"$HERE/build.sh" "$UE_ROOT"
LOG=$HERE/Saved/Logs/setup.log; mkdir -p "${LOG%/*}"
"$UE_ROOT/Engine/Binaries/Linux/UnrealEditor" "$HERE/RockHouse.uproject" -ExecutePythonScript="$HERE/Scripts/build_world.py" -RenderOffscreen -unattended -nosplash -nosound > "$LOG" 2>&1 || true
grep -q "RH done" "$LOG" || { grep "Error" "$LOG" | tail -20; echo "The import failed. Full log: $LOG"; exit 1; }
echo "Ready. Play with: $HERE/play.sh"
