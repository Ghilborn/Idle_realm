#!/usr/bin/env bash
# Tier-3 render of the whole 14.11 building kit (Git Bash, from the project root):
#   bash tools/blender/kit_render_all.sh [out_dir] [log] [samples] [sheet ...]
# Renders every sheet of kit_catalog.py into out_dir (default assets/rendered/buildings), logging
# only progress, warnings and errors. Run it in the background; grep the log for EMPTY / CLIPPED /
# Error / saved.
OUT=${1:-A:/IdleRealm/assets/rendered/buildings}
LOG=${2:-kit_render.log}
SAMPLES=${3:-32}
shift 3 2>/dev/null
SHEETS=${*:-walls_slum walls_common walls_wealthy walls_civic walls_castle roofs_slum roofs_common roofs_wealthy roofs_civic roofs_castle furniture props terrain fort docks_farm}
BLENDER=/a/Tools/blender/blender.exe
: > "$LOG"
start=$(date +%s)
for s in $SHEETS; do
  t=$(date +%s)
  echo "== $s" >> "$LOG"
  "$BLENDER" -b --python tools/blender/kit_render.py -- "$s" "$OUT" --samples="$SAMPLES" 2>&1 \
    | grep -E "Error|Traceback|EMPTY|CLIPPED|saved|line [0-9]+, in" | grep -v HIPEW >> "$LOG"
  echo "   $s took $(( $(date +%s) - t ))s" >> "$LOG"
done
echo "ALL DONE in $(( $(date +%s) - start ))s" >> "$LOG"
