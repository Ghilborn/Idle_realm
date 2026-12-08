#!/bin/bash
# Renders every station in use (seed $1), then crops.
S=${1:-9}
args=()
for pair in forge:blacksmith workbench:carpenter fletching_bench:bowyer loom:tailor spinning_wheel:weaver leather_bench:tanner drying_rack:tanner oven:baker smelter:smelter cauldron:alchemist alchemist_table:alchemist enchanter_table:mages_guild scribe_table:scribe training_dummy:warriors_guild; do
  t=${pair%%:*}; b=${pair##*:}
  args+=("${t}_$S=--start=$b --use=$t --seed=$S")
done
python tools/render_shots.py "${args[@]}"
