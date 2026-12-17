#!/usr/bin/env bash
# Build the RockHouse walk-through project from Epic's VR template.   usage: unreal/setup.sh /path/to/UnrealEngine
# Epic's template files are copied from your own engine install and are git-ignored; this repo holds only our overlay.
set -euo pipefail
UE=${1:?give the engine folder, the one that contains Engine/ and Templates/}; HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(dirname "$HERE"); P="$HERE/RockHouse"; U="$P/RockHouse.uproject"
[ -f "$ROOT/out/viewer/house.glb" ] || { echo "run ./build.sh first: out/viewer is missing"; exit 1; }
T="$UE/Templates/TP_VirtualRealityBP"; [ -d "$T" ] || { echo "VR template not found at $T (install the engine's Templates and Feature Packs)"; exit 1; }
if [ ! -d "$P" ]; then mkdir -p "$P"; cp -r "$T/Content" "$T/Config" "$P/"; cp "$T"/*.uproject "$U"; fi
# the template's map and input assets may live in a shared content pack instead
[ -d "$P/Content/VRTemplate" ] || { S=$(find "$UE/Templates" -type d -name VRTemplate -path "*Content*" | head -1); [ -n "$S" ] && cp -r "$S" "$P/Content/"; }
cp -r "$HERE/overlay/." "$P/"
python3 - "$U" "$P/Config/DefaultEngine.ini" "$P/Config/DefaultGame.ini" <<'PY'
import json, sys, pathlib
u, e, g = map(pathlib.Path, sys.argv[1:]); d = json.loads(u.read_text(encoding="utf-8-sig"))
d["Modules"] = [dict(Name="RockHouse", Type="Runtime", LoadingPhase="Default")]; have = {p["Name"]: p for p in d.setdefault("Plugins", [])}
for n in ("OpenXR", "PythonScriptPlugin", "EditorScriptingUtilities"):
    if n in have: have[n]["Enabled"] = True
    else: d["Plugins"].append(dict(Name=n, Enabled=True))
u.write_text(json.dumps(d, indent=1)); tag = "; --- RockHouse ---"; t = e.read_text(encoding="utf-8-sig")
if tag not in t: e.write_text(t + f"\n{tag}\n[/Script/EngineSettings.GameMapsSettings]\nGameDefaultMap=/Game/RockHouse/RockHouse\nEditorStartupMap=/Game/RockHouse/RockHouse\nGlobalDefaultGameMode=/Script/RockHouse.RockHouseGameMode\n")
PY
echo "== compiling"; "$UE/Engine/Build/BatchFiles/Linux/Build.sh" RockHouseEditor Linux Development -project="$U" -waitmutex
echo "== importing the house"; "$UE/Engine/Binaries/Linux/UnrealEditor" "$U" -ExecutePythonScript="$P/Scripts/import_house.py" -RockHouseData="$ROOT/out/viewer" -unattended -nosplash
echo; echo "Desktop:  $UE/Engine/Binaries/Linux/UnrealEditor $U -game -windowed -ResX=1920 -ResY=1080"; echo "VR:       start SteamVR, then the same line with  -vr"
