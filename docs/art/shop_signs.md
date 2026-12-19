# Shop signs (started 2026-12-19)

Owner brief (2026-12-19): hanging signs for the buildings, modelled in 3D (to be voxelised later), much higher quality
than the owner's rough references (wall-mounted iron brackets with a small painted board or emblem). Every major trade
building, the bank and each guild gets a distinct sign. Nothing goes into the game until the owner approves.

## Status

Quick previews only (16 samples, no glow or shadow passes), for the owner's review. Not in the game, no sheets, no data.
Built on the kit v4 code (branch `claude/project-thread-nrt20q`, draft PR #1): same camera, lights, art scale 2.0 and the
kit v4 shader (`kit4_mat`), so the signs match the v4 walls and hang on them. The sign scripts only import kit v4 files,
they change none of them.

## The signs (catalogue type -> design)

| Type | Bracket | Sign |
|---|---|---|
| bank | wrought scroll, gold ball | navy cartouche with gold rim and crest; gold coin with a crown, crossed silver keys |
| warriors_guild | heavy iron, spear finial | red heater shield, iron rim, two crossed swords points down, gold boss |
| mages_guild | swan neck, ring with a glowing purple orb | purple pointed-arch board, silver rim, crescent moon and gold stars |
| rangers_guild | crooked barked branch with leaves | green leaf-shaped board, cream stag head with antlers |
| blacksmith | heavy iron, ball finial | a hanging iron anvil with a hammer lying on it |
| carpenter | oak arm and strut | plank board: hand saw and try square |
| bowyer | wrought scroll, spear finial | a hanging longbow with two crossed red-fletched arrows |
| tailor | wrought scroll, curl | cream board: open scissors, needle and red thread |
| weaver | oak arm | woven banner on a pole: stripes, chequer band, shuttle, tassels |
| jeweler | gilded scroll | black diamond board, gold rim: cut ruby on a gold ring, small gems |
| alchemist | wrought scroll, brass | teal hexagon: glass flask of glowing green liquid, cork, bubbles |
| scribe | wrought scroll, ball | a paper scroll with rolled ends: writing lines, quill, ink pot |
| baker | wrought scroll, gold accents | a big salted pretzel |
| butcher | heavy iron, ball | pig-shaped board with a cleaver, curly tail |
| fishmonger | wrought scroll, curl | carved fish board: scales, fin, gills, eye |
| tanner | oak arm | a hide laced into a pole frame |
| cooper | oak arm | a small barrel on its side |
| general_store | wrought scroll, brass | a brass balance: a sack on one pan, coins on the other |
| provisioner | oak arm | burgundy arched board: wheat sheaf, coil of rope, lantern |
| hospital (healer) | wrought scroll, brass ball | white oval, green rim: a staff with a serpent |
| inn | wrought scroll, curl, lantern at the end | red arched board, gold rim: brass key and a lit candle |
| tavern | wrought scroll, curl | a foaming wooden tankard |
| stables | wrought scroll, spear | horse-head board with a red bridle; a horseshoe hung under it |

Left out for now (no shop of their own or no trade sign): temple, castle, armoury, barracks, mason, dyer, smelter,
shipwright, warehouses, houses. Easy to add (a function in `sign_designs.py` and a line in `SIGNS`).

## Sizes

World units (1 = a cell). Bracket arm 2.30 up (the ground storey top is 2.45, a door top 2.06), 0.72 to 0.82 out from
the wall; boards about 0.40 to 0.54 wide, their middle near 2.0 up. At the game's scale a board is about 40 sheet px
wide (`street_game_size.png`). All signs could be scaled up by one factor if they read too small in game.

## How it works

- `tools/blender/signs/sign_parts.py`: smooth meshes with the kit v4 face attributes (Col, Fo, Fu, Fv, Em): 2D outlines
  extruded with round bevels (Blender curves), tubes along paths (iron bars, scrolls, chains, rope), lathed solids
  (barrel, tankard, pans, gems), spheres and rings; `Build` collects one sign into one mesh. Outline offsets (board rims)
  use shapely when it is installed (clean concave corners), else a mitred offset.
- `tools/blender/signs/sign_emblems.py`: brackets (scroll, heavy, timber, branch, swan neck), wall plates, chains,
  eyelets, S-hooks, the `Board` class (outline, body, rim, both faces), swords, hammers, coins, barrels.
- `tools/blender/signs/sign_designs.py`: one function per sign and `SIGNS` (catalogue type -> design).
- Sign frame: wall face y = 0, street on -y, board in the plane x = 0 showing its +x face to the camera. The back face
  carries the same emblem mirrored (a real double-sided sign), so a sign on a wall facing +x is the same model turned
  90 degrees about z (`--side=x`).

Commands (Blender 5.3 as a Python module, `pip install bpy==5.3.1`, or `blender -b --python ... -- ...`):

    python tools/blender/signs/sign_preview.py -- <out> [--only=bank,inn] [--samples=16] [--zoom=4] [--side=x]
           [--wall=timber] [--blend=<file.blend>]
    python tools/blender/signs/sign_preview.py -- <out> --street=bank,mages_guild,tavern,blacksmith --zoom=1
    python tools/blender/signs/sign_board.py <preview dir> <board.png> [--only=...] [--cols=4]   # needs Pillow

About 3 s per sign at zoom 1, 8 s at zoom 4 with 16 samples, on 4 CPU cores.

## Next, after the owner's review

- Changes he asks for, then a full-quality pass (more samples, glow sprites for the inn lantern, the mages' orb, the
  alchemist's flask and the provisioner's lantern; shadow sprites on the wall).
- Voxelising (owner: later), sprite sheets with anchors in two facings, and a place in the kit (which wall cell, which
  side of the door) when the kit goes into the game.
