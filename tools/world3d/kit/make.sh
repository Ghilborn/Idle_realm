#!/bin/bash
# Models, bakes and imports the pieces of tools/world3d/kit/houses.py that have changed. Stop it and start it again as you like:
# a piece that is baked is not baked again.     bash tools/world3d/kit/make.sh [--only=slate,timber_window]
cd "$(dirname "$0")/../../.."; eval "$(w3 env)"; B=build/world3d/kit; J=4; mkdir -p $B
marks() { python3 - <<'E'
import json, os, re
B = 'build/world3d/kit/'
marks = json.load(open(B + 'baked.json')) if os.path.isfile(B + 'baked.json') else {}
n = 0
for k in range(8):
    if os.path.isfile(B + 'houses_%d.json' % k) and os.path.isfile(B + 'bake_%d.log' % k):
        want, log = json.load(open(B + 'houses_%d.json' % k)), open(B + 'bake_%d.log' % k).read()
        for i in re.findall(r'^PIECE (\S+)', log, re.M):
            if i in want:
                n += marks.get(i) != want[i]
                marks[i] = want[i]
json.dump(marks, open(B + 'baked.json', 'w'), indent=0, sort_keys=True)
print('BAKED', n)
E
}
marks  # (what an earlier run that was stopped had finished)
rm -f $B/bake_*.log
"$BLENDER" -b --python tools/world3d/kit/houses.py -- --plain --jobs=$J "$@" 2>&1 | grep -E "^HOUSES|Error|error|line [0-9]"
for n in $(seq 0 $((J - 1))); do
  [ -f $B/houses_$n.blend ] || continue
  "$BLENDER" -b $B/houses_$n.blend --python tools/world3d/bake_piece.py -- assets/world3d/kit --spp=48 >$B/bake_$n.log 2>&1 &
done
wait
marks
"$GODOT" --headless --path . --import >$B/import.log 2>&1; git checkout -q -- project.godot 2>/dev/null
echo "MADE $(ls assets/world3d/kit/*.glb | wc -l) models, $(cat assets/world3d/kit/*.glb | wc -c) bytes"
