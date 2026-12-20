#!/bin/bash
# batch_voxel.sh: voxelise and render the owner's KEPT pieces (docs/plans/piece_manifest.json) for ONE sex, in lanes.
#
#   bash tools/blender/char_pipeline/batch_voxel.sh <female|male> [--dry] [--lanes=3] [--only=outfit,outfit] [--status]
#
# --dry     write build/batch/<sex>_lane<k>.tsv and print the job counts; start nothing
# --status  show per lane the last log lines and the number of finished/skipped jobs
# Starts N (at most 3) background lane runners; each works through its job file (batch_plan.py: one source outfit at a
# time: voxel invocations, then its render runs). RESUMABLE: a job whose skip-test holds is skipped, so after an
# interruption simply start it again. A job that fails is logged as FAIL and the lane goes on. Logs:
#   build/logs/batch/<sex>_lane<k>.log (one line per job), build/logs/batch/<sex>_<job>.log (the Blender output).
# Stop: the pids are in build/logs/batch/<sex>.pids (kill those, then the Blender child of each lane if one is running).
# Not part of the batch: weapon layers, the four other weapon classes, the relaxed stands for them (handover 8.3 steps 1-2).
# Needs: ~3 free Blender slots (16 GB RAM), the GPU; sheets land in assets/rendered/layers (then: Godot --import,
# python tools/blender/char_pipeline/meshy_imports.py, Godot --import again).
SEX=${1:?usage: batch_voxel.sh <female|male> [--dry] [--lanes=3] [--only=a,b] [--status]}; shift
LANES=3; DRY=0; STATUS=0; ONLY=""
for x in "$@"; do case $x in --dry) DRY=1;; --status) STATUS=1;; --lanes=*) LANES=${x#--lanes=};; --only=*) ONLY=${x#--only=};; esac; done
cd /a/IdleRealm || exit 1
LOG=build/logs/batch; mkdir -p $LOG build/batch
if [ $STATUS = 1 ]; then
  for k in 1 2 3; do echo "== lane $k"; tail -n 3 $LOG/${SEX}_lane$k.log 2>/dev/null; echo "   ok/skip/FAIL: $(grep -c ' OK ' $LOG/${SEX}_lane$k.log 2>/dev/null)/$(grep -c ' SKIP ' $LOG/${SEX}_lane$k.log 2>/dev/null)/$(grep -c ' FAIL ' $LOG/${SEX}_lane$k.log 2>/dev/null)"; done; exit 0
fi
python tools/blender/char_pipeline/batch_plan.py $SEX --lanes=$LANES ${ONLY:+--only=$ONLY} || exit 1
[ $DRY = 1 ] && exit 0
lane() {   # $1 = job file, $2 = lane log
  while IFS=$'\t' read -r tag test cmd; do
    if eval "$test"; then echo "$(date +%T) SKIP $tag" >> "$2"; continue; fi
    echo "$(date +%T) START $tag" >> "$2"
    t0=$(date +%s)
    ( eval "$cmd" ) > "$LOG/${SEX}_$tag.log" 2>&1
    rc=$?
    if [ $rc = 0 ]; then echo "$(date +%T) OK $tag $(( $(date +%s) - t0 ))s" >> "$2"
    else echo "$(date +%T) FAIL $tag rc=$rc" >> "$2"; fi
  done < "$1"
  echo "$(date +%T) LANE DONE" >> "$2"
}
: > $LOG/$SEX.pids
for k in $(seq 1 $LANES); do
  lane build/batch/${SEX}_lane$k.tsv $LOG/${SEX}_lane$k.log &
  echo $! >> $LOG/$SEX.pids
done
echo "started $LANES lanes for $SEX, pids: $(tr '\n' ' ' < $LOG/$SEX.pids); watch: bash tools/blender/char_pipeline/batch_voxel.sh $SEX --status"
wait
