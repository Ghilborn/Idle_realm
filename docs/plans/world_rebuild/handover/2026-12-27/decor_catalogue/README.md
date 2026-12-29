# Every indoor and decor model there is (27 Dec 2026)

> **Replaced on 29 Dec 2026** by `docs/plans/world_rebuild/assets/INTERIOR.md`, which has the newer pieces and the crypts and mines.

325 models from every branch, each drawn in the game's angle. One picture sheet a group (01 to 13), all numbers in `list.csv` (units, triangles, path, branch).

**The owner's rule: use these before you make anything, and never a plain copy where a better one is here. Recolour and resize to fit the theme.**

| Do not use (plain, by script) | Use instead |
|---|---|
| yard_crates_1, _2, _3, crate | fine_crates (7,774 triangles), st_crate (272) |
| yard_sacks_1, _2, _3, sack | fine_sacks (5,684), fine_one_sack (1,582) |
| yard_barrels_1, _2, _3, barrel | st_barrel (575), one or several of them |
| yard_log_pile | fine_log_stack, out_wood_pile |
| yard_hay_bales, yard_trough_out | out_hay_bale, out_trough_water, out_trough_feed |
| chest | chest_m (700), fine_chest_shut, fine_chest_open |
| hearth | fireplace_m |
| armchair, settle, bench | chair_m, stool_m, fine_bench, booth_m |
| side_table as a trade's bench | st_scribe_m, st_enchanter_m, st_alchemist_m, st_fletcher_m, st_loom_m, st_spinning_m |
| lantern | lantern_wall_m, torch_wall_m, floor_light_m |
| yard_herbs_hanging | shelf_herbs_m |

New: 47 of these (names ending in `_m`, beginning with `fine_` or `out_`) lay converted in `tools/world3d/models_light/all.blend` but no house could use them. They are now kit pieces in `assets/world3d/kit/`.

How to use one: `_m` wears the picture array models_in, `fine_` models_fine, `out_` models_out (kit.json "own"). Each stands at height 0 round the middle of its cell with its front to the south; what hangs on a wall has its back at z = -0.5. In kit.json a row "furniture" names the mesh. Outside a kit house: `SetLibrary.set_material(array)` with `painted()`.

Weight: the sheets give the triangles. fine_crates, fine_sacks and fine_chest_shut are heavy for a room full of them; `st_<name>_lo` in assets/world3d/pieces are their light copies (about a third).

The hero's weapons and tools (sheet 13) are 650 triangles each: good for racks and walls. Not here: the 2D game's furniture kit (tools/blender/kit_furniture.py and kit3_furn.py) has 60 more kinds, but only as small flat pictures or coarse blocks.

The crypt, mine and graveyard sheets are only on branch agent/underground.
Made with tools/world3d/decor_catalogue.gd; the owner's models put in reach by tools/world3d/pieces/owners_in.py.
