#!/bin/bash
# One fitting iteration, saved under its own tag so every round is kept.
# usage: bash tools/blender/female_hero/iterate.sh <tag> [fit_mesh args...]
# Writes build/mockups/female_hero/iter_<tag>_{front,side,back,iso}.png, iter_<tag>_board.png
set -e
cd /a/IdleRealm
TAG="$1"; shift
B="A:/Tools/blender/blender.exe"
PY="A:/Tools/blender/5.3/python/bin/python.exe"
D=A:/IdleRealm/build/mockups/female_hero
G="A:/IdleRealm/reference_art/models/Female Hero.glb"
"$B" -b --python tools/blender/female_hero/fit_mesh.py -- $D/pieces_split.blend "$G" $D/fitmesh_split.glb "$@" 2>&1 | grep -E "^FIT|^layer|Error|Traceback" || true
"$B" -b --python tools/blender/female_hero/voxelise_outfit.py -- $D/fitmesh_split.glb "$G" f500 fm500 2>&1 | grep -E "^grid|Error" || true
"$PY" -I tools/blender/female_hero/dress.py f500 fm500 fm --nofit 2>&1 | grep -E "hidden|tucked|garment voxels" || true
KIT_ART_SCALE=2 "$B" -b --python tools/blender/female_hero/render_dressed_f.py -- fm_skin fm dressed_fm 2>&1 | grep -iE "^Error|Traceback" || true
for v in front side back iso; do cp build/mockups/female_hero/dressed_fm_$v.png build/mockups/female_hero/iter_${TAG}_$v.png; done
"$B" -b --python tools/blender/female_hero/board_fit.py -- iter_${TAG} iter_${TAG}_board 2>&1 | grep -E "^saved|Error" || true
echo "ITERATION $TAG DONE"
