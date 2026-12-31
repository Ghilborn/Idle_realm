# Measurements

Task S1-17. The targets are in `GUIDE.md` 8.4. Numbers that could not be measured say so.

## 2026-12-25: the two taverns on the owner's phone

Pixel 8 (Mali-G715, 1080 x 2400), the lab built as a debug app from `ef51d43`. The hero walks in from the street, through the room and out again for ten seconds a line; six guests and the barmaid; smooth surfaces. A is the finished tavern, B the one from the kit. Two numbers: at 12 and at 22 o'clock.

| | Target, Ultra | A, Ultra | B, Ultra | Target, High | A, High | B, High |
|---|---|---|---|---|---|---|
| Frames a second | 60 steady | 57.3, 57.0 | 53.6, 56.7 | 60 steady | 56.7, 58.2 | 55.0, 58.0 |
| Graphics time a frame, ms | under 12 | 11.8, 11.9 | 11.9, 11.4 | under 10 | 9.5, 9.7 | 10.4, 10.0 |
| Script time a frame, ms | under 4 | not measured | not measured | under 4 | not measured | not measured |
| Draw calls, most | 250 | 196 | 210 | 200 | 196 | 192 |
| Triangles, most | 600,000 | 430,000 | 499,000 | 450,000 | 430,000 | 462,000 |
| Texture memory, MB | 400 | **1,605** | **1,605** | 350 | **1,526** | **1,526** |
| Frame at 95% in the worst second, ms | 16.7 | 28.4, 28.1 | 33.3, 32.6 | 16.7 | 36.0, 26.1 | 33.3, 26.3 |
| Longest frame, ms | 25 | 32.8, 31.9 | 58.3, 33.2 | 25 | 136.2, 31.8 | 51.5, 31.9 |

The lighter steps (frames a second; graphics time in ms):

| Step | A | B | Held at |
|---|---|---|---|
| Low | 20.0, 20.1; 15.0, 15.3 | 20.0, 20.0; 13.9, 13.3 | 24 |
| Med-Low | 29.3, 29.2; 9.0, 13.2 | 29.1, 30.0; 12.4, 13.1 | 30 |
| Med | 29.4, 29.3; 16.0, 16.0 | 29.6, 30.0; 15.9, 14.8 | 30 |
| Med-High | 46.7, 52.2; 12.4, 10.4 | 47.4, 49.4; 12.2, 11.8 | 60 |

Texture memory is 1,452 to 1,482 MB on these four.

### Against the targets

- **Met:** draw calls; triangles (B on High is 3% over); graphics time on Ultra, with nothing to spare, and on High for A (B is at the limit).
- **Close:** the frame rate. 57 of 60, but not steady: single frames take two turns of the screen.
- **Missed:** the longest frame, and texture memory by four times.
- A and B are equally fast. Speed does not decide between them.

### What costs the most

**Memory: the people's pictures.** About 1.3 of the 1.6 GB are the outfits, bodies and hair of hero, guests and barmaid; the taverns with their stored light and the texture library are about 0.11 GB. The pictures are small files (lossy WebP, 0.12 MB each) but lie unpacked in the phone's memory, 5.3 MB for one of 1024 x 1024 with its smaller copies. That is why Low saves almost nothing. Tried on 18 of them, imported in Godot 4.7.2:

| Import | File, each | In memory, each (reckoned) |
|---|---|---|
| as now: lossy WebP, 1024 | 0.12 MB | 5.3 MB |
| ETC2, 1024 | 0.70 MB | 0.7 MB |
| ETC2, 512 | 0.17 MB | 0.17 MB |
| Basis Universal, 1024, rdo 2 | 0.45 MB | 0.7 to 1.4 MB |
| **Basis Universal, 512, rdo 2** | **0.13 MB** | **0.17 to 0.35 MB** |

The last one keeps the download as it is and takes a fifteenth of the memory or less. Task S2-25 does it, before the street. How 512 looks has not been judged yet.

### Three odd figures

- **"Script" of 26 to 100 ms** was not script time. Godot's `TIME_PROCESS` is the longest frame of the last second with drawing and waiting for the screen in it (`main.cpp` 4.7.2). `PerfProbe` now takes the time between the first and the last node of a frame itself; on the cloud computer that gives 1 to 4 ms with six guests. The phone's figure comes with its next run.
- **Low ran at 20, not 24.** A screen of 60 pictures a second can only show every second, third or fourth: 24 becomes 20. Low is held at 30 now.
- **Med-High was slower than High** on both taverns, with more graphics time for fewer pixels. It is the first step after three slow ones, so the graphics chip was probably still at a low clock. Not proven; the test now warms up first and measures Ultra twice, at the start and at the end.

### Not measured yet

- Ten minutes for heat ("10 minutes" in the lab). The phone run of S2-22 covers it if it does not come before.
- True script time on the phone.
- The blocky look on the phone. The lab computer shows no difference in draw calls or memory.
- What 3D scale, smoothing, light grid, glow, live shadow and people cost one by one: the lab has a button for it now, "What costs" (about two minutes).

## 2026-12-25: after S2-25, the people's pictures

The same room, hour and people on the cloud computer at Ultra: texture memory **1,465 MB before, 240 MB after**. (Its chip form, BC7, is as big as the phone's ASTC, so the phone should come out near that; its own run is still to come.)

| | Before | After |
|---|---|---|
| Import of the 1,980 pictures of `assets/hero3d` | lossy WebP, up to 1024 and more | Basis Universal, rdo 2, 512; skin and face 1024 |
| Their files in the build | 233 MB | 247 MB |
| First change into an outfit, mean of eight | 0.97 s | 0.27 s |
| Again, once loaded | 4.8 ms | 6.9 ms |
| Blind look, six outfits at twice the size of the hero's own picture | | a fresh reviewer (Opus) could not name the new one in any pair |

`tools/hero3d_imports.py` sets it, also for outfits added later (`docs/outfit_install_guide.md`, step 3). The masks stay as they were: the game reads their pixels.

## 2026-12-25: second run on the owner's phone, after S2-25

Pixel 8, the same walk. Two numbers: at 12 and at 22 o'clock.

| Step | A frames a second | A late frames | A graphics, ms | A script, ms | B frames a second | B late | Texture memory |
|---|---|---|---|---|---|---|---|
| Ultra | 51.2, 51.7 | 26%, 23% | 13.1, 12.8 | 2.6, 2.5 | 50.1, 53.3 | 24%, 17% | **349 MB** |
| High | 53.2, 59.7 | 15%, 1% | 10.8, 9.7 | 2.5, 2.3 | 56.0, 53.4 | 10%, 16% | 269 MB |
| Med-High | 49.0, 52.6 | 32%, 24% | 11.4, 10.1 | 2.9, 2.7 | 52.4, 51.6 | 25%, 24% | 226 MB |
| Med | 29.5, 29.7 | 4%, 3% | 16.4, 15.5 | 4.8, 4.7 | 29.7, 29.7 | 6%, 3% | 209 MB |
| Med-Low | 29.9, 30.0 | 2%, 2% | 13.6, 13.0 | 5.1, 5.0 | 30.0, 30.0 | 0%, 1% | 201 to 225 MB |
| Low | 29.3, 29.8 | 4%, 1% | 13.9, 12.8 | 5.6, 5.3 | 29.5, 30.0 | 2%, 1% | 196 to 221 MB |

- **Memory is solved:** 1,605 MB before, 349 now, limit 400. The street brings two more pairs of pictures (`models_out`, `models_big`, reckoned about 44 MB each), so Ultra would come to about 437 MB: S2-11 and S2-40 have to find 40 MB or load `models_big` only near a market.
- **The steps of 30 hold.** Triangles, draw calls and script time are within their limits everywhere.
- **The steps of 60 do not hold,** although script and graphics together need 12 to 16 ms of 16.7. A step held at 30 shows more graphics time than one at 60 with more pixels: the phone lowers its clocks when it may, so a time alone says little. Cause not known yet; S2-40 looks for it: how frame pacing (it is on, mode 2) and the engine's own limit get along first, heat second.

## 2026-12-25: S2-40, what the engine's own code says about late frames

Read in Godot 4.7.2 (`core/os/os.cpp` `add_frame_delay`, `drivers/vulkan/rendering_device_driver_vulkan.cpp`), not yet proven on the phone.

- **Two brakes at once.** On our steps of 60 `Engine.max_fps` was 60. Then the engine sleeps by its own clock until 16.67 ms are over, and the screen (Swappy, Android's frame pacing, on by default) holds the same frame to its own beat. The two clocks are never quite equal and a sleep ends late by itself, so a frame that would have fitted starts too late and waits a whole turn. `Quality3D.pace` now sets the engine's brake 6% above the step (64 for 60, 32 for 30): it never bites first, and Swappy still picks the right turn of the screen (it rounds up to whole turns).
- **Swappy's mode** (`swappy_mode`, 2 by default) is said to lower the frame rate by itself. In this version's code mode 2 switches that off and keeps the pipeline on; modes 0 and 1 switch it on. So the default is the one we want, whatever its name says.
- The probe now says for each late frame what was going on: a new shader, script, handing over to the chip, graphics, or "waited": nobody was busy. Many "waited" with two brakes and few with one is the proof.

The button "Find out (4 min)" in the lab measures it all in one run: the brakes against each other twice, what each part of the picture costs (drawn at 140% so that the chip runs at full speed: a time in ms means little while the phone may slow down), and a minute at the end for the heat.

## 2026-12-28: S2-22, the street under the limits of Medium (on the PC; the phone has not run it yet)

`python tools/world3d/shots3d.py` (sets `stage2`, `stage2_other`, `rooms`), 720 x 1280, Medium, without the HUD; triangles in thousands / draw calls. Allowed: 180 / 120.

| Place | Before | Now |
|---|---|---|
| south street, dusk | 207 / 175 | 168 / 109 |
| garden street, night | 195 / 138 | 175 / 112 |
| crossroads, noon | 188 / 145 | 177 / 128 on arriving, 167 / 119 settled |
| market, dusk | 184 / 123 | 172 / 111 |
| tavern corner, noon | 206 / 129 | 181 / 111 |
| castle, dusk (seed 7) | 181 / 113 | 169 / 99 |

What won it, the most first:

- **People and horses:** one plain mesh for each body throws its shadows for the sun and the flames (`ShadowBody`), instead of every surface of every part twice more: up to 40 draw calls for the hero alone. What looks alike on them is drawn as one surface (`OneSkin`): the hero's 25 surfaces are 10, a horse's 9 are 5. Nobody is drawn who stands wholly behind a closed house.
- **Beds and bushes** with two of every three of their leaves, a sixth larger, below High: 17,000 triangles in a street with many (`Plants3D._light_bed`).
- **Houses** keep their light shadow shape until they really open: 25,000 when he passes a door.
- **Loose things:** the dark at their feet and their shadows are one mesh for each 32 (16) cells (`Still3D`).
- Only the nearest 8 trees keep all their twigs.

Tried and given up: coarser bodies (2,000 triangles, and the horse's tail grew thin); welding the houses' shadow shapes (6 to 10% of little); kerbs in halves instead of quarters (3 draw calls for 4,000 triangles).

Found on the way: whoever changed clothes lost the names of his parts, and with them every saving that goes by name (`ActorRig._clear_mounted`).

All ten places of seed 7 hold the limits. **Still over:** the full tavern of seed 7 at night (206 / 129), the tavern corner (181), the tailor's (180.3), the crossroads while the houses round it are being made ready (128 calls).

**Script time** (PC, `tools/prof_frames.gd -- --view3d=1 --layout=9 --seed=9 --cell=3,-45`; `Prof` now has a span for each layer): 9 ms a frame once far chunks are laid, 13 while they are (4 ms of that is the budget for it, `BUDGET_USEC`; the queue of 48 chunks takes over 40 seconds to run dry). The dearest layer is the people's, 3.2 ms. One horse that comes near for the first time costs a single frame of 55 ms (`ActorLayer._make`). Not changed: see what the phone says first.

## The owner's Pixel 8, 28 December, "Test the new towns"

First run, at **Ultra** (the owner's own setting, so it says nothing about the goal at Medium): 12.1 to 15.5 frames a second at all four places, script 35 to 48 ms, graphics 47 to 56 ms, 140 to 215 draws (most 243), 475,000 to 720,000 triangles (most 839,000), textures 1,005 to 1,062 MB, 95% of the frames under 145 to 273 ms. The owner: "It stuttered".

Since then the test always runs at Medium, whatever is set, and says so in its figures.

**What was cut from the script time** (PC, debug build, Medium, `--streets=9`; mean ms a frame before -> after, day and night of each place, while another program was drawing on the same card):

| | South street | Garden street | Crossroads | Tavern corner |
|---|---|---|---|---|
| Noon | 32 -> 29 | 22 -> 20 | 26 -> 22 | 25 -> 22 |
| Night | 24 -> 21 | 16 -> 16 | 29 -> 17 | 41 -> 23 |

- Single frames of 100 to 700 ms: the game waited for the thread that plans a house (`BuildingKit.cfg`, `KitHouse.style_of`). Gone.
- New bodies are made for at most 3 ms a frame (`ActorLayer.MAKE_USEC`); 40 people at once took 146 ms.
- Plants, small things and grass are chosen in turn, not in one frame, and at every 0.8 units the camera goes instead of 0.5.
- Houses, doors and people out of the picture are stepped a few times a second.
- Left: one road search of about a second after a long jump (`Roads.prelink_step`, the 2D game has it too), first loads of a model.

### Pixel 8 at Medium (28 December, second app)

17.1 to 20.7 frames a second (goal 30), script 21 to 28 ms, graphics 26 to 40 ms, 97 to 131 draws (most 147), 119,000 to 225,000 triangles (most 253,000), 2,133 to 2,143 MB of textures. The worst place is the tavern corner at noon: 17.1 a second, script 27.8 ms, graphics 40.2 ms. The first app at Ultra held 1,005 to 1,062 MB: the textures doubled.

Since then (28 December, PC, 720x1280, Medium): the 2D sheets of the townsfolk are no longer made when the 3D view draws them as models (`HeroSprites.clips_of`): 458 MB of textures in a 3D game instead of 768 MB. The speed test now lists what each part costs (`COST` and `TIME` lines). Not yet measured on the phone.

## 2026-12-31: what every town shares, lighter (S3-33; PC, 720 x 1280, Medium; the phone has not run it)

`bash tools/world3d/weigh.sh --seed=7 --at=market1@12@m1 [--parts=1] [--nodes=1] [--script=1] [--textures=1] [--pics=DIR]` weighs places of the running game in one start. Allowed: 180,000 triangles, 120 draws. Script: mean ms a frame while the hero walks to and fro.

| Place (seed) | Triangles | Draws | Script |
|---|---|---|---|
| market, noon (9) | 232,000 -> 189,000 | 136 -> 124 | 22.6 -> 19.4 |
| market from the north-west, noon (9) | 251,000 -> 194,000 | 128 -> 118 | |
| market, night (9) | 223,000 -> 172,000 | 144 -> 123 | |
| market, noon (7) | 217,000 -> 164,000 | 149 -> 128 | |
| market by the castle, noon (7) | 265,000 -> 180,000 | 138 -> 133 | 19.3 -> 17.0 |
| market by the store, noon (7) | 250,000 -> 193,000 | 142 -> 128 | 13.3 -> 10.3 |
| crossroads (9) | 166,000 -> 144,000 | 106 -> 105 | |
| tavern corner (9) | 162,000 -> 137,000 | 101 -> 99 | 10.5 -> 9.0 |
| south street, dusk (9) | 171,000 -> 146,000 | 117 -> 113 | |
| opened hospital (9) | 196,000 -> 196,000 | 120 -> 119 | |
| village, night (12) | 234,000 -> 197,000 | 162 -> 150 | |

Textures: towns 440 to 475 MB as before; the village 902 -> 708 MB.

What won it:

- **Townsfolk** threw the shadow of their whole fine body: now a plain one of 1,200 to 1,700 triangles, made ahead (`crowd/middle.res`, `tools/world3d/crowd_middle.gd`). Below High the nearest wear a body with two thirds of the triangles that keeps hands, caps and armour (the engine's own coarser forms drop them).
- **Trees, beds, bushes:** the camera never turns, and trees hardly do: a third to a half of their twigs and leaves make up 97% of what is seen (`pieces/leaves_seen.res`, `tools/world3d/leaves_seen.gd`). The others are not drawn below High. Run both tools again after a body or a plant changed; the tests say so.
- **Shadows** are drawn once more for FrontLayer's own picture only where they fall on a tree before the hero (`ShadowKeeper.seen_by_sun`): it was every house and stall, twice.
- **Stalls** lose the triangles they always hide of themselves (`FrontOnly.unhidden`), a third to a half.
- The dark under everybody's feet is one draw (`ActorLayer._feet`).
- **Script:** townsfolk far out of the picture step every 12th frame, those who stand still keep their place and the lean of the ground, the strongest flame is asked for every 4th frame; `art.json` was read from the disk several times a frame, `market.json`, `street.json` and `looks.json` thousands of times for a town.
- **Beasts and bandits:** a picture that a worker thread loads by itself is never let go by the engine (44 MB a kind, beside the 60 MB sheet made of it). The main thread asks for it now (`HeroSprites.bring`), and sheets that nobody needed for three minutes go. Likely a part of the 2.1 GB on the phone: its next run will say.

Tried and given up: the engine's coarser forms for stalls (bottles and apples vanish) and townsfolk (hands vanish); whole blossoms instead of thinned ones (fuller roses: another look).

**Still over, and only to be had in the buildings' files or at the cost of the look:** the shadows of an opened set (all its parts throw their own: 73,000 triangles in the hospital, `SetNode`), those of the houses (37,000 at the store's market, `KitHouse._shade`), the crops round a village (48,000, 27 draws). Kerbs and ground take 25 to 30 draws of every view.
