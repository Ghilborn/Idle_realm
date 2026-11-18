#!/bin/bash
# Converts finished horse sheets (build/horse_sheets/h_<breed>_<coat>.png) into game layers
# (assets/rendered/layers/horse_<breed>_<coat>.*). Run again for any new sheets.
cd "$(dirname "$0")/.."
mkdir -p build/horse_layers
for s in build/horse_sheets/h_*.png; do
  n=$(basename "$s" .png); n=${n#h_}
  [ -f "assets/rendered/layers/horse_$n.json" ] && [ "assets/rendered/layers/horse_$n.json" -nt "$s" ] && continue
  A:/Tools/blender/blender.exe -b --python tools/blender/sheet_to_layer.py -- "A:/IdleRealm/$s" A:/IdleRealm/build/horse_layers "horse_$n" 384 192 294 stand:0:1,walk:1:6 > /dev/null 2>&1
  cp build/horse_layers/horse_$n.png build/horse_layers/horse_$n.json assets/rendered/layers/
  echo "converted horse_$n"
done
