#!/bin/bash
# usage: pitem.sh <item> <tag> [mode]  (cached DP rows; check or gif)
cd /a/IdleRealm; . build/d0/env_pole.sh; export TW_ITEM=$1 TW_TAG=$2
for sx in Female Male; do l=$(echo $sx | tr A-Z a-z)
 A:/Tools/blender/blender.exe -b --python tools/blender/meshy_anim/tool_work.py -- "reference_art/characters/Meshy/Outputs/$sx Hero/Rigged $sx with Animations.glb" build/anim_review3/$l chop ${3:-check} > build/d0/pole_${1}_${l}.log 2>&1 &
done; wait; echo ITEMDONE
