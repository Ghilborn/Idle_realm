# 14.8 Street classes, main-street riding, hitching posts

Owner goal: horses on main streets, tied at hitching posts. Design §6.1a: "Horses may be ridden
only on main streets. To enter a building or a side street/alley the hero ties the horse at a
hitching post (always safe there)."

## What was already there

- Street classes: `Settlement._street_class_of` / `SettlementTown.street_class(cell)`: `main`
  (main streets, plazas, town gates, bridges), `side` (side streets, quays), `alley` (lanes), `none`.
  Kept as is (plaza is part of the main class: riders may cross it).
- Hitching posts: `SettlementLayout._place_hitching_posts` puts them on main-street frontage (a
  curb beside them, not on a door front or ramp) at side-street mouths (`hitching.spacing` apart)
  and beside main-street doors. They are non-blocking props (`hitching_post` in `PropArt`).
  The layout is unchanged by 14.8 (layout hashes, maps and tests stay as they were).

## Added

- `SettlementTown` (section "Riding and hitching posts"):
  - `rideable(cell)`: main-class open ground inside the town's land (not a stall, fountain, ...).
  - `hitching_posts`: the layout's posts that are rideable and joined to a gate by main streets.
  - `post_for(goal)` / `post_steps(goal)`: the post with the shortest walk to the goal (from a
    building, its door), from one multi-source walk field over open ground (like the 14.6 service
    fields; `_flood` is now shared by both).
  - `ride_path(from, to)`: a path over rideable cells only (field from the target, cached 16 deep,
    descended 8 ways where both corners are rideable and level).
  - `is_post`, `post_side` (where a tied horse stands), `tied_horses` (scenery).
- Hero (`hero.gd`, horse section): `horse.where` gains `"post"` (with `horse.post`).
  - `is_mounted`: in the home city inside the wall only on rideable cells; on the city's land
    outside the wall (roads, fields) too; elsewhere as before (on foot in safe places).
  - `_horse_stop(dest)` replaces the always-Stables rule:
    - riding in, bound inside the wall: `tie` at `post_for(goal)`; staying (below) `stable`;
      going home (house + Go home) the horse is led home as before;
    - tied, and leaving the city's land (not just the wall: a hop to the fields isn't worth the
      walk back) / going home: walk back and `untie`; a night in town leaves it
      tied (a post is safe; fetching it to the Stables made the hero untie and re-tie it whenever
      the plan changed on the way: seen in the flip-flop sweep);
    - stabled, and leaving: `fetch` (as before).
  - `staying_in_town()`: a plan of `hitching.stay_seconds` (120) or more, or one of
    `hitching.night_acts` (Socialise, Rest, Go home) in the Night phase (`data/horses.json`).
  - `_travel`: after the stop and the gate waypoint, `_ride_leg` follows `ride_path` while the
    hero is mounted on a rideable cell and the leg ends on one (post or gate).
  - `_tend_horse_place`: a hero off the main streets with the horse inside the wall and staying
    inside it (a teleport) ties it at the nearest post (was: magically stabled); an unknown post
    (old save) sends it to the Stables. No magic when leaving, so no tie/untie loop.
  - The tied horse is drawn as an `Animal` beside its post (`_tend_post_horse`).
  - Transitions only go hero→post, hero→stables, post→hero, stables→hero, and post→hero only
    when leaving or going home: never post→Stables, so a visit can't loop between them.
- Brain (`should_switch`): while a must-do rule holds (bag full, hurt, ...) a candidate no longer
  replaces the plan it gave (seen in the sweep: a bag-full town run and crafting at the
  Carpenter's swapped every 4 s for 160 s, seed 1 free archer).
- Scenery: `hitching.tied_horse_share` (0.3) of city posts get a townsfolk horse beside them,
  streamed per chunk by `SettlementStreamer` (an `Animal`, no pathing: cheap).
- HUD: "tied at a hitching post".
- Fix: `HorseMount` drew the rider's legs on itself from the legs layer's `_draw` (an engine error
  every frame while riding with voxel art); they now draw on the layer.

## Tests (`tests/test_streets.gd`)

Street classes vs layout kinds; posts on walkable main frontage, ridden to from every gate with
legal steps, a post near where each service door's walk meets a main street; the hero rides in
by main streets, ties up, walks to the bank, walks back, unties and rides out; a long stay / night
drink uses the Stables, a horse already tied stays at its post overnight, leaving fetches it once.

## Left

- Villages and extra cities (14.10): the hero still leads the horse on foot there (no posts used).
- A Stables trip off the main streets is led on foot but not routed via a post.
- Some trades deep in the wards are a long walk (up to ~85 steps) from the nearest post; more
  posts would need main streets nearer them (or posts on side streets, against the design).
- Townsfolk riders on the move (only tied scenery horses so far).
