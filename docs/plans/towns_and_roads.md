# Towns, trade routes and the road redesign — plan

Status: **planned, not started** (2026-11-27). Paused before production: weekly usage at ~88%.

## Owner decisions (intake 2026-11-27)

- **Towns:** a new settlement tier between village and city, 10-15 buildings. The core is blacksmith, tailor, carpenter, alchemist, general store and tavern. Towns sit on major trade roads and serve as quest sources, crafting stations and, above all, trader waypoints. They are built from the existing modular kit (`BuildingKit`).
- **Layout:** open, with no stone wall. The trade road is the main street and widens into a market square (tavern, general store). The crafts line the street, there is a fence or hedge at the edges, and a trader yard (wagons, stable, warehouse) sits by the road.
- **Trade:** a simulated economy moves goods and prices between settlements. NPC caravans walk the routes **for visual effect only**: they show the simulation and never drive it.
- **Roads:** network **and** art. Road art follows the `create_art_assets` ladder and needs owner reference images, which are not yet supplied.

## Design

1. **Town tier.** `data/settlements.json` gets a `town` tier: site ~140, no wall keys, buildings `core` (the six above) + `trader_yard` + homes 3-6 + well/shrine, optional healer/stables. `settlement_layout.gd` gets `_run_town()`, where the main street follows the trade-road axis through the site and the square sits at its middle. It runs under its own layout version, so layouts v4 and v5 are untouched. Services come from the catalogue tags, so `SettlementTown.find_service` finds town smithies and so on with no special case.
2. **Placement.** `WorldSites` plans towns along **straight city-to-city segments** (deterministic from the seed, independent of streaming order), every ~400-600 tiles, at the best-scoring site near the segment, respecting `min_spacing`. POI type `town`, and `Pois.is_settlement` includes it. Tunables go in `data/world_sites.json` `towns`.
3. **Road network** (rewrites `roads.gd` planning, tunables move to a new `data/roads.json`):
   - **Trade roads** (width 3, paved): city to town to town to city, passing through the town gates as waypoints. They replace today's highways.
   - **Roads** (width 2, packed dirt): each village links to its nearest town or city.
   - **Paths** (width 1): dungeons and POIs link to the nearest road or settlement.
   - Routing changes: a finer coarse grid, a turn penalty, smoothing (string-pull, then a Chaikin curve), and a cost discount on existing road cells so roads merge into junctions instead of running in parallel. `is_road` / `width_at` keep their API.
4. **Road art** (after the network): paved trade-road, dirt-road and path tiles with worn verges and wheel ruts. Props: milestones and signposts at junctions (the signposts name the nearest towns). Tier 0-1 mock-ups go to the owner first.
5. **Trade prices (simplified, owner 2026-11-27).** Each settlement × item has a price factor that is random within a range set in data. Producers roll cheap, importers roll dear, and the factor re-rolls every period from a hash of (seed, node, item, period), so there is no stock and no save state. The hero as trader profits by buying low and selling high (`best_trades`). Caravans are visual only, with deterministic positions along the links. *The old design below is superseded:*
   **Old trade sim.** `TradeNetwork` (`scripts/economy/trade_network.gd`, RefCounted, testable headless) has these parts:
   - **Nodes:** settlements.
   - **Goods:** from `data/trade.json`, with production and consumption by settlement kind and biome.
   - **Stock and prices:** per-node stock and a price multiplier that drifts.
   - **Caravans:** abstract caravans travel the route graph at a fixed speed, buy where goods are cheap and sell where they are dear.
   - **Hookups:** `Economy.buy_price/sell_price` multiply by the local factor. `step(delta)` also covers offline catch-up, and the state goes into `SaveGame` (bump `VERSION` + migrate).
6. **Visual caravans.** `CaravanWalker extends Walker` (trader with a pack horse or cart). It spawns only when a sim caravan is inside the streamed chunks, follows road cells, and despawns off screen. It uses `HeroSprites.build_cached()` / townsfolk sheets.
7. **Quests.** Town staff (tavern keeper, a notice board) become `npc` givers in `Quests` (today only the demo passes a giver). Deliver and escort-style kinds target other towns on the route.

## Road design v2 (owner 2026-11-27, tier-0 spec)

References: `reference_art/roads/` (voxel cobble road by a wheat field with rail fences, birches, well, signpost; timber bridge with railings on piles over a lily-pad swamp). Take: palette, materials, prop set, detail level. Do not copy.

- **Surfaces.** Trade road (width 3): cobbles of mixed slate-grey, blue-grey and tan, rounded with recessed joints, a ragged worn edge into a grass verge. Road (width 2): packed dirt with wheel ruts and loose pebbles. Path (width 1): narrow trodden dirt. All at A 2.0 detail.
- **Wooden bridges.** Trade roads and roads may cross deep water on a timber bridge: plank deck on post-and-beam piles, a rail on both sides, the same width as the road. Routing allows a water crossing up to a max span (data, e.g. 14 tiles) at a high cost, so bridges are short and rare.
- **Raised swamp road.** Wherever any road crosses marsh it becomes a raised boardwalk (same timber look, lower, on short piles, rails on both sides). On the boardwalk the hero walks at road speed (no wading). Visual lift only; not a height level.
- **Props.** Direction signposts at junctions and town edges (arrow boards naming the nearest towns); milestones on trade roads; lampposts (timber post, iron lantern, glow sprite at night) along trade roads within ~150 tiles of a city or town; split-rail fences along roads next to farms. Props are deterministic from the seed and stream with the chunks.
- **Art method.** Surface tiles and bridge/boardwalk deck pieces per cell (planks run along the road direction, 8 directions), rails on edge cells; G8 tiling method, shadow and glow sprites. Ladder: tier 1 mock-ups (cobble, dirt, bridge, boardwalk, signpost, lamppost) to the owner, then sheets.

## Waves (estimates; each wave on its own feature branch)

| Wave | Work | Model | Size |
|---|---|---|---|
| 1a | Road network rewrite + `data/roads.json` + tests | Sonnet | L |
| 1b | `TradeNetwork` + `data/trade.json` + tests + time-to-equilibrium sim table (approval gate) | Sonnet | M |
| 2 | Town tier layout + placement + services; `tools/map_settlement.gd --tier=town` picture (approval gate) | Sonnet | L |
| 3 | Caravan walkers, town quest givers, save/migration | Sonnet | M |
| Art | Road tiles + milestone/signpost props, ladder tiers 0-1 first (approval gate) | per skill | L |
| 1c | Bridges + raised marsh boardwalk in routing and walking, prop placement (signs, lampposts, fences) | Sonnet | M |

Waves 1a and 1b are independent and run in parallel. Wave 2 needs 1a, and wave 3 needs 1b and 2.

## Open questions for the owner

- ~~Road art references~~ supplied 2026-11-27: `reference_art/roads/cobble_road_wagon.jpg`, `reference_art/roads/swamp_bridge_wagon.jpg`.
- **Old saves:** should the new roads and towns appear in existing saved worlds (via migration), or only in new worlds? Default: migrate, since cities and their interiors are unchanged.

## Owner decisions 2026-11-28 (after the overnight run)

- Town layout v1 approved, but not the only shape: add crossroads, Y-junction and T-junction towns (where trade roads meet), lakefront towns, mining towns (by a mountain face), and so on.
- Towns are their own POI type `town` (not a city with a tier).
- Towns get proper residents and staff (not the village rules).
- Average spacing between towns along trade roads ~750 tiles; first town from home stays >= 750.
- Towns, like biome scale 2, apply to new worlds only.
- Trade price ranges stay as they are (importer 1.10-1.50).
- Meadow regions may merge into large meadows (fine).
- Mountains: owner map reference `reference_art/world/mountain_ranges_map.png` (grey areas): broad winding branching bands 150-500 wide, chains 2,000-6,000 long, 10-15% of land; interiors may be inaccessible; passes keep land connected.
- Road art: larger, flatter cobbles; boardwalk size as mocked up, with ramps at both ends (no step up or down); water uses the existing water tiles for now; lamps throw a stronger pool of light on the ground with less glow round the lamp.
- Merge order approved: biomes, roads, towns, trade.
