#!/bin/bash
# shot.sh NAME args...  the villa (or any set) in the game's own renderer
cd "$(git rev-parse --show-toplevel)"; eval "$(w3 env)"
N=$1; shift
timeout 170 xvfb-run -a -s "-screen 0 1280x2160x24" $GODOT --path . --audio-driver Dummy --resolution ${SIZE:-1080x1080} --script /tmp/villa/lab_low.gd -- --shot=/tmp/villa/$N.png --seconds=1 "$@" 2>&1 | grep -E "SHOT|ERROR|rror" | head
