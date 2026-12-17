#!/usr/bin/env bash
# Regenerates everything in out/landscape/. Usage: landscape/build.sh [--previews]
set -euo pipefail
cd "$(dirname "$0")"
bl() { echo "== $1"; blender -b --python-exit-code 1 -P "$@" > "../out/landscape/_build/${1%.py}.log" 2>&1 || { tail -20 "../out/landscape/_build/${1%.py}.log"; exit 1; }; }
py() { echo "== $1"; uv run python "$@"; }
mkdir -p ../out/landscape/{_src,_build,textures,preview}
py fetch_assets.py            # CC0 scans, skipped when already on disk
py leafprep.py; bl cards.py; py cardpost.py; py bark.py; py seasons.py
py trees.py; py plants.py; bl rocks.py
py terrain.py; py hardscape.py; py placement.py
bl impostors.py; py imppost.py; py groundtex.py
py verify.py
if [[ "${1:-}" == --previews ]]; then bl sheet.py; bl preview.py -- window approach drive aerial gate lake path window:autumn approach:autumn drive:autumn aerial:autumn lake:autumn drive:snow approach:snow path:snow window:winter side:spring; fi
