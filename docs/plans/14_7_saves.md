# 14.7 Save migration and city house plots

Roadmap 14.7; design §6.1a ("Hero house") and §8.

## Save version 2

- `SaveGame.VERSION` 1 → 2 (`OLDEST` = 1). `read()` accepts 1..VERSION and runs `migrate()`, a pure data step that marks the world and hero parts with `migrated_from`.
- 1 → 2, data only: drop `plot_cache` (wild plots picked near the old town) and `horse.stable` (the old Stables cell; optional since 14.6).
- 1 → 2, with the world, in `restore_world`: structures inside the city's site are dropped (old walls and cleared ground would override the city's tiles), as are safe rects that touch it.
- 1 → 2, in `restore_hero`:
  - Everything else is kept: skills, items, gold, bank, quests, stats, log, horse, mule and memory.
  - The hero wakes at `town.spawn_cell`, and a log line says so.
  - A corpse that now lies inside a building moves to the nearest open cell.
  - The old house is kept if it still passes the wilds plot rules (`Housing.plot_ok`, ignoring itself) and lies clear of the city. Otherwise it is refunded: its storage goes to the bank, its furniture is paid back (`city_plots.json` migration.furniture_refund × shop price) into the bank, and the deed goes back in the bag. That is the fresh plot offer: the brain's build plan then picks a city plot.
- New hero field: `city_plot` = {sid, rect, price}.

## City plots

- Source: the layout's `plot_for_sale` lots, which `SettlementTown` already lists as buildings with `"plot": true`. They are read-only; the layout and `layout_hash()` are unchanged. Seed 7 has 6 plots of 7×8 to 13×5 cells, on land value 0.04–0.37, some on raised levels 1–2.
- `CityPlots` (scripts/economy/city_plots.gd):
  - `plots(gen)` lists the plots (cached per town), each with a price from `data/city_plots.json`: (base + per_cell × area) × (1 + mult × mean land value).
  - `house_rect(gen, plot, size)` fits a house on the lot. Every cell must be open and on the lot's level. With the house standing, the house's +y door must reach the plot's street front (a BFS that uses `relief_allows`). The spot nearest the street front wins.
  - `choose` picks the hero's own plot if the house fits. Otherwise it picks the cheapest affordable plot that fits. Loners and others with home_distance ≥ `wilds_home_distance` get {} and go to the wilds.
  - `buy` pays (selling an old plot back at `resale`). `sell_back` runs when the house moves off the plot. `reserve` keeps a plot's price back before buying a deed.
- `Housing`:
  - `choose_site` tries a city plot first, then `find_plot` (the wilds).
  - `site_ok` re-checks either kind of site.
  - `place` clears the old house's structures back to the plot's own ground. It does not clear trees in the city and sets `House.level` (drawn raised on raised plots).
  - `sync_props` keeps garden props on the lot.
  - `workshop_work` buys a deed only with the plot reserve to spare.
- Brain: `build_plan` caches {rect, sid} per deed and puts `city_plot` in the plan. `Hero._build_house` buys the plot on arrival, then builds. Offline progress does the same.
- HUD: a home-tab line shows the owned plot or the plots for sale and the cheapest price. "Buy with a city plot: x / y gold" shows when a plot is kept back. The house location reads "In the city, on the hero's own plot".
- Log: new `plot_bought` event lines; "house_built" says "in the city".

## Tests (tests/test_saves_v2.gd)

- A v1 fixture (a v2 capture minus `city_plot`, version 1, with the hero inside a city building, a house in the city, an old stable and a plot cache): progress is kept, the hero is at the spawn, the spawn is open and reaches the bank, the house is refunded, and the brain offers a city plot.
- A v1 house in the wilds is kept.
- Version bounds.
- Plots exist, every cell is open, the street front is reachable from the spawn, land value is low, prices come from data, a cottage fits, and the layout hash is unchanged.
- Buying and building through the brain: the hero pays and owns the plot, the house sits on the plot at its level, the door is reachable from the spawn, the purchase is logged, the upgrade happens on the same plot, and the plot is saved and restored. A Loner stays in the wilds.
- The deed budget keeps the plot price back.

## Left

- Heroes who craft their deed are not held back for a plot. Without gold they settle in the wilds.
- Poor heroes with a bought deed also fall back to the wilds, not waiting.
- The house door is always on the +y wall; lots whose street is on another side rely on the side yard (the BFS rejects spots that don't connect).
- A Keep (9×8) fits on few plots, so it goes to the wilds and the city plot is sold back.
- Raised-plot houses were not looked at in game (the `level` lift).
