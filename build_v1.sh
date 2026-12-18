#!/usr/bin/env bash
# Builds the frozen v1 house (git tag v1) to stand beside v2 in the game, V1_DX ft east (landscape/world.py).
# out/house_v1 is a checkout of the tag; its own out/ gets v1's model, loose stones and light bake. setup.sh runs this; RH_V1=0 leaves v1 out.
# Steps already done are skipped. The final light bake takes about 50 minutes on the GPU; QUALITY=draft about 5.
set -euo pipefail; cd "$(dirname "$0")"; R=$PWD; W=out/house_v1; B="blender -b --python-exit-code 1"
[ -e $W/.git ] || git worktree add --detach $W v1
cd $W; mkdir -p out; [ -e out/textures_photo ] || ln -s "$R/out/textures_photo" out/textures_photo       # the photo scans are the same in v1 and v2
uv sync -q
[ -e out/viewer/layout.json ] || { uv run python -m rockhouse.scene > /dev/null; uv run python -m rockhouse.stone > /dev/null; uv run python -m rockhouse.textures
  $B -P blender/build_scene.py > out/build.log 2>&1; $B out/rockhouse.blend -P blender/export_viewer.py >> out/build.log 2>&1; }
[ -e out/pieces/pieces.json ] || uv run python -m rockhouse.pieces
[ -e out/lightmaps/ready.json ] || $B out/rockhouse.blend -P blender/bake_light.py -- --quality "${QUALITY:-final}" --work out/lightmaps/work > out/bake.log 2>&1
echo "v1 ready in $W/out"
