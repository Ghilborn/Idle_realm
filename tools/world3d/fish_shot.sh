#!/bin/bash
# Pictures and films of the fish in the waters: options at the top of fish_shot.gd.   SIZE=1080x1920  LIMIT=900  SHOT_FPS=20 for films
cd "$(dirname "$0")/../.." || exit 1; eval "$(tools/world3d/cloud/w3 env)"
export XDG_DATA_HOME="${XDG_DATA_HOME:-$PWD/build/xdg}"; mkdir -p "$XDG_DATA_HOME"
OUT="$(realpath -m "$1")"; shift; LOG="$OUT.log"; mkdir -p "$(dirname "$OUT")"; case " $* " in *" --seed="*) ;; *) set -- --seed=7 "$@";; esac
timeout "${LIMIT:-900}" xvfb-run -a -s "-screen 0 2160x2160x24" "$GODOT" --path . --audio-driver Dummy --fixed-fps "${SHOT_FPS:-20}" --resolution "${SIZE:-1080x1920}" \
  --script res://tools/world3d/fish_shot.gd -- --view3d=1 --layout=9 --nosave --start=${START:-shore} --weather=clear --out="$OUT" --at=shore "$@" >"$LOG" 2>&1
C=$?; grep -E "^SHOT|^NO TRIP|SCRIPT ERROR|Parse Error|SHADER ERROR|^ERROR" -A2 "$LOG" | cut -c1-300 | head -40; [ $C = 0 ] || echo "exit $C"
