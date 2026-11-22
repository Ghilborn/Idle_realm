n=$1; shift
D=A:/IdleRealm/build/mockups/char_vox60
B=/a/Tools/blender/blender.exe
for z in 1 3 6; do $B -b --python tools/blender/hero_vox_hand60.py -- $D/t$z.png --zoom=$z --samples=16 "$@" 2>&1 | grep -E "voxels=|Traceback|Error:|line [0-9]+, in"; done
$B -b --python C:/Users/Rioht/AppData/Local/Temp/claude/81806673a6cc5b8f/178a7104-f44e-43f0-9ea9-7726ed312459/scratchpad/comp.py -- A:/IdleRealm/reference_art/characters/hero_voxel_mage_reference.png $D/t3.png $D/t1.png $D/t6.png $D/round_$n.png 2>&1 | grep -E "^ok|Error|Trace"
