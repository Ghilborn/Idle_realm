> **History.** The newest hand-over is named at the top of `docs/plans/world_rebuild/START.md`. Do not start from it.

# Phase 3, where it stands (28 December 2026, morning)

12 of 35 tasks are done; it was 6 the evening before. Done in the night: S3-05, S3-07, S3-08, S3-12, S3-31, S3-32.
Everything is behind the switch (layout version 9); players see none of it.

## New in the night
- Old saves move into the new city. Copies of six real characters load without a loss; none of them owned land, that part is tested with made-up saves.
- People, night life, quests, trips and maps work in the new city.
- Villages (S3-13, not finished): green, well, tavern, homes, farmhouses, barns. Left: fields, scarecrow, windmill, chapel, a lantern at the lane's mouth.
- City gates: 4 of 5 bare ones closed. One stays open, where a road leaves through a corner of the wall (coast city, seed 4).
- A stand-in pier with boats and lanterns. `--standins=1` lists what is still a stand-in.
- Lighter: the swamp went from 254,808 to 161,917 triangles, and from 152 to 100 draws.

## Weight at Medium, by day (limits 180,000 triangles, 120 draws)
12 views of one city: 94,000 to 205,000 triangles, 78 to 126 draws. Three are over the first limit, four over the second.
The village at 1080 x 1920: 153,722 / 107 by day, 165,834 / 136 at dusk (too many draws).

## Checks
- Full check after the villages: all 536 tests pass, 691,279 checks. It still ends in CHECK FAILED: engine messages at closing (they were there before), and one test process crashed while closing.
- That crash was looked into; the 3D view and the runner now clean up after themselves. After it: 311 tests of the affected check pass and no process crashes. The engine messages (materials made on worker threads without a window) still turn the check red.
- The old city tests in the new city: six fail. Four expect the old city's size or plan, one a rowboat's berth on open water in one coast city, one finds two hitching posts 26 to 39 steps out of the way.
- "Startup stays within budget" fails when it is run by itself, passes in the full check, and does so without the villages as well; `main` also lays an extra city out near the start.

## Not tested
A phone, the blocky look, upper floors, rooms of the other building types, finger taps on work stations, the inn's beds and guild practice by picture, night weights of the city.

## Next
Rooms, inns, villas, castle and guilds (17 tasks) wait for the owner's yes on the three sample rooms.
