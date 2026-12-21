#!/bin/bash
# pilot_shots.sh: in-game frames (720x1280) of a Meshy layer stack beside today's hero.
# Usage: bash tools/blender/char_pipeline/pilot_shots.sh [layers] [weapon layer]
# Layers in GAME ORDER (A+B+D): body, feet, legs, chest, waist, hair, arms, hands, head. Frames: build/pilot_shots/{new,old}/
cd /a/IdleRealm
L=${1:-meshy_f_body,meshy_f_common_feet,meshy_f_common_legs,meshy_f_common_chest,meshy_f_common_waist,meshy_f_hair_loose_ponytail_on_common,meshy_f_arms,meshy_f_common_hands,meshy_f_common_head}
W=${2:-meshy_sword}
printf '[display]\nwindow/size/window_width_override=0\nwindow/size/window_height_override=0\n' > override.cfg
for k in new old; do
  rm -rf build/pilot_shots/$k; mkdir -p build/pilot_shots/$k
  extra=""; [ $k = new ] && extra="--layers=$L --weapon_layer=$W"
  timeout 600 C:/Godot/Godot_v4.7.2-stable_win64.exe --path . --resolution 720x1280 --write-movie A:/IdleRealm/build/pilot_shots/$k/f.png --fixed-fps 30 --quit-after 420 -- --seed=7 --female=1 --demo=heights --at=foot $extra > build/pilot_shots/$k.log 2>&1
  echo "$k: $(ls build/pilot_shots/$k | wc -l) frames, errors $(grep -cE 'SCRIPT ERROR|ERROR:' build/pilot_shots/$k.log)"
done
rm -f override.cfg
