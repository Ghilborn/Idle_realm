#!/bin/bash
# look.sh NAME ONLY x,h,z WIDE SIZE SPP
cd "$(git rev-parse --show-toplevel)"; eval "$(w3 env)"; export PYTHONDONTWRITEBYTECODE=1
$BLENDER -b build/world3d/villa_terrace/villa_terrace_front_look.blend --python tools/world3d/look.py -- /tmp/v6 --name=$1_ --only=$2 --at=$3 --wide=$4 --size=${5:-1000x1000} --spp=${6:-12} --bare 2>&1 | grep -E "LOOK|Error"
