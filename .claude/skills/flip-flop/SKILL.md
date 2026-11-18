---
name: flip-flop
description: Test Idle Realm heroes for task flip-flopping (running back and forth between the same two far-apart spots, cycling two tasks) cheaply, then find and fix the cause. Use when the user reports the hero looping between places or tasks, or after changing hero decision code (brain.gd, orders.gd, economy.gd, housing.gd).
---

# Flip-flop check

The harness `tools/flipflop.py` runs many headless sims (`tools/sim_flipflop.gd`) in parallel and
prints ONLY problems plus one `SUMMARY` line, so reading its output costs very little. There is no
system Python: use Blender's bundled one.

## 1. Run it (in the background: sims take minutes)

```bash
A:/Tools/blender/5.3/python/bin/python.exe -I tools/flipflop.py --hours=2 --seeds=1-4
```

Options: `--orders=free,career:miner,career:lumberjack,combat:kill,combat:dungeons,scouting:roam`
(the default set), `--classes=fighter,mage,archer`, `--min-dist=60` (tiles between the two spots),
`--cycles=2` (round trips before it counts), `--jobs=N`, `--verbose` (one line per run). Narrow the
sweep to the order/class/seed the user hit. Exit code 1 means flip-flops or errors were found.

Every hero rides a horse by default (`--horse=riding_horse`; `--horse=none` for none), because
leaving and fetching the horse at the Stables is a known loop source. Besides plan flip-flops
the harness flags `REPEAT` lines: the same adventure-log line (e.g. "fetched Honey from the
Stables") 3+ times in 15 minutes, a loop that never changes the plan, so it can't show up as a
plan flip-flop (the 2026-11-18 horse bug: `_tend_horse_place` sent the horse back to the Stables
the moment it was fetched, because the Stables are inside the town).

Each hit prints:
```
FLIPFLOP seed 3 career:miner fighter: 6 legs over 40 min, 150 tiles, from 12 min
    A Mine|Mine copper at (x, y)  why: <the brain's reasons>
    B Town run|... at (x, y)  why: ...
```

## 2. Find the cause (cheaply)

- Re-run just that case with the full plan log, filtered:
  `SIMLOG=1 C:/Godot/Godot_v4.7.2-stable_win64_console.exe --headless --path . --script res://tools/sim_flipflop.gd -- --order=<order> --class=<class> --seed=<seed> --hours=<h> | grep "^PLAN" | sed -n '<range>p'`
  (only the lines around the reported minute). `SIMWHY=1` adds the monsters near the hero for
  Flee/Rest/Heal plans.
- The `why` text comes from the brain's plan reasons (`scripts/hero/brain.gd`); orders and careers
  live in `scripts/hero/orders.gd`, town trips in `scripts/economy/economy.gd`.
- Typical causes: a condition that is true at A and false at B (or the reverse) with no hysteresis
  (e.g. a bag-full check vs. a sell-everything step); a goal that is reset on arrival; a resource
  judged "known" at one end and "missing" at the other; a commitment that isn't remembered.
  Fix with hysteresis or by remembering the decision (a cooldown or a commit flag), not by
  special-casing the seed.

## 3. Verify

Re-run the same narrowed case until it prints `0 flip-flops`, then one wider sweep (default orders,
2 seeds), then `tools/check.ps1`. Add a regression test in `tests/run_tests.gd` when the cause is a
pure decision function.
