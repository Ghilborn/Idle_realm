#!/bin/bash
cd /home/claude/idle_realm; W=$1; shift
timeout 500 xvfb-run -a -s "-screen 0 1280x1280x24" ~/w3cloud/godot --path . --audio-driver Dummy --resolution 720x1280 --script /tmp/shots.gd -- --what=$W --view3d=1 --seed=7 --nosave "$@" > /tmp/s_$W$T.log 2>&1; echo "$W exit $?"
grep -E "ERROR|SHOT|at: " /tmp/s_$W$T.log | cut -c1-200 | head -12
