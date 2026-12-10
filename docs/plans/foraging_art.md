# Foraging: art needed (placeholder look today)

Status: logic, data and placeholder visuals are in (`data/foraging.json`, `scripts/world/foraging.gd`,
`scripts/world/forage_view.gd`). The final plant art is a separate approval step (ladder: cheap mock-up first,
see skill `create_art_assets`). No Blender renders were made for this wave.

## How the placeholder works
`ForageView` (child of `WorldMap`, z -1, under the fog and walkers) draws flat shapes at each plant spot from the
plant's `art` block in `data/foraging.json` (`shape`, `color`, `dot`). `ForageView._draw_plant` is the one place to
replace with sprites. A spot that was just picked is not drawn until it regrows (`regrow_seconds`).
Bag icons are stand-ins (`ItemIcons._key`): plants use `sardine`, herbs `parchment`, meat `salmon`.

## Sprite keys (one ground sprite per plant, feet on the cell centre, about 30 px tall, light from the upper left)
Key = plant id. Optional second frame `<id>_picked` (stripped bush) if we want to show a picked-over spot.

| key | biome / ground | silhouette | main colour | accent |
|---|---|---|---|---|
| wild_strawberry | meadow, grass | low round bush | green `#3f7a35` | red berries |
| wild_onion | meadow, grass | tuft of thin leaves | light green `#6f9a45` | pale bulb at base |
| blueberry | meadow, grass | taller round bush | dark green `#2f6a3a` | blue berries |
| field_mushroom | meadow, grass | cream cap on short stem | cream `#e6dcc4` | tan gills |
| sage | meadow, grass | upright grey-green clump | grey-green `#8fa58a` | lilac flower tips |
| chanterelle (rare) | meadow, grass | funnel caps in a pair | gold `#e8a830` | pale yellow |
| bog_cranberry | swamp, marsh/grass | low bush on a mat | olive `#4f6b3a` | crimson berries |
| cattail_root | swamp, marsh | tall cattails, brown heads | olive `#7a8a45` | brown heads |
| marsh_mushroom | swamp, grass/marsh | grey-brown cap, wet | grey `#9a8f78` | darker spots |
| bogbean | swamp, marsh | clump of trefoil leaves | green `#5f8a5a` | white-pink fringed flowers |
| swamp_morel (rare) | swamp, grass/marsh | honeycomb cone cap | brown `#6a5a3a` | darker pits |
| prickly_pear | desert, sand | stacked flat pads | green `#6f9a4a` | magenta fruit on rims |
| date | desert, near water (3 cells) | small palm with fruit cluster | green `#4f8a3a` | brown dates |
| aloe | desert, sand | rosette of thick spiky leaves | blue-green `#5f9a7a` | orange flower spike |
| desert_truffle (rare) | desert, sand | lump half out of the sand | tan `#b89a6a` | darker crust |

Rarity: `rare` plants (chanterelle, swamp_morel, desert_truffle) get a small sparkle or paler glow so the player
sees them as special. Item icons (64 px, `assets/rendered/items/<id>.png`) are wanted for the same ids plus the
meat items `venison`, `wolf_meat`, `boar_meat`, `moose_meat`.
