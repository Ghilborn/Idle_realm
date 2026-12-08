# Docks and boats (harbour remodel)

Owner request 2026-12-08: replace today's flat plank strips (2-wide `Kind.DOCK` cells drawn as `Tile.FLOOR`
on the ground layer, `SettlementWaterfront.build_docks`, lakefront `_town_shore` jetty) with docks that stand out
over the water, with boats. Reference: `reference_art/docks/docks_boats_reference.jpg` (warm sunlit timber on
round pilings, rails, rope swags between posts, ladders, hanging lanterns, crates/barrels/rope coils; a
single-mast cog with a cream square sail and clinker rowboats moored alongside).

## Owner decisions (2026-12-08)

- **Where:** cities, towns and villages that sit on water (every settlement with a shore).
- **Layout:** ONE big pier per harbour (no rows of short piers): a wide walkway out from the shore ending in a
  T-head, berths along both sides.
- **Boats:** rowboat + single-mast sail cog. Moored, gently bobbing (sprite offset in game); sailing in/out or a
  ferry between harbours is a later roadmap item.

## Status (2026-12-08)

Tier 1 approved by the owner (`build/mockups/docks/t1_still.png`). Done: the `harbour` sheet (30 pieces, glow and
shadow twins), the pier layout for cities, lakefront towns and villages, `DockView` in game, walkers lifted onto the
deck, test `--only=docks`. Later: boats sailing in and out / a ferry between harbours (owner: "sailing later").

## Plan

1. Tier 1 mock-up (`tools/blender/docks_mock.py`): pier cells + cog + rowboat, kit v3 renderer, on today's water
   at 1:1 phone px next to today's docks. Owner approval.
2. Tier 2: the pier kit as a sheet (`docks` sheet: deck variants, edge kinds rail / rope / ladder / open, corners,
   dressing, lantern glow sprites, ground shadows) and the two boats in both orientations (along x, along y).
3. Layout: `build_docks` makes one pier per docks ward (walkway 3 wide, T-head, berths recorded in
   `lay.docks` as `{rect, facing, berths}`); towns' jetty and a new village jetty use the same builder, smaller.
   Pier cells keep `Kind.DOCK` (walkable) but the ground under them is drawn as water; the pier art is Y-sorted
   sprites, walkers on a pier are lifted by the deck height (`DZ` = 0.36 units).
4. In game: `DockView` draws the pieces per cell and the boats at the berths with a slow bob; tests for the
   layout (one pier per harbour, berths in open water, pier connected to the street network).
