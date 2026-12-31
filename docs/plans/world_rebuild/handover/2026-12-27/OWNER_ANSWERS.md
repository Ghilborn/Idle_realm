> **History.** The newest hand-over is named at the top of `docs/plans/world_rebuild/START.md`. The owner's words here still hold unless a newer answer changes them.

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
| Adobe and castle houses, castle wall, gate, tower | Merged. **City and castle walls are on** (owner: yes, 27 December, late); `--walls3d=0` leaves them out. A torch and a lit arrow slit fade with the tower they are on |
| Castle roof | **Approved** (27 December), "but don't put stuff on top like training dummies": every loose thing and the flag are gone, only chimneys stand there. Barracks, armoury and jail have the same flat stone brick roof whatever their outline (owner: yes) |
| Flat roof of stone houses | **Approved** |
| Steps at the timber door | **Approved** |
| Shadows of hero, townsfolk, enemies from fires | **Approved** (`FlameShadow`: the nearest eight throw their own outline, the others a soft one) |
| Lights | Torches of castle doors, city walls and gates got a living flame and light their wall. The others were left as they are |
| Desert plants | **Approved**: version 4, the tall Joshua tree's green leaves 1.45 times as long; all six stand in the game |
| Counters in one piece | **Approved** in the shops. Shops, houses and the garden tavern done; tavern_hearth done (both plans); the coaching inn gets its with version 6; the villa's counter not begun |
| Garden tavern v6 | **Approved** (27 December, late): new towns (layout 9) take it. Its 44 seats can be reached by the floor plan; nobody has walked to them in a town yet |
| Desert look in all desert cities | Done: on in the 3D view for every desert city (`--desertcity=0` leaves it out) |
| Castle gate | New cities (layout 9): the street never breaks through a corner of the castle's wall, so an arch always stands there (3 of 12 cities had a hole). Today's towns are frozen: worlds 1 and 3 keep their hole |
| Weight of the castle quarter | Measured, nothing made lighter yet (seed 7, Medium, 720 x 1280, walls on; limit 180,000 triangles, 120 draws): gate 144,105 by day and 212,746 by night; before it 190,045; north of it 193,312; jail, barracks, armoury and south side by day 133,000 to 159,000. The walls themselves add about 7,000 to 19,000. The owner wants the horse left as it is |
| Mountains | "Version 6 is the approved version", "All mountains should be v6, with mountains in desert being same but sandstone hue". Spread over the whole world and on (off with `--mountains3d=0`); rocks fill every place where the bare slope would be seen |
| Fires | "Forge and smelter should have the coals flicker in brightness since there is no flame. The fireplace the flame should be at an angle to match the fire place orientation". Done: `KitHouse._kindle` with `set_lit.gdshader`, `Fx3D.along` |
| Phase 2: town street | **Approved** (27 December, review page). Its weight still has to come down: 224,429 triangles by day, 280,437 at dusk |
| Phase 2: dirt paths | **Approved** |
| Phase 2: sand | Not approved: "Sand looks very flat and low quality. The sand is used in many places so it needs to look really really good." |
| Phase 2: swamp ground | Not approved: "Swamp ground also needs considerable work. I want it looking far more 3d and detailed. $100 game quality." |
| Phase 2: test street | "Yes, use a real street": phase 2 is finished on a real town street, no separate one is built |
| 28 December, sand v2 | No: "Sand still needs more texture to it, it looks too smooth. Also the desert dunes don't really look like dunes. Try and match the reference art with the dunes better. Beaches and shores don't need the dunes." Version 3 made and coloured after: "Keep the same color more on line with the desert dune art I shared, I don't like the different colors." (one golden sand everywhere, no patches of another colour) |
| 28 December, swamp v2 | No: "The ground looks great. You need to make the water borders more visible though, it's hard to see where the water starts." The edge made again |
| 28 December, home | No: "The bedroom wall isnt complete, there are bookshelves in the middle of the room." Made again |
| 28 December, smithy | No: "Bedroom walls are also not complete. Layout is poor. Also add display tables showing swords and armors. Maybe a display manaquin with armor as well." Made again (`arms_shop.py`) |
| 28 December, general store | No: "Move more of the barrels etc against walls, they don't make sense in the open. Display tables feel small and should be more organized in their layout, facing same direction. Add a 3rd display table too." Made again |
| 28 December, village | No: "Add windmills outside of main village area. There is a glb in the Google collab folder (the blades are a separate glb so you can animate it to turn). Add notice boards (existing art). Make main square all dirt, add track marks etc." Made again (`VillageTracks`) |
| 28 December, sand colour | "Keep the same color more on line with the desert dune art I shared, I don't like the different colors." One golden colour, measured from the picture |
| 28 December, sand v3 | No: "Dunes look better, not good enough yet though. There should also be some desert glb models for skulls, rocks and other desert debris that can be out sparsely at the bottom of dunes." Version 4: `ScatterLayer.debris_at`, higher dunes, brown shade |
| 28 December, swamp v3 | No: "The edge of swamp water needs to be more natural, nor straight lines." Version 4: the bank itself winds (`Ground3D._wander`) |
| 28 December, home v2 | No: "Exterior logs shouldn't come into home. Cabinets are too thick and need to always be against a wall (need south west facing ones too)". Version 3: posts (`wall_post`), slimmer cabinets ("deep" in kit.json), rather on the north wall ("corners_on") |
| 28 December, smithy v2 | No: "Interior walls need better ends. Look like they just clip at end." Version 3: a post at every end, corner and joint of an inside wall (`room_post`) |
| 28 December, general store v2 | No: "Try and have counters with only one end open." Version 3: `InteriorLayout._one_end_open`, and the counter is drawn up to the wall |
| 28 December, village v2 | "Much better, work on windmill model as the Google colab one isn't great. Needs better details and poloshing". A new mill, `tools/world3d/pieces/mill.py` |
| Swamp (v4), home (v3), smithy (v3), general store (v3), windmill and village | **Approved** (28 December, review page). Homes, smithies and stores may spread to every such building |
| 28 December, sand v4 | No: "Keep working on sand dunes and align with reference art better. Make skulls, bones etc more sparse." Version 5: long unbroken ridges with a sharp edge (`DesertDunes.crest_at`, worked out per pixel in ground.gdshader), ripples in patches, about one skull or set of bones in 2,500 cells |
| Sand and dunes (v5) | **Approved** (28 December, review page). With it everything of phase 2 that was asked has the owner's yes |
| Everything else in the table above | Not begun, unless a later line says so |
