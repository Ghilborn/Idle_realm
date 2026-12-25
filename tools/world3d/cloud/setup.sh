#!/bin/bash
# Sets up a cloud machine for one kind of task of the world rebuild, and nothing more.
#   tools/world3d/cloud/setup.sh KIND [more paths ...]
# KIND: plan    the plan and the tools only (reading, reviewing, the board)
#       code    + scripts, data, tests, new 3D art, Godot (no old pictures, no outfits)
#       map     as code + the old ground, props and effects (tests that build a world with its 2D map)
#       art     as code + the outfits that the lab shows, Blender as a Python module, a software graphics driver for pictures
#       people  as code + all outfits + the graphics driver
#       game    as people + the old pictures (the running game, the whole test suite)
# "more paths" are fetched on top, for example reference_art/world. Run it again with another kind or path at any time.
set -e
cd "$(dirname "$0")/../../.."
KIND=${1:-}; shift || true
case "$KIND" in plan|code|map|art|people|game) ;; *) sed -n 2,11p tools/world3d/cloud/setup.sh; exit 1;; esac
T0=$(date +%s)
P=('/*' '!/*/' /docs/.gdignore '/**/.gdignore' /docs/plans/world_rebuild/ '!/docs/plans/world_rebuild/index.html' /tools/world3d/)
[ "$KIND" = plan ] || P+=(/scripts/ /scenes/ /shaders/ /data/ /tests/ /tools/ /assets/world3d/ /assets/ui/ /assets/hero3d/manifest.json)
[ "$KIND" != art ] || P+=('/assets/hero3d/*' '!/assets/hero3d/outfits/' '!/assets/hero3d/horse/')
if [ "$KIND" = art ]; then
  # the hero's plate, and what the lab's guests wear
  for o in plate_tier_1 common_1 common_2 common blacksmith farmer tailor fisher; do P+=("/assets/hero3d/outfits/?_${o}[._]*"); done
fi
[ "$KIND" != map ] || P+=(/assets/rendered/ '!/assets/rendered/layers/' '!/assets/rendered/buildings*/' '!/assets/rendered/kit4/')
# (which pieces of the old kit there are: BuildingKit plans no house without these lists, 3 MB)
[ "$KIND" = plan ] || P+=('/assets/rendered/kit4/*.json' '/assets/rendered/buildings/*.json' '/assets/rendered/buildings2/*.json' '/assets/rendered/buildings3/*.json')
case "$KIND" in people|game) P+=(/assets/hero3d/);; esac
[ "$KIND" != game ] || P+=(/assets/)
for x in "$@"; do P+=("/${x#/}"); done
git sparse-checkout set --no-cone "${P[@]}"
echo "files: $(( $(date +%s) - T0 )) s"
B="${W3_TOOLS:-$HOME/w3cloud}"; mkdir -p "$B"
if [ "$KIND" != plan ] && [ ! -x "$B/godot" ]; then
  N=Godot_v4.7.2-stable_linux.x86_64; R=https://github.com/godotengine/godot/releases/download/4.7.2-stable
  curl -sSfL -o "$B/$N.zip" "$R/$N.zip"; curl -sSfL -o "$B/sums.txt" "$R/SHA512-SUMS.txt"
  (cd "$B" && grep " $N.zip\$" sums.txt | sha512sum -c --quiet - && python3 -I -m zipfile -e "$N.zip" . && chmod +x "$N" && ln -sf "$N" godot && rm "$N.zip")
  echo "Godot: $(( $(date +%s) - T0 )) s"
fi
case "$KIND" in art|people|game)
  if ! command -v xvfb-run >/dev/null || ! ls /usr/share/vulkan/icd.d/lvp* >/dev/null 2>&1; then
    S=; [ "$(id -u)" = 0 ] || S=sudo
    ($S apt-get update -qq && $S apt-get install -y -qq xvfb mesa-vulkan-drivers libxi6 libxkbcommon0) >"$B/apt.log" 2>&1 || echo "no graphics driver, see $B/apt.log: pictures will not work"
    echo "driver: $(( $(date +%s) - T0 )) s"
  fi;; esac
if [ "$KIND" = art ] && [ ! -x "$B/venv/bin/python" ]; then
  python3 -m venv "$B/venv" && "$B/venv/bin/pip" install -q bpy==5.3.1 numpy pillow scipy
  echo "Blender: $(( $(date +%s) - T0 )) s"
fi
if [ "$KIND" != plan ]; then
  timeout 1500 "$B/godot" --headless --path . --import >"$B/import.log" 2>&1 || true
  git checkout -q -- project.godot 2>/dev/null || true
  # Godot can give up the whole import without an error code: look whether every picture and model has its imported file.
  python3 -I - <<'P'
import re, subprocess, sys, os
bad = n = 0
for f in subprocess.run(['git', 'ls-files', '*.import'], capture_output=True, text=True).stdout.split('\n'):
    if os.path.exists(f) and os.path.exists(f[:-7]):
        m = re.search(r'^path(?:\.\w+)?="res://(\.godot/imported/[^"]+)"', open(f, encoding='utf-8').read(), re.M)
        n += bool(m)
        bad += bool(m) and not os.path.exists(m[1]) and not os.path.exists(re.sub(r'\.(s3tc|etc2)\.', '.', m[1]))
print('imported: %d of %d' % (n - bad, n))
if bad > n * 0.02:
    print('THE IMPORT FAILED: look into import.log in the tools folder, mend it, then `w3 import`. Do not work without it.')
P
  echo "import: $(( $(date +%s) - T0 )) s"
fi
D=/usr/local/bin; [ -w "$D" ] || { D="$HOME/.local/bin"; mkdir -p "$D"; }
ln -sf "$PWD/tools/world3d/cloud/w3" "$D/w3"
echo "ready ($KIND): $(( $(date +%s) - T0 )) s, downloaded $(du -sh .git | cut -f1), folder $(du -sh --exclude=.git . | cut -f1). Next: w3 next"
