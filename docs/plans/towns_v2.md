# Towns v2 — shapes, site picking, residents (design, up to the layout approval gate)

Branch `feat/towns-v2` (from main 86e8565). Owner decisions of 2026-11-28 are in `towns_and_roads.md`.
Pictures (one per shape, a real site from a seed): `img/towns_v2_<shape>.png`; where towns land: `img/towns_v2_world_seed7.png`
(and seed 9, which has all six shapes). Regenerate: `tools/map_settlement.gd -- --tier=town --site=world --seed=9 --pick=<shape> --town=0 --area=5000 --out=...`
and `-- --site=overview --seed=7 --size=7200 --px=6 --out=...`; list planned towns and shapes: `tools/list_towns.gd -- --seeds=7,9 --area=4500`.

## Shapes

All shapes share the 100x100 site, the 5-wide main street along the trade road's axis, the square with tavern and general
store at the middle, the fence round the edge and the fields outside it. Data: `data/settlements.json` `town_shapes`
(layout) and `data/world_sites.json` `towns.shapes` (site picking). Code: `SettlementLayout._run_town` / `_town_shore`,
`scripts/world/town_shapes.gd`.

| Shape | Layout | Chosen when |
|---|---|---|
| trader (v1) | one street, two side lanes of homes, trader yard at one end | no better site near the slot |
| crossroads | a second street crosses at the square (4 entries), an inn at the crossing, stables likely | two trade roads cross or pass within 220 tiles, or two roads leave the city this road starts at, one each side |
| tjunction | main street plus a stem across at the square (3 entries), lanes on the free side | a second road leaves the road's city and its direction from the fork is across the road |
| yjunction | stem from one end, forking at the square into the straight road and a diagonal branch | the second road leans along the road (or passes at a shallow angle) |
| lakefront | the main square runs down to the shore (24 wide), a promenade, a jetty, moored fishing boats and net racks; fishmonger, smokehouse, two boat sheds and shipwright on the quay | a straight lake shore 27 tiles across the road (5 sample lines, 4 within 10 tiles), 50% water behind it, dry land on the town's side |
| mining | rock face across the road; mine entrance in it, an ore track down to the street with the smelter and miners' huts, spoil heap and ore yard on bare mud; no tailor or alchemist | a straight mountain foot 38 tiles across the road |

Owner feedback 2026-11-28: about a quarter of all towns are crossroads and a quarter Y: after the natural shapes, a hash roll of the slot turns a third of the plain slots into each (`towns.shapes.bias`); their second road is a local spur, not routed. Order of preference: natural junction, lakefront, mining, biased crossroads/Y, trader. A junction town is owned by the road with the smaller pair key, so it is one town whoever asks.
Lakefront dry core: a lake town's pond fill (`town_dry_weight`) is centred 20 tiles landward (`dry_center`) so the shore keeps its shape.

## World effects of the picking (seed 7, +-4500 tiles)

Spacing is ~750 tiles along each trade road (`towns.every`), the first at least 750 from home. Towns are lazy: nothing is laid out until the hero
is near. Shape counts over seeds 1-9: trader ~75%, tjunction ~12%, mining ~5%, lakefront ~4%, crossroads and Y-junction ~2% each.

## Done after feedback

- Mining towns: the mine entrance cell is enterable and leads to a mine dungeon (`WorldSites.town_mine_dungeon`, read by `Dungeons.dungeon_of` when the region's own POI has none).
- Residents: towns use the city people code (residents in houses, staff for every workplace from the catalogue roles with shifts and evening tavern), without the wall watch; `SettlementTown.town_people`.

## Not done yet (after approval)

- Waypoints for the second road of a junction (`plan.join` names it): today only the road the town sits on is routed through it (owner: not yet).
- Town art for jetty, mine entrance, spoil heap, ore yard, signposts at the junction.
- Save/migration: towns only exist for layout versions >= 5 worlds (`towns.min_version`); the v2 shapes should get their own `min_version` bump when merged
  (old saves keep v1 towns).
- A river ford / bridge town: the world has no rivers; it needs river generation first.

## Residents (design only)

Proper residents, not the village rules. Staff come from the catalogue roles per building (as in the cities, `data/settlement/roles.json`), plus:
- Homes: 1-2 families per house (`townsfolk.json` household roles), day schedule between home, work and the square; the tavern is full in the evening.
- Shape staff: mining: miners walking the ore track at shift change, smelter hand, ore buyer at the trader yard; lakefront: fishers on the jetty at dawn,
  ferry-less shipwright apprentices; crossroads: ostlers at the inn and stables, carters waiting at the square; junctions: a toll keeper and signpost-reading travellers.
- Count: ~25-40 people per town (about 2.5 per building), a watch of 1-2 at night (no wall, so no gate guards).
- Off-screen: `TownsfolkSchedule` as for cities; nothing runs until the town is streamed in.
- Quest sources: tavern keeper and the trader yard clerk (deliver and escort kinds towards the neighbouring towns).

## Open questions for the owner

1. Are crossroads and Y-junction towns at ~2% of all towns each enough, or should junctions be forced more often (e.g. by adding a second trade road to a city)?
2. Lakefront: is a 14-tile jetty and a promenade enough, or should there be a boathouse row and nets?
3. Mining: smelter on the ore track as a "shop" building; do you want a mine entrance that is enterable as a dungeon (the existing `--start=mine` kind)?
4. Ford/bridge town: wait for rivers, or make a causeway town over a narrow lake neck?
5. Town POI type is now `"town"` (own type); quests that look for `"city"` places will not offer towns until the quest work adds them.
