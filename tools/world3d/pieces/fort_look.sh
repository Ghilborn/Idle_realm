#!/bin/bash
# Pictures of the city walls beside a castle house: see the top of fort_look.gd.   bash tools/world3d/pieces/fort_look.sh OUT.png --hour=14,22 --zoom=1
cd "$(dirname "$0")/../../.." || exit 1; eval "$(w3 env)"; OUT="$(realpath -m "$1")"; shift; mkdir -p "$(dirname "$OUT")"
timeout "${LIMIT:-240}" xvfb-run -a -s "-screen 0 2160x2160x24" "$GODOT" --path . --audio-driver Dummy --resolution "${SIZE:-1080x1920}" --script res://tools/world3d/pieces/fort_look.gd -- --out="$OUT" "$@" 2>&1 | grep -E "^SHOT|^triangles|rror|gd:" | head -20 | cut -c1-300
