#!/usr/bin/env bash
# Tier-3 render of the building kit (Git Bash, from the project root).
#
# v1 (14.11 kit, kit_catalog.py):
#   bash tools/blender/kit_render_all.sh [out_dir] [log] [samples] [sheet ...]
# v2 (kit2_families.CATALOG, 1.5x sheets + <sheet>_glow overlays, assets/rendered/buildings2/):
#   bash tools/blender/kit_render_all.sh --v2 [log_dir] [samples] [batch ...]
#   batches b01..b14 below (each one Blender run per sheet, ~15 min or less, own log file <log_dir>/<batch>.log);
#   no batch names = all 14. Run it in the background; grep the logs for EMPTY / ALIAS MISSING / Error / saved.
#   Afterwards: python tools/blender/kit_imports.py --v2   (lossy WebP imports), then tools/check.ps1.
# v3 (kit3_render.py: density a, 2.0x, Cycles lit, approach C + <sheet>_glow + <sheet>_shadow, assets/rendered/buildings3/):
#   bash tools/blender/kit_render_all.sh --v3 [log_dir] [samples] [batch ...]
#   batches c01..c18 below (one Blender run per sheet, <= ~15 min each, own log <log_dir>/<batch>.log; per-piece
#   times in build/kit3_work/<sheet>_times.json). No batch names = all 18. The G9 pilot is
#   c01 c02 c03 c04. Afterwards: python tools/blender/kit_imports.py --v3, then tools/check.ps1.
if [ "$1" = "--v3" ]; then
  shift
  LOGDIR=${1:-build/kit3_batch_logs}
  SAMPLES=${2:-48}
  shift 2 2>/dev/null
  OUT=A:/IdleRealm/assets/rendered/buildings3
  declare -A B=(
    [c01]="walls_common" [c02]="roofs_common" [c03]="props" [c04]="greenery dressing"
    [c05]="walls_slum" [c06]="walls_farm" [c07]="walls_wealthy" [c08]="walls_civic" [c09]="walls_castle"
    [c10]="roofs_slum" [c11]="roofs_wealthy" [c12]="roofs_civic" [c13]="roofs_castle" [c14]="roofs_farm"
    [c15]="furniture" [c16]="terrain" [c17]="fort" [c18]="docks_farm"
    [c19]="dungeon_stone" [c20]="dungeon_props" [c21]="cemetery" [c22]="camp"
  )
  BATCHES=${*:-c01 c02 c03 c04 c05 c06 c07 c08 c09 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22}
  BLENDER=/a/Tools/blender/blender.exe
  mkdir -p "$LOGDIR" "$OUT"
  start=$(date +%s)
  for b in $BATCHES; do
    LOG="$LOGDIR/$b.log"
    : > "$LOG"
    t=$(date +%s)
    for s in ${B[$b]}; do
      echo "== $s" >> "$LOG"
      "$BLENDER" -b --python tools/blender/kit3_render.py -- "$s" "$OUT" --samples="$SAMPLES" 2>&1         | grep -E "Error|Traceback|EMPTY|ALIAS MISSING|PIECE ERROR|saved|^piece|line [0-9]+, in" | grep -v HIPEW >> "$LOG"
    done
    echo "   $b took $(( $(date +%s) - t ))s" >> "$LOG"
    echo "$b $(( $(date +%s) - t ))s" >> "$LOGDIR/summary.log"
  done
  echo "ALL DONE in $(( $(date +%s) - start ))s" >> "$LOGDIR/summary.log"
  exit 0
fi
if [ "$1" = "--v2" ]; then
  shift
  LOGDIR=${1:-build/kit2_batch_logs}
  SAMPLES=${2:-32}
  shift 2 2>/dev/null
  OUT=A:/IdleRealm/assets/rendered/buildings2
  declare -A B=(
    [b01]="walls_slum walls_farm"
    [b02]="walls_common walls_wealthy"
    [b03]="walls_civic walls_castle"
    [b04]="roofs_slum"
    [b05]="roofs_common"
    [b06]="roofs_wealthy"
    [b07]="roofs_civic"
    [b08]="roofs_castle"
    [b09]="roofs_farm"
    [b10]="furniture"
    [b11]="props"
    [b12]="terrain dressing greenery"
    [b13]="fort"
    [b14]="docks_farm"
  )
  BATCHES=${*:-b01 b02 b03 b04 b05 b06 b07 b08 b09 b10 b11 b12 b13 b14}
  BLENDER=/a/Tools/blender/blender.exe
  mkdir -p "$LOGDIR" "$OUT"
  start=$(date +%s)
  for b in $BATCHES; do
    LOG="$LOGDIR/$b.log"
    : > "$LOG"
    t=$(date +%s)
    for s in ${B[$b]}; do
      echo "== $s" >> "$LOG"
      "$BLENDER" -b --python tools/blender/kit2_render.py -- "$s" "$OUT" --samples="$SAMPLES" 2>&1 \
        | grep -E "Error|Traceback|EMPTY|ALIAS MISSING|saved|line [0-9]+, in" | grep -v HIPEW >> "$LOG"
    done
    echo "   $b took $(( $(date +%s) - t ))s" >> "$LOG"
    echo "$b $(( $(date +%s) - t ))s" >> "$LOGDIR/summary.log"
  done
  echo "ALL DONE in $(( $(date +%s) - start ))s" >> "$LOGDIR/summary.log"
  exit 0
fi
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
