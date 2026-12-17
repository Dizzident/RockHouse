#!/bin/sh
# Compile the project: ./build.sh [engine folder]
UE=${1:-${UE_ROOT:-/games/Projects/UnrealEngine/UE_5.9}}
exec "$UE/Engine/Build/BatchFiles/Linux/Build.sh" RockHouseEditor Linux Development -Project="$(cd "$(dirname "$0")" && pwd)/RockHouse.uproject" -WaitMutex -NoUBA -MaxParallelActions=8
