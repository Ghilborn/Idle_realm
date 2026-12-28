# The owner's answers of 27 December, evening

Given on the review page (14 pieces, 12 questions) and pasted into the chat at about 17:00. They are newer than everything in `HANDOVER.md`. Word for word.

| Asked | Answer | In the owner's words | What follows |
|---|---|---|---|
| New flames in every light | No | "Show me a gif with each light source." | Make one GIF of every light source; no change to the flames asked |
| Shadows from firelight | No | "Work on npc hero and enemy shadows. I think they were working correctly before for mushroom light work." | Compare with the state before the mushroom work, mend, show |
| Light from the mushrooms | Yes | - | Closed |
| Yards and gardens, version 6 | Yes | - | The look stays; bring the weight down |
| New desert plants, version 3 | No | "Increase size of Joshua tree leaves only" | Only that. The other plants stay as shown |
| Desert look for all desert cities | Yes | - | Goes into every desert city once the plants are in |
| Garden tavern, version 6 | No | "Make sure counter looks like one continuous piece. This goes for all uses of counters" | Counters without joints, in every building |
| Castle wall, version 3 | No | "Wall looks good. I didn't approve castle roof, I don't like the turret and I want the roof all stone." | The wall's look is settled. Castle house: turret out, roof all stone |
| House doors | No | "Doors look good, far left is missing steps" | Steps for the timber house's door (far left in the picture) |
| Where the lights stand at night, version 7 | Yes | - | Closed |
| House walls and roofs, close up | No | "Stone roof should be bricks not whatever that is" | New flat roof of bricks for stone houses |
| The mine, version 5 | No | "Other agent still working on this" | Not ours |
| The crypt, version 14 | No | "Other agent still working on this" | Not ours |
| The graveyard, version 3 | No | "Other agent still working on this" | Not ours |
| Are these the half walls you don't want? | - | "No there was a screenshot of a residential home, a blacksmith and a general store that had the ... (later: those images you showed were the reference art on how I wanted the interiors to look after I'd been shown the one with the half walls.)" | The three pictures are the goal for the rooms |
| Should the garden tavern's terrace have its own gate to the street? | No gate | - | Leave it |
| Is it enough that the wagon drives straight into the inn's yard? | Yes, straight in is fine | "The wagon needs to be big enough that the horse model fits in the stirrup. The inn arch must accommodate that new size" | Bigger wagon first, then the arch to its size |
| Should desert mountains be the same rocks in sandstone colours? | Yes, recolour them | - | A tint, no copies |
| May I bring your newest game changes into the 3D world? | - | "There shouldnt be new trees, mushroom trees or plants. Just bring in the weapon tiers and sliding feet" | Take only the commits 02de5166 (weapon tiers) and 785c93fa (feet) |
| May I put a test version for your Pixel 8 on GitHub? | Yes, on GitHub | "On GitHub as private draft" | A draft release: only people with write access see it |
| If the rooms look right with full inside walls, should all other buildings get them too? | Yes, everywhere | - | After the rooms have their yes |
| Should the entrances to mines and caves turn grey, like the new mountains? | Yes, make them grey | "They need a full rebuild for new overhaul quality. Need to justify a $100 game" | New entrances from the mountain rocks; one sample first |
| May the caves, mines, crypts and graveyards join the rest of the 3D world? | - | "No. Other agent is still working" | Don't merge |
| May I put the missing tavern bar counter on GitHub? | No, leave it | - | Leave it on the PC (old 2D game) |
| What should I do first? | Walls first | - | Desert and castle walls |
| Which pieces do you want to give to a 3D modelling agent? | - | "None. You do all" | - |

## Where the work stands

Kept up to date by whoever works on it.

| Piece | State |
|---|---|
| Adobe and castle houses, castle wall, gate, tower | Merged. City walls stay behind `--walls3d=1` until the castle quarter is lighter |
| Castle roof | **Approved** (27 December), "but don't put stuff on top like training dummies": every loose thing and the flag are gone, only chimneys stand there. Barracks, armoury and jail have the same flat stone brick roof whatever their outline (owner: yes) |
| Flat roof of stone houses | **Approved** |
| Steps at the timber door | **Approved** |
| Shadows of hero, townsfolk, enemies from fires | **Approved** (`FlameShadow`: the nearest eight throw their own outline, the others a soft one) |
| Lights | Torches of castle doors, city walls and gates got a living flame and light their wall. The others were left as they are |
| Desert plants | **Approved**: version 4, the tall Joshua tree's green leaves 1.45 times as long; all six stand in the game |
| Counters in one piece | Shops, houses and the garden tavern done; tavern_hearth's front plan baked, its back plan and the coaching inn (with its version 6) to be baked; the villa's counter not begun |
| Garden tavern v6 | Baked, waits for the owner's yes. Its 44 seats can be reached by the floor plan; nobody has walked to them in a town yet |
| Desert look in all desert cities | Done: on in the 3D view for every desert city (`--desertcity=0` leaves it out) |
| Everything else in the table above | Not begun, unless a later line says so |
