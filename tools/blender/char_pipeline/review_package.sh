#!/bin/bash
# review_package.sh <sex> <outfit>: approval package with the default hair -> build/outfit_review/package/
B=/a/Tools/blender/blender.exe; T=tools/blender/char_pipeline; cd /a/IdleRealm; mkdir -p build/outfit_review/package
if [ $1 = male ]; then HS=short; FR=3.1; else HS=loose_ponytail; FR=2.75; fi
L=build/outfit_review/package/_$1_$2.log
$B -b --factory-startup --python $T/anim_test.py -- $1 $2 --clips=REST --frames=1 --views=front,left,back --res=520 --frame=$FR,1.0 --hair=$HS > $L 2>&1
$B -b --factory-startup --python $T/anim_test.py -- $1 $2 --clips=Run_03 --frames=16 --views=front,left --res=360 --frame=2.4,0.95 --hair=$HS >> $L 2>&1
mkdir -p build/outfit_review/package/run16; W=art_src/characters/$1/working/preview
cp $W/anim_$2_Run_03_hair_$HS.png build/outfit_review/package/run16/$1_$2.png
$B -b --factory-startup --python $T/anim_test.py -- $1 $2 --frames=8 --views=front,left --res=300 --frame=2.4,0.95 --hair=$HS >> $L 2>&1
python tools/blender/char_pipeline/review_package_compose.py $1 $2 $HS
echo "PKG $1 $2 $(date +%H:%M) errors $(grep -cE 'Traceback|Error:' $L)"
