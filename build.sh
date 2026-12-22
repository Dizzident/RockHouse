#!/usr/bin/env bash
# Rebuild everything from params.yaml.   ./build.sh          drawings, calculations, 3D files, tests
#                                        ./build.sh render   also the stills and the walkthrough video (GPU, hours)
set -euo pipefail; cd "$(dirname "$0")"
B="blender -b --python-exit-code 1"
uv sync -q
uv run python -m rockhouse.scene > /dev/null
uv run python -m rockhouse.stone > /dev/null
uv run python -m rockhouse.textures
$B -P blender/build_scene.py > out/build.log 2>&1
[ "${1:-}" = render ] && { $B out/rockhouse.blend -P blender/stills.py -- 100 256 exterior_south >> out/build.log 2>&1; $B -P blender/build_scene.py >> out/build.log 2>&1; $B out/rockhouse.blend -P blender/stills.py -- 100 256 >> out/build.log 2>&1; }
$B out/rockhouse.blend -P blender/export_viewer.py >> out/build.log 2>&1
uv run python -m rockhouse.bill out/v2/bill.json      # the drawings and the report read it
uv run python -m rockhouse.drawings.build
uv run python -m rockhouse.report
uv run python -m rockhouse.audit || echo "audit: errors to fix, see out/audit.md"
uv run pytest -q
[ "${1:-}" = render ] && { $B out/rockhouse.blend -P blender/walkthrough.py -- --spp 64 >> out/build.log 2>&1; python3 blender/assemble.py; }
echo done
