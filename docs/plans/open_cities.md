# Open cities: fewer buildings, visible streets, varied house shapes

Owner interview, 2026-11-24. References: `reference_art/cities/Garden District.png` (spacing, streets,
planting) and `reference_art/cities/building style - Nonsquare example*.jfif` (shapes).

## Where we start (seed 7, home city)

- 273 buildings on a ~160x150 walled area; buildings and yards cover 72% of the blocks.
- 176 houses, 18 generic shops, 15 shacks. Duplicates: 5 warehouses; 3 each of taverns, tanners,
  barracks, fishmongers; 2 each of bakers, inns, shipwrights, provisioners, manors, workshops, armouries.
- Shapes: 179 rectangles, 80 L, 12 T, 2 U.
- Outside the blacksmith the hero is fully behind roofs; the see-through circle shows little of the street.
- `data/settlements.json` asks for this: no gaps in most districts, `grow` fills lots up to 20 deep,
  `infill` plugs open frontage, high land value forbids gaps.

## Owner decisions

| Topic | Decision |
|---|---|
| Scope | All cities (home city first, then the port / mining / market kinds). Villages unchanged. |
| Buildings | About 70 per city. Every trade and service exactly once, no duplicates of any kind. |
| Homes | About 25: staff homes, a few rich villas, a small slum cluster. Keepers mostly live over the shop. |
| Size | About 120 across inside the walls (now ~160). |
| Spacing | Garden District spacing in every district; districts differ by buildings, paving and planting. |
| Streets | Main streets and plazas curve round planted, kerbed islands; side lanes straight; buildings on the grid. |
| Height | Mostly 1 storey with a steep dormered roof; some 2-storey; only landmarks taller. |
| Shapes | Stepped multi-wing (L/T/Z/plus, offset wings, crossing gables); porches and lean-tos; round and angled bits. |
| Round / angled | Outside add-on pieces only; floor plans, rooms and pathing stay on tiles. |
| House art | Extend the modular kit (no whole-building models). No courtyard compounds. |
| Trades and stores | Around the market square (owner, after wave 1 started): stores and main trades front it, the rest on the next ring. Stables stay by the gate, dock trades at the docks, mine trades at the mine. |
| Planting | Replanted with the existing meadow assets (trees, bushes, flowers, grass); no new plant models. |
| Gate 1 | Layout approved 2026-11-25, with: rounded kerbs on the islands (smooth curve of constant width, `island_curve.gd`), assayers removed from the game. |
| Roofs | Redesign: no building has two long roof sections; one dominant ridge, other roofs shorter and lower. Mock-ups first. |
| Hero hidden | A building in front of the hero is cut low (ground-floor stubs), replacing the circle for buildings. |
| Zoom | Default view 1.4x further out, as well as the wider spacing. |
| Hero's house | One big plot per city, sized for the keep; buy it, build, upgrade in place. Unbuilt part is garden. |
| Townsfolk | About 60 (now up to 240). |
| Saves | Existing saves migrate to the new layout. |
| Autonomy | Two gates: (1) layout map + street screenshots, (2) art mock-ups seen in game. |

## Defaults chosen (say if wrong)

1. **"Strictly 1 each" includes taverns and inns:** one tavern, one inn; the slums lose their own tavern
   but keep the brothel and fighting pit. Open-air market stalls stay as plaza scenery.
2. **Generic `shop`, `workshop`, `storehouse` and back sheds go.** One warehouse, one barracks, one manor.
   A trade is "the same" by type: the three guilds all stay; baker, butcher etc. each once.
   City kinds may add their own types (smelter), also once. Assayers are removed from the game.
3. **Plots for sale:** exactly one per city. Villas stay as NPC homes.
4. **Target numbers:** building coverage of blocks 25-30%; 4-6 clear tiles between neighbours (kit roofs
   overhang, so at least 3 always); main streets 6-7 wide, lanes 3; the ground behind (-x, -y of) a tall
   building is planted, not street, where the layout can choose.
5. **Kept:** castle, walls, gates, harbour, height levels, hitching posts and riding rules.
   Extra homes double as staff sleeping places (`house_capacity`).
6. **Zoom:** new default everywhere; pinch / + still go in. A stored zoom from before is reset once.

## Tasks

Estimates: S < 15 min, M 15-40, L 40-90. One owner per file per wave.

**Wave 1, layout (leads to gate 1)**

| # | Task | Model | Files | Est. |
|---|---|---|---|---|
| 1 | `layout_version` 5, config block; counts, single trades, no grow/infill/plug, spacing, 120 radius, one hero plot, homes budget, city kinds | Sonnet | `settlement_layout.gd`, `lot_splitter.gd`, `building_shape.gd`, `settlements.json`, `world_sites.json` | L |
| 2 | Curved main streets and plazas with planted islands; gardens on leftover ground (after 1) | Sonnet | `street_network.gd`, then `settlement_layout.gd` | L |
| 3 | Zoom default + one-time reset; cut-low occlusion for buildings in front of a hero in the street | Sonnet | `main.gd`, `hero.json`, `building.gd`, `building_kit.gd` (occlusion part), `building_kit.json` (occlusion) | M |
| 4 | Planting with meadow assets over the garden cells | Sonnet | `terrain_art.gd`, `settlement_streamer.gd` | M |
| 5 | Townsfolk cap, staffing and sleeping places | Sonnet | `roles.json`, `townsfolk.json`, `settlement_town.gd` | S |

**Gate 1:** map of seed 7 and two other seeds, plus in-game street shots (day, default zoom) outside the
blacksmith, the bank, the plaza and a home street.

**Wave 2, behaviour**

| # | Task | Model | Files | Est. |
|---|---|---|---|---|
| 6 | Hero plot: sized for the keep, upgrade in place | Sonnet | `city_plots.gd`, `city_plots.json`, `housing.gd` | M |
| 7 | Save migration: VERSION 4, old saves to layout 5; a city house moves to the new plot with its items | Sonnet | `save_game.gd` | M |
| 8 | More shapes (Z, plus, offset wings, per-wing heights) and their rooms | Sonnet | `building_shape.gd`, `interior_layout.gd`, `building_kit.gd` | L |

**Wave 3, art** (`create_art_assets`, stops at each tier)

| # | Task | Model | Est. |
|---|---|---|---|
| 9 | Kit v3 additions: steep dormered roofs, roof valleys and cross gables for wings, corner turret, octagon bay, cut corner, more porches / lean-tos, kerbs for curved islands, big round fountain | Sonnet | L + GPU time |

**Gate 2:** in-game mock-ups of 4 houses and 2 trades. Full renders only after approval.

**Finish:** `check.ps1`, flip-flop sweep, `sim_house` 3 h, `prof_frames`, all city kinds on 5 seeds
(everything present once, every door reachable, no overlap), design.md and roadmap updates, APK.

## Risks

- **Services nearest the hero:** with one of each, walks may be longer; shorter walls should offset it.
  Check with the flip-flop and away sims.
- **Curved streets on a tile grid:** built from tiles with `GroundBlend` soft edges, so the curve is drawn,
  not true geometry. Riding (`rideable`) must follow it.
- **Cut-low pop:** switching whole buildings on and off as the hero walks needs a short fade and
  hysteresis, or it flickers.
- **Seed identity:** home city changes for every world (migration is one-way; back up the save first).
