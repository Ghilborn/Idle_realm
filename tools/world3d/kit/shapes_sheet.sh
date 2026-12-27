#!/bin/bash
# Pictures of a city's houses with their shapes (S2-34): see the top of shapes_sheet.gd.   OUT=/tmp/x bash tools/world3d/kit/shapes_sheet.sh 7/20:14 7/45,46:22
cd "$(dirname "$0")/../../.."; eval "$(tools/world3d/cloud/w3 env)"
timeout "${LIMIT:-170}" xvfb-run -a -s "-screen 0 2048x2048x24" "$GODOT" --path . --audio-driver Dummy --resolution "${SIZE:-1280x1280}" --script res://tools/world3d/kit/shapes_sheet.gd -- --out="${OUT:-/tmp/kit}" "$@" 2>&1 | grep --line-buffered -E "^SHOT|^HOUSE|^NOT BUILT|ERROR|shapes_sheet.gd|kit_house.gd|house_shapes.gd" | head -"${LINES_MAX:-60}" | cut -c1-700
