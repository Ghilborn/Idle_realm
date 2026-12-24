# Credits

Idle Realm uses the following third-party art. Both are licensed under
[Creative Commons Attribution 3.0 (CC-BY 3.0)](https://creativecommons.org/licenses/by/3.0/).
This file must ship with the game, and the same credits must appear in the in-game credits screen once it exists.

## Hero sprites

**"Isometric Hero and Heroine"** by **Clint Bellanger** — CC-BY 3.0
<https://opengameart.org/content/isometric-hero-and-heroine>
Files: `assets/third_party/flare_hero/` (`isometric_hero.zip`, extracted to `isometric_hero/`).
Changes: equipment layers are combined at runtime and cut into animations.

The original pack credits:
- Distressed Leather texture (used in Leather Armor) by D. Sharon Pruitt (CC-BY) — <http://www.flickr.com/photos/pinksherbet/3005071597/>
- Some weapons loosely inspired by Naraphim (CC-BY-SA) — <http://naraphim.deviantart.com/art/Weapon-Set-Complete-2007-73660253>

## Terrain and nature

**"Isometric 64x64 Outside Tileset"** by **Yar** — CC-BY 3.0
<https://opengameart.org/content/isometric-64x64-outside-tileset>
File: `assets/third_party/yar_outside/iso-64x64-outside.png`.
Changes: none to the image; tiles are selected and placed by the game's world generator.

## Our own art

- **Terrain sheet** (`assets/rendered/terrain.png`): ground, trees, rocks, cliffs, waterfalls and small details, modelled and rendered procedurally in Blender by `tools/blender/render_terrain.py` (original work for Idle Realm). The Yar sheet above remains as a fallback.
- **Item icons** (`assets/rendered/items/`): weapons, armour, clothing, jewelry, tools, ores, logs and supplies, modelled and rendered in Blender by `tools/blender/render_items.py` (original work).
- **Building materials** (`assets/rendered/materials/`): stone, plaster, wood planks, red/slate/blue roof tiles and thatch, rendered in Blender by `tools/blender/render_materials.py` (original work).
- **Draugr and Draugr Harpooner** (`assets/rendered/layers/draugr*`): the body was generated with Microsoft TRELLIS (MIT licence, <https://github.com/microsoft/TRELLIS>) from our own concept, then voxelised, rigged, animated and rendered in Blender by `tools/blender/beach_enemies/export_draugr.py` (original work). The harpoon reuses our spear model.
- **Crimson Wendigo** (`assets/rendered/layers/crimson_wendigo*`): the crouching body was generated with Microsoft TRELLIS (MIT licence, <https://github.com/microsoft/TRELLIS>) from our own concept, then voxelised, rigged, animated and rendered in Blender by `tools/blender/desert_boss/export_wendigo_crouch.py` (original work).
- **Furniture, stations and decoration of the 3D world** (`assets/world3d/library/models_*`): generated with Microsoft TRELLIS (MIT licence, <https://github.com/microsoft/TRELLIS>) from the owner's own pictures, then thinned out, unwrapped and baked in Blender by `tools/world3d/convert_models.py` (original work).
