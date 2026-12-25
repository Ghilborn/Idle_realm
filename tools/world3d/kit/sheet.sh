#!/bin/bash
# Pictures of the kit: see the top of sheet.gd.   bash tools/world3d/kit/sheet.sh house:timber/tailor:22 rows:12    SIZE=1280x1280 OUT=/tmp/kit
cd "$(dirname "$0")/../../.."; eval "$(w3 env)"
timeout ${LIMIT:-170} xvfb-run -a -s "-screen 0 2048x2048x24" "$GODOT" --path . --audio-driver Dummy --resolution ${SIZE:-1280x1280} --script res://tools/world3d/kit/sheet.gd -- --out=${OUT:-/tmp/kit} "$@" 2>&1 | grep -E "^SHOT|ERROR|triangles|^MODELS|no such|stand.gd|sheet.gd" | head -${LINES_MAX:-30} | cut -c1-600
