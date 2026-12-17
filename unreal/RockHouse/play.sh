#!/bin/sh
# ./play.sh            walk round on the monitor: live ray tracing, HDR
# ./play.sh vr         walk round in the headset (start SteamVR and connect the Steam Frame first)
# ./play.sh fast       monitor, with the headset's lighter rendering
# The monitor modes hide the VR runtime, or Unreal would start SteamVR for nothing.
# Add -nohdr to turn HDR off. UE_ROOT overrides the engine folder.
UE=${UE_ROOT:-/games/Projects/UnrealEngine/UE_5.9}; DIR=$(cd "$(dirname "$0")" && pwd); MODE=${1:-monitor}; [ $# -gt 0 ] && shift
case $MODE in
	vr) set -- -vr "$@" ;;
	monitor) export XR_RUNTIME_JSON=/dev/null; set -- -nohmd -CustomConfig=Monitor -fullscreen "$@"; case "$*" in *-nohdr*) ;; *) set -- -hdr "$@" ;; esac ;;
	fast) export XR_RUNTIME_JSON=/dev/null; set -- -nohmd -fullscreen "$@" ;;
	*) sed -n '2,5p' "$0"; exit 1 ;;
esac
exec "$UE/Engine/Binaries/Linux/UnrealEditor" "$DIR/RockHouse.uproject" -game -nosplash "$@"
