#!/bin/bash
# Weighs places of the running game (weigh.gd): triangles, draws, texture memory, and on demand what each layer and each script costs.
#   bash tools/world3d/weigh.sh --at=X,Y@HOUR@NAME/X,Y@HOUR@NAME [--seed=9] [--layout=9] [--script=1] [--parts=1] [--pics=DIR] [--settle=60] [game options]
# LOG=/tmp/weigh.log  LIMIT=400 (seconds)  SIZE=180x320 (small is quick; triangles are counted as for 720x1280)
cd "$(dirname "$0")/../.." || exit 1; eval "$(tools/world3d/cloud/w3 env)"
export XDG_DATA_HOME="${XDG_DATA_HOME:-$PWD/build/xdg}" IDLEREALM_TEST_CACHE="${IDLEREALM_TEST_CACHE:-$PWD/.godot/shot_worlds}"; mkdir -p "$XDG_DATA_HOME" "$IDLEREALM_TEST_CACHE"
LOG="${LOG:-/tmp/weigh.log}"
case " $*" in *" --seed="*) ;; *) set -- --seed=9 "$@";; esac; case " $*" in *" --layout="*) ;; *) set -- --layout=9 "$@";; esac
timeout "${LIMIT:-400}" xvfb-run -a -s "-screen 0 1280x1280x24" "$GODOT" --path . --audio-driver Dummy --resolution "${SIZE:-180x320}" --fixed-fps 30 $DEBUG \
  --script res://tools/world3d/weigh.gd -- --view3d=1 --nosave "$@" >"$LOG" 2>&1
C=$?; grep -aE "^WEIGH|SCRIPT ERROR|Parse Error|^ERROR" "$LOG" | grep -v "WEIGH PROFILE" | cut -c1-3000 | head -${LINES_MAX:-80}
[ $C = 0 ] || echo "(exit $C, see $LOG)"
