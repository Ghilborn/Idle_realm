# 14.9 NPC roles and schedules per building

Goal (design §6.1a "NPCs"): every building is staffed with roles fitting its purpose (castle court,
guards, jail, temple, hospital, slum staff, every shop and service), each with a day.

## What exists

- `data/settlement/building_types.json` already lists `roles` per building type (castle: king,
  guard ×6, treasurer, steward, cook ×2, servant ×3; tavern: innkeeper, barmaid, cook; brothel:
  madam, courtesan ×3, bouncer; ...).
- `InteriorLayout` places one **NPC anchor** per role (`npc_anchors`: cell, floor, room, piece),
  using the furniture preferences in `data/settlement/furniture.json` "npc_roles" (king → throne,
  blacksmith → anvil, priest → altar, innkeeper → bar counter, guard → weapon rack / door, ...).
- 14.3–14.6: only the 13 old-id buildings were staffed (`townsfolk.json` "staff"), plus 4 market
  guards, 18 residents, 4 farmers: 42 people in the seed-7 city.

## Who is staffed (data: `data/settlement/roles.json`)

- **Staff from the catalogue roles**, standing on the layout's anchors (ground floor). An anchor
  is used when its cell is plain floor in the old town data too (so it is walkable before the
  building is activated); otherwise the nearest such floor cell clear of the layout's blocking
  furniture. They face the piece they work at. Upper-floor anchors fall back to the ground floor.
- **Budget** (`budget.max_townsfolk`, 240): filled in priority order —
  1. the watch (gate, wall and market guards), the first role of every *service* or *landmark*
     building (castle, jail, temple, hospital, tavern, brothel, pits, barracks, banks, shops, guilds, stables);
  2. the rest of those buildings' roles;
  3. the first role of other workplaces (warehouses, shipwrights, dyers, manors, ...);
  4. their other roles.
  Residents, farmers and tavern patrons are added on top of the staff count but inside the budget.
  Houses and shacks get no staff (their residents are the "residents" list as before).
- `skip_roles`: catalogue roles handled elsewhere (the barracks' guards are the watch).
- `extras`: people the catalogue doesn't list (castle courtiers in the throne room, tavern patrons).

## Shifts

Per role (`role_shift`, default `day`); per type overrides (`type_shift`):

| shift | on duty | off duty |
|---|---|---|
| `day` | Morning, Midday | Evening: tavern (some) or home; Night: home (sleep) |
| `night` | Evening, Night | Morning: home (sleep); Midday: errands or home |
| `all` | always (keepers of open-at-night houses: innkeeper, madam, pitmaster) | — |
| `split` | the role's staff alternate day / night by index (guards, nurses) | as above |

Open-at-night buildings (castle, tavern, brothel, fighting pits) have night-shift staff:
barmaid, courtesans, bouncer, bookmaker, fighters, half the castle guards.

## Homes

- **Live-in** (`live_in_types`: castle, temple, barracks, jail, hospital, brothel, manor, villa,
  and the first role — the keeper — of every shop): they sleep in their building (a bed/bunk's use
  cell on the ground floor, else a floor cell away from the door) and keep to its floor.
- **Commuters** (apprentices, labourers, barmaids, ...): the nearest house with room
  (`house_capacity`), sleeping at its inside cell; walk to work and back on the schedule (off
  screen: TownsfolkSchedule trips, no pathing).
- Off-duty day-shift commuters may spend the evening at the nearest tavern (`evening_tavern`).

## Guards (the watch)

- **Gates**: per town gate `gate_guards.day` + `gate_guards.night` at posts just inside the
  passage (shift day / night), strolling at most a cell or two.
- **Wall**: `wall_patrols` guards (split shifts) walk a beat of posts inside the town wall by
  its towers (each a run of consecutive towers, there and back).
- **Market**: `market_guards` (day) on the old beat round the square and the gates.
- Castle and jail guards come from those buildings' anchors (split shifts). They all sleep at
  the barracks (or the castle) when off duty.

## Schedule (TownsfolkSchedule)

Routine keys for staff: `shift`, `work` (cells: the anchor first, then `extra_spots` use cells of
other furniture in its room), `work_face` (stored as Vector2, since the streamer keeps every
Vector2i of a spec walkable and a face is a furniture cell), `work_in` (rect: on-duty strolls
stay inside), `patrol` (guards), `sleep`; `inside` only for day-shift staff (where they are at
night, as before); `evening_seats`, `errands` when off duty. On duty: go to a work spot and stay
(dwell 12–35 s), now and then a short stroll round it; off duty as in the table.

## Perf

Off-screen townsfolk cost no pathing (14.5); on-screen ones queue paths within the PathQueue
budget. Measure with `tools/prof_nav.gd --all` (every townsperson simulated) before/after.

## Tests (`tests/test_roles.gd`)

- every service building has staff on duty by day (a schedule whose plan at Midday is work in it);
- every gate has a guard posted by day and by night, within a few cells;
- open-at-night buildings have someone on duty at Night;
- every work spot, sleep spot and patrol post is walkable and reachable from the spawn (activated
  interiors with the streamer's kept cells), and off-screen days end with staff where they should be.
