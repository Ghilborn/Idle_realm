#!/bin/bash
# Build all four tiers of some weapons and picture them:  bash tools/blender/weapon_tiers/make.sh <out dir> dagger mace ...   (TIERS="1 3": only those)
# Four Blenders at a time. Pictures: <out dir>/<item>_front.png and _side.png.
B=${BLENDER:-/a/Tools/blender/blender.exe}; T=$(dirname "$0"); O=$1; shift
F='MADE|Error|Traceback|line [0-9]'
for i in "$@"; do for t in ${TIERS:-1 2 3 4}; do echo "$i $t"; done; done | xargs -P 4 -L 1 bash -c 'timeout 150 "$0" -b --factory-startup --python "$1/$3.py" -- "$2" $4 2>&1 | grep -E "MADE|Error:|Error [a-z]|Traceback|line [0-9]" | grep -v HIP' "$B" "$T" "$O"
for i in "$@"; do echo "$i front 0"; echo "$i side 90"; done | xargs -P 2 -L 1 bash -c 'timeout 100 "$0" -b --factory-startup --python "$1/show.py" -- "$2/$3_$4.png" "$2/$3_t1.glb" "$2/$3_t2.glb" "$2/$3_t3.glb" "$2/$3_t4.glb" --turn=$5 2>&1 | grep -E "Error|Traceback|line [0-9]"' "$B" "$T" "$O"
true
