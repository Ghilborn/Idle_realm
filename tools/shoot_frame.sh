#!/bin/bash
# usage: _shoot.sh name frames args...
cd /a/IdleRealm/.claude/worktrees/town-ground
name=$1; shift
rm -rf build/_shoot_$name; mkdir -p build/_shoot_$name
printf '[display]\nwindow/size/window_width_override=0\nwindow/size/window_height_override=0\n' > override.cfg
timeout 300 /c/Godot/Godot_v4.7.2-stable_win64_console.exe --path . --resolution 720x1280 --write-movie build/_shoot_$name/f.png --fixed-fps 30 --quit-after ${QA:-160} -- --nosave "$@" > build/_shoot_$name/log.txt 2>&1
rm -f override.cfg
ls build/_shoot_$name | tail -2
