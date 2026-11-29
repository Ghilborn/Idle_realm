# 14.10 World placement: rare cities, common villages

Roadmap 14.10. Design §6.1a: cities are rare, villages common; the hero starts in the home city at
the origin.

## What stays

- The home city is `SettlementTown.home(gen)`, unchanged: the same site (`SiteSampler` round the
  origin, `world_gen.json` "city_dry") and the same seeds, so a saved world's city does not move.
  No extra city is placed within `cities.home_clear` (1400 tiles) of the origin and no extra
  village within `villages.home_clear` (900). Every new lookup returns early for cells that
  near, so the home city's site and the country round it stay as they were. Old saves keep
  their surroundings, and startup lays out no more villages than before.
- Each POI region keeps its own dice in the same order (`Pois._roll`), so every location a world
  had is still there, in the same spot. Two exceptions: locations in regions that touch a new
  extra city's site are dropped (at least ~1250 tiles from the origin), and a village of a kind
  with extra buildings (fishing, mining, crossroads) is laid out anew, around its own green.

## Data

`data/world_sites.json`:
- `cities`: region size, chance, candidate spots, scoring radius and step, land minimums,
  home_clear, min_spacing, dry core, score bonuses, kind thresholds, service_radius, name parts.
- `villages`: extra_chance, extra_biomes, shift, min_spacing, city_margin, home_clear, scoring
  radius and step, kind rules (`order`, `kinds`).

`data/settlements.json` districts.village gets lot sizes for the kinds' extra buildings.

## Cities (WorldSites)

- The world is split into city regions (1280 tiles). Each rolls `chance` (0.35) from
  `hash(seed, "city_region", region)`.
- If the roll passes, 12 candidate spots, at least `inset` tiles inside the region, are scored
  from the natural ground (`raw_ground`: mountain rock, or water under the biome's level) every
  16 tiles out to 112 tiles:
  - land share, plus a capped bonus for a water edge (docks) and for rock (a mine district),
    minus biome danger;
  - the core (64 tiles) must have no mountain rock and be mostly land.
  - The best spot is the region's candidate.
- Spacing: a candidate gives way to any neighbouring region's candidate within `min_spacing`
  (850) that has a higher priority roll. Candidates are compared, not plans, so there are no
  chains and the check is order-free.
- Kind: mining (rock share ≥ 0.05), port (water ≥ 0.18), else market. For now this is only a
  label; the layout already makes docks and mine districts from the site's water and rock.
- Each extra city gets a dry core like the home city's (`WorldGenerator.dry_weight` asks
  `WorldSites.dry_weight`), so its centre is never a lake.
- The layout is `SettlementTown.city(gen, centre, id, name)`, with seeds from the world seed and
  the city id. If the land gives problems, it tries once more on levelled ground and keeps
  whichever has fewer.

## Villages (Pois)

- A region that rolls nothing (`_roll(...).nothing`) may get an *extra village*, from its own
  dice (`hash(seed, "village_extra", region)`):
  - the roll must pass `extra_chance`;
  - the biome at the region's centre must be in `extra_biomes`;
  - no planned village may be within `min_spacing` (150). A region's own villages
    (`Pois.rolled`, cheap) always win; between extra villages, the higher priority wins;
  - the land must take a village: some spot within ±8 tiles of the region's centre with land at
    its centre and enough land round it. Of those spots, the one that suits its kind best is
    used.
- Every village (old or extra) has a `village_kind`, read from the land within 40 tiles
  (`WorldSites.village_land`), first match in `order`:
  - **mining**: mountain rock ≥ 5%, or mostly hills; adds a smelter and a miners' hut, fewer
    fields;
  - **fishing**: water 18–50%; adds a fishmonger, fewer fields;
  - **farming**: grassland or meadow, little water, no rock; plain tavern and farmsteads (the
    old village, unchanged);
  - **crossroads**: anything else; adds an inn and a general store.
- The kind's buildings come from `tiers.village.extra` (merged in by `SettlementTown.village(...,
  kind)`). `SettlementLayout._run_village` places them right after the tavern, on the green,
  with their own dice (`_rng("kind")`), so a village without extras (farming) is laid out
  exactly as before.
- Extra villages take their kind's name parts; old villages keep their names.

## Laziness and startup cost

- Nothing is planned at world creation. A city region is planned the first time a cell in it
  (or a neighbour's spacing check) is asked about. That costs about 10–50 ms of noise reads per
  region, cached.
- A city is laid out (about 3 s) only when something needs its streets:
  - a tile, POI or relief lookup inside its site;
  - a road link within reach;
  - `find_service` choosing it.
  With home_clear 1400 and the roads' reach (about 870 tiles from the start), no extra city is
  laid out at startup.
- Roads (`Roads._link`) now lay out candidate settlements nearest first, and stop once none can
  beat the best exit. The choice is the same as before, without laying out every village in the
  link radius.
- Measured on seed 7, for the tiles round the spawn plus the road links: 4.6 s before 14.10 and
  4.6 s after (176 regions generated instead of 353). The world itself, mostly the home city,
  takes about 3.6–4 s as before. `tests/test_placement.gd` startup_budget checks that village
  planning near the start stays under 0.6 s, city planning under 0.8 s, and that no city is laid
  out.

## Streaming several cities

- `main.gd` still streams the home city (`SettlementStreamer`).
- Extra cities are POIs of type `city` (`Pois.poi_at` / `pois_in_rect` return them; their id is
  `Vector2i(WorldSites.CITY_ID_BASE + region.x, region.y)`). That way the code that already
  handles villages (terrain art, relief, upstairs, gathering, is_safe, the map) handles cities
  too.
- `PoiManager` gives each active city its own `SettlementStreamer` (`secondary = true`: the home
  streamer already does the per-frame night locks and view). It frees that streamer, and with it
  everything the streamer made, when the city's last chunk unloads.
- Walkability changes come from the new tiles. Nav grids are built from tiles on demand, so a
  city laid out before its chunks load needs no extra invalidation.

## find_service

`SettlementTown.find_service(gen, service, from)`:
1. the village or city that `from` is in, if it offers the service;
2. otherwise `cities_by_distance(gen, from)`: extra cities whose centres are nearer than the home
   city's (within `service_radius`), nearest first, then the home city;
3. the first of those with an open, reachable building wins.

## Left / open

- A city's first layout takes about 3 s on the main thread when the hero comes within about
  700 tiles. It should move to a worker thread or warm up behind a loading hint (same as 14.5's
  "warm the city's lazy caches").
- (Done in D1, layout version 4: city kinds shape the layout, see below.)
- Old villages stand where their region put them, even on a pond (they become crossroads
  villages). Only extra villages are sited by their land.
- `Orders` scouting counts only "village" as a town, so a city would be scouted as a plain
  location (hero code, not changed here).
- (Done in D1, layout version 4: highways between cities, see below.)
- Saves: the hero's `memory.places` may now hold `city` places, with ids offset by
  `CITY_ID_BASE`. The save format itself needs no change, since cities are regenerated from the
  seed.

## D1: city kinds and highways (layout version 4)

Gate: `BuildingShape.layout_version >= 4` (`CURRENT` is now 4). Saves written at version 1-3 keep
their cities and roads exactly (no kind data, no highways); new games and saves at 4 get both. The
home city has no kind and is the same at every version (tested).

**Kinds.** `WorldSites.kind_of(water, rock, hills)`, order in `cities.kind_order`: port (water share
>= 0.18), mining (rock >= 0.05 or hills >= 0.5), else market. (Labels only before version 4; the
label order is now port first.) `cities.kinds.<kind>` in `data/world_sites.json` overrides the city
layout data: `tier` (merged into `tiers.city`, `districts` counts key by key), `districts`
(`districts.<type>` keys, a given `types` replaces the list), `required` (replaces
`required.<district>`). `WorldSites._make_town` lays the city out through `kind_city` (a copy of
`SettlementTown.city` on the merged data; same dice, same retry on levelled ground).
- port: 3 docks districts (not 2), no mine, docks weigh warehouses, fishmongers, shipwrights and
  coopers; required warehouse, shipwright, fishmonger.
- mining: 3 mine districts, a mine district of smelters, assayers, storehouses and a smith; required
  smelter, assayer, storehouse.
- market: market square 28x22 (20x16), 3 market districts and 2 guilds, more inns and shops.
The kind counts are ceilings: a district only appears where the land has the water or rock.

**Highways.** `WorldSites.highway_linked(a, b)`: two cities (the home city counts) are joined when
within `highways.far_distance` (4500; now the minimum spanning tree of the relative-neighbourhood graph) and no third city is nearer to both (relative neighbourhood
graph: sparse, symmetric, from plans alone, so no city is laid out to decide it and visiting order
does not matter). `Roads._ensure` routes each pair once (`_highway`): a 3-wide road on a 16-tile
coarse A* grid (`_highway_cost`: land only, no location lookups) from the site edge facing the
partner (`WorldSites.site_edge`) to the other's; drawing stops at extra-city sites so none is laid out
for it. The stretch inside a site goes from that edge to the nearest gate exit of the laid-out town
(`_highway_gates`, run from `_link` when the city is laid out; the home city's at once). Links are
recorded as kind "highway".
