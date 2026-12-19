#!/bin/bash
# run_outfit.sh <sex> <outfit>: place (twice when asked), fit, skin, rest render
cd /a/IdleRealm; B=/a/Tools/blender/blender.exe; T=tools/blender/char_pipeline; sx=$1; o=$2
out=$($B -b --factory-startup --python $T/auto_place.py -- $sx $o 2>&1 | grep -E "AUTO|Error|Traceback|line [0-9]")
echo "$out" | cut -c1-200
if echo "$out" | grep -q "AUTO RERUN"; then $B -b --factory-startup --python $T/auto_place.py -- $sx $o 2>&1 | grep -E "AUTO (OK|RERUN)|Error|Traceback"; fi
$B -b --factory-startup --python $T/fit_outfit.py -- $sx $o 2>&1 | grep -E "Error|Traceback|line [0-9]" | cut -c1-220
$B -b --factory-startup --python $T/skin_outfit.py -- $sx $o 2>&1 | grep -E "Error|Traceback|line [0-9]"
$B -b --factory-startup --python $T/anim_test.py -- $sx $o --clips=REST --at=0 --views=front,left,back,iso --res=420 2>&1 | grep -E "Error|Traceback"
echo "DONE $sx $o"
