#!/bin/bash
# make the look blend (preview)
cd "$(git rev-parse --show-toplevel)"; export PYTHONDONTWRITEBYTECODE=1; eval "$(w3 env)"
~/w3cloud/venv/bin/python tools/world3d/sets/villa_terrace.py -- --plan=front --out=build/world3d/villa_terrace/villa_terrace_front_look.blend --preview 2>&1 | grep -vE "^Info|^SAVED|Blender" | tail -${1:-25} | cut -c1-900
