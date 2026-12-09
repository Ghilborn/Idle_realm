# Overnight 2026-12-08: play-test fixes and failed tests

Nothing is committed or pushed. All changes are in the working tree on `main`.

## Done (owner's play-test list)
- Item descriptions: dev-style text removed (`hud.gd`, `data/skills.json`).
- Mining: each swing is 3x longer (`swing_mult`). The chance of finding no ore is 90% at 0 skill and 5% at 100 (`data/resources.json`).
- Mountains fade only when the hero is behind them (`shaders/mountain.gdshader`, `hero_base_y`).
- The working icon sits higher (`hero.gd`).
- Crafting:
  - 1.5x longer.
  - The status says what is being made and what it uses.
  - Fail chance is 80% at 0 skill and 5% at 100. A failure destroys half the material.
  - Recipes beyond skill + 25 are not tried (`crafting.gd`, `data/recipes.json`).
- Smelting:
  - One ore per try, with one line each ("You smelt the X successfully and create an Y." / "You burn up the ore…").
  - Fail chance is 90% at 0 Mining and 5% at 100.
  - Never a whole bag at once, and only at a smelter.
- Every blacksmith has a forge, an anvil and a smelter. Test: `blacksmiths: every one has…`.
- Loading screen:
  - The stage names are specific.
  - Catching up with time away happens on the loading screen; there is no second bar.
- Cut-away buildings show their furniture and NPCs (`building.gd`, `interior_view.gd`).

## Fixes made overnight for the failed tests
- **Blacksmiths:**
  - From layout version 6 they are rectangles, never L-shaped (`shapes_before_version` in `building_types.json`, `settlement_layout.gd`). An L's narrow arm could not hold the forge, anvil and smelter, so every try failed and layout took 250 ms. It now takes 2.7 ms. Layout 4 is unchanged; the test checks this.
  - The storeroom is optional.
  - The smelter is `back_wall_only`.
  - The station rescue keeps every required piece (the Mages Guild cauldron) and leaves out optional rooms.
- **Hero bug (real game, not only tests):** when a step on the hero's path was closed after the path was made (an interior laid out late, or a door locked at night), the hero dropped the whole plan. A town run ended at the Blacksmith door. Now the hero finds a new way up to 3 times (`Walker._on_path_blocked`, `Hero._on_path_blocked`).
- **Tests updated to your new rules** (smelt rates and lines, find chance, craft chance and reach, piecework at the mine smelter):
  - The town run test gives the hero 300 gold, because most ore now burns up at Mining 20.
  - The town run test lays out the shop interiors first.

## Decisions for you
1. **Interiors speed limit (2.5 ms per building on average).** It measures 2.55–2.65 ms with and without my changes, so it was already borderline, and it read 3.7 ms under the full check's load. Options: raise the limit to 3.0, or leave it and accept flaky failures.
2. **Desert dune test** ("smooth dune heights stay in [0, 2.0]", got -0.76). It also fails on clean main, so it is not from these changes. Fix it as its own task?
3. **Economy:** with 90% smelt failure at low Mining, a new hero earns almost nothing from ore. Is that intended, or should low-skill heroes sell raw ore instead of smelting it?

## Final affected check: 281 passed, 4 failed
- **settlement interiors (speed):** see decision 1.
- **desert overhaul:** already fails on main; see decision 2.
- **continent** and **roof plan** (seed 7, rangers_guild): both also fail on clean main (checked in a separate checkout), so they are not from these changes. They need their own fix.

## Still to do
- Run `tools/check.ps1 -Full` before any push.
- Commit when you approve.
- Loop-hunt wave 1 candidates (not fixed):
  - home nap loop;
  - dungeon explore ↔ leave;
  - enter dungeon ↔ open chest;
  - lockpick retry;
  - torch bought 3 times;
  - "popped into town" repeating.
- The `tools/flipflop.py` and `tools/sim_flipflop.gd` harness changes are uncommitted. Run at most 3 jobs at a time (6 ran out of memory).
