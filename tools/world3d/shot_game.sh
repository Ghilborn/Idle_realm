#!/bin/bash
# A picture of the RUNNING GAME in the 3D view, with its triangles and draws:
#   bash tools/world3d/shot_game.sh OUT.png --cell=-511,146 [--seed=1] [--hour=14] [--zoom=1] [--step=2] [more options]
#   --hour=14,22      several hours: OUT_h14.png, OUT_h22.png             --cell=1,2/3,4   several places: OUT_c1.png, OUT_c2.png (one start of the game)
#   --step=0..5       the quality step, 2 = Medium, where the limits count (180,000 triangles, 120 draws)
#   --sharp=1         full resolution and 4x smoothing whatever the step (for pictures to show; the numbers stay those of the step)
#   --parts=1         also what each layer costs, ActorLayer = the people who happen to walk by (they change from run to run)
#                     and which shadows, which meshes and which people
#   --many=N          N more pictures, --gap=0.5 seconds apart (OUT_m00.png...), with the triangles, draws and birds of each: for what moves
#   The standard pictures of all important places, judged: tools/world3d/shots3d.py
#   --hud=1           with the HUD (adds about 65 draws; the limits are without)               --wait=2   seconds before the first picture
#   --hero=0          without the hero and without the hole in houses and crowns that hide him  --hole=0   only without the hole
#   --walk=8,3/0,5    he walks so many cells on, stretch by stretch, before the picture
#   --beasts=0         no monsters and no animals to hunt
#   --film=160        so many pictures of one place as OUT_f000.jpg..., SHOT_FPS=20 of them to a second of the game (_film in shot_game.gd)
#   --watched=60      watch mode as it stands after a minute (with --watch=1000)
#   All other options go to the game (list: scripts/main.gd above _user_arg; --start=tavern, --voxel=0.0625, --mountains3d=0, --house=villa ...).
# SIZE=1080x1920  LIMIT=400 (seconds)  LOG=OUT.png.log
cd "$(dirname "$0")/../.." || exit 1; eval "$(tools/world3d/cloud/w3 env)"
export XDG_DATA_HOME="${XDG_DATA_HOME:-$PWD/build/xdg}"; mkdir -p "$XDG_DATA_HOME"
OUT="$(realpath -m "$1")"; shift; case " $*" in *" --seed="*) ;; *) set -- --seed=1 "$@";; esac; LOG="${LOG:-$OUT.log}"; mkdir -p "$(dirname "$OUT")"
timeout "${LIMIT:-400}" xvfb-run -a -s "-screen 0 2160x2160x24" "$GODOT" --path . --audio-driver Dummy ${SHOT_FPS:+--fixed-fps $SHOT_FPS} --resolution "${SIZE:-1080x1920}" \
  --script res://tools/world3d/shot_game.gd -- --view3d=1 --nosave --out="$OUT" "$@" >"$LOG" 2>&1
C=$?; grep -E "^SHOT|SCRIPT ERROR|Parse Error|^ERROR" "$LOG" | cut -c1-300 | head -20
grep -q "^SHOT" "$LOG" || { echo "NO PICTURE (exit $C), see $LOG"; exit 1; }
[ $C = 0 ] || echo "(the game ended with exit $C after the picture; 124: LIMIT was too short, pictures may be missing)"
