#!/bin/bash
# usage: gridcmp.sh view x0 x1 z0 z1 name [S]
R=$(cd "$(dirname "$0")/../../.." && pwd)
A:/Tools/blender/5.3/python/bin/python.exe "$R/tools/blender/beach_enemies/gridcmp.py" model "$@" 2>&1 | tail -3
python "$R/tools/blender/beach_enemies/gridcmp.py" compose "$@"
