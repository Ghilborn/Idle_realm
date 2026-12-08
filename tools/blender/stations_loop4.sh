#!/bin/sh
# One look-and-fix pass: render a station piece and draw the lattice board against its reference.
# usage: tools/blender/stations_loop.sh <piece> <n>      -> build/stations_t2/<piece>_<n>.png
# refs and slab corners (reference px) are in tools/blender/stations_refs.json
cd "$(dirname "$0")/../.." || exit 1
P=$1; N=$2; export KIT3_S2=4
mkdir -p build/stations_t2/$P
rm -f build/stations_t2/$P/stations*
KIT3_RICH=1 KIT3_GV_DIV=3 KIT3_S2=4 KIT3_BEVEL=0.006 KIT3_AO_DIST=0.05 KIT3_GRAIN=44 KIT3_FIRE_CELL=0.035 KIT3_FIRE_LIFT=0.1 KIT3_FIRE_BOOST=2 KIT3_DAY_FIRE=1 "A:/Tools/blender/blender.exe" -b --python tools/blender/kit3_render.py -- stations build/stations_t2/$P --samples=24 --noshadow --only=$P 2>&1 | grep -E "Traceback|Error |PIECE|Time" | tail -3
python - "$P" "$N" <<'PY'
import json, subprocess, sys
p, n = sys.argv[1:3]
r = json.load(open("tools/blender/stations_refs.json"))[p]
if "bbox" in r:
    subprocess.run(["python", "tools/blender/stations_fit.py", f"build/stations_t2/{p}", f"build/stations_t2/{p}_{n}.png", p, r["ref"], r["bbox"]], check=True)
    sys.exit(0)
subprocess.run(["python", "tools/blender/stations_lattice.py", f"build/stations_t2/{p}", f"build/stations_t2/{p}_{n}.png", p, r["ref"], r["L"], r["B"], r["R"], f"cells={r['cells']}", f"off={r.get('off', 0)}"] + ([f"pts={r['pts']}"] if "pts" in r else []), check=True)
PY
