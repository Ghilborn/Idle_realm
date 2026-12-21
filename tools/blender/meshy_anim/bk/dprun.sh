#!/bin/bash
# usage: dprun.sh <anim> <tag> [item]  -- parallel DP rows then the final check, both sexes
cd /a/IdleRealm
ANIM=$1; export TW_TAG=$2; [ -n "$3" ] && export TW_ITEM=$3
for sx in ${SX:-Female Male}; do l=$(echo $sx | tr A-Z a-z)
 for i in 0 1 2 3 4 5 6 7 8 9; do a=$((i*3)); b=$((a+2))
  TW_DPFRAMES=$a-$b A:/Tools/blender/blender.exe -b --python tools/blender/meshy_anim/tool_work.py -- "reference_art/characters/Meshy/Outputs/$sx Hero/Rigged $sx with Animations.glb" build/anim_review3/$l $ANIM check > build/d0/dp_${l}_$i.log 2>&1 &
 done
done
wait
for sx in ${SX:-Female Male}; do l=$(echo $sx | tr A-Z a-z)
 A:/Tools/blender/blender.exe -b --python tools/blender/meshy_anim/tool_work.py -- "reference_art/characters/Meshy/Outputs/$sx Hero/Rigged $sx with Animations.glb" build/anim_review3/$l $ANIM ${MODE:-check} > build/d0/${ANIM}_${l}_$TW_TAG.log 2>&1 &
done
wait
echo ALLDONE
