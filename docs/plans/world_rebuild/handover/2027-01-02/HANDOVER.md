# 3D world rebuild: hand-over of 2 January 2027 (morning)

The first thing a new coordinator reads. Written in the night of 1 to 2 January, after the owner went to bed; `git log origin/world3d` shows what came later. **In** means: approved by the owner and on `world3d`. Times are UTC-7.

What still holds and is not repeated here: how the baked buildings work (`../2027-01-01/HANDOVER.md`, part 4), what is good to know (part 6 there), the pictures of what was approved (`../2027-01-01/approved/`). The owner's newest words: `../2027-01-01/OWNER_ANSWERS.md`, new ones go to its end. The prompt that starts a new coordinator: `COORDINATOR_PROMPT.md` beside this page.

## 1. Where it stands

| Stage | What it still needs |
|---|---|
| 1, 2 | Nothing |
| 3 Towns | Only the end: S3-33 speed, S3-34 random check, S3-35 the owner's walk |
| 4 Country | Only the end: S4-01 far versions of trees, S4-13 check, S4-14 the owner's walk |
| 5 Everything else | Part 3 below |
| 6 Light of the buildings | Done. S6-108 stays open for the filled farm yards (a sample) |

Players still see the old view; the 3D view is a setting that is off (`view3d`), new towns come with `--layout=9`. That changes with S3-35.

**Whole test suite: 650 of 650** on f91a08bd (2 January, 23:05); after it only the wagon of the farms moved a little, the 42 tests round farms, yards and layouts passed again.

## 2. What came in on 1 and 2 January

| Piece | Task | Off with |
|---|---|---|
| Houses that never appeared in a full town; the brothels' shut bedroom; 16 ragged townsfolk; hut window, tent | S6-108 | |
| Desert houses: approved outside as a shell round the baked rooms, sandstone castle, sand walls inside, clay tiles, no timber beams outside | S5-36 | `--desertcity=0` |
| Homes in other walls and roofs (`home_coat.gd`) | S6-108 | `--homecoats=0` |
| Farms outside the towns from the approved farmhouses and barns, full-size wagon with its shafts to the yard (`SettlementLayout.farm_sets`, `barn_wagon.gd`) | S6-108 | `--farmsets=0` |
| Hill beside the falls | S4-07 | `--fallhill=0` |
| Felled trees, fading stumps, young, old and autumn trees, closed oak foot | S4-02 | `--felled=0` |
| Light through the leaves | S4-05 | |
| Travellers and traders on the roads | S4-06 | |
| Butterflies by day (`wild_day.gd`) | S4-10 | |
| The hero's boat; line and float in 3D, a new cast after each catch | S5-09 | `--boat3d=0 --fishing3d=0` |
| Hollows where rock was mined | S5-07 | |
| Bigger yard wagon | S3-11 | |
| Living fish in rivers, streams, ponds, lakes, swamps and oases, at most 6 in view; new pictures of the 20 caught kinds (`fish_layer.gd`) | S5-37 | `--fish3d=0` |

## 3. Open

### Waits for the owner (the review page of the morning)
Each lies packed in the project folder `world3d/parked/`, with a README, and comes in only after a yes. Hand-in folder: `world3d/review/night_0102/`.

| Sample | Task | After a yes |
|---|---|---|
| The farms with filled yards, four kinds, a lamppost in each | S6-108 | `parked/S6-108/farm_yard.patch`, test "farms"; then S6-108 is done |
| Real chest and map on the catch sign | S5-09 | `parked/S5-09/treasure_pictures.patch` (pictures only) |
| Fishing from dry land, casting away from the shore | S5-09 | `parked/S5-09-dry`; then S5-09 is done |
| Should the sunbeams at the cave exits go too? | S5-11 | Yes: `parked/S5-11/cave_beams_off.patch`. The bog and oasis grottoes have some as well (`bog_oasis_3d.gd`): ask about them with it |
| Broken cart and bubbling sludge of the swamp cave, version 2 | S5-02 | `parked/S5-02/S5-02_v2.patch`; then S5-02 is done and S5-03 can start |
| Desert taverns without timber beams | S5-36 | then only the last look at a whole desert city and village |
| Moving sand, dust devils, sandstorm | S5-04 | |
| The sea fish (S5-37): not made yet; all other waters are in | S5-37 | then the shores and the sea |
| Calm animals: deer, moose, goats, wild turkeys, ducks, vultures | S5-38 | `parked/S5-38` |

### Free to start, one sample first
- **S5-39** a new show for a rare find. Things on the ground do not shine.
- **S5-03** the swamp as a signature place, after S5-02.

### Waits for the owner to bring it up
Crops (S5-17), the hero's land and homes, furniture to buy, poses (S5-18 to S5-21, S5-24), Heal, corrupted oasis (S5-14; the new desert dungeon is the building agent's), desert villa, tavern, temple and outsides (S5-31, S5-33).

### Refused for good
Covered market, ore rocks above ground, sunbeams in the country, kicked-up leaves, shining things on the ground, light at a new level, ghost look, snow, oryx, mushroom trees that fall, timber beams in the desert, version 1 of the swamp cave's cart and sludge.

### At the very end, in this order
1. **Speed** (S3-33, S5-26, S4-01); goal at Medium 180,000 triangles and 120 draws. Known heavy places: graveyards 463,000 to 778,000; forts to 335,000; beside a mine 263,000; two falls in view 210,000; towns 105 to 178 draws; a farm 125 draws before its yard is filled, about 138 after. Simpler house shadows: pictures before and after to the owner first. Tools: `weigh.sh --parts=1 --nodes=1`.
2. **Random checks** (S3-34, S4-13, S5-03, S5-28). `--standins=1` belongs to them.
3. **Full tests** with the newest `main` merged in.
4. **The owner's phone test.** Nothing since 28 December has been on a phone.
5. **The owner's walk and final yes** (S3-35, S4-14), then `main`, on the owner's own word.
6. **The old art leaves** (S5-27): a first list with sizes is `../../old_view_files.md`, about 600 MB. Nothing goes before the owner has seen it. Then release (S5-29).

## 4. Known faults and things never tried
- In the dark the chest and map pictures were not looked at; a phone was never used for any of this.
- Never tried: an old save with a bandit camp; renting the market stall and selling for a week.
- The old pictures of the stations (layers 11 to 20 of `models_in`, 6 MB): out with the last work on the textures.
- The farms of worlds 7 and 9 were checked for a free way to every door, other worlds were not.

## 5. Working on it
- Four helpers at most, each on a machine of its own; each packs its work as a patch in `parked/` and hands in a sample; the coordinator merges after the yes and runs the whole suite. The main chat shows the samples and brings back the answers.
- The whole suite on a cloud machine with four cores: about 66 minutes in 32 parts, nothing heavy beside it.
- A full picture takes 1 to 4 minutes alone; never two at once.
- Places to look at: farm of world 7 at 97,-34 (`--zoom=0.48`), its others at 69,128; desert city -157,-646; a cave's exit `--start=cave:1`; the shore `--start=shore`.
