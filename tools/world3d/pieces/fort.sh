#!/bin/bash
# Models, bakes and imports the pieces of fort.py that have changed, and writes them down for the game.   bash tools/world3d/pieces/fort.sh [--only=rim,foot]
cd "$(dirname "$0")/../../.." || exit 1; eval "$(w3 env)"; B=build/world3d/pieces/fort; mkdir -p "$B"
"$BLENDER" -b --python tools/world3d/pieces/fort.py -- --plain "$@" 2>&1 | grep -E "^FORT|Error|error|line [0-9]" | cut -c1-1500
[ "${PIPESTATUS[0]}" = 0 ] || exit 1
for n in 0 1 2 3; do
  "$BLENDER" -b "$B/fort_$n.blend" --python tools/world3d/bake_piece.py -- assets/world3d/pieces --spp=48 >"$B/bake_$n.log" 2>&1 &
done
wait
echo "BAKED $(cat "$B"/bake_?.log | grep -c ^PIECE)"; grep -hE "Error|Traceback" "$B"/bake_?.log | head
timeout 300 "$GODOT" --headless --path . --import >"$B/import.log" 2>&1
timeout 120 "$GODOT" --headless --path . --script res://tools/world3d/pieces/fort_numbers.gd 2>&1 | grep -E "^NUMBERS|ERROR|rror"
git checkout -q -- project.godot tools/blender/__pycache__ 2>/dev/null
