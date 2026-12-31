# Idle Realm — Game Design (working title)

_Status: draft v0.2, updated 2026-11-14. Update this file whenever a design decision changes._

## 0. Project context

- **What it is:** a personal game project, built milestone by milestone with Claude Code in Godot 4.7, for Android phones held in portrait.
- **Audience:** first the creator and friends (installed directly, no ads or purchases); a public Google Play release later.
- **How it's built:**
  - Every milestone ends with something playable, an automated test suite (`tools/check.ps1`) and a Git commit.
  - Balancing numbers live in `data/*.json`.
  - Art is free CC-BY placeholders for now (see `CREDITS.md`).
- **Key documents:** this file (the what and why), `docs/roadmap.md` (the order of work), `CLAUDE.md` (rules for working on the code).

### 0.1 Inspirations

The game blends two very different classics, plus a dash of colony sims:

| Inspiration | What we take from it | What we don't |
|---|---|---|
| **Ultima Online** (1997 sandbox MMO) | The feel of a living sandbox: an isometric pre-rendered look, use-based skills with rare-resource rewards, towns full of tradespeople and guilds, house deeds, ghost runs to your corpse (not taken: death leaves no corpse here), sprawling dungeons | Any of its art, names, maps, text or music: everything here is original |
| **Progress Quest** (2002 "zero-player" RPG parody) | The hero plays themselves and the fun is in watching progress happen: progress bars for the current task, a running adventure log, a story split into acts, auto-accepted quests, the "fill the bag → sell → upgrade" loop, and gently absurd generated names and flavour text | The total lack of control: here you steer with sliders and can take over any time, and the world is actually simulated |
| **Personality-driven sims** (e.g. RimWorld, The Sims) | Randomly rolled personality traits that make each hero's choices their own (§3.4) | Needs-micromanagement |

**Progress Quest ideas and where they land:**

| Idea | Milestone |
|---|---|
| Task progress bar for whatever the hero is doing | 3 (done) |
| **Adventure log**: a scrolling, narrated feed ("Felled an old oak near the Stone Peaks", "Got lost looking for ore. Again.") with a light, dry wit | 3b |
| **Story acts**: long-term chapters (Prologue, Act I…) unlocked by milestones of the hero's life, each with a small reward | 3b |
| Encumbrance bar, and the fill-the-bag → sell loop | 4 and 9 |
| Auto-accepted quests from town NPCs ("Bring the Carpenter 10 logs") that the AI weighs like any other activity | 9 |
| Generated item and monster names with occasional absurd prefixes and suffixes | 5 and 9 |
| It keeps playing while you're away | 11 |

**Tone:** a grounded classic-fantasy look, with Progress Quest's dry humour in the text (log, item names, quest blurbs), never in the art.

## 1. One-line pitch

An isometric 2D pixel-art idle RPG for Android where a single hero lives a whole sandbox life on their own — exploring an endless world, fighting, gathering, crafting, and building a home — guided by the player's priority sliders, with full manual control available at any time. Think *Ultima Online's world, watched like Progress Quest, lived by a hero with their own personality.*

## 2. Design pillars

1. **The hero lives on their own.** The default state is hands-off. The game should be fun to *watch* and rewarding to *check in on*.
2. **You steer with priorities, not commands.** The main input is a set of sliders that shape what the hero chooses to do.
3. **You can always take the wheel.** Any time, in any situation, the player can take full manual control, then hand control back.
4. **Use it to improve it.** Skills rise only by doing the activity. No XP bars or class levels.
5. **The world keeps going.** An endless procedurally generated world whose danger comes from its biomes and places, not from distance.
6. **Progress you can watch.** Like Progress Quest, there's always a bar filling and a log entry being written, so a glance at the screen tells you what your hero is up to.
7. **Original world, classic feel.** Inspired by the freedom of classic sandbox MMOs, with original names, art, lore and systems. No copied content.

## 3. Player role

### 3.1 Priority sliders (main input)

The **Priorities** screen holds a slider (0–100) for each activity. The hero's AI weighs them when choosing what to do next.

| Slider | What the hero does |
|---|---|
| **Explore** | Travels into unrevealed areas, reveals the map, finds new biomes, resources, dungeons and house plots. |
| **Gather** | Collects resources. Has sub-sliders for each type: **Mining, Lumberjacking**, plus more later (e.g. Fishing, Herbalism). |
| **Combat** | Seeks out and fights monsters suited to their strength; collects loot. |
| **Build** | Works toward the home: gathers and crafts materials for house deeds, places and improves the house, makes storage and furniture. |

Rules the AI always follows, whatever the sliders say:

- Retreat or heal when health is low.
- Go home or to town to store or sell items when the bag is full.
- Stay in areas it can survive, unless the player is in manual control.

_Open question:_ should **Craft** and **Trade/Sell** get their own sliders, or happen automatically as part of Build and inventory management? (Proposed: automatic for v1.)

### 3.2 Manual control

- A **Take Control** button switches the hero to manual. Tapping it again returns control to the AI.
- **Virtual joystick** for movement, plus **tap-to-act**: tap the ground to walk there, a monster to attack, or a node to gather.
- Manual control works everywhere: in combat, gathering, building, choosing a house plot, inside dungeons.
- _Proposed:_ if the player stops giving input for about 30 seconds, show a prompt or hand control back to the AI automatically (configurable).

### 3.3 Other player actions

- Equip gear, manage the bag, bank and house storage.
- Choose a plot and confirm placing a house deed (the AI can also do this itself).
- View skills, the map, and the "while you were away" summary.

### 3.4 The AI brain and personality

The hero decides everything themselves, in three passes. The first pass that produces an answer wins.

1. **Must-do rules** (ignore sliders): retreat and heal below the hero's *retreat health*; unload when the bag is full; ghost run after death; leave places far beyond their strength.
2. **Score every possible activity** (explore, mine, chop, fight, build, trade, rest, visit town, shrine or dungeon). Each candidate activity also has a concrete target, such as *this* ore vein or *that* monster.
3. **Choose**, with stickiness for the current activity and some personality-driven randomness, rather than always the top score.

**Score formula** (every term is a personality knob from `data/traits.json`):

```
weight    = (slider / 100) × bias[activity] ^ k        k = clamp(1 − slider_obedience, 0.3, 1.5)
reward    = 1 + reward_weight × value          (value 0..1: how rich the target is)
risk      = perceived_danger / strength,   perceived_danger = danger × (1 ± danger_misjudge noise)
allowed   = risk ≤ 1 + risk_tolerance + risk_for_reward × value
fit       = 1 + target_strength_pref × (monster strength − hero strength)        (combat only)
cost      = distance × travel_cost / biome[biome] − biome_danger_pref × danger + water_avoid × wet tiles
score     = weight × opportunity × reward × fit − cost          (0 if not allowed)
current activity: score × (1 + commitment)
pick:     softmax over the top 5 with temperature = randomness
```

- **Your sliders always come first.** Personality tilts them; it doesn't replace them. A Loyal hero follows the sliders closely, a Stubborn one leans more on their own nature, and every bias is clamped (about ×0.3–×2.5).
- **Memory:** the hero only scores targets they know about (seen ore, trees, monsters, places). `memory_weight` makes known spots more attractive; `memory_decay` makes them forget. With nothing known, an activity turns into exploring to find it.
- **Travel:** long trips go in hops of ~30 tiles; an unreachable target is skipped for a while.
- **Explanations:** the HUD shows a "Why" line, for example "Mining iron: Born Miner, Patient (score 48)".

**Personality traits.** Each new hero rolls **6 traits** from a pool of **60** (`data/traits.json`):

- Rarity weights: common 6 : uncommon 3 : rare 1.
- No two conflicting traits (e.g. Daring and Cowardly), and at most 2 from any one category.
- Each trait also rolls an **intensity**: mild (×0.6), marked (×1.0) or strong (×1.4).
- That gives millions of combinations, so no two heroes behave quite the same.

| Category | Traits |
|---|---|
| Courage & risk (8) | Daring, Cautious, Reckless, Cowardly, Steadfast, Skittish, Thrill-seeker, Calculating |
| Wealth (7) | Greedy, Generous, Thrifty, Spendthrift, Hoarder, Treasure Hunter, Haggler |
| Work ethic (7) | Diligent, Lazy, Restless, Patient, Impatient, Early Riser, Night Owl |
| Travel & curiosity (8) | Curious, Homebody, Wanderlust, Pathfinder, Sightseer, Cartographer, Creature of Habit, Sharp-eyed |
| Combat style (8) | Bloodthirsty, Pacifist, Honorable, Opportunist, Vengeful, Protective, Berserker, Duelist |
| Gathering & craft (7) | Born Miner, Woodsman, Tinkerer, Prospector, Scavenger, Picky, Artisan |
| Social & spirit (7) | Sociable, Loner, Charming, Gruff, Devout, Superstitious, Gossip |
| Body (3) | Hardy, Frail, Hydrophobic |
| Mind (5) | Stubborn, Loyal, Impulsive, Methodical, Forgetful |

- **When traits matter:** 25 traits affect behaviour from milestone 3 (exploring, travel, work habits, mind, social, biome likes and dislikes). The rest switch on as their systems arrive: gathering (4), combat (5), points of interest (6), economy (9), and a day/night cycle for Early Riser / Night Owl (planned, "M13"). Until then they're rolled and shown but have no effect.
- **Character tab:** lists the hero's traits, with intensity and a one-line description each.
- **Later ideas** (not planned yet): traits earned through play (e.g. *Scarred* after a near-death), hidden traits revealed by behaviour, and traits for NPCs.

## 4. The hero

- **One hero** per save.
- Stats: Health, Stamina (_optional, decide in prototyping_), carry weight / bag slots.
- Equipment slots: head, chest (shirt, robe or body armour), legs, hands, feet, waist, back, main hand (weapons), off hand, trinket, two ring slots and a pack. Tools (pickaxe, hatchet, rod) are bag items held while working.
- Clothing is worn piece by piece: head, chest (a shirt, robe or body armour), legs, hands, feet, waist and back, plus main hand, off hand, trinket, two rings and a pack, each its own item that shows on the hero. Any piece mixes with any other and there is no set bonus. One item fits both sexes, each with its own cut. The Mage robe and Noble coat are one piece covering legs and waist; hats trim the hair. There is one leather and one plate set; each piece takes the colour of its own ore or leather.
- Townsfolk wear whole outfits by trade (guards in steel plate, nobles in richer colours, priests in cream, the King in red and gold) in muted natural dyes; cloth, leather, hair and skin vary from person to person. The hero's hair style, hair colour and skin are chosen at character creation.

## 5. Skills

- **Use-based:** a skill rises only by doing it (hit monsters → weapon skill; mine → Mining).
- **Percentages, capped at 100%:** skills are shown as "12.34%" and rise in 0.01% steps.
- **Slow, scheduled progress:** gains follow a schedule of *active* use time (a "day" = 24 hours of the hero actually doing the skill, e.g. swinging a pickaxe; walking and banking don't count):

  | Skill | Active time |
  |---|---|
  | 0 → 20% | 1 day |
  | 20 → 30% | 1 more day (2 total) |
  | 30 → 35% | 1 more day (3 total) |
  | 35 → 100% | steady, reaching 100% at 14 days (two weeks) |

  An hour of mining from scratch gives roughly 0.8%.
- **How it works** (`data/skills.json`):
  - every use (a swing, 15 s of exploring new land) reports how long it took;
  - the schedule's rate at the current skill turns that into an expected gain;
  - the gain is rolled as ten chances of +0.01%.
- **Skill thresholds unlock content:** better resource tiers, recipes, and rare finds (see §7).
- **On-screen messages:** every gain flashes up in the lower-left of the world view in blue, classic-MMO style: "Your skill in Mining has increased by 0.01%. It is now 12.34%." Notable events (rare finds, new biomes, act changes) show there too.

### 5.1 Skill roster

The breadth of skills follows classic sandbox MMOs. For reference, see the Ultima Online skills list, <https://uo.com/wiki/ultima-online-wiki/skills/>. The names and descriptions here are our own, and skills unique to that game (its martial-art and magic schools) are left out.

41 skills in 7 groups. All are listed in `data/skills.json` and shown on the Skills tab. Ones not usable yet are greyed out, marked with the milestone that brings them (99 = planned, not yet scheduled).

| Group | Skills (milestone) |
|---|---|
| Gathering | Mining (4), Lumberjacking (4), Skinning (5), Fishing, Herbalism |
| Crafting | Blacksmithing (9), Carpentry (9), Masonry (10), Tailoring (9), Bowcraft (9), Tinkering (9), Cartography (6), Alchemy, Cooking, Scribing |
| Combat | Swordsmanship, Mace Fighting, Archery, Unarmed, Tactics, Defense, Healing, Anatomy (all 5) |
| Magic | Devotion (6), Sorcery, Arcane Lore, Meditation, Spell Resistance |
| Wilderness | Exploration (4), Tracking (5), Camping, Animal Taming, Animal Lore |
| Dungeoneering | Lockpicking, Trap Disarming, Stealth, Perception (all 7) |
| Trade & Social | Appraisal (9), Begging (9, in Progress Quest spirit), Musicianship |

Skills without a milestone (magic schools, fishing, herbalism, alchemy, cooking, scribing, camping, taming, music) need their own systems and will be scheduled later.

### 5.2 Spells

`data/spells.json` holds the numbers. **Twelve spells (owner, 2026-12-30; all twelve looks approved 2026-12-31).** A spell is learned from a Spell Scroll once the Magery is there; Fireball is known from the start, and Blink comes with Magery 10.

| Spell | Magery | Mana | What it does |
|---|---|---|---|
| Fireball | 0 | 5 | 6 to 11 to one foe |
| Heal | 10 | 10 | heals 12 to 22, at Magery 100: 18 to 30 |
| Cure | 15 | 10 | ends poison and burning |
| Poison | 20 | 20 | a cloud of gas: 5 to 6.4 a second for 5 seconds, from the moment it reaches the foe |
| Lightning | 20 | 20 | 12 to 20 to one foe |
| Mage Armour | 25 | 10 | 50 to 80 percent less damage for 1 to 2 minutes |
| Frost Nova | 40 | 20 | a ring of ice: 10 to 15, at Magery 100: 20 to 40, to all within 4 to 6 tiles; slows |
| Flamestrike | 40 | 40 | a whip of fire: 18 to 28 to every foe within 4.5 tiles in an arc of 140 degrees |
| Frost Wave | 50 | 32 | a wave 7 tiles far and 3 wide: 14 to 22, at Magery 100: 24 to 42; the ice stays 4 seconds and slows to half |
| Chain Lightning | 60 | 44 | one bolt through up to three foes, 14 to 24 each |
| Glow | any | 6 | a small blue orb that lights the way for ten minutes |
| Blink | 10 | 20 | ten tiles on in a wink, once every five seconds (called Teleport until 2026-12-31) |

Damage and healing still grow with Magery and Intelligence. **Out for now** (rows under `retired`; moving one back up into `spells` brings it back): Lightning Bolt, Hex, Knock Back, Flame Wall, Greater Heal. A saved hero who knew one loads as before and no longer casts it. **Open:** without Greater Heal a mage heals less at high Magery (18 to 30 instead of 40 to 70); the owner has been told and has not decided.

Looks: `CombatFx` (`scripts/world3d/combat_fx.gd`), one script per spell in `scripts/world3d/spells/`, colours in `data/world3d/spells3d.json`; the owner's words: `docs/plans/world_rebuild/stages/stage_5.md`, S5-22.

## 6. World and combat

### 6.1 Procedural world

- Generated from a **seed** in **chunks** around the hero. Expands without limit as the hero explores.
- **Danger comes from the biome, not distance.** Every biome has a danger level (1–5) that sets monster strength and loot. There are no distance rings: a dangerous area can turn up anywhere.
- **Biomes:**

  | Biome | Danger | Rarity |
  |---|---|---|
  | Grassland | 1 | common (always around the starting town) |
  | Forest | 2 | common |
  | Hills | 2 | common |
  | Swamp | 3 | common |
  | Deadwood (dead forest, crags) | 4 | **rare** |
  | Stone Peaks (cliff plateaus, waterfalls) | 5 | **rare** |

  Later candidates: desert, snow, volcanic, more rare biomes.
- **Exploration:** all land near the hero is drawn (no fog or black around them). Exploring reveals the Map tab and the minimap (lower right of the world view; tap it for the Map tab). The hero reveals a radius around them (raised later by the Exploration skill). The old fogged view is still there behind `WorldMap.reveal_all`.
- **Exploring direction:** random by default. The Priorities tab has **North / East / South / West sliders** (0–100) that bias where the hero heads; opposite directions cancel.

### 6.1a Settlements: cities and villages (milestone 14, replaces the old starting town)

**Open cities (2026-11-25).** A city has about 70 buildings inside walls about 120 across: every trade and service exactly once (no assayers), stores and main trades round the market square, about 25 homes, and one plot for the hero's house, upgraded in place. Streets curve round planted islands with rounded kerbs; the market has an animated fountain. Every roof has one dominant ridge; the castle keep has a flat battlemented deck. A building in front of the hero is cut low. Villages are unchanged. **Villages of the new worlds (layout 9, owner 2026-12-28):** almost wholly surrounded by large, nearly square fields with trodden trails between them; a windmill beside each road in, next to a wheat field; no chapel. Their land (124 cells) may lie over the edge of their region (`Pois.spills`).

Generator: `scripts/world/settlement/` (`SettlementLayout`, pure data, seeded per stage), tuned in `data/settlements.json`. 2D mock-ups: `tools/map_settlement.gd` → `docs/mockups/towns/`. Based on medieval town morphology (gate → market → castle main streets, burgage plots facing streets, trades by district, smelly trades downstream, slums by/outside the wall) and Watabou-style ward generation.

- **Tiers:** *city* (rare; ~180×180 tiles inside the wall, ~300–450 buildings) and *village* (common; 2–5 farmhouses, a tavern, large wheat/corn/vegetable fields, nothing more). No middle tier. The hero starts in a city at the world origin. New worlds (layout 9, owner 2026-12-28): a village is a tavern and 1-2 buildings round a small square with the one notice board, and 2-3 farmhouses out by the fields; a windmill stands on every road in. No settlement holds a pond smaller than `min_pond_tiles`. A house that opens round the hero behind it keeps low walls (half a tile) and its floor.
- **City layout:** polygonal stone wall (straight runs on the grid axes, a tower at every bend and every 12–16 tiles, gatehouses), 3–5 gates. **Main streets** (4 wide) run gate → market → castle; **side streets** (2) and **alleys** (1) fill the wards. Space is at a premium: main streets are long straight runs along the grid (the L/Z shape with the most frontage wins), and wards and side streets follow a coarse grid. Main-street frontage is prime and almost fully built. Land value falls with distance from main streets, so lots get shallower and gaps more likely further out. Leftover ground is mud, and green space is only in the garden district and by squares. Where a street must run diagonally, buildings step back and get porches facing the street. Buildings stay axis-aligned with 4 facings (45° buildings were tried and dropped). There are no back buildings (the owner cut them); a city has 300–450 buildings. The game's old town buildings all exist: tavern, bank, general store and provisioner in the market; blacksmith, carpenter, bowyer and tailor in the professions; the Warriors', Mages' and Rangers' guilds; the hospital (the healer); the public Stables by the main gate.
- **Districts:** castle (with its own curtain wall; since layout 6 on level ground like the rest of the settlement, reached by main street from the main gate), market (shops and stalls around a square), professions (smith, carpenter, tailor, tanner, …), guilds, garden (wealthy houses, house plots for sale), slums (tavern, brothel, fighting pits), docks with quays and water gates when on water, a mine district when against rock. Landmarks: castle with throne room and King, jail, hospital, temple, fountains, a square with gallows. Fields lie in strips along the roads outside the gates, with farmsteads.
- **Terrain:** real height levels 0–3 (cliffs block, ramps and stairs connect, higher ground is drawn raised). Towns use the site: water gives docks, rock gives a mine. Owner 2026-12-08: every city, town and village is all one level (layout 6, `SiteSampler.flat_settlements`): no plateaus, stairs or ramps inside, no raised motte.
  - *Engine (14.2):* one relief byte per cell (level 0–3, connector none/ramp/stairs, connector direction), served by `WorldGenerator.relief_at` from a `HeightProvider` and cached in 16×16 blocks beside the tile ids. A step is allowed when both cells are walkable and they are on the same level (diagonals also need both corner cells on that level), or they are orthogonal neighbours one level apart joined by a ramp/stairs pointing from one to the other. Paths through raised regions use an edge-aware A*; flat regions keep `AStarGrid2D`. Raised cells are drawn `level_px` (32) higher per level, with code-drawn cliff faces on their viewer-facing (+x, +y) sides; everything raised sorts at its level-0 row minus `sort_bias_px`, and walkers lift only their drawing, so a plateau hides whoever stands behind it and never whoever stands on it. (14.3: raised tops are drawn by Y-sorted `HeightArt` nodes, not raised TileMapLayers, whose tiles did not hide a walker behind a terrace.)
  - *Sites (14.3):* the home city's site is sampled from the world round the origin (`SiteSampler`, `data/settlements.json` "site"): water and rock as the world has them (the city's core is kept dry, `world_gen.json` "city_dry"), and levels where the smoothed height noise rises well above the site's low ground; the rim stays level 0 and small patches are levelled. Villages are sampled the same way at their locations. Ramps go on the lower cell of every street level change, pointing up.
- **Buildings:** assembled from a new, researched modular Blender kit (walls, corners, doors, windows, roofs, stairs, furniture); none of the old building art is reused. Every building is enterable: cut-away in place, several rooms, furniture by purpose (beds, crafting stations, counters, throne). Mostly 1 storey; upper floors are reached by physical stairs. Buildings are grid-aligned and face their street (any of 4 directions).
- **Doors** open and close. Shops and homes lock at night; taverns, brothels, fighting pits and the castle stay open.
- **NPCs:** every building is staffed with roles fitting its purpose (castle: King, guards, treasurer, …). Throne room, jail, pits, gallows and brothel are staffed scenery for now; gameplay hooks come later. The brothel stays non-explicit.
- **Horses** may be ridden only on main streets. To enter a building or a side street/alley the hero ties the horse at a hitching post (always safe there).
- **Hero house:** not in the city (owner 2026-12-20): heroes buy fenced land outside the city instead (§8). The city's old for-sale lot stays as garden ground. Saves from before (version 16) move a city house out onto free land with everything in it; a house in the wilds keeps its place and gets its land round it.

### 6.1b Points of interest (built in milestone 6)

Random locations generated from the seed and scattered across the world, independent of distance. Which ones can appear depends on the biome, and their guardians scale with the biome's danger.

- **Cemeteries:** graves and a crypt entrance; undead at night.
- **Forts:** walled ruins or bandit forts with a guard force.
- **Camps:** bandit, orc or hunter camps with tents and a fire.
- **Huts and NPC homes:** hermits, woodcutters, fishermen; small vendors or quests.
- **Shrines:** resurrect the ghost after death (see §6.3) and grant small blessings.
- **Other towns and villages:** smaller settlements with their own shops and bank.

### 6.1c Dungeons and instanced locations (built in milestone 7)

- **Entrances** (cave mouths, tomb doors, crypt stairs, mine shafts) are themselves points of interest. Stepping in moves the hero into a separate **instanced map**.
- **Procedural layouts in the classic MMO dungeon style:** multiple levels connected by stairs, caverns and corridors, rooms, chokepoints, boss chambers, treasure.
  - *Caves and mines* (`MineLayout`, `data/mine_layout.json`) have no stairs: the entry is a walk-in tunnel mouth opening into a back wall of level 1, and every level is joined to the next by a sloping tunnel (a decline) that also opens into a back wall. Organic caverns joined by winding tunnels; smelter on level 1 of a mine only; wall torches, timbers and stalagmites stand against the rock; ore and crystals sit in the rock, never on the floor. Crypts and grottoes keep their stairs.
- **One-time bosses** (built in milestone 9): when the hero is ready to fight one, the game pauses and calls the player to watch. If nobody comes within 12 hours, the hero retreats and tries again another day. Coming back after a retreat offers a **Return to the boss** button: the hero walks back at normal speed and the battle starts on arrival.
- **Types:** caves, tombs and crypts, mines, sunken ruins. Each has its own tileset and monster family.
- **Danger:** set by the dungeon (and deeper levels are harder), not by where it is.
- The AI treats a found dungeon as a goal the player can prioritise, like a direction.
- The art packs we have can't draw dungeon interiors; this needs a dungeon tileset (pack or Blender renders).

### 6.2 Combat

- Real-time and automatic. The hero picks targets based on the Combat slider and their own strength.
- Damage comes from weapon, skill and gear; Defense reduces damage taken; Healing uses bandages to recover health.
- Monsters are grouped by tier and biome. Each has a loot table (gold, materials, gear).

### 6.3 Death: ghost run

- On death the hero keeps everything worn and carried. The penalty is **all the carried gold** (the bank's is safe); no corpse is left. A horse with the hero is never lost: it is held at the Stables until a 1000 gold fee is paid (more for rare breeds, when they are added).
- The hero comes back alive at the healer.
- So heroes bank carried gold whenever they are in town: every town run ends at the bank, and 25 gold or more in the pocket sends them there.
- Items stored at home or in the bank are always safe.

## 7. Gathering and crafting

### 7.1 Gathering

- **Where ore is:** only rock in the mountains (Hills crags, Stone Peaks cliffs), in **quarries** and, later, in **mines and caves** can be mined. Boulders in forests, grassland and swamps are scenery.
- **Quarries:** open dirt pits ringed with rock, scattered at random in any biome (about 1 per 72×72-tile region, 30% chance; never near town).
- **Mines:** underground and instanced, so they come with dungeons (milestone 7).
- **Same odds everywhere:** every mineable spot gives the same ore odds. Rare woods, though, are likelier in dangerous forests.
- **Nodes:** each rock or tree holds a few units (rock 4–8, tree 3–6) and regrows 10 minutes after it's emptied (`data/resources.json`).
- **Swings:** each swing takes ~2.6 s (faster with skill) and may raise the skill.
  - **Mining finds ore rarely at first:** 2% of swings at skill 0, then +0.0093 percentage points per 0.01 of skill (≈11% at 10, ≈49% at 50, 95% max). Empty swings still train the skill and don't use up the rock.
  - A successful swing yields one unit: it rolls for a rare find, otherwise it picks a base resource (Copper 60% / Iron 40%, or Logs).
  - Lumberjacking always finds wood.
- **Skill pace:** see §5 (two weeks of active mining to reach 100%). A beginner at 2–5% Mining finds ore on only a few swings in a hundred, so early mining is slow and mostly practice.
- **Bag:** limited by weight (120 stones). A full bag sends the hero to the town bank (a must-do rule); a half-full bag makes a nearby bank trip tempting.

### 7.2 Rare resource procs (key mechanic)

- Every gather action rolls a **chance to find a rarer resource** instead of, or in addition to, the base one.
- Rare tiers are **locked behind skill thresholds**: a tier can only proc once the skill reaches its required value.
- A higher skill also slightly raises proc chances for tiers already unlocked.
- Rare procs show a small effect and a message ("You uncover a vein of Silver!").

Example Mining table (names and numbers are placeholders for balancing):

| Ore | Required Mining | Base proc chance |
|---|---|---|
| Copper (base) | 0 | always |
| Iron (base, farther out) | 0 | always on iron nodes |
| Silver | 30 | 5% |
| Gold | 50 | 3% |
| Mithril | 70 | 1.5% |
| Starsteel | 90 | 0.5% |
| Voidstone | 100 | 0.1% |

Lumberjacking uses the same system with woods (e.g. Pine → Oak → Ashwood → Ironbark → Heartwood).

### 7.3 Crafting

- **Simple fixed recipes:** ingredients in, item out. No quality grades in v1.
- **The material sets the result:** a sword made of Mithril is better than one made of Copper. Rare materials are the main way to get better gear.
- Crafting needs a station: forge and anvil (Blacksmithing), workbench (Carpentry). Basic ones are in town; better or more convenient ones can go in the house.
- Craftable: weapons, armor, tools, bandages (_maybe_), furniture, storage, house parts, **house deeds**.

## 8. Housing: the deed system (built in milestone 10)

- Housing works through **deeds**: items that represent a house. A deed is normally **bought from the Carpenter**. A hero whose **Carpentry** (wooden houses) or **Masonry** (stone and plaster houses) has reached the deed's level can instead **build it themselves** from logs and ore. Masonry rises while mining with the Build slider on, and while building.
- **Size categories:** Small → Medium → Large → Grand → Castle. Each category can hold any number of deeds, so new designs are just new entries in `data/housing.json` (today: Cottage or Log Cabin, Stone House, Villa, Tower, Keep). Bigger categories need more gold or materials, a higher skill to self-build, and a bigger footprint. Each hero settles on a favourite deed per category (Artisans like the hardest to make, Thrifty heroes the cheapest, Hoarders the roomiest).
- **Land (owner 2026-12-20):** a house stands only on the hero's own **plot of land**, bought outside the city limits; there are no player houses in the city. The plot is **fully fenced in wood**, with one gate in front of the house door. The first plot (13×13 with the fence) holds a **Log Cabin**, which is every hero's first house. More land is bought **a strip at a time**, and the fence moves out to enclose it: the hero pays for the new land and the new fence. A bigger house needs more land round it, so an upgrade first grows the land to fit; the player can also buy more land from the Home tab. Land costs less the farther it is from the city (`data/land.json`, `scripts/economy/land.gd`). The plot is open, flat land outside towns, locations, quarries and dungeons, off beaches where it can be; trees on it are cleared. Personality picks the area: Homebodies settle near town, Loners and Wanderers far out, Thrill-seekers don't mind dangerous biomes. The house and the land are part of the world map: the house and fence block movement, and the land is a safe zone. Gardens, fields and farming are planned for later, on the same land.
- **What a house gives:**
  - **Storage** for what the hero is keeping (not selling). Bigger houses and storage chests hold more.
  - A **respawn point** after death (whichever is closest: home, healer or a known shrine).
  - **Faster resting** at home, more with a bed.
  - **Crafting stations**, UO style. These are furniture the hero must build or buy before crafting at home: a Forge and Anvil (Blacksmith), a Carpentry Bench and a Loom (Carpenter). Each deed has a limited number of station slots (Small 1, Medium 2, Large and up 3). Stations are only wanted by heroes who craft.
  - **Furniture:** bed, storage chests, trophy rack.
- **Upgrading:** a deed from a bigger category replaces the house on the same land (grown to fit first); storage and furniture carry over.
- One house per hero for now.

## 9. Economy

- **Gold** from selling loot and resources to town vendors.
- Gold buys basic gear, tools, bandages and deeds, and pays for upgrades.
- **Bank** in town for safe storage before the hero owns a house.
- _Open question:_ the original pitch mentioned "picking upgrades." Is that covered by gear, house and deeds, or do we also want a separate upgrade/perk shop (e.g. bag size, walk speed)? Proposed: bag size and a few perks bought with gold.

## 10. Offline progress (built in milestone 11)

- When the app is closed, progress continues at a **reduced rate** (proposed: **50%** of online speed), **with no time cap**.
- On reopening, the game **simulates** the time away using the slider settings, skills, gear and current area. Long absences are simulated statistically, not frame by frame.
- A **"While you were away…"** screen shows only headlines: items found (tap: every item, most valuable first, scrolling), items crafted, total skill % trained (tap: each skill, biggest gain first), monsters fought, areas discovered (tap: the list), fish caught and animals hunted (deer for now). The full detail goes to the log.
- **Safety rule (adopted):** the hero cannot die offline; they only take fights they would win.
- **Saving:** autosave every minute and on close/pause; the world is regenerated from the seed, so a save holds only what changed (explored map, the house, bosses beaten, the hero).

## 11. Interface (portrait)

- **Top ~60%:** the world view, camera following the hero.
- **Bottom ~40%:** tabbed panel. **Priorities** (sliders) · **Skills** · **Bag/Gear** · **Map** · **Home**.
- Always visible: health bar, gold, current activity ("Mining Iron…"), and the **Take Control** button.
- In manual mode: joystick in the bottom-left of the world view, action button in the bottom-right.
- Every control is sized for a thumb, with no hover and no right-click.

## 12. Look and sound

- **Art direction (decided, revised 2026-11-20):** no single game's style is the guide; Ultima Online is no longer the strict reference, as it held quality back. The fixed technical frame is pre-rendered 3D seen isometrically, light from the upper left. Each art task's look (palette, materials, detail, mood) comes from reference images the owner supplies when it is planned, aiming for the highest quality they show. All art is original, made procedurally in Blender (`tools/blender/`) and rendered with a camera matched to the game grid.

- **Isometric view** in the style of classic 90s sandbox MMOs: 2:1 diamond ground tiles (**64×32 px**), trees, rocks and characters seen at a 3/4 angle and depth-sorted so the hero walks behind and in front of things.
- **Zoom:** 1:1 at the 720-px base width, about 11 tiles across.
- **Prototype art (current):** free CC-BY 3.0 packs, credited in `CREDITS.md`:
  - Characters and monsters: our own Blender renders (tools/blender/render_characters.py, render_monsters.py) in the same layout as the Flare "Isometric Hero" sheets they replace: 8 directions, 128×128 frames, ~65 px tall; stance, run, swing, block, die, cast, shoot. Bodies (clothes, leather, steel), heads (short hair, bald and bearded, hood) and weapons are separate layers combined at runtime, so equipped gear shows on the hero; creatures (goblin, shaman, skeleton, ghoul, revenant, stone warden) are single sheets. The Flare sheets remain as a fallback for any missing layer.
  - Terrain: Yar's "Isometric 64x64 Outside Tileset" (grass, dirt, water, rocks, tall grass, bushes, logs, pines, leafy and dead trees, a big oak).
- **Later (planned):** render our own art in Blender from 3D models (the classic pre-rendered method) for a closer match to classic-MMO detail: larger characters (~60–70 px), painted terrain with blended transitions. CC-BY or CC0 licenses only.
- Simple sound effects (hits, mining, rare-find chime) and light ambient music, also from free packs.

## 13. Technical decisions

- **Engine:** Godot 4.7.2, GDScript, Mobile renderer.
- **Screen:** portrait, 720×1280 base resolution, scales to any phone.
- **Data-driven:** monsters, items, recipes, resource tiers and skill curves live in data files (`res://data/`), not in code, so balancing never needs code changes.
- **Save system:** saved locally on the device, automatically every minute and when the app is paused. Includes world seed, explored chunks, hero, house and a timestamp for offline progress.
- **Testing:** develop and play-test on Windows; move to Android when the game is fun. Game logic (skill gain, procs, offline simulation) gets automated tests and a fast "simulate N hours" balancing tool.

## 14. Scope

**Audience:** you and friends first (installed directly, no ads or purchases). Public release on Google Play later.

**Version 1 (first playable) includes:**

- Procedural world with 4 biomes and difficulty rings, plus a starting town.
- One hero, AI driven by the 4 priority sliders, plus manual control.
- Skills: Swordsmanship, Defense, Healing, Mining, Lumberjacking, Blacksmithing, Carpentry, Exploration.
- Rare resource procs for Mining and Lumberjacking.
- Simple crafting of weapons, armor, tools and furniture.
- Death costs carried gold; the hero respawns at the healer.
- House deeds (first 2–3 tiers) with storage and respawn.
- Offline progress at a reduced rate, with a summary screen.
- Saving and loading.

**Later:** more skills (Archery, Fishing, Herbalism, Magic…), more biomes, dungeons, more towns, pets and hirelings, more deed tiers, a Google Play release.

**Not planned:** multiplayer, ads, in-app purchases.

## 15. Open questions (decide before or during prototyping)

1. Craft and Sell: separate sliders, or automatic? (§3.1)
2. Idle timeout when in manual control: auto-return to AI, or stay manual? (§3.2)
3. ~~Can monsters loot corpses?~~ Death leaves no corpse (§6.3)
4. ~~Number of houses, and where they can be placed.~~ One house, anywhere suitable outside safe zones (§8)
5. Separate upgrade/perk shop, or only gear and houses? (§9)
6. ~~Offline rate and whether the hero can die offline.~~ 50%, no cap, no deaths (§10)
7. Art pack choice and tile size. (§12)
8. Final game name.
9. Skill cap: every skill to 100%, or a total cap such as 700%? (§5) To decide later.
