#!/bin/bash
# Makes the crowd's bodies for looks of data/looks.json: tools/world3d/crowd.sh [-j N] f_farmer m_noble ...   (none named: all that have none)
# Needs the kind `people` of cloud/setup.sh. About three minutes a look; import the project afterwards.
cd "$(dirname "$0")/../.." || exit 1
eval "$(tools/world3d/cloud/w3 env)"
J=3; [ "$1" = -j ] && { J=$2; shift 2; }
T="${TMPDIR:-/tmp}/crowd"; mkdir -p "$T"
[ $# = 0 ] && set -- $(python3 -c "
import json, os
print(*[k for k in json.load(open('data/looks.json', encoding='utf-8'))['sheets'] if not os.path.exists('assets/world3d/crowd/%s.glb' % k)])")
one() {
  timeout 200 "$GODOT" --headless --path . --script res://tools/world3d/look_parts.gd -- --look=$1 --out="$2/$1.json" >"$2/$1.log" 2>&1
  timeout 1500 "$BLENDER" -b --python tools/world3d/lod_actor.py -- "$2/$1.json" >>"$2/$1.log" 2>&1
  grep -E "DONE|Error" "$2/$1.log" | tail -1 || true
  grep -q DONE "$2/$1.log" || echo "FAILED $1, see $2/$1.log"
}
export -f one
printf '%s\n' "$@" | xargs -P "$J" -I{} bash -c "one {} '$T'"
