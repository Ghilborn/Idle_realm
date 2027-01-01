> **History.** The newest hand-over is named at the top of `docs/plans/world_rebuild/START.md`. Do not start from it.

# 3D world rebuild: hand-over of 30 December 2026

The first thing a coordinator reads. It replaces the hand-over of 29 December. Every entry was checked on 30 December against `world3d` at 76158592, the owner's recorded answers and the helpers' notes. **Done** means here: on GitHub and approved by the owner. Times are UTC-7.

## 1. Where it stands

| Stage | Done | A part is in | What it still needs |
|---|---|---|---|
| 1 Tavern on the phone | 23 of 23 | | |
| 2 One real street | 42 of 42 | | Speed was moved to the end |
| 3 Whole towns | 16 of 35 | | 16 building tasks (building agent), then S3-33 to S3-35 |
| 4 Meadow and forest | 4 of 13 | 7 | Rivers, small rests, then S4-13 and S4-14 |
| 5 Everything else | 12 of 35 | 8 | Spells, desert buildings, homes, boats, poses, the finish |

97 of 148 tasks are done; on 29 December the board said 77. Eleven of the 20 are work of 29 and 30 December, nine are older; none could be closed, because a task they need on paper was open.

**What players see:** still the old view. The 3D view is a setting that is off (`view3d`), and new towns come only with layout version 9 (`--view3d=1 --layout=9`). Both become the default with S3-35, after the owner's yes to the whole.

## 2. Who works on what now

| Who | What | Task |
|---|---|---|
| Cloud helper "countryside" | Rivers with waterfalls: softens the two weak spots, full tests, push. Then the last rests of stage 4 | S4-07 |
| Cloud helper "town-speed" | Speed for what every town shares: people and stalls far away, shadows, game logic, textures | S5-26 |
| Cloud helper "spells" | The twelve spells | S5-22 |
| Building agent on the owner's PC (worktree `A:/IdleRealm_w3lights`) | All buildings and their rooms, the hero's homes, the bigger wagon | S3-14 to S3-30, S3-36, S5-20, S5-21 |

All of them push to `world3d`. The owner manages the building agent: don't contact it, don't change its claims.

## 3. All open items

### Being worked on
| What | Who | Waits for |
|---|---|---|
| Rivers and waterfalls, version 2 (S4-07) | countryside | Softening and full tests; the owner's yes is given |
| Twelve spells (S5-22) | spells | The work, then the owner's yes to each |
| Speed, parts 1 to 4 (S5-26) | town-speed | The work; anything that looks different needs the owner's yes |
| Town buildings, the hero's homes, castles' leftovers (part 5) | building agent | The owner, one building at a time |

### Waits for the owner
| What | Task |
|---|---|
| Garden tavern with its longer terrace, and the hearth tavern: yes or no to their last pictures. Both are in use at the owner's word | S3-14 |
| Snow caps on the mountains: yes or no | S5-07 |
| Crypt: does the yes to the rooms cover the 19 of 38 pieces that still come from the sheet refused on 28 December? | S5-12 |
| Desert villa, tavern, temple, covered market, and desert outsides for guilds and castles: who makes them, and when | S5-31 to S5-33 |
| Six outdoor models made new on 28 December (`tools/world3d/fine/farm.py`): never answered. Unclear whether the yes to the villages covers them | S3-13 |
| The crops: the owner's own farming update | S5-17 |
| The corrupted oasis and the Sunken Maw: the owner thinks the dungeon over | S5-14 |

### Nobody has it yet
| What | Task | Waits for |
|---|---|---|
| Rivers that reach the sea, lakes | S4-07 | The push of version 2 |
| Bridges, carts and traders on the roads | S4-06 | The rivers |
| Felled trees leave a stump and tip over; young, old and autumn trees | S4-02 | Free to start |
| Far versions of trees | S4-01 | Best with the speed work |
| Ore rocks that glint and shrink, light patches under crowns | S4-05, S4-11 | Free to start |
| By day in the country: sun shafts, butterflies, birds, deer | S4-10 | Free to start |
| Swamp: check that every `bog_` name has a piece; then the swamp as a signature place | S5-02, S5-03 | Free to start; pictures at the end |
| Desert: moving sand, dust devils, sandstorm, heat shimmer | S5-04 | Free to start |
| Mountains: the hollow a mined rock leaves | S5-07 | Free to start |
| The hero's boat in 3D, wake and lantern | S5-09 | Free to start |
| Hero: leaves kicked up, finds that shine, light at a new level, ghost look | S5-23 | Free to start |
| The hero's land, furniture he can buy | S5-18, S5-19 | The homes (building agent) |
| Every pose in the right place | S5-24 | The homes |
| Whole desert cities and villages shown to the owner | S5-36 | S5-31 to S5-33 |

"Free to start" still means: one sample, the owner's yes, then the rest.

### At the very end, in this order
1. The buildings' share of the speed work (S3-33, S5-26). The list of heavy places stands in S5-26.
2. Random checks: 120 street corners (S3-34), 120 views of the country (S4-13), the swamp (S5-03), later 400 of the whole world (S5-28).
3. Full tests, with the newest `main` merged in.
4. Phone test by the owner. The last one, 28 December at Medium on a Pixel 8: 17 to 21 frames a second, the goal is 30. Nothing made since has been on a phone.
5. The owner's walk and final yes: town (S3-35), country (S4-14). Then the 3D world becomes the game and goes into `main`.
6. The old art leaves (S5-27, the list is shown first), release (S5-29).

## 4. New since 29 December, all approved

| What | Commit | Look at it, or switch it off |
|---|---|---|
| City gates | a2c8d233 | |
| Beside the roads; the hero's traces | 5dd2ff41, 780212fc | `--only=beside`; `--herofx=0` |
| Villages with guests at the tables | eef02081 | `--only=villages` |
| Desert homes and trades | 2f08c99f | `--desertshapes=0` |
| Bandit camps; watch mode | e2fb8008, f167b21e | `--camps=0`; `--watch=5` starts it after 5 s |
| Dense wood; nights; oases; docks | 6cef2249 | `--wood3d=0`; `--wildnight=0`; `--oasis3d=0`; `--docks3d=0` |
| Ponds; the other nine wild plants | b1c8222b | `--ponds=0`, `--shore3d=0` |
| Open sea and beaches; four more ruins | 2cbc4260 | `--surf3d=0` |
| Market square | 76158592 | `--only=market`, `data/settlement/market.json` |

`--only=` picks tests; the others are launch options after `--`.

## 5. Entries that are the building agent's own to update

**Brought up to date on 31 December:** all buildings are approved by the owner and on GitHub, their tasks of stage 3 are done, and what is left of them is their final light: stage 6 of the board, guide `../../BAKING.md`. The list below is history.

Left as they are on purpose. What GitHub and the owner's answers of 29 December show:
- **S3-18** says "on this PC, not pushed": the three castles are on GitHub and approved (794120cf). Left: "Left on the castles" in the hand-over of 29 December.
- **S3-14** is still claimed by a helper of 27 December. `tavern_gable` and `tavern_corner` are approved and in; the garden and hearth taverns wait for the owner.
- **S3-21** jail, **S3-26** stables, **S3-29** temple, **S3-30** barns, **S3-36** fighting pit, and smithy and store (**S3-19**) are approved in the older kit's look. The rest of S3-21, S3-26 and S3-30 is open.
- **S3-15** inns and the jeweler of **S3-25** are out of the game.
- `BUILDINGS.md` part 11 is its list of what is still to be made. The main chat noted on 30 December that 35 buildings were finished on the PC and waited for the owner; nothing of that is on GitHub, so nothing of it is counted here.
- The wagon in the yards of taverns and stores (`st_wagon_empty`, `yards.json`, 4 x 2 cells) is still the small one. The owner's bigger one is 1.45 times that. When it comes, `"least": 1.45` in `market.json` can go and `st_market_wagon*` is baked again.

When its branch meets the new board: take GitHub's `board.py` and `board_state.json`, repeat its own notes with `board.py`, then `board.py board`.

## 6. Known faults

- The last full run (30 December, for the square): 604 of 611 tests pass. The 7 others failed before too: four about the castle of world 7 without rooms, one lamp in world 7 at (169, 154), the tables of a store, one tavern of the kit that leans. A note about the castle was written for the building agent.
- "The houses of the town stand" fails now and then after "a name does not hang over the roof"; "startup stays within budget" fails when run alone.
- A tiny black spot in the canvas of the owner's tent (`st_tent`); coloured dots of one pixel in an oak's crown at night; a bog hut's lit window stays when its roof turns see-through (cell 464,24).
- Old saves with a bandit camp get the new camp when they load: not tested. Renting the hero's market stall and selling for a week: not played through.

## 7. Good to know

- **The board** has two new commands (30 December): `claim --early "the owner's words"` for a task whose turn has not come, and `part` for an approved part of an open task. Never write into `BOARD.md`: that was done on 30 December, and the lines would have been lost at the next change (they are in the board now). A helper with an older `board.py` writes the page without the `[+]` rows; nothing is lost: fetch, then `board.py board`.
- `agent/underground` and `agent/effects-weather` are fully in `world3d` (the first as one commit, ea89dcb5, so git does not say so). `main` is merged up to 06b99bcf. Not merged: `claude/farming-plants-handover` (crops).
- Cloud helpers may install Godot, Blender and a graphics driver on their own machines (the owner's yes for all). Set-up: `HELPER.md`. Clone with `--filter=blob:none` and without `--depth`.
- Two pictures rendered side by side take ten times as long as one after the other.
- Pictures shown to the owner and the list of waiting pieces lie in the project folder of the main chat (`world3d/review`, `waiting_*.md`), not in the repository. The unpushed state of a helper's work lies in `world3d/parked`.
- Dev views, seed 7: waterfall `--cell=-289,113`, oasis `--cell=-273,-241`, docks `--cell=78,-57`, dense wood `--cell=-346,214`.
