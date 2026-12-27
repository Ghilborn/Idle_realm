#!/bin/bash
cd "$(git rev-parse --show-toplevel)"; eval "$(w3 env)"; export PYTHONDONTWRITEBYTECODE=1
python3 tools/world3d/build_set.py villa_terrace --plan=front --bake --data
~/w3cloud/venv/bin/python tools/world3d/sets/villa_terrace.py --clean | tail -1
$GODOT --headless --path . --import 2>&1 | grep -iE "error|fail"
git checkout -q -- project.godot
echo ALLDONE
