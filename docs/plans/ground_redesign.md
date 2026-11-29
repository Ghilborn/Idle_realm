# Ground redesign (started 2026-11-29)

Owner request: redesign every ground tile; highly detailed, lush, nothing flat; grass and crops part
around the hero; water see-through with the bed visible, fading to deep blue with depth, moving.

## Owner intake answers (2026-11-29)
- **Scope first:** the meadows (grassland) biome only. Update the current tiles for more detail
  and realism rather than a new style. Other biomes follow once meadows is approved.
- **Grass/crop parting:** a shader overlay (tufts over the ground that sway in wind and bend
  away from the hero).
- **Water:** full shader: depth from `WaterSystem.depth`, lakebed/riverbed visible under the water,
  deep-blue fade with depth, moving ripples, caustics, shoreline foam, sky sparkle. Applies to all
  water (one shader), judged in meadows.
- **Budget:** at most +15 MB APK for the whole ground redesign. More detail from shaders and
  blending than from extra sheet variants.
- Roads are out of scope (separate road kit, `build/roads_kit`).

## Tracks (each on its own branch, tier 1 = in-game screenshot for approval)
| Track | Branch | What |
|---|---|---|
| A ground art | `feat/ground-meadow-art` | Re-render meadow grass, grass carpet, dirt, shore sand, farm-field soil and a lakebed tile at A 2.0 detail |
| B water | `feat/ground-water` | Water shader + depth texture per chunk |
| C sway | `feat/ground-sway` | Grass/crop overlay shader: wind sway and parting round the hero |

Approval gate 1: one in-game montage per track (current vs new) at 720x1280. Tier 3 batches only
after the owner's yes.
