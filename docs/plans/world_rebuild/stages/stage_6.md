# Stage 6: the final light of the buildings

**Result:** every building that the owner approved has its light worked out beforehand and stored, stands on GitHub, and is taken by the towns.

**The guide is `BAKING.md`** (this folder): start, claim, bake, wait without using anything, look, finish, and what to do when something goes wrong. Read it once, then nothing else.

The owner, 31 December 2026: "create a task board so that other helpers can help you with the baking". All buildings below were approved by the owner one by one; the approved picture of each is `buildings/<building>.jpg`. **Nothing about their look is changed here.**

One task is one building, 13 minutes to an hour of machine time and a few minutes of yours. `tools/world3d/bake.py` claims, bakes, checks, pushes and marks done. A helper may hold six of these tasks at once (a batch).

---

### S6-001 Final light: `warehouse_hoist` (Warehouse)
needs: -
owns: `assets/world3d/sets/warehouse_hoist/*`, `data/world3d/sets/warehouse_hoist.json`, `tools/world3d/sets/warehouse_hoist.py`
size: S
gate: -
fetch: art

**Goal** Warehouse, 13 x 11 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/warehouse_hoist.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-001` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/warehouse_hoist.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-001 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-002 Final light: `light_temple` (Temple)
needs: -
owns: `assets/world3d/sets/light_temple/*`, `data/world3d/sets/light_temple.json`, `tools/world3d/sets/light_temple.py`
size: S
gate: -
fetch: art

**Goal** Temple, 13 x 18 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/light_temple.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-002` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/light_temple.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-002 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-003 Final light: `larder_stall` (Provisioner)
needs: -
owns: `assets/world3d/sets/larder_stall/*`, `data/world3d/sets/larder_stall.json`, `tools/world3d/sets/larder_stall.py`
size: S
gate: -
fetch: art

**Goal** Provisioner, 11 x 9 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/larder_stall.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-003` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/larder_stall.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-003 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-004 Final light: `open_pit` (Fighting pit)
needs: -
owns: `assets/world3d/sets/open_pit/*`, `data/world3d/sets/open_pit.json`, `tools/world3d/sets/open_pit.py`
size: S
gate: -
fetch: art

**Goal** Fighting pit, 15 x 14 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/open_pit.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-004` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/open_pit.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-004 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-005 Final light: `board_shack` (Shack)
needs: -
owns: `assets/world3d/sets/board_shack/*`, `data/world3d/sets/board_shack.json`, `tools/world3d/sets/board_shack.py`
size: S
gate: -
fetch: art

**Goal** Shack, 7 x 7 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/board_shack.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-005` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/board_shack.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-005 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-006 Final light: `sack_store` (Storehouse)
needs: -
owns: `assets/world3d/sets/sack_store/*`, `data/world3d/sets/sack_store.json`, `tools/world3d/sets/sack_store.py`
size: S
gate: -
fetch: art

**Goal** Storehouse, 10 x 9 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/sack_store.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-006` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/sack_store.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-006 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-007 Final light: `tool_shed` (Shed)
needs: -
owns: `assets/world3d/sets/tool_shed/*`, `data/world3d/sets/tool_shed.json`, `tools/world3d/sets/tool_shed.py`
size: S
gate: -
fetch: art

**Goal** Shed, 6 x 6 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/tool_shed.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-007` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/tool_shed.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-007 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-008 Final light: `smithy_hatch` (Smithy)
needs: -
owns: `assets/world3d/sets/smithy_hatch/*`, `data/world3d/sets/smithy_hatch.json`, `tools/world3d/sets/smithy_hatch.py`
size: S
gate: -
fetch: art

**Goal** Smithy, 12 x 10 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/smithy_hatch.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-008` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/smithy_hatch.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-008 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-009 Final light: `store_wares` (General store)
needs: -
owns: `assets/world3d/sets/store_wares/*`, `data/world3d/sets/store_wares.json`, `tools/world3d/sets/store_wares.py`
size: S
gate: -
fetch: art

**Goal** General store, 12 x 9 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/store_wares.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-009` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/store_wares.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-009 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-010 Final light: `cloth_gable` (Tailor)
needs: -
owns: `assets/world3d/sets/cloth_gable/*`, `data/world3d/sets/cloth_gable.json`, `tools/world3d/sets/cloth_gable.py`
size: S
gate: -
fetch: art

**Goal** Tailor, 11 x 9 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/cloth_gable.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-010` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/cloth_gable.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-010 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-011 Final light: `brew_gable` (Alchemist)
needs: -
owns: `assets/world3d/sets/brew_gable/*`, `data/world3d/sets/brew_gable.json`, `tools/world3d/sets/brew_gable.py`
size: S
gate: -
fetch: art

**Goal** Alchemist, 11 x 10 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/brew_gable.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-011` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/brew_gable.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-011 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-012 Final light: `fish_hatch` (Fishmonger)
needs: -
owns: `assets/world3d/sets/fish_hatch/*`, `data/world3d/sets/fish_hatch.json`, `tools/world3d/sets/fish_hatch.py`
size: S
gate: -
fetch: art

**Goal** Fishmonger, 11 x 9 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/fish_hatch.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-012` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/fish_hatch.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-012 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-013 Final light: `lane_house` (Town house)
needs: -
owns: `assets/world3d/sets/lane_house/*`, `data/world3d/sets/lane_house.json`, `tools/world3d/sets/lane_house.py`
size: S
gate: -
fetch: art

**Goal** Town house, 10 x 9 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/lane_house.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-013` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/lane_house.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-013 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-014 Final light: `dance_hall` (Brothel)
needs: -
owns: `assets/world3d/sets/dance_hall/*`, `data/world3d/sets/dance_hall.json`, `tools/world3d/sets/dance_hall.py`
size: S
gate: -
fetch: art

**Goal** Brothel, 13 x 11 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/dance_hall.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-014` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/dance_hall.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-014 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-015 Final light: `heal_house` (Hospital)
needs: -
owns: `assets/world3d/sets/heal_house/*`, `data/world3d/sets/heal_house.json`, `tools/world3d/sets/heal_house.py`
size: S
gate: -
fetch: art

**Goal** Hospital, 14 x 11 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/heal_house.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-015` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/heal_house.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-015 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-016 Final light: `quill_house` (Scribe)
needs: -
owns: `assets/world3d/sets/quill_house/*`, `data/world3d/sets/quill_house.json`, `tools/world3d/sets/quill_house.py`
size: S
gate: -
fetch: art

**Goal** Scribe, 10 x 9 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/quill_house.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-016` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/quill_house.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-016 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-017 Final light: `star_library` (Mages' guild)
needs: -
owns: `assets/world3d/sets/star_library/*`, `data/world3d/sets/star_library.json`, `tools/world3d/sets/star_library.py`
size: S
gate: -
fetch: art

**Goal** Mages' guild, 16 x 13 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/star_library.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-017` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/star_library.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-017 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-018 Final light: `trader_yard` (Trader yard)
needs: -
owns: `assets/world3d/sets/trader_yard/*`, `data/world3d/sets/trader_yard.json`, `tools/world3d/sets/trader_yard.py`
size: S
gate: -
fetch: art

**Goal** Trader yard, 15 x 13 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/trader_yard.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-018` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/trader_yard.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-018 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-019 Final light: `bow_gable` (Bowyer)
needs: -
owns: `assets/world3d/sets/bow_gable/*`, `data/world3d/sets/bow_gable.json`, `tools/world3d/sets/bow_gable.py`
size: S
gate: -
fetch: art

**Goal** Bowyer, 11 x 9 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/bow_gable.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-019` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/bow_gable.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-019 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-020 Final light: `timber_yard` (Carpenter)
needs: -
owns: `assets/world3d/sets/timber_yard/*`, `data/world3d/sets/timber_yard.json`, `tools/world3d/sets/timber_yard.py`
size: S
gate: -
fetch: art

**Goal** Carpenter, 13 x 10 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/timber_yard.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-020` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/timber_yard.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-020 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-021 Final light: `coin_house` (Bank)
needs: -
owns: `assets/world3d/sets/coin_house/*`, `data/world3d/sets/coin_house.json`, `tools/world3d/sets/coin_house.py`
size: S
gate: -
fetch: art

**Goal** Bank, 13 x 11 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/coin_house.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-021` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/coin_house.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-021 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-022 Final light: `jail_block` (Jail)
needs: -
owns: `assets/world3d/sets/jail_block/*`, `data/world3d/sets/jail_block.json`, `tools/world3d/sets/jail_block.py`
size: S
gate: -
fetch: art

**Goal** Jail, 12 x 11 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/jail_block.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-022` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/jail_block.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-022 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-023 Final light: `barrack_yard` (Barracks)
needs: -
owns: `assets/world3d/sets/barrack_yard/*`, `data/world3d/sets/barrack_yard.json`, `tools/world3d/sets/barrack_yard.py`
size: S
gate: -
fetch: art

**Goal** Barracks, 14 x 11 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/barrack_yard.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-023` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/barrack_yard.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-023 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-024 Final light: `arrow_lodge` (Rangers' guild)
needs: -
owns: `assets/world3d/sets/arrow_lodge/*`, `data/world3d/sets/arrow_lodge.json`, `tools/world3d/sets/arrow_lodge.py`
size: S
gate: -
fetch: art

**Goal** Rangers' guild, 17 x 13 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/arrow_lodge.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-024` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/arrow_lodge.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-024 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-025 Final light: `garden_villa` (Villa)
needs: -
owns: `assets/world3d/sets/garden_villa/*`, `data/world3d/sets/garden_villa.json`, `tools/world3d/sets/garden_villa.py`
size: S
gate: -
fetch: art

**Goal** Villa, 14 x 12 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/garden_villa.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-025` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/garden_villa.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-025 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-026 Final light: `hill_manor` (Manor)
needs: -
owns: `assets/world3d/sets/hill_manor/*`, `data/world3d/sets/hill_manor.json`, `tools/world3d/sets/hill_manor.py`
size: S
gate: -
fetch: art

**Goal** Manor, 18 x 14 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/hill_manor.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-026` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/hill_manor.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-026 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-027 Final light: `ship_slip` (Shipwright)
needs: -
owns: `assets/world3d/sets/ship_slip/*`, `data/world3d/sets/ship_slip.json`, `tools/world3d/sets/ship_slip.py`
size: S
gate: -
fetch: art

**Goal** Shipwright, 15 x 12 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/ship_slip.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-027` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/ship_slip.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-027 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-028 Final light: `sword_hall` (Warriors' guild)
needs: -
owns: `assets/world3d/sets/sword_hall/*`, `data/world3d/sets/sword_hall.json`, `tools/world3d/sets/sword_hall.py`
size: S
gate: -
fetch: art

**Goal** Warriors' guild, 16 x 13 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/sword_hall.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-028` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/sword_hall.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-028 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-029 Final light: `home_cottage` (Hero's cottage)
needs: -
owns: `assets/world3d/sets/home_cottage/*`, `data/world3d/sets/home_cottage.json`, `tools/world3d/sets/home_cottage.py`
size: S
gate: -
fetch: art

**Goal** Hero's cottage, 9 x 8 tiles, one storey, lit for both sides of the street (front and back). Light only: the hero's homes stay closed to towns (`waits`) until the owner comes back to that system. Approved picture: `docs/plans/world_rebuild/buildings/home_cottage.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-029` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/home_cottage.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-029 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-030 Final light: `home_log_cabin` (Hero's log cabin)
needs: -
owns: `assets/world3d/sets/home_log_cabin/*`, `data/world3d/sets/home_log_cabin.json`, `tools/world3d/sets/home_log_cabin.py`
size: S
gate: -
fetch: art

**Goal** Hero's log cabin, 11 x 9 tiles, two storeys, lit for both sides of the street (front and back). Light only: the hero's homes stay closed to towns (`waits`) until the owner comes back to that system. Approved picture: `docs/plans/world_rebuild/buildings/home_log_cabin.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-030` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/home_log_cabin.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-030 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-031 Final light: `home_stone_house` (Hero's stone house)
needs: -
owns: `assets/world3d/sets/home_stone_house/*`, `data/world3d/sets/home_stone_house.json`, `tools/world3d/sets/home_stone_house.py`
size: S
gate: -
fetch: art

**Goal** Hero's stone house, 12 x 10 tiles, two storeys, lit for both sides of the street (front and back). Light only: the hero's homes stay closed to towns (`waits`) until the owner comes back to that system. Approved picture: `docs/plans/world_rebuild/buildings/home_stone_house.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-031` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/home_stone_house.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-031 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-032 Final light: `home_tower` (Hero's tower)
needs: -
owns: `assets/world3d/sets/home_tower/*`, `data/world3d/sets/home_tower.json`, `tools/world3d/sets/home_tower.py`
size: S
gate: -
fetch: art

**Goal** Hero's tower, 11 x 11 tiles, two storeys, lit for both sides of the street (front and back). Light only: the hero's homes stay closed to towns (`waits`) until the owner comes back to that system. Approved picture: `docs/plans/world_rebuild/buildings/home_tower.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-032` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/home_tower.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-032 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-033 Final light: `home_villa` (Hero's villa)
needs: -
owns: `assets/world3d/sets/home_villa/*`, `data/world3d/sets/home_villa.json`, `tools/world3d/sets/home_villa.py`
size: S
gate: -
fetch: art

**Goal** Hero's villa, 15 x 12 tiles, two storeys, lit for both sides of the street (front and back). Light only: the hero's homes stay closed to towns (`waits`) until the owner comes back to that system. Approved picture: `docs/plans/world_rebuild/buildings/home_villa.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-033` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/home_villa.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-033 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-034 Final light: `home_keep` (Hero's keep)
needs: -
owns: `assets/world3d/sets/home_keep/*`, `data/world3d/sets/home_keep.json`, `tools/world3d/sets/home_keep.py`
size: S
gate: -
fetch: art

**Goal** Hero's keep, 18 x 15 tiles, two storeys, lit for both sides of the street (front and back). Light only: the hero's homes stay closed to towns (`waits`) until the owner comes back to that system. Approved picture: `docs/plans/world_rebuild/buildings/home_keep.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-034` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/home_keep.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-034 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-035 Final light: `tavern_corner` (Corner tavern)
needs: -
owns: `assets/world3d/sets/tavern_corner/*`, `data/world3d/sets/tavern_corner.json`, `tools/world3d/sets/tavern_corner.py`
size: S
gate: -
fetch: art

**Goal** Corner tavern, 12 x 12 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/tavern_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-035` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/tavern_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-035 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-036 Final light: `tavern_hearth` (Hearth tavern)
needs: -
owns: `assets/world3d/sets/tavern_hearth/*`, `data/world3d/sets/tavern_hearth.json`, `tools/world3d/sets/tavern_hearth.py`
size: S
gate: -
fetch: art

**Goal** Hearth tavern, 18 x 12 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/tavern_hearth.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-036` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/tavern_hearth.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-036 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-037 Final light: `tavern_gable` (Gable tavern)
needs: -
owns: `assets/world3d/sets/tavern_gable/*`, `data/world3d/sets/tavern_gable.json`, `tools/world3d/sets/tavern_gable.py`
size: S
gate: -
fetch: art

**Goal** Gable tavern, 17 x 12 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/tavern_gable.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-037` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/tavern_gable.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-037 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-038 Final light: `tavern_garden` (Garden tavern)
needs: -
owns: `assets/world3d/sets/tavern_garden/*`, `data/world3d/sets/tavern_garden.json`, `tools/world3d/sets/tavern_garden.py`
size: S
gate: -
fetch: art

**Goal** Garden tavern, 22 x 13 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/tavern_garden.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-038` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/tavern_garden.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-038 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-039 Final light: `villa_terrace` (Terrace villa)
needs: -
owns: `assets/world3d/sets/villa_terrace/*`, `data/world3d/sets/villa_terrace.json`, `tools/world3d/sets/villa_terrace.py`
size: S
gate: -
fetch: art

**Goal** Terrace villa, 13 x 11 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/villa_terrace.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-039` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/villa_terrace.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-039 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-040 Final light: `farmhouse_yard` (farmhouse yard)
needs: -
owns: `assets/world3d/sets/farmhouse_yard/*`, `data/world3d/sets/farmhouse_yard.json`, `tools/world3d/sets/farmhouse_yard.py`
size: S
gate: -
fetch: art

**Goal** farmhouse yard, 12 x 9 tiles, two storeys, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/farmhouse_yard.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-040` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/farmhouse_yard.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-040 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-041 Final light: `barn_porch` (barn porch)
needs: -
owns: `assets/world3d/sets/barn_porch/*`, `data/world3d/sets/barn_porch.json`, `tools/world3d/sets/barn_porch.py`
size: S
gate: -
fetch: art

**Goal** barn porch, 13 x 10 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/barn_porch.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-041` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/barn_porch.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-041 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-042 Final light: `stables_yard` (Stables)
needs: -
owns: `assets/world3d/sets/stables_yard/*`, `data/world3d/sets/stables_yard.json`, `tools/world3d/sets/stables_yard.py`
size: S
gate: -
fetch: art

**Goal** Stables, 14 x 11 tiles, one storey, lit for both sides of the street (front and back). Approved picture: `docs/plans/world_rebuild/buildings/stables_yard.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-042` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/stables_yard.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-042 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-043 Final light: `castle_court` (Castle, court)
needs: -
owns: `assets/world3d/sets/castle_court/*`, `data/world3d/sets/castle_court.json`, `tools/world3d/sets/castle_court.py`
size: S
gate: -
fetch: art

**Goal** Castle, court, 21 x 18 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/castle_court.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-043` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/castle_court.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-043 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-044 Final light: `castle_stepped` (Castle, stepped)
needs: -
owns: `assets/world3d/sets/castle_stepped/*`, `data/world3d/sets/castle_stepped.json`, `tools/world3d/sets/castle_stepped.py`
size: S
gate: -
fetch: art

**Goal** Castle, stepped, 26 x 18 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/castle_stepped.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-044` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/castle_stepped.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-044 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-045 Final light: `castle_towers` (Castle, towers)
needs: -
owns: `assets/world3d/sets/castle_towers/*`, `data/world3d/sets/castle_towers.json`, `tools/world3d/sets/castle_towers.py`
size: S
gate: -
fetch: art

**Goal** Castle, towers, 26 x 18 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/castle_towers.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-045` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/castle_towers.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-045 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-046 Final light: `archer_corner` (Rangers' guild, corner)
needs: -
owns: `assets/world3d/sets/archer_corner/*`, `data/world3d/sets/archer_corner.json`, `tools/world3d/sets/archer_corner.py`
size: S
gate: -
fetch: art

**Goal** Rangers' guild, corner, 17 x 13 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/archer_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-046` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/archer_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-046 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-047 Final light: `archer_hall` (Rangers' guild, one hall)
needs: -
owns: `assets/world3d/sets/archer_hall/*`, `data/world3d/sets/archer_hall.json`, `tools/world3d/sets/archer_hall.py`
size: S
gate: -
fetch: art

**Goal** Rangers' guild, one hall, 17 x 13 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/archer_hall.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-047` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/archer_hall.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-047 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-048 Final light: `barn_corner` (Barn, corner)
needs: -
owns: `assets/world3d/sets/barn_corner/*`, `data/world3d/sets/barn_corner.json`, `tools/world3d/sets/barn_corner.py`
size: S
gate: -
fetch: art

**Goal** Barn, corner, 13 x 11 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/barn_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-048` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/barn_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-048 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-049 Final light: `barn_long` (Barn, long)
needs: -
owns: `assets/world3d/sets/barn_long/*`, `data/world3d/sets/barn_long.json`, `tools/world3d/sets/barn_long.py`
size: S
gate: -
fetch: art

**Goal** Barn, long, 16 x 9 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/barn_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-049` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/barn_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-049 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-050 Final light: `barrack_corner` (Barracks, corner)
needs: -
owns: `assets/world3d/sets/barrack_corner/*`, `data/world3d/sets/barrack_corner.json`, `tools/world3d/sets/barrack_corner.py`
size: S
gate: -
fetch: art

**Goal** Barracks, corner, 14 x 11 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/barrack_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-050` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/barrack_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-050 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-051 Final light: `barrack_long` (Barracks, long)
needs: -
owns: `assets/world3d/sets/barrack_long/*`, `data/world3d/sets/barrack_long.json`, `tools/world3d/sets/barrack_long.py`
size: S
gate: -
fetch: art

**Goal** Barracks, long, 15 x 9 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/barrack_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-051` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/barrack_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-051 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-052 Final light: `bow_corner` (Bowyer, corner)
needs: -
owns: `assets/world3d/sets/bow_corner/*`, `data/world3d/sets/bow_corner.json`, `tools/world3d/sets/bow_corner.py`
size: S
gate: -
fetch: art

**Goal** Bowyer, corner, 14 x 10 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/bow_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-052` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/bow_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-052 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-053 Final light: `bow_long` (Bowyer, long)
needs: -
owns: `assets/world3d/sets/bow_long/*`, `data/world3d/sets/bow_long.json`, `tools/world3d/sets/bow_long.py`
size: S
gate: -
fetch: art

**Goal** Bowyer, long, 15 x 8 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/bow_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-053` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/bow_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-053 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-054 Final light: `brew_corner` (Alchemist, corner)
needs: -
owns: `assets/world3d/sets/brew_corner/*`, `data/world3d/sets/brew_corner.json`, `tools/world3d/sets/brew_corner.py`
size: S
gate: -
fetch: art

**Goal** Alchemist, corner, 13 x 11 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/brew_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-054` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/brew_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-054 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-055 Final light: `brew_long` (Alchemist, long)
needs: -
owns: `assets/world3d/sets/brew_long/*`, `data/world3d/sets/brew_long.json`, `tools/world3d/sets/brew_long.py`
size: S
gate: -
fetch: art

**Goal** Alchemist, long, 13 x 7 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/brew_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-055` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/brew_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-055 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-056 Final light: `cloth_hall` (Tailor, one hall)
needs: -
owns: `assets/world3d/sets/cloth_hall/*`, `data/world3d/sets/cloth_hall.json`, `tools/world3d/sets/cloth_hall.py`
size: S
gate: -
fetch: art

**Goal** Tailor, one hall, 11 x 9 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/cloth_hall.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-056` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/cloth_hall.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-056 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-057 Final light: `cloth_tee` (Tailor, gable in the middle)
needs: -
owns: `assets/world3d/sets/cloth_tee/*`, `data/world3d/sets/cloth_tee.json`, `tools/world3d/sets/cloth_tee.py`
size: S
gate: -
fetch: art

**Goal** Tailor, gable in the middle, 15 x 9 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/cloth_tee.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-057` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/cloth_tee.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-057 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-058 Final light: `coin_hall` (Bank, one hall)
needs: -
owns: `assets/world3d/sets/coin_hall/*`, `data/world3d/sets/coin_hall.json`, `tools/world3d/sets/coin_hall.py`
size: S
gate: -
fetch: art

**Goal** Bank, one hall, 13 x 11 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/coin_hall.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-058` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/coin_hall.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-058 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-059 Final light: `coin_tee` (Bank, gable in the middle)
needs: -
owns: `assets/world3d/sets/coin_tee/*`, `data/world3d/sets/coin_tee.json`, `tools/world3d/sets/coin_tee.py`
size: S
gate: -
fetch: art

**Goal** Bank, gable in the middle, 17 x 11 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/coin_tee.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-059` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/coin_tee.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-059 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-060 Final light: `dance_long` (Brothel, one hall)
needs: -
owns: `assets/world3d/sets/dance_long/*`, `data/world3d/sets/dance_long.json`, `tools/world3d/sets/dance_long.py`
size: S
gate: -
fetch: art

**Goal** Brothel, one hall, 13 x 11 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/dance_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-060` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/dance_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-060 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-061 Final light: `dance_tee` (Brothel, gable in the middle)
needs: -
owns: `assets/world3d/sets/dance_tee/*`, `data/world3d/sets/dance_tee.json`, `tools/world3d/sets/dance_tee.py`
size: S
gate: -
fetch: art

**Goal** Brothel, gable in the middle, 17 x 11 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/dance_tee.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-061` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/dance_tee.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-061 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-062 Final light: `farmhouse_corner` (Farmhouse, corner)
needs: -
owns: `assets/world3d/sets/farmhouse_corner/*`, `data/world3d/sets/farmhouse_corner.json`, `tools/world3d/sets/farmhouse_corner.py`
size: S
gate: -
fetch: art

**Goal** Farmhouse, corner, 13 x 11 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/farmhouse_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-062` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/farmhouse_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-062 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-063 Final light: `farmhouse_long` (Farmhouse, long)
needs: -
owns: `assets/world3d/sets/farmhouse_long/*`, `data/world3d/sets/farmhouse_long.json`, `tools/world3d/sets/farmhouse_long.py`
size: S
gate: -
fetch: art

**Goal** Farmhouse, long, 16 x 8 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/farmhouse_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-063` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/farmhouse_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-063 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-064 Final light: `fish_corner` (Fishmonger, corner)
needs: -
owns: `assets/world3d/sets/fish_corner/*`, `data/world3d/sets/fish_corner.json`, `tools/world3d/sets/fish_corner.py`
size: S
gate: -
fetch: art

**Goal** Fishmonger, corner, 12 x 9 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/fish_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-064` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/fish_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-064 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-065 Final light: `fish_long` (Fishmonger, long)
needs: -
owns: `assets/world3d/sets/fish_long/*`, `data/world3d/sets/fish_long.json`, `tools/world3d/sets/fish_long.py`
size: S
gate: -
fetch: art

**Goal** Fishmonger, long, 13 x 8 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/fish_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-065` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/fish_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-065 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-066 Final light: `heal_corner` (Hospital, corner)
needs: -
owns: `assets/world3d/sets/heal_corner/*`, `data/world3d/sets/heal_corner.json`, `tools/world3d/sets/heal_corner.py`
size: S
gate: -
fetch: art

**Goal** Hospital, corner, 14 x 11 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/heal_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-066` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/heal_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-066 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-067 Final light: `heal_hall` (Hospital, one hall)
needs: -
owns: `assets/world3d/sets/heal_hall/*`, `data/world3d/sets/heal_hall.json`, `tools/world3d/sets/heal_hall.py`
size: S
gate: -
fetch: art

**Goal** Hospital, one hall, 14 x 11 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/heal_hall.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-067` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/heal_hall.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-067 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-068 Final light: `jail_corner` (Jail, corner)
needs: -
owns: `assets/world3d/sets/jail_corner/*`, `data/world3d/sets/jail_corner.json`, `tools/world3d/sets/jail_corner.py`
size: S
gate: -
fetch: art

**Goal** Jail, corner, 13 x 11 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/jail_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-068` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/jail_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-068 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-069 Final light: `jail_long` (Jail, long)
needs: -
owns: `assets/world3d/sets/jail_long/*`, `data/world3d/sets/jail_long.json`, `tools/world3d/sets/jail_long.py`
size: S
gate: -
fetch: art

**Goal** Jail, long, 19 x 7 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/jail_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-069` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/jail_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-069 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-070 Final light: `lane_corner` (Town house, corner)
needs: -
owns: `assets/world3d/sets/lane_corner/*`, `data/world3d/sets/lane_corner.json`, `tools/world3d/sets/lane_corner.py`
size: S
gate: -
fetch: art

**Goal** Town house, corner, 11 x 10 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/lane_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-070` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/lane_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-070 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-071 Final light: `lane_tall` (Town house, tall)
needs: -
owns: `assets/world3d/sets/lane_tall/*`, `data/world3d/sets/lane_tall.json`, `tools/world3d/sets/lane_tall.py`
size: S
gate: -
fetch: art

**Goal** Town house, tall, 8 x 10 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/lane_tall.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-071` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/lane_tall.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-071 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-072 Final light: `larder_corner` (Provisioner, corner)
needs: -
owns: `assets/world3d/sets/larder_corner/*`, `data/world3d/sets/larder_corner.json`, `tools/world3d/sets/larder_corner.py`
size: S
gate: -
fetch: art

**Goal** Provisioner, corner, 12 x 10 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/larder_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-072` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/larder_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-072 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-073 Final light: `larder_long` (Provisioner, long)
needs: -
owns: `assets/world3d/sets/larder_long/*`, `data/world3d/sets/larder_long.json`, `tools/world3d/sets/larder_long.py`
size: S
gate: -
fetch: art

**Goal** Provisioner, long, 13 x 7 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/larder_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-073` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/larder_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-073 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-074 Final light: `manor_corner` (Manor, corner)
needs: -
owns: `assets/world3d/sets/manor_corner/*`, `data/world3d/sets/manor_corner.json`, `tools/world3d/sets/manor_corner.py`
size: S
gate: -
fetch: art

**Goal** Manor, corner, 18 x 14 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/manor_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-074` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/manor_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-074 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-075 Final light: `manor_court` (Manor, garden court)
needs: -
owns: `assets/world3d/sets/manor_court/*`, `data/world3d/sets/manor_court.json`, `tools/world3d/sets/manor_court.py`
size: S
gate: -
fetch: art

**Goal** Manor, garden court, 18 x 14 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/manor_court.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-075` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/manor_court.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-075 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-076 Final light: `pit_lane` (Fighting pit, long)
needs: -
owns: `assets/world3d/sets/pit_lane/*`, `data/world3d/sets/pit_lane.json`, `tools/world3d/sets/pit_lane.py`
size: S
gate: -
fetch: art

**Goal** Fighting pit, long, 19 x 12 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/pit_lane.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-076` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/pit_lane.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-076 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-077 Final light: `pit_sunken` (Fighting pit, sunken)
needs: -
owns: `assets/world3d/sets/pit_sunken/*`, `data/world3d/sets/pit_sunken.json`, `tools/world3d/sets/pit_sunken.py`
size: S
gate: -
fetch: art

**Goal** Fighting pit, sunken, 17 x 12 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/pit_sunken.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-077` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/pit_sunken.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-077 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-078 Final light: `quill_corner` (Scribe, corner)
needs: -
owns: `assets/world3d/sets/quill_corner/*`, `data/world3d/sets/quill_corner.json`, `tools/world3d/sets/quill_corner.py`
size: S
gate: -
fetch: art

**Goal** Scribe, corner, 14 x 11 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/quill_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-078` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/quill_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-078 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-079 Final light: `quill_long` (Scribe, long)
needs: -
owns: `assets/world3d/sets/quill_long/*`, `data/world3d/sets/quill_long.json`, `tools/world3d/sets/quill_long.py`
size: S
gate: -
fetch: art

**Goal** Scribe, long, 14 x 9 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/quill_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-079` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/quill_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-079 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-080 Final light: `shack_corner` (Shack, corner)
needs: -
owns: `assets/world3d/sets/shack_corner/*`, `data/world3d/sets/shack_corner.json`, `tools/world3d/sets/shack_corner.py`
size: S
gate: -
fetch: art

**Goal** Shack, corner, 9 x 8 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/shack_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-080` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/shack_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-080 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-081 Final light: `shack_long` (Shack, long)
needs: -
owns: `assets/world3d/sets/shack_long/*`, `data/world3d/sets/shack_long.json`, `tools/world3d/sets/shack_long.py`
size: S
gate: -
fetch: art

**Goal** Shack, long, 9 x 6 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/shack_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-081` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/shack_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-081 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-082 Final light: `shed_corner` (Shed, corner)
needs: -
owns: `assets/world3d/sets/shed_corner/*`, `data/world3d/sets/shed_corner.json`, `tools/world3d/sets/shed_corner.py`
size: S
gate: -
fetch: art

**Goal** Shed, corner, 8 x 7 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/shed_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-082` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/shed_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-082 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-083 Final light: `shed_long` (Shed, long)
needs: -
owns: `assets/world3d/sets/shed_long/*`, `data/world3d/sets/shed_long.json`, `tools/world3d/sets/shed_long.py`
size: S
gate: -
fetch: art

**Goal** Shed, long, 8 x 5 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/shed_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-083` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/shed_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-083 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-084 Final light: `smithy_long` (Smithy, long)
needs: -
owns: `assets/world3d/sets/smithy_long/*`, `data/world3d/sets/smithy_long.json`, `tools/world3d/sets/smithy_long.py`
size: S
gate: -
fetch: art

**Goal** Smithy, long, 16 x 8 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/smithy_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-084` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/smithy_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-084 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-085 Final light: `smithy_west` (Smithy, corner)
needs: -
owns: `assets/world3d/sets/smithy_west/*`, `data/world3d/sets/smithy_west.json`, `tools/world3d/sets/smithy_west.py`
size: S
gate: -
fetch: art

**Goal** Smithy, corner, 13 x 10 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/smithy_west.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-085` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/smithy_west.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-085 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-086 Final light: `stables_long` (Stables, long)
needs: -
owns: `assets/world3d/sets/stables_long/*`, `data/world3d/sets/stables_long.json`, `tools/world3d/sets/stables_long.py`
size: S
gate: -
fetch: art

**Goal** Stables, long, 13 x 13 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/stables_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-086` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/stables_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-086 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-087 Final light: `stables_tee` (Stables, T-shaped)
needs: -
owns: `assets/world3d/sets/stables_tee/*`, `data/world3d/sets/stables_tee.json`, `tools/world3d/sets/stables_tee.py`
size: S
gate: -
fetch: art

**Goal** Stables, T-shaped, 16 x 11 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/stables_tee.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-087` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/stables_tee.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-087 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-088 Final light: `star_corner` (Mages' guild, corner)
needs: -
owns: `assets/world3d/sets/star_corner/*`, `data/world3d/sets/star_corner.json`, `tools/world3d/sets/star_corner.py`
size: S
gate: -
fetch: art

**Goal** Mages' guild, corner, 16 x 13 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/star_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-088` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/star_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-088 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-089 Final light: `star_west` (Mages' guild, wing in the west)
needs: -
owns: `assets/world3d/sets/star_west/*`, `data/world3d/sets/star_west.json`, `tools/world3d/sets/star_west.py`
size: S
gate: -
fetch: art

**Goal** Mages' guild, wing in the west, 16 x 13 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/star_west.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-089` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/star_west.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-089 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-090 Final light: `store_long` (Storehouse, long)
needs: -
owns: `assets/world3d/sets/store_long/*`, `data/world3d/sets/store_long.json`, `tools/world3d/sets/store_long.py`
size: S
gate: -
fetch: art

**Goal** Storehouse, long, 12 x 7 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/store_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-090` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/store_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-090 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-091 Final light: `store_tee` (Storehouse, T-shaped)
needs: -
owns: `assets/world3d/sets/store_tee/*`, `data/world3d/sets/store_tee.json`, `tools/world3d/sets/store_tee.py`
size: S
gate: -
fetch: art

**Goal** Storehouse, T-shaped, 12 x 9 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/store_tee.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-091` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/store_tee.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-091 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-092 Final light: `temple_corner` (Temple, corner)
needs: -
owns: `assets/world3d/sets/temple_corner/*`, `data/world3d/sets/temple_corner.json`, `tools/world3d/sets/temple_corner.py`
size: S
gate: -
fetch: art

**Goal** Temple, corner, 13 x 18 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/temple_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-092` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/temple_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-092 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-093 Final light: `temple_long` (Temple, long)
needs: -
owns: `assets/world3d/sets/temple_long/*`, `data/world3d/sets/temple_long.json`, `tools/world3d/sets/temple_long.py`
size: S
gate: -
fetch: art

**Goal** Temple, long, 16 x 8 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/temple_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-093` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/temple_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-093 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-094 Final light: `timber_corner` (Carpenter, corner)
needs: -
owns: `assets/world3d/sets/timber_corner/*`, `data/world3d/sets/timber_corner.json`, `tools/world3d/sets/timber_corner.py`
size: S
gate: -
fetch: art

**Goal** Carpenter, corner, 15 x 10 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/timber_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-094` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/timber_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-094 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-095 Final light: `timber_hall` (Carpenter, one hall)
needs: -
owns: `assets/world3d/sets/timber_hall/*`, `data/world3d/sets/timber_hall.json`, `tools/world3d/sets/timber_hall.py`
size: S
gate: -
fetch: art

**Goal** Carpenter, one hall, 13 x 10 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/timber_hall.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-095` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/timber_hall.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-095 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-096 Final light: `trader_corner` (Trader's yard, corner)
needs: -
owns: `assets/world3d/sets/trader_corner/*`, `data/world3d/sets/trader_corner.json`, `tools/world3d/sets/trader_corner.py`
size: S
gate: -
fetch: art

**Goal** Trader's yard, corner, 15 x 13 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/trader_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-096` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/trader_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-096 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-097 Final light: `trader_long` (Trader's yard, long store)
needs: -
owns: `assets/world3d/sets/trader_long/*`, `data/world3d/sets/trader_long.json`, `tools/world3d/sets/trader_long.py`
size: S
gate: -
fetch: art

**Goal** Trader's yard, long store, 15 x 8 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/trader_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-097` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/trader_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-097 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-098 Final light: `villa_corner` (Villa, corner)
needs: -
owns: `assets/world3d/sets/villa_corner/*`, `data/world3d/sets/villa_corner.json`, `tools/world3d/sets/villa_corner.py`
size: S
gate: -
fetch: art

**Goal** Villa, corner, 14 x 12 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/villa_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-098` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/villa_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-098 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-099 Final light: `villa_long` (Villa, long)
needs: -
owns: `assets/world3d/sets/villa_long/*`, `data/world3d/sets/villa_long.json`, `tools/world3d/sets/villa_long.py`
size: S
gate: -
fetch: art

**Goal** Villa, long, 16 x 9 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/villa_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-099` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/villa_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-099 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-100 Final light: `warehouse_corner` (Warehouse, corner)
needs: -
owns: `assets/world3d/sets/warehouse_corner/*`, `data/world3d/sets/warehouse_corner.json`, `tools/world3d/sets/warehouse_corner.py`
size: S
gate: -
fetch: art

**Goal** Warehouse, corner, 14 x 11 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/warehouse_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-100` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/warehouse_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-100 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-101 Final light: `warehouse_long` (Warehouse, long)
needs: -
owns: `assets/world3d/sets/warehouse_long/*`, `data/world3d/sets/warehouse_long.json`, `tools/world3d/sets/warehouse_long.py`
size: S
gate: -
fetch: art

**Goal** Warehouse, long, 15 x 9 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/warehouse_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-101` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/warehouse_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-101 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-102 Final light: `wares_corner` (General store, corner)
needs: -
owns: `assets/world3d/sets/wares_corner/*`, `data/world3d/sets/wares_corner.json`, `tools/world3d/sets/wares_corner.py`
size: S
gate: -
fetch: art

**Goal** General store, corner, 13 x 10 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/wares_corner.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-102` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/wares_corner.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-102 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-103 Final light: `wares_long` (General store, long)
needs: -
owns: `assets/world3d/sets/wares_long/*`, `data/world3d/sets/wares_long.json`, `tools/world3d/sets/wares_long.py`
size: S
gate: -
fetch: art

**Goal** General store, long, 13 x 9 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/wares_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-103` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/wares_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-103 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-104 Final light: `ship_long` (Shipwright, long boathouse)
needs: -
owns: `assets/world3d/sets/ship_long/*`, `data/world3d/sets/ship_long.json`, `tools/world3d/sets/ship_long.py`
size: S
gate: -
fetch: art

**Goal** Shipwright, long boathouse, 16 x 14 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/ship_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-104` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/ship_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-104 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-105 Final light: `ship_tee` (Shipwright, three wings)
needs: -
owns: `assets/world3d/sets/ship_tee/*`, `data/world3d/sets/ship_tee.json`, `tools/world3d/sets/ship_tee.py`
size: S
gate: -
fetch: art

**Goal** Shipwright, three wings, 17 x 13 tiles, one storey, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/ship_tee.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-105` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/ship_tee.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-105 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-106 Final light: `sword_long` (Warriors' guild, long hall)
needs: -
owns: `assets/world3d/sets/sword_long/*`, `data/world3d/sets/sword_long.json`, `tools/world3d/sets/sword_long.py`
size: S
gate: -
fetch: art

**Goal** Warriors' guild, long hall, 16 x 15 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/sword_long.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-106` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/sword_long.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-106 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-107 Final light: `sword_tee` (Warriors' guild, entrance bay)
needs: -
owns: `assets/world3d/sets/sword_tee/*`, `data/world3d/sets/sword_tee.json`, `tools/world3d/sets/sword_tee.py`
size: S
gate: -
fetch: art

**Goal** Warriors' guild, entrance bay, 17 x 13 tiles, two storeys, lit from the front only. Approved picture: `docs/plans/world_rebuild/buildings/sword_tee.jpg`.

**Read first** `BAKING.md`.

**Steps**
1. `python tools/world3d/bake.py batch --as NAME --task S6-107` (or without `--task`: the next open ones), in the background.
2. Look at `build/bake/sword_tee.jpg` beside the approved picture.
3. `python tools/world3d/bake.py finish S6-107 --looked "what you saw"`.

**Checks**
- `finish` ran to its end: gate, building tests, push, done.

### S6-108 All buildings are lit: the last look
needs: S6-001, S6-002, S6-003, S6-004, S6-005, S6-006, S6-007, S6-008, S6-009, S6-010, S6-011, S6-012, S6-013, S6-014, S6-015, S6-016, S6-017, S6-018, S6-019, S6-020, S6-021, S6-022, S6-023, S6-024, S6-025, S6-026, S6-027, S6-028, S6-029, S6-030, S6-031, S6-032, S6-033, S6-034, S6-035, S6-036, S6-037, S6-038, S6-039, S6-040, S6-041, S6-042, S6-043, S6-044, S6-045, S6-046, S6-047, S6-048, S6-049, S6-050, S6-051, S6-052, S6-053, S6-054, S6-055, S6-056, S6-057, S6-058, S6-059, S6-060, S6-061, S6-062, S6-063, S6-064, S6-065, S6-066, S6-067, S6-068, S6-069, S6-070, S6-071, S6-072, S6-073, S6-074, S6-075, S6-076, S6-077, S6-078, S6-079, S6-080, S6-081, S6-082, S6-083, S6-084, S6-085, S6-086, S6-087, S6-088, S6-089, S6-090, S6-091, S6-092, S6-093, S6-094, S6-095, S6-096, S6-097, S6-098, S6-099, S6-100, S6-101, S6-102, S6-103, S6-104, S6-105, S6-106, S6-107
owns: `docs/plans/world_rebuild/BUILDINGS.md`, `docs/plans/world_rebuild/BAKING.md`, `docs/plans/world_rebuild/SETS.md`, `assets/world3d/library/*`
size: M
gate: -

**Goal** Nothing is left over from the baking. (First meant for the building agent, who bakes no more. Nobody has done it by 1 January 2027: it is the new coordinator's first task, unless the owner says otherwise.)

**Read first** `BAKING.md` part 7, `BUILDINGS.md` part 11.

**Steps**
1. `python tools/world3d/check_set.py --all --no-critic --quiet`: only the lines that `KNOWN` in `tools/world3d/bake.py` names.
2. The old pictures of the crafting stations (layers 11 to 20 of `models_in`) go only now, when no building uses them any more.
3. The building tests, then the whole suite. "world3d: the kit tavern opens like a set" failed before (9 meshes, limit 8: the hanging sign).
4. Walk through a town of world 7 and world 9 in the running game, by day and at night.
5. The brothels' bedroom without a way in (`dance_hall`, `dance_long`, `dance_tee`), the desert towns and the repeated shapes: `handover/2027-01-01/HANDOVER.md`, part 5, numbers 1 to 3. A repair that changes how something looks is shown to the owner first.
6. Tell the owner what you saw, with one picture of a whole town by day and one at night, and bring `BUILDINGS.md` part 11 up to date.

**Checks**
- `check_set.py --all` and the test suite as said above, with what they printed in the proof.
