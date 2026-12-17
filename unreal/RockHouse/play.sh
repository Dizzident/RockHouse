#!/bin/sh
# ./play.sh            walk round on the monitor: live ray tracing, HDR
# ./play.sh vr         walk round in the headset (turn the Steam Frame on and connect it to this PC first)
# ./play.sh fast       monitor, with the headset's lighter rendering
# The monitor modes hide the VR runtime, or Unreal would start SteamVR for nothing.
# Add -nohdr to turn HDR off. UE_ROOT overrides the engine folder.
UE=${UE_ROOT:-/games/Projects/UnrealEngine/UE_5.9}; DIR=$(cd "$(dirname "$0")" && pwd); MODE=${1:-monitor}; [ $# -gt 0 ] && shift
# Unreal gives up if it has to start SteamVR itself: the headset links a few seconds too late. So start SteamVR and wait for the headset.
start_vr() {
	LOG=$HOME/.local/share/Steam/logs/vrserver.txt; N=0
	pgrep -x vrserver > /dev/null || { echo "Starting SteamVR..."; steam steam://rungameid/250820 > /dev/null 2>&1 & }
	until pgrep -x vrserver > /dev/null && pgrep -x vrcompositor > /dev/null; do
		sleep 1; N=$((N + 1)); [ $N = 20 ] && echo "Waiting for the headset. Turn it on and connect it to this PC."
		[ $N -ge 180 ] && { echo "No headset after three minutes. See $LOG"; exit 1; }
	done
	sleep 4
}
case $MODE in
	vr) start_vr; set -- -vr "$@" ;;
	monitor) export XR_RUNTIME_JSON=/dev/null; set -- -nohmd -CustomConfig=Monitor -fullscreen "$@"; case "$*" in *-nohdr*) ;; *) set -- -hdr "$@" ;; esac ;;
	fast) export XR_RUNTIME_JSON=/dev/null; set -- -nohmd -fullscreen "$@" ;;
	*) sed -n '2,5p' "$0"; exit 1 ;;
esac
exec "$UE/Engine/Binaries/Linux/UnrealEditor" "$DIR/RockHouse.uproject" -game -nosplash "$@"
