# 14.6 Services: building-id consumers to `service_nearest`

A real city has several buildings of most kinds (seed 7: 2 banks, 2 taverns, 2 general stores,
2 provisioners, 40 shops); a village has a tavern and farmsteads only. The game used to ask
`SettlementTown.building_named(old id)`, which always gave the one building the catalogue alias
picked (nearest the market). It now asks for the nearest building that offers a service.

## Inventory (before)

| Where | Old use |
|---|---|
| brain.gd | `_bank_spot`, `_bank_plan` (bank locked?), `town_run_plan` (every stop + lock), `_add_crafting` (station), `_add_training` (guild, Mages' Guild library by id), `_taverns` (home tavern, village taverns by `id == "tavern"`) |
| hero.gd | `_start` loadout trip (bank + lock), `healer_spot` (+ lock), `_building_label`, `_finish_stop` (next stop + lock), `_stable_stop` (stables) |
| economy.gd | `_torch_shop`, `_bandage_shop` (shop exists?) |
| main.gd | `--night` (tavern), `--start=<id>` (+ `--outside`, `--floor`) |
| pois.gd | village must have a tavern (setup check: kept) |
| settlement_town.gd | staff and routines for the townsfolk (kept: the staffed "main" building of a role) |
| crafting, housing, quests, offline_progress, hud, sim tools | station / shop ids only, no building lookups: unchanged |
| npc.gd | none (routines get cells from settlement_town.gd) |

## Service ids (data)

`data/settlement/services.json` maps each game service (the ids the economy already uses: the
shop ids of `data/shops.json` and the crafting stations) to a catalogue service tag in
`data/settlement/building_types.json`:

bank→bank, healer→heal, tavern→rest (taverns, inns), general_store→shop:general_store,
provisioner→shop:provisioner, blacksmith→craft:smithing, carpenter→craft:carpentry,
bowyer→craft:bowcraft, tailor→craft:tailoring, mages_guild→craft:scribing,
warriors_guild→train:warrior, rangers_guild→train:ranger, stables→stable.

Any catalogue tag can be asked for directly ("shop", "food", "smelt", "pray").

## API (SettlementTown)

- `service_nearest(service, from_cell, opts) -> Dictionary` — the building whose door is the
  fewest steps away, or `{}`. opts: `interiors` (skip doors it has locked now), `reachable`
  (default true; false falls back to the straight-line nearest).
- `service_steps(service, from_cell, opts) -> int` — those steps, -1 if none.
- `service_all(service)`, `has_service(service)`.
- static `offers(b, service)`, `services_of(b)`, `service_tag(service)` — work on building dicts
  of any settlement (village POI buildings too).
- static `find_service(gen, service, from, opts)` — the world-level question: the village `from`
  is in when it offers the service, else the home city; `open_now` (default true) skips locked
  doors through `gen.interiors`.
- `Hero.service_building(service, from = cell)` wraps `find_service`; `Hero.stop_spot(b)` is the
  cell to stand on (inside the door, or the door). Brain uses `_service()`.
- `building_named` stays, documented as "the main building of a role": staffing, NPC routines,
  the castle, developer options. Gameplay never calls it.

## Distance: the walk field

Per (service, set of open doors) one breadth-first walk (4 ways) over the settlement's open
ground (streets, yards, gardens, fields, open land; not floors, walls, props, water, rock), from
all open doors of that service at once; height steps follow `Heights.edge_open` (ramps, no
cliffs). Each cell stores steps and the owning building, so a query is a lookup:

- from inside a building: from its door;
- from a wall/prop cell: the nearest reached cell within 3;
- from outside the land (or an unreached patch outside the wall): the entry (gate, lane out, or
  open rim cell every 4) minimising straight line + walk.

Cost: ~90-140 ms per field on the 240×240 city (first use), ~20 µs per query. Fields are kept
(cleared past `field_cache_max` in services.json). At night most shops are all locked, so no
extra field is built for them; lock sets that change build a new field once.

Flip-flop: along a shortest walk to building A the steps to A fall by one per step while those to
any other fall by at most one, so the owner never changes on the way (ties break by building
order, fixed). No extra hysteresis needed; checked with the flip-flop harness.

## Villages missing a service

A village has a tavern only. `find_service` from inside a village returns its tavern; for the
bank, shops, guilds and healer it returns the city's (the walk counts the road there). Village
taverns the hero remembers are still scored by the brain's `_taverns()` (by `offers(b, "tavern")`).

## Horse

The Stables the horse was left at are remembered in `hero.horse["stable"]` (door cell; additive,
old saves fall back to the Stables nearest the market). No save version bump.

## Left for later

- Staff (shopkeepers) stand only in the main building of each role; other banks / taverns are
  unstaffed (cosmetic; townsfolk are settlement_town.gd's `_make_people`).
- The order of a town run's stops is still Economy.ROUTE (sell, then bank), each stop the nearest
  from the previous one; ordering stops by geography is not done.
- Village shops: none exist; if villages get them, `find_service` already prefers them.
