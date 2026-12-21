# Plan: finish outfits, heroes, NPCs, weapons (drafted 2026-12-18 14:40 GMT-7, for owner approval)

Starts at the weekly reset (15:00 GMT-7). Budget: 30% of one weekly window. No commits (owner). Decisions so far: see section 5.

## 1. Review of `Outfit pieces keep and label review.md`

### Naming fixes (I apply them; owner chose "no possessive")
- Male labels: Nobles Hat -> Noble Hat, Farmers Hat -> Farmer Hat, Wizards Hat -> Wizard Hat, Nobles Sash -> Noble Sash, Tailors Belt -> Tailor Belt (both sexes), Blacksmiths Apron -> Blacksmith Apron.
- Hue notes unified: "Match Ore Colors", "Match Leather Colors", "Do Not Change Hue", "Desert Colors", "Straw Yellow", "Gold, Silver", "Blue, Red, Black".
- Typos: female Chainmail Belt row has Type `q` (-> Outfit piece); "Dont change Hue".
- Column order differs between tables ("Also use for" before Hues in female head, after in male legs): normalise.
- Blank Keep on the 5 male Feet accessory rows (Boots, Mage's Boots, Noble Boots, Leather Boots, Sabatons): treated as No.
- Kept as written (owner): female Mystic Legwear = "Noble Skirt".
- Platemail vs the game's "Plate ..." item names: labels use "Platemail" everywhere; all old "Plate ..." names go.

### Missing or odd pieces
- Chainmail Gloves and Chainmail Boots (both sexes) and male Chainmail Girdle/Legs have no model: Chainmail Gloves/Boots reuse the plate-mail pieces (owner), tinted by ore. Male Chainmail Legs = Leather Legs model (already in the doc). Male Chainmail Girdle: reuse Platemail Girdle model (default, listed).
- Female has no Caravanner/Sandswept legs and no Blacksmith top: they wear Pants and Blouse (default).
- Male Blacksmith Apron has no layer: the source exists in `reference_art/characters/Meshy/Outputs/Male Hero/Outfits/Male Outfit - Blacksmith Tailor and Chainmail.glb`; new waist piece, no hue change.
- Torch: no model. A procedural placeholder torch (small voxel model, off hand) so the game and test work now; swapping in the owner's glb later = re-render one layer.
- Female Crown reuses the Tiara model; Crown/Tiara hues Gold, Silver.
- Cut by the owner and now needing removal from gear.json: all 'No' Armour and Accessory items, Mystic Ring/Necklace, female Dancer's Headwear, Noble Legwear, Desert Belt, male Ragged Headwear. Ring and Amulet stay.
- Leather has no colour data today (ores have 15): I define leather tints and cloth palettes (owner: decide now, review later).

## 2. Phases (agents, models, gates)
Each long job: one resumable background script, `sleep 1800` check-ins, one report (idle_coordinator section 5).

| # | Phase | Model | Gate |
|---|-------|-------|------|
| A | Data: rename/relabel outfit items from the doc, delete 'No' items (no saves, no migration), leather tints and cloth palettes, ore tint per crafted piece, Blacksmith Apron entry, Ring/Amulet kept, tests | Sonnet | affected check |
| B | Fault fixes cheap in code: game-side fallback + test that every worn layer has all 10 anims; start/end pop blend in `hero.gd`/`HeroSprites` | Sonnet | tests |
| C | **2x sample** (female + male body, arms, Platemail Tunic, wand at 384 px): size, look | Sonnet | OWNER OK required |
| D | Re-render at 2x: bodies, arms, ~163 kept layers, class variants, weapons in all 10 anims (spell_focus, axes grip fix), fishing, new male Blacksmith Apron, placeholder torch, class body variants (fix doubled figure), male shield grips; split sheets under 4096 px; retime clips (start/end near stance); chop clip (also mine, bash, pickaxe); fishing line/bobber/fish, capes, dagger off hand | Sonnet, Blender in background | audit_meshy_layers + check |
| E | Wiring for 2x: HeroSprites (scale 1/2 display, memory: load only worn layers), `_fish` cast phase, torch, `mine` (owner approval of elbow-down clip in review) | Sonnet | tests + 6 shots per sex |
| F | NPCs on the same bodies and pieces: `PeopleLook` Meshy path for townsfolk/miners/guards, per-NPC hue and hair, retire the 145 legacy `townsfolk_*` sheets (list for owner, not deleted) | Sonnet | gallery check |
| G | One `docs/plans/review.md`, updated handoffs, deletion lists, APK size numbers (asset pack decision deferred by owner: a few months out) | Haiku/me | owner |

Order of cut if weekly usage nears the limit: owner said ask. Natural checkpoints at 15% and 25% of the allowance.

## 3. Budget and honest risk
- 30% of a weekly window is likely tight for D (about 160 layers x 10 anims x 2 sexes at 4x pixels, plus new clips, class bodies and NPCs). The cost is mostly local Blender time, so tokens stay low only if every job runs unattended in the background. I will measure the burn after phase A and C and report.
- Sprite memory: 384 px frames are 4x the pixels. Sheets must be split under 4096 px; loading only worn layers and lossy WebP keep phone memory down. Final APK size will exceed 200 MB, so the asset pack decision is needed before the Play release (deferred by owner).

## 4. Not in scope
Settlement interiors test and stall script error (leave), NPC-only body variants, palm trees, stab clip (dagger/spear use slash), Play asset pack, horseback legs astride unless time remains.

## 5. Owner decisions recorded
Old items removed, no saves; acquisition (recipes, shops) later; 2x = 384 px frames; asset pack later; NPCs same bodies and pieces; no possessive names; leather/cloth hues I choose; chop = mine = bash = pickaxe clip, no stab clip; pop fix both; leftovers in scope: class body doubling, male shield grips, fishing line, capes/off-hand dagger; no commits; wait for sample OK; leave old test faults; continue autonomously, ask when a decision is needed.
