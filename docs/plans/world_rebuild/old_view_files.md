# What the old, flat view still holds (S5-27, first list, 1 January 2027). NOTHING of it is deleted; the owner sees this list first

Sizes in the repository. Who names a folder was looked up in `scripts`, `data`, `scenes` and `shaders`. Made by hand from that; count again before anything goes.

| Files | Size | Used today by | When it can go |
|---|---|---|---|
| `assets/rendered/buildings3`, `buildings2` | 186 + 36 MB | The old view: the old building kit, forts, cemeteries, camps (`BuildingKit`, `FortKit`, `CemeteryKit`, `CampKit`). `buildings2` is already left out of the app | With the old view |
| `assets/rendered/layers/bld_*`, `roofs*`, `stalls*`, `props*`, `kit*` (about 73 files) | 200 MB | The old view: houses, roofs, stalls and things on the ground | With the old view |
| `assets/rendered/layers/folk_*` | 110 MB | Townsfolk of the old view. In 3D they are models (`Crowd`) | With the old view |
| `assets/rendered/layers/horse*` | 20 MB | Flat horses; the 3D view has the model | With the old view |
| `assets/rendered/kit4` | 73 MB | The old view; the 3D view reads only what the pieces are called (`kit.json`) | With the old view; look at `KitHouse` and `RoofLife` first |
| `assets/rendered/layers/` of the beasts (`bog`, `undead`, `giant`, `ophidian`, `crimson`, `bandit`, `meadow`, `dune`, `animal`, `drowned`, `draugr`, `skeleton`, `moose`, `shade`, `lich`, `cannibal`, `goblin`, `crypt`, the weapons `bardiche`, `bow`, `dagger`) | 330 MB | **Both views**: monsters and animals stand in the 3D world as flat figures (`ActorCard`) until they have models | Stays, until the owner has made the monsters new; deer and moose leave with S5-38 |
| `terrain*.png`, `grass.png`, `tall_grass.png`, `swamp_*`, `desert_*`, `plants4`, `mine`, `fountain`, `buildings`, `kerb`, `beach_props.png`, `materials` | about 32 MB | Mostly the old view; the map's colours and some rules ask `TerrainArt` | File by file, last |
| `items`, `fx`, `menu_bg.png`, `characters` | about 10 MB | Bag, signs, menus, spells' marks, sizes of figures | Stays |

About 600 MB of 960 MB in `assets/rendered` can leave with the old view. In the repository's history they stay. Scripts and tests of the old view are not counted yet.
Before: `--standins=1` in 200 random places must name nothing (S5-27, step 1), and the owner's yes.
