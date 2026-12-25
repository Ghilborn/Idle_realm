#!/bin/bash
# Counts the kit pieces of ten worlds, four at a time (a world that is counted already is left alone), then says which have no model.
#   bash tools/world3d/kit/ids.sh [--list] [--styles=timber,fieldstone]     SEEDS="1 2 3" changes the worlds
cd "$(dirname "$0")/../../.."; eval "$(w3 env)"; mkdir -p build/world3d/kit
for s in ${SEEDS:-1 2 3 4 5 6 7 8 9 12}; do
  [ -s build/world3d/kit/ids_$s.json ] || echo $s
done | xargs -r -P 4 -I{} "$GODOT" --headless --path . --script res://tools/world3d/kit/ids.gd -- --seed={} 2>&1 | grep -E "^IDS|ERROR|error" || true
"$GODOT" --headless --path . --script res://tools/world3d/kit/ids.gd -- --report "$@" 2>&1 | grep -v "^Godot\|^$"
