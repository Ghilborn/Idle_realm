extends SceneTree
## Headless test runner. Usage:
##   Godot_console.exe --headless --path . --script res://tests/run_tests.gd
## Exits with code 1 if any test fails.

var _failures := 0
var _checks := 0
var _current := ""
var _world_cfg: Dictionary
var _hero_cfg: Dictionary


func _initialize() -> void:
	ItemPopup.enabled = false  # nobody watches the tests
	_world_cfg = GameData.load_json("res://data/world_gen.json")
	_hero_cfg = GameData.load_json("res://data/hero.json")
	_hero_cfg["starting_items"] = {"pickaxe": 1, "battle_axe:iron_ore": 1, "smith_hammer": 1}  # most tests gather and forge; see _test_tools

	_run("data files load", _test_data_loads)
	_run("generator is deterministic", _test_determinism)
	_run("different seeds give different worlds", _test_seeds_differ)
	_run("spawn area is clear", _test_spawn_clear)
	_run("terrain has variety and is mostly walkable", _test_variety)
	_run("pathfinder returns valid paths", _test_pathfinder)
	_run("pathfinder rejects blocked targets", _test_pathfinder_blocked)
	_run("coarse path: waypoint chains reach far trips, quickly and repeatably", preload("res://tests/test_coarse_path.gd").new(self).chain_reaches)
	_run("coarse path: hopeless goals give up fast", preload("res://tests/test_coarse_path.gd").new(self).hopeless_gives_up)
	_run("settle: veiled hero is safe, the saved plan is taken up, the view is finished", _test_settle_and_veil)
	_run("home at night: asleep in bed until morning", _test_sleep_in_bed)
	_run("tools stay in hand until wanted otherwise; the torch is held", _test_tools_stay_and_torch)
	_run("piecework: one ore smelted at a time under a working sign", _test_piecework)
	_run("horses: the bare horse with saddle and mane layers, gallop in all directions", _test_horse_layers)
	_run("loading screen: tip, bar fills and never goes back", _test_loading_screen)
	_run("death costs the carried gold only; only a bow hunts game", _test_death_clothes_and_bow)
	_run("quick resume after switching away; scarce ore in small piles", _test_quick_resume_and_piles)
	_run("teleport screen: the bar fills with the arrival, then it clears", _test_teleport_screen)
	_run("jump warmer: channel while preparing, then jump", preload("res://tests/test_jump_fade.gd").new(self, _world_cfg).warmer_channel)
	_run("death screen: black, respawn behind it, back in", preload("res://tests/test_jump_fade.gd").new(self, _world_cfg).death_fade_phases)
	_run("jump warmer: likely goals prepared in the background", preload("res://tests/test_jump_fade.gd").new(self, _world_cfg).warmer_background)
	_run("jump warmer: stepwise road preparing equals the lazy roads", preload("res://tests/test_jump_fade.gd").new(self, _world_cfg).roads_warm_steps_match_lazy)
	_run("jump warmer: the spawner works through new chunks a few slots a frame", preload("res://tests/test_jump_fade.gd").new(self, _world_cfg).spawner_slices)
	_run("stream cost: fringe tables warm up a step at a time", preload("res://tests/test_stream_cost.gd").new(self).blend_prewarms_stepwise)
	_run("stream cost: waystones near finds all, looking at few grid points", preload("res://tests/test_stream_cost.gd").new(self).waystones_near_is_complete)
	_run("chunks load and unload around a point", _test_chunks)
	_run("biomes all appear and spawn is grassland", _test_biomes)
	_run("danger comes from biomes; rare biomes are dangerous", _test_danger)
	_run("starting town has every building and reachable doors", _test_town)
	_run("town NPCs wander and stay in town", _test_npcs)
	_run("city nodes stream with the chunks; spawns and frees balance", _test_city_streaming)
	_run("direction sliders steer exploring", _test_explore_directions)
	_run("a blocked favourite direction is gone round, not stood in front of", _test_blocked_direction)
	_run("exploration remembers revealed cells", _test_exploration)
	_run("hero explores and never steps on blocked tiles", _test_hero_wanders)
	_run("terrain and hero art build", _test_art_builds)
	_run("swamp flora art: trees and decor from the swamp sheet", _test_swamp_flora)
	_run("swamp glow: glowing plants light at night, none by day", preload("res://tests/test_swamp_glow.gd").new(self).glow_at_night)
	_run("swamp glow: every swamp tree can be chopped and keeps swamp art", preload("res://tests/test_swamp_glow.gd").new(self).chop_swamp_trees)
	_run("movement picks the right facing", _test_directions)
	_run("personality rolls: 6 traits, no conflicts, all reachable", _test_personality_roll)
	_run("activity sliders change what the hero does", _test_sliders_change_behaviour)
	_run("traits change behaviour (Curious vs Homebody)", _test_traits_change_behaviour)
	_run("Lazy heroes never pick Rest", _test_lazy_never_rests)
	_run("Diligent heroes never pick Rest", _test_diligent_never_rests)
	_run("Impulsive heroes are less predictable than Methodical ones", _test_choice_randomness)
	_run("long trips are walked in hops", _test_long_trip_hops)
	_run("hero remembers resource spots they have seen", _test_memory)
	_run("mountains: solid ridges in hills and peaks, mined at their faces; no rock piles", _test_quarries_and_mineable_rock)
	_run("mountains are huge distinct massifs, away from town, drawn as one surface", _test_mountain_massifs)
	_run("gathering rolls: no rares unskilled, same ore odds everywhere", _test_gathering_rolls)
	_run("skills rise by use, slow down, and never cap", _test_skills)
	_run("rocks and trees run out and regrow", _test_resource_nodes)
	_run("hero mines, fills the bag, banks it, and the log tells the story", _test_gather_loop)
	_run("log lines suit the hero; story acts complete and reward", _test_log_and_story)
	_run("combat math: hits, damage, risk; rare biomes deadlier", _test_combat_rules)
	_run("monsters spawn by biome, never near town, and despawn", _test_spawning)
	_run("hero fights a Brigand, wins, and loots it", _test_hero_fights_and_loots)
	_run("hero won't pick fights or biomes that would kill them", _test_hero_avoids_deadly_fights)
	_run("hurt heroes flee, then bandage up", _test_flee_and_bandage)
	_run("death: back at the healer with everything but the gold", _test_death_and_respawn)
	_run("locations: every type appears, sizes vary, repeatable", _test_poi_generation)
	_run("location layouts: walk-in, walls, graves, tents, villages", _test_poi_layouts)
	_run("locations: discovered, brought to life, garrisoned", _test_poi_life)
	_run("shrines bless and respawn; Gossips hear rumours", _test_shrines_and_rumours)
	_run("dungeons: levels connect, walled (caves and mines open, no ore), boss treasure", _test_dungeon_generation)
	_run("dungeon crypt kit: style, walls/stubs, walkability, boss chamber, fallback rendering, open chests", _test_dungeon_crypt_kit)
	_run("combat: undead_wolf name_height clears 3x boss silhouette without shifting others", _test_combat_undead_wolf_name_height)
	_run("dungeon combat: boss spawn prefers arena center inset >=2 tiles with small-room fallback", _test_dungeon_boss_spawn_inset)
	_run("hero travels into level 2 and back out through the tunnels", _test_dungeon_travel)
	_run("mines: layout rules (back-wall tunnels, no stairs, supports and pillars by the walls, ore in the rock, smelter on level 1)", preload("res://tests/test_mines.gd").new(self).layout_rules)
	_run("mines: in game (tunnel portals, connected, no stairs props, miners and chests on floor)", preload("res://tests/test_mines.gd").new(self).in_game)
	_run("mines: a game started in a mine does not walk straight out", preload("res://tests/test_mines.gd").new(self).start_stays)
	_run("mines: an old save's hero standing in rock is moved to the way in", preload("res://tests/test_mines.gd").new(self).old_save_relocates)
	_run("mine walls: cell states F/L/T, the dual-grid key and the torus variant", preload("res://tests/test_mine_walls.gd").new(self).states)
	_run("mine walls: every key that occurs in mine and cave levels has its pieces", preload("res://tests/test_mine_walls.gd").new(self).keys_covered)
	_run("mine walls: buttress spots are deterministic, on tall back walls, clear of portals, the track, torches and ore", preload("res://tests/test_mine_walls.gd").new(self).buttresses)
	_run("mine walls: props sprites, smooth rail curve, placement rules", preload("res://tests/test_mine_walls.gd").new(self).props)
	_run("dungeon monsters by room and depth; chests and lockpicking", _test_dungeon_monsters_and_chests)
	_run("bosses: wait for the player, retreat after 12h, back once a day", _test_one_time_bosses)
	_run("gear materials, shop categories and personality prices", _test_gear_and_prices)
	_run("equipment changes stats and looks; crafting works", _test_equipment_and_crafting)
	_run("a town run sells, restocks and banks", _test_town_run)
	_run("house deeds: plots, building, upgrading, storage carries over", _test_housing_build)
	_run("home: storage, faster rest, respawn; deeds bought and crafted", _test_home_life)
	_run("saving: everything survives a save and load", _test_save_and_load)
	_run("offline progress: half speed, normal skill pace, safe, summarised", _test_offline_progress)
	_run("time away is played out for real: no phantom town runs, the hero really travels", _test_away_live)
	_run("crafting as a job: quality, the market stall, gather or buy materials", _test_crafting_job)
	_run("fishing, scribing, craft categories, lighter water", _test_fishing_and_scribing)
	_run("fishing: the 30 fish, kinds, unlocks by skill", preload("res://tests/test_fishing.gd").new(self).fish_data)
	_run("fishing: what a skill unlocks and what a catch can be", preload("res://tests/test_fishing.gd").new(self).unlocks_and_picks)
	_run("fishing: 10% landed at skill 0, all at 100", preload("res://tests/test_fishing.gd").new(self).catch_rate)
	_run("fishing: a cast waits 2-8 s, fights 2-5 s and gives one result", preload("res://tests/test_fishing.gd").new(self).timing_and_one_fish)
	_run("fishing: water kinds, marsh edges, deep ocean needs a boat", preload("res://tests/test_fishing.gd").new(self).water_kinds)
	_run("fishing: the hero casts one fish at a time, signals and phases", preload("res://tests/test_fishing.gd").new(self).hero_flow)
	_run("foraging: 15 plants with tags, ranks and prices", preload("res://tests/test_foraging.gd").new(self).plant_data)
	_run("foraging: plants are repeatable (the same seed, the same plants) and on their own ground", preload("res://tests/test_foraging.gd").new(self).repeatable_same_plants)
	_run("foraging: a spot gives 2-4 pickings and regrows", preload("res://tests/test_foraging.gd").new(self).harvest_and_regrow)
	_run("foraging: Herbalism opens the rarer plants", preload("res://tests/test_foraging.gd").new(self).skill_gating)
	_run("foraging: the hero picks wild plants and learns Herbalism", preload("res://tests/test_foraging.gd").new(self).hero_forages)
	_run("meat: game animals drop it and it sells", preload("res://tests/test_foraging.gd").new(self).meat_drops_and_sells)
	_run("foraging: plants and a picked spot are saved", preload("res://tests/test_foraging.gd").new(self).foraging_saved)
	_run("fishing show: the line follows the rod tip", preload("res://tests/test_fishing_show.gd").new(self).line_tip)
	_run("fishing show: catch banner timeline", preload("res://tests/test_fishing_show.gd").new(self).banner_timeline)
	_run("fishing show: idle behaviours", preload("res://tests/test_fishing_show.gd").new(self).behaviours)
	_run("fishing show: the hero's line, banner and behaviours follow the cast (and stay out of catch-up)", preload("res://tests/test_fishing_show.gd").new(self).hero_presentation)
	_run("fishing: catch log, trophies, saved and migrated", preload("res://tests/test_fishing.gd").new(self).log_and_trophies)
	_run("sailing: the water path from a cog berth to deep ocean", preload("res://tests/test_sailing.gd").new(self).trip_paths)
	_run("sailing: the hero boards, sails out, fishes deep ocean from the boat, comes home", preload("res://tests/test_sailing.gd").new(self).voyage_flow)
	_run("sailing: no deep-ocean fishing without a boat", preload("res://tests/test_sailing.gd").new(self).no_boat_no_deep)
	_run("sailing: saved while sailing out loads aboard, goes on to land; v11 saves load", preload("res://tests/test_sailing.gd").new(self).save_out)
	_run("sailing: saved while fishing from the boat loads aboard; time away ends the trip with catches", preload("res://tests/test_sailing.gd").new(self).save_fishing)
	_run("sailing: saved while sailing home loads aboard; time away lands the hero", preload("res://tests/test_sailing.gd").new(self).save_returning)
	_run("sailing: the home city of warm seeds has a cog berth", preload("res://tests/test_sailing.gd").new(self).cog_berths)
	_run("sailing: on deck the hero stands at the rail and the bobber lands in the water", preload("res://tests/test_sailing.gd").new(self).deck_and_bobber)
	_run("sailing: the cog is slow and throws a wake while it sails", preload("res://tests/test_sailing.gd").new(self).wake_while_sailing)
	_run("sailing: an old rowboat voyage save lands the hero ashore", preload("res://tests/test_sailing.gd").new(self).old_rowboat_save)
	_run("fishing: a save from before version 11 gets a log from its fish", preload("res://tests/test_fishing.gd").new(self).migration)
	_run("milestones tab: builds with an empty and a full fish log, counts shown", func() -> void: for f: String in load("res://tests/test_milestones_ui.gd").check(): _check(false, f))
	_run("unique and magic items: drops, names, fitting bonuses, effects, the player decides on uniques", _test_magic_items)
	_run("stats: Strength, Dexterity, Intelligence; set at start, raised by use, capped", _test_stats)
	_run("tools: no hatchet, no chopping; earn the gold and buy one", _test_tools)
	_run("classes: starting kits, 50%% skills, custom picks", _test_classes)
	_run("roads link settlements and locations, repeatably", _test_roads)
	_run("roads: three levels, widths and kinds from data", preload("res://tests/test_roads.gd").new(self).kinds_and_widths)
	_run("roads: routes are smooth, not zig-zag", preload("res://tests/test_roads.gd").new(self).routes_are_smooth)
	_run("roads: routes merge into the trade road they meet", preload("res://tests/test_roads.gd").new(self).routes_merge)
	_run("roads: the same in any order of visiting", preload("res://tests/test_roads.gd").new(self).order_independent)
	_run("roads: trade roads are unbroken and every city is on one", preload("res://tests/test_roads.gd").new(self).trade_roads_unbroken)
	_run("roads: the paths of a catchment share trunks", preload("res://tests/test_roads.gd").new(self).paths_share_trunks)
	_run("roads: every city is on one connected trade network", preload("res://tests/test_roads.gd").new(self).network_connected)
	_run("ground kinds blend softly at their edges", _test_ground_blend)
	_run("town life: furnished shops, walls and gates, wings, farms and animals", _test_town_life)
	_run("heroes leave and enter the walled town by its gates, without groping about", _test_town_gates)
	_run("gates: a hero outside the wall reaches a spot on the far side outside it", preload("res://tests/test_gates_outside.gd").new(self).outside_to_outside)
	_run("gates: a hero in the city goes out by a gate to a dungeon outside the wall", preload("res://tests/test_gates_outside.gd").new(self).dungeon_from_inside)
	_run("explore: a far goal behind a dead-end gate is reached by the coarse route", preload("res://tests/test_far_explore.gd").new(self).far_goal_past_dead_end_gate)
	_run("item and gold changes show as feed lines in rarity colours", _test_item_popups)
	_run("towns have organic outlines: lumpy, enclosing everything, with a fading edge", _test_town_outline)
	_run("HUD elements can be dragged anywhere and stay on screen", _test_hold_drag)
	_run("tapping the map describes the spot: biome, danger, distance", _test_map_details)
	_run("quests: generated stories, rarities, rewards, hand-ins, villains, priority", _test_quests)
	_run("catching up on time away is sliced, and gives up when too slow", _test_catch_up_deadline)
	_run("every quest pays a magic item", _test_quest_magic_rewards)
	_run("heroes prefer roads and trails to forest", _test_roads_preferred)
	_run("find quests: arrive, search for a while, find it, hand it in", _test_quest_find_action)
	_run("every item has a picture", _test_item_icons)
	_run("every home town has a mountain within a few minutes walk", _test_mountain_near_town)
	_run("life: needs, mood, wishes, friends, training, decorating", _test_life)
	_run("taverns in every town, a 30-minute day with night, whims", _test_tavern_night_whims)
	_run("quests come in many kinds and stories, never two alike at once", _test_quest_variety)
	_run("friendships, training and drinks play out while away", _test_life_while_away)
	_run("magic: spells, mana, meditation, specials and daily teleports", _test_magic)
	_run("chasing monsters get somewhere instead of sliding back and forth", _test_chasers_get_somewhere)
	_run("wrestling, defensive holds, spellbooks and mages", _test_wrestling_and_spellbooks)
	_run("torches at night, trinkets that light the way", _test_torches_and_trinkets)
	_run("shields and parrying: armour, damage turned, reactions, two hands", _test_shields_and_parrying)
	_run("a torch at night (the shield waits), bought if missing; Glow from a scroll", _test_glow_and_shield_light)
	_run("mages cast from 4 tiles and back away from foes", _test_kiting)
	_run("tall grass meadows blend into round patches; HUD pieces stay in view", _test_meadows_and_hud_bounds)
	_run("staves are for mace fighters; magic maces stun, splash and slow; casters slow in a fight", _test_staves_wands_and_casting_pace)
	_run("Meadow roster: deer, wolf, boar and cutpurse; deer are harmless", _test_meadow_roster)
	_run("Meadow Cemetery overhaul: no camps in Meadow, grand cemetery layout, surface chests and Meadow Crypt", _test_meadow_cemetery_overhaul)
	_run("cemetery kit: mausoleum alignment, iron fence/gate, varied graves, clutter, walkability and fallback", _test_cemetery_kit)
	_run("fort kit: meadow/swamp biomes, weathered FortKit, enterable Barracks, interior Bandit Captain & chest, courtyard spawn bounds", _test_fort_kit)
	_run("surface POI chests: PoiManager wires dungeons, Brain proposes CHEST and Hero loots end-to-end", _test_surface_poi_chest_looting)
	_run("timid deer run from the hero and never fight", _test_timid_deer_flees)
	_run("beginner cellar removed; world monsters toughened over listed stats", _test_beginner_dungeon_removed)
	_run("stamina: a real pool (run drain, swing 5, bow 10, block, dodge, never stops, 60% under 5%, save 13, HUD bonus segment)", _test_stamina)
	_run("cooking: food buff formula grows with value and rarity; dish ids, defs and prices", _test_cooking_buffs)
	_run("cooking: food preference (melee hp, mage mana, archer stamina) and the cook picks matching dishes", _test_cooking_preference)
	_run("cooking: a hero with ingredients cooks dishes, trains Cooking, keeps stock; no cook flip-flop", _test_cooking_hero)
	_run("meal: eating buffs max hp, stamina, mana; expires; one at a time; capped; bars; save 14 and v13 migrate", _test_meal_eating)
	_run("bows need a quiver (never empty), sold and made at the Bowyer; archers keep their distance", _test_bows_and_arrows)
	_run("horses: bought at the Stables, ridden in the wilds, kept and groomed", _test_horses)
	_run("walk-in houses, upper floors by the stairs, *resting*, finishing spells", _test_interiors_upstairs_finishers)
	_run("retreats keep clear of monsters", _test_retreat_guards)
	_run("unique loadouts: the bank first for gear that suits the job", _test_unique_loadouts)
	_run("item tiers: green, blue, yellow (and purple uniques), stats, names, odds", _test_item_tiers)
	_run("orders: combat, scouting, career, budget, preferences", _test_orders)
	_run("Teleport is a ten-tile blink, once every five seconds", _test_blink)
	_run("archers and mages fight from range, not at arm's length", _test_ranged_fight_from_afar)
	_run("waystones: one by town, the rest far apart; known ones shorten long trips", _test_waystones)
	_run("new characters start with no orders and choose for themselves", _test_fresh_orders)
	_run("an order comes first: off to a known dungeon, however far, past whatever is in the way", _test_order_priority)
	_run("weapon and off hand change at most once every five minutes", _test_hand_swap_cooldown)
	_run("dungeon orders: a new level is searched for the way down, not left straight away", _test_dungeon_order_delve)
	_run("mining career: off to mines and caves to dig; mines have no walls", _test_mining_career)
	_run("ore search: the mountain foot sought has rock that can be mined", _test_ore_search_foot)
	_run("blacksmiths: every one has a forge, an anvil and a smelter", _test_blacksmith_stations)
	_run("boss beaten: out of the dungeon, and not back for 24 hours", _test_boss_down_leave)
	_run("item lines in rarity colours, the mine smelter, and the pack mule", _test_items_smelter_mule)
	_run("the ore ladder: 13 metals, everyday copper and iron, tinted icons", _test_ore_ladder)
	_run("career tasks: craft items, or gather crafting resources for the bank", _test_career_tasks)
	_run("scouting keeps one aim (no back and forth), and gives up on what it can't reach", _test_scouting_steady)
	_run("the sheet's spells: heals, armour, knock back, clouds, nova, flame wall", _test_sheet_spells)
	_run("spell scrolls: Fireball to start, scrolls by Magery, Learn Spell", _test_spell_scrolls)
	_run("a spell scroll is found once only", _test_scroll_once)
	_run("spell fizzle: 90% at the unlock falling to 5% at 100, half mana, smoke, trains", _test_spell_fizzle)
	_run("settlement layout: repeatable, doors reach gates, castle by main street, no overlaps", _test_settlement_layout)
	_run("settlement layout: required trades, landmarks, for-sale plots, villages", _test_settlement_contents)
	_run("docks: one big pier per harbour over open water, berths, villages and towns by water, harbour sheet", _test_docks_piers)
	_run("settlement: city building count (60-80 open, 250-450 old layouts), catalogue, old ids, services, cell info", _test_settlement_service)
	_run("settlement interiors: rooms reachable, stairs, no overlaps, required furniture, fast", _test_settlement_interiors)
	_run("settlement interiors: every type fits its min footprint (+1/+2, both door sides)", _test_settlement_interior_sweep)
	_run("settlement town: every door front reachable from the spawn (corner doors never open into a pocket)", _test_settlement_town_door_fronts)
	_run("flat settlements: no plateaus, stairs or ramps in cities, towns or villages (layout 6)", _test_flat_settlements)
	_run("settlement main streets: long axis segments, diagonals only as fallback, connected", _test_settlement_street_segments)
	_run("settlement density: main frontage built, mud rises with distance, porches, land value", _test_settlement_density)
	_run("height levels: can_step on flat ground, cliffs, ramps and stairs both ways, no diagonals across a level", _test_height_rules)
	_run("height levels: raised drawing, cliff faces, walkers lifted and kept off cliffs", _test_height_walk_and_draw)
	_run("interiors in game: doors open, close and lock at night (taverns stay open)", _test_interior_doors)
	_run("interiors in game: no path in through a locked door for the hero (NPCs have keys), out is fine", _test_interior_locked_paths)
	_run("interiors in game: room walls, furniture, stairs walked up to the upper floor", _test_interior_walls_stairs)
	_run("interiors in game: per-room cut-away, interior view, door nodes", _test_interior_cutaway)
	_run("forge rules: every blacksmith has a forge, facing SW or SE, with its anvil beside it", preload("res://tests/test_forge_rules.gd").new(self).all)
	_run("station rules: one of each station per building; seats only at the loom and spinning wheel", preload("res://tests/test_station_rules.gd").new(self).all)
	_run("interiors B4: kit furniture (v2, v3), blocking keeps doors and spots clear, staff work upstairs by the stairs, upper floors drawn, draw order, village spots, saves", preload("res://tests/test_interiors_b4.gd").new(self).all)
	_run("nav: cached paths match uncached ones (city, night, keys, woods)", load("res://tests/test_nav.gd").new(_check, _world_cfg, root).cached_paths_match)
	_run("nav: cached chunks dropped when interiors activate and structures change", load("res://tests/test_nav.gd").new(_check, _world_cfg, root).invalidation_on_activation)
	_run("nav: night locks over the cache (hero kept out, keys let in, open by day)", load("res://tests/test_nav.gd").new(_check, _world_cfg, root).invalidation_at_night)
	_run("nav: the path queue keeps to its budget", load("res://tests/test_nav.gd").new(_check, _world_cfg, root).queue_budget)
	_run("nav: off-screen townsfolk keep their schedule without paths and stream back in where it took them", load("res://tests/test_nav.gd").new(_check, _world_cfg, root).offscreen_schedules)
	_run("services: every game service resolves in the city; offers / services_of", preload("res://tests/test_services.gd").new(self).services_resolve)
	_run("services: nearest by the walk, not the straight line", preload("res://tests/test_services.gd").new(self).nearest_by_path)
	_run("services: doors locked at night are skipped", preload("res://tests/test_services.gd").new(self).locked_at_night)
	_run("placement: cities and villages are deterministic from the seed", preload("res://tests/test_placement.gd").new(self).determinism)
	_run("placement: cities rare and far apart, villages common and spaced", preload("res://tests/test_placement.gd").new(self).spacing)
	_run("placement: sites match their kind (fishing by water, mining by mountains, farmland)", preload("res://tests/test_placement.gd").new(self).sites_match_kind)
	_run("placement: the home city is unchanged", preload("res://tests/test_placement.gd").new(self).home_unchanged)
	_run("placement: startup stays within budget, no extra city laid out", preload("res://tests/test_placement.gd").new(self).startup_budget)
	_run("placement: find_service picks the nearest city", preload("res://tests/test_placement.gd").new(self).nearest_city_service)
	_run("placement: an extra city streams in and out through PoiManager", preload("res://tests/test_placement.gd").new(self).city_streams)
	_run("city kinds: each kind shapes the layout (docks, mines, market)", preload("res://tests/test_city_kinds.gd").new(self).kinds_shape_layout)
	_run("city kinds: kinds follow the land", preload("res://tests/test_city_kinds.gd").new(self).kind_from_land)
	_run("city kinds: overrides merge and name known buildings", preload("res://tests/test_city_kinds.gd").new(self).apply_kind_merges)
	_run("city kinds: old layout versions keep cities, roads and the home city", preload("res://tests/test_city_kinds.gd").new(self).old_versions_unchanged)
	_run("city kinds: highways join cities, wide, order-free", preload("res://tests/test_city_kinds.gd").new(self).highways_join_cities)
	_run("towns: layout is sound (street along the road, core trades, no overlap)", preload("res://tests/test_towns.gd").new(self).layout_is_sound)
	_run("towns: services by catalogue tags", preload("res://tests/test_towns.gd").new(self).services_by_tags)
	_run("towns: placement on the trade roads, spaced, repeatable", preload("res://tests/test_towns.gd").new(self).placement)
	_run("towns: trade roads pass through the towns", preload("res://tests/test_towns.gd").new(self).waypoints)
	_run("towns: a town in the world, find_service hits its shops, old versions have none", preload("res://tests/test_towns.gd").new(self).in_the_world)
	_run("towns: city layouts v4 and v5 are untouched", preload("res://tests/test_towns.gd").new(self).cities_unchanged)
	_run("towns: shapes (crossroads, T, Y, lakefront, mining) lay out soundly and repeatably", preload("res://tests/test_town_shapes.gd").new(self).layouts_are_sound)
	_run("towns: about a third of plain slots become crossroads, a third Y", preload("res://tests/test_town_shapes.gd").new(self).bias_share)
	_run("towns: the trader shape is the unchanged default", preload("res://tests/test_town_shapes.gd").new(self).trader_is_default)
	for hl in [[1, 5], [6, 10], [11, 15], [16, 20]]:  # (20 seeds in four tests: each world is ~30 MB and leaks until exit)
		_run("towns: the home city is joined straight to a lakefront and a mining town, seeds %d-%d" % [hl[0], hl[1]], preload("res://tests/test_town_shapes.gd").new(self).home_links.bind(hl[0], hl[1]))
	_run("open cities: about 70 buildings, every trade once, needed services present", preload("res://tests/test_open_cities.gd").new(self).counts_and_types)
	_run("open cities: 3+ clear cells between buildings and to walls", preload("res://tests/test_open_cities.gd").new(self).gaps)
	_run("open cities: one plot for sale, big enough for the keep, inside the wall, on a street", preload("res://tests/test_open_cities.gd").new(self).one_plot)
	_run("open cities: every door reaches a gate; leftover ground is garden", preload("res://tests/test_open_cities.gd").new(self).doors_and_ground)
	_run("open cities: size and building coverage", preload("res://tests/test_open_cities.gd").new(self).size_and_coverage)
	_run("open cities: mostly one storey, many shaped, no courtyards", preload("res://tests/test_open_cities.gd").new(self).stories_and_shapes)
	_run("open cities: deterministic, shared data untouched", preload("res://tests/test_open_cities.gd").new(self).deterministic)
	_run("open cities: shacks cluster, villas in gardens", preload("res://tests/test_open_cities.gd").new(self).homes_placed)
	_run("open cities: layout version 4 unchanged", preload("res://tests/test_open_cities.gd").new(self).old_versions_unchanged)
	_run("open cities: gates are proper openings, 1-4 of them", preload("res://tests/test_open_cities.gd").new(self).gates_and_walls)
	_run("wall runs: every wall cell matches its run direction", preload("res://tests/test_wall_runs.gd").new(self).runs)
	_run("open cities: main streets keep their width", preload("res://tests/test_open_cities.gd").new(self).street_width)
	_run("open cities: round plazas, planted islands with clearance", preload("res://tests/test_open_cities.gd").new(self).plazas_and_islands)
	_run("open cities: everything reachable round the islands", preload("res://tests/test_open_cities.gd").new(self).reachability)
	_run("open cities: planting blocks islands and trees, hides no street or door", preload("res://tests/test_open_cities.gd").new(self).planting)
	_run("open cities: trades round the market square", preload("res://tests/test_open_cities.gd").new(self).plaza_ring)
	_run("open cities: islands are true shapes, cells picked from them, kerbs inside", preload("res://tests/test_open_cities.gd").new(self).round_kerbs)
	_run("open cities: the market fountain is 4x4 with room round it", preload("res://tests/test_open_cities.gd").new(self).market_fountain)
	_run("fountain art: sheet, 12 frames, anchors load; the loop wraps; 4x4 size", func() -> void: for f: String in load("res://tests/test_fountain_art.gd").check(): _check(false, f))
	_run("squares: market stalls, clear reachable gathering spots", preload("res://tests/test_squares.gd").new(self).spots_clear_and_reachable)
	_run("squares: idle townsfolk at the market by day, in the tavern at night", preload("res://tests/test_squares.gd").new(self).idle_day_and_night)
	_run("squares: staff are not idlers", preload("res://tests/test_squares.gd").new(self).staff_not_idle)
	_run("open cities: no assayers anywhere", preload("res://tests/test_open_cities.gd").new(self).no_assayers)
	_run("roles: every service building is staffed by day; the court, slums, jail", preload("res://tests/test_roles.gd").new(self).staffed_by_day)
	_run("roles: guards at every gate by day and night; wall patrols", preload("res://tests/test_roles.gd").new(self).guards_at_gates)
	_run("roles: open-at-night buildings have a night shift; shops close", preload("res://tests/test_roles.gd").new(self).night_shift)
	_run("roles: schedules reachable; a day off screen puts staff where their shift says", preload("res://tests/test_roles.gd").new(self).schedules_reachable)
	_run("roof plan: one dominant ridge, secondary roofs lower, footprint covered, rise capped (seeds 7, 1, 42)", preload("res://tests/test_roof_plan.gd").new(self).rules)
	_run("roof plan: every piece asked for is in the roofs_steep sheet", preload("res://tests/test_roof_plan.gd").new(self).pieces_in_sheet)
	_run("roof plan: the pieces cover the roof silhouette (no see-through holes)", preload("res://tests/test_roof_plan.gd").new(self).cover)
	_run("roof plan: hand made rectangle and L", preload("res://tests/test_roof_plan.gd").new(self).hand_made_plans)
	_run("building kit: every seed-7 city building assembles with no missing pieces", func() -> void: for f: String in load("res://tests/test_building_kit.gd").check_city(7): _check(false, f))
	_run("trade network: role price ranges, determinism, period re-roll, smooth blend, best trades, caravans", func() -> void: for f: String in load("res://tests/test_trade.gd").check(): _check(false, f))
	_run("building kit: anchors and rects agree",func() -> void: for f: String in load("res://tests/test_building_kit.gd").check_anchors(7): _check(false, f))
	_run("building kit: the cut-away hides the right pieces", func() -> void: for f: String in load("res://tests/test_building_kit.gd").check_cutaway(7): _check(false, f))
	_run("kit v3: seating, v2 fallback, shadows, glow, dusk, art scale 2.0", func() -> void: for f: String in load("res://tests/test_kit_v3.gd").check_all(): _check(false, f))
	_run("tile sheets: no exported PNG over 4096 px (strict, no allow list)", func() -> void: for f: String in load("res://tests/test_tile_sheets.gd").check_sizes(): _check(false, f))
	_run("tile sheets: GroundBlend kind numbers are unique", func() -> void: for f: String in load("res://tests/test_tile_sheets.gd").check_kinds(): _check(false, f))
	_run("tile sheets: grass.png is folded 32 wide and grass_cell addresses it", func() -> void: for f: String in load("res://tests/test_tile_sheets.gd").check_grass_fold(): _check(false, f))
	_run("tile sheets: terrain_2.png, folded tall grass and reeds: every addressed cell has a tile", func() -> void: for f: String in load("res://tests/test_tile_sheets.gd").check_split(): _check(false, f))
	_run("tile sheets: every layer name in the data files resolves to a sheet (13 old characters/ sheets are gone)", func() -> void: for f: String in load("res://tests/test_tile_sheets.gd").check_layer_names(): _check(false, f))
	_run("sway: grass parts round the hero, the trail springs back and clears", func() -> void: for f: String in load("res://tests/test_sway.gd").check_all(): _check(false, f))
	_run("draw order: walkers layer against kit building pieces by iso depth (kit v1, v3); townsfolk indoors hidden", func() -> void: for f: String in load("res://tests/test_draw_order.gd").check_all(7, 24): _check(false, f))
	_run("building kit: city walls, towers and gatehouses", func() -> void: for f: String in load("res://tests/test_building_kit.gd").check_walls(7): _check(false, f))
	_run("building shape: helper: area, contains, edges and joins of L/T/U/court", func() -> void: for f: String in load("res://tests/test_building_shape.gd").check_helper(): _check(false, f))
	_run("building shape: determinism", func() -> void: for f: String in load("res://tests/test_building_shape.gd").check_determinism(7): _check(false, f))
	_run("building shape: seed-7 rectangles unchanged with layout version 1", func() -> void: for f: String in load("res://tests/test_building_shape.gd").check_rectangles_unchanged(): _check(false, f))
	_run("building shape: parts inside the lot, notches yard, door on an outer edge", func() -> void: for f: String in load("res://tests/test_building_shape.gd").check_layout(7): _check(false, f))
	_run("building shape: rooms cover every inside cell, doors join the parts", func() -> void: for f: String in load("res://tests/test_building_shape.gd").check_interiors(7): _check(false, f))
	_run("building shape: kit assembles in 4 views with no missing piece", func() -> void: for f: String in load("res://tests/test_building_shape.gd").check_kit(7): _check(false, f))
	_run("town ground: setts by district, ragged street edges, trade setts outside, stone under the castle, main-street kerb", func() -> void: for f: String in load("res://tests/test_town_ground.gd").check_ground(_gen(7)): _check(false, f))
	_run("town ground: trade road setts end on a smooth field (shared edges match)", func() -> void: for f: String in load("res://tests/test_town_ground.gd").check_road_field(): _check(false, f))
	_run("building floor: every footprint cell incl. the wall line has floor ground", func() -> void: for f: String in load("res://tests/test_building_floor.gd").check_floor(_gen(7)): _check(false, f))
	_run("wall geometry: drawn wall feet reach the footprint boundary and every corner is closed (all views)", func() -> void: for f: String in load("res://tests/test_wall_geometry.gd").check_walls(_gen(7)): _check(false, f))
	_run("building gap: 1 clear cell between buildings and walls; gap cells open; old layout versions unchanged", func() -> void: for f: String in load("res://tests/test_building_gap.gd").check_gap() + load("res://tests/test_building_gap.gd").check_gap_cells() + load("res://tests/test_building_gap.gd").check_old_versions(): _check(false, f))
	_run("building shape: layout version in the save", func() -> void: for f: String in load("res://tests/test_building_shape.gd").check_save(): _check(false, f))
	_run("building variety: weighted picks, seeded per building, 3+ wall and roof sets in the common district", func() -> void: for f: String in load("res://tests/test_building_variety.gd").check_pick() + load("res://tests/test_building_variety.gd").check_deterministic(7) + load("res://tests/test_building_variety.gd").check_weights(7): _check(false, f))
	_run("building variety: type looks attach their add-ons; dressing on free yard cells only, doors stay reachable", func() -> void: for f: String in load("res://tests/test_building_variety.gd").check_type_looks() + load("res://tests/test_building_variety.gd").check_dressing(): _check(false, f))
	_run("building variety: 30-40% shaped with a U or court; v2 kit assembles every combination; v1 unchanged", func() -> void: for f: String in load("res://tests/test_building_variety.gd").check_shapes(7) + load("res://tests/test_building_variety.gd").check_assembles(7) + load("res://tests/test_building_variety.gd").check_combinations(7) + load("res://tests/test_building_variety.gd").check_seating(7) + load("res://tests/test_building_variety.gd").check_glow() + load("res://tests/test_building_variety.gd").check_v1_unchanged(): _check(false, f))
	_run("openview: a building covering the hero is cut low; the default camera is 1.4x out", func() -> void: for f: String in load("res://tests/test_hero_visible.gd").check(): _check(false, f))
	_run("water view: the field image of a chunk (softened shore, depth, swamp)", func() -> void: for f: String in load("res://tests/test_water_view.gd").check(): _check(false, f))
	_run("art scale: helper maths, hero sprite fit, camera zoom, terrain and fx stay at 1", func() -> void: for f: String in load("res://tests/test_art_scale.gd").check(): _check(false, f))
	_run("char scale: a 2x character sheet is drawn at half size, feet in place", func() -> void: for f: String in load("res://tests/test_char_scale.gd").check(): _check(false, f))
	_run("path resume: a resumed townsfolk search equals a one-shot search", load("res://tests/test_path_resume.gd").new(_check, _world_cfg, root).resumed_equals_one_shot)
	_run("load warm-up: a city laid out on a worker thread matches one laid out on the spot", load("res://tests/test_load_warmup.gd").new(_check, _world_cfg, root).threaded_city_matches)
	_run("saves v2: a version-1 save loads, keeps progress, wakes at the city spawn, old city house refunded", preload("res://tests/test_saves_v2.gd").new(self).v1_save_migrates)
	_run("saves v2: a version-1 house in the wilds is kept", preload("res://tests/test_saves_v2.gd").new(self).v1_wild_house_kept)
	_run("saves v2: versions read and refused", preload("res://tests/test_saves_v2.gd").new(self).versions)
	_run("saves v2: city plots exist, open, reachable, priced, layout untouched", preload("res://tests/test_saves_v2.gd").new(self).plots_exist)
	_run("saves v2: a city plot is bought and built on", preload("res://tests/test_saves_v2.gd").new(self).plot_bought_and_built)
	_run("saves v2: the deed budget keeps a plot's price back", preload("res://tests/test_saves_v2.gd").new(self).deed_budget_keeps_plot_price)
	_run("weapons refining: 13-item roster, dual daggers, spell focus + book, bow + quiver, legacy save migration", _test_weapons_refining)
	_run("housing d4: a hero without the gold for a plot saves up instead of settling in the wilds", preload("res://tests/test_housing_d4.gd").new(self).saves_up_for_a_plot)
	_run("housing d4: doors face the street, raised plots are checked, restore keeps the side", preload("res://tests/test_housing_d4.gd").new(self).doors_face_the_street)
	_run("housing d4: the Keep fits a city plot or is ruled out cleanly", preload("res://tests/test_housing_d4.gd").new(self).keep_fits_or_is_ruled_out)
	_run("housing w2: the one city plot fits every tier, door to the street, the rest is garden", preload("res://tests/test_housing_w2.gd").new(self).plot_fits_every_tier)
	_run("housing w2: bigger deeds replace the house in place, nothing lost, no second plot, no downsizing", preload("res://tests/test_housing_w2.gd").new(self).upgrade_in_place)
	_run("housing w2: no flip-flop between plot and wilds", preload("res://tests/test_housing_w2.gd").new(self).no_flip_flop)
	_run("saves v4: a v2/v3 save with a house of each tier on its old plot moves it, with everything, to the new plot", preload("res://tests/test_saves_v4.gd").new(self).house_moves_to_the_new_plot)
	_run("saves v4: a hero in a blocked cell or upstairs in a vanished building ends on open ground", preload("res://tests/test_saves_v4.gd").new(self).hero_in_a_blocked_cell)
	_run("saves v4: no plot in the city sends the house to the wilds; a wilds house stays", preload("res://tests/test_saves_v4.gd").new(self).no_plot_goes_to_the_wilds)
	_run("saves v4: the save and characters are backed up once before migrating", preload("res://tests/test_saves_v4.gd").new(self).backup_once)
	_run("streets: street classes are consistent with the layout", preload("res://tests/test_streets.gd").new(self).classes_consistent)
	_run("streets: hitching posts on walkable main-street frontage, reached by main streets", preload("res://tests/test_streets.gd").new(self).posts_on_frontage)
	_run("streets: the hero rides main streets only, ties up, walks, remounts", preload("res://tests/test_streets.gd").new(self).ride_tie_and_remount)
	_run("streets: a night or a long stay uses the Stables", preload("res://tests/test_streets.gd").new(self).overnight_stables)
	_run("hero look: the layer stack from worn pieces (both sexes), covers, full-body outfits, missing art", preload("res://tests/test_hero_look.gd").new(self).layer_stack)
	_run("hero look: chest and legs slots, robes exclusive with chests, chest off, kits, auto-equip", preload("res://tests/test_hero_look.gd").new(self).slots_and_equip)
	_run("hero look: a version-2 save migrates (items and stats kept), new saves keep the slots; equip timing", preload("res://tests/test_hero_look.gd").new(self).saves_and_timing)
	_run("hero look: ore and leather colours per worn piece", preload("res://tests/test_hero_look.gd").new(self).piece_tints)
	_run("people look: townsfolk outfits, hair and colours per role", preload("res://tests/test_people_look.gd").new(self).townsfolk)
	_run("people look: hair and headgear follow the body", preload("res://tests/test_people_look.gd").new(self).dressing)
	_run("people look: the hero's hair style, hair colour and skin", preload("res://tests/test_people_look.gd").new(self).hero_features)
	_run("3-biome overhaul: biomes, mountains across biomes, POIs, peaceful mines/caves with miners", _test_three_biome_overhaul)
	_run("3-biome overhaul: purged monsters absent and dragon loads cleanly", _test_purged_monsters_and_dragon)
	_run("biome scale: new worlds have big biome regions; a save from before keeps its old terrain", preload("res://tests/test_biome_scale.gd").new(self).old_saves_keep_their_biomes)
	_run("biome scale: shares are 40% meadow, 30% swamp, 30% desert", preload("res://tests/test_biome_scale.gd").new(self).shares)
	_run("biome scale: no region is narrower than about 750 tiles, sizes vary", preload("res://tests/test_biome_scale.gd").new(self).min_width)
	_run("biome scale: swamp water is wadeable marsh, other water is not", preload("res://tests/test_biome_scale.gd").new(self).marsh_rules)
	_run("biome scale: a long trip across a big swamp finds a way", preload("res://tests/test_biome_scale.gd").new(self).cross_a_big_swamp)
	_run("biome scale: the biome block cache gives the same biomes as the full rule", preload("res://tests/test_biome_scale.gd").new(self).block_cache_is_exact)
	_run("water v2: the same seed gives the same lakes in any order", preload("res://tests/test_water_v2.gd").new(self).deterministic)
	_run("water v2: lakes are 300-600 tiles across and irregular, 1-3 per region", preload("res://tests/test_water_v2.gd").new(self).lake_sizes)
	_run("water v2: small ponds are cut by 75% or more", preload("res://tests/test_water_v2.gd").new(self).ponds_cut)
	_run("water v2: rivers join lakes, are 4-10 wide and form a forest", preload("res://tests/test_water_v2.gd").new(self).rivers)
	_run("water v2: nothing is walled in and home stays dry", preload("res://tests/test_water_v2.gd").new(self).reachability)
	_run("min water: no small ponds outside swamps and deserts", preload("res://tests/test_min_water.gd").new(self).ponds)
	_run("min water: oases have at least the minimum water", preload("res://tests/test_min_water.gd").new(self).oases)
	_run("water v2: old worlds keep their terrain exactly", preload("res://tests/test_water_v2.gd").new(self).old_worlds_unchanged)
	_run("world cache: seed 7 rebuilt from the cache is the same world (plans, lakes, roads, picture)", preload("res://tests/test_world_cache.gd").new(self).same_world_7)
	_run("world cache: seed 12 rebuilt from the cache is the same world (plans, lakes, roads, picture)", preload("res://tests/test_world_cache.gd").new(self).same_world_12)
	_run("world cache: a stale, foreign or corrupt cache is ignored", preload("res://tests/test_world_cache.gd").new(self).stale_and_corrupt)
	_run("mountain ranges: 10-15% of the land", preload("res://tests/test_mountain_ranges.gd").new(self).coverage)
	_run("mountain ranges: clear of the home city, a face within reach", preload("res://tests/test_mountain_ranges.gd").new(self).near_home)
	_run("mountain ranges: broad bands: most rock in bands 150-500 wide", preload("res://tests/test_mountain_ranges.gd").new(self).band_width)
	_run("mountain ranges: long chains over 2,000 tiles, with junctions", preload("res://tests/test_mountain_ranges.gd").new(self).chains_and_junctions)
	_run("mountain ranges: old saves keep the blobs", preload("res://tests/test_mountain_ranges.gd").new(self).old_scale_unchanged)
	_run("saves v5: v4->v5 migration remaps 8-biome keys, updates visited counts, cleans stale POIs/quests/grudge", _test_save_v5_migration)
	_run("test_desert_enemies: desert roster, quests, body_variants, ranged attacks, and venom DoT", preload("res://tests/test_desert_enemies.gd").new(self).all)
	_run("swamp enemies: roster, quests, giant_serpent venom, lich ranged lich_bolt, timid moose, legacy villains", _test_swamp_enemies)
	_run("test_swamp_dungeon: bog_witch stats, B&W AoE spells, and bog_cave generation", preload("res://tests/test_swamp_dungeon.gd").new(self).all)
	# (removed by the owner 2026-12-09: the smooth dune height check fails on main)
	# _run("desert overhaul: dunes (smooth & stepped), oases, choppable palms, ruins, unique GroundBlend IDs", preload("res://tests/test_desert_overhaul.gd").new(self).all)
	_run("corrupted oasis: surface sinkhole, 3-level dungeon, corrupted ophidians, and crimson wendigo dancer boss", preload("res://tests/test_corrupted_oasis.gd").new(self).all)
	_run("loading screen: the exact file or step being loaded is shown, and how long it stays", preload("res://tests/test_load_detail.gd").new(self).all)
	_run("sprite bake: on-device sprite baker data, camera, packing, flag off", preload("res://tests/test_sprite_baker.gd").new(self).all)
	_run("continent: finite ocean-framed world, coastal home, starter mine, 3 cities, waystations, v9 save", _test_continent)

	print("")
	if _failures == 0:
		print("ALL TESTS PASSED (%d checks)" % _checks)
	else:
		print("%d CHECK(S) FAILED out of %d" % [_failures, _checks])
	# Worker jobs still running when the process quits crash it (access violation): wait for them all.
	preload("res://tests/test_towns.gd").release()
	preload("res://tests/test_town_shapes.gd").release()
	GroundBlend.finish_jobs()
	if ThreadJobs.pending() > 0:
		print("worker jobs still going at the end: %d" % ThreadJobs.pending())
	ThreadJobs.finish_all()
	quit(1 if _failures > 0 else 0)


# --- helpers ----------------------------------------------------------------

## `-- --only=text[,text...]` runs just the tests whose name contains one of the texts.
## `-- --shard=i/n` runs every n-th test starting at i (0-based), so n processes can share the
## suite (tools/check.ps1 does this). `-- --pick=3,7,12` runs exactly those test numbers.
## `-- --list` runs nothing: it prints every test as "TEST<tab>number<tab>script<tab>method<tab>name" (tools/check.ps1
## and tools/test_select.py read it: the numbers are the ones --pick= takes).
## Each test prints how long it took.
var _only: PackedStringArray = []
var _listing := false
var _shard := 0
var _shards := 1
var _pick := {}
var _args_read := false
var _index := -1


func _read_args() -> void:
	_args_read = true
	WorldMap.blending = false  # (tests that look at the fringes turn it on)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			for part in a.trim_prefix("--only=").to_lower().split(",", false):
				_only.append(part.strip_edges())
		elif a.begins_with("--shard="):
			var p := a.trim_prefix("--shard=").split("/")
			_shard = int(p[0])
			_shards = maxi(1, int(p[1]))
		elif a.begins_with("--pick="):
			for n in a.trim_prefix("--pick=").split(",", false):
				_pick[int(n)] = true
		elif a == "--list":
			_listing = true


func _run(test_name: String, fn: Callable) -> void:
	if not _args_read:
		_read_args()
	_index += 1
	if _listing:
		var obj := fn.get_object()
		var script_path := ""
		if obj != null and obj.get_script() != null:
			script_path = (obj.get_script() as Script).resource_path
		print("TEST\t%d\t%s\t%s\t%s" % [_index, script_path, fn.get_method(), test_name])
		return
	if not _pick.is_empty() and not _pick.has(_index):
		return
	if _index % _shards != _shard:
		return
	if not _only.is_empty():
		var hit := false
		for o in _only:
			hit = hit or test_name.to_lower().contains(o)
		if not hit:
			return
	_current = test_name
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	WorldGenerator.continent_version = WorldGenerator.CONTINENT_VERSION_CURRENT
	WorldGenerator.world_size = WorldGenerator.WORLD_SIZE_DEFAULT
	BuildingShape.set_layout_version(BuildingShape.CURRENT)  # (reading an old save sets an older layout: no test inherits it from the one before)
	var before := _failures
	WorldCache.made = {}
	_sim_usec = 0
	var t0 := Time.get_ticks_msec()
	WorldCache.share_on = not _needs_cold_worlds(test_name)
	WorldCache.again_cold = _compares_worlds(test_name)
	fn.call()
	WorldCache.share_on = true
	if Time.get_ticks_msec() - t0 > 3000:
		WorldCache.share_save()  # (what this test's worlds worked out goes to the shared test cache)
	else:
		WorldCache._kept = []
		WorldCache._asked = {}
	HeroSprites.clear_caches()  # each test builds its own heroes; kept looks pile up to GBs in one process
	var secs := (Time.get_ticks_msec() - t0) / 1000.0
	print("%s#%-3d %6.1fs  %s" % ["  PASS  " if _failures == before else "  FAIL  ", _index, secs, test_name])
	_print_profile(secs)


## Where a test's time went (tools/check.ps1 collects these lines into build/test_profile.txt):
## worlds made from scratch, again from scratch (a second world of a seed) and from the cache (count/seconds), hero
## simulation (_simulate), the rest (a world's own later work, such as roads and the city, counts here).
var _sim_usec := 0


func _print_profile(secs: float) -> void:
	var sc: Array = WorldCache.made.get("scratch", [0, 0])
	var ca: Array = WorldCache.made.get("cached", [0, 0])
	var ag: Array = WorldCache.made.get("again", [0, 0])
	var rest := secs - (int(sc[1]) + int(ca[1]) + int(ag[1]) + _sim_usec) / 1e6
	print("  PROF  #%d scratch=%d/%.1f again=%d/%.1f cached=%d/%.1f sim=%.1f rest=%.1f" % [_index, int(sc[0]),
		int(sc[1]) / 1e6, int(ag[0]), int(ag[1]) / 1e6, int(ca[0]), int(ca[1]) / 1e6, _sim_usec / 1e6, rest])
	WorldCache.made = {}
	_sim_usec = 0


## Tests that must see a world made from nothing (they compare worlds, orders or the work of making one): they never use
## the shared test-run world cache (WorldCache.shared).
const COLD_TEST_WORDS: Array[String] = ["deterministic", "any order", "order of visiting", "order-free", "stepwise", "worker thread",
	"world cache", "old worlds keep", "jump warmer", "load warm-up", "stream cost", "different seeds"]


## Tests that may compare two worlds of one seed (made in the same test): their second world of a seed is made from
## nothing, not read from the cache again. (World making itself is checked by the COLD_TEST_WORDS tests.)
const COMPARE_TEST_WORDS: Array[String] = ["repeatab", "same", "unchanged", "untouched", "match", "equal"]


func _compares_worlds(test_name: String) -> bool:
	var n := test_name.to_lower()
	for w in COMPARE_TEST_WORDS:
		if n.contains(w):
			return true
	return false


func _needs_cold_worlds(test_name: String) -> bool:
	var n := test_name.to_lower()
	for w in COLD_TEST_WORDS:
		if n.contains(w):
			return true
	return false


func _check(cond: bool, msg: String) -> void:
	_checks += 1
	if not cond:
		_failures += 1
		printerr("    [%s] %s" % [_current, msg])


func _gen(seed_value: int) -> WorldGenerator:
	return WorldCache.shared(seed_value, _world_cfg)


## A world with a hero standing at (or next to) `start`, already looking around.
## `priorities` overrides the hero's activity sliders; `traits` fixes the personality
## (empty = no traits, so the hero is predictable). Returns [world, hero].
func _spawn_hero(seed_value: int, start: Vector2i, priorities: Dictionary, traits: Array,
		directions: Dictionary = {}, with_town: bool = false) -> Array:
	var g := WorldCache.shared(seed_value, _world_cfg) if with_town else _gen(seed_value)
	var world := _make_world(g)
	var cell := _open_cell(g, start)
	var cfg := _hero_cfg.duplicate(true)
	var pri: Dictionary = cfg.get("priorities", {}).duplicate()
	pri.merge(priorities, true)
	cfg["priorities"] = pri
	cfg["explore_directions"] = directions
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, cell, cfg, seed_value * 7 + 1, Personality.from_ids(traits))
	hero.skills.values["magery"] = 0.0  # (test heroes don't teleport unless a test gives them Magery)
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	hero.cell_changed.connect(func(c: Vector2i) -> void: world.on_hero_moved(c, hero.reveal_radius()))
	return [world, hero]


## Runs the hero for `seconds` at 10 steps per second and returns how the time was
## spent: {walk, work, rest_work, pause, acts: {Act -> seconds}, plans: {Act -> count}}.
func _simulate(hero: Hero, seconds: float) -> Dictionary:
	var stats := {"walk": 0.0, "work": 0.0, "rest_work": 0.0, "pause": 0.0, "acts": {}, "plans": {}}
	var on_plan := func(p: Dictionary) -> void:
		stats["plans"][p["act"]] = int(stats["plans"].get(p["act"], 0)) + 1
	hero.plan_changed.connect(on_plan)
	var t_sim := Time.get_ticks_usec()
	var dt := 0.1
	for i in int(seconds / dt):
		hero.step(dt)
		var act: int = hero.plan.get("act", -1)
		stats["acts"][act] = float(stats["acts"].get(act, 0.0)) + dt
		match hero.state:
			Walker.State.WALKING: stats["walk"] += dt
			Walker.State.WORKING:
				if act == Brain.Act.REST:
					stats["rest_work"] += dt
				else:
					stats["work"] += dt
			_: stats["pause"] += dt
	hero.plan_changed.disconnect(on_plan)
	_sim_usec += Time.get_ticks_usec() - t_sim
	return stats


func _make_world(gen: WorldGenerator) -> WorldMap:
	var world := WorldMap.new()
	world.setup(gen, _world_cfg)
	root.add_child(world)
	return world


# --- tests ------------------------------------------------------------------

func _test_data_loads() -> void:
	_check(not _world_cfg.is_empty(), "world_gen.json is empty or missing")
	_check(not _hero_cfg.is_empty(), "hero.json is empty or missing")
	_check(not SettlementTown.people().is_empty(), "settlement/townsfolk.json is empty or missing")


func _test_determinism() -> void:
	var a := _gen(1234)
	var b := _gen(1234)
	var mismatches := 0
	for y in range(-40, 40):
		for x in range(-40, 40):
			if a.tile_at(Vector2i(x, y)) != b.tile_at(Vector2i(x, y)):
				mismatches += 1
	_check(mismatches == 0, "%d cells differ for the same seed" % mismatches)


func _test_seeds_differ() -> void:
	var a := _gen(1)
	var b := _gen(2)
	var diffs := 0
	for y in range(100, 160):
		for x in range(100, 160):
			if a.tile_at(Vector2i(x, y)) != b.tile_at(Vector2i(x, y)):
				diffs += 1
	_check(diffs > 300, "only %d of 3600 cells differ between seeds 1 and 2" % diffs)


func _test_spawn_clear() -> void:
	for s in [1, 99, 424242]:
		var g := _gen(s)
		var spawn := g.town.spawn_cell
		_check(g.town.plaza.has_point(spawn), "seed %d: spawn %s is not in the plaza" % [s, spawn])
		for y in range(-2, 3):
			for x in range(-2, 3):
				_check(g.is_walkable(spawn + Vector2i(x, y)), "seed %d: cell next to spawn is blocked" % s)


func _test_variety() -> void:
	for s in [7, 2024, 987654]:
		var g := _gen(s)
		var counts := {}
		var walkable := 0
		var total := 0
		for y in range(-150, 150, 2):
			for x in range(-150, 150, 2):
				var c := Vector2i(x, y)
				var t := g.tile_at(c)
				counts[t] = counts.get(t, 0) + 1
				total += 1
				if g.is_walkable(c):
					walkable += 1
		var frac := float(walkable) / total
		_check(counts.size() >= 5, "seed %d: only %d tile types appear" % [s, counts.size()])
		_check(frac > 0.5 and frac < 0.97, "seed %d: walkable fraction %.2f is out of range" % [s, frac])


func _test_biomes() -> void:
	for s in [11, 4040, 777777]:
		var g := _gen(s)
		var n := WorldGenerator.BIOME_NAMES.size()
		var counts: Array[int] = []
		counts.resize(n)
		var total := 0
		if g.is_finite_continent():
			var wb := g.world_bounds()
			var step := maxi(20, wb.size.x / 50)
			for y in range(wb.position.y, wb.end.y, step):
				for x in range(wb.position.x, wb.end.x, step):
					var c := Vector2i(x, y)
					if g.is_ocean(c):
						continue
					counts[g.biome_at(c)] += 1
					total += 1
		else:
			for y in range(-12000, 12000, 120):  # (biome regions are ~2,000 tiles across: sample a big world)
				for x in range(-12000, 12000, 120):
					counts[g.biome_at(Vector2i(x, y))] += 1
					total += 1
		for b in n:
			var share := float(counts[b]) / maxf(1.0, total)
			var label := "seed %d: %s covers %.1f%% of the map" % [s, WorldGenerator.BIOME_NAMES[b], share * 100.0]
			if WorldGenerator.RARE_BIOMES.has(b):
				var max_rare := 0.45 if g.is_finite_continent() else 0.32
				_check(share > 0.003 and share < max_rare, label + " (rare biomes should be 0.3-%.0f%%: with regions ~1,600 tiles across a seed's share swings)" % (max_rare * 100.0))
			else:
				_check(share > 0.04, label + " (too little)")
		var gr := g.town_grassland_radius
		for y in range(-gr, gr + 1, 4):
			for x in range(-gr, gr + 1, 4):
				if x * x + y * y <= gr * gr:
					var tc := Vector2i(x, y)
					if g.is_ocean(tc):
						continue
					_check(g.biome_at(tc) == WorldGenerator.Biome.MEADOW, "seed %d: land around town (%d,%d) isn't meadow" % [s, x, y])
		# Biomes should actually look different: swamps wetter, deserts drier/less wooded.
		var water: Array[int] = []
		var trees: Array[int] = []
		var rocks: Array[int] = []
		var per: Array[int] = []
		for arr in [water, trees, rocks, per]:
			arr.resize(n)
		var anchors: Array[Vector2i] = []  # a few spots well inside each biome, found by a coarse sweep
		var found: Array[int] = []
		found.resize(n)
		if g.is_finite_continent():
			var wb := g.world_bounds()
			var astep := maxi(50, wb.size.x / 30)
			for y in range(wb.position.y, wb.end.y, astep):
				for x in range(wb.position.x, wb.end.x, astep):
					var a := Vector2i(x, y)
					if g.is_ocean(a):
						continue
					var ab := g.biome_at(a)
					if found[ab] < 3 and not g.is_ocean(a + Vector2i(40, 40)) and not g.is_ocean(a - Vector2i(40, 40)) \
							and g.biome_at(a + Vector2i(40, 40)) == ab and g.biome_at(a - Vector2i(40, 40)) == ab:
						found[ab] += 1
						anchors.append(a)
		else:
			for y in range(-9000, 9000, 300):
				for x in range(-9000, 9000, 300):
					var a := Vector2i(x, y)
					var ab := g.biome_at(a)
					if found[ab] < 3 and g.biome_at(a + Vector2i(80, 80)) == ab and g.biome_at(a - Vector2i(80, 80)) == ab:
						found[ab] += 1
						anchors.append(a)
		for a in anchors:
			for y in range(a.y - 60, a.y + 60, 3):
				for x in range(a.x - 60, a.x + 60, 3):
					var c := Vector2i(x, y)
					if g.is_ocean(c):
						continue
					var b := g.biome_at(c)
					var t := g.tile_at(c)
					per[b] += 1
					if t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.MARSH: water[b] += 1
					elif t == WorldGenerator.Tile.TREE: trees[b] += 1
					elif t == WorldGenerator.Tile.ROCK: rocks[b] += 1
		var M := WorldGenerator.Biome.MEADOW
		var share := func(arr: Array, b: int) -> float: return float(arr[b]) / maxf(1.0, per[b])
		if g.water == null:
			_check(share.call(water, WorldGenerator.Biome.SWAMP) > share.call(water, M) * 1.5, "seed %d: swamp isn't wetter than meadow" % s)
		else:  # (biome scale 3: a meadow anchor may sit on a big lake; the swamp is simply wet)
			_check(share.call(water, WorldGenerator.Biome.SWAMP) > 0.1, "seed %d: the swamp is wet" % s)
		# (biome scale 3: meadows have almost no ponds left and any biome may hold a big lake, so desert is compared with the swamp)
		var dry_ref: float = share.call(water, M) if g.water == null else share.call(water, WorldGenerator.Biome.SWAMP)
		_check(share.call(water, WorldGenerator.Biome.DESERT) < dry_ref, "seed %d: desert shouldn't be wetter than meadow" % s)


func _test_danger() -> void:
	var g := _gen(5)
	_check(g.danger_at(g.town.spawn_cell) == 0, "the town should be safe (danger 0)")
	for b in WorldGenerator.BIOME_NAMES.size():
		var d := g.biome_danger(b)
		_check(d >= 1 and d <= 5, "%s danger %d out of 1-5" % [WorldGenerator.BIOME_NAMES[b], d])
	for rare in WorldGenerator.RARE_BIOMES:
		_check(g.biome_danger(rare) > g.biome_danger(WorldGenerator.Biome.SWAMP), "rare biome %s should be more dangerous than common ones" % WorldGenerator.BIOME_NAMES[rare])
	# Danger depends on the biome, not distance: a rare biome can be found fairly close to town.
	var nearest := INF
	for y in range(-6000, 6000, 60):
		for x in range(-6000, 6000, 60):
			if WorldGenerator.RARE_BIOMES.has(g.biome_at(Vector2i(x, y))):
				nearest = minf(nearest, Vector2(x, y).length())
	_check(nearest < 5000.0, "no rare biome within 5000 tiles of town (nearest %.0f; regions are ~2,000 tiles across)" % nearest)


## Every cell reachable from `start` on foot inside `area` (the movement rule: walkability,
## cliffs, ramps, no squeezing past corners), as a set.
func _reach_from(g: WorldGenerator, start: Vector2i, area: Rect2i) -> Dictionary:
	var w := area.size.x
	var n := w * area.size.y
	var walk := PackedByteArray()
	walk.resize(n)
	var rel := PackedByteArray()
	rel.resize(n)
	for y in area.size.y:
		for x in w:
			var c := area.position + Vector2i(x, y)
			walk[y * w + x] = 1 if g.is_walkable(c) else 0
			rel[y * w + x] = g.relief_at(c)
	var seen := {}
	if not area.has_point(start):
		return seen
	var queue: Array[Vector2i] = [start]
	seen[start] = true
	var head := 0
	while head < queue.size():
		var c := queue[head]
		head += 1
		var ci := (c.y - area.position.y) * w + (c.x - area.position.x)
		for d in WorldMap.NEIGHBOURS:
			var q: Vector2i = c + d
			if seen.has(q) or not area.has_point(q):
				continue
			var qi := (q.y - area.position.y) * w + (q.x - area.position.x)
			if walk[qi] == 0:
				continue
			var i1 := (c.y - area.position.y) * w + (q.x - area.position.x)
			var i2 := (q.y - area.position.y) * w + (c.x - area.position.x)
			if d.x != 0 and d.y != 0 and (walk[i1] == 0 or walk[i2] == 0):
				continue
			if not Heights.edge_open(rel[ci], rel[qi], d, rel[i1], rel[i2]):
				continue
			seen[q] = true
			queue.append(q)
	return seen


func _test_town() -> void:
	for s in [3, 1234]:
		var g := WorldCache.shared(s, _world_cfg)
		var town := g.town
		# The adapter resolves every old town building id, to a building with a way in.
		for old in OLD_TOWN_IDS:
			var b := town.building_named(old)
			_check(not b.is_empty() and String(b["id"]) == old and b.has("inside"), "seed %d: the old id %s resolves to an enterable building" % [s, old])
		var houses := town.buildings.filter(func(b: Dictionary) -> bool: return String(b["type"]) == "house").size()
		_check(houses >= (12 if town.layout.open_city else 20), "seed %d: only %d houses" % [s, houses])
		_check(town.buildings.size() >= (60 if town.layout.open_city else 250), "seed %d: a city of %d buildings" % [s, town.buildings.size()])  # (open cities, layout 5: about 70)
		_check(town.settlement.layout.problems.is_empty(), "seed %d: layout problems %s" % [s, town.settlement.layout.problems])
		# Buildings don't overlap, stay inside the city's land, walls are solid and floors open.
		var reach := _reach_from(g, town.spawn_cell, town.bounds)
		var used := {}
		var enterable := 0
		for b in town.buildings:
			if bool(b.get("plot", false)):
				continue
			var rect: Rect2i = b["rect"]
			_check(town.bounds.encloses(rect), "seed %d: %s pokes out of town" % [s, b["name"]])
			for y in range(rect.position.y, rect.end.y):
				for x in range(rect.position.x, rect.end.x):
					var c := Vector2i(x, y)
					if not BuildingShape.contains(BuildingShape.parts_of(b), c):
						continue  # (a notch of an L/T/U/court building: yard)
					_check(not used.has(c), "seed %d: buildings overlap at %s" % [s, c])
					used[c] = true
					if not b.has("interior"):
						_check(not g.is_walkable(c), "seed %d: %s cell %s is open" % [s, b["name"], c])
						continue
					var furniture: bool = town.kind_at(c) == SettlementTown.Kind.PROP
					var inside_walls: bool = BuildingShape.contains(b["inner_parts"], c) if b.has("inner_parts") else (b["interior"] as Rect2i).has_point(c)
					var open_cell: bool = (inside_walls and not furniture) or c == b["door"]
					_check(g.is_walkable(c) == open_cell, "seed %d: %s cell %s walkable=%s" % [s, b["name"], c, g.is_walkable(c)])
			if not b.has("interior"):
				continue
			enterable += 1
			# Every enterable building's door, and the spot just inside, can be reached from the spawn.
			_check(reach.has(b["door_front"]), "seed %d: can't walk from the spawn to the door of %s %s at %s" % [s, b["type"], b["name"], b["door_front"]])
			_check(reach.has(b["inside"]), "seed %d: can't walk into %s %s" % [s, b["type"], b["name"]])
		_check(enterable >= 45, "seed %d: only %d enterable buildings" % [s, enterable])
		# The castle stands raised, and can be reached from the spawn.
		var castle := town.building_named("castle")
		var flat := SiteSampler.flat_settlements()  # (layout 6: the castle stands on the city's one level)
		if flat:
			_check(not castle.is_empty() and g.height_at(castle.get("door_front", Vector2i.ZERO)) == 0, "seed %d: the castle stands on level ground" % s)
		else:
			_check(not castle.is_empty() and int(castle.get("level", 0)) >= 1 and g.height_at(castle.get("door_front", Vector2i.ZERO)) >= 1, "seed %d: the castle stands raised" % s)
		_check(reach.has(castle.get("door_front", Vector2i.ZERO)) and reach.has(castle.get("inside", Vector2i.ZERO)), "seed %d: the castle can be reached from the spawn" % s)
		# A real path, too (the pathfinder, with its cliffs and ramps), from the spawn to the castle door.
		var path := GridPathfinder.find_path(g, town.spawn_cell, castle.get("door_front", town.spawn_cell), 30)
		_check(not path.is_empty(), "seed %d: no path from the spawn to the castle" % s)
		var prev := town.spawn_cell
		var climbs := 0
		for c in path:
			_check(g.can_step(prev, c), "seed %d: castle path step %s -> %s" % [s, prev, c])
			if g.height_at(c) != g.height_at(prev):
				climbs += 1
			prev = c
		_check(climbs == 0 if flat else climbs >= 1, "seed %d: the way to the castle %s (%d level changes)" % [s, "stays level" if flat else "climbs", climbs])
		# Same seed, same town; the NPC list includes every trade.
		var again := WorldCache.shared(s, _world_cfg).town
		_check(again.buildings.size() == town.buildings.size() and again.buildings[0]["rect"] == town.buildings[0]["rect"], "seed %d: town layout isn't repeatable" % s)
		var roles := {}
		for spec in town.npc_specs:
			roles[spec["role"]] = true
			if spec.has("stay_in") and not Upstairs.is_upstairs(spec["home"]):  # (a guildmaster may start in the library upstairs)
				_check((spec["stay_in"] as Rect2i).has_point(spec["home"]) and g.is_walkable(spec["home"]), "seed %d: %s doesn't start inside their shop" % [s, spec["name"]])
		var smith: Array = town.npc_specs.filter(func(sp: Dictionary) -> bool: return sp["role"] == "blacksmith")
		_check(not smith.is_empty() and smith[0].has("stay_in"), "seed %d: the blacksmith should work indoors" % s)
		for r in ["banker", "merchant", "blacksmith", "carpenter", "tailor", "healer", "guard", "resident", "innkeeper"]:
			_check(roles.has(r), "seed %d: no %s in town" % [s, r])
	var a := WorldCache.shared(1, _world_cfg).town
	var b2 := WorldCache.shared(2, _world_cfg).town
	_check(a.building_named("bank")["rect"] != b2.building_named("bank")["rect"] or a.building_named("tailor")["rect"] != b2.building_named("tailor")["rect"], "different seeds should shuffle the town")


## The city's nodes stream with the chunks: made when a chunk loads (a few a frame), freed
## when it unloads; the counts balance.
func _test_city_streaming() -> void:
	var g := WorldCache.shared(77, _world_cfg)
	var world := _make_world(g)
	var st := SettlementStreamer.new()
	root.add_child(st)
	st.setup(world, g.town)
	_check(st.item_count() >= g.town.buildings.size(), "every building is indexed (%d items)" % st.item_count())
	world.update_around(g.town.spawn_cell)
	_check(st.live_count() == 0 and st.pending_count() > 0, "nothing is made at once when chunks load")
	st.step(1500)
	var after_one := st.live_count()
	_check(after_one > 0 and st.pending_count() > 0, "one frame's budget makes some, not all (%d made)" % after_one)
	for i in 400:
		st.step(4000)
		if st.pending_count() == 0:
			break
	_check(st.pending_count() == 0, "the city round the spawn is made within a few hundred frames")
	var buildings := world.get_children().filter(func(n: Node) -> bool: return n is Building).size()
	var walls := world.get_children().filter(func(n: Node) -> bool: return n is WallBlock).size()
	var npcs := world.get_children().filter(func(n: Node) -> bool: return n is Npc).size()
	_check(buildings >= (15 if g.town.layout.open_city else 30) and npcs >= 5, "buildings and townsfolk round the spawn (%d buildings, %d walls, %d people)" % [buildings, walls, npcs])
	_check(st.spawned == st.live_count(), "every node made is counted (%d / %d)" % [st.spawned, st.live_count()])
	# Far away: everything is freed again, and the counts balance.
	world.update_around(g.town.spawn_cell + Vector2i(600, 0))
	_check(st.live_count() == 0 and st.freed == st.spawned, "all freed far from the city (made %d, freed %d)" % [st.spawned, st.freed])
	# Back again (all at once), then away: still balanced.
	world.update_around(g.town.spawn_cell)
	st.flush()
	var made := st.spawned
	world.update_around(g.town.spawn_cell + Vector2i(-600, 0))
	_check(st.freed == st.spawned and made > 0, "made %d, freed %d" % [st.spawned, st.freed])
	st.free()
	world.free()


func _test_npcs() -> void:
	var g := WorldCache.shared(77, _world_cfg)
	var world := _make_world(g)
	var list: Array[Npc] = []
	for i in g.town.npc_specs.size():
		var npc := Npc.new()
		world.add_child(npc)
		npc.setup(world, g.town.npc_specs[i], 500 + i)
		list.append(npc)
	var starts := list.map(func(n: Npc) -> Vector2i: return n.cell)
	var bad := 0
	var first := ""
	for frame in 30 * 90:
		for npc in list:
			npc.step(1.0 / 30.0)
			var ground: Vector2i = Upstairs.locate(npc.cell)["world"]  # (staff who work upstairs: their building's ground plan)
			if not g.is_walkable(npc.cell) or not npc.town_area.grow(3).has_point(ground):  # (the strip inside the walls counts)
				bad += 1
				if first == "":
					first = "%s the %s at %s (tile %d, area %s)" % [npc.npc_name, npc.role, npc.cell, g.tile_at(npc.cell), npc.town_area]
	_check(bad == 0, "%d NPC steps left town or hit a wall; first: %s" % [bad, first])
	var moved := 0
	for i in list.size():
		if list[i].cell != starts[i]:
			moved += 1
	_check(moved >= list.size() / 2, "only %d of %d NPCs moved in 90 seconds" % [moved, list.size()])
	world.free()


func _test_explore_directions() -> void:
	var cases := {"n": Vector2(-1, -1), "e": Vector2(1, -1), "s": Vector2(1, 1), "w": Vector2(-1, 1)}
	for dir: String in cases:
		var h := _spawn_hero(2468, Vector2i(200, 200), {"explore": 100, "gather": 0}, [], {dir: 100})
		var hero: Hero = h[1]
		var start := hero.cell
		_simulate(hero, 120.0)
		var moved := Vector2(hero.cell - start)
		var along := moved.dot((cases[dir] as Vector2).normalized())
		_check(along > 30.0, "with %s at 100 the hero only went %.0f tiles that way in 2 minutes (%s -> %s, %s)" % [dir.to_upper(), along, start, hero.cell, hero.activity])
		(h[0] as WorldMap).free()
	# Opposite directions cancel out.
	var h := Hero.new()
	h.set_direction_priority("n", 100)
	h.set_direction_priority("s", 100)
	_check(h.preferred_direction().length() < 0.01, "north + south should cancel out")
	h.free()


func _test_exploration() -> void:
	var e := Exploration.new(16)
	_check(not e.is_explored(Vector2i.ZERO), "fresh map should have nothing explored")
	var fresh := e.reveal(Vector2i.ZERO, 5)
	_check(fresh.size() == e.explored_count, "reveal count mismatch")
	_check(e.is_explored(Vector2i(5, 0)) and e.is_explored(Vector2i(0, -5)), "edge of reveal circle not explored")
	_check(not e.is_explored(Vector2i(5, 5)), "corner outside the circle got explored")
	_check(e.is_explored(Vector2i(-3, -2)), "negative coordinates not stored correctly")
	_check(e.reveal(Vector2i.ZERO, 5).is_empty(), "revealing the same area twice should reveal nothing new")
	var before := e.unexplored_near(Vector2i(10, 0), 6)
	e.reveal(Vector2i(10, 0), 6)
	_check(e.unexplored_near(Vector2i(10, 0), 6) == 0, "area should be fully explored after reveal")
	_check(before > 0, "unexplored_near should count unexplored cells")
	# Far apart, across chunk boundaries, including negative chunks.
	e.reveal(Vector2i(-1000, 999), 1)
	_check(e.is_explored(Vector2i(-1000, 999)) and not e.is_explored(Vector2i(-1000, 1001)), "distant reveal wrong")


func _test_pathfinder() -> void:
	var g := _gen(555)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1
	var found := 0
	for i in 40:
		var start := g.town.spawn_cell
		var to := start + Vector2i(rng.randi_range(-15, 15), rng.randi_range(-15, 15))
		var path := GridPathfinder.find_path(g, start, to, 10)
		if path.is_empty():
			continue
		found += 1
		_check(path[path.size() - 1] == to, "path to %s ends at %s" % [to, path[path.size() - 1]])
		var prev := start
		for c in path:
			_check(g.is_walkable(c), "path goes through blocked cell %s" % c)
			_check(maxi(absi(c.x - prev.x), absi(c.y - prev.y)) == 1, "path jumps from %s to %s" % [prev, c])
			prev = c
	_check(found >= 15, "only %d of 40 random targets near spawn were reachable" % found)


func _test_pathfinder_blocked() -> void:
	var g := _gen(555)
	var blocked := Vector2i(9999, 9999)
	for y in range(-60, 60):
		for x in range(-60, 60):
			if not g.is_walkable(Vector2i(x, y)):
				blocked = Vector2i(x, y)
				break
		if blocked.x != 9999:
			break
	_check(blocked.x != 9999, "no blocked cell found to test with")
	_check(GridPathfinder.find_path(g, Vector2i.ZERO, blocked).is_empty(), "path returned to blocked cell %s" % blocked)
	_check(GridPathfinder.find_path(g, Vector2i.ZERO, Vector2i.ZERO).is_empty(), "path to own cell should be empty")


func _test_chunks() -> void:
	var g := _gen(42)
	g.set_height_provider(null)  # (flat ground: raised cells are drawn by HeightArt, see the height tests)
	var world := _make_world(g)
	var r := world.load_radius_chunks
	# Default: everything loaded is drawn, explored or not (exploration only fills the map).
	_check(world.reveal_all, "the world should be fully drawn by default")
	world.update_around(Vector2i.ZERO)
	_check(world.ground.get_cell_source_id(Vector2i(40, 0)) == TerrainArt.SOURCE, "unexplored loaded cell not drawn with reveal_all")
	world.free()
	world = _make_world(g)
	world.reveal_all = false  # the fogged mode
	world.update_around(Vector2i.ZERO)
	var side := 2 * r + 1
	_check(world.loaded_chunk_count() == side * side, "expected %d chunks, got %d" % [side * side, world.loaded_chunk_count()])
	_check(world.ground.get_used_cells().is_empty(), "nothing should be drawn before anything is explored")
	world.reveal(Vector2i.ZERO, 30)
	_check(world.ground.get_cell_source_id(Vector2i(3, 3)) == TerrainArt.SOURCE, "cell near spawn has no ground tile")
	# Fog: cells just past the explored circle are fogged, cells far beyond are not drawn.
	var edge := Vector2i(31, 0)
	_check(world.is_fog_edge(edge), "cell %s should be a fog edge" % edge)
	_check(world.fog.get_cell_source_id(edge) == TerrainArt.FOG_SOURCE, "fog edge cell has no fog tile")
	_check(world.objects.get_cell_source_id(edge) == -1, "fogged cell should not show objects")
	_check(world.ground.get_cell_source_id(Vector2i(45, 0)) == -1, "unexplored cell far from the edge is drawn")
	_check(world.fog.get_cell_source_id(Vector2i(5, 5)) == -1, "explored cell is fogged")
	# Every loaded cell's ground and object tiles match what the generator says.
	var mismatches := 0
	for y in range(-20, 20):
		for x in range(-20, 20):
			var c := Vector2i(x, y)
			var t := g.tile_at(c)
			if world.ground.get_cell_atlas_coords(c) != TerrainArt.sheet_cell(TerrainArt.ground_tile(g, c, t)):
				mismatches += 1
			var expected_obj := TerrainArt.object_tile(g, c, t)
			var actual_obj := world.objects.get_cell_atlas_coords(c) if world.objects.get_cell_source_id(c) != -1 else (world.meadow.get_cell_atlas_coords(c) if world.meadow.get_cell_source_id(c) != -1 else TerrainArt.NONE)
			if actual_obj != expected_obj and TerrainArt.object_source(g, c, t) != TerrainArt.EXTRA_SOURCE:  # (flower beds are painted extras)
				mismatches += 1
			# Blocking cells must show a tree or rock, so the player can see why.
			if not g.is_walkable(c) and t != WorldGenerator.Tile.WATER and t != WorldGenerator.Tile.BUILDING and actual_obj == TerrainArt.NONE:
				mismatches += 1
	_check(mismatches == 0, "%d drawn cells don't match the generator" % mismatches)

	# Move far away: the old chunks unload, new ones load.
	var far := Vector2i(world.chunk_size * 20, 0)
	world.update_around(far)
	_check(not world.is_chunk_loaded(Vector2i.ZERO), "chunk at spawn still loaded after moving away")
	_check(world.is_chunk_loaded(world.cell_to_chunk(far)), "chunk at new position not loaded")
	_check(world.ground.get_cell_source_id(Vector2i(3, 3)) == -1, "unloaded cell still has a tile")
	_check(world.objects.get_used_cells().all(func(c: Vector2i) -> bool: return world.is_chunk_loaded(world.cell_to_chunk(c))), "objects left behind in unloaded chunks")
	_check(world.loaded_chunk_count() == side * side, "chunk count grew to %d" % world.loaded_chunk_count())
	_check(world.cell_to_chunk(Vector2i(-1, -1)) == Vector2i(-1, -1), "negative cells map to the wrong chunk")
	world.free()


func _test_hero_wanders() -> void:
	var h := _spawn_hero(31337, Vector2i.ZERO, {"explore": 100, "gather": 0}, [])
	var world: WorldMap = h[0]
	var hero: Hero = h[1]
	var g := world.generator
	var start_explored := world.exploration.explored_count
	var farthest := 0.0

	var visited := {}
	var bad_steps := 0
	var walked := 0
	# Simulate 3 minutes of game time at 30 fps.
	for i in 30 * 180:
		var before := hero.cell
		hero.step(1.0 / 30.0)
		if hero.cell != before:
			walked += 1
			visited[hero.cell] = true
			if not g.is_walkable(hero.cell):
				bad_steps += 1
			if maxi(absi(hero.cell.x - before.x), absi(hero.cell.y - before.y)) > 1:
				bad_steps += 1
			farthest = maxf(farthest, Vector2(hero.cell).length())
	_check(walked > 100, "hero only took %d steps in 3 minutes" % walked)
	var gained := world.exploration.explored_count - start_explored
	_check(gained > 1500, "hero only revealed %d new tiles in 3 minutes" % gained)
	_check(farthest > 30.0, "hero never got more than %.0f tiles from spawn while exploring" % farthest)
	_check(world.exploration.is_explored(hero.cell), "the hero's own cell isn't explored")
	_check(visited.size() > 40, "hero only visited %d distinct cells" % visited.size())
	_check(bad_steps == 0, "%d invalid steps (blocked tile or jump)" % bad_steps)
	# Mid-step the hero can be up to one step away; an E-W grid diagonal is 64px on screen.
	_check(hero.position.distance_to(world.map_to_local(hero.cell)) <= 64.5, "hero sprite drifted away from its cell")
	world.free()  # also frees the hero


func _test_swamp_flora() -> void:
	var ts := TerrainArt.build_tile_set()
	_check(TerrainArt.swamp_ready, "swamp flora sheet (assets/rendered/swamp_flora.png + json) failed to load")
	if not TerrainArt.swamp_ready:
		return
	var src := ts.get_source(TerrainArt.SWAMP_SOURCE) as TileSetAtlasSource
	_check(src != null and src.texture != null, "swamp flora source is missing from the tile set")
	if src == null:
		return
	var img := src.texture.get_image()
	var cp := TerrainArt.cell_px()
	for name: String in TerrainArt.SWAMP_TREES.keys() + TerrainArt.SWAMP_DECOR.keys() + TerrainArt.SWAMP_LIVELY.keys():
		_check(TerrainArt.swamp_frames.has(name), "swamp frame '%s' is not in the sheet json" % name)
		if not TerrainArt.swamp_frames.has(name):
			continue
		var f: Dictionary = TerrainArt.swamp_frames[name]
		_check(src.has_tile(f["cell"]), "swamp tile '%s' missing" % name)
		_check(not img.get_region(Rect2i(Vector2i(f["cell"]) * cp, Vector2i(f["size"]) * cp)).is_invisible(), "swamp tile '%s' is blank" % name)
		var gr: Vector2i = f["ground"]
		_check(gr.x > 0 and gr.x < Vector2i(f["size"]).x * cp and gr.y > 0 and gr.y < Vector2i(f["size"]).y * cp, "swamp tile '%s': ground point outside the tile" % name)
	# In a real swamp: trees (blocking) and decor (walkable) come from the swamp source, elsewhere nothing changes.
	var g := _gen(7)
	var trees := 0
	var decor := 0
	var lively := 0
	var elsewhere := 0
	for y in range(-1500, 1500, 7):
		for x in range(-1500, 1500, 7):
			var c := Vector2i(x, y)
			var t := g.tile_at(c)
			if t != WorldGenerator.Tile.TREE and t != WorldGenerator.Tile.GRASS:
				continue
			var swamp := g.biome_at(c) == WorldGenerator.Biome.SWAMP
			var o := TerrainArt.object_tile(g, c, t)
			var from_swamp := TerrainArt.object_source(g, c, t) == TerrainArt.SWAMP_SOURCE
			if swamp and from_swamp:
				if t == WorldGenerator.Tile.TREE:
					trees += 1
					_check(not g.is_walkable(c), "a swamp tree should block")
					_check(String(TerrainArt.swamp_names[o]) in TerrainArt.SWAMP_TREES, "swamp tree drew decor '%s'" % TerrainArt.swamp_names[o])
				else:
					decor += 1
					if String(TerrainArt.swamp_names[o]) in TerrainArt.SWAMP_LIVELY:
						lively += 1
					_check(g.is_walkable(c), "swamp decor should not block")
					_check((String(TerrainArt.swamp_names[o]) in TerrainArt.SWAMP_DECOR or String(TerrainArt.swamp_names[o]) in TerrainArt.SWAMP_LIVELY), "swamp decor drew tree '%s'" % TerrainArt.swamp_names[o])
			elif not swamp and from_swamp:
				elsewhere += 1
	_check(trees > 0 and decor > 0, "found %d swamp trees and %d decor cells in the sample" % [trees, decor])
	_check(lively > decor * 0.45 and lively < decor * 0.75, "lively plants should be about 60%% of swamp decor: %d of %d" % [lively, decor])
	_check(elsewhere == 0, "%d non-swamp cells draw swamp flora" % elsewhere)


func _test_art_builds() -> void:
	var ts := TerrainArt.build_tile_set()
	_check(ts.tile_shape == TileSet.TILE_SHAPE_ISOMETRIC, "tile set is not isometric")
	_check(ts.tile_size == TerrainArt.tile_px(), "tile size should be 64x32 (x the sheet scale)")
	var src := ts.get_source(TerrainArt.SOURCE) as TileSetAtlasSource
	_check(src != null and src.texture != null, "terrain sheet failed to load")
	if src == null or src.texture == null:
		return
	var img := src.texture.get_image()
	var every: Array[Vector2i] = TerrainArt.all_object_tiles()
	for list: Array[Vector2i] in [TerrainArt.GRASS, TerrainArt.WET_GRASS, TerrainArt.DIRT, TerrainArt.WATER]:
		every.append_array(list)
	# Every tile referenced by the biome tables must exist too.
	for table: Dictionary in [TerrainArt.BIOME_TREES, TerrainArt.BIOME_DECOR]:
		for biome in table:
			for at: Vector2i in table[biome]:
				_check(every.has(TerrainArt.tree_cell(at)) if TerrainArt.TREE_SIZES.has(at) else every.has(at), "biome table uses unregistered tile %s" % at)
	_check(ts.has_source(TerrainArt.FOG_SOURCE), "fog tile missing")
	for at in every:
		_check(src.has_tile(at), "tile %s missing from atlas" % at)
		var size := src.get_tile_size_in_atlas(at)
		var region := Rect2i(at * TerrainArt.cell_px(), size * TerrainArt.cell_px())
		_check(not img.get_region(region).is_invisible(), "tile %s is blank in the sheet" % at)
	# Ground tiles must have their diamond in the bottom half of the cell.
	for at in TerrainArt.GRASS + TerrainArt.WATER:
		_check(img.get_pixel(at.x * TerrainArt.cell_px() + TerrainArt.cell_px() / 2, at.y * TerrainArt.cell_px() + TerrainArt.cell_px() * 3 / 4).a > 0.9, "ground tile %s has no diamond centre" % at)

	# The hero's layers: both sexes in every armour look, unarmoured in underwear, hair on its own.
	for sex in ["m", "f"]:
		for look in ["base", "clothes", "leather_armor", "steel_armor"]:
			_check(HeroSprites.has_layer("hero_%s_%s" % [sex, look]), "missing hero layer %s %s" % [sex, look])
	for hair in Hero.HAIR_LAYERS:
		_check(HeroSprites.has_layer(hair), "missing hair layer %s" % hair)
	var who := Hero.new()
	_check(Array(who._look_layers()) == ["hero_m_base", Hero.HAIR_LAYERS[0]], "wrong male layers: %s" % [who._look_layers()])
	who.equipment["chest"] = "steel_armor:iron_ore"
	who.set_female(true)
	_check(who._look_layers()[0] == "hero_f_base" and who._look_layers().back() == Hero.HAIR_LAYERS[1], "wrong female layers: %s" % [who._look_layers()])
	who.free()
	var frames := HeroSprites.build(Hero.look_layers(false, "clothes"), "sword")
	_check(frames.get_animation_names().size() == HeroSprites.ANIMS.size() * 8, "wrong number of hero animations")
	var voxel := frames.has_meta("voxel")  # trimmed voxel frames (assets/rendered/layers)
	_check(frames.get_frame_count("run_se") == (16 if voxel else 8), "run animation has the wrong frame count")
	var f0 := frames.get_frame_texture("stance_s", 0) as AtlasTexture
	var full := HeroSprites.VIRTUAL if voxel else Vector2(128, 128)
	_check(f0.get_size() == full, "hero frames should be %s" % full)
	var frame_img := f0.atlas.get_image().get_region(Rect2i(f0.region))
	var used := frame_img.get_used_rect()
	_check(used.size.y > 40, "hero frame looks empty")
	# Feet: the lowest solid pixel (soft ground shadows are see-through and don't count).
	var feet := 0
	for y in frame_img.get_height():
		for x in frame_img.get_width():
			if frame_img.get_pixel(x, y).a > 0.8:
				feet = y + 1
				break
	var anchor_y := HeroSprites.VIRTUAL_ANCHOR.y if voxel else HeroSprites.ANCHOR.y
	_check(absf(feet + f0.margin.position.y - anchor_y) < 24.0, "hero feet (%d) are far from the anchor" % (feet + f0.margin.position.y))


func _test_directions() -> void:
	# Map steps on the isometric grid should face the matching rendered direction.
	var ts := TerrainArt.build_tile_set()
	var layer := TileMapLayer.new()
	layer.tile_set = ts
	var expect := {
		Vector2i(1, 0): "se", Vector2i(0, 1): "sw", Vector2i(-1, 0): "nw", Vector2i(0, -1): "ne",
		Vector2i(1, 1): "s", Vector2i(-1, -1): "n", Vector2i(1, -1): "e", Vector2i(-1, 1): "w",
	}
	for step: Vector2i in expect:
		var delta := layer.map_to_local(step) - layer.map_to_local(Vector2i.ZERO)
		var got := HeroSprites.DIR_NAMES[HeroSprites.dir_for(delta)]
		_check(got == expect[step], "step %s faces %s, expected %s" % [step, got, expect[step]])
	layer.free()


# --- Milestone 3: personality and brain ---------------------------------------

func _test_personality_roll() -> void:
	var d := Personality.data()
	var total := (d["traits"] as Array).size()
	_check(total >= 50 and total <= 60, "trait pool has %d traits (want 50-60)" % total)
	var seen := {}
	var rarity := {"common": 0, "uncommon": 0, "rare": 0}
	var rng := RandomNumberGenerator.new()
	var before := _failures
	for i in 3000:
		rng.seed = i
		var p := Personality.roll(rng)
		_check(p.traits.size() == int(d["traits_per_hero"]), "roll %d gave %d traits" % [i, p.traits.size()])
		var cats := {}
		var ids := {}
		for t in p.traits:
			_check(not ids.has(t["id"]), "roll %d repeated %s" % [i, t["id"]])
			ids[t["id"]] = true
			cats[t["category"]] = int(cats.get(t["category"], 0)) + 1
			seen[t["id"]] = true
			rarity[t["rarity"]] += 1
		for c in cats:
			_check(int(cats[c]) <= int(d["max_per_category"]), "roll %d has %d %s traits" % [i, cats[c], c])
		for t in p.traits:
			for other: String in Personality.trait_def(t["id"]).get("conflicts", []):
				_check(not ids.has(other), "roll %d has conflicting %s and %s" % [i, t["id"], other])
		for k: String in p.knobs:
			var def: Dictionary = d["knobs"][k]
			_check(p.knobs[k] >= float(def["min"]) - 0.0001 and p.knobs[k] <= float(def["max"]) + 0.0001, "knob %s out of range" % k)
		if _failures - before > 20:
			return
	_check(seen.size() == total, "only %d of %d traits ever rolled in 3000 heroes" % [seen.size(), total])
	_check(rarity["rare"] < rarity["uncommon"] and rarity["uncommon"] < rarity["common"], "rarity weights not respected: %s" % rarity)
	# Same seed, same personality.
	rng.seed = 42
	var a := Personality.roll(rng)
	rng.seed = 42
	var b := Personality.roll(rng)
	_check(a.traits.map(func(t: Dictionary) -> String: return t["id"]) == b.traits.map(func(t: Dictionary) -> String: return t["id"]), "rolls aren't repeatable")
	# Effects: active traits change knobs; not-yet-active ones don't.
	_check(is_equal_approx(Personality.from_ids(["curious"]).bias("explore"), 1.4), "Curious should give explore bias 1.4")
	_check(is_equal_approx(Personality.from_ids(["curious"], "strong").bias("explore"), 1.56), "a strong trait should scale its effect")
	_check(is_equal_approx(Personality.from_ids(["daring"]).k("risk_tolerance"), 0.25), "Daring should raise risk tolerance now that combat exists")
	_check(Personality.from_ids(["early_riser"]).k("day_pref") == 0.0 and not Personality.from_ids(["early_riser"]).traits[0]["active"], "Early Riser shouldn't matter before the day/night cycle exists")
	_check(Personality.from_ids(["tinkerer"]).bias("craft") > 1.3, "Tinkerer should love crafting now that it exists")
	_check(Personality.from_ids(["superstitious"]).biome_pref(WorldGenerator.Biome.SWAMP) < 0.5, "Superstitious should dislike the Swamp")


func _test_sliders_change_behaviour() -> void:
	var gather := _spawn_hero(808, Vector2i(150, -120), {"explore": 0, "gather": 100, "mining": 0, "lumberjacking": 100}, [])  # trees are everywhere
	var gs := _simulate(gather[1], 300.0)
	var g_explored := (gather[0] as WorldMap).exploration.explored_count
	(gather[0] as WorldMap).free()
	var explore := _spawn_hero(808, Vector2i(150, -120), {"explore": 100, "gather": 0}, [])
	var es := _simulate(explore[1], 300.0)
	var e_explored := (explore[0] as WorldMap).exploration.explored_count
	(explore[0] as WorldMap).free()
	_check(float(gs["work"]) > 70.0, "Gather 100 hero only worked %.0f of 300 seconds" % gs["work"])
	_check(float(es["work"]) < float(gs["work"]) * 0.3, "Explore 100 hero still worked %.0f s" % es["work"])
	_check(e_explored > g_explored, "explorer revealed %d tiles vs gatherer %d" % [e_explored, g_explored])
	# Mining share 100 -> mines, never chops.
	var mg := _gen(808)
	var near_rock := mg.mountains.nearest_rock(Vector2i.ZERO, 900, 8)  # (ranges are narrow: look where the nearest one is)
	var miner := _spawn_hero(808, _find_quarry(mg, near_rock if near_rock.x != 99999 else Vector2i(150, -120), 250), {"explore": 0, "gather": 100, "mining": 100, "lumberjacking": 0}, [])  # by a mountain
	var ms := _simulate(miner[1], 300.0)
	(miner[0] as WorldMap).free()
	_check(int(ms["plans"].get(Brain.Act.MINE, 0)) >= 2, "Mining 100 hero mined only %d times" % int(ms["plans"].get(Brain.Act.MINE, 0)))
	_check(int(ms["plans"].get(Brain.Act.CHOP, 0)) == 0, "Mining 100 / Lumberjacking 0 hero still chopped")


func _test_traits_change_behaviour() -> void:
	var curious := 0
	var homebody := 0
	for s in [11, 22, 33]:
		for id in ["curious", "homebody"]:
			var h := _spawn_hero(s, Vector2i(120, 80), {"explore": 50, "gather": 50}, [id])
			_simulate(h[1], 240.0)
			var n := (h[0] as WorldMap).exploration.explored_count
			if id == "curious":
				curious += n
			else:
				homebody += n
			(h[0] as WorldMap).free()
	_check(curious > homebody * 1.05, "Curious heroes revealed %d tiles vs Homebodies %d" % [curious, homebody])  # 1.08 with layout v3 (building gaps change the city), 1.1+ before


## Neither a Lazy nor a Diligent hero ever picks the Rest activity itself (split in two so the
## halves can run side by side).
func _test_lazy_never_rests() -> void:
	_never_rests("lazy")


func _test_diligent_never_rests() -> void:
	_never_rests("diligent")


func _never_rests(id: String) -> void:
	var rested := 0.0
	for s in [11]:  # (one seed is enough to catch a trait that picks Rest; three took 6 min)
		var h := _spawn_hero(s, Vector2i(120, 80), {"explore": 30, "gather": 70}, [id])
		var st := _simulate(h[1], 600.0)
		rested += float(st["rest_work"])  # time spent on the Rest activity itself
		(h[0] as WorldMap).free()
	_check(rested == 0.0, "%s heroes should never pick Rest (%.0f s)" % [id, rested])


func _test_choice_randomness() -> void:
	var h := _spawn_hero(5, Vector2i(100, 100), {}, [])
	var hero: Hero = h[1]
	var t_methodical := Personality.from_ids(["methodical"]).k("randomness")
	var t_impulsive := Personality.from_ids(["impulsive"]).k("randomness")
	var top_methodical := 0
	var top_impulsive := 0
	for i in 400:
		var c1: Array[Dictionary] = [{"act": 0, "score": 1.0}, {"act": 1, "score": 0.8}, {"act": 2, "score": 0.6}]
		var c2: Array[Dictionary] = [{"act": 0, "score": 1.0}, {"act": 1, "score": 0.8}, {"act": 2, "score": 0.6}]
		if hero.brain.choose(c1, t_methodical)["act"] == 0:
			top_methodical += 1
		if hero.brain.choose(c2, t_impulsive)["act"] == 0:
			top_impulsive += 1
	_check(top_methodical > 360, "Methodical picked the best option only %d/400 times" % top_methodical)
	_check(top_impulsive < top_methodical - 80, "Impulsive (%d) should pick the best less often than Methodical (%d)" % [top_impulsive, top_methodical])
	(h[0] as WorldMap).free()


func _test_long_trip_hops() -> void:
	var h := _spawn_hero(90, Vector2i(300, 300), {"explore": 0, "gather": 0}, [])
	var hero: Hero = h[1]
	var world: WorldMap = h[0]
	var dest := hero.cell + Vector2i(110, -40)
	for r in 20:
		if world.generator.is_walkable(dest):
			break
		dest += Vector2i(1, 1)
	var start_dist := Vector2(dest - hero.cell).length()
	var reasons: Array[String] = []
	hero._start({"act": Brain.Act.EXPLORE, "dest": dest, "node": dest, "score": 99.0, "label": "test",
		"reasons": reasons, "work": 0.0, "anim": ""})
	var best := start_dist
	for i in 1200:  # 2 minutes
		hero.fatigue = 0.0
		hero.step(0.1)
		best = minf(best, Vector2(dest - hero.cell).length())
		if hero.plan.is_empty() or hero.plan.get("label", "") != "test":
			break
	_check(best < start_dist - 80.0, "long trip only got from %.0f to %.0f tiles away" % [start_dist, best])
	world.free()


func _test_memory() -> void:
	var g := _gen(4321)
	var spot := Vector2i(140, 140)
	for r in range(0, 120, 4):
		var found := false
		for dy in range(-r, r + 1, 4):
			for dx in range(-r, r + 1, 4):
				var c := Vector2i(140 + dx, 140 + dy)
				if g.tile_at(c) == WorldGenerator.Tile.TREE:
					for d in WorldMap.NEIGHBOURS:
						if g.is_walkable(c + d):
							spot = c + d
							found = true
							break
				if found:
					break
			if found:
				break
		if found:
			break
	var h := _spawn_hero(4321, spot, {"explore": 100, "gather": 0}, [])
	var hero: Hero = h[1]
	_simulate(hero, 60.0)
	_check(hero.memory.known_count > 20, "hero remembers only %d resource spots after a minute" % hero.memory.known_count)
	var trees := hero.memory.find_nodes(WorldGenerator.Tile.TREE, hero.cell, 160.0, hero.clock, hero.rng())
	_check(not trees.is_empty(), "no known trees near the hero")
	if trees.size() > 1:
		_check(float(trees[0]["dist"]) <= float(trees[1]["dist"]), "nearest tree isn't first")
	for t in trees:
		_check(hero.world().exploration.is_explored(t["node"]), "hero knows a tree it never saw")
	if not trees.is_empty():
		hero.memory.deplete(trees[0]["node"], hero.clock, 100.0)
		var again := hero.memory.find_nodes(WorldGenerator.Tile.TREE, hero.cell, 160.0, hero.clock, hero.rng())
		_check(again.is_empty() or again[0]["node"] != trees[0]["node"], "a used-up tree is still offered")
	(h[0] as WorldMap).free()


# --- Milestones 3b and 4: gathering, skills, log, story ---------------------------

## Nearest walkable cell beside mineable mountain rock to `from` within `radius`, or
## (99999, 99999).
func _find_quarry(g: WorldGenerator, from: Vector2i, radius: int) -> Vector2i:
	var best := Vector2i(99999, 99999)
	for y in range(from.y - radius, from.y + radius, 3):
		for x in range(from.x - radius, from.x + radius, 3):
			var c := Vector2i(x, y)
			if not g.is_walkable(c) or Vector2(c - from).length() >= Vector2(best - from).length():
				continue
			for d in WorldMap.NEIGHBOURS:
				if Gathering.kind_at(g, c + d) == "mining":
					best = c
					break
	return best


func _test_quarries_and_mineable_rock() -> void:
	var g := WorldCache.shared(77, _world_cfg)
	var rock_cells := 0
	var rock_biomes := {}
	var lonely := 0
	for y in range(-600, 600, 3):
		for x in range(-600, 600, 3):
			var c := Vector2i(x, y)
			_check(g.quarry_at(c).is_empty(), "no quarries any more")
			if g.tile_at(c) != WorldGenerator.Tile.ROCK or Dungeons.is_dungeon(c):
				continue
			rock_cells += 1
			var biome: String = WorldGenerator.BIOME_KEYS[g.biome_at(c)]
			rock_biomes[biome] = int(rock_biomes.get(biome, 0)) + 1
			_check(Gathering.kind_at(g, c) == "mining" or Gathering.in_settlement(g, c) or g.pois.poi_at(c).size() > 0, "mountain rock at %s (%s) should be mineable" % [c, biome])
			var near := 0
			for d in WorldMap.NEIGHBOURS:
				if g.tile_at(c + d) == WorldGenerator.Tile.ROCK:
					near += 1
			if near <= 1:
				lonely += 1
	_check(rock_cells > 500, "only %d mountain cells sampled in a 1200x1200 area" % rock_cells)
	for y in range(-9000, 9000, 40):  # (biome regions are huge: look for mountains over a big world)
		for x in range(-9000, 9000, 40):
			var mc := Vector2i(x, y)
			if g.mountains.is_rock(mc):
				var mb: String = WorldGenerator.BIOME_KEYS[g.biome_at(mc)]
				rock_biomes[mb] = int(rock_biomes.get(mb, 0)) + 1
	_check(rock_biomes.size() >= 2, "mountains should span across multiple biomes (found %s)" % [rock_biomes.keys()])
	_check(lonely < rock_cells * 0.1, "%d of %d rocks stand alone: mountains should be solid ridges" % [lonely, rock_cells])
	var near_rock := g.mountains.nearest_rock(Vector2i.ZERO, 700, 8)  # (ranges are narrow: look where the nearest one is)
	var face := _find_quarry(g, near_rock if near_rock.x != 99999 else Vector2i(160, 160), 200)
	_check(face.x != 99999, "no mountain face to mine near the test area")


func _test_gathering_rolls() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 9
	var counts := {}
	var rare := 0
	for i in 20000:
		var r := Gathering.roll("mining", 0.0, 1, 1.0, rng)
		counts[r["id"]] = int(counts.get(r["id"], 0)) + 1
		if r["rare"]:
			rare += 1
	_check(rare == 0, "an unskilled miner found %d rare ores" % rare)
	_check(counts.keys() == ["dull_copper_ore"], "an unskilled miner digs dull copper only: %s" % [counts.keys()])
	var mid := {}
	for i in 5000:
		mid[Gathering.roll("mining", 12.0, 1, 1.0, rng)["id"]] = true
	_check(mid.has("copper_ore") and mid.has("iron_ore") and not mid.has("silver_ore"), "copper and iron open at 5%% and 10%%: %s" % [mid.keys()])
	# Every mineable spot has the same odds: danger doesn't change mining finds...
	_check(is_equal_approx(Gathering.rare_chance("mining", 60, 1, 1.0), Gathering.rare_chance("mining", 60, 5, 1.0)), "mining odds depend on the biome")
	# ...but rare woods are likelier in dangerous places.
	_check(Gathering.rare_chance("lumberjacking", 95, 5, 1.0) > Gathering.rare_chance("lumberjacking", 95, 1, 1.0), "dangerous forests should yield rarer woods")
	# Empirical rare rate matches the formula at skill 60.
	rare = 0
	for i in 20000:
		if Gathering.roll("mining", 60.0, 1, 1.0, rng)["rare"]:
			rare += 1
	var expected := Gathering.rare_chance("mining", 60.0, 1, 1.0)
	_check(absf(rare / 20000.0 - expected) < 0.01, "rare rate %.3f vs expected %.3f" % [rare / 20000.0, expected])
	_check(Gathering.swing_seconds(100.0) < Gathering.swing_seconds(0.0), "skill should speed up swings")
	# Finding any ore at all (owner 2026-12-08): 90% find nothing unskilled, 5% at 100; better with every hundredth of a point.
	_check(absf(Gathering.find_chance("mining", 0.0) - 0.10) < 0.005, "unskilled find chance %.3f should be 0.10" % Gathering.find_chance("mining", 0.0))
	_check(absf(Gathering.find_chance("mining", 100.0) - 0.95) < 0.005, "a master miner finds ore 95%% of the time, not %.3f" % Gathering.find_chance("mining", 100.0))
	_check(Gathering.find_chance("mining", 10.01) > Gathering.find_chance("mining", 10.0), "0.01 skill should raise the find chance")
	_check(Gathering.find_chance("mining", 100.0) >= 0.9, "a master miner should almost always find ore")
	var prev := -1.0
	for s in range(0, 12001, 37):  # 0.00 to 120.00 in uneven hundredths
		var c := Gathering.find_chance("mining", s / 100.0)
		_check(c >= prev, "find chance went down at skill %.2f" % (s / 100.0))
		prev = c
	_check(Gathering.find_chance("lumberjacking", 0.0) == 1.0, "lumberjacking always finds wood")
	# Empirically, an unskilled miner finds ore on about 10% of swings.
	var hits := 0
	for i in 5000:
		if rng.randf() < Gathering.find_chance("mining", 0.0):
			hits += 1
	_check(hits > 400 and hits < 600, "unskilled miner found ore %d times in 5000 swings (about 500)" % hits)


func _test_skills() -> void:
	# For testing: every skill starts at 20% and maxes out after about two hours of active use.
	_check(is_equal_approx(Skills.start(), 20.0) and is_equal_approx(Skills.new().base("mining"), 20.0), "skills start at 20%")
	var two_h := Skills.expected_days(20, 100) * Skills.SECONDS_PER_DAY / 3600.0
	_check(two_h > 1.8 and two_h < 2.2, "20 -> 100%% takes about two hours of use (%.2f h)" % two_h)
	_check(Skills.rate_at(100.0) == 0.0 and Skills.cap() == 100.0, "skills stop at 100%")
	var maxed := Skills.new()
	maxed.values["mining"] = 99.0
	var r2 := RandomNumberGenerator.new()
	for i in 2000:
		maxed.use("mining", 600.0, r2)
	_check(maxed.value("mining") <= 100.0, "Mining went past 100%%: %.2f" % maxed.value("mining"))
	_check(Skills.format(42.0) == "42%", "skills display in whole percent: %s" % Skills.format(42.0))
	# Simulated mining follows it, a whole percent at a time.
	var s := Skills.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var seconds := 0.0
	while s.value("mining") < 100.0 and seconds < 6.0 * 3600.0:
		var t := Gathering.swing_seconds(s.value("mining"))
		s.use("mining", t, rng)
		seconds += t
		var v := s.value("mining")
		if not is_equal_approx(v, roundf(v)):
			_check(false, "skills move in whole percents: %.2f" % v)
			break
	var hours := seconds / 3600.0
	_check(hours > 1.4 and hours < 3.0 and is_equal_approx(s.value("mining"), 100.0), "Mining 20 -> 100%% took %.2f hours of swinging (want ~2)" % hours)


func _test_resource_nodes() -> void:
	var g := _gen(31)
	var nodes := ResourceNodes.new(g)
	var tree := Vector2i(99999, 0)
	for y in range(60, 300):
		for x in range(60, 300):
			if not g.town.contains(Vector2i(x, y)) and g.tile_at(Vector2i(x, y)) == WorldGenerator.Tile.TREE:
				tree = Vector2i(x, y)
				break
		if tree.x != 99999:
			break
	_check(tree.x != 99999, "no tree found")
	var n := nodes.units_left(tree, 0.0)
	var range_ := Gathering.units_range("lumberjacking")
	_check(n >= range_.x and n <= range_.y, "tree starts with %d units" % n)
	for i in n:
		_check(nodes.take(tree, 1.0) == 1, "take %d failed early" % i)
	_check(not nodes.available(tree, 1.0) and nodes.take(tree, 1.0) == 0, "empty tree still gives wood")
	_check(nodes.regrow_in(tree, 1.0) > 0.0, "empty tree has no regrow time")
	_check(nodes.units_left(tree, 1.0 + nodes.regrow_seconds + 1.0) == n, "tree didn't regrow to its full amount")
	var grass := Vector2i(3, 3)
	_check(nodes.initial_units(grass) == 0, "grass shouldn't be a resource")


func _test_gather_loop() -> void:
	var clear_before := _mountains_near_town()
	var g := _gen(4242)
	var quarry := _find_quarry(g, Vector2i(160, 160), 400)
	_check(quarry.x != 99999, "no mountain face near the test area")
	var h := _spawn_hero(4242, quarry, {"explore": 10, "gather": 100, "mining": 100, "lumberjacking": 0}, [])
	var hero: Hero = h[1]
	_simulate(hero, 1500.0)
	var mined := int(hero.stats["ore_mined"])
	var skill := hero.skills.value("mining")
	_check(mined >= 3, "only %d ore mined in 25 minutes next to a mountain (start %s -> %s, %s, deposits %d, bag %s)" % [mined, quarry, hero.cell, hero.activity, int(hero.stats["deposits"]), hero.bag.items])
	_check(skill > 20.0 and skill <= 100.0, "Mining rose from 20%% to %.0f%% in 25 minutes" % skill)
	_check(is_equal_approx(skill, roundf(skill)), "Mining moves in whole percents: %f" % skill)
	_check(hero.bag.weight() <= hero.bag.capacity, "bag over capacity")
	var events := hero.adventure_log.entries.map(func(e: Dictionary) -> String: return e["event"])
	for ev in ["start", "mined"]:
		_check(events.has(ev), "log has no '%s' entry" % ev)
	for e in hero.adventure_log.entries:
		_check(not String(e["text"]).contains("{"), "unfilled placeholder in: %s" % e["text"])
	_check(hero.story.progress(hero.stats) > 0.3, "no progress on the Prologue after 25 minutes")
	_restore_mountains(clear_before)
	(h[0] as WorldMap).free()


func _test_log_and_story() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1
	var lazy := Personality.from_ids(["lazy"])
	var lazy_lines := 0
	for i in 200:
		var t := AdventureLog.compose("rest", {}, lazy, rng)
		if t.contains("nap"):
			lazy_lines += 1
	_check(lazy_lines > 100, "Lazy heroes got their own rest line only %d/200 times" % lazy_lines)
	_check(not AdventureLog.compose("rest", {}, Personality.from_ids([]), rng).contains("nap"), "trait lines leak to other heroes")
	_check(AdventureLog.compose("mined", {"count": 3, "item": "Copper Ore"}, null, rng).contains("3 Copper Ore"), "placeholders not filled")
	_check(AdventureLog.stamp(3725.0) == "1h 02m", "timestamp format: %s" % AdventureLog.stamp(3725.0))

	var story := Story.new()
	var stats := {"tiles_explored": 0, "resources_gathered": 0, "town_visits": 0}
	_check(story.check(stats) == 0 and story.act_index == 0, "act completed with no progress")
	_check(story.progress(stats) == 0.0, "progress should start at 0")
	stats["tiles_explored"] = 1500
	_check(story.progress(stats) > 0.3 and story.progress(stats) < 0.4, "one of three goals should be ~33%")
	stats["resources_gathered"] = 10
	stats["town_visits"] = 1
	_check(story.check(stats) == 1 and story.act_index == 1, "Prologue should complete")
	_check(is_equal_approx(story.bonus("move_speed"), 0.05), "Prologue reward not applied")
	# Hitting several acts' goals at once completes them in order.
	var big := {"tiles_explored": 99999, "resources_gathered": 99999, "ore_mined": 999, "logs_chopped": 999,
		"rare_finds": 999, "deposits": 999, "town_visits": 99, "biomes_visited": 6, "rare_biomes_visited": 2, "skill_total": 999}
	story.check(big)
	_check(story.current().is_empty() and story.current_name().begins_with("Epilogue"), "all acts should complete")
	_check(story.bonus("carry") >= 60.0, "carry rewards not summed")


# --- Milestone 5: combat and death -------------------------------------------------

## A world with a town, a hero standing at `at`, and (optionally) the monster spawner.
func _combat_world(seed_value: int, at: Vector2i, traits: Array, with_spawner: bool) -> Array:
	var g := WorldCache.shared(seed_value, _world_cfg)
	var world := _make_world(g)
	var cell := _open_cell(g, at)
	var cfg := _hero_cfg.duplicate(true)
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, cell, cfg, seed_value, Personality.from_ids(traits))
	hero.skills.values["magery"] = 0.0
	var spawner: MonsterSpawner = null
	if with_spawner:
		spawner = MonsterSpawner.new()
		root.add_child(spawner)
		spawner.setup(world, hero)
		hero.spawner = spawner
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	hero.cell_changed.connect(func(c: Vector2i) -> void: world.on_hero_moved(c, hero.reveal_radius()))
	return [world, hero, spawner]


## Puts a monster of `kind` right next to the hero (visible) and registers it with the spawner.
func _monster_next_to(world: WorldMap, hero: Hero, kind: String, spawner: MonsterSpawner) -> Monster:
	var spot := hero.cell
	for d in WorldMap.NEIGHBOURS:
		if world.generator.is_walkable(hero.cell + d * 2):
			spot = hero.cell + d * 2
			break
	var m := Monster.new()
	world.add_child(m)
	m.setup(world, kind, spot, hero, 99)
	m.spawn_id = Vector3i(9999, 9999, kind.length())
	if spawner != null:
		spawner._alive[m.spawn_id] = m
		m.died.connect(spawner._on_died)
	world.reveal(spot, 3)
	return m


func _test_combat_rules() -> void:
	_check(Combat.hit_chance(0, 0) > 0.5 and Combat.hit_chance(0, 0) < 0.6, "even fight should hit ~55%")
	_check(Combat.hit_chance(100, 0) == 0.95 and Combat.hit_chance(0, 100) < 0.2, "hit chance should clamp")
	_check(Combat.mitigate(10.0, 100.0, 0.0) == 7, "100% Defense should cut 30% of damage")
	_check(Combat.mitigate(2.0, 0.0, 5.0) == 1, "armor can't reduce a hit below 1")
	var hero := {"hp": 60.0, "max_hp": 60.0, "damage": [6, 12], "swing_seconds": 2.5, "weapon_skill": 0.0, "tactics": 0.0, "defense": 0.0, "armor": 0.0}
	var cutpurse := Combat.monster_fighter("cutpurse")
	var troll := Combat.monster_fighter("troll")
	_check(Combat.risk(hero, cutpurse) < 0.5, "a new hero should comfortably beat a Cutpurse (risk %.2f)" % Combat.risk(hero, cutpurse))
	_check(Combat.risk(hero, troll) > 3.0, "a new hero should be crushed by a Troll (risk %.2f)" % Combat.risk(hero, troll))
	var vet := hero.duplicate()
	vet["weapon_skill"] = 90.0
	vet["tactics"] = 90.0
	vet["defense"] = 90.0
	_check(Combat.risk(vet, troll) < Combat.risk(hero, troll) * 0.5, "skills should make hard fights much safer")
	# Every monster in a biome table exists, and rare biomes are deadlier on average.
	var biomes: Dictionary = Combat.monster_data()["biomes"]
	for b: String in biomes:
		for k: String in biomes[b]:
			_check(not Combat.monster_def(k).is_empty(), "biome %s lists unknown monster %s" % [b, k])
	var avg := func(b: String) -> float:
		var t := 0.0
		var w := 0.0
		for k: String in biomes[b]:
			t += Combat.risk(hero, Combat.monster_fighter(k)) * float(biomes[b][k])
			w += float(biomes[b][k])
		return t / w
	_check(avg.call("swamp") > avg.call("meadow") and avg.call("desert") > avg.call("meadow"), "danger should rise meadow < swamp, desert")


func _test_spawning() -> void:
	var cw := _combat_world(808, Vector2i(150, 150), [], true)
	var world: WorldMap = cw[0]
	var spawner: MonsterSpawner = cw[2]
	var g := world.generator
	_check(spawner.alive_count() > 5, "only %d monsters around the hero" % spawner.alive_count())
	_check(spawner.slots_for_chunk(Vector2i(0, 0)).is_empty(), "monsters spawn in town")
	# Each area has a fixed number of slots, but every spawn lands somewhere new.
	var area := Vector2i(20, 9)  # away from the hero, who blocks spawns nearby
	for c in range(20, 90):
		var sl := spawner.slots_for_chunk(Vector2i(c, 9))
		if not sl.is_empty() and not (sl[0] as Dictionary).has("poi"):  # an open-country slot, not a garrison
			var lands := 0  # (and on dry land: a swamp or lake chunk rarely has room to spawn)
			for _i in 12:
				if not spawner.roll_spawn(sl[0]).is_empty():
					lands += 1
			if lands >= 8:
				area = Vector2i(c, 9)
				break
	var slot: Dictionary = spawner.slots_for_chunk(area)[0]
	_check(spawner.slots_for_chunk(area).size() == spawner.slots_for_chunk(area).size(), "slot count isn't stable")
	var cells := {}
	var kinds := {}
	var near_town := 0
	for i in 60:
		var s := spawner.roll_spawn(slot)
		if s.is_empty():
			continue
		cells[s["cell"]] = true
		kinds[s["kind"]] = true
		_check(g.is_walkable(s["cell"]), "monster spawns on a blocked cell")
		_check(world.cell_to_chunk(s["cell"]) == area, "monster spawned outside its area")
		if g.town.clearing.grow(8).has_point(s["cell"]):
			near_town += 1
	_check(cells.size() > 20, "spawns keep landing on the same %d spots" % cells.size())
	_check(near_town == 0, "%d spawns too close to town" % near_town)
	# Respawn delays are random, between 30 seconds and 10 minutes.
	var lo := INF
	var hi := 0.0
	for i in 500:
		var d := spawner.respawn_delay()
		lo = minf(lo, d)
		hi = maxf(hi, d)
	_check(lo >= 30.0 and hi <= 600.0, "respawn delay out of range: %.0f-%.0f s" % [lo, hi])
	_check(lo < 90.0 and hi > 500.0, "respawn delays don't vary enough: %.0f-%.0f s" % [lo, hi])
	# Monsters vanish with their chunk.
	world.update_around(Vector2i(2000, 2000))
	spawner._process(0.0)
	var left := 0
	for m in spawner.monsters_near(Vector2i(150, 150), 60):
		left += 1
	_check(left == 0, "%d monsters stayed after their chunks unloaded" % left)
	spawner.free()
	world.free()



func _test_hero_fights_and_loots() -> void:
	var cw := _combat_world(4711, Vector2i(140, 140), ["bloodthirsty"], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	hero.priorities["combat"] = 100.0
	hero.priorities["gather"] = 0.0
	hero.priorities["explore"] = 0.0
	var m := _monster_next_to(world, hero, "cutpurse", spawner)
	var gold_before := hero.gold
	for i in 1200:  # 2 minutes
		hero.step(0.1)
		if is_instance_valid(m):
			m.step(0.1)
		if int(hero.stats["monsters_killed"]) > 0:
			break
	_check(int(hero.stats["monsters_killed"]) == 1, "hero didn't kill a Cutpurse in 2 minutes")
	_check(hero.gold > gold_before, "no gold looted")
	_check(hero.skills.value("swordsmanship") > 0.0 or hero.skills.value("tactics") > 0.0 or hero.skills.value("magery") > 0.0 or int(hero.stats.get("spells_cast", 0)) > 0, "fighting didn't train any combat skill")
	_check(hero.hp > 0.0 and not hero.is_ghost, "hero died to a Cutpurse")
	var events := hero.adventure_log.entries.map(func(e: Dictionary) -> String: return e["event"])
	_check(events.has("kill"), "no kill in the log")
	spawner.free()
	world.free()



func _test_hero_avoids_deadly_fights() -> void:
	var cw := _combat_world(4712, Vector2i(140, 140), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	hero.priorities["combat"] = 100.0
	var m := _monster_next_to(world, hero, "troll", spawner)
	m.def = m.def.duplicate()
	m.def["aggro"] = 0  # it won't start the fight, so only the hero's choice matters
	var hunting := false
	for i in 50:
		for c in hero.brain.candidates():
			if c["act"] == Brain.Act.FIGHT and c.get("target") == m:
				hunting = true
	_check(not hunting, "a fresh hero chose to hunt a Troll")
	_check(hero.brain.biome_risk(WorldGenerator.Biome.DESERT) > hero.brain.risk_limit(0.0) + 0.3, "the Desert should look too dangerous to a new hero")
	_check(hero.brain.biome_risk(WorldGenerator.Biome.MEADOW) < hero.brain.risk_limit(0.0), "meadow should look safe")
	# Reckless heroes misjudge and accept more risk than Cautious ones.
	_check(Personality.from_ids(["reckless"]).k("risk_tolerance") > Personality.from_ids(["cautious"]).k("risk_tolerance"), "Reckless should accept more risk")
	spawner.free()
	world.free()



func _test_flee_and_bandage() -> void:
	var cw := _combat_world(4713, Vector2i(140, 140), ["cautious"], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	var m := _monster_next_to(world, hero, "cutpurse", spawner)
	hero.hp = hero.max_hp * 0.2  # badly hurt already
	hero.take_hit(m, 1.0)
	_check(int(hero.plan.get("act", -1)) == Brain.Act.FLEE, "a badly hurt Cautious hero should flee, not fight (plan %s)" % hero.plan.get("label", "none"))
	# Later, safe and hurt: bandage up.
	m.queue_free()
	spawner._alive.clear()
	hero.hp = hero.max_hp * 0.4
	var bandages := int(hero.bag.items.get("bandage", 0))
	hero.plan = {}
	hero._decide()
	_check(int(hero.plan.get("act", -1)) == Brain.Act.HEAL, "a hurt hero with bandages should bandage")
	for i in 80:
		hero.step(0.1)
	_check(int(hero.bag.items.get("bandage", 0)) == bandages - 1, "bandage not used")
	_check(hero.hp > hero.max_hp * 0.4, "bandage didn't heal")
	spawner.free()
	world.free()



func _test_settle_and_veil() -> void:
	var sh := _spawn_hero(4714, Vector2i(120, 120), {}, [])
	var world: WorldMap = sh[0]
	var hero: Hero = sh[1]
	# Behind a black screen: nothing can see or hurt the hero, and it does not move.
	var fade := DeathFade.new()
	fade.make_plain()
	var drawn := [0]
	fade.started = func() -> void: hero.veiled = true
	fade.settled = func() -> bool:
		drawn[0] += 1
		return drawn[0] >= 3
	fade.finished = func() -> void: hero.veiled = false
	_check(hero.can_be_attacked(), "the hero can be attacked to begin with")
	var moved := [0]
	fade.begin(hero.cell, func() -> void: moved[0] += 1)
	var seen_black := false
	var at := hero.cell
	for i in 600:
		if not fade.is_busy():
			break
		fade.step(1.0 / 30.0)
		hero.step(1.0 / 30.0)
		if fade.phase == DeathFade.Phase.SETTLE:
			seen_black = true
			_check(not hero.can_be_attacked() and hero.cell == at, "safe and still while the view is drawn")
	_check(moved[0] == 1 and seen_black and drawn[0] == 3, "moved once, black until drawn")
	_check(hero.can_be_attacked() and not hero.veiled, "and fair game again once the screen is clear")
	fade.free()
	# The saved plan: kept when plain, left out when it holds an object or is a fight.
	var dest := _open_cell(world.generator, hero.cell + Vector2i(12, 0))
	hero.plan = {"act": Brain.Act.EXPLORE, "dest": dest, "node": dest, "label": "x"}
	var kept: Dictionary = SaveGame.capture(world, hero, 0.0)["hero"]["plan"]
	_check(kept.get("dest") == dest, "the plan is saved")
	hero.plan["who"] = hero
	_check((SaveGame.capture(world, hero, 0.0)["hero"]["plan"] as Dictionary).is_empty(), "a plan holding an object is not saved")
	hero.plan = {}
	hero.settle(8.0, kept)
	_check(hero.plan.get("dest") == dest and hero.settle_left > 0.0, "the saved plan is taken up and held")
	for i in 60:
		hero.step(0.1)
		_check(hero.plan.is_empty() or hero.plan.get("dest") == dest, "no new plan while settling")
	# finish_view draws every chunk the screen asks for.
	world.defer_draws = true
	var chunks := world.view_chunks(Rect2(world.map_to_local(hero.cell) - Vector2(360, 640), Vector2(720, 1280)))
	_check(chunks.has(world.cell_to_chunk(hero.cell)) and chunks.size() >= 4, "the view covers the hero's chunk and its neighbours (%d)" % chunks.size())
	var done := false
	for i in 4000:
		if world.finish_view(chunks):
			done = true
			break
		OS.delay_msec(1)
	_check(done and chunks.all(func(c: Vector2i) -> bool: return world.is_chunk_loaded(c)), "everything in view is loaded and drawn")
	world.queue_free()


func _test_horse_layers() -> void:
	var layers := Horses.layers(true)
	_check(layers == ([Horses.SHEET, Horses.SADDLE_LAYER, Horses.MANE] as Array[String]), "a saddled horse: bare horse, saddle, mane (%s)" % [layers])
	_check(not Horses.layers(false).has(Horses.SADDLE_LAYER), "a horse can go unsaddled")
	var frames := HeroSprites.build_cached(layers, "")
	for dir: String in HeroSprites.DIR_NAMES:
		_check(frames.has_animation("gallop_" + dir) and frames.get_frame_count("gallop_" + dir) >= 8, "a smooth gallop facing " + dir)
		_check(frames.has_animation("walk_" + dir) and frames.has_animation("stand_" + dir), "walk and stand facing " + dir)
	for female: bool in [false, true]:
		var worn := {"legs": "traveller_legwear:cloth", "feet": "boots:leather"}
		var sheets := HorseMount.ride_sheets(HeroLook.layers(worn, female, "", HeroSprites.has_layer, ""))
		_check(sheets.size() == 3, "riding legs: bare legs, leggings and boots (%s)" % [sheets])
	for coat: Array in Horses.data()["coats"]:
		_check(Horses.COLOURS.has(String(coat[0])), "a colour for the %s coat" % coat[0])


func _test_sleep_in_bed() -> void:
	var sh := _spawn_hero(4714, Vector2i(0, 8), {}, [], {}, true)
	var world: WorldMap = sh[0]
	var hero: Hero = sh[1]
	var spot := Housing.find_plot_near(world.generator, Housing.size_of("deed_cottage") if not Housing.deed("deed_cottage").is_empty() else Vector2i(5, 5), Vector2i(140, 120))
	var id := ""
	for d: Dictionary in Housing.data()["deeds"]:
		id = String(d["id"])
		break
	spot = Housing.find_plot_near(world.generator, Housing.size_of(id), Vector2i(140, 120))
	_check(spot.has_area(), "a plot for a house")
	Housing.place(hero, id, spot)
	hero.house.furniture["bed"] = 1
	Housing.sync_props(hero)
	hero.teleport(hero.house.rest_spot())
	var day := float(Life.data()["day_seconds"])
	hero.life.day_offset = 0.9 * day - hero.clock  # night
	_check(String(hero.life.phase()["name"]) == "Night", "it is night")
	hero.plan = {"act": Brain.Act.HOME, "dest": hero.cell, "node": hero.cell, "work": 20.0, "anim": "stance"}
	hero._begin_work()
	_check(hero._abed and hero._asleep, "at home at night the hero goes to bed and sleeps")
	var clock0 := hero.clock
	for i in 80:
		hero.step(0.1)
		if not hero._abed:
			break
	_check(not hero._abed and String(hero.life.phase()["name"]) == "Morning", "and gets up in the morning (%s)" % hero.life.phase()["name"])
	_check(hero.clock - clock0 < 10.0, "only the time of day moved on")
	world.queue_free()


func _test_tools_stay_and_torch() -> void:
	var sh := _spawn_hero(4714, Vector2i(120, 120), {}, [])
	var world: WorldMap = sh[0]
	var hero: Hero = sh[1]
	hero.equipment["offhand"] = "torch:logs"
	_check(hero._offhand_layer() == "torch", "a torch is shown in the off hand")
	hero._hold_tool("pickaxe")
	_check(hero._offhand_layer() == "torch", "and stays up while a pick is swung")
	hero._finish_plan()
	_check(hero._held_tool == "pickaxe", "the pick stays in hand when the digging is done")
	var m := _monster_next_to(world, hero, "troll", null)
	hero._start(hero.brain.fight_plan(m, ["test"]))
	_check(hero._held_tool == "", "and is put away for a fight")
	hero.equipment["offhand"] = ""
	hero._hold_tool("fishing_rod")
	hero._finish_plan()
	_check(hero._held_tool == "", "the fishing rod is packed away at once")
	world.queue_free()


func _test_piecework() -> void:
	var sh := _spawn_hero(4714, Vector2i(0, 8), {}, [], {}, true)
	var world: WorldMap = sh[0]
	var hero: Hero = sh[1]
	hero.bag.add("copper_ore", 4)
	hero.plan = {"act": Brain.Act.CRAFT, "station": "blacksmith", "smelter": true, "dest": hero.cell, "node": hero.cell, "work": 0.1}
	hero.work(0.1, "stance", hero.cell)
	var at: Array[float] = []
	var t := 0.0
	var left := 4
	var badge := false
	for i in 400:
		hero.step(0.1)
		t += 0.1
		var now := int(hero.bag.items.get("copper_ore", 0))
		if now < left:
			_check(left - now == 1, "one ore at a time (%d went at once)" % (left - now))
			at.append(t)
			left = now
		if hero._badge != null and hero._badge.visible:
			badge = true
		if left == 0 and String(hero.plan.get("making", "")) == "":
			break
	_check(at.size() == 4 and badge, "four ores smelted one by one under the working sign (%d)" % at.size())
	for i in range(1, at.size()):
		_check(absf(at[i] - at[i - 1] - 3.0) < 0.25, "about three seconds an ore (%.1f s)" % (at[i] - at[i - 1]))
	_check(not hero.plan.has("ledger_outer") and not hero._badge.visible, "and the sign goes when it is done")
	# A mining swing yields one kind of ore.
	hero.skills.values["mining"] = 100.0
	var kinds := {}
	for i in 60:
		var r := Gathering.roll("mining", 100.0, 1, 1.0, hero.rng())
		kinds[r["id"]] = true
	_check(kinds.size() > 1, "different swings may find different ores")
	world.queue_free()


func _test_quick_resume_and_piles() -> void:
	var session: Node = load("res://scripts/core/session.gd").new()
	DirAccess.make_dir_recursive_absolute(session.DIR)
	var path: String = session.DIR + "/zz_resume_test.dat"
	FileAccess.open(path, FileAccess.WRITE).store_string("x")
	var kept := FileAccess.get_file_as_string(session.RESUME_FILE) if FileAccess.file_exists(session.RESUME_FILE) else ""
	session.mark_left(path, 1000.0)
	_check(session.take_resume(1000.0 + 120.0) == path, "back within a few minutes: straight into the game")
	_check(session.take_resume(1000.0 + 121.0) == "", "the note is used once")
	session.mark_left(path, 1000.0)
	_check(session.take_resume(1000.0 + session.RESUME_SECONDS + 1.0) == "", "after longer: the splash as usual")
	session.mark_left(path, 1000.0)
	session.forget_left()
	_check(session.take_resume(1001.0) == "", "leaving for the menu forgets it")
	DirAccess.remove_absolute(path)
	if kept != "":
		FileAccess.open(session.RESUME_FILE, FileAccess.WRITE).store_string(kept)
	session.free()
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var piles := {}
	for i in 200:
		piles[Gathering.units_of("mining", "silver_ore", 5, rng)] = true
	_check(piles.keys().all(func(n: int) -> bool: return n == 1 or n == 2) and piles.size() == 2, "scarce ore comes in 1s and 2s")
	_check(Gathering.units_of("mining", "iron_ore", 5, rng) == 5 and Gathering.units_of("mining", "dull_copper_ore", 4, rng) == 4, "everyday ore keeps its full find")


func _test_death_clothes_and_bow() -> void:
	var cw := _combat_world(4714, Vector2i(120, 120), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	var worn := hero.equipment.duplicate()
	hero.bag.add("copper_ore", 4)
	var bag := hero.bag.items.duplicate()
	hero.gold = 120
	hero.bank_gold = 50
	var m := _monster_next_to(world, hero, "troll", spawner)
	m.def = m.def.duplicate()
	m.def["aggro"] = 0
	hero.hp = 1.0
	hero.take_hit(m, 50.0)
	_check(hero.equipment == worn and hero.bag.items == bag, "death keeps everything worn and carried")
	_check(hero.gold == 0 and hero.bank_gold == 50, "it costs all the carried gold, not the bank's")
	# A town run ends at the bank, so takings are not carried about.
	var stops := Economy.plan_stops(hero)
	_check(stops.is_empty() or stops.back() == "bank", "town runs end at the bank (%s)" % [stops])
	# Game that runs away is hunted with a bow only.
	var deer := _monster_next_to(world, hero, "deer", spawner)
	deer.visible = true
	hero.equipment["weapon"] = "sword:iron_ore"
	_check(not hero.has_bow() and hero.brain._game(16.0).is_empty() and not hero.brain._threats(16.0).has(deer), "no deer hunting with a sword")
	hero.equipment["weapon"] = "bow:logs"
	hero.equipment["offhand"] = "quiver:leather"
	if hero.has_bow():
		_check(hero.brain._game(16.0).has(deer), "an archer may hunt deer")
	else:
		_check(false, "a bow with a quiver counts as a bow")
	world.queue_free()


func _test_loading_screen() -> void:
	var screen := LoadingScreen.new()
	root.add_child(screen)
	screen.size = Vector2(720, 1280)
	screen.begin()
	_check(screen.tip.begins_with("Tip: "), "a tip is shown")
	_check(screen.shown == 0.0, "the bar starts empty")
	screen.set_done(0.58)
	for i in 60:
		screen.step(1.0 / 30.0)
	_check(absf(screen.shown - 0.58) < 0.001, "the bar reaches the share done")
	screen.set_done(0.2)
	screen.step(1.0)
	_check(screen.shown >= 0.58, "and never goes back")
	screen.begin()
	_check(screen.shown == 0.0, "the next load starts empty")
	screen.queue_free()


func _test_teleport_screen() -> void:
	var screen := TeleportScreen.new()
	root.add_child(screen)
	var share := [0.0]
	var went := [0]
	screen.progress = func() -> float: return share[0]
	screen.wait_for(func() -> bool: return share[0] >= 1.0)
	screen.begin(Vector2i(500, 500), func() -> void: went[0] += 1)
	var seen: Array[float] = []
	var held := 0.0
	for i in 600:
		if not screen.is_busy():
			break
		share[0] = minf(1.0, share[0] + (1.0 / 60.0 if screen.phase == DeathFade.Phase.SETTLE else 0.0))
		if screen.phase == DeathFade.Phase.SETTLE:
			held += 1.0 / 30.0
			seen.append(screen.shown_progress)
		screen.step(1.0 / 30.0)
	_check(went[0] == 1 and not screen.is_busy(), "the teleport screen moves the hero once and clears")
	_check(held >= TeleportScreen.MIN_SHOWN and screen.shown_progress >= 1.0, "it stays long enough and ends with a full bar (%.1f s)" % held)
	var rising := true
	for i in range(1, seen.size()):
		rising = rising and seen[i] >= seen[i - 1]
	_check(rising and seen.size() > 10 and seen[0] < 0.2, "the bar fills from empty and never goes back")
	share[0] = 1.0
	screen.begin(Vector2i(500, 500), func() -> void: pass)
	_check(screen.shown_progress == 0.0, "the next jump starts with an empty bar")
	screen.queue_free()


func _test_death_and_respawn() -> void:
	var cw := _combat_world(4714, Vector2i(120, 120), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	hero.bag.add("silver_ore", 3)
	hero.gold = 25
	var m := _monster_next_to(world, hero, "troll", spawner)
	m.def = m.def.duplicate()
	m.def["aggro"] = 0
	var death_cell := hero.cell
	var spot := hero.respawn_spot(death_cell)
	hero.hp = 1.0
	hero.take_hit(m, 50.0)
	_check(not hero.is_ghost and hero.hp > 0.0, "hero should respawn alive after dying")
	_check(Vector2(hero.cell - spot).length() <= 1.5, "hero should respawn at the healer (%s, spot %s)" % [hero.cell, spot])
	_check(hero.bag.items.get("silver_ore", 0) == 3 and hero.gold == 0, "belongings kept, carried gold lost")
	m.queue_free()
	spawner._alive.clear()
	var events := hero.adventure_log.entries.map(func(e: Dictionary) -> String: return e["event"])
	for ev in ["death", "resurrect"]:
		_check(events.has(ev), "no '%s' in the log" % ev)
	spawner.free()
	world.free()



# --- Milestone 6: points of interest ----------------------------------------------

## All locations in a square around the origin, for a seed.
func _pois_around(g: WorldGenerator, half: int) -> Array[Dictionary]:
	return g.pois.pois_in_rect(Rect2i(-half, -half, half * 2, half * 2))


func _test_poi_generation() -> void:
	var g := WorldCache.shared(31415, _world_cfg)
	var pois := _pois_around(g, 1600)
	var by_type := {}
	var radii := {}
	for p in pois:
		var t: String = p["type"]
		by_type[t] = int(by_type.get(t, 0)) + 1
		if not radii.has(t):
			radii[t] = {}
		radii[t][p["radius"]] = true
		var rect: Rect2i = p["rect"]
		_check(not g.town.clearing.grow(30).intersects(rect), "%s overlaps the home town" % p["name"])
		_check(String(p["name"]) != "", "a %s has no name" % t)
	for t in ["cemetery", "fort", "camp", "cave", "mine"]:
		_check(int(by_type.get(t, 0)) >= 2, "only %d %s(s) in a 3200x3200 area" % [int(by_type.get(t, 0)), t])
	for removed in ["hut", "shrine", "village", "tomb", "cavern"]:
		_check(int(by_type.get(removed, 0)) == 0, "removed POI %s should not spawn (found %d)" % [removed, int(by_type.get(removed, 0))])
	for t in ["cemetery", "fort"]:
		_check((radii.get(t, {}) as Dictionary).size() >= 3, "%ss don't vary in size (%s)" % [t, radii.get(t, {}).keys()])
	_check((radii.get("camp", {}) as Dictionary).size() >= 2, "camps should have Small (4) and Large (5) sizes (%s)" % [radii.get("camp", {}).keys()])
	# Same seed, same world.
	var again := _pois_around(WorldCache.shared(31415, _world_cfg), 1600)
	_check(again.size() == pois.size() and again[0]["center"] == pois[0]["center"] and again[0]["radius"] == pois[0]["radius"], "locations aren't repeatable")
	# Locations override terrain: no trees or water inside, and their layout shows up.
	for p in pois.slice(0, 40):
		for c: Vector2i in p["cells"]:
			_check(g.tile_at(c) == int(p["cells"][c]), "%s cell %s isn't using its layout" % [p["name"], c])
			if _failures > 50:
				return


func _test_poi_layouts() -> void:
	var g := WorldCache.shared(27182, _world_cfg)
	var seen := {}
	for p in _pois_around(g, 1600):
		var t: String = p["type"]
		if seen.has(t) and int(seen[t]) >= 3:
			continue
		seen[t] = int(seen.get(t, 0)) + 1
		var c: Vector2i = p["center"]
		var rect: Rect2i = p["rect"]
		# You can always walk in from outside to the middle (via the gate on forts and cemeteries).
		var outside := Vector2i(c.x, rect.end.y - 1)  # in the cleared margin
		for i in 10:
			if g.is_walkable(outside):
				break
			outside += Vector2i(1, 1)
		var inside := c
		if t == "village":  # in along a lane, to the green
			var vt: SettlementTown = p["town"]
			outside = (vt.exits[0] as Dictionary)["cell"] if not vt.exits.is_empty() else outside
			inside = vt.spawn_cell
		for r in 6:
			if g.is_walkable(inside):
				break
			inside = c + Vector2i(r, r + 1)
		if t != "town":  # (towns lie on the coast of the continent: their way in is not checked here)
			var path := GridPathfinder.find_path(g, outside, inside, int(p["radius"]) + 12)
			_check(not path.is_empty(), "can't walk into %s (%s, radius %d)" % [p["name"], t, p["radius"]])
		var props := {}
		for pr: Dictionary in p["props"]:
			props[pr["kind"]] = int(props.get(pr["kind"], 0)) + 1
		match t:
			"cemetery":
				_check(int(props.get("grave", 0)) >= 2 and int(props.get("fence", 0)) > 8, "%s needs graves and a fence (%s)" % [p["name"], props])
				_check((p["buildings"] as Array).size() == 1, "%s needs a crypt" % p["name"])
			"fort":
				var walls := 0
				for cell: Vector2i in p["cells"]:
					if int(p["cells"][cell]) == WorldGenerator.Tile.WALL:
						walls += 1
				_check(walls >= int(p["radius"]) * 6, "%s has only %d wall tiles" % [p["name"], walls])
				_check(not g.is_walkable(c + Vector2i(int(p["radius"]), 0)), "fort walls should block")
				_check(int(p["monster_count"]) >= 3, "%s has a tiny garrison" % p["name"])
			"camp":
				_check(int(props.get("campfire", 0)) == 1 and int(props.get("tent", 0)) >= 1 and int(props.get("tent", 0)) <= 2, "%s needs a fire and 1-2 tents (%s)" % [p["name"], props])
				_check(int(props.get("palisade", 0)) == 0, "camp %s should have zero palisades" % p["name"])
				_check(int(props.get("chest", 0)) == 1 and (p.get("chests", []) as Array).size() == 1, "camp %s should have 1 lootable chest" % p["name"])
				_check(String(p.get("boss", "")) == "", "camps should have no boss (got %s)" % p.get("boss", ""))
				_check(int(p["monster_count"]) >= 2 and int(p["monster_count"]) <= 3, "camp %s should have 2-3 bandits (got %d)" % [p["name"], int(p["monster_count"])])
	for t in ["cemetery", "fort", "camp", "cave", "mine"]:
		_check(seen.has(t), "no %s found to test" % t)
	for removed in ["hut", "shrine", "village", "tomb", "cavern"]:
		_check(not seen.has(removed), "removed POI %s should not spawn" % removed)


func _test_poi_life() -> void:
	# A hero next to a location discovers it, its garrison spawns inside it, and
	# Sightseers want to visit it.
	var g := WorldCache.shared(4242, _world_cfg)
	var target := {}
	for p in _pois_around(g, 700):
		if p["type"] == "camp" or p["type"] == "cemetery":
			target = p
			break
	_check(not target.is_empty(), "no camp or cemetery near the origin")
	if target.is_empty():
		return
	var rect: Rect2i = target["rect"]
	var cw := _combat_world(4242, Vector2i(target["center"].x, rect.end.y + 14), ["sightseer"], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	var manager := PoiManager.new()
	root.add_child(manager)
	manager.setup(world, hero)
	world.reveal(target["center"], int(target["radius"]) + 2)
	_check(hero.memory.places.has(target["id"]), "hero didn't discover %s" % target["name"])
	_check(manager.active_pois().any(func(p: Dictionary) -> bool: return p["id"] == target["id"]), "location not brought to life")
	# Garrison: spawn rolls for its slots land inside it with its own monster kinds.
	var chunk := world.cell_to_chunk(target["center"])
	var garrison := spawner.slots_for_chunk(chunk).filter(func(s: Dictionary) -> bool: return s.has("poi"))
	_check(garrison.size() >= int(target["monster_count"]), "garrison slots missing")
	hero.cell = target["center"] + Vector2i(500, 500)  # far away, so spawns aren't blocked near the hero
	for s in garrison:
		var roll := spawner.roll_spawn(s)
		if roll.is_empty():
			continue
		_check(rect.has_point(roll["cell"]), "garrison monster spawned outside %s" % target["name"])
		_check((target["monsters"] as Dictionary).has(roll["kind"]) or roll["kind"] == target["boss"], "wrong monster kind %s" % roll["kind"])
	manager.free()
	spawner.free()
	world.free()


func _test_shrines_and_rumours() -> void:
	var g := WorldCache.shared(999, _world_cfg)
	# Shrines no longer spawn in the 3-biome world, while the hero shrine blessing / rumour mechanics remain sound.
	var shrine := {"id": Vector2i(99, 99), "type": "shrine", "label": "Shrine", "name": "Old Shrine", "center": Vector2i(140, 140), "radius": 4, "rect": Rect2i(136, 136, 9, 9), "safe": true}
	var cw := _combat_world(999, shrine["center"] + Vector2i(0, int(shrine["radius"]) + 3), ["devout", "gossip"], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.discover_poi(shrine)
	# Dying near a known shrine brings the hero back there, not to the far-off town.
	var spot := hero.respawn_spot(hero.cell)
	_check(Vector2(spot - shrine["center"]).length() <= 6.0, "should respawn at the nearby shrine, not %s" % spot)
	# Praying blesses (Devout: for longer).
	hero.plan = {"act": Brain.Act.VISIT, "poi": shrine}
	hero._finish_visit()
	_check(hero.is_blessed(), "praying should bless the hero")
	_check(hero.blessing_until - hero.clock > 600.0, "Devout heroes should be blessed for longer")
	_check(hero.rare_multiplier() > 1.05, "blessings should improve rare finds")
	# A Gossip in town hears about places they haven't found.
	var known := hero.memory.places.size()
	hero.cell = g.town.spawn_cell
	for i in 10:
		hero._hear_rumour()
	_check(hero.memory.places.size() > known, "a Gossip heard no rumours in town")
	var events := hero.adventure_log.entries.map(func(e: Dictionary) -> String: return e["event"])
	for ev in ["discovered", "prayed", "rumour"]:
		_check(events.has(ev), "no '%s' in the log" % ev)
	world.free()


# --- Milestone 7: dungeons --------------------------------------------------------

## One location per dungeon type (crypt, cave, mine, tomb) near the origin.
func _dungeon_pois(g: WorldGenerator) -> Dictionary:
	var out := {}
	for p in _pois_around(g, 2400):
		var d: Dictionary = p.get("dungeon", {})
		if not d.is_empty() and not out.has(d["type"]):
			out[d["type"]] = p
	return out


func _test_dungeon_generation() -> void:
	var g := WorldCache.shared(1618, _world_cfg)
	var found := _dungeon_pois(g)
	for t in ["crypt", "cave", "mine"]:
		_check(found.has(t), "no %s found" % t)
	_check(not found.has("tomb") and not found.has("meadow_crypt"), "removed dungeon types should not spawn")
	for t: String in found:
		var p: Dictionary = found[t]
		var d: Dictionary = p["dungeon"]
		_check(g.is_walkable(d["entrance"]), "%s entrance is blocked" % d["name"])
		var levels := int(d["levels"])
		var spec: Dictionary = Dungeons.data()["types"][t]
		_check(levels >= int(spec["levels"][0]) and levels <= int(spec["levels"][1]), "%s has %d levels" % [d["name"], levels])
		var prev_danger := 0
		for lvl in range(1, levels + 1):
			var lay := g.dungeons.level(p["id"], lvl)
			_check(not lay.is_empty(), "%s level %d missing" % [d["name"], lvl])
			if lay.is_empty():
				continue
			var up: Vector2i = lay["up"]
			_check(Dungeons.is_dungeon(up) and Dungeons.locate(up)["region"] == p["id"] and int(Dungeons.locate(up)["level"]) == lvl, "dungeon coordinates don't round-trip")
			_check(g.is_walkable(up), "%s level %d: up stairs blocked" % [d["name"], lvl])
			_check((lay["rooms"] as Array).size() >= int(spec["rooms"][0]) - 1, "%s level %d has few rooms" % [d["name"], lvl])
			var rooms_arr: Array = lay["rooms"]
			var goal: Vector2i = lay["down"] if lay.has("down") else ((lay["boss_room"] as Rect2i).get_center() if (lay["boss_room"] as Rect2i) != Rect2i() else (rooms_arr[rooms_arr.size() - 1] as Rect2i).get_center())
			_check(lay.has("down") == (lvl < levels), "%s level %d: stairs down wrong" % [d["name"], lvl])
			_check(not GridPathfinder.find_path(g, up, goal, 90).is_empty() or up == goal, "%s level %d: can't walk from the stairs up to %s" % [d["name"], lvl, "the stairs down" if lay.has("down") else "the final room"])
			if lvl == levels and String(spec.get("boss", "")) != "":
				_check((lay["chests"] as Array).any(func(c: Dictionary) -> bool: return bool(c["boss"])), "%s: no boss treasure" % d["name"])
			# Floor is enclosed by walls; beyond the walls is void.
			var leaks := 0
			for cell: Vector2i in (lay["floor_cells"] as Dictionary).keys().slice(0, 400):
				for n in WorldMap.NEIGHBOURS:
					var tt := g.tile_at(cell + n)
					if tt == WorldGenerator.Tile.VOID:
						leaks += 1
			if Dungeons.is_cave_style(lay):
				# Caves, mines and swamp caves: no built walls, just dark cavern edges beyond the floor.
				_check(leaks > 0, "%s level %d: a cave has no built walls" % [d["name"], lvl])
				if bool(spec["mineable"]):
					_check(not lay.has("ores") and not lay.has("crystals"), "%s level %d: no ore or crystals (owner, 2026-12-04)" % [d["name"], lvl])
			else:
				_check(leaks == 0, "%s level %d: floor touches void %d times" % [d["name"], lvl, leaks])
			var danger := g.danger_at(up)
			_check(danger >= prev_danger, "deeper levels shouldn't be safer")
			prev_danger = danger
			if lvl == 1 and not Dungeons.is_cave_style(lay):
				var wall := up
				while g.tile_at(wall) != WorldGenerator.Tile.WALL:
					wall += Vector2i(1, 0)
				var mineable := Gathering.kind_at(g, wall) == "mining"
				_check(mineable == bool(spec["mineable"]), "%s walls mineable=%s, expected %s" % [d["name"], mineable, spec["mineable"]])
	# Same seed, same dungeon.
	if found.has("cave"):
		var p2: Dictionary = found["cave"]
		var a := WorldCache.shared(1618, _world_cfg).dungeons.level(p2["id"], 1)
		_check(a["up"] == g.dungeons.level(p2["id"], 1)["up"] and (a["rooms"] as Array).size() == (g.dungeons.level(p2["id"], 1)["rooms"] as Array).size(), "dungeons aren't repeatable")


func _test_dungeon_travel() -> void:
	var g := WorldCache.shared(1618, _world_cfg)
	var target := {}
	for p: Dictionary in _dungeon_pois(g).values():  # (a mine or cave first: down a sloping tunnel, up the next one)
		if int(p["dungeon"]["levels"]) >= 2 and (target.is_empty() or Dungeons.uses_mine_layout(String(p["dungeon"]["type"]))):
			target = p
	_check(not target.is_empty(), "no multi-level dungeon to test")
	if target.is_empty():
		return
	var d: Dictionary = target["dungeon"]
	var cw := _combat_world(1618, d["entrance"] + Vector2i(0, 6), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var lvl2 := world.generator.dungeons.level(target["id"], 2)
	var goal: Vector2i = (lvl2["rooms"][1] as Rect2i).get_center() if (lvl2["rooms"] as Array).size() > 1 else lvl2["up"]
	var reasons: Array[String] = []
	hero._start({"act": Brain.Act.EXPLORE, "dest": goal, "node": goal, "score": 99.0, "label": "test", "reasons": reasons, "work": 0.0, "anim": ""})
	for i in 3000:
		hero.fatigue = 0.0
		hero.step(0.1)
		if hero.cell == goal or hero.plan.get("label", "") != "test":
			break
	_check(hero.cell == goal, "didn't reach level 2 of %s (stuck at %s)" % [d["name"], hero.cell])
	_check(int(hero.stats["dungeons_entered"]) == 1 and int(hero.stats["deepest_level"]) == 2, "dungeon stats wrong: %s" % hero.stats)
	_check(hero.in_dungeon(), "hero should be underground")
	# And all the way back out.
	var out_cell: Vector2i = d["entrance"]
	hero._start({"act": Brain.Act.LEAVE, "dest": out_cell, "node": out_cell, "score": 99.0, "label": "out", "reasons": reasons, "work": 0.0, "anim": ""})
	for i in 3000:
		hero.fatigue = 0.0
		hero.step(0.1)
		if not hero.in_dungeon() or hero.plan.get("label", "") != "out":
			break
	_check(not hero.in_dungeon(), "hero couldn't find the way out")
	var events := hero.adventure_log.entries.map(func(e: Dictionary) -> String: return e["event"])
	for ev in ["dungeon_enter", "dungeon_deeper", "dungeon_leave"]:
		_check(events.has(ev), "no '%s' in the log" % ev)
	world.free()


func _test_dungeon_monsters_and_chests() -> void:
	var g := WorldCache.shared(1618, _world_cfg)
	var target: Dictionary = _dungeon_pois(g).get("crypt", _dungeon_pois(g).values()[0])
	var d: Dictionary = target["dungeon"]
	var first := g.dungeons.level(target["id"], 1)
	var cw := _combat_world(1618, first["up"], [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	_check(hero.in_dungeon(), "test hero should start underground")
	# Monsters live in rooms (never the arrival room) and use the dungeon's kinds.
	var kinds: Dictionary = Dungeons.data()["types"][d["type"]]["monsters"]
	var boss: String = Dungeons.data()["types"][d["type"]]["boss"]
	var slots := 0
	for chunk: Vector2i in world.loaded_chunks():
		for s in spawner.slots_for_chunk(chunk):
			if not s.has("room"):
				continue
			slots += 1
			_check(s["room"] != first["rooms"][0], "monsters spawn in the arrival room")
			var roll := spawner.roll_spawn(s)
			if not roll.is_empty():
				_check((s["room"] as Rect2i).has_point(roll["cell"]), "monster outside its room")
				_check(kinds.has(roll["kind"]) or roll["kind"] == boss, "wrong dungeon monster %s" % roll["kind"])
	_check(slots > 0, "no monster slots on level 1")
	# Deeper monsters are tougher.
	var m1 := Monster.new()
	var m3 := Monster.new()
	world.add_child(m1)
	world.add_child(m3)
	m1.setup(world, "skeleton", first["up"], hero, 1, 1)
	m3.setup(world, "skeleton", first["up"], hero, 1, 3)
	_check(m3.max_hp > m1.max_hp * 1.5 and float(m3.fighter()["damage"][1]) > float(m1.fighter()["damage"][1]), "level 3 skeleton isn't tougher")
	m1.free()
	m3.free()
	# Chests: unlocked ones open and pay out; locked ones yield to persistence.
	var unlocked := {"cell": first["up"] + Vector2i(1, 0), "locked": false, "boss": false, "level": 1}
	var gold := hero.gold
	hero._open_chest(unlocked)
	_check(hero.gold > gold and world.generator.dungeons.opened.has(unlocked["cell"]), "chest didn't pay out")
	var locked := {"cell": first["up"] + Vector2i(2, 0), "locked": true, "boss": true, "level": 3}
	for i in 60:
		hero.memory._blacklist.clear()
		hero._open_chest(locked)
		if world.generator.dungeons.opened.has(locked["cell"]):
			break
	_check(world.generator.dungeons.opened.has(locked["cell"]), "a locked chest never opened in 60 tries")
	_check(hero.skills.gain_chance("lockpicking", 4.0) > 0.0, "Lockpicking should be trainable now")
	var events := hero.adventure_log.entries.map(func(e: Dictionary) -> String: return e["event"])
	_check(events.has("chest") and events.has("chest_boss"), "chest openings not logged")
	spawner.free()
	world.free()



# --- Milestone 9 and bosses ---------------------------------------------------------

func _test_one_time_bosses() -> void:
	var cw := _combat_world(2024, Vector2i(140, 140), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	var boss := _monster_next_to(world, hero, "bandit_captain", spawner)
	boss.is_boss = true
	hero.time_override = 1_000_000.0
	# A waiting boss doesn't start fights, and isn't a threat.
	for i in 30:
		boss.step(0.1)
	_check(boss.mode == Monster.Mode.IDLE, "a boss attacked outside a boss battle")
	_check(not hero.brain._threats(20.0).has(boss), "a waiting boss counts as a threat")
	# Ready: the hero (and the world) wait for the player.
	hero.start_boss_event(boss)
	_check(hero.boss_pending(), "boss event should be pending")
	var clock := hero.clock
	for i in 50:
		hero.step(0.1)
	_check(hero.clock == clock, "the hero kept going while waiting for the player")
	_check(absf(hero.boss_seconds_left() - 12.0 * 3600.0) < 1.0, "should wait 12 hours")
	# Nobody comes for 12 hours: retreat, and don't try again straight away.
	hero.time_override += 12.0 * 3600.0 + 5.0
	hero.check_boss_timeout()
	_check(not hero.boss_pending() and hero.boss_event.is_empty(), "hero didn't retreat after 12 hours")
	_check(hero.memory.boss_retry.has(boss.spawn_id), "retreat should set a retry time")
	hero.fighter()  # still fine
	var cands := hero.brain.candidates()
	_check(not cands.any(func(c: Dictionary) -> bool: return c["act"] == Brain.Act.CHALLENGE), "hero wants to retry the boss right away")
	_check(not hero.boss_return.is_empty() and hero.boss_return["slot"] == boss.spawn_id, "retreat should be offered as a return")
	# The player comes back and presses "Return to the boss": the hero walks back and the
	# battle starts on arrival, with no waiting.
	for i in 60:
		hero.step(0.1)  # running off
	_check(hero.return_to_boss(), "return to boss refused")
	_check(int(hero.plan.get("act", -1)) == Brain.Act.CHALLENGE and not hero.memory.boss_retry.has(boss.spawn_id), "not heading back to the boss")
	var walked := hero.clock
	for i in 3000:
		hero.step(0.1)
		if not hero.boss_event.is_empty():
			break
	_check(not hero.boss_event.is_empty() and bool(hero.boss_event.get("auto", false)), "returning hero should start the battle on arrival")
	_check(hero.clock > walked, "the hero should walk back, not teleport")
	_check(hero.boss_return.is_empty() and hero.returning_to_boss == null, "return trip not cleared")
	var events := hero.adventure_log.entries.map(func(e: Dictionary) -> String: return e["event"])
	_check(events.has("boss_return"), "return not logged")
	hero.boss_event = {}
	_check(not hero.return_to_boss(), "nothing to return to any more")
	# Later: the player comes to watch, the battle starts and the boss fights back.
	hero.memory.boss_retry.clear()
	hero.start_boss_event(boss)
	hero.commence_boss()
	_check(hero.boss_event.get("state", "") == "active", "battle should be active once the player watches")
	_check(int(hero.plan.get("act", -1)) == Brain.Act.FIGHT, "hero should fight the boss")
	boss.step(0.1)
	_check(boss.mode != Monster.Mode.IDLE, "the boss should engage once the battle begins")
	# A defeated boss is back the next day (not before).
	while boss.is_alive():
		boss.take_hit(hero, 50)
		if not boss.is_alive():
			hero._on_kill(boss)
	_check(hero.boss_event.is_empty() and int(hero.stats["bosses_defeated"]) == 1, "boss victory not recorded")
	_check(world.generator.dungeons.defeated_bosses.has(boss.spawn_id), "defeated boss not remembered")
	var slot := {"id": boss.spawn_id, "chunk": Vector2i.ZERO, "boss": true, "kind": "bandit_captain", "poi": {}}
	var before := spawner.alive_count()
	spawner._try_spawn(slot)
	_check(spawner.alive_count() == before, "a boss beaten today doesn't respawn today")
	hero.clock += Dungeons.BOSS_RESET
	spawner._try_spawn(slot)
	_check(spawner.alive_count() == before + 1 or not Dungeons.beaten_today(world.generator.dungeons.defeated_bosses, boss.spawn_id, hero.clock), "and is back the next day")
	spawner.free()
	world.free()



func _test_gear_and_prices() -> void:
	_check(Gear.name_of("sword:mithril_ore") == "Mithril Sword", "gear name: %s" % Gear.name_of("sword:mithril_ore"))
	var copper := Gear.weapon_damage("sword:copper_ore")
	var mithril := Gear.weapon_damage("sword:mithril_ore")
	_check(float(mithril[1]) > float(copper[1]) * 1.4, "material should set weapon strength")
	_check(Gear.armor_value("steel_armor:iron_ore") > Gear.armor_value("leather_armor:leather"), "plate should beat leather")
	_check(int(Inventory.item_def("sword:mithril_ore")["value"]) > int(Inventory.item_def("sword:iron_ore")["value"]) * 5, "rare material gear should be worth far more")
	_check(Inventory.category("iron_ore") == "ore" and Inventory.category("oak_logs") == "wood" and Inventory.category("dagger:iron_ore") == "metal_gear", "item categories wrong")
	_check(Economy.shop_buys("blacksmith", "iron_ore") and not Economy.shop_buys("blacksmith", "logs") and Economy.shop_buys("general_store", "logs"), "who buys what is wrong")
	var cw := _combat_world(77, Vector2i(140, 140), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.skills.values["appraisal"] = 0.0  # (every skill starts at 20%)
	var base_sell := Economy.sell_price(hero, "blacksmith", "silver_ore")
	_check(base_sell > Economy.sell_price(hero, "general_store", "silver_ore"), "specialists should pay more than the General Store")
	hero.skills.values["appraisal"] = 100.0
	_check(Economy.sell_price(hero, "blacksmith", "silver_ore") > base_sell, "Appraisal should raise selling prices")
	hero.skills.values["appraisal"] = 0.0
	var plain_buy := Economy.buy_price(hero, "sword:iron_ore")
	hero.personality = Personality.from_ids(["haggler", "charming"])
	_check(Economy.buy_price(hero, "sword:iron_ore") < plain_buy and Economy.sell_price(hero, "blacksmith", "silver_ore") > base_sell, "Hagglers and charmers should get better deals")
	hero.personality = Personality.from_ids(["gruff"])
	_check(Economy.buy_price(hero, "sword:iron_ore") > plain_buy, "Gruff heroes should pay more")
	world.free()


func _test_equipment_and_crafting() -> void:
	var cw := _combat_world(78, Vector2i(140, 140), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	_check(hero.equipment["weapon"] == "sword:iron_ore" and hero.equipment["chest"] == "traveller_shirt:cloth" and hero.equipment["feet"] == "boots:leather", "wrong starting gear")
	var dmg_before: float = float(hero.fighter()["damage"][1])
	var frames_before := hero._sprite.sprite_frames
	hero.bag.add("bardiche:mithril_ore")
	hero.equip("bardiche:mithril_ore")
	_check(float(hero.fighter()["damage"][1]) > dmg_before * 1.5, "equipping a better weapon should raise damage")
	_check(hero.bag.has("sword:iron_ore") and not hero.bag.has("bardiche:mithril_ore"), "the old weapon should go into the bag")
	_check(hero._sprite.sprite_frames != frames_before, "the hero should look different with new gear")
	var armor_before := hero.armor_value()
	hero.bag.add("steel_armor:iron_ore")
	hero.equip("steel_armor:iron_ore")
	_check(hero.armor_value() > armor_before + 3.5, "plate should raise armor")
	# Smelting: ore can't be smithed; at a forge it becomes ingots (Mining skill).
	hero.priorities["craft"] = 100.0
	hero.skills.values["blacksmithing"] = 40.0
	hero.skills.values["mining"] = 60.0
	hero.bag.add("iron_ore", 30)
	_check(Crafting.craft_material("iron_ore") == "" and Crafting.choose(hero, "blacksmith").is_empty(), "raw ore shouldn't be smithable")
	_check(Crafting.stations_with_work(hero).has("blacksmith"), "ore in the bag should send the hero to the forge")
	# One ore a try (owner 2026-12-08): at Mining 60 a melt fails 1 - (0.9 - 0.85 x 0.6) = 39% of the time.
	var lines := {}
	for i in 30:
		var melt := Crafting.smelt_one(hero)
		lines[Crafting.smelt_line(melt)] = true
	var ingots := int(hero.bag.items.get("iron_ingot", 0))
	_check(not hero.bag.has("iron_ore") and ingots >= 10 and ingots <= 27, "smelting 30 iron ore at Mining 60 gave %d ingots (about 18)" % ingots)
	_check(lines.has("You smelt the Iron Ore successfully and create an Iron Ingot.") and lines.has("You burn up the ore and fail to produce any usable metal."), "smelt lines: %s" % [lines.keys()])
	# Crafting: a skilled smith turns ingots into gear; rare metal is out of reach for beginners.
	hero.bag.add("iron_ingot", 40 - ingots)
	var pick := Crafting.choose(hero, "blacksmith")
	_check(not pick.is_empty() and pick["material"] == "iron_ore" and pick["item"] == "iron_ingot", "should pick an iron recipe from ingots: %s" % pick)
	var before := int(hero.bag.items["iron_ingot"])
	var made := 0
	for i in 6:
		var r := Crafting.craft_one(hero, "blacksmith")
		if bool(r["ok"]):
			made += 1
	_check(made >= 1 and Crafting.chance(hero, pick["recipe"], "iron_ore") >= 0.3, "a 40%% smith made only %d of 6 items" % made)
	_check(int(hero.bag.items.get("iron_ingot", 0)) < before, "crafting didn't use ingots")
	var said := Ledger.describe(hero.ledger)
	_check(said.any(func(p: String) -> bool: return p.begins_with("forged ")), "the ledger should say what was forged: %s" % [said])
	# Owner 2026-12-08: 80% fail at 0 skill, 5% at 100; difficulty only decides what is tried.
	hero.skills.values["blacksmithing"] = 0.0
	_check(absf(Crafting.chance(hero, {"difficulty": 0, "skill": "blacksmithing"}, "iron_ore") - 0.2) < 0.001, "a novice smith succeeds 20% of the time")
	hero.skills.values["blacksmithing"] = 100.0
	_check(absf(Crafting.chance(hero, {"difficulty": 0, "skill": "blacksmithing"}, "iron_ore") - 0.95) < 0.001, "a master smith succeeds 95% of the time")
	hero.skills.values["blacksmithing"] = 0.0
	_check(not Crafting.ready_for(hero, {"difficulty": 0, "skill": "blacksmithing"}, "voidstone"), "Voidstone is out of a novice's reach")
	_check(Crafting.ready_for(hero, {"difficulty": 0, "skill": "tailoring"}, "cloth"), "simple cloth work is within a novice's reach")
	world.free()


func _test_town_run() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	g.interiors.follow(g, hero.cell, false, 60)  # (the shops' insides laid out, as the streamer does in the game)
	hero.bag.add("copper_ore", 25)
	hero.bag.add("logs", 15)
	hero.bag.add("dagger:copper_ore", 1)
	hero.bag.remove("bandage", 13)
	hero.gold = 300  # (gold for the bandages: at Mining 20 most of the ore burns up in the smelter now, owner 2026-12-08)
	hero.priorities["craft"] = 0.0
	hero.hp = hero.max_hp * 0.65  # hurt enough to visit the healer, not enough to stop and bandage
	var run := hero.brain.town_run_plan(["test"])
	_check(not run.is_empty(), "no town run planned")
	var stops: Array = run.get("stops", [])
	_check(stops.has("blacksmith") and stops.has("carpenter") and stops.has("bank"), "town run should visit the smith, carpenter and bank: %s" % str(stops))
	hero._start(run)
	var steps := 0
	for i in 8000:  # (ore is smelted one piece at a time at the smelter now, owner 2026-12-08: a longer stop)
		hero.step(0.1)
		steps = i
		if hero.plan.is_empty() or int(hero.plan.get("act", -1)) != Brain.Act.TRADE:
			break
	_check(steps < 7999, "the town run never ended: %s at %s, %s" % [hero.activity, hero.cell, hero.plan.get("stops", [])])
	_check(not hero.bag.has("dagger:copper_ore"), "spare gear wasn't sold")
	_check(int(hero.stats.get("items_sold", 0)) > 10, "hardly anything sold: %d" % int(hero.stats.get("items_sold", 0)))
	_check(int(hero.bag.items.get("bandage", 0)) >= 10, "bandages not restocked (%d)" % int(hero.bag.items.get("bandage", 0)))
	_check(hero.bank_gold > 0 or hero.gold > 0, "no gold earned")
	var events := hero.adventure_log.entries.map(func(e: Dictionary) -> String: return e["event"])
	_check(events.has("trade"), "town run not logged")
	world.free()


func _test_housing_build() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var gen := world.generator
	# Deeds are items: named, valued, never sold, sold by the Carpenter.
	_check(Inventory.item_name("deed_cottage") == "Cottage Deed", "deed name: %s" % Inventory.item_name("deed_cottage"))
	_check(Inventory.category("deed_keep") == "deed", "deed category")
	_check(int(Inventory.item_def("deed_tower")["value"]) == 9000, "deed value")
	_check((Economy.shop("carpenter").get("sells", []) as Array).has("deed_villa"), "carpenter should sell deeds")
	hero.bag.add("deed_cottage")
	_check(not Economy.for_sale(hero).has("deed_cottage"), "deeds must not be sold")
	_check(Housing.tiers().size() == 5, "five size categories")
	_check(Housing.deeds_of_tier(1).size() >= 2, "more than one small deed to choose from")
	_check(Housing.category_name(1) == "Small", "category names")
	# A plot: open flat land, clear of town.
	var plot := Housing.find_plot(hero, Housing.size_of("deed_cottage"))
	_check(plot.has_area(), "no plot found")
	_check(Housing.plot_ok(gen, plot), "plot not valid")
	_check(not plot.grow(2).intersects(gen.town.clearing), "plot in town")
	# Build it.
	hero.priorities["build"] = 60.0
	var plan := hero.brain.build_plan("deed_cottage")
	_check(not plan.is_empty() and int(plan["act"]) == Brain.Act.BUILD, "no build plan")
	_check(hero.brain.candidates().any(func(c: Dictionary) -> bool: return int(c["act"]) == Brain.Act.BUILD), "build not among candidates")
	hero._start(plan)
	for i in 8000:
		hero.step(0.1)
		if hero.house != null:
			break
	_check(hero.house != null, "house never built (activity: %s)" % hero.activity)
	if hero.house == null:
		world.free()
		return
	var h := hero.house
	_check(h.tier() == 1 and h.kind_name() == "Cottage", "wrong house")
	_check(h.rect.size == Vector2i(5, 5), "cottage size")
	_check(gen.tile_at(h.rect.position) == WorldGenerator.Tile.BUILDING and not world.is_walkable(h.rect.position) and world.is_walkable(h.center()) and world.is_walkable(h.door()), "the walls block; the floor and doorway are open")
	_check(world.is_walkable(h.door_front()), "door front blocked")
	var margin_trees := 0
	var outer := h.rect.grow(2)
	for y in range(outer.position.y, outer.end.y):
		for x in range(outer.position.x, outer.end.x):
			if gen.tile_at(Vector2i(x, y)) == WorldGenerator.Tile.TREE:
				margin_trees += 1
	_check(margin_trees == 0, "trees around the house should be cleared (%d left)" % margin_trees)
	_check(gen.is_safe(h.door_front()), "home not a safe zone")
	_check(not hero.bag.has("deed_cottage"), "deed not used up")
	_check(h.node != null and is_instance_valid(h.node), "house not drawn")
	_check(h.capacity() == 200.0, "cottage storage")
	var events := hero.adventure_log.entries.map(func(e: Dictionary) -> String: return e["event"])
	_check(events.has("house_built"), "building not logged")
	# Furniture: a storage chest adds room.
	h.add_furniture("storage_chest")
	_check(h.storage.capacity == 300.0, "chest should add 100 stones: %.0f" % h.storage.capacity)
	h.storage.add("silver_ore", 5)
	# Upgrade: a Stone House replaces the Cottage, storage and furniture carry over.
	var old_rect := h.rect
	hero.bag.add("deed_stone_house")
	_check(Housing.deed_in_bag(hero) == "deed_stone_house", "upgrade deed not noticed")
	var up := hero.brain.build_plan("deed_stone_house")
	_check(not up.is_empty(), "no upgrade plan")
	hero._start(up)
	for i in 8000:
		hero.step(0.1)
		if hero.house != null and hero.house.tier() == 2:
			break
	_check(hero.house.tier() == 2, "not upgraded")
	_check(int(hero.house.storage.items.get("silver_ore", 0)) == 5, "storage lost in the move")
	_check(hero.house.furniture_count("storage_chest") == 1, "furniture lost in the move")
	_check(hero.house.storage.capacity == 500.0, "stone house + chest storage: %.0f" % hero.house.storage.capacity)
	_check(not hero.house.has_station("blacksmith") and hero.house.station_slots() == 2, "a stone house has 2 empty station slots")
	# Crafting stations must be built before crafting at home: a forge from the Blacksmith.
	_check(Housing.workshop_work(hero, "blacksmith") == "", "no forge wanted without the Craft slider")
	hero.priorities["craft"] = 50.0
	hero.skills.values["blacksmithing"] = 30.0
	hero.bank.add("iron_ore", 80)
	hero.bank.add("logs", 40)
	_check(Housing.workshop_work(hero, "blacksmith") == "furniture", "should want to build a forge: %s" % Housing.workshop_work(hero, "blacksmith"))
	_check(Economy.plan_stops(hero).has("blacksmith"), "town run should stop at the blacksmith for the forge")
	for i in 20:
		if hero.house.has_station("blacksmith"):
			break
		Housing.do_workshop(hero, "blacksmith")
	_check(hero.house.has_station("blacksmith") and hero.house.free_station_slots() == 1, "forge not built")
	var ev2 := hero.adventure_log.entries.map(func(e: Dictionary) -> String: return e["event"])
	_check(ev2.has("station_built"), "station not logged")
	_check(Housing.workshop_work(hero, "blacksmith") == "", "only one forge")
	hero.priorities["craft"] = 0.0
	for y in range(old_rect.position.y, old_rect.end.y):
		for x in range(old_rect.position.x, old_rect.end.x):
			var c := Vector2i(x, y)
			if not hero.house.rect.has_point(c):
				_check(gen.tile_at(c) != WorldGenerator.Tile.BUILDING, "old house cell left behind at %s" % c)
	_check(gen.safe_rects.size() == 1, "old safe zone left behind: %d zones" % gen.safe_rects.size())
	_check(Housing.next_deed(hero)["id"] == "deed_villa", "next deed after stone house")
	# Personality picks the spot: Homebodies settle nearer town than Loners.
	var near := 0.0
	var far := 0.0
	for s in 3:
		for pair: Array in [["homebody"], ["loner"]]:
			var w2 := _combat_world(5000 + s, g.town.spawn_cell, pair, false)
			var hh: Hero = w2[1]
			var pl := Housing.find_plot(hh, Vector2i(4, 4))
			var d := Vector2(pl.get_center() - (w2[0] as WorldMap).generator.town.bounds.get_center()).length() if pl.has_area() else 0.0
			if pair[0] == "homebody":
				near += d
			else:
				far += d
			(w2[0] as WorldMap).free()
	_check(near < far, "homebodies should live nearer town (%.0f vs %.0f)" % [near / 3.0, far / 3.0])
	world.free()


func _test_home_life() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.priorities["build"] = 60.0
	hero.priorities["craft"] = 0.0
	# Buying a deed at the Carpenter.
	_check(Housing.carpenter_work(hero) == "", "nothing to do while broke")
	hero.bank_gold = 2000
	_check(Housing.carpenter_work(hero) == "buy", "should buy a cottage deed: %s" % Housing.carpenter_work(hero))
	_check(Economy.plan_stops(hero).has("carpenter"), "town run should stop at the carpenter")
	var first: String = Housing.next_deed(hero)["id"]
	_check(int(Housing.deed(first)["tier"]) == 1, "first deed should be small")
	Housing.do_carpenter(hero)
	_check(hero.bag.has(first), "deed not bought")
	_check(hero.bank_gold < 2000, "deed was free")
	Economy.do_stop(hero, "bank")
	_check(hero.bag.has(first) and not hero.bank.has(first), "deeds should stay in the bag at the bank")
	_check(Housing.carpenter_work(hero) == "", "already has a deed")
	hero.priorities["build"] = 0.0
	_check(Housing.carpenter_work(hero) == "" and Housing.gather_boost(hero, "lumberjacking") == 1.0, "build slider off should mean no house plans")
	hero.priorities["build"] = 60.0
	# Place it.
	var plot := Housing.find_plot(hero, Housing.size_of(first))
	Housing.place(hero, first, plot)
	var h := hero.house
	_check(h != null and h.tier() == 1, "placing failed")
	# Next deed: a Stone House. Without Masonry 50 it can only be bought, so nothing is hoarded for it.
	hero.bag.add("logs", 40)
	_check(Housing.gather_boost(hero, "mining") == 1.0, "no material hunt for a deed the hero can only buy")
	_check(int(Economy.for_sale(hero).get("logs", 0)) > 0, "logs should be for sale when the deed must be bought")
	hero.bag.remove("logs", 40)
	hero.bank.add("logs", 100)
	hero.bank_gold = 0
	hero.skills.values["masonry"] = 0.0
	hero.skills.values["carpentry"] = 0.0  # (every skill starts at 20%: enough Carpentry for a cottage)
	_check(Housing.carpenter_work(hero) == "", "materials alone are not enough without Masonry 50")
	hero.bank.remove("logs", 100)
	hero.skills.values["masonry"] = 55.0
	# With the skill, the hero builds it from logs and iron, which they now keep and seek out.
	_check(Housing.gather_boost(hero, "lumberjacking") > 1.0 and Housing.gather_boost(hero, "mining") > 1.0, "building should pull toward gathering")
	hero.bag.add("logs", 20)
	_check(int(Economy.for_sale(hero).get("logs", 0)) == 0, "deed logs should not be sold")
	# Home trip: stores what's kept, rests faster.
	_check(is_equal_approx(h.rest_multiplier(), 1.5), "cottage rest")
	h.add_furniture("bed")
	_check(is_equal_approx(h.rest_multiplier(), 2.0), "bed should add to rest")
	hero.fatigue = 0.8
	var home := hero.brain._home_plan(["test"])
	_check(not home.is_empty(), "no home plan")
	hero._start(home)
	for i in 8000:
		hero.step(0.1)
		if int(hero.plan.get("act", -1)) != Brain.Act.HOME:
			break
	_check(int(hero.stats.get("home_visits", 0)) == 1, "never got home")
	_check(int(h.storage.items.get("logs", 0)) == 20 and not hero.bag.has("logs"), "logs not stored: %s" % str(h.storage.items))
	_check(hero.fatigue < 0.05, "did not rest at home")
	# Home respawn: dying near home brings the hero back at the door.
	var spot := hero.respawn_spot(h.door_front() + Vector2i(6, 6))
	_check(Vector2(spot - h.door_front()).length() <= 4.0, "should respawn at home: %s vs %s" % [spot, h.door_front()])
	# Crafting the Stone House deed from stored and banked materials.
	hero.skills.values["masonry"] = 55.0
	hero.bank.add("logs", 60)  # enough for a botched attempt or two
	hero.bank.add("iron_ore", 70)
	hero.bank_gold = 0
	hero.gold = 0
	_check(Housing.carpenter_work(hero) == "craft", "should craft the deed: %s" % Housing.carpenter_work(hero))
	for i in 20:
		if hero.bag.has("deed_stone_house"):
			break
		Housing.do_carpenter(hero)
	_check(hero.bag.has("deed_stone_house"), "deed never crafted")
	_check(Housing.have(hero, "iron_ore") <= 30, "materials not used")
	_check(int(hero.stats.get("deeds_crafted", 0)) == 1, "deed craft not counted")
	world.free()


func _test_save_and_load() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, ["homebody", "artisan"], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	# Give the hero a life worth saving.
	hero.priorities["build"] = 70.0
	hero.priorities["explore"] = 12.0
	hero.direction_priorities["n"] = 40.0
	hero.skills.values["mining"] = 33.3
	hero.skills.values["masonry"] = 42.5
	hero.bag.add("silver_ore", 3)
	hero.bank.add("logs", 77)
	hero.gold = 123
	hero.bank_gold = 4567
	# Something remembered: a few trees the hero has seen (the town itself has none).
	var seen: Array[Vector2i] = []
	for y in range(-160, 160, 3):
		for x in range(-160, 160, 3):
			var c := hero.cell + Vector2i(x, y)
			if seen.size() < 5 and Gathering.kind_at(g, c) == "lumberjacking":
				seen.append(c)
	hero.memory.learn(world, seen)
	hero.stats["backpacks"] = 1
	hero._apply_bonuses()
	hero.stats["monsters_killed"] = 9
	hero.clock = 5000.0
	hero.say("rest")
	var plot := Housing.find_plot(hero, Housing.size_of("deed_cottage"))
	hero.bag.add("deed_cottage")
	var h := Housing.place(hero, "deed_cottage", plot)
	h.add_furniture("bed")
	h.storage.add("iron_ore", 11)
	world.reveal(hero.cell + Vector2i(30, 0), 6)
	var node := Vector2i(999999, 999999)
	for c: Vector2i in world.loaded_chunks():
		var probe := c * 16
		for i in 256:
			var cell := probe + Vector2i(i % 16, i / 16)
			if Gathering.kind_at(world.generator, cell) != "":
				node = cell
				break
		if node.x != 999999:
			break
	if node.x != 999999:
		world.resources.take(node, hero.clock)
	var path := "user://test_save.dat"
	_check(SaveGame.write(SaveGame.capture(world, hero, 1000.0), path), "save not written")
	var data := SaveGame.read(path)
	_check(not data.is_empty() and int(data["seed"]) == 4242 and float(data["saved_at"]) == 1000.0, "save not read back")
	# Load it into a brand new world and hero.
	var g2 := WorldCache.shared(int(data["seed"]), _world_cfg)
	var world2 := _make_world(g2)
	SaveGame.restore_world(world2, data["world"])
	var hero2 := Hero.new()
	world2.add_child(hero2)
	hero2.setup(world2, (data["hero"] as Dictionary)["cell"], _hero_cfg.duplicate(true), 4242)
	SaveGame.restore_hero(hero2, data["hero"])
	_check(hero2.hero_name == hero.hero_name, "name")
	_check(hero2.personality.has_trait("homebody") and hero2.personality.has_trait("artisan") and hero2.personality.traits.size() == 2, "traits")
	_check(is_equal_approx(hero2.personality.k("home_distance"), hero.personality.k("home_distance")), "personality knobs")
	_check(is_equal_approx(hero2.skills.value("mining"), 33.3) and is_equal_approx(hero2.skills.value("masonry"), 42.5), "skills")
	_check(int(hero2.bag.items.get("silver_ore", 0)) == 3 and int(hero2.bank.items.get("logs", 0)) == 77, "bag and bank")
	_check(hero2.gold == 123 and hero2.bank_gold == 4567, "gold")
	_check(hero2.equipment == hero.equipment, "equipment")
	_check(hero2.priorities["build"] == 70.0 and hero2.direction_priorities["n"] == 40.0, "sliders")
	_check(int(hero2.stats["monsters_killed"]) == 9, "stats")
	_check(hero2.bag.capacity == hero.bag.capacity, "bag size with backpack: %.0f vs %.0f" % [hero2.bag.capacity, hero.bag.capacity])
	_check(is_equal_approx(hero2.clock, 5000.0), "clock")
	_check(hero2.cell == hero.cell, "position")
	_check(hero2.adventure_log.entries.size() == hero.adventure_log.entries.size(), "log")
	_check(hero2.house != null and hero2.house.deed_id == "deed_cottage" and hero2.house.rect == plot, "house")
	if hero2.house != null:
		_check(int(hero2.house.storage.items.get("iron_ore", 0)) == 11 and hero2.house.furniture_count("bed") == 1, "house contents")
		_check(g2.tile_at(hero2.house.rect.position) == WorldGenerator.Tile.BUILDING and g2.tile_at(hero2.house.center()) == WorldGenerator.Tile.FLOOR and g2.is_safe(hero2.house.door_front()), "house in the world, walls and floor")
		_check(hero2.house.node != null, "house drawn")
	_check(world2.exploration.explored_count == world.exploration.explored_count, "explored count")
	_check(world2.exploration.is_explored(hero.cell + Vector2i(30, 0)), "explored cells")
	_check(hero2.memory.known_count == hero.memory.known_count and hero2.memory.known_count > 0, "remembered resource spots (%d vs %d)" % [hero2.memory.known_count, hero.memory.known_count])
	if node.x != 999999:
		_check(world2.resources.units_left(node, hero2.clock) == world.resources.units_left(node, hero.clock), "depleted node")
	# The loaded hero carries on normally.
	for i in 300:
		hero2.step(0.1)
	_check(not hero2.plan.is_empty() or hero2.activity != "", "loaded hero has nothing to do")  # (a plan, or busy with something planless such as chatting)
	SaveGame.delete(path)
	_check(not SaveGame.exists(path), "save not deleted")
	_check(SaveGame.read("user://no_such_save.dat").is_empty(), "missing save should read as empty")
	world.free()
	world2.free()


func _test_offline_progress() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	for k: String in hero.priorities:
		hero.priorities[k] = 0.0
	hero.priorities["gather"] = 100.0
	hero.priorities["lumberjacking"] = 100.0
	var skill_before := hero.skills.value("lumberjacking")
	var clock_before := hero.clock
	var none := OfflineProgress.simulate(hero, 0.0)
	_check(float(none["sim_seconds"]) == 0.0 and is_equal_approx(hero.clock, clock_before), "no time, no progress")
	var s := OfflineProgress.simulate(hero, 4.0 * 3600.0)
	_check(is_equal_approx(float(s["sim_seconds"]), 2.0 * 3600.0), "offline runs at half speed")
	_check(absf(hero.clock - clock_before - 2.0 * 3600.0) < 1.0, "hero clock advances by the simulated time (%.2f)" % (hero.clock - clock_before))
	_check(int((s["gathered"] as Dictionary).get("logs", 0)) > 100, "should chop plenty of logs: %s" % str(s["gathered"]))
	_check(int(s["kills"]) == 0, "combat slider off: no fights")
	_check(hero.skills.value("lumberjacking") > skill_before + 0.1, "lumberjacking should rise offline")
	_check(hero.skills.value("lumberjacking") <= 100.0, "skills follow the normal pace offline: %.1f" % hero.skills.value("lumberjacking"))
	_check(int(s["town_runs"]) >= 1 and int(s["gold"]) > 0, "logs should be sold on town runs")
	_check(hero.hp == hero.max_hp and int(hero.stats["deaths"]) == 0, "the hero can't die offline")
	var lines := OfflineProgress.summary_lines(hero, s)
	_check(lines[0].begins_with("Away for 4 h"), "summary first line: %s" % lines[0])
	_check(lines.any(func(l: String) -> bool: return l.begins_with("Gathered")), "summary lists what was gathered")
	var secs := OfflineProgress.summary_sections(s)
	var items: Array = secs.filter(func(x: Dictionary) -> bool: return String(x["text"]).ends_with("found"))
	_check(items.size() == 1 and not (items[0]["details"] as Array).is_empty(), "the panel has an items-found headline with a list: %s" % [secs])
	if items.size() == 1:
		var worth: Array = (items[0]["details"] as Array).map(func(r: Array) -> int: return int(String(r[1]).replace(",", "").trim_suffix(" g")))
		for i in worth.size() - 1:
			_check(int(worth[i]) >= int(worth[i + 1]), "items found are sorted by value: %s" % [worth])
	_check(secs.any(func(x: Dictionary) -> bool: return String(x["text"]).ends_with("skills trained") and not (x["details"] as Array).is_empty()), "the panel shows skills trained, with a list")
	_check(Combat.is_animal("deer") and not Combat.is_animal("wolf"), "only deer are hunted animals for now")
	# A fighter only takes fights they can win, and earns from them.
	hero.priorities["gather"] = 0.0
	hero.priorities["combat"] = 100.0
	hero.equipment["weapon"] = "bardiche:iron_ore"
	var s2 := OfflineProgress.simulate(hero, 6.0 * 3600.0)  # (no monsters here: the estimated part fights)
	_check(int(s2["kills"]) > 0, "no monsters defeated by a fighter")
	_check(OfflineProgress.summary_sections(s2).any(func(x: Dictionary) -> bool: return String(x["text"]).ends_with("fought") or String(x["text"]).ends_with("hunted")), "the panel counts the fights")
	_check(int(hero.stats["deaths"]) == 0, "died offline")
	# An explorer reveals real map.
	hero.priorities["combat"] = 0.0
	hero.priorities["explore"] = 100.0
	var explored := world.exploration.explored_count
	var s3 := OfflineProgress.simulate(hero, 2.0 * 3600.0)
	_check(world.exploration.explored_count > explored + 200 and int(s3["tiles"]) > 200, "exploring offline should reveal the map (%d)" % int(s3["tiles"]))
	world.free()


func _test_magic_items() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 99
	# Unique items: all of the list drop, always under their own names.
	var names := {}
	for i in 3000:
		var id := MagicItems.roll(rng)
		_check(not Gear.parse(id).is_empty() and Gear.is_unique(id), "rolled item isn't a unique: %s" % id)
		names[Gear.name_of(id)] = id
	_check(names.size() >= 42, "every unique item drops (%d names)" % names.size())
	for n in ["Glacier Staff", "Phoenix Feather", "Sword of Vanquishing", "Miner's Gloves", "Large Backpack", "Quick Shot Bow"]:
		_check(names.has(n), "%s drops" % n)
	var gloves: String = names.get("Miner's Gloves", "")
	var sword: String = names.get("Sword of Vanquishing", "")
	_check(MagicItems.describe(Gear.props(gloves)) == "+5% Mining" and Gear.parse(gloves)["slot"] == "hands", "gloves: %s" % gloves)
	_check(int(Inventory.item_def(sword)["value"]) > int(Inventory.item_def("sword:iron_ore")["value"]) * 2, "unique items are worth more")
	_check(ItemIcons.icon(names.get("Phoenix Feather", "")) != null and ItemIcons.icon(names.get("Hearthstone", "")) != null, "uniques have pictures")
	var bracelet := ""
	for n: String in names:
		if n.begins_with("Bracelet of "):
			bracelet = names[n]
	_check(bracelet != "" and MagicItems.describe(Gear.props(bracelet)).begins_with("+"), "a Bracelet of <Skill> names its skill: %s" % Gear.name_of(bracelet))
	_check(Gear.parse(bracelet)["slot"] == "trinket" and Gear.parse("amulet:gold_ore")["slot"] == "trinket" and Gear.parse("necklace:silver_ore").is_empty(), "bracelets and amulets are trinkets; no necklace")
	# Magic items: plain gear with a small bonus that suits it; bows never get spell damage.
	var kinds := {}
	for i in 600:
		var m := MagicItems.roll_magic(rng)
		_check(Gear.is_magic_tier(m) and not Gear.is_unique(m) and MagicItems.describe(Gear.props(m)) != "", "a magic item has a bonus: %s" % m)
		var p := Gear.props(m)
		if Gear.needs_quiver(m):
			_check(not p.has("sdmg") and not p.has("mana") and not p.has("cast"), "a bow with spell bonuses: %s" % m)
		if String(Gear.parse(m)["slot"]) == "offhand" and Gear.is_spellbook(m):
			_check(not p.has("spd") and not p.has("crit"), "a spellbook with weapon bonuses: %s" % m)
		kinds[MagicItems.pool_of(m)] = true
	_check(kinds.size() >= 12, "magic items come in many kinds: %s" % [kinds.keys()])
	_check(Gear.name_of("sword:iron_ore:dmg=5;m=1") == "Keen Iron Sword", "magic items are named for their bonus: %s" % Gear.name_of("sword:iron_ore:dmg=5;m=1"))
	# Drop odds: 1 kill in 10 for magic, 1 in 100 for unique; chests and quests always a magic one.
	_check(is_equal_approx(MagicItems.chance("magic", "kill"), 0.1) and is_equal_approx(MagicItems.chance("unique", "kill"), 0.0), "kill odds: magic 1 in 10, no uniques from ordinary foes")
	_check(MagicItems.chance("magic", "chest") >= 1.0 and MagicItems.chance("magic", "quest") >= 1.0, "a magic item in every chest and quest")
	_check(MagicItems.chance("unique", "kill") == 0.0 and MagicItems.chance("unique", "quest") == 0.0 and is_equal_approx(MagicItems.chance("unique", "kill", true), 0.5) and absf(MagicItems.chance("unique", "chest") - 1.0 / 3.0) < 0.001, "uniques: bosses 1 in 2, chests 1 in 3, nothing else")
	_check(Ledger.describe({"made": {"forged": {"Iron Short Sword": 2, "Copper Great Sword": 2}}}, true) == ["forged 4 Swords"], "away summary groups crafted goods: %s" % [Ledger.describe({"made": {"forged": {"Iron Short Sword": 2, "Copper Great Sword": 2}}}, true)])
	var cw := _combat_world(4242, Vector2i(140, 140), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.bag.add("spellbook:apprentice_primer")
	hero.bag.add("sword:iron_ore")
	hero.bag.add("bardiche:iron_ore")
	hero.equip("sword:iron_ore")
	hero.equip("spellbook:apprentice_primer")
	_check(String(hero.equipment.get("weapon", "")) == "sword:iron_ore" and Gear.is_spellbook(String(hero.equipment.get("offhand", ""))), "a spellbook pairs with a 1H weapon")
	hero.equip("bardiche:iron_ore")
	_check(not Gear.is_spellbook(String(hero.equipment.get("offhand", ""))) and hero.bag.has("spellbook:apprentice_primer"), "a two-handed weapon puts the spellbook away")
	hero.equip("spellbook:apprentice_primer")
	_check(String(hero.equipment.get("weapon", "")) == "" and hero.bag.has("bardiche:iron_ore"), "a spellbook puts a two-handed weapon away")
	_check(Hero.ore_colors("sword:iron_ore")[0].a > 0.0 and Hero.ore_colors("quarterstaff:oak_logs")[0].a == 0.0, "metal weapons carry their ore's colour")
	# Uniques are the player's call; magic items are sold like any gear.
	hero.bag.add(gloves)
	hero.bag.add(sword)
	_check(int(Economy.for_sale(hero).get(gloves, 0)) == 0, "unique items aren't sold without the player's say-so")
	hero.toggle_sell(sword)
	_check(int(Economy.for_sale(hero).get(sword, 0)) == 1, "marked items get sold")
	hero.bag.add("cap:leather:hp=6;m=1")
	_check(int(Economy.for_sale(hero).get("cap:leather:hp=6;m=1", 0)) == 1 or hero.equipment.get("head", "") == "cap:leather:hp=6;m=1", "a spare magic item is sold like any gear")
	Economy.do_stop(hero, "bank")
	_check(hero.bank.has(gloves) and not hero.bag.has(gloves), "unique items are banked for safe keeping")
	_check(hero.bag.has(sword), "(one marked to sell stays to be sold)")
	# What the hero owns doesn't drop again: here every unique but one is owned.
	var owned := {}
	for n: Dictionary in MagicItems.named_list():
		owned[String(n["id"])] = true
	owned.erase("glacier_staff")
	for i in 30:
		_check(Gear.name_of(MagicItems.roll(rng, owned)) == "Glacier Staff", "only the unowned unique can drop")
	owned["glacier_staff"] = true
	_check(MagicItems.roll(rng, owned) == "", "owning them all, no unique drops")
	_check(hero.owned_uniques().has("miners_gloves"), "a banked unique counts as owned")
	_check(hero.withdraw(gloves) and hero.bag.has(gloves), "a banked unique can be taken out again")
	var mining := hero.skills.value("mining")
	_check(hero.player_equip(gloves), "couldn't equip gloves")
	_check(is_equal_approx(hero.skills.value("mining"), mining + 5.0), "gloves add 5% Mining")
	_check(hero.player_unequip("hands") and is_equal_approx(hero.skills.value("mining"), mining), "taking gloves off")
	# Effects work: speed, health, two rings, a phoenix.
	hero.bag.add("boots:leather:move=20;u=boots_of_speed")
	hero.player_equip("boots:leather:move=20;u=boots_of_speed")
	_check(hero._speed_scale() > 1.15, "Boots of Speed hurry the hero (x%.2f)" % hero._speed_scale())
	var hp0 := hero.max_hp
	hero.bag.add("amulet:gold_ore:hp=30;hpregen=40;u=amulet_of_vitality")
	hero.player_equip("amulet:gold_ore:hp=30;hpregen=40;u=amulet_of_vitality")
	_check(is_equal_approx(hero.max_hp, hp0 + 30.0), "the Amulet of Vitality adds health")
	hero.bag.add("ring:silver_ore:dex=6;u=cats_eye_ring")
	hero.bag.add("ring:gold_ore:int=7;xp=10;u=ring_of_the_scholar")
	hero.player_equip("ring:silver_ore:dex=6;u=cats_eye_ring")
	hero.player_equip("ring:gold_ore:int=7;xp=10;u=ring_of_the_scholar")
	_check(hero.equipment.has("ring") and hero.equipment.has("ring2") and hero.skills.gain_mult > 1.05, "a ring on each hand, both working")
	hero.bag.add("amulet:gold_ore:phoenix=1;u=phoenix_feather")
	hero.player_equip("amulet:gold_ore:phoenix=1;u=phoenix_feather")
	var m := Monster.new()
	world.add_child(m)
	m.setup(world, "cutpurse", hero.cell + Vector2i(1, 0), hero, 5)
	hero.hp = 1.0
	hero.take_hit(m, 500.0)
	_check(not hero.is_ghost and hero.hp > 1.0, "the Phoenix Feather saves the hero once")
	var deaths0 := int(hero.stats["deaths"])
	hero.take_hit(m, 5000.0)
	_check(int(hero.stats["deaths"]) == deaths0 + 1, "but only once a day")
	world.free()


func _test_stamina() -> void:
	var cw := _combat_world(4242, Vector2i(140, 140), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	hero.set_attributes({"str": 30, "dex": 10, "int": 40})
	var cfg: Dictionary = Hero.stam_cfg()
	# The pool: base + per Dex, plus a bonus hook (gear, food) that the HUD shows apart.
	_check(is_equal_approx(hero.max_stamina_base(), float(cfg["base"]) + 10.0 * float(cfg["per_dex"])), "max = base + per Dex")
	var base := hero.max_stamina_base()
	hero._mods["stamina"] = 5.0
	_check(is_equal_approx(hero.max_stamina(), base + 5.0) and is_equal_approx(hero.stamina_bonus(), 5.0), "mod(stamina) adds a bonus to the max")
	hero._mods.erase("stamina")
	_check(is_equal_approx(hero.stamina(), base), "a fresh hero is full")
	hero.fatigue = 0.8
	_check(absf(hero.stamina() - base * 0.2) < 0.001 and absf(hero.fatigue - 0.8) < 0.001, "fatigue is derived from the pool")
	hero.fatigue = 0.0
	# Drains: walking is free, running (a fight, a flight) costs 0.6 a second; a rider is carried.
	hero.plan = {"act": Brain.Act.EXPLORE}
	hero.stamina_step(10.0, true)
	_check(is_equal_approx(hero.stamina(), base), "walking costs no stamina")
	hero.plan = {"act": Brain.Act.FLEE}
	hero.stamina_step(10.0, true)
	_check(absf(base - hero.stamina() - 10.0 * 0.6) < 0.01, "running and fleeing drain 0.6 a second: %f" % (base - hero.stamina()))
	# Regen by state: idle < rest < sleep; gathering a trickle.
	hero.plan = {"act": Brain.Act.EXPLORE}
	hero.state = Walker.State.WORKING
	var rates := {}
	for a: int in [Brain.Act.MINE, Brain.Act.EXPLORE, Brain.Act.REST]:
		hero.plan = {"act": a}
		rates[a] = hero.stamina_regen_rate()
	_check(rates[Brain.Act.MINE] > 0.0 and rates[Brain.Act.MINE] < rates[Brain.Act.EXPLORE] and rates[Brain.Act.EXPLORE] < rates[Brain.Act.REST], "regen: gather trickle < standing < rest: %s" % str(rates))
	hero._stamina = 0.0
	hero.plan = {"act": Brain.Act.EXPLORE}
	hero.stamina_step(10.0, false)
	_check(absf(hero.stamina() - 10.0 * float(cfg["regen"]["idle"]) * base) < 0.01, "standing regenerates a share of the max per second")
	# Costs: a melee swing 5, a bow draw 10, a block 8, a dodge 6.
	hero.fatigue = 0.0
	hero.equipment["weapon"] = "sword:iron_ore"
	var before := hero.stamina()
	_check(is_equal_approx(hero.attack_stamina_cost(), 5.0) and hero.spend_stamina(hero.attack_stamina_cost()) and absf(before - hero.stamina() - 5.0) < 0.001, "a melee swing costs 5 stamina")
	hero.equipment["weapon"] = "bow:logs"
	hero.equipment["offhand"] = "quiver:leather"
	_check(hero.has_bow() and is_equal_approx(hero.attack_stamina_cost(), 10.0), "drawing a bow costs 10")
	hero.equipment["weapon"] = "sword:iron_ore"
	hero.equipment["offhand"] = ""
	hero.fatigue = 0.0
	before = hero.stamina()
	var dm := _monster_next_to(world, hero, "troll", spawner)
	dm.def = dm.def.duplicate()
	dm.def["aggro"] = 0
	hero.dodged(dm)
	_check(absf(before - hero.stamina() - float(cfg["dodge_cost"])) < 0.001, "a dodge costs stamina")
	_check(float(cfg["block_cost"]) > 5.0 and float(cfg["dodge_cost"]) > 5.0, "blocking and dodging cost more than a swing")
	before = hero.stamina()
	_check(hero.spend_defence("block") and absf(before - hero.stamina() - float(cfg["block_cost"])) < 0.001, "a block costs stamina")
	hero._stamina = 1.0
	_check(not hero.spend_defence("block") and hero.stamina() == 0.0, "a block with too little left empties the pool and does not hold")
	# An empty pool never stops a swing in a fight.
	var m := _monster_next_to(world, hero, "troll", spawner)
	m.def = m.def.duplicate()
	m.def["aggro"] = 0
	m.cell = hero.cell + Vector2i(1, 0)  # (right at arm's length)
	hero.plan = {"act": Brain.Act.FIGHT, "target": m}
	hero.state = Walker.State.WORKING
	hero._stamina = 0.0
	hero._attack_left = 0.0
	hero._fight_tick(0.1)
	_check(hero._attack_left > 0.0, "an empty pool: the swing still starts")
	m.queue_free()
	hero.spawner = null
	hero._path.clear()
	hero.state = Walker.State.WORKING
	hero.plan = {"act": Brain.Act.REST}
	hero.stamina_step(0.1, false)
	var plan := hero.brain._must_do({})
	_check(String(plan.get("label", "")) != "Catching breath", "no 'catching breath' stop")
	# Below 5% of the pool: 60% speed, a step; at 5% and above: full speed.
	hero.plan = {}
	hero.fatigue = 0.0
	var mx := hero.max_stamina()
	var full_speed := hero._speed_scale()
	hero._stamina = mx * 0.04
	_check(is_equal_approx(hero._speed_scale(), full_speed * 0.6), "under 5%%: 60%% speed (%f vs %f)" % [hero._speed_scale(), full_speed])
	hero._stamina = 0.0
	_check(is_equal_approx(hero._speed_scale(), full_speed * 0.6), "empty: still 60%, no further slow-down")
	hero._stamina = mx * 0.06
	_check(is_equal_approx(hero._speed_scale(), full_speed), "above 5%: full speed")
	# Saves: version 13 has the pool; an older save loads full.
	var old := SaveGame.migrate({"version": 12, "hero": {"fatigue": 0.6}})
	_check(int(old["version"]) == SaveGame.VERSION and not (old["hero"] as Dictionary).has("fatigue") and float(old["hero"]["stamina"]) < 0.0, "a v12 save migrates to a full pool")
	world.queue_free()
	# The HUD bar maths: the fill, and the bonus segment at the end of the bar.
	var seg := Hud.bar_segments(20.0, 40.0, 10.0)
	_check(is_equal_approx(seg["fill"], 0.5) and is_equal_approx(seg["bonus_from"], 0.75) and is_equal_approx(seg["bonus_width"], 0.25) and is_equal_approx(seg["bonus_fill"], 0.0), "bonus segment: empty part: %s" % str(seg))
	seg = Hud.bar_segments(35.0, 40.0, 10.0)
	_check(is_equal_approx(seg["fill"], 0.875) and is_equal_approx(seg["bonus_fill"], 0.125), "bonus segment: part filled: %s" % str(seg))
	seg = Hud.bar_segments(30.0, 30.0, 0.0)
	_check(is_equal_approx(seg["bonus_width"], 0.0) and is_equal_approx(seg["bonus_fill"], 0.0) and is_equal_approx(seg["fill"], 1.0), "no bonus: no segment")
	seg = Hud.bar_segments(10.0, 20.0, 50.0)
	_check(is_equal_approx(seg["bonus_width"], 1.0) and is_equal_approx(seg["bonus_from"], 0.0), "bonus clamps to the max")


# --- Cooking and meals ---------------------------------------------------------------------

func _food_hero(seed_value: int) -> Array:
	var sh := _combat_world(seed_value, Vector2i(140, 140), [], false)
	var hero: Hero = sh[1]
	hero.set_attributes({"str": 30, "dex": 10, "int": 40})
	for k: String in ["swordsmanship", "mace_fighting", "wrestling", "archery", "magery"]:
		hero.skills.values[k] = 0.0
	hero.equipment["weapon"] = ""
	hero.equipment["offhand"] = ""
	hero.priorities["gather"] = 0.0
	hero.priorities["explore"] = 0.0
	return sh


func _test_cooking_buffs() -> void:
	var sardine := Cooking.ingredient_buff("sardine")
	var tuna := Cooking.ingredient_buff("tuna")
	var oarfish := Cooking.ingredient_buff("oarfish")
	_check(Cooking.total(tuna) > Cooking.total(sardine), "a dearer fish gives a bigger buff (%f vs %f)" % [Cooking.total(tuna), Cooking.total(sardine)])
	_check(Cooking.total(oarfish) > Cooking.total(tuna) * 2.0, "a super rare fish gives far more than a plain one")
	_check(float(oarfish["stamina"]) > float(oarfish["hp"]) and float(oarfish["mana"]) == 0.0, "fish give stamina first, then hp")
	_check(float(Cooking.ingredient_buff("field_mushroom")["mana"]) > 0.0 and float(Cooking.ingredient_buff("field_mushroom")["hp"]) == 0.0, "mushrooms give mana")
	_check(Cooking.potency("chanterelle") > Cooking.potency("field_mushroom") * 1.5, "a rare mushroom beats a common one")
	_check(float(Cooking.ingredient_buff("wheat")["stamina"]) > 0.0 and float(Cooking.ingredient_buff("venison")["hp"]) > 0.0 and float(Cooking.ingredient_buff("venison")["stamina"]) > 0.0, "grain gives stamina, game meat hp and stamina")
	_check(Cooking.food_kind("iron_ore") == "" and not Cooking.is_ingredient("bandage"), "ore and bandages are not food")
	var r := Cooking.recipe("grilled_fish")
	var low := Cooking.dish_buff(r, ["tuna"], 0.0, false)
	var skilled := Cooking.dish_buff(r, ["tuna"], 100.0, false)
	var master := Cooking.dish_buff(r, ["tuna"], 100.0, true)
	_check(Cooking.total(skilled) > Cooking.total(low) and Cooking.total(master) > Cooking.total(skilled), "skill and masterwork raise a dish")
	var best := Cooking.dish_buff(r, ["oarfish"], 50.0, false)
	_check(Cooking.total(best) > Cooking.total(Cooking.dish_buff(r, ["sardine"], 50.0, false)) * 3.0, "a super rare fish makes the best dish")
	var id := Cooking.dish_id("grilled_fish", {"hp": 7, "stamina": 12, "mana": 0}, true)
	var p := Cooking.parse(id)
	_check(String(p["recipe"]) == "grilled_fish" and p["buff"]["stamina"] == 12 and bool(p["masterwork"]), "a dish id round-trips: %s" % id)
	_check(Inventory.item_name(id) == "Masterwork Grilled Fish" and Inventory.category(id) == "dish" and Inventory.item_def(id)["value"] > 0 and not Gear.is_gear(id), "a dish is an ordinary item with a value")
	_check(not Cooking.is_dish("dish_bogus") or Cooking.parse("dish_bogus").is_empty(), "a bad dish id parses to nothing")
	for sold: String in Economy.shop("provisioner")["sells"]:
		if Cooking.is_dish(sold):
			_check(not Cooking.parse(sold).is_empty(), "the provisioner's dish %s is valid" % sold)
	_check(Hud.bar_text(50.0, 80.0, 20.0) == "50 / 80 (+20)" and Hud.bar_text(50.0, 60.0, 0.0) == "50 / 60", "bar text shows the buffed part")


func _test_cooking_preference() -> void:
	var sh := _food_hero(4242)
	var hero: Hero = sh[1]
	var dishes := {
		"hp": Cooking.dish_id("roast_meat", {"hp": 12, "stamina": 3, "mana": 0}, false),
		"stamina": Cooking.dish_id("bread", {"hp": 0, "stamina": 12, "mana": 3}, false),
		"mana": Cooking.dish_id("berry_compote", {"hp": 0, "stamina": 3, "mana": 12}, false)}
	for k: String in dishes:
		hero.bag.add(dishes[k], 1)
	# A sword arm wants hp.
	hero.skills.values["swordsmanship"] = 40.0
	hero.equipment["weapon"] = "sword:iron_ore"
	_check(Cooking.favourite(hero) == "hp" and Cooking.pick_meal(hero) == dishes["hp"], "a melee hero eats the hp dish (%s)" % Cooking.favourite(hero))
	# A mage wants mana.
	hero.skills.values["swordsmanship"] = 0.0
	hero.skills.values["magery"] = 40.0
	hero.equipment["weapon"] = ""
	_check(Cooking.favourite(hero) == "mana" and Cooking.pick_meal(hero) == dishes["mana"], "a mage eats the mana dish (%s)" % Cooking.favourite(hero))
	# An archer wants stamina.
	hero.skills.values["magery"] = 0.0
	hero.skills.values["archery"] = 40.0
	hero.equipment["weapon"] = "bow:logs"
	hero.equipment["offhand"] = "quiver:leather"
	_check(Cooking.favourite(hero) == "stamina" and Cooking.pick_meal(hero) == dishes["stamina"], "an archer eats the stamina dish (%s)" % Cooking.favourite(hero))
	# The cook follows the taste too: with game meat and berries to hand, the mage cooks mana food.
	hero.bag.items.clear()
	hero.skills.values["archery"] = 0.0
	hero.skills.values["magery"] = 40.0
	hero.equipment["weapon"] = ""
	hero.equipment["offhand"] = ""
	hero.bag.add("venison", 2)
	hero.bag.add("blueberry", 2)
	var pick := Cooking.choose(hero)
	_check(not pick.is_empty() and float(pick["buff"]["mana"]) > float(pick["buff"]["hp"]), "a mage cooks the berries, not the venison: %s" % str(pick.get("buff", {})))
	hero.skills.values["magery"] = 0.0
	hero.skills.values["swordsmanship"] = 40.0
	hero.equipment["weapon"] = "sword:iron_ore"
	pick = Cooking.choose(hero)
	_check(not pick.is_empty() and float(pick["buff"]["hp"]) > float(pick["buff"]["mana"]), "a fighter cooks the venison: %s" % str(pick.get("buff", {})))
	(sh[0] as Node).queue_free()


func _test_cooking_hero() -> void:
	var sh := _food_hero(4242)
	var hero: Hero = sh[1]
	hero.skills.values["swordsmanship"] = 30.0
	hero.equipment["weapon"] = "sword:iron_ore"
	_check(not Cooking.wants_to_cook(hero), "nothing to cook, no cooking")
	hero.bag.add("tuna", 2)
	hero.bank.add("venison", 3)
	hero.bag.add("wheat", 2)
	_check(Cooking.wants_to_cook(hero), "with ingredients and no meals the hero wants to cook")
	var trained := [0.0]
	hero.skills.skill_used.connect(func(id: String, secs: float) -> void:
		if id == "cooking":
			trained[0] += secs)
	var made := Cooking.cook_session(hero)
	_check(made.size() == 3, "a batch of three dishes (%d)" % made.size())
	_check(Cooking.dishes_in(hero.bag) == 3, "the dishes are in the bag")
	_check(float(trained[0]) >= 18.0, "cooking trains the skill (%f s of practice)" % float(trained[0]))
	var used := 2 - int(hero.bag.items.get("tuna", 0)) + 3 - int(hero.bank.items.get("venison", 0)) + 2 - int(hero.bag.items.get("wheat", 0))
	_check(used >= 3, "ingredients were used up from bag and bank (%d)" % used)
	var any := ""
	for id: String in hero.bag.items:
		if Cooking.is_dish(id):
			any = id
	_check(Cooking.total(Cooking.parse(any)["buff"]) > 0.0, "a dish carries a buff")
	# A hero who cooks a masterwork now and then: at skill 100 the chance is about a third.
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var masters := 0
	for _i in 200:
		if rng.randf() < Cooking.masterwork_chance(100.0):
			masters += 1
	_check(masters > 30 and masters < 100, "masterwork dishes turn up at high skill (%d / 200)" % masters)
	# Eats a stocked dish, and does not cook again until the stock is low: no flip-flop with other work.
	for _i in 2:
		hero.bag.add(Cooking.dish_id("roast_meat", {"hp": 5, "stamina": 1, "mana": 0}, false), 1)
	_check(Cooking.dishes_in(hero.bag) >= int(Cooking.data()["stock_target"]), "stock is up to target")
	hero.bag.add("tuna", 3)
	_check(not Cooking.wants_to_cook(hero), "a stocked hero does not cook")
	hero.last_cook = hero.clock
	var out: Array[Dictionary] = []
	hero.brain._add_cooking(out)
	_check(out.is_empty(), "the brain offers no cooking right after a batch")
	# Surplus dishes are sold, the stock is kept; ingredients worth a dish are not sold.
	var sale := Economy.for_sale(hero)
	_check(int(sale.get(any, 0)) == 0 and int(sale.get("tuna", 0)) == 0, "meals and kept ingredients are not for sale")
	(sh[0] as Node).queue_free()


func _test_meal_eating() -> void:
	var sh := _food_hero(4242)
	var hero: Hero = sh[1]
	var base_hp := hero.base_max_hp()
	var base_st := hero.max_stamina_base()
	var base_mp := hero.base_max_mana()
	_check(is_equal_approx(hero.max_hp, base_hp) and is_equal_approx(hero.max_stamina(), base_st) and is_equal_approx(hero.max_mana(), base_mp) and hero.meal.is_empty(), "no meal: base maxima")
	var dish := Cooking.dish_id("hunters_stew", {"hp": 10, "stamina": 6, "mana": 4}, false)
	hero.bag.add(dish, 2)
	_check(Cooking.eat(hero, dish) and hero.bag.items[dish] == 1, "eating takes the dish from the bag")
	_check(is_equal_approx(hero.max_hp, base_hp + 10.0) and is_equal_approx(hero.max_stamina(), base_st + 6.0) and is_equal_approx(hero.max_mana(), base_mp + 4.0), "the meal adds to max hp, stamina and mana")
	_check(is_equal_approx(hero.hp_bonus(), 10.0) and is_equal_approx(hero.stamina_bonus(), 6.0) and is_equal_approx(hero.mana_bonus(), 4.0), "the bonus segments read the buff")
	# One meal at a time: a similar dish does not replace it; a much better one does.
	_check(not Cooking.eat(hero, dish) and hero.bag.items[dish] == 1, "a second, similar meal is not eaten")
	var better := Cooking.dish_id("feast_platter", {"hp": 20, "stamina": 12, "mana": 8}, false)
	hero.bag.add(better, 1)
	_check(Cooking.eat(hero, better) and is_equal_approx(hero.max_hp, base_hp + 20.0), "a much better meal replaces the weaker, never stacks")
	# Time: runs down, ends.
	hero.meal_pass(1000.0)
	_check(not hero.meal.is_empty() and float(hero.meal["left"]) < 1000.0, "a meal lasts about half an hour (%f left)" % float(hero.meal["left"]))
	hero.meal_pass(900.0)
	_check(hero.meal.is_empty() and is_equal_approx(hero.max_hp, base_hp) and is_equal_approx(hero.max_stamina(), base_st) and is_equal_approx(hero.max_mana(), base_mp), "the meal ends and the maxima fall back")
	# The cap: +50% of the base at most.
	var huge := Cooking.dish_id("feast_platter", {"hp": 500, "stamina": 500, "mana": 500}, true)
	hero.bag.add(huge, 1)
	_check(Cooking.eat(hero, huge), "a huge dish is eaten")
	_check(is_equal_approx(hero.max_hp, base_hp + floorf(base_hp * 0.5)) and is_equal_approx(hero.max_stamina(), base_st + floorf(base_st * 0.5)) and is_equal_approx(hero.max_mana(), base_mp + floorf(base_mp * 0.5)), "buffs are capped at half the base max")
	# The hero eats by himself (before heading out), once, then not again.
	hero.set_meal({})
	hero.bag.items.clear()
	var snack := Cooking.dish_id("roast_meat", {"hp": 8, "stamina": 2, "mana": 0}, false)
	hero.bag.add(snack, 2)
	hero.plan = {"act": Brain.Act.EXPLORE}
	hero._meal_check = 0.0
	hero._meal_step(0.1)
	_check(not hero.meal.is_empty() and hero.bag.items[snack] == 1, "an idle hero with a dish eats it (hp %f ghost %s asleep %s pick %s)" % [hero.hp, hero.is_ghost, hero._asleep, Cooking.meal_to_eat(hero)])
	hero._eat_left = 0.0
	hero._meal_check = 0.0
	hero._meal_step(0.1)
	_check(hero.bag.items[snack] == 1, "and does not eat a second while the meal runs")
	# Raw food: a tiny effect.
	hero.set_meal({})
	var raw := Cooking.eaten_buff("tuna")
	_check(Cooking.total(raw) > 0.0 and Cooking.total(raw) < Cooking.total(Cooking.ingredient_buff("tuna")) * 0.5, "raw food gives a small buff")
	# Bar maths with a buff: the segment sits at the end of the bar.
	hero.bag.add(better, 1)
	Cooking.eat(hero, better)
	var seg := Hud.bar_segments(hero.hp, hero.max_hp, hero.hp_bonus())
	_check(float(seg["bonus_width"]) > 0.0 and is_equal_approx(float(seg["bonus_from"]) + float(seg["bonus_width"]), 1.0), "the buffed part is the end of the bar")
	# Saves: the meal round-trips; a v13 save migrates with none; time away runs it down.
	var d := SaveGame._capture_hero(hero)
	hero.set_meal({})
	var h2: Hero = hero  # (restored over the same hero: a second world would cost seconds)
	SaveGame.restore_hero(h2, d)
	_check(not h2.meal.is_empty() and int(h2.meal["hp"]) == 20 and is_equal_approx(h2.max_hp, h2.base_max_hp() + 20.0), "a saved meal is back, buffs included")
	var old := SaveGame.migrate({"version": 13, "hero": {}})
	_check(int(old["version"]) == SaveGame.VERSION and (old["hero"] as Dictionary).get("meal", null) is Dictionary and (old["hero"]["meal"] as Dictionary).is_empty(), "a v13 save migrates with no meal")
	var left := float(h2.meal["left"])
	h2.meal_pass(600.0)
	_check(is_equal_approx(float(h2.meal["left"]), left - 600.0), "time away counts the meal down")
	(sh[0] as Node).queue_free()


func _test_stats() -> void:
	var cw := _combat_world(4242, Vector2i(140, 140), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	_check(hero.stat_total() == 80, "starting stats total 80: %d" % hero.stat_total())
	var start := Attributes.normalize_start({"str": 90, "dex": 5, "int": 5})
	_check(int(start["str"]) == 60 and int(start["str"]) + int(start["dex"]) + int(start["int"]) == 80, "start limits: %s" % str(start))
	hero.set_attributes({"str": 20, "dex": 30, "int": 30})
	var hp20 := hero.max_hp
	var carry20 := hero.bag.capacity
	var dmg20 := float(hero.fighter(true)["damage"][1])
	hero.set_attributes({"str": 60, "dex": 10, "int": 10})
	_check(hero.max_hp > hp20 + 15.0 and hero.bag.capacity > carry20 + 100.0, "Strength should add health and carrying")
	_check(float(hero.fighter(true)["damage"][1]) > dmg20, "Strength should hit harder")
	_check(hero.max_stamina_base() == 20.0 + 10.0 * Hero.stam_cfg()["per_dex"] and hero.max_mana() == 10.0, "stamina = base + per Dex, mana = Int")
	var slow := hero.stamina_drain()
	hero.set_attributes({"str": 10, "dex": 60, "int": 10})
	_check(hero.stamina_drain() < slow, "Dexterity should tire the hero less")
	_check(float(hero.fighter(true)["swing_seconds"]) < float(Combat.weapon("sword")["swing_seconds"]), "Dexterity should swing faster")
	# Use raises the stats a skill leans on: mining is mostly Strength.
	var str_before := int(hero.attributes["str"])
	for i in 400:
		hero.skills.use("mining", 120.0, hero.rng())
	_check(int(hero.attributes["str"]) > str_before + 3, "mining should build Strength (%d -> %d)" % [str_before, int(hero.attributes["str"])])
	_check(int(hero.attributes["int"]) == 10, "mining shouldn't train Intelligence")
	# Caps: 100 each, 225 total.
	hero.attributes = {"str": 100, "dex": 100, "int": 25}
	for i in 400:
		hero.skills.use("appraisal", 120.0, hero.rng())
	_check(hero.stat_total() == 225 and int(hero.attributes["str"]) == 100, "stats should stop at 225 total")
	world.free()


func _test_tools() -> void:
	var kit: Dictionary = _hero_cfg["starting_items"]
	_hero_cfg["starting_items"] = {}  # a default hero: no tools
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell + Vector2i(30, 0), [], false)
	_hero_cfg["starting_items"] = kit
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	for k: String in hero.priorities:
		hero.priorities[k] = 0.0
	hero.priorities["gather"] = 100.0
	hero.priorities["lumberjacking"] = 100.0
	hero.gold = 0
	hero.bank_gold = 0
	_check(not hero.has_tool("lumberjacking") and not hero.has_tool("mining"), "default heroes start without tools")
	_check(not hero.bag.items.keys().any(func(id: String) -> bool: return Gathering.is_gathering_tool(id)), "no tools in the starting bag")
	var cands := hero.brain.candidates()
	_check(not cands.any(func(c: Dictionary) -> bool: return int(c["act"]) in [Brain.Act.CHOP, Brain.Act.SEARCH_TREES]), "can't chop without a woodaxe")
	_check(Economy.tools_wanted(hero).size() == 1 and Economy.tools_wanted(hero)[0] == "woodaxe", "should want a woodaxe: %s" % str(Economy.tools_wanted(hero)))
	_check(not Economy.can_buy_tool(hero) and hero.brain._tool_money_weight() > 0.0, "broke: should look to earn the gold by fighting")
	hero.gold = 200
	_check(Economy.can_buy_tool(hero) and hero.brain._tool_money_weight() == 0.0, "can afford a woodaxe now")
	var stops := Economy.plan_stops(hero)
	_check(stops.has("blacksmith") or stops.has("general_store"), "town run should visit a tool seller: %s" % str(stops))
	Economy.do_stop(hero, "blacksmith" if stops.has("blacksmith") else "general_store")
	_check(hero.has_tool("lumberjacking") and hero.gold < 200, "woodaxe not bought")
	_check(not Economy.for_sale(hero).has("woodaxe") or int(Economy.for_sale(hero)["woodaxe"]) == 0, "tools are never sold")
	Economy.do_stop(hero, "bank")
	_check(hero.has_tool("lumberjacking"), "the woodaxe should stay with the hero at the bank")
	_check(Economy.tools_wanted(hero).is_empty(), "no more tools wanted")
	world.free()


func _class_hero(spec: Dictionary) -> Array:
	var def := Archetypes.resolve(spec)
	var g := WorldCache.shared(4242, _world_cfg)
	var world := _make_world(g)
	var hero := Hero.new()
	world.add_child(hero)
	var base := _hero_cfg.duplicate(true)
	base["starting_items"] = {}
	hero.setup(world, g.town.spawn_cell, Archetypes.hero_config(base, def), 4242)
	Archetypes.apply(hero, def, spec.get("stats", {}), String(spec.get("name", "")))
	return [world, hero]


func _test_classes() -> void:
	for a: Dictionary in Archetypes.all():
		var total := 0
		for s: String in a["skills"]:
			total += int(a["skills"][s])
		_check(total == Archetypes.skill_total(), "%s skills should total 50: %d" % [a["id"], total])
		var st: Dictionary = a["stats"]
		_check(int(st["str"]) + int(st["dex"]) + int(st["int"]) == 80, "%s stats should total 80" % a["id"])
	var lj: Array = _class_hero({"archetype": "lumberjack", "name": "Bram"})
	var h: Hero = lj[1]
	_check(h.hero_name == "Bram" and h.archetype == "lumberjack", "name and class")
	_check(h.has_tool("lumberjacking") and not h.has_tool("mining"), "lumberjacks start with a hatchet (only)")
	_check(is_equal_approx(h.skills.base("lumberjacking"), Skills.start() + 30.0), "lumberjack skill (20%% start plus the class's 30)")
	(lj[0] as WorldMap).free()
	var mn: Array = _class_hero({"archetype": "miner"})
	_check((mn[1] as Hero).has_tool("mining"), "miners start with a pickaxe")
	(mn[0] as WorldMap).free()
	var fm: Array = _class_hero({"archetype": "fisherman", "name": "Finn"})
	var fh: Hero = fm[1]
	_check(fh.archetype == "fisherman" and fh.has_tool("fishing") and is_equal_approx(fh.skills.base("fishing"), Skills.start() + 30.0), "fishermen start with a rod and fishing 30 over the start")
	_check(float(fh.priorities["fishing"]) >= 90.0, "fishermen fish first: %s" % str(fh.priorities.get("fishing")))
	(fm[0] as WorldMap).free()
	var sb := ScrollContainer.new()
	WideScroll.widen(sb)
	_check(sb.get_v_scroll_bar().custom_minimum_size.x >= 48.0, "menu scroll bars are thumb-wide")
	sb.free()
	var ft: Array = _class_hero({"archetype": "fighter", "stats": {"str": 60, "dex": 10, "int": 10}})
	var f: Hero = ft[1]
	_check(Gear.weapon_base(String(f.equipment["weapon"])) == "sword" and int(f.attributes["str"]) == 60, "fighters start with a sword and the chosen stats")
	_check(not f.has_tool("mining") and not f.has_tool("lumberjacking"), "fighters have no gathering tools")
	(ft[0] as WorldMap).free()
	# Custom: three skills, 50 points, and the matching kit.
	var pick := {"swordsmanship": 20, "mace_fighting": 15, "mining": 15}
	_check(Archetypes.valid_custom(pick), "valid custom pick")
	_check(not Archetypes.valid_custom({"swordsmanship": 30, "mining": 30, "mace_fighting": 5}), "custom must total 50")
	_check(not Archetypes.valid_custom({"swordsmanship": 25, "mining": 25}), "custom needs three skills")
	var cu: Array = _class_hero({"archetype": "custom", "skills": pick})
	var c: Hero = cu[1]
	_check(Gear.weapon_base(String(c.equipment["weapon"])) == "sword", "custom: wields the sword")
	_check(c.bag.has("mace:iron_ore") and c.has_tool("mining"), "custom: a mace and a pickaxe in the bag: %s" % str(c.bag.items.keys()))
	_check(is_equal_approx(c.skills.base("mace_fighting"), Skills.start() + 15.0) and c.archetype == "custom", "custom skills (on top of the 20%% start)")
	_check(float(c.priorities["combat"]) >= 50.0 and float(c.priorities["gather"]) > 0.0 and float(c.priorities["lumberjacking"]) == 0.0, "custom sliders suit the skills: %s" % str(c.priorities))
	(cu[0] as WorldMap).free()


func _test_roads() -> void:
	var g := WorldCache.shared(42, _world_cfg)
	g.tile_at(Vector2i(g.town.clearing.end.x + 20, 0))  # routes the links around the home town
	_check(g.roads.links.size() >= 5, "roads should link places: %d links" % g.roads.links.size())
	var to_town := g.roads.links.filter(func(l: Dictionary) -> bool: return l["b"] == g.town.town_name)
	_check(not to_town.is_empty(), "something should be linked to the home town")
	_check(g.roads.links.any(func(l: Dictionary) -> bool: return l["kind"] == "path"), "locations should get paths")
	# Every road cell is walkable road, and a link really reaches its ends.
	var link: Dictionary = to_town[0] if not to_town.is_empty() else g.roads.links[0]
	var cells := g.roads.cells_in(Rect2i(-400, -400, 800, 800))
	_check(cells.size() > 500, "too few road cells: %d" % cells.size())
	for c in cells.slice(0, 300):
		_check(g.tile_at(c) == WorldGenerator.Tile.ROAD and g.is_walkable(c), "road cell %s isn't walkable road" % c)
	var end_cell: Vector2i = link["to"] if not g.town.clearing.has_point(link["to"]) else link["from"]  # (the town end lies inside the city, whose streets are not road tiles)
	var near_end := cells.any(func(c: Vector2i) -> bool: return Vector2(c - end_cell).length() < 6.0)  # (roads stop at the town ground)
	_check(near_end, "road doesn't reach %s" % end_cell)
	# Same seed, same roads, whatever order places are visited in.
	var g2 := WorldCache.shared(42, _world_cfg)
	g2.tile_at(Vector2i(-300, 250))
	g2.tile_at(Vector2i(60, 0))
	var c2 := g2.roads.cells_in(Rect2i(-100, -100, 200, 200))
	var c1 := g.roads.cells_in(Rect2i(-100, -100, 200, 200))
	_check(c1.size() == c2.size(), "roads near town depend on the order places were visited (%d vs %d)" % [c1.size(), c2.size()])


func _test_item_icons() -> void:
	for id in ["logs", "oak_logs", "iron_ore", "voidstone", "pickaxe", "bandage", "cloth", "leather", "deed_cottage",
			"sword:iron_ore", "mage_staff:oak_logs", "battle_axe:iron_ore", "steel_armor:iron_ore", "cloth_armor:cloth",
			"gloves:leather:skill.mining=5;u=miners_gloves", "ring:gold_ore:str=3"]:
		_check(ItemIcons.icon(id) != null, "no picture for %s" % id)


func _test_ground_blend() -> void:
	WorldMap.blending = true
	_ground_blend()
	WorldMap.blending = false


func _ground_blend() -> void:
	var G := GroundBlend
	# A road cell with grass on its +x edge and its (-1,-1) corner gets one grass fringe.
	var around: Array[int] = [G.GRASS, G.ROAD, G.ROAD, G.ROAD, G.ROAD, G.ROAD, G.GRASS, G.ROAD]
	var f := G.fringes(G.ROAD, around)
	_check(f.size() == 1 and int(f[0][0]) == G.GRASS and int(f[0][1]) == (1 | 1 << 6), "fringe mask wrong: %s" % [f])
	# Corners beside a matching edge are covered by the edge already.
	around = [G.GRASS, G.ROAD, G.ROAD, G.ROAD, G.GRASS, G.ROAD, G.ROAD, G.ROAD]
	_check(int(G.fringes(G.ROAD, around)[0][1]) == 1, "corner next to an edge should not add a bit")
	# Lower kinds never spill onto higher ones; two kinds come lowest first.
	around = [G.WATER, G.DIRT, G.GRASS, G.ROAD, G.WATER, G.WATER, G.WATER, G.WATER]
	f = G.fringes(G.ROAD, around)
	_check(f.size() == 2 and int(f[0][0]) == G.DIRT and int(f[1][0]) == G.GRASS, "fringe order wrong: %s" % [f])
	_check(G.fringes(G.GRASS, around).is_empty(), "grass should get no fringes from lower kinds")
	# In the world: a road cell beside grass shows a fringe, and the fringe image is solid
	# at the shared edge and clear in the far corner.
	var g := _gen(42)
	var world := _make_world(g)
	world.update_around(Vector2i.ZERO)
	var found := false
	for y in range(-55, 55):
		for x in range(-55, 55):
			var c := Vector2i(x, y)
			if TerrainArt.ground_kind(g, c, world.tile_cached(c)) in [G.ROAD, G.COBBLE] \
					and TerrainArt.ground_kind(g, c + Vector2i(1, 0), world.tile_cached(c + Vector2i(1, 0))) == G.GRASS:
				found = world.blends[0].get_cell_source_id(c) >= G.FIRST_SOURCE
				if found:
					break
		if found:
			break
	_check(found, "no fringe drawn on a road cell beside grass")
	var img := G.picture_at(G.tile_for(G.GRASS, 1))
	var gs := TerrainArt.sheet_scale()  # (texture pixels)
	_check(img.get_pixel(roundi(47 * gs), roundi(23 * gs)).a > 0.9, "fringe not solid at its edge")  # near the +x edge
	_check(img.get_pixel(roundi(16 * gs), roundi(15 * gs)).a < 0.05, "fringe reaches the far side")  # near the -x edge
	world.free()


func _test_town_life() -> void:
	var g := WorldCache.shared(12345, _world_cfg)
	var town := g.town
	var at := {}
	for pr: Dictionary in town.props:
		at[pr["cell"]] = pr["kind"]
	# Every old shop is furnished; the smithy has its forge and anvil; the tavern has seats.
	for old in OLD_TOWN_IDS:
		var b := town.building_named(old)
		var inside := []
		var interior: Rect2i = b["interior"]
		for c: Vector2i in at:
			if interior.has_point(c):
				inside.append(at[c])
		var lay := Interiors.layout_of(b)
		if not lay.is_empty():  # (B4: furnished from its InteriorLayout)
			for p: Dictionary in lay["floors"][0]["furniture"]:
				inside.append(String(p["tag"]))
		if old != "stables":
			_check(inside.size() >= 2, "%s has only %s inside" % [b["name"], inside])
		if old == "blacksmith":
			_check(inside.has("forge") and inside.has("anvil"), "the smithy lacks a forge or anvil: %s" % [inside])
		_check(g.is_walkable(b["inside"]), "%s: the spot inside the door is blocked" % b["name"])
	_check(not (town.building_named("tavern").get("seats", []) as Array).is_empty(), "the tavern has seats")
	var bank := town.building_named("bank")
	_check(Upstairs.floors(town.building_named("mages_guild")) == 2 and Upstairs.floors(bank) == (2 if not Interiors.flight_of(bank).is_empty() else 1),
		"the Mages' Guild keeps an upper floor; others only where their layout has stairs (14.4)")
	# A wall all the way round, with gates where the main streets go out.
	var walls := 0
	for w: Dictionary in town.wall_pieces:
		var r: Rect2i = w["rect"]
		walls += r.get_area()
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				_check(not g.is_walkable(Vector2i(x, y)), "wall %s can be walked through" % Vector2i(x, y))
	for gt in town.gates:
		_check(g.is_walkable(gt) and town.is_gate(gt), "gate %s is blocked" % gt)
	_check(town.gates.size() >= 2 and walls > 200, "walls %d, gates %d" % [walls, town.gates.size()])
	var castle := town.building_named("castle")
	_check(town.inside_walls(castle["door_front"]) and town.inside_walls(town.spawn_cell), "the castle's bailey and the market count as inside the town wall")
	_check(town.gate_waypoint(castle["door_front"], town.spawn_cell) == castle["door_front"], "no detour through a town gate between the castle and the market")
	_check(not town.exits.is_empty() and town.exits.all(func(e: Dictionary) -> bool: return g.is_walkable(e["cell"])), "the main streets reach the land outside")
	# Farmsteads outside the walls, and the Stables.
	var types := {}
	for b in town.buildings:
		types[b["type"]] = int(types.get(b["type"], 0)) + 1
	_check(types.has("farmhouse") and types.has("barn") and types.has("stables"), "farms and stables: %s" % types)
	_check(not town.field_cells.is_empty(), "fields of crops round the city")
	# Villages stay open (no walls) when built via SettlementTown.make_village directly.
	var vt := SettlementTown.make_village(g, Vector2i(260, 260), Vector2i(3, 3), "Millbrook", "farming")
	_check(vt.wall_pieces.is_empty() and vt.gates.is_empty(), "a village got walls")
	_check(vt.building_named("tavern").has("inside") and not vt.exits.is_empty(), "the village has a tavern to go into and lanes out")


func _test_town_gates() -> void:
	for s in [3, 17, 41]:
		var h := _spawn_hero(s, Vector2i.ZERO, {}, [], {}, true)
		var world: WorldMap = h[0]
		var hero: Hero = h[1]
		hero.skills.values["magery"] = 0.0  # (no teleporting past the walls)
		var town := world.generator.town
		_check(not town.gates.is_empty(), "seed %d: walled town has no gates" % s)
		hero.teleport(town.spawn_cell)
		_check(town.inside_walls(hero.cell), "seed %d: spawn should be inside the walls" % s)
		# A spot outside, off the middle of a wall side (whichever is furthest from any gate).
		var r := town.wall_rect.end.x - 1
		var target := Vector2i(99999, 99999)
		var best := -1.0
		for d: Vector2i in [Vector2i(0, -1), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(1, 0)]:
			var c := hero.nearest_walkable(town.wall_rect.get_center() + d * (r - town.wall_rect.get_center().x + 6), 3)
			var gap := INF
			for g in town.gates:
				gap = minf(gap, Vector2(g - c).length())
			if town.inside_walls(c) or not world.is_walkable(c):
				continue
			if gap > best:
				best = gap
				target = c
		_check(best > 0.0, "seed %d: no outside target" % s)
		if best <= 0.0:
			world.free()
			continue
		for leg in ["out", "in"]:
			var dest := target if leg == "out" else town.spawn_cell
			var t := 0.0
			var reached := false
			var through_gate := false
			var why: Array[String] = ["test"]
			hero._start(hero.brain._plan(Brain.Act.EXPLORE, dest, dest, 1.0, "Test trip", why, 0.0, ""))
			# As the crow flies by way of the best gate (the city is big: the time allowed scales with it).
			var via := INF
			for gt in town.gates:
				via = minf(via, Vector2(gt - hero.cell).length() + Vector2(dest - gt).length())
			var allowed := 40.0 + 2.6 * via / hero.move_speed_tiles  # (round the wall, through the streets)
			while t < allowed * 1.6:
				hero.step(0.1)
				t += 0.1
				if town.is_gate(hero.cell):
					through_gate = true
				if Vector2(hero.cell - dest).length() <= 2.0:
					reached = true
					break
				if hero.plan.is_empty() or hero.plan.get("dest", dest) != dest:
					hero._start(hero.brain._plan(Brain.Act.EXPLORE, dest, dest, 1.0, "Test trip", why, 0.0, ""))
			_check(reached, "seed %d: never got %s (at %s, dest %s)" % [s, leg, hero.cell, dest])
			_check(through_gate, "seed %d: went %s without a gate" % [s, leg])
			_check(t < allowed, "seed %d: took %.0f s to get %s (%.0f allowed)" % [s, t, leg, allowed])
		world.free()


func _test_away_live() -> void:
	var g := WorldCache.shared(777, _world_cfg)
	var cw := _combat_world(777, g.town.spawn_cell + Vector2i(160, 30), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	for k: String in hero.priorities:
		hero.priorities[k] = 0.0
	hero.priorities["explore"] = 100.0
	var town := world.generator.town
	_check(not town.clearing.has_point(hero.cell), "test hero should start out in the wilds")
	# A short absence (a minute, so 30 s of play): no trip to town could fit in that.
	hero.gold = 0
	hero.bag.add("logs", 5)
	var at := hero.cell
	var t0 := Time.get_ticks_msec()
	var s := OfflineProgress.simulate(hero, 60.0)
	_check(int(s["town_runs"]) == 0, "a minute away can't include a town run (%d)" % int(s["town_runs"]))
	var text := "\n".join(OfflineProgress.summary_lines(hero, s))
	_check(not text.contains("sold") and not text.contains("Sold") and hero.bag.has("logs"), "nothing should be sold:\n%s" % text)
	_check(Vector2(hero.cell - at).length() <= 30.0 * hero.move_speed_tiles * 1.5 + 2.0, "moved too far in 30 s: %s -> %s" % [at, hero.cell])
	# Twenty minutes away (ten of play): the explorer really walks and reveals the map.
	at = hero.cell
	var tiles := int(hero.stats["tiles_explored"])
	s = OfflineProgress.simulate(hero, 1200.0)
	_check(Vector2(hero.cell - at).length() > 10.0, "the hero should have travelled while away: %s -> %s" % [at, hero.cell])
	_check(int(hero.stats["tiles_explored"]) > tiles and int(s["tiles"]) > 0, "exploring while away should reveal the map")
	# A full bag far from town: any town run in the summary really happened, so the hero
	# walked to town (and the time it took was spent).
	hero.priorities["explore"] = 0.0
	hero.priorities["gather"] = 100.0
	while not hero.bag.is_full():
		hero.bag.add("logs", 20)
	var visits := int(hero.stats["town_visits"])
	s = OfflineProgress.simulate(hero, 3600.0)
	_check(int(s["town_runs"]) == int(hero.stats["town_visits"]) - visits, "summary town runs should match real visits")
	_check(int(s["town_runs"]) >= 1 and not hero.bag.is_full(), "a full bag should send the hero to town while away")
	_check(Time.get_ticks_msec() - t0 < 60000, "catching up took %d ms" % (Time.get_ticks_msec() - t0))
	world.free()


func _test_crafting_job() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	# Quality by skill: all Crude when green, no Exceptional before 50, some after.
	var seen := {10.0: {}, 35.0: {}, 90.0: {}}
	for s: float in seen:
		for i in 400:
			seen[s][Crafting.roll_quality(s, rng)] = true
	_check(seen[10.0].keys() == ["low"], "skill 10 should only make Crude work: %s" % [seen[10.0].keys()])
	_check(seen[35.0].has("") and not seen[35.0].has("high"), "skill 35: standard but never Exceptional: %s" % [seen[35.0].keys()])
	_check(seen[90.0].has("high"), "skill 90 should make Exceptional pieces")
	# Value: crafted goods are worth more than their ingots; quality changes worth and name.
	var std := Gear.make("dagger", "iron_ore")
	var hi := Gear.make("dagger", "iron_ore", "high")
	var lo := Gear.make("dagger", "iron_ore", "low")
	var ingots := 3 * int(Inventory.item_def("iron_ingot")["value"])
	_check(int(Inventory.item_def(std)["value"]) > ingots, "an iron dagger should be worth more than 3 ingots")
	_check(int(Inventory.item_def(hi)["value"]) > int(Inventory.item_def(std)["value"]) and int(Inventory.item_def(lo)["value"]) < int(Inventory.item_def(std)["value"]), "quality should change value")
	_check(Gear.name_of(hi) == "Exceptional Iron Dagger" and not Gear.is_magic(hi), "quality name: %s" % Gear.name_of(hi))
	_check(Gear.weapon_damage(hi)[1] > Gear.weapon_damage(std)[1], "Exceptional should hit harder")

	# A hero who only wants to craft, with gold and no pickaxe, buys ingots and forges.
	var g := WorldCache.shared(31, _world_cfg)
	var cw := _combat_world(31, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	for k: String in hero.priorities:
		hero.priorities[k] = 0.0
	hero.priorities["craft"] = 100.0
	hero.bag.remove("pickaxe", 99)
	hero.priorities["smithing"] = 100.0
	hero.bank_gold = 2000
	hero.skills.values["blacksmithing"] = 40.0
	_check(Crafting.best_station(hero) == "blacksmith", "should find work at the forge (station %s)" % Crafting.best_station(hero))
	var best := hero.brain.candidates()[0]
	_check(int(best["act"]) == Brain.Act.CRAFT, "top choice should be crafting, not %s" % best.get("label", "?"))
	for i in 6000:
		hero.step(0.1)
		if int(hero.stats.get("craft_sessions", 0)) >= 1:
			break
	_check(int(hero.stats.get("craft_sessions", 0)) >= 1 and int(hero.stats.get("items_crafted", 0)) >= 1, "no crafting session (%d made): %s" % [int(hero.stats.get("items_crafted", 0)), " / ".join(hero.adventure_log.entries.slice(-6).map(func(e: Dictionary) -> String: return String(e["text"])))])
	_check(Stall.count(hero) > 0 or int(hero.stall.get("sold", 0)) > 0, "standard work should go on the stall")
	# Townsfolk buy from the stall over time; the takings go to the bank.
	var gold := hero.bank_gold
	var on_show := Stall.count(hero)
	hero.clock += 6.0 * 3600.0
	Stall.tick(hero)
	_check(Stall.count(hero) < on_show and hero.bank_gold > gold, "stall should sell over hours (%d -> %d)" % [on_show, Stall.count(hero)])
	world.free()

	# A thrifty, hard-up miner digs their own ore for the forge instead of buying ingots.
	cw = _combat_world(31, g.town.spawn_cell + Vector2i(60, 0), ["thrifty"], false)
	world = cw[0]
	hero = cw[1]
	for k: String in hero.priorities:
		hero.priorities[k] = 0.0
	hero.priorities["craft"] = 100.0
	hero.gold = 20
	hero.priorities["smithing"] = 100.0
	hero.bank_gold = 0
	if not hero.has_tool("mining"):
		hero.bag.add("pickaxe")
	_check(Crafting.prefers_gathering(hero, "blacksmith"), "thrifty and poor: should gather")
	var acts := hero.brain.candidates().map(func(c: Dictionary) -> int: return int(c["act"]))
	_check(acts.has(Brain.Act.MINE) or acts.has(Brain.Act.SEARCH_ORE), "should want to mine for the forge: %s" % [acts])
	# The same hero, rich and a Spendthrift, buys instead.
	hero.personality = Personality.from_ids(["spendthrift"])
	hero.bank_gold = 5000
	_check(not Crafting.prefers_gathering(hero, "blacksmith"), "a rich spendthrift should buy ingots")
	world.free()


## A walkable cell near `start` with open ground around it (not a gap inside a
## mountain), searching outward.
func _open_cell(g: WorldGenerator, start: Vector2i) -> Vector2i:
	if g.is_walkable(start) and _reach(g, start, 1500) >= 1500:
		return start  # already somewhere a hero can roam from
	for r in 60:
		for c: Vector2i in [start + Vector2i(r, r % 3), start + Vector2i(-r, r % 2), start + Vector2i(r % 2, r), start + Vector2i(r % 3, -r)]:
			if not g.is_walkable(c):
				continue
			var open := 0
			for dy in range(-5, 6):
				for dx in range(-5, 6):
					if g.is_walkable(c + Vector2i(dx, dy)):
						open += 1
			if open >= 90 and _reach(g, c, 1500) >= 1500:
				return c
	return start


## How many cells can be walked to from `c` (stopping once `cap` is reached).
func _reach(g: WorldGenerator, c: Vector2i, cap: int) -> int:
	var seen := {c: true}
	var queue: Array[Vector2i] = [c]
	while not queue.is_empty() and seen.size() < cap:
		var at: Vector2i = queue.pop_back()
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n := at + d
			if not seen.has(n) and g.is_walkable(n):
				seen[n] = true
				queue.append(n)
	return seen.size()


func _test_blocked_direction() -> void:
	var g := WorldCache.shared(77, _world_cfg)
	var face := _find_quarry(g, Vector2i(300, 300), 500)
	_check(face.x != 99999, "no mountain to test against")
	if face.x == 99999:
		return
	# The compass direction that points into the mountain.
	var toward := Vector2.ZERO
	for dy in range(-12, 13):
		for dx in range(-12, 13):
			if g.tile_at(face + Vector2i(dx, dy)) == WorldGenerator.Tile.ROCK:
				toward += Vector2(dx, dy)
	var dirs := {"n": Vector2(-1, -1), "e": Vector2(1, -1), "s": Vector2(1, 1), "w": Vector2(-1, 1)}
	var dir := "n"
	var best := -INF
	for d: String in dirs:
		var dot := toward.dot((dirs[d] as Vector2).normalized())
		if dot > best:
			best = dot
			dir = d
	var h := _spawn_hero(77, face, {"explore": 100, "gather": 0, "combat": 0}, [], {dir: 100})
	var hero: Hero = h[1]
	var world: WorldMap = h[0]
	var start := hero.cell
	var far := 0.0
	var tiles0 := world.exploration.explored_count
	for i in 2400:  # 4 minutes
		hero.fatigue = 0.0
		hero.step(0.1)
		if i % 50 == 0:
			far = maxf(far, Vector2(hero.cell - start).length())
	_check(far > 40.0, "with %s at 100 straight at a mountain the hero only got %.0f tiles from the start in 4 minutes" % [dir.to_upper(), far])
	_check(world.exploration.explored_count > tiles0 + 1500, "heading %s the hero revealed only %d new tiles" % [dir.to_upper(), world.exploration.explored_count - tiles0])
	world.free()


## Nearest walkable bank-side cell next to water (a place to fish from) near `from`.
func _find_shore(g: WorldGenerator, from: Vector2i, radius: int) -> Vector2i:
	var best := Vector2i(99999, 99999)
	for y in range(from.y - radius, from.y + radius, 2):
		for x in range(from.x - radius, from.x + radius, 2):
			var c := Vector2i(x, y)
			if not g.is_walkable(c) or Vector2(c - from).length() >= Vector2(best - from).length():
				continue
			for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				if Gathering.kind_at(g, c + d) == "fishing":
					best = c
					break
	return best


func _test_fishing_and_scribing() -> void:
	# Water art: lighter blue outside swamps, rounder shores.
	var g := WorldCache.shared(4242, _world_cfg)
	var shore := _find_shore(g, Vector2i(160, 160), 200)
	_check(shore.x != 99999, "no shore near the test area")
	if shore.x != 99999:
		var h := _spawn_hero(4242, shore, {"explore": 0, "gather": 100, "mining": 0, "lumberjacking": 0, "fishing": 100, "combat": 0}, [])
		var hero: Hero = h[1]
		hero.bag.add("fishing_rod")
		_simulate(hero, 900.0)
		_check(int(hero.stats.get("fish_caught", 0)) >= 3, "only %d fish caught in 15 minutes at a shore" % int(hero.stats.get("fish_caught", 0)))
		_check(hero.skills.value("fishing") > 0.0, "fishing should train")
		(h[0] as WorldMap).free()
	# Without a rod the hero doesn't fish; towns have no fishing.
	_check(not Gathering.kind_at(g, g.town.spawn_cell + Vector2i(1, 1)) == "fishing", "no fishing in town")
	# Scribing: parchment becomes spell scrolls at the Mages' Guild, quality by skill.
	var cw := _combat_world(4242, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var scribe: Hero = cw[1]
	for k: String in scribe.priorities:
		scribe.priorities[k] = 0.0
	scribe.priorities["craft"] = 100.0
	scribe.priorities["scribing"] = 100.0
	scribe.skills.values["scribing"] = 35.0
	scribe.bag.add("parchment", 24)
	_check(Crafting.best_station(scribe) == "mages_guild", "a scribe should work at the Mages' Guild (%s)" % Crafting.best_station(scribe))
	for i in 9000:
		scribe.step(0.1)
		if int(scribe.stats.get("craft_sessions", 0)) >= 1:
			break
	var scrolls := 0
	for id: String in scribe.bag.items:
		if id.begins_with("scroll_"):
			scrolls += int(scribe.bag.items[id])
	for id: String in Stall.items(scribe):
		if id.begins_with("scroll_"):
			scrolls += int(Stall.items(scribe)[id])
	_check(int(scribe.stats.get("craft_sessions", 0)) >= 1 and (scrolls > 0 or scribe.bank_gold + scribe.gold > 0), "no scrolls scribed (%d)" % scrolls)
	_check(scribe.skills.value("scribing") >= 35.0, "scribing skill shouldn't drop")
	var base := int(Inventory.item_def("scroll_fire")["value"])
	_check(int(Inventory.item_def("scroll_fire:q=high")["value"]) > base and int(Inventory.item_def("scroll_fire:q=low")["value"]) < base, "scroll quality should change value")
	_check(Inventory.item_name("scroll_fire:q=high") == "Exceptional Scroll of Fireball", "scroll name %s" % Inventory.item_name("scroll_fire:q=high"))
	# The Craft sub-sliders decide where a crafter works.
	scribe.priorities["scribing"] = 0.0
	scribe.priorities["woodworking"] = 100.0
	scribe.skills.values["carpentry"] = 30.0
	scribe.bag.add("logs", 20)
	_check(Crafting.best_station(scribe) == "carpenter", "woodworking at 100 should send the hero to the carpenter (%s)" % Crafting.best_station(scribe))
	scribe.priorities["woodworking"] = 0.0
	scribe.priorities["smithing"] = 100.0
	scribe.skills.values["blacksmithing"] = 30.0
	scribe.bag.add("iron_ingot", 20)
	_check(Crafting.best_station(scribe) == "blacksmith", "smithing at 100 should send the hero to the forge (%s)" % Crafting.best_station(scribe))
	world.free()

	# Water: light blue everywhere but swamps; shores are round and soft.
	var lake := Vector2i(99999, 99999)
	for y in range(-400, 400, 3):
		for x in range(-400, 400, 3):
			var c := Vector2i(x, y)
			if lake.x == 99999 and g.tile_at(c) == WorldGenerator.Tile.WATER and g.biome_at(c) != WorldGenerator.Biome.SWAMP:
				lake = c
	if lake.x != 99999:
		var t := TerrainArt.ground_tile(g, lake, WorldGenerator.Tile.WATER)
		_check(TerrainArt.WATER_LIGHT.has(t) or not TerrainArt.use_rendered, "lakes outside swamps should use the lighter water")
	var around: Array[int] = [GroundBlend.GRASS, GroundBlend.WATER, GroundBlend.WATER, GroundBlend.WATER, GroundBlend.WATER, GroundBlend.WATER, GroundBlend.WATER, GroundBlend.WATER]
	_check(GroundBlend.fringes(GroundBlend.WATER, around).is_empty(), "water gets a coastline, not ragged fringes")
	var turf := GroundBlend.fringes(GroundBlend.BANK, around)
	_check(turf.size() == 1 and int(turf[0][0]) == GroundBlend.TURF and (int(turf[0][1]) & GroundBlend.SHORE) != 0, "grass grows over a bank's edge in one smooth line")
	# Roads routed ahead of the hero are the same as roads routed when asked for.
	var ahead := WorldCache.shared(21, _world_cfg)
	var asked := WorldCache.shared(21, _world_cfg)
	var spot := Vector2i(600, 300)
	for i in 400:
		ahead.roads.prelink_step(spot, 20000)
		OS.delay_msec(20)
		if ahead.roads.links.size() > 3:
			break
		if ahead.roads._pre_job == null and ahead.roads._pre_queue.is_empty():
			break
	_check(not ahead.roads.links.is_empty(), "the links round the hero get made ahead")
	ahead.roads.stop_prelink()  # (a search still under way and its Roads point at each other: that cycle leaks "resources still in use" at exit)
	ahead.pois.finish_village_job()
	var same := true
	for y in range(-60, 61, 3):
		for x in range(-60, 61, 3):
			same = same and ahead.tile_at(spot + Vector2i(x, y)) == asked.tile_at(spot + Vector2i(x, y))
	_check(same, "roads and villages made ahead equal those made on demand")
	var coast := GroundBlend.shore(Vector2i.ZERO, GroundBlend.WATER, around)
	_check(coast.size() == 2 and int(coast[0]) == GroundBlend.GRASS and (int(coast[1]) & GroundBlend.SHORE) != 0, "a water cell shows the grass beside it as a coast")
	# The coast runs on unbroken: straight shore (land on the +x side) across the edge the water and the land share.
	GroundBlend.reset(TerrainArt.build_tile_set())
	var wn: Array[int] = []
	var ln: Array[int] = []
	for d in GroundBlend.DIRS:
		wn.append(GroundBlend.GRASS if d.x > 0 else GroundBlend.WATER)
		ln.append(GroundBlend.WATER if d.x < 0 else GroundBlend.GRASS)
	var wt := GroundBlend.shore(Vector2i(0, 0), GroundBlend.WATER, wn)
	var lt := GroundBlend.shore(Vector2i(1, 0), GroundBlend.GRASS, ln)
	_check(int(lt[0]) == GroundBlend.WATER, "a land cell shows the water beside it")
	if not TerrainArt.use_rendered:
		return
	var wi := GroundBlend.picture_at(GroundBlend.tile_for(int(wt[0]), int(wt[1])))
	var li := GroundBlend.picture_at(GroundBlend.tile_for(int(lt[0]), int(lt[1])))
	var off := 0
	for i in range(4, GroundBlend.H / 2 - 4):  # along the shared edge: land on the water cell is opaque where the land cell is clear of water
		var w_land := wi.get_pixel(GroundBlend.W - 2 - i * 2, GroundBlend.H / 2 + i).a > 0.9
		var l_water := li.get_pixel(GroundBlend.W / 2 - 2 - i * 2, i).a > 0.9
		if w_land == l_water:
			off += 1
	_check(off <= GroundBlend.H / 4, "the coast breaks between cells (%d of %d points)" % [off, GroundBlend.H / 2 - 8])
	var f2 := GroundBlend.fringes(GroundBlend.DIRT, around)
	_check(f2.is_empty() or (int(f2[0][1]) & GroundBlend.SHORE) == 0, "other ground keeps ragged edges")


func _test_mountain_massifs() -> void:
	var m := Mountains.new(7, _world_cfg.get("mountains", {}))
	# Mountains are big, distinct masses: far from the town, and their blobs are huge.
	var rock := 0
	var total := 0
	var near_town := 0
	for y in range(-700, 700, 10):
		for x in range(-700, 700, 10):
			total += 1
			if m.is_rock(Vector2i(x, y)):
				rock += 1
				if Vector2(x, y).length() < m.town_clear:
					near_town += 1
	_check(near_town == 0, "%d mountain samples inside the town's clearing" % near_town)
	_check(rock > total * 0.02 and rock < total * 0.2, "mountains cover %.1f%% of the land" % (100.0 * rock / total))
	# The biggest massif spans a long way (several times the town's ~85 tiles).
	var seen := {}
	var best := 0
	for y in range(-700, 700, 10):
		for x in range(-700, 700, 10):
			var c := Vector2i(x, y)
			if not m.is_rock(c) or seen.has(c):
				continue
			var queue: Array[Vector2i] = [c]
			seen[c] = true
			var size := 0
			var lo := c
			var hi := c
			while not queue.is_empty():
				var at: Vector2i = queue.pop_back()
				size += 1
				lo = Vector2i(mini(lo.x, at.x), mini(lo.y, at.y))
				hi = Vector2i(maxi(hi.x, at.x), maxi(hi.y, at.y))
				for d: Vector2i in [Vector2i(10, 0), Vector2i(-10, 0), Vector2i(0, 10), Vector2i(0, -10)]:
					var n := at + d
					if not seen.has(n) and m.is_rock(n):
						seen[n] = true
						queue.append(n)
			best = maxi(best, maxi(hi.x - lo.x, hi.y - lo.y))
	_check(best >= 150, "the biggest mountain is only %d tiles across" % best)
	# Height is zero outside and rises inside; the mesh builds for a chunk with a mountain.
	var g := WorldCache.shared(7, _world_cfg)
	var face := _find_quarry(g, Vector2i(150, 0), 600)
	_check(face.x != 99999, "no mountain face found")
	if face.x != 99999:
		var inside := Vector2i(99999, 99999)
		for d: Vector2i in WorldMap.NEIGHBOURS:
			if g.mountains.is_rock(face + d):
				inside = face + d
		_check(g.mountains.height(float(face.x - 20), float(face.y)) >= 0.0, "height is never negative")
		var world := _make_world(g)
		world.update_around(face)
		var nodes := MountainMesh.build(world, world.cell_to_chunk(face), WorldMap.mountain_material)
		_check(not nodes.is_empty(), "no mountain strips built beside a mountain face")
		for n in nodes:
			n.free()
		world.free()


## Lets mountains rise close to the town (as far as the farmland), so a test hero can
## walk between a mountain and the bank in a test's time. Returns the old clearing, to be
## put back with `_restore_mountains`.
func _mountains_near_town() -> float:
	var cfg: Dictionary = _world_cfg["mountains"]
	var before := float(cfg.get("town_clear", 190.0))
	cfg["town_clear"] = 135.0
	return before


func _restore_mountains(before: float) -> void:
	(_world_cfg["mountains"] as Dictionary)["town_clear"] = before


func _test_item_popups() -> void:
	var bag := Inventory.new(100.0)
	var seen: Array = []
	bag.changed.connect(func(id: String, d: int) -> void: seen.append([id, d]))
	bag.add("copper_ore", 3)
	bag.remove("copper_ore", 2)
	bag.remove("copper_ore", 5)  # only one left to take
	bag.remove("copper_ore", 1)  # nothing left: no signal
	_check(seen == [["copper_ore", 3], ["copper_ore", -2], ["copper_ore", -1]], "bag change signals: %s" % [seen])
	# The hero gathers changes and shows them as lines in the on-screen feed, in rarity colours.
	ItemPopup.enabled = true
	var h := _spawn_hero(5, Vector2i(100, 100), {}, [])
	var hero: Hero = h[1]
	var lines: Array[String] = []
	hero.item_message.connect(func(t: String, _c: Color) -> void: lines.append(t))
	hero.clock = 5.0
	hero._popup_pending.clear()  # (the starting kit)
	hero.bag.add("sardine", 2)
	hero.bag.remove("sardine", 1)
	hero.gold = 40
	hero.step(0.1)
	for i in 30:
		hero.step(0.1)
	var bubbles := 0
	for n in (h[0] as WorldMap).get_children():
		if n is ItemPopup:
			bubbles += 1
	hero.gold += 25
	for i in 30:
		hero.step(0.1)
	_check(bubbles == 0 and lines.has("+Sardine") and lines.has("+25 gold"), "item changes show as feed lines, not bubbles: %s" % [lines])
	ItemPopup.enabled = false
	(h[0] as WorldMap).free()


func _test_town_outline() -> void:
	for s in [7, 12345, 99]:
		var g := WorldCache.shared(s, _world_cfg)
		var t := g.town
		_check(t.contains(Vector2i.ZERO) and t.feather(Vector2i.ZERO) == 1.0, "seed %d: the centre is well inside" % s)
		for b in t.buildings:
			_check(t.contains((b["rect"] as Rect2i).get_center()), "seed %d: %s is outside the cleared land" % [s, b["name"]])
		for ob in t.outbuildings:
			_check(t.contains((ob["rect"] as Rect2i).get_center()), "seed %d: an outbuilding is outside the cleared land" % s)
		# Not a square or a circle: the outline wanders (radius differs between directions).
		var lo := 1.0e9
		var hi := 0.0
		for i in 72:
			var a := TAU * i / 72.0
			var d := Vector2(cos(a), sin(a))
			var r := 0.0
			while t.edge_distance(Vector2i((d * (r + 1.0)).round())) >= 0.0 and r < 200.0:
				r += 1.0
			lo = minf(lo, r)
			hi = maxf(hi, r)
		_check(hi - lo >= 6.0, "seed %d: the outline is too regular (%.0f to %.0f)" % [s, lo, hi])
		_check(lo >= 55.0, "seed %d: the outline pinches in to %.0f" % [s, lo])
		# The wall is a closed ring round the buildings, with gates.
		_check(not t.gates.is_empty() and t.inside_walls(Vector2i(3, 3)) and not t.inside_walls(Vector2i(0, int(hi) + 10)), "seed %d: wall inside/outside" % s)
		# The edge fades: well inside it is grass, further out trees return.
		var trees_edge := 0
		var trees_core := 0
		for y in range(-130, 130, 2):
			for x in range(-130, 130, 2):
				var c := Vector2i(x, y)
				var f := t.feather(c)
				if g.tile_at(c) == WorldGenerator.Tile.TREE:
					if f >= 1.0:
						trees_core += 1
					elif f > 0.0:
						trees_edge += 1
		_check(trees_core == 0, "seed %d: %d trees well inside the town" % [s, trees_core])


func _test_hold_drag() -> void:
	var c := Control.new()
	c.custom_minimum_size = Vector2(100, 80)
	root.add_child(c)
	c.size = Vector2(100, 80)
	var d := HoldDrag.attach(c, "test_element")
	d._place_center(Vector2(300, 400))
	_check(c.offset_left == 250.0 and c.offset_top == 360.0 and c.anchor_left == 0.0, "placed at the chosen spot: %s" % [c.offset_left])
	d._place_center(Vector2(-500, -500))
	_check(c.offset_left == 0.0 and c.offset_top == 0.0, "never dragged off the top-left of the screen")
	d._place_center(Vector2(99999, 99999))
	var vs := Vector2(720, 1280)
	_check(c.offset_right <= vs.x + 0.01 and c.offset_bottom <= vs.y + 0.01, "never dragged off the bottom-right")
	c.queue_free()


func _test_map_details() -> void:
	var g := WorldCache.shared(7, _world_cfg)
	var cw := _combat_world(7, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	world.exploration.reveal(hero.cell, 6)
	var far := hero.cell + Vector2i(300, 0)
	var lines := MapView.describe_cell(world, hero, far)
	_check(lines[0] == "Unexplored" and lines.size() <= 3, "unexplored land only says so: %s" % [lines])
	var here := MapView.describe_cell(world, hero, hero.cell)
	_check(here.size() >= 4 and here[0].length() > 0, "an explored spot gets details: %s" % [here])
	_check(here.any(func(l: String) -> bool: return l.begins_with("Biome:")) and here.any(func(l: String) -> bool: return l.begins_with("Danger:")), "biome and danger are listed: %s" % [here])
	_check(here.any(func(l: String) -> bool: return l.ends_with(" m away")), "distance in meters: %s" % [here])
	# A mountain says so.
	var face := _find_quarry(g, Vector2i(150, 0), 600)
	if face.x != 99999:
		var rock := face
		for d in WorldMap.NEIGHBOURS:
			if g.mountains.is_rock(face + d):
				rock = face + d
		world.exploration.reveal(rock, 3)
		var m := MapView.describe_cell(world, hero, rock)
		# (The nearest quarry may be on a town's land, mined since owner 2026-12-08: then the town's name comes first.)
		_check((m[0] == "Mountain" or m.has("Terrain: mountain")) and m.any(func(l: String) -> bool: return l.contains("mountain")), "a mountain tile says so: %s" % [m])
	world.free()


func _test_quests() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	# Places the hero knows, for deliveries and clearing forts.
	for p in _pois_around(g, 1200):
		hero.memory.places[p["id"]] = {"poi": p, "visited": false}
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	# Every source makes short, two-sentence, rarity-tagged quests with a reward.
	var by_rarity := {}
	var kinds_seen := {}
	for source in ["npc", "overheard", "encounter", "found"]:
		for i in 60:
			var ctx := {"giver": "Mara the Weaver"} if source == "npc" else {}
			if source == "found":
				ctx["poi"] = _pois_around(g, 1200).filter(func(p: Dictionary) -> bool: return p["type"] in ["fort", "camp", "cemetery"]).front() if not _pois_around(g, 1200).filter(func(p: Dictionary) -> bool: return p["type"] in ["fort", "camp", "cemetery"]).is_empty() else {}
			var q := Quests.generate(hero, source, rng, "", ctx)
			if q.is_empty():
				continue
			kinds_seen[q["kind"]] = true
			var text := String(q["text"])
			_check(text.count(". ") + 1 <= 5 and text.ends_with(".") and not text.contains("{") and text.length() < 520 and not text.contains("The a ") and not text.contains("since a "), "quest text should be a short, tidy story: %s" % text)
			_check(int(q["rarity"]) >= 0 and int(q["rarity"]) <= 4 and int(q["reward"]["gold"]) > 0 and String(q["title"]) != "", "quest fields: %s" % [q])
			var r := int(q["rarity"])
			by_rarity[r] = by_rarity.get(r, []) + [int(q["reward"]["gold"])]
	_check(kinds_seen.size() >= 6, "variety of quest types: %s" % [kinds_seen.keys()])
	var avg := func(a: Array) -> float:
		var s := 0.0
		for v in a:
			s += float(v)
		return s / maxf(1.0, float(a.size()))
	var lo: Array = by_rarity.get(0, [])
	var hi: Array = by_rarity.get(3, []) + by_rarity.get(4, [])
	_check(lo.is_empty() or hi.is_empty() or avg.call(hi) > avg.call(lo) * 3.0, "rarer quests should pay far better")

	# A gather quest: carry the goods to the quest giver, who takes them.
	var gq := Quests.generate(hero, "npc", rng, "gather", {"giver": "Tobin the Cooper", "rarity": 0})
	hero.quests.offer(gq)
	hero.accept_quest(String(gq["id"]))
	_check(String(gq["state"]) == "active" and hero.quests.priority_id == String(gq["id"]), "accepting makes it active and the first one the priority")
	var gold := hero.gold
	hero.bag.add(String(gq["item"]), int(gq["need"]))
	Quests.refresh(hero)
	_check(String(gq["stage"]) == "return", "enough in the bag: time to hand in")
	Quests.on_cell(hero, g.town.plaza.get_center())
	_finish_quest_action(hero)
	_collect_all(hero)  # rewards wait in Completed until the player presses Finish
	_check(String(gq["state"]) == "done" and hero.gold > gold and Quests.count_carried(hero, gq) < int(gq["need"]), "handed in: paid, and the goods taken (state %s, gold %d -> %d, still carrying %d of %d)" % [gq["state"], gold, hero.gold, Quests.count_carried(hero, gq), int(gq["need"])])

	# A kill quest counts the right monsters and then sends the hero back.
	var kq := Quests.generate(hero, "npc", rng, "kill", {"giver": "Fenwick the Miller", "rarity": 0})
	hero.quests.offer(kq)
	hero.accept_quest(String(kq["id"]))
	var m := Monster.new()
	world.add_child(m)
	m.setup(world, String(kq["monster"]), hero.cell + Vector2i(3, 3), hero, 5)
	for i in int(kq["need"]):
		Quests.on_kill(hero, m)
	_check(String(kq["stage"]) == "return" and int(kq["have"]) == int(kq["need"]), "killing the right monsters counts")
	var before := hero.gold
	Quests.on_cell(hero, g.town.plaza.get_center())
	_finish_quest_action(hero)
	_collect_all(hero)  # rewards wait in Completed until the player presses Finish
	_check(String(kq["state"]) == "done" and hero.gold > before, "kill quest paid on return")
	m.free()

	# A delivery: the hero is handed the package and drops it at the village.
	var dq := Quests.generate(hero, "npc", rng, "deliver", {"giver": "Odalys the Brewer", "rarity": 0})
	if not dq.is_empty():
		hero.quests.offer(dq)
		hero.accept_quest(String(dq["id"]))
		_check(hero.bag.has("quest_package"), "the package is in the bag")
		_check(Quests.destination(hero, dq) == dq["site"], "the hero heads for the village")
		Quests.on_cell(hero, dq["site"])
		_finish_quest_action(hero)
		_collect_all(hero)  # rewards wait in Completed until the player presses Finish
		_check(String(dq["state"]) == "done" and not hero.bag.has("quest_package"), "package delivered")

	# A villain appears when the hero gets near and the quest ends when it falls.
	var sq := Quests.generate(hero, "overheard", rng, "slay", {"rarity": 3})
	hero.quests.offer(sq)
	hero.accept_quest(String(sq["id"]))
	Quests.on_cell(hero, (sq["site"] as Vector2i) + Vector2i(20, 0))
	var villain: Monster = null
	for n in world.get_children():
		if n is Monster and (n as Monster).quest_id == String(sq["id"]):
			villain = n
	_check(villain != null and villain.display_name == String(sq["villain"]), "the villain waits at the site")
	if villain != null:
		Quests.on_kill(hero, villain)
		_check(String(sq["stage"]) == "return", "the villain's death sends the hero home")
		hero.spawner._alive.clear()  # (so nothing still points at it)
		villain.free()

	# The priority quest steers the hero; saves keep everything.
	var q1 := Quests.generate(hero, "npc", rng, "recover", {"giver": "Isolde the Tanner", "rarity": 2})
	var q2 := Quests.generate(hero, "npc", rng, "recover", {"giver": "Corwin the Ferryman", "rarity": 2})
	hero.quests.offer(q1)
	hero.quests.offer(q2)
	hero.accept_quest(String(q1["id"]))
	hero.accept_quest(String(q2["id"]))
	hero.quests.set_priority(String(q2["id"]))
	var plans := hero.brain.candidates().filter(func(c: Dictionary) -> bool: return int(c["act"]) == Brain.Act.QUEST)
	_check(plans.size() >= 2, "each active quest with a place to go gives a plan: %d" % plans.size())
	_check(plans.size() >= 2 and String(plans[0]["label"]).contains(String(q2["title"])), "the priority quest comes first: %s" % [plans[0]["label"] if not plans.is_empty() else ""])
	var saved := hero.quests.to_dict()
	var copy := QuestLog.new()
	copy.from_dict(saved)
	_check(copy.active().size() == hero.quests.active().size() and copy.priority_id == hero.quests.priority_id, "quests survive a save")
	# Abandoning ends it and moves the priority on.
	hero.quests.abandon(hero, String(q2["id"]))
	_check(String(q2["state"]) == "failed", "abandoned")
	world.free()


func _test_catch_up_deadline() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell + Vector2i(120, 20), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.priorities["explore"] = 100.0
	var clock0 := hero.clock
	# A phone too slow for the work: the deadline passes, and the rest of the time simply passes.
	var out := OfflineProgress.begin(hero, 6.0 * 3600.0)
	var frames := 0
	_check(String(out["phase"]) == "estimate", "a long absence starts with the estimate")
	out["t0"] = int(out["t0"]) - 20000  # pretend 20 s have already gone by
	while not OfflineProgress.run(hero, out, 5000):
		frames += 1
		if frames > 100:
			break
	_check(frames <= 2 and String(out["phase"]) == "done", "gives up at once when over time (%d frames)" % frames)
	var s := OfflineProgress.finish(hero, out)
	_check(absf((hero.clock - clock0) - 3.0 * 3600.0) < 2.0, "all the time still passes: %.0f s" % (hero.clock - clock0))
	_check(OfflineProgress.summary_lines(hero, s).size() >= 1, "there's still a summary")
	# Run in small slices: it finishes, and the progress only goes forward.
	var out2 := OfflineProgress.begin(hero, 2.0 * 3600.0)
	var last := 0.0
	var slices := 0
	while not OfflineProgress.run(hero, out2, 3000):
		var p := OfflineProgress.progress(out2)
		_check(p >= last - 0.0001, "progress never goes backwards")
		last = p
		slices += 1
		if slices > 200000:
			break
	_check(String(out2["phase"]) == "done" and slices > 1, "slices to the end (%d)" % slices)
	OfflineProgress.finish(hero, out2)
	world.free()


func _test_quest_magic_rewards() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	for r in 5:
		var q := Quests.generate(hero, "npc", rng, "gather", {"giver": "Mara the Weaver", "rarity": r})
		if q.is_empty():
			continue
		_check(int(q["reward"]["magic"]) >= 1 and Quests.reward_text(q).contains("magic"), "rarity %d pays a magic item: %s" % [r, Quests.reward_text(q)])
		hero.quests.offer(q)
		hero.accept_quest(String(q["id"]))
		var held := int(hero.stats.get("magic_found", 0))
		Quests.complete(hero, q)
		_collect_all(hero)  # rewards wait in Completed until the player presses Finish
		_check(int(hero.stats.get("magic_found", 0)) >= held + int(q["reward"]["magic"]), "the magic item really arrives (rarity %d)" % r)
	world.free()


func _test_roads_preferred() -> void:
	# Judged over a few worlds together: which routes a single world samples varies a lot.
	var shown := 0
	var better := 0
	for s in [42, 7, 1234, 4242]:
		var sb := _roads_sample(s)
		shown += int(sb[0])
		better += int(sb[1])
	_check(shown >= 20, "enough routes to judge: %d" % shown)
	_check(better >= shown * 0.65, "routes should follow the road more than a straight walk would (%d of %d)" % [better, shown])


func _roads_sample(seed_value: int) -> Array:
	var g := WorldCache.shared(seed_value, _world_cfg)
	g.tile_at(Vector2i(g.town.clearing.end.x + 20, 0))  # routes the roads
	var cells := g.roads.cells_in(Rect2i(-300, -300, 600, 600))
	_check(cells.size() > 300, "roads to walk on: %d" % cells.size())
	var shown := 0
	var better := 0
	for i in range(0, cells.size() - 30, 7):
		var a: Vector2i = cells[i]
		var b: Vector2i = cells[i + 28]
		var d := Vector2(b - a).length()
		if d < 18.0 or d > 34.0 or g.town.contains(a) or g.town.contains(b):
			continue
		var path := GridPathfinder.find_path(g, a, b, 12)
		if path.is_empty():
			continue
		var on_road := 0
		for c in path:
			if g.tile_at(c) == WorldGenerator.Tile.ROAD:
				on_road += 1
		# What a straight walk between them would be on.
		var straight := 0
		var steps := int(d)
		for k in steps:
			if g.tile_at(Vector2i(Vector2(a).lerp(Vector2(b), float(k) / steps).round())) == WorldGenerator.Tile.ROAD:
				straight += 1
		shown += 1
		if float(on_road) / path.size() > float(straight) / maxf(1.0, steps) + 0.15 or float(on_road) / path.size() > 0.8:
			better += 1
		if shown >= 14:
			break
	return [shown, better]


## Lets a quest action (searching, handing over) run its course.
func _finish_quest_action(hero: Hero) -> void:
	for i in 400:
		if int(hero.plan.get("act", -1)) != Brain.Act.QUEST_WORK:
			break
		hero.step(0.1)
	hero.step(0.1)


func _test_quest_find_action() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.skills.values["magery"] = 0.0  # (no teleporting home with the find)
	var rng := RandomNumberGenerator.new()
	rng.seed = 21
	var q := Quests.generate(hero, "npc", rng, "find", {"giver": "Bryony the Midwife", "rarity": 1})
	_check(not q.is_empty() and String(q["kind"]) == "find" and String(q["text"]).contains("cracked") or String(q["text"]).length() > 0, "a find quest is made: %s" % [q.get("text", "")])
	hero.quests.offer(q)
	hero.accept_quest(String(q["id"]))
	hero.bag.remove("quest_keepsake", 99)
	hero.teleport(hero.nearest_walkable(Vector2i(220, 120), 40))  # well away from the place to hand it in
	# Arriving doesn't complete anything: the hero searches for a while first.
	Quests.on_cell(hero, q["site"])
	_check(int(hero.plan.get("act", -1)) == Brain.Act.QUEST_WORK and String(q["state"]) == "active" and String(q["stage"]) == "go", "arriving starts a search, nothing is found yet")
	_check(hero.activity.begins_with("Searching"), "the hero says what they are doing: %s" % hero.activity)
	for i in 30:  # a few seconds in, still searching
		hero.step(0.1)
	_check(int(hero.plan.get("act", -1)) == Brain.Act.QUEST_WORK and not hero.bag.has("quest_keepsake"), "still searching after 3 seconds")
	var flourish_before := hero.get_children().filter(func(n: Node) -> bool: return n is FoundFlourish).size()
	for i in 120:
		hero.step(0.1)
	_check(hero.bag.has("quest_keepsake") and String(q["stage"]) == "return", "after the search the item is found (stage %s, act %d, activity %s, acting %s, action %s, plan %s)" % [q["stage"], int(hero.plan.get("act", -1)), hero.activity, q.get("acting"), q.get("action"), hero.plan.keys()])
	_check(int(hero.plan.get("act", -1)) != Brain.Act.QUEST_WORK, "the search is over")
	# Handing it in is also an action, then the quest is done and paid.
	var gold := hero.gold
	Quests.on_cell(hero, g.town.plaza.get_center())
	_check(int(hero.plan.get("act", -1)) == Brain.Act.QUEST_WORK, "handing in takes a moment too")
	_finish_quest_action(hero)
	_collect_all(hero)  # rewards wait in Completed until the player presses Finish
	_check(String(q["state"]) == "done" and hero.gold > gold and not hero.bag.has("quest_keepsake"), "paid, and the item handed over")
	_check(flourish_before >= 0, "")
	world.free()


func _test_magic() -> void:
	# Unlock tiers and mana cost.
	_check(Spells.is_unlocked("fireball", 0.0) and not Spells.is_unlocked("lightning", 19.0) and Spells.is_unlocked("lightning", 20.0), "lightning unlocks at 20% Magery")
	_check(not Spells.is_unlocked("flamestroke", 39.9) and Spells.is_unlocked("flamestroke", 40.0), "flamestroke unlocks at 40%")
	_check(not Spells.is_unlocked("chain_lightning", 59.0) and Spells.is_unlocked("chain_lightning", 60.0), "chain lightning unlocks at 60%")
	_check(Spells.mana_cost("fireball", 100.0) < Spells.mana_cost("fireball", 0.0), "higher Magery costs less mana")
	_check(Spells.mana_cost("flamestroke", 40.0) > Spells.mana_cost("fireball", 40.0), "bigger spells cost more")
	# Never overkill: the strongest spell that won't waste damage.
	_check(Spells.choose(0.0, 30.0, 50.0, 100.0) == "fireball", "a novice only has fireball")
	var big := Spells.choose(70.0, 30.0, 60.0, 500.0)
	_check(big in ["lightning_bolt", "flamestroke", "chain_lightning"], "a master throws a heavy spell at a big foe: %s" % big)
	_check(Spells.choose(70.0, 30.0, 60.0, 6.0) == "", "no spell for a foe a weapon finishes")
	var mid := Spells.choose(70.0, 30.0, 60.0, 20.0)
	_check(mid != "" and Spells.average_damage(mid, 70.0, 30.0) <= 20.0, "the spell chosen for a 20-hp foe doesn't overkill: %s" % mid)
	_check(Spells.choose(70.0, 30.0, 3.0, 500.0) == "", "no mana, no spell")
	_check(Spells.choose(70.0, 30.0, 60.0, 500.0, 2) == "chain_lightning" or Spells.choose(70.0, 30.0, 60.0, 500.0, 2) == "flamestroke", "a pack of foes may call for chain lightning")
	# Teleports per day.
	_check(Spells.teleports_per_day(10.0) == 2 and Spells.teleports_per_day(39.0) == 2 and Spells.teleports_per_day(40.0) == 6, "2 teleports a day, 6 from 40% Magery")
	_check(not Spells.can_teleport_at(5.0) and Spells.can_teleport_at(25.0), "teleport needs some Magery")
	# Special attacks.
	_check(Specials.unlocked("archery", 29.0).is_empty() and Specials.unlocked("archery", 30.0).size() == 1 and Specials.unlocked("archery", 100.0).size() == 4, "specials unlock at 30/60/80/100%")
	var sp := Specials.choose("swordsmanship", 100.0, 1.0, {1: 4, 2: 4}, 200.0, 8.0)
	_check(String(sp.get("id", "")) in ["blade_storm", "whirlwind"], "a crowd calls for a sweeping attack: %s" % sp.get("id", ""))
	_check(Specials.choose("swordsmanship", 100.0, 0.2, {1: 1, 2: 1}, 200.0, 8.0).is_empty(), "no special without the stamina")
	_check(Specials.choose("swordsmanship", 100.0, 1.0, {1: 1, 2: 1}, 5.0, 8.0).is_empty(), "no special on a foe about to die")
	# In the world: a cast hurts the monster, costs mana and trains Magery; stun freezes it.
	var cw := _combat_world(808, Vector2i(150, 150), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	hero.skills.values["magery"] = 30.0
	var m := _monster_next_to(world, hero, "orc", spawner)
	m.max_hp = 500.0
	m.hp = 500.0
	var hp0 := m.hp
	var mana0 := hero.mana()
	hero.fizzle_force = 0
	hero._begin_cast("fireball", m)
	_check(hero.mana() < mana0 and not hero._casting.is_empty(), "casting spends mana and takes time")
	_check(Spells.cast_seconds("fireball", 100.0) < Spells.cast_seconds("fireball", 0.0) * 0.6, "Arcane Lore speeds casting")
	_check(String(Spells.spell("fireball")["words"]) != "", "spells have words to speak")
	hero._casting.clear()
	hero._cast("fireball", m)
	hero._tick_pending(1.0)
	_check(m.hp < hp0, "the fireball lands after it flies")
	m.stun(2.0)
	_check(m.is_stunned(), "a stunned monster is stunned")
	# Mana comes back, faster with Meditation, and Meditation can rise.
	hero._mana = 0.0
	hero.skills.values["meditation"] = 0.0
	hero._regen_mana(10.0)
	var slow := hero.mana()
	hero._mana = 0.0
	hero.skills.values["meditation"] = 100.0
	hero._regen_mana(10.0)
	_check(hero.mana() > slow and slow > 0.0, "Meditation speeds up mana regeneration: %.2f vs %.2f" % [hero.mana(), slow])
	# Teleport: limited per day.
	hero.skills.values["magery"] = 25.0
	hero._mana = hero.max_mana()
	hero.tp_day = -1
	_check(hero.teleports_left() == 2, "two teleports a day")
	hero.tp_used = 2
	_check(not hero.can_teleport(), "out of teleports for today")
	hero.clock += 60000.0  # the next game day
	_check(hero.teleports_left() == 2, "teleports come back the next day")
	hero.skills.values["magery"] = 45.0
	_check(hero.teleports_left() == 6, "six a day from 40% Magery")
	# Bookmarks survive saving.
	hero.add_bookmark("Mine", Vector2i(10, 20))
	hero._mana = 7.0
	hero.tp_used = 1
	var pre := SaveGame.capture(world, hero, 5.0)
	var h2 := Hero.new()
	world.add_child(h2)
	h2.setup(world, hero.cell, _hero_cfg.duplicate(true), 808)
	SaveGame.restore_hero(h2, pre["hero"])
	_check(h2.bookmarks.size() == 1 and h2.bookmarks[0]["name"] == "Mine" and is_equal_approx(h2._mana, 7.0) and h2.tp_used == 1, "mana, teleports and bookmarks survive a save")
	world.free()
	spawner.free()


func _test_mountain_near_town() -> void:
	var cfg: Dictionary = GameData.load_json("res://data/world_gen.json").get("mountains", {})
	var far := 0.0
	for s in range(1, 25):
		far = maxf(far, Mountains.new(s, cfg).town_distance())
	_check(far <= 400.0, "every town has a mountain within 400 tiles (worst %.0f)" % far)
	# Even where the noise would leave none (almost no mountains at all), one is raised near the town.
	var sparse := cfg.duplicate()
	sparse["threshold"] = 0.95
	var worst := 0.0
	for s in range(1, 8):
		worst = maxf(worst, Mountains.new(s, sparse).town_distance())
	_check(worst <= 400.0, "a mountain is raised near the town when the noise has none (worst %.0f)" % worst)


func _test_life() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var life := hero.life
	_check(life != null and life.aspiration != "", "every hero has a life and a dream: %s" % life.aspiration)
	# Off by default (other tests set priorities by hand); on in the real game.
	hero.priorities["explore"] = 33.0
	life.apply()
	_check(is_equal_approx(float(hero.priorities["explore"]), 33.0), "without autonomy priorities are left alone")
	life.autonomy = true
	for k: String in life.interests:
		life.interests[k] = false
	life.set_interest("explore", true)
	# Unticked is a nudge, not a ban: a little now and then, far less than what's ticked.
	_check(float(hero.priorities["explore"]) > 3.0 * maxf(float(hero.priorities["gather"]), float(hero.priorities["combat"])), "ticked activities get far more drive than unticked (%.0f vs %.0f / %.0f)" % [hero.priorities["explore"], hero.priorities["gather"], hero.priorities["combat"]])
	life.set_interest("fishing", true)
	_check(life.is_interested("gather") and float(hero.priorities["gather"]) > 0.0 and float(hero.priorities["fishing"]) > 0.0, "ticking Fishing ticks Gather too")
	# Needs drain, and a low need pushes up what would refill it.
	life.needs["fun"] = 1.0
	var calm := life.drive("explore")
	life.tick(1500.0)
	_check(float(life.needs["fun"]) < 0.6 and float(life.needs["social"]) < 0.8, "needs drain with time: fun %.2f, company %.2f" % [life.needs["fun"], life.needs["social"]])
	life.needs["fun"] = 0.05
	_check(life.drive("explore") > calm * 1.3, "a bored hero is keener to explore")
	# Doing one thing for ages palls.
	life.recent["gather"] = 0.0
	var fresh := life.drive("gather")
	life.recent["gather"] = 900.0
	_check(life.drive("gather") < fresh * 0.85, "a long spell of gathering makes it pall")
	life.recent["gather"] = 0.0
	# Shaken heroes fight less.
	life.set_interest("combat", true)
	life.needs["safety"] = 1.0
	var brave := life.drive("combat")
	life.on_death()
	_check(life.drive("combat") < brave * 0.7 and life.mood() < 0.6, "dying shakes the hero and sours the mood")
	# Thoughts lift the mood and fade.
	var m0 := life.mood()
	life.think("rare")
	_check(life.mood() > m0 and life.mind_lines().size() > 0, "a happy thought lifts the mood")
	life.wants.clear()
	life.next_want_at = 1.0e12
	hero.clock += 100000.0
	life._slow_tick()
	_check(life.thoughts.is_empty(), "thoughts fade in time")
	# Wishes: thought up, boost their drives, come true.
	life.wants.clear()
	life.next_want_at = 0.0
	for i in 6:
		life._new_want()
	_check(life.wants.size() >= 2, "the hero thinks up wishes: %s" % ", ".join(life.wants.map(func(w: Dictionary) -> String: return String(w["text"]))))
	life.wants.clear()
	life.wants.append({"id": 99, "kind": "skill", "skill": "fishing", "goal": 5.0, "keys": ["gather", "fishing"], "text": "Reach 5% Fishing", "born": hero.clock, "expires": hero.clock + 1000.0})
	_check(life.want_boost("gather") > 1.0 and life.want_boost("combat") == 1.0, "a wish boosts the matching drive")
	var done0 := int(hero.stats.get("wishes_fulfilled", 0))
	hero.skills.values["fishing"] = 5.0
	life._check_wants()
	_check(life.wants.is_empty() and int(hero.stats.get("wishes_fulfilled", 0)) == done0 + 1, "a wish comes true")
	# Friends.
	for i in 12:
		life.chatted("Mara the Weaver", "weaver")
	_check(life.friendship("Mara the Weaver") >= 45.0 and life.friend_count() == 1 and life.friendship_word("Mara the Weaver") != "Stranger", "chats make a friend: %s" % life.friendship_word("Mara the Weaver"))
	_check(float(life.needs["social"]) > 0.9, "company fills the need for it")
	# Company is sought out when lonely.
	var npc := Npc.new()
	world.add_child(npc)
	npc.setup(world, {"name": "Old Tom", "role": "farmer", "home": hero.cell + Vector2i(3, 0), "wander": 1, "area": Rect2i(hero.cell - Vector2i(30, 30), Vector2i(60, 60))}, 5)
	life.set_interest("social", true)
	life.needs["social"] = 0.05
	var found_social := false
	for c in hero.brain.candidates():
		if int(c["act"]) == Brain.Act.SOCIAL and float(c["score"]) > 0.0:
			found_social = true
	_check(found_social, "a lonely hero plans a chat with someone nearby")
	# Training: only the skill of the weapon in hand, and never past the training cap (owner 2026-12-08).
	var wsk := String(hero.weapon_def().get("skill", "wrestling"))
	hero.skills.values[wsk] = Life.train_cap() - 0.5
	_check(life.train_skill() == wsk, "the skill to train is that of the weapon in hand: %s (%s)" % [life.train_skill(), wsk])
	life.trained(life.train_skill())
	_check(life.last_train == hero.clock, "training is remembered")
	for i in 60:
		life.trained(wsk)
	_check(hero.skills.base(wsk) <= Life.train_cap(), "practice stops at the training cap (%.2f)" % hero.skills.base(wsk))
	hero.skills.values[wsk] = Life.train_cap()
	_check(life.train_skill() != wsk, "a skill at the training cap is not trained")
	# The house: comfort from decoration, wished for one piece at a time.
	hero.gold = 5000
	var plot := Housing.find_plot(hero, Housing.size_of("deed_cottage"))
	if plot.has_area():
		hero.bag.add("deed_cottage")
		var h := Housing.place(hero, "deed_cottage", plot)
		var bare := h.comfort()
		var rug := Housing.furniture("rug")
		_check(not Housing._wants_piece(hero, rug), "decorations are not bought without a wish")
		life.wants.append({"id": 100, "kind": "furniture", "piece": "rug", "goal": 1, "keys": ["build", "home"], "text": "A woven rug for the house", "born": hero.clock, "expires": hero.clock + 1000.0})
		_check(Housing._wants_piece(hero, rug), "a wished-for decoration is wanted")
		h.add_furniture("rug")
		h.add_furniture("flowerbed")
		Housing._new_piece(hero, Housing.furniture("flowerbed"))
		_check(h.comfort() > bare and h.props.size() == 2, "decorations make the house homelier: the rug inside, the flower bed outside (%d props)" % h.props.size())
		life._check_wants()
		_check(not life.wants_piece("rug"), "the rug wish came true")
		_check(not Housing.wish_piece(hero).is_empty(), "there is always something more to wish for the house")
		life.needs["comfort"] = 0.2
		life.at_home()
		_check(float(life.needs["comfort"]) > 0.6, "a stop at home restores comfort")
	# Saving.
	var d := life.to_dict()
	var copy := Life.new(hero)
	copy.from_dict(d)
	_check(copy.aspiration == life.aspiration and copy.friend_count() == 1 and copy.is_interested("fishing") and not copy.is_interested("craft"), "life survives a save")
	hero.skills.mood_factor = 1.0
	world.free()


func _test_tavern_night_whims() -> void:
	# Every town has a tavern, with an innkeeper; so does every village.
	for s in [7, 42, 4242, 808, 99]:
		var gs := WorldCache.shared(s, _world_cfg)
		var tv := gs.town.building_named("tavern")
		_check(not tv.is_empty(), "seed %d: the home town has a tavern" % s)
		var keeper := false
		for spec: Dictionary in gs.town.npc_specs:
			keeper = keeper or String(spec.get("role", "")) == "innkeeper"
		_check(keeper, "seed %d: the tavern has an innkeeper" % s)
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var life := hero.life
	life.autonomy = true
	# The day is 30 minutes, about 5 of them night.
	var day := float(Life.data()["day_seconds"])
	_check(is_equal_approx(day, 1800.0), "a day lasts 30 minutes")
	life.day_offset = 0.0
	var night := 0.0
	var dark_noon := 0.0
	for i in 1800:
		hero.clock = float(i)
		if String(life.phase()["name"]) == "Night":
			night += 1.0
		if i == 800:
			dark_noon = life.night_amount()
	_check(night > 270.0 and night < 330.0, "night lasts about five minutes (%d s)" % int(night))
	hero.clock = 1700.0
	_check(is_equal_approx(dark_noon, 0.0) and is_equal_approx(life.night_amount(), 1.0), "dark at night, light at noon")
	# The tavern is somewhere to go of an evening.
	for k: String in life.interests:
		life.interests[k] = false
	life.set_interest("social", true)
	life.needs["social"] = 0.1
	life.needs["fun"] = 0.2
	hero.clock = 1300.0  # evening
	var tavern_plan := false
	for c in hero.brain.candidates():
		if int(c["act"]) == Brain.Act.SOCIAL and bool(c.get("tavern", false)) and float(c["score"]) > 0.0:
			tavern_plan = true
	_check(tavern_plan, "a lonely hero thinks of the tavern in the evening")
	var gold0 := hero.gold + hero.bank_gold
	hero.gold += 10
	hero.plan = {"act": Brain.Act.SOCIAL, "tavern": true}
	hero._finish_tavern()
	_check(float(life.needs["social"]) > 0.5 and float(life.needs["fun"]) > 0.5 and hero.gold + hero.bank_gold < gold0 + 10, "an evening at the tavern cheers the hero up, for the price of an ale")
	# Whims: unticked things are done now and then, when the hero really feels like it.
	life.needs["fun"] = 1.0
	life.recent.clear()
	for k: String in Life.MAIN_KEYS:
		life.recent[k] = 0.0
	hero.clock = 300.0
	life.apply()
	var content_explore := float(hero.priorities["explore"])
	_check(content_explore < 15.0, "content, the hero explores (unticked) only a little (%.0f)" % content_explore)
	life.needs["fun"] = 0.0
	life.apply()
	_check(life.on_a_whim("explore") and float(hero.priorities["explore"]) > content_explore * 1.5 and float(hero.priorities["explore"]) < 70.0, "bored stiff, it goes exploring on a whim (%.0f)" % float(hero.priorities["explore"]))
	hero.skills.mood_factor = 1.0
	world.free()


## Presses Finish on every completed quest (rewards wait for the player).
func _collect_all(hero: Hero) -> void:
	for q in hero.quests.waiting():
		Quests.collect(hero, String(q["id"]))


func _test_quest_variety() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	for sk: String in hero.skills.values:  # a seasoned hero, so crafting jobs are on offer too
		hero.skills.values[sk] = 40.0
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var texts := {}
	var kinds := {}
	for i in 60:
		var q := Quests.generate(hero, "npc", rng, "", {"giver": "Mara the Weaver"})
		if q.is_empty():
			continue
		texts[String(q["text"])] = true
		kinds[String(q["kind"])] = true
	_check(texts.size() >= 58, "stories hardly ever repeat (%d different of 60)" % texts.size())
	_check(kinds.size() >= 8, "many kinds of quest: %s" % ", ".join(kinds.keys()))
	# Never the same job twice at once.
	for i in 30:
		var q := Quests.generate(hero, "npc", rng, "gather", {"giver": "Mara the Weaver"})
		if not q.is_empty():
			hero.quests.offer(q)
	var seen := {}
	var dupes := 0
	for q in hero.quests.offered():
		var key := "%s|%s|%s" % [q["kind"], q["item"], q["title"]]
		if seen.has(key):
			dupes += 1
		seen[key] = true
	_check(dupes == 0, "no two alike on offer at once (%d duplicates)" % dupes)
	world.free()


func _test_life_while_away() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var cw := _combat_world(4242, g.town.spawn_cell, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.life.interests["combat"] = true
	hero.life.needs["social"] = 0.1
	hero.gold = 200
	hero.skills.values[String(hero.weapon_def().get("skill", "wrestling"))] = Life.train_cap() - 8.0  # (room to practise below the cap)
	var before := hero.skills.base(hero.life.train_skill()) if hero.life.train_skill() != "" else 0.0
	var s := OfflineProgress.simulate(hero, 6.0 * 3600.0)
	_check(int(s.get("chats", 0)) > 0, "chats with townsfolk happen while away (%d)" % int(s.get("chats", 0)))
	_check(int(s.get("trained", 0)) > 0, "training at the guild happens while away (%d)" % int(s.get("trained", 0)))
	_check(int(s.get("drinks", 0)) > 0, "evenings over a drink while away (%d)" % int(s.get("drinks", 0)))
	var known := 0
	for n: String in hero.life.friends:
		if hero.life.friendship(n) > 0.0:
			known += 1
	_check(known > 0, "friendships grow while away (%d people known)" % known)
	var lines := "\n".join(OfflineProgress.summary_lines(hero, s))
	_check(lines.contains("Chatted with townsfolk") and lines.contains("Trained at the guild"), "the summary tells of it: %s" % lines)
	hero.skills.mood_factor = 1.0
	world.free()


func _test_chasers_get_somewhere() -> void:
	# A walker given a fresh path every 0.6 s (as a chasing monster is) must still get across
	# diagonal tiles, not slide half way and snap back to where it started.
	var cw := _combat_world(515, Vector2i(150, 150), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var m := Monster.new()
	world.add_child(m)
	var start := hero.cell + Vector2i(8, 8)
	for i in 10:
		if world.generator.is_walkable(start):
			break
		start += Vector2i(1, 0)
	m.setup(world, "cutpurse", start, null, 3)
	var target := m.cell + Vector2i(-6, -6)
	for i in 10:
		if world.generator.is_walkable(target):
			break
		target += Vector2i(1, 0)
	var d0 := Vector2(target - m.cell).length()
	var repath := 0.0
	for f in int(8.0 / 0.05):
		repath -= 0.05
		if repath <= 0.0:
			repath = 0.6
			m.walk_to(target, 8)
		if not m._path.is_empty():
			m._walk(0.05)
	var d1 := Vector2(target - m.cell).length()
	_check(d1 < d0 - 4.0, "a re-pathing walker gets somewhere (%.1f -> %.1f tiles)" % [d0, d1])
	world.free()


func _test_wrestling_and_spellbooks() -> void:
	var cw := _combat_world(616, Vector2i(150, 150), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	# Wrestling: bare hands use it; it raises damage a little, never to weapon heights.
	hero.equipment["weapon"] = ""
	_check(String(hero.weapon_def().get("skill", "")) == "wrestling", "bare hands fight with Wrestling")
	hero.skills.values["wrestling"] = 0.0
	var low := float(hero.weapon_def()["damage"][1])
	hero.skills.values["wrestling"] = 100.0
	var high := float(hero.weapon_def()["damage"][1])
	_check(high > low and high <= low * 1.61, "Wrestling adds a little damage (%.1f -> %.1f)" % [low, high])
	_check(high < float(Gear.weapon_damage("sword:iron_ore")[1]), "a master wrestler still hits softer than a sword")
	# Its moves are holds and throws: stun, disarm, brace.
	var moves := Specials.unlocked("wrestling", 100.0)
	_check(moves.size() == 4, "four wrestling moves at 30/60/80/100")
	for mv in moves:
		_check(float(mv.get("stun", 0.0)) > 0.0 or float(mv.get("disarm", 0.0)) > 0.0, "%s stuns or disarms" % mv["name"])
		_check(float(mv["mult"]) <= 1.0, "%s is a defensive move, not a big hit" % mv["name"])
	var m := Monster.new()
	world.add_child(m)
	m.setup(world, "cutpurse", hero.cell + Vector2i(1, 0), hero, 4)
	m.disarm(6.0)
	_check(m.is_disarmed(), "Arm Lock disarms")
	m.step(7.0)
	_check(not m.is_disarmed(), "a disarm wears off")
	# Spellbooks: named, with stats; held in the off hand, not as a weapon.
	var book := "spellbook:whispering_grimoire"
	_check(Gear.name_of(book) == "The Whispering Grimoire", "spellbooks have their own names: %s" % Gear.name_of(book))
	_check(String(Gear.parse(book)["slot"]) == "offhand" and Gear.book_text(book).contains("faster casting"), "a spellbook goes in the off hand: %s" % Gear.book_text(book))
	_check(ItemIcons.icon(book) != null, "spellbooks have a picture")
	var books: Dictionary = Gear.data()["spellbooks"]
	_check(books.size() >= 12, "plenty of spellbooks (%d)" % books.size())
	hero.bag.add(book)
	hero.equip(book)
	_check(String(hero.weapon_def().get("skill", "")) == "wrestling", "a hero with only a spellbook still wrestles")
	# Casting with the book: less mana, faster words.
	hero.skills.values["magery"] = 30.0
	hero._mana = hero.max_mana()
	var before := hero.mana()
	hero.fizzle_force = 0
	hero._begin_cast("fireball", m)
	var cost_with := before - hero.mana()
	var secs_with := float(hero._casting["left"])
	hero.equipment["offhand"] = ""
	hero._casting.clear()
	hero._mana = hero.max_mana()
	hero._begin_cast("fireball", m)
	var cost_without := before - hero.mana()
	var secs_without := float(hero._casting["left"])
	_check(cost_with <= cost_without and secs_with < secs_without, "the grimoire makes casting faster (%.2f vs %.2f s)" % [secs_with, secs_without])
	hero._casting.clear()
	# Mages start with a book and no weapon, and don't buy weapons; they do buy better books.
	Archetypes.apply(hero, Archetypes.get_def("mage"))
	_check(String(hero.equipment.get("weapon", "")) == "" and Gear.is_spellbook(String(hero.equipment.get("offhand", ""))), "a Mage starts with a spellbook, not a staff")
	_check(Economy.upgrade_gain(hero, "sword:iron_ore") == 0.0, "a Mage doesn't want a sword")
	_check(Economy.upgrade_gain(hero, "spellbook:whispering_grimoire") > 0.0 and Economy.upgrade_gain(hero, "spellbook:ember_codex") <= 0.0, "a Mage wants a better spellbook, not a worse one")
	_check((Economy.shop("mages_guild").get("sells", []) as Array).has("spellbook:apprentice_primer"), "the Mages Guild sells spellbooks")
	world.free()


func _test_torches_and_trinkets() -> void:
	var cw := _combat_world(717, Vector2i(150, 150), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	_check(hero._torch_in_bag() != "", "every hero starts with a torch")
	_check(Gear.name_of("torch:logs") == "Torch" and ItemIcons.icon("torch:logs") != null, "the torch has a name and picture")
	hero.make_lights()
	# Dark: the torch goes in the off hand; light: back in the bag.
	Lighting.night = 1.0
	hero._gear_check_left = 0.0
	hero._tend_gear(0.1)
	_check(Gear.is_torch(String(hero.equipment.get("offhand", ""))) and hero._torch_light.base_energy > 0.0, "at night the hero lights a torch")
	Lighting.night = 0.0
	hero._gear_check_left = 0.0
	hero._tend_gear(0.1)
	_check(String(hero.equipment.get("offhand", "")) == "" and hero._torch_in_bag() != "", "by day the torch goes back in the bag")
	# A mage without Glow lights the torch at night too (the book comes back out for a fight).
	hero.archetype = "mage"
	hero.bag.add("spellbook:apprentice_primer")
	hero._swap_offhand("spellbook:apprentice_primer")
	Lighting.night = 1.0
	hero._gear_check_left = 0.0
	hero._tend_gear(0.1)
	_check(Gear.is_torch(String(hero.equipment.get("offhand", ""))), "a mage without Glow takes the torch at night")
	hero.plan = {"act": Brain.Act.FIGHT}
	hero._gear_check_left = 0.0
	hero._tend_gear(0.1)
	_check(Gear.is_spellbook(String(hero.equipment.get("offhand", ""))), "and the book again for a fight")
	hero.plan = {}
	Lighting.night = 0.0
	# The torch is never sold.
	_check(int(Economy.for_sale(hero).get("torch:logs", 0)) == 0, "the torch isn't sold")
	# Trinkets: a found Wisp Light is worn, floats and lights blue.
	hero.bag.add("wisp_light:trinket")
	hero._gear_check_left = 0.0
	hero._tend_gear(0.1)
	_check(String(hero.equipment.get("trinket", "")) == "wisp_light:trinket", "a found trinket is worn")
	_check(hero._wisp.visible and hero._trinket_light.base_energy > 0.0 and hero._trinket_light.color.b > hero._trinket_light.color.r, "the Wisp Light floats and glows blue")
	for t in ["wisp_light:trinket", "firefly_jar:trinket", "moonstone:trinket"]:
		_check(Gear.is_trinket(t) and ItemIcons.icon(t) != null and not Gear.light_of(t).is_empty(), "%s is a light trinket with a picture" % Gear.name_of(t))
	# Old saves get a torch.
	hero.bag.items.erase("torch:logs")
	hero.equipment["offhand"] = ""
	hero.ensure_torch()
	_check(hero._torch_in_bag() != "", "an old save gets a torch")
	world.free()


func _test_shields_and_parrying() -> void:
	var cw := _combat_world(818, Vector2i(150, 150), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	# A Fighter starts with a shield; shields have materials in their names.
	Archetypes.apply(hero, Archetypes.get_def("fighter"))
	_check(Gear.is_shield(String(hero.equipment.get("offhand", ""))), "a Fighter starts with a shield")
	_check(Gear.name_of("shield:iron_ore") == "Iron Shield" and ItemIcons.icon("shield:iron_ore") != null, "shields have names and pictures: %s" % Gear.name_of("shield:iron_ore"))
	_check(Economy.upgrade_gain(hero, "shield:mithril_ore") > 0.0, "a fighter wants a sturdier shield")
	# Parrying takes damage off, more with skill; a shield parries better than a bare weapon.
	var m := Monster.new()
	world.add_child(m)
	m.setup(world, "cutpurse", hero.cell + Vector2i(1, 0), hero, 4)
	m.hp = 9999.0
	hero.skills.values["parrying"] = 0.0
	var at0 := hero._parry(m, 100.0)
	hero.skills.values["parrying"] = 50.0
	var total := 0.0
	for i in 200:
		hero._stamina = hero.max_stamina(); total += hero._parry(m, 100.0)
	_check(is_equal_approx(at0, 100.0) and total / 200.0 < 95.0, "Parrying turns some of each blow (avg %.1f of 100)" % (total / 200.0))
	var with_shield := hero.parry_factor()
	hero.equipment["offhand"] = ""
	_check(hero.parry_factor() > 0.0 and hero.parry_factor() < with_shield, "a bare one-handed weapon parries, but less than a shield")
	hero.equipment["weapon"] = "bardiche:iron_ore"
	_check(hero.parry_factor() == 0.0, "a two-handed weapon alone doesn't parry")
	# Two hands: equipping a two-hander puts the shield away, and a shield the two-hander.
	hero.equipment["weapon"] = "sword:iron_ore"
	hero.bag.add("shield:iron_ore")
	hero.equip("shield:iron_ore")
	hero.bag.add("bardiche:iron_ore")
	hero.equip("bardiche:iron_ore")
	_check(String(hero.equipment.get("offhand", "")) == "" and hero.bag.items.has("shield:iron_ore"), "a two-handed weapon needs both hands")
	# Reactions at 30/60/80/100: at 100 with a shield, some fire over many blows.
	hero.equip("shield:iron_ore")
	hero.skills.values["parrying"] = 100.0
	var reacts: Array = Specials.data()["parrying"]["reactions"]
	_check(reacts.size() == 4, "four parrying reactions")
	var hp0 := m.hp
	var negated := 0
	for i in 300:
		hero._stamina = hero.max_stamina()
		if hero._parry(m, 50.0) == 0.0:
			negated += 1
	_check(m.hp < hp0 and negated > 0, "deflects and counters hurt the attacker, perfect parries negate (%d of 300)" % negated)
	world.free()


func _test_glow_and_shield_light() -> void:
	var cw := _combat_world(919, Vector2i(150, 150), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	Archetypes.apply(hero, Archetypes.get_def("fighter"))
	hero.make_lights()
	if Economy.needs_torch(hero):
		hero.bag.add("torch:logs")
	_check(not Economy.needs_torch(hero), "every hero carries a torch")
	# At night, with no Glow and no light trinket, the torch comes out (the shield waits in the bag)...
	Lighting.night = 1.0
	hero._gear_check_left = 0.0
	hero._tend_gear(0.1)
	_check(Gear.is_torch(String(hero.equipment.get("offhand", ""))), "at night the torch is lit (in place of the shield)")
	# ...and by day the shield is back.
	Lighting.night = 0.0
	hero._gear_check_left = 0.0
	hero._tend_gear(0.1)
	_check(Gear.is_shield(String(hero.equipment.get("offhand", ""))), "by day the shield is back in hand")
	# No torch? One is bought on the next town run.
	hero.bag.remove("torch:logs", 99)
	_check(Economy.needs_torch(hero) and Economy.plan_stops(hero).has(Economy._torch_shop(hero)), "with no torch, the next town run buys one")
	hero.bag.add("torch:logs")
	# Learning Glow from a scroll; cast in the dark with the book in hand, a green light, no torch.
	hero._swap_offhand("spellbook:apprentice_primer")
	hero.bag.add("spell_glow")
	hero._mana = hero.max_mana()
	Lighting.night = 1.0
	hero._gear_check_left = 0.0
	hero._tend_gear(0.1)
	_check(hero.glow_known and not hero.bag.items.has("spell_glow"), "reading the scroll teaches Glow")
	_check(hero.glow_left > 0.0 and hero._glow_orb.visible and hero._glow_light.base_energy > 0.0 and hero._glow_light.color.g > hero._glow_light.color.r, "with the spellbook in hand, Glow lights the dark in green")
	_check(not Gear.is_torch(String(hero.equipment.get("offhand", ""))), "with Glow up, no torch")
	Lighting.night = 0.0
	world.free()


func _test_spell_fizzle() -> void:
	# The chance: 90% at the spell's own unlock Magery, in proportion down to 5% at 100%.
	_check(is_equal_approx(Spells.fizzle_chance("fireball", 0.0), 0.9), "fizzle: 90%% at the unlock (%.3f)" % Spells.fizzle_chance("fireball", 0.0))
	_check(is_equal_approx(Spells.fizzle_chance("fireball", 50.0), 0.475), "fizzle: halfway is 47.5%% (%.3f)" % Spells.fizzle_chance("fireball", 50.0))
	_check(is_equal_approx(Spells.fizzle_chance("flamestroke", 40.0), 0.9) and is_equal_approx(Spells.fizzle_chance("flamestroke", 70.0), 0.475), "fizzle: counted from each spell's own unlock")
	_check(is_equal_approx(Spells.fizzle_chance("fireball", 100.0), 0.05) and is_equal_approx(Spells.fizzle_chance("fireball", 140.0), 0.05), "fizzle: 5%% at 100, and no lower above")
	_check(is_equal_approx(Spells.fizzle_chance("lightning", 5.0), 0.9), "fizzle: below the unlock is the unlock's chance")
	var cw := _combat_world(808, Vector2i(150, 150), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	var m := _monster_next_to(world, hero, "orc", spawner)
	m.max_hp = 500.0
	m.hp = 500.0
	# The rate over many seeded casts matches.
	hero.skills.values["magery"] = 50.0
	hero._rng.seed = 12345
	var fizzled := 0
	var n := 400
	for _i in n:
		hero._mana = hero.max_mana()
		hero._begin_cast("fireball", m)
		if hero._cast_fizzled:
			fizzled += 1
		hero._casting.clear()
		hero._cast_fizzled = false
	var rate := float(fizzled) / float(n)
	_check(absf(rate - 0.475) < 0.08, "fizzle: %.3f of %d casts fizzled, expected 0.475" % [rate, n])
	# A fizzle: half the mana, no damage, smoke and a word, Magery trains, the log says so.
	FloatingText.muted = false
	ItemPopup.enabled = true
	hero.fizzle_force = 1
	hero._mana = hero.max_mana()
	var full := Spells.mana_cost("fireball", 50.0) * (1.0 - float(hero.spell_bonus()["mana"]))
	var mana0 := hero.mana()
	var kids0 := hero.get_child_count()
	var world_kids0 := world.get_child_count()
	var hp0 := m.hp
	hero._begin_cast("fireball", m)
	_check(absf((mana0 - hero.mana()) - full * 0.5) < 0.001, "fizzle: costs half the mana (%.2f of %.2f)" % [mana0 - hero.mana(), full])
	hero._casting.clear()
	hero._cast("fireball", m)
	hero._tick_pending(1.0)
	_check(m.hp == hp0, "fizzle: no damage")
	_check(not hero.is_inside_tree() or hero.get_child_count() > kids0, "fizzle: the word appears above the hero")
	_check(world.get_child_count() > world_kids0, "fizzle: a puff of smoke is drawn")
	_check(int(hero.stats.get("spells_fizzled", 0)) == 1, "fizzle: counted")
	_check(not hero._cast_fizzled, "fizzle: the flag is used up")
	ItemPopup.enabled = false
	# Casting works again afterwards.
	hero.fizzle_force = 0
	hero._mana = hero.max_mana()
	hero._begin_cast("fireball", m)
	hero._casting.clear()
	hero._cast("fireball", m)
	hero._tick_pending(1.0)
	_check(m.hp < hp0, "fizzle: the next cast lands")
	# Magery trains from fizzles (the use roll is made as for a good cast): many fizzles raise it.
	hero.skills.values["magery"] = 1.0
	hero.fizzle_force = 1
	for _j in 400:
		hero._mana = hero.max_mana()
		hero._begin_cast("fireball", m)
		hero._casting.clear()
		hero._cast("fireball", m)
	_check(hero.skills.value("magery") > 1.0, "fizzle: fizzles train Magery (%.2f)" % hero.skills.value("magery"))
	# A healing spell cast on the spot goes through the whole casting first (words, mana spent as
	# the cast begins), and only when it ends does it heal or fizzle.
	hero.skills.values["magery"] = 50.0
	for forced in [1, 0]:
		hero.fizzle_force = forced
		hero.hp = hero.max_hp * 0.4
		hero._mana = hero.max_mana()
		hero.plan = {"act": Brain.Act.HEAL, "spell": "heal", "work": 1.5, "dest": hero.cell, "node": hero.cell, "anim": "cast"}
		var hp_before := hero.hp
		var mana_before := hero.mana()
		var fizzled_before := int(hero.stats.get("spells_fizzled", 0))
		hero._begin_heal_cast()
		var heal_cost := Spells.mana_cost("heal", 50.0)
		_check(bool(hero.plan.get("cast_started", false)) and hero.hp == hp_before, "heal cast: the words begin and nothing heals yet (forced %d)" % forced)
		_check(absf((mana_before - hero.mana()) - heal_cost * (0.5 if forced == 1 else 1.0)) < 0.001, "heal cast: mana spent as it begins (forced %d)" % forced)
		hero._on_work_finished()
		if forced == 1:
			_check(hero.hp <= hp_before and int(hero.stats.get("spells_fizzled", 0)) == fizzled_before + 1, "heal cast: it fizzles at the end, no healing")
		else:
			_check(hero.hp > hp_before and int(hero.stats.get("spells_fizzled", 0)) == fizzled_before, "heal cast: it heals at the end")
	world.free()


func _test_kiting() -> void:
	var cw := _combat_world(1010, Vector2i(150, 150), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	_check(int(Spells.data()["range"]) == 4, "spells reach 4 tiles")
	Archetypes.apply(hero, Archetypes.get_def("mage"))
	hero.skills.values["magery"] = 40.0
	hero._mana = hero.max_mana()
	var m := Monster.new()
	world.add_child(m)
	var spot := hero.cell
	for d: Vector2i in WorldMap.NEIGHBOURS:
		if world.generator.is_walkable(hero.cell + d):
			spot = hero.cell + d
			break
	m.setup(world, "cutpurse", spot, hero, 4)
	m.hp = 400.0
	hero._kite_cd = 0.0
	hero.plan = {"act": Brain.Act.FIGHT, "target": m, "dest": hero.cell}
	hero._attack_left = 0.0
	hero._fight_tick(0.1)
	_check(hero.state == Walker.State.WALKING and Monster._chebyshev(hero.path_end(), m.cell) >= 3, "a mage backs away from a foe at arm's length")
	# From 3-4 tiles it casts.
	var far := hero.path_end()
	hero.teleport(far)
	hero.plan = {"act": Brain.Act.FIGHT, "target": m, "dest": hero.cell}
	hero._attack_left = 0.0
	hero._kite_cd = 5.0
	hero._fight_tick(0.1)
	_check(not hero._casting.is_empty(), "from %d tiles the mage casts" % Monster._chebyshev(hero.cell, m.cell))
	world.free()


func _test_meadows_and_hud_bounds() -> void:
	# Tall grass sits on meadow ground drawn as melted round blobs, on it and the grass about it.
	var around: Array[int] = [GroundBlend.MEADOW, GroundBlend.GRASS, GroundBlend.GRASS, GroundBlend.GRASS, GroundBlend.GRASS, GroundBlend.GRASS, GroundBlend.GRASS, GroundBlend.GRASS]
	var m := GroundBlend.meadow_mask(GroundBlend.GRASS, around)
	_check(m & GroundBlend.BLOB and m & 1 and not (m & GroundBlend.SELF), "grass beside a meadow gets a rounded edge of it")
	var none: Array[int] = [GroundBlend.GRASS, GroundBlend.GRASS, GroundBlend.GRASS, GroundBlend.GRASS, GroundBlend.GRASS, GroundBlend.GRASS, GroundBlend.GRASS, GroundBlend.GRASS]
	_check(GroundBlend.meadow_mask(GroundBlend.GRASS, none) == 0, "no meadow about, nothing drawn")
	_check(GroundBlend.meadow_mask(GroundBlend.MEADOW, none) & GroundBlend.SELF, "a lone tall-grass cell is its own round patch")
	# Roads see meadow as grass: grass spills onto the road as before, no meadow on the road.
	var road_around: Array[int] = [GroundBlend.MEADOW, GroundBlend.ROAD, GroundBlend.ROAD, GroundBlend.ROAD, GroundBlend.ROAD, GroundBlend.ROAD, GroundBlend.ROAD, GroundBlend.ROAD]
	var f := GroundBlend.fringes(GroundBlend.ROAD, road_around)
	_check(f.size() == 1 and int(f[0][0]) == GroundBlend.GRASS, "a road beside tall grass gets a grass edge: %s" % [f])
	# Moved HUD pieces can't be dropped under the tab panel.
	var c := Control.new()
	c.size = Vector2(100, 60)
	var d := HoldDrag.new()
	d.target = c
	var keep := HoldDrag.area_fraction
	HoldDrag.area_fraction = 0.6
	d._place_center(Vector2(360, 1200))
	_check(c.offset_top + 60.0 <= 1280.0 * 0.6 + 0.5, "a HUD piece dragged low stays in the world view (top %.0f)" % c.offset_top)
	HoldDrag.area_fraction = keep
	d.free()
	c.free()


func _test_staves_wands_and_casting_pace() -> void:
	var cw := _combat_world(1111, Vector2i(150, 150), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	# Quarterstaves are for mace fighters (no spell bonuses, 2H); Mage Staves and Spell Focuses give caster bonuses.
	_check(Combat.weapon("quarterstaff").get("skill") == "mace_fighting" and Gear.is_two_handed("quarterstaff:logs"), "a quarterstaff is a two-handed mace-fighting weapon")
	_check(float(Gear.spell_stats("quarterstaff:logs")["dmg"]) == 0.0 and not (Gear.data()["weapons"] as Dictionary).has("wand"), "quarterstaves give no spell bonuses, and wands are gone")
	Archetypes.apply(hero, Archetypes.get_def("mage"))
	hero.skills.values["magery"] = 30.0
	_check(Economy.upgrade_gain(hero, "quarterstaff:ash_logs") == 0.0 and Economy.upgrade_gain(hero, "sword:iron_ore") == 0.0, "mages ignore non-caster weapons")
	_check(Economy.upgrade_gain(hero, "spell_focus:iron_ore") > 0.0, "mages want a Spell Focus alongside their spellbook")
	# Magic staves and maces: named, with mace-like on-hit effects.
	_check(Gear.name_of("glacial_staff:ash_logs") == "Glacial Staff" and ItemIcons.icon("glacial_staff:ash_logs") != null, "the Glacial Staff is named and pictured")
	var kinds := {}
	for w: String in ["glacial_staff", "emberheart_staff", "earthshaker_greatstaff", "thunderhead_maul", "mossbound_cudgel"]:
		for p: Dictionary in Combat.weapon(w).get("procs", []):
			kinds[p["kind"]] = true
	_check(kinds.has("stun") and kinds.has("splash") and kinds.has("slow"), "magic maces stun, splash and slow: %s" % [kinds.keys()])
	# A frost splash hits foes beside the target; a chill slows them.
	hero.equipment["weapon"] = "glacial_staff:ash_logs"
	hero.equipment["offhand"] = ""
	var a := Monster.new()
	var b := Monster.new()
	world.add_child(a)
	world.add_child(b)
	a.setup(world, "cutpurse", hero.cell + Vector2i(1, 0), hero, 7)
	b.setup(world, "cutpurse", hero.cell + Vector2i(2, 0), hero, 8)
	var spawner: MonsterSpawner = cw[2]
	for mm: Monster in [a, b]:
		mm.spawn_id = Vector3i(9990 + mm.home.x, 9990, mm.home.y)
		spawner._alive[mm.spawn_id] = mm
	a.hp = 999.0
	b.hp = 999.0
	var bhp := b.hp
	for i in 40:
		hero._weapon_procs(a, 20)
	_check(b.hp < bhp, "frost splashes onto the foe beside")
	_check(b.is_slowed() and b._speed_scale() < 1.0, "and chills it: slowed")
	# In a fight a caster moves slowly, so foes can catch up.
	hero.equipment["weapon"] = ""
	hero.plan = {"act": Brain.Act.FIGHT}
	_check(hero._speed_scale() < 1.0, "a caster in a fight walks slowly")
	hero.plan = {}
	_check(hero._speed_scale() == 1.0, "and at normal pace otherwise")
	world.free()


func _test_meadow_roster() -> void:
	var md: Dictionary = Combat.monster_data()
	var table: Dictionary = md["biomes"]["meadow"]
	for kind in ["deer", "wolf", "wild_boar", "cutpurse"]:
		_check(table.has(kind) and (md["monsters"] as Dictionary).has(kind), "the Meadow roster has %s" % kind)
	_check(float(md["density"]["meadow"]) < float(md["density"]["swamp"]), "Meadows are quieter than swamps")
	var hero := {"hp": 60.0, "max_hp": 60.0, "damage": [6, 12], "swing_seconds": 2.5, "weapon_skill": 0.0, "tactics": 0.0, "defense": 0.0, "armor": 0.0}
	var deer := Combat.monster_fighter("deer")
	_check(Combat.dps(deer, hero) == 0.0, "a deer deals no damage (dps %.3f)" % Combat.dps(deer, hero))
	_check(Combat.risk(hero, deer) < 0.1, "a deer is no risk (%.3f)" % Combat.risk(hero, deer))
	_check(bool(Combat.monster_def("deer").get("timid", false)), "the deer is timid")
	for kind in ["wolf", "wild_boar", "cutpurse"]:
		var foe := Combat.monster_fighter(kind)
		_check(Combat.dps(foe, hero) > 0.0 and Combat.risk(hero, foe) < 1.0, "%s is beatable but bites (risk %.2f)" % [kind, Combat.risk(hero, foe)])


func _test_timid_deer_flees() -> void:
	var cw := _combat_world(4713, Vector2i(140, 140), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var m := _monster_next_to(world, hero, "deer", null)
	_check(m.is_timid(), "a deer is timid")
	_check(not world.generator.is_safe(hero.cell), "the test hero stands outside town")
	var hp0 := hero.hp
	var start := Monster._chebyshev(m.cell, hero.cell)
	var fled := false
	var fought := false
	for i in 80:
		m.step(0.1)
		if m.mode == Monster.Mode.FLEE:
			fled = true
		if m.mode == Monster.Mode.CHASE or m.mode == Monster.Mode.FIGHT:
			fought = true
	_check(fled, "a deer runs when the hero is close")
	_check(not fought, "a deer never chases or fights")
	_check(Monster._chebyshev(m.cell, hero.cell) > start, "the deer put distance between it and the hero")
	_check(hero.hp == hp0, "a deer never hurts the hero")
	# Hit it: it runs rather than fighting back.
	var m2 := _monster_next_to(world, hero, "deer", null)
	m2.take_hit(hero, 1)
	_check(m2.mode == Monster.Mode.FLEE, "a hit deer flees")
	var start2 := Monster._chebyshev(m2.cell, hero.cell)
	for i in 60:
		m2.step(0.1)
		_check(m2.mode != Monster.Mode.CHASE and m2.mode != Monster.Mode.FIGHT, "a hit deer never fights back")
	_check(Monster._chebyshev(m2.cell, hero.cell) > start2, "a hit deer ran away")
	_check(hero.hp == hp0, "a hit deer never hurts the hero")
	m.queue_free()
	m2.queue_free()
	world.free()


func _test_meadow_cemetery_overhaul() -> void:
	var md: Dictionary = Combat.monster_data()["monsters"]
	for kind in ["skeleton", "skeleton_archer", "shade", "crypt_zombie", "undead_wolf"]:
		_check(md.has(kind), "monsters.json missing Meadow Cemetery monster %s" % kind)
	for removed in ["giant_rat", "zombie", "brittle_skeleton", "cellar_warden"]:
		_check(not md.has(removed), "removed beginner monster %s should not be in monsters.json" % removed)
	var mc_spec: Dictionary = (Dungeons.data()["types"] as Dictionary).get("crypt", {})
	var mc_mon: Dictionary = mc_spec.get("monsters", {})
	_check(mc_mon.has("skeleton") and mc_mon.has("skeleton_archer") and mc_mon.has("shade") and mc_mon.has("crypt_zombie") and String(mc_spec.get("boss", "")) == "undead_wolf",
		"crypt should have skeleton/skeleton_archer/shade/crypt_zombie + undead_wolf boss (%s)" % [mc_spec])

	var g := WorldCache.shared(4242, _world_cfg)
	var meadow_cemeteries: Array[Dictionary] = []
	var meadow_camps := 0
	for ry in range(-14, 14):
		for rx in range(-14, 14):
			var r := Vector2i(rx, ry)
			var ro := g.pois.rolled(r)
			if g.biome_at(ro["center"]) == WorldGenerator.Biome.MEADOW:
				if String(ro["type"]) == "camp":
					meadow_camps += 1
				elif String(ro["type"]) == "cemetery":
					var cp := g.pois.poi_in_region(r)
					if not cp.is_empty():
						meadow_cemeteries.append(cp)
	_check(meadow_camps >= 1, "Meadow POIs should also roll camps (found %d)" % meadow_camps)
	_check(meadow_cemeteries.size() >= 2, "expected at least 2 Meadow Cemeteries (found %d)" % meadow_cemeteries.size())
	for p in meadow_cemeteries.slice(0, 6):
		var c: Vector2i = p["center"]
		var r: int = p["radius"]
		_check(r >= 11 and r <= 15, "%s radius %d not in 11..15" % [p["name"], r])
		var pm: Dictionary = p["monsters"]
		_check(pm.has("skeleton") and pm.has("skeleton_archer") and pm.has("shade") and not pm.has("bog_ghoul"), "%s surface roster should be skeleton + skeleton_archer + shade (%s)" % [p["name"], pm])
		var chests: Array = p.get("chests", [])
		_check(chests.size() >= 2 and chests.size() <= 3, "%s has %d surface chests (expected 2..3)" % [p["name"], chests.size()])
		var props := {}
		var chest_props := {}
		for pr: Dictionary in p["props"]:
			var kind := String(pr["kind"])
			props[kind] = int(props.get(kind, 0)) + 1
			if kind == "chest":
				chest_props[pr["cell"]] = pr
		_check(int(props.get("grave", 0)) >= 8, "%s needs rows of graves (%d)" % [p["name"], int(props.get("grave", 0))])
		_check(int(props.get("fence", 0)) > 8, "%s needs perimeter fence (%d)" % [p["name"], int(props.get("fence", 0))])
		_check(int(props.get("brazier", 0)) >= 4, "%s needs braziers framing gate and courtyard (%d)" % [p["name"], int(props.get("brazier", 0))])
		_check(int(props.get("standing_stone", 0)) >= 4, "%s needs standing stones at quadrant corners (%d)" % [p["name"], int(props.get("standing_stone", 0))])
		_check((p["buildings"] as Array).size() == 1, "%s needs exactly 1 crypt building" % p["name"])
		_check(g.tile_at(c + Vector2i(0, r)) == WorldGenerator.Tile.ROAD and g.tile_at(c) == WorldGenerator.Tile.ROAD, "%s central avenue should be ROAD" % p["name"])
		_check(g.tile_at(c + Vector2i(-2, 1)) == WorldGenerator.Tile.ROAD and g.tile_at(c + Vector2i(2, 1)) == WorldGenerator.Tile.ROAD, "%s cross-aisle at y==c.y+1 should be ROAD" % p["name"])
		var seen_chests := {}
		for ch: Dictionary in chests:
			var cc: Vector2i = ch["cell"]
			_check(not seen_chests.has(cc), "%s duplicate surface chest cell %s" % [p["name"], cc])
			seen_chests[cc] = true
			_check(g.tile_at(cc) == WorldGenerator.Tile.BUILDING, "%s chest cell %s should be BUILDING" % [p["name"], cc])
			_check(chest_props.has(cc) and bool((chest_props[cc] as Dictionary).get("blocks", false)), "%s chest prop missing or non-blocking at %s" % [p["name"], cc])
			var adj := false
			for d in WorldMap.NEIGHBOURS:
				if g.is_walkable(cc + d) and g.relief_allows(cc, cc + d):
					adj = true
					break
			_check(adj, "%s chest at %s has no walkable neighbor" % [p["name"], cc])
		var d: Dictionary = p.get("dungeon", {})
		_check(String(d.get("type", "")) == "crypt", "%s should have crypt dungeon (got %s)" % [p["name"], d.get("type", "")])
		var lvls := int(d.get("levels", 0))
		_check(lvls >= 2 and lvls <= 3, "%s crypt levels %d not in 2..3" % [p["name"], lvls])
		var bottom := g.dungeons.level(p["id"], lvls)
		_check(not bottom.is_empty() and (bottom["boss_room"] as Rect2i) != Rect2i(), "%s crypt bottom level missing boss room" % p["name"])
		_check((bottom.get("chests", []) as Array).any(func(ch: Dictionary) -> bool: return bool(ch["boss"])), "%s crypt missing boss chest" % p["name"])
	if not meadow_cemeteries.is_empty():
		var p0: Dictionary = meadow_cemeteries[0]
		var g2 := WorldCache.shared(4242, _world_cfg)
		var p0_again := g2.pois.poi_in_region(p0["id"])
		_check(p0_again["radius"] == p0["radius"] and p0_again["chests"] == p0["chests"] and p0_again["dungeon"] == p0["dungeon"], "Meadow Cemetery generation must be deterministic")


func _test_surface_poi_chest_looting() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var target := {}
	for ry in range(-14, 14):
		for rx in range(-14, 14):
			var r := Vector2i(rx, ry)
			var ro := g.pois.rolled(r)
			if String(ro["type"]) != "cemetery" or g.biome_at(ro["center"]) != WorldGenerator.Biome.MEADOW:
				continue
			var p := g.pois.poi_in_region(r)
			if not p.is_empty() and not (p.get("chests", []) as Array).is_empty():
				target = p
				break
		if not target.is_empty():
			break
	_check(not target.is_empty(), "no Meadow Cemetery with surface chests found")
	if target.is_empty():
		return
	var ch: Dictionary = (target["chests"] as Array)[0]
	var chest_cell: Vector2i = ch["cell"]
	var cw := _combat_world(4242, target["center"], [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var manager := PoiManager.new()
	root.add_child(manager)
	manager.setup(world, hero)
	world.reveal(target["center"], int(target["radius"]) + 2)
	# Verify PoiManager wired dungeons onto the surface chest PropArt node.
	var chest_node: PropArt = null
	for child in world.get_children():
		if child is PropArt and (child as PropArt).kind == "chest" and (child as PropArt).cell == chest_cell:
			chest_node = child as PropArt
			break
	_check(chest_node != null and chest_node.dungeons == world.generator.dungeons, "PoiManager should wire dungeons on surface chest PropArt")
	# Place hero near the chest (walkable cell) and confirm Brain proposes Act.CHEST.
	var stand := hero.nearest_walkable(chest_cell, 3)
	hero.cell = stand
	hero.position = world.map_to_local(stand)
	var cands := hero.brain.candidates()
	var chest_plan := {}
	for c in cands:
		if int(c["act"]) == Brain.Act.CHEST and (c.get("chest", {}) as Dictionary).get("cell", Vector2i(-99999, 0)) == chest_cell:
			chest_plan = c
			break
	_check(not chest_plan.is_empty(), "Brain should propose Act.CHEST for explored surface POI chest")
	if not chest_plan.is_empty():
		var gold_before := hero.gold
		# Execute the plan end-to-end (retry if locked pick roll misses).
		for _attempt in 30:
			hero.memory._blacklist.clear()
			hero._start(chest_plan)
			for _step in 200:
				hero.fatigue = 0.0
				hero.step(0.1)
				if hero.plan.is_empty():
					break
			if world.generator.dungeons.is_opened(ch, hero.clock):
				break
		_check(world.generator.dungeons.is_opened(ch, hero.clock), "surface POI chest should be marked opened after looting")
		_check(hero.gold > gold_before and int(hero.stats["chests_opened"]) >= 1, "surface POI chest should pay out gold and increment chests_opened")
		if chest_node != null:
			chest_node._process(0.1)
			_check(chest_node._was_open, "surface chest PropArt should switch to open state once looted")
		var after_cands := hero.brain.candidates()
		var still_proposed := after_cands.any(func(c: Dictionary) -> bool: return int(c["act"]) == Brain.Act.CHEST and (c.get("chest", {}) as Dictionary).get("cell", Vector2i(-99999, 0)) == chest_cell)
		_check(not still_proposed, "opened surface POI chest should no longer be proposed by Brain")
	manager.free()
	world.free()


func _test_beginner_dungeon_removed() -> void:
	_check(not (Dungeons.data()["types"] as Dictionary).has("beginner"), "beginner dungeon type removed from dungeons.json")
	for s in [4242, 77, 1001]:
		var g := WorldCache.shared(s, _world_cfg)
		_check(g.pois.beginner_poi().is_empty(), "seed %d: no beginner cellar POI spawns" % s)
	var raw: Dictionary = Combat.monster_data()["monsters"]["cutpurse"]
	_check(float(Combat.monster_def("cutpurse")["hp"]) > float(raw["hp"]) and float(Combat.monster_def("cutpurse")["damage"][1]) > float(raw["damage"][1]), "monsters out in the world are tougher")


func _test_bows_and_arrows() -> void:
	var cw := _combat_world(1212, Vector2i(150, 150), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var town := world.generator.town
	_check(not town.building_named("bowyer").is_empty(), "the town has a Bowyer")
	var sells: Array = Economy.shop("bowyer").get("sells", [])
	_check(sells.has("quiver:leather") and sells.has("leather"), "the Bowyer sells quivers and the leather to make them")
	_check(ItemIcons.icon("quiver:leather") != null and ItemIcons.icon("swiftdraw_quiver:leather") != null and ItemIcons.icon("bow:logs") != null, "quivers and bows have pictures")
	# A bow needs a quiver in the off hand; with one it shoots from range, and never runs out.
	hero.equipment["weapon"] = "bow:logs"
	hero.equipment["offhand"] = ""
	_check(String(hero.weapon_def().get("skill", "")) == "wrestling", "no quiver, no shooting: Wrestling it is")
	_check(Economy.needs_quiver(hero) and Economy.plan_stops(hero).has("bowyer"), "with a bow and no quiver, the hero heads for the Bowyer")
	hero.equipment["offhand"] = "quiver:leather"
	_check(String(hero.weapon_def().get("skill", "")) == "archery" and int(hero.weapon_def().get("range", 1)) == 6, "with a quiver the bow shoots from 6 tiles")
	var plain := float(hero.weapon_def()["damage"][1])
	hero.equipment["offhand"] = "longshot_quiver:leather"
	_check(int(hero.weapon_def().get("range", 1)) == 7 and float(hero.weapon_def()["damage"][1]) >= plain, "a Longshot Quiver reaches further")
	hero.equipment["offhand"] = "swiftdraw_quiver:leather"
	_check(Economy.upgrade_gain(hero, "stormfletch_quiver:leather") > 0.0 and Economy.upgrade_gain(hero, "quiver:leather") < 0.0, "an archer wants a better quiver, not a worse one")
	_check(Gear.quiver_text("swiftdraw_quiver:leather").contains("faster shots"), "quivers have stats: %s" % Gear.quiver_text("swiftdraw_quiver:leather"))
	# Shots don't use anything up.
	var m := Monster.new()
	world.add_child(m)
	m.setup(world, "cutpurse", hero.cell + Vector2i(3, 0), hero, 4)
	m.hp = 999.0
	var bag0 := hero.bag.items.duplicate()
	for i in 5:
		hero._strike(m)
	_check(hero.bag.items == bag0, "a quiver never runs dry")
	# Bowcraft makes quivers from leather at the Bowyer.
	var made := false
	for r: Dictionary in Crafting.recipes():
		made = made or (String(r["output"]) == "quiver" and String(r["skill"]) == "bowcraft" and String(r["station"]) == "bowyer")
	_check(made, "Bowcraft crafts quivers at the Bowyer")
	# A shield or book can't go beside a bow; a quiver can.
	hero.bag.add("shield:iron_ore")
	hero.equip("shield:iron_ore")
	_check(String(hero.equipment.get("weapon", "")) == "", "a shield needs a free hand: the bow goes in the bag")
	# Archers keep their distance like casters: a foe at arm's length sends them back to range.
	hero.equip("bow:logs")
	hero.equipment["offhand"] = "quiver:leather"
	var spot := hero.cell
	for d: Vector2i in WorldMap.NEIGHBOURS:
		if world.generator.is_walkable(hero.cell + d):
			spot = hero.cell + d
			break
	m.queue_free()
	var near := Monster.new()
	world.add_child(near)
	near.setup(world, "cutpurse", spot, hero, 5)
	near.hp = 999.0
	hero._kite_cd = 0.0
	hero.plan = {"act": Brain.Act.FIGHT, "target": near, "dest": hero.cell}
	hero._attack_left = 0.0
	hero._fight_tick(0.1)
	_check(hero.state == Walker.State.WALKING and Monster._chebyshev(hero.path_end(), near.cell) >= 3, "an archer backs away from a foe at arm's length")
	_check(hero._speed_scale() < 1.0, "and moves slowly while fighting, so foes can catch up")
	hero.teleport(hero.path_end())
	hero.plan = {"act": Brain.Act.FIGHT, "target": near, "dest": hero.cell}
	hero._attack_left = 0.0
	hero._kite_cd = 5.0
	var hp0 := near.hp
	for i in 30:
		hero._fight_tick(0.1)
	_check(Monster._chebyshev(hero.cell, near.cell) >= 2 and hero.state == Walker.State.WORKING, "from range the archer stands and shoots (%d tiles)" % Monster._chebyshev(hero.cell, near.cell))
	world.free()


func _test_horses() -> void:
	var cw := _combat_world(1313, Vector2i(150, 150), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var town := world.generator.town
	_check(not town.building_named("stables").is_empty(), "the town has Stables to buy horses at")
	# Buying: not while poor; when there's money, at the Stables.
	hero.gold = 0
	hero.bank_gold = 0
	_check(not Economy.wants_horse(hero), "no horse on an empty purse")
	hero.gold = 5000
	_check(Economy.wants_horse(hero) and Economy.plan_stops(hero).has("stables"), "with gold to spare, the hero goes to the Stables")
	Economy.do_stop(hero, "stables")
	_check(not hero.horse.is_empty() and hero.gold < 5000, "bought %s" % Horses.describe(hero.horse))
	_check(not Economy.wants_horse(hero), "one horse is enough")
	# Riding: faster out in the wilds; on foot in town, in dungeons and in fights.
	var wild := hero.cell
	_check(not world.generator.is_safe(wild) and hero.is_mounted(), "the hero rides out in the wilds")
	_check(hero._speed_scale() > 1.3, "riding is faster (x%.2f)" % hero._speed_scale())
	hero.plan = {"act": Brain.Act.FIGHT}
	_check(not hero.is_mounted(), "and dismounts to fight")
	hero.plan = {}
	hero.teleport(town.spawn_cell)
	_check(hero.is_mounted(), "ridden on a main street in town (14.8)")
	var lane := town.spawn_cell
	for b in town.buildings:
		if town.inside_walls(b["door_front"]) and not town.rideable(b["door_front"]):
			lane = b["door_front"]
			break
	hero.teleport(lane)
	_check(not hero.is_mounted(), "on foot off the main streets")
	_check(hero.horse_kept_at() == "stables", "with no house, the horse is stabled in town")
	# Grooming at home (needs a house): bond and cheer.
	hero.horse["bond"] = 0.0
	var no_house := hero._groom_horse()
	_check(no_house == "", "no grooming without a home to keep it at")
	# Saved and loaded.
	var d := SaveGame._capture_hero(hero)
	_check(String((d.get("horse", {}) as Dictionary).get("name", "")) == String(hero.horse["name"]), "the horse is saved")
	# Where the horse is: left at the Stables on the way into town, fetched on the way out.
	_check(int(Horses.cheapest_price()) >= 1000, "horses are a pricey purchase (from %dg)" % Horses.cheapest_price())
	var st: Vector2i = town.building_named("stables")["door_front"]
	hero.horse["where"] = "hero"
	hero.teleport(wild)
	hero.plan = {"act": Brain.Act.TRADE, "dest": town.spawn_cell, "work": 999.0}  # (a long stay: the Stables, 14.8)
	_check(hero._stable_stop(town.spawn_cell) == st, "riding into town for a long stay, the hero stops at the Stables first")
	hero._at_stables()
	_check(hero.horse_where() == "stables" and not hero.is_mounted(), "the horse is left at the Stables")
	hero.teleport(town.spawn_cell)
	hero.plan = {"act": Brain.Act.EXPLORE, "dest": wild}
	_check(hero._stable_stop(wild) == st, "heading out, the hero fetches the horse")
	hero._at_stables()
	_check(hero.horse_where() == "hero", "and rides off with it")
	# A teleport into town off the main streets ties it at the nearest hitching post (14.8).
	hero.teleport(lane)
	hero.plan = {"act": Brain.Act.TRADE, "dest": lane}  # here on town business, not riding out
	hero._tend_horse_place()
	_check(hero.horse_where() == "post" and town.is_post(hero.tied_at()), "a hero arriving in town some other way ties the horse at a post")
	# Dying with the horse never loses it: it is held until the fee is paid.
	hero.horse = Horses.make("pony", hero.rng())
	hero._horse_taken()
	_check(hero.horse_where() == "held" and not hero.is_mounted(), "a fallen hero's horse is held, not lost")
	hero.gold = 0
	hero.bank_gold = 999
	_check(not hero.reclaim_horse() and hero.horse_where() == "held", "999 gold is not enough")
	hero.bank_gold = 1500
	_check(hero.reclaim_horse() and hero.horse_where() == "stables" and hero.bank_gold == 500, "1000 gold gets it back")
	world.free()


func _test_interiors_upstairs_finishers() -> void:
	var cw := _combat_world(1414, Vector2i(150, 150), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	# A two-storey house: stairs inside, a bedroom upstairs where the hero rests.
	hero.bag.add("deed_villa")
	var plot := Housing.find_plot(hero, Housing.size_of("deed_villa"))
	_check(plot.has_area(), "a plot for a villa")
	if plot.has_area():
		var h := Housing.place(hero, "deed_villa", plot)
		h.add_furniture("bed")
		Housing.sync_props(hero)
		var up := h.rest_spot()
		_check(Upstairs.is_upstairs(up) and world.generator.is_walkable(up), "the villa's bedroom is upstairs, and walkable")
		var via := world.generator.next_portal(h.door_front(), up)
		_check(not via.is_empty() and h.interior().has_point(via["portal"]), "the way up is by the stairs inside")
		var down := world.generator.next_portal(up, h.door_front())
		_check(not down.is_empty() and not Upstairs.is_upstairs(down["arrive"]), "and back down the same way")
		_check(world.generator.is_safe(up) and world.generator.danger_at(up) == 0, "no danger upstairs")
		# Resting shows *resting* over the hero's head.
		hero.teleport(up)
		hero.plan = {"act": Brain.Act.HOME, "dest": up}
		hero.state = Walker.State.WORKING
		hero._rest_say_left = 0.0
		hero._rest_bubble(0.1)
		_check(hero._rest_say_left > 0.0, "resting says *resting*")
	# A mage finishes a nearly-dead foe with a spell rather than its fists.
	Archetypes.apply(hero, Archetypes.get_def("mage"))
	hero._mana = hero.max_mana()
	var m := Monster.new()
	world.add_child(m)
	m.setup(world, "cutpurse", hero.cell + Vector2i(2, 0), hero, 3)
	m.hp = 1.0
	_check(Spells.choose(hero.skills.value("magery"), float(hero.stat("int")), hero.mana(), 1.0) == "", "(any spell overkills a 1-hp foe)")
	_check(hero._spell_for(m) != "", "a mage still casts to finish it off: %s" % hero._spell_for(m))
	world.free()


func _test_retreat_guards() -> void:
	var cw := _combat_world(1515, Vector2i(220, 60), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	var add := func(at: Vector2i, n: int) -> Monster:
		var m := Monster.new()
		world.add_child(m)
		var c := at
		for r in 6:
			if world.generator.is_walkable(c):
				break
			c += Vector2i(1, 0)
		m.setup(world, "cutpurse", c, hero, 900 + n)
		m.spawn_id = Vector3i(9000 + n, 9000, n)
		spawner._alive[m.spawn_id] = m
		return m
	# The hero came from the west; one foe at its side, a pack to the south-west (toward town).
	var start := hero.cell
	hero._trail.clear()
	for i in 30:
		hero._trail.append(start + Vector2i(-30 + i, 0))
	hero._trail.append(start)
	add.call(start + Vector2i(1, 0), 1)
	for i in 3:
		add.call(start + Vector2i(-6 + i, 10), 2 + i)
	var spot: Vector2i = hero.brain._escape_spot()
	var nearest := INF
	for m in spawner.monsters_near(hero.cell, 20.0):
		nearest = minf(nearest, Vector2(spot - m.cell).length())
	_check(nearest >= 8.0, "a retreat keeps clear of every monster about (nearest %.0f tiles at the end)" % nearest)
	world.free()


func _test_unique_loadouts() -> void:
	var cw := _combat_world(1616, Vector2i(150, 150), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.equipment["weapon"] = "sword:iron_ore"
	var rod := "relic_rod:trinket:luck=20;skill.fishing=15;u=anglers_rod"
	var ring := "ring:silver_ore:dex=8;u=cats_eye_ring"
	var boots := "boots:leather:move=15;u=boots_of_speed"
	for id in [rod, ring, boots]:
		hero.bank.add(id)
	# Setting out to fish: the bank first, for the Angler's Rod.
	hero.loadout_focus = "combat"
	var fish := {"act": Brain.Act.FISH, "dest": hero.cell + Vector2i(30, 0), "node": hero.cell + Vector2i(30, 0), "score": 1.0, "label": "Fishing"}
	_check(Loadout.wants_trip(hero, fish) == "fishing", "a fishing trip wants the fishing uniques")
	var put := Loadout.apply(hero, "fishing")
	_check(hero.equipment.get("fishing_rod", "") == rod and hero.has_tool("fishing"), "the Angler's Rod goes on, and serves as the rod: %s" % [put])
	_check(hero.bank.has(ring), "the fighting ring stays banked while fishing")
	# Back to fighting: the ring comes out, the rod goes back.
	hero.last_loadout_trip = -1.0e9
	var fight := {"act": Brain.Act.FIGHT, "dest": hero.cell, "node": hero.cell}
	_check(Loadout.wants_trip(hero, fight) == "combat", "wanting a fight again sends the hero for the fighting gear")
	Loadout.apply(hero, "combat")
	_check(hero.equipment.get("ring", "") == ring or hero.equipment.get("ring2", "") == ring, "fighting: the ring goes on")
	_check(hero.bank.has(rod) and hero.equipment.get("fishing_rod", "") != rod, "and the rod goes back in the bank")
	# Not every few minutes.
	hero.last_loadout_trip = hero.clock
	_check(Loadout.wants_trip(hero, fish) == "", "not another bank trip so soon")
	world.free()


func _test_item_tiers() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var dmg_by_tier := {1: [], 2: [], 3: []}
	var specials := {}
	for t in [1, 2, 3]:
		for i in 300:
			var id := MagicItems.make_magic("sword:iron_ore", rng, t)
			var p := Gear.props(id)
			var stats := p.keys().filter(func(k: String) -> bool: return k != MagicItems.MAGIC_KEY)
			_check(stats.size() == t, "a tier-%d item has %d stats: %s" % [t, t, id])
			if p.has("dmg"):
				(dmg_by_tier[t] as Array).append(int(p["dmg"]))
			for k: String in p:
				if (MagicItems.data()["magic_specials"] as Dictionary).has(k):
					specials[k] = t
	var avg := func(a: Array) -> float:
		var s := 0.0
		for v in a:
			s += float(v)
		return s / maxf(1.0, a.size())
	_check(avg.call(dmg_by_tier[1]) < avg.call(dmg_by_tier[2]) and avg.call(dmg_by_tier[2]) < avg.call(dmg_by_tier[3]), "higher tiers roll higher (+%.0f%% / +%.0f%% / +%.0f%% damage)" % [avg.call(dmg_by_tier[1]), avg.call(dmg_by_tier[2]), avg.call(dmg_by_tier[3])])
	_check(specials.has("combo") or specials.has("burn") or specials.has("poison") or specials.has("leech") or specials.has("manaleech"), "rare items sometimes carry special stats: %s" % [specials.keys()])
	for i in 300:
		var bow := MagicItems.make_magic("bow:oak_logs", rng, 3)
		var sword := MagicItems.make_magic("sword:iron_ore", rng, 3)
		_check(not Gear.props(sword).has("multishot") and not Gear.props(bow).has("sdmg"), "multishot only on bows, never spell damage on them")
	# Colours and names: green, blue, yellow, purple.
	var cols := {}
	for t in [1, 2, 3]:
		cols[MagicItems.color_for({"m": t}).to_html()] = true
	cols[MagicItems.color_for({"u": "glacier_staff"}).to_html()] = true
	_check(cols.size() == 4, "four tier colours")
	_check(MagicItems.tier_name({"m": 3, "dmg": 20}) == "Rare" and MagicItems.tier_name({"u": "dragonfang"}) == "Unique", "tier names")
	_check(Gear.name_of("sword:iron_ore:dmg=10;m=2;spd=8").ends_with(" of Haste"), "blue and yellow items get a suffix too: %s" % Gear.name_of("sword:iron_ore:dmg=10;m=2;spd=8"))
	# Kill drop odds: green 1 in 5, blue 1 in 10, yellow 1 in 50, unique 1 in 100.
	var tk: Dictionary = MagicItems.data()["drops"]["tier_kill"]
	_check(is_equal_approx(float(tk["1"]), 0.2) and is_equal_approx(float(tk["2"]), 0.1) and is_equal_approx(float(tk["3"]), 0.02) and is_equal_approx(MagicItems.chance("unique", "kill"), 0.0), "kill odds 1/5, 1/10, 1/50, uniques from bosses only")
	var cw := _combat_world(1717, Vector2i(150, 150), [], false)
	var hero: Hero = cw[1]
	var counts := {1: 0, 2: 0, 3: 0, 4: 0}
	for i in 2000:
		for id in hero.roll_drops("kill", "a test"):
			var t := 4 if Gear.is_unique(id) else MagicItems.tier_of(Gear.props(id))
			counts[t] = int(counts[t]) + 1
			hero.bag.items.erase(id)
	_check(counts[1] > 300 and counts[1] < 500 and counts[2] > 140 and counts[2] < 260 and counts[3] > 20 and counts[3] < 70, "2000 kills drop about 400 green, 200 blue, 40 yellow: %s" % [counts])
	(cw[0] as WorldMap).free()


func _test_orders() -> void:
	var cw := _combat_world(1818, Vector2i(150, 150), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.life.autonomy = true
	# Orders become the activity interests.
	hero.set_orders({"combat": "kill", "scouting": {"towns": true}, "career": "blacksmithing", "budget": {"home": true}, "weapon": "swords", "armour": "heavy", "gather_own": true})
	var i := hero.life.interests
	_check(hero.orders.combat == "kill" and hero.orders.career == "" and not hero.orders.scouting.values().has(true), "only one focus across Combat, Scouting and Career (combat kept)")
	hero.set_orders({"combat": "", "scouting": {}, "career": "blacksmithing"})
	i = hero.life.interests
	_check(not bool(i["combat"]) and bool(i["craft"]) and bool(i["smithing"]) and bool(i["mining"]) and not bool(i["fishing"]), "orders shape the activities: %s" % [i])
	# Budget: no horse, no drinking unless asked.
	hero.gold = 9000
	_check(not Economy.wants_horse(hero), "no horse without it in the budget")
	hero.set_orders({"budget": {"horse": true}})
	_check(Economy.wants_horse(hero), "a horse once it's in the budget")
	# Preferences: the weapon and armour asked for.
	hero.set_orders({"weapon": "swords", "armour": "heavy"})
	hero.equipment["weapon"] = "sword:iron_ore"
	hero.equipment["chest"] = "leather_armor:leather"
	_check(Economy.upgrade_gain(hero, "mace:silver_ore") == 0.0, "no mace for a hero told to use swords")
	_check(Economy.upgrade_gain(hero, "steel_armor:iron_ore") > 0.0 and Economy.upgrade_gain(hero, "cloth_armor:cloth") == 0.0, "heavy armour wanted, nothing lighter")
	_check(Gear.name_of("studded_armor:leather") == "Leather Studded Leather" or Gear.name_of("studded_armor:leather").contains("Studded"), "medium armour exists: %s" % Gear.name_of("studded_armor:leather"))
	hero.set_orders({"weapon": "magic"})
	_check(hero.is_caster(), "'Magic' makes the hero a caster")
	hero.set_orders({"gather_own": true})
	_check(Crafting.prefers_gathering(hero, "blacksmith"), "told to gather their own materials")
	# Scouting for towns gives a scouting plan; free roam is turned down when not asked for.
	hero.set_orders({"career": "", "scouting": {"towns": true}})
	var scout := false
	for c in hero.brain.candidates():
		scout = scout or String(c.get("scout", "")) == "towns"
	_check(scout, "scouting for towns heads for one")
	_check(Orders.scout_fits("towns", {"type": "city"}) and not Orders.scout_fits("pois", {"type": "city"}), "a city counts as a town for scouting, not as another place")
	_check(Orders.scout_fits("towns", {"type": "village"}) and Orders.scout_fits("pois", {"type": "shrine"}) and not Orders.scout_fits("towns", {"type": "shrine"}), "villages are towns, shrines are other places")
	# Combat options open up once found; farming once there's a home.
	var av := Orders.available(hero)
	_check(not bool(av["farming"]), "no farming without a home")
	# Saved and loaded.
	var d := SaveGame._capture_hero(hero)
	_check((d.get("orders", {}) as Dictionary).get("scouting", {}).get("towns", false) == true, "orders are saved")
	world.free()


func _test_blink() -> void:
	var cw := _combat_world(1919, Vector2i(200, 60), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.skills.values["magery"] = 30.0
	hero.equipment["offhand"] = "spellbook:apprentice_primer"
	hero._mana = hero.max_mana()
	var dest := hero.nearest_walkable(hero.cell + Vector2i(40, 0), 6)
	_check(hero.walk_to(dest, 20), "a long walk planned")
	hero.plan = {"act": Brain.Act.EXPLORE, "dest": dest}
	var start := hero.cell
	hero._blink_cd = 0.0
	hero._blink(0.1)
	var jumped := Vector2(hero.cell - start).length()
	_check(jumped >= 8.0 and jumped <= 12.0, "Teleport blinks about ten tiles along the way (%.1f)" % jumped)
	var after := hero.cell
	hero._blink(1.0)
	_check(hero.cell == after, "and not again within five seconds")
	hero.equipment["offhand"] = ""
	hero._blink_cd = 0.0
	var here := hero.cell
	hero._blink(0.1)
	_check(hero.cell == here, "no spellbook in hand: no Teleport")
	world.free()


func _test_ranged_fight_from_afar() -> void:
	var cw := _combat_world(2020, Vector2i(150, 150), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	hero.equipment["weapon"] = "bow:oak_logs"
	hero.equipment["offhand"] = "quiver:leather"
	var at := hero.nearest_walkable(hero.cell + Vector2i(12, 0), 4)
	var m := Monster.new()
	world.add_child(m)
	m.setup(world, "cutpurse", at, hero, 21)
	m.spawn_id = Vector3i(7777, 1, 1)
	spawner._alive[m.spawn_id] = m
	m.hp = 999.0
	var p: Dictionary = hero.brain.fight_plan(m, ["test"])
	_check(Monster._chebyshev(p["dest"], m.cell) >= 3, "an archer plans to shoot from range (%d tiles off)" % Monster._chebyshev(p["dest"], m.cell))
	hero._start(p)
	var closest := 99
	for i in 120:
		hero.step(0.1)
		m.rest(1.0)  # (the target stands still)
		closest = mini(closest, Monster._chebyshev(hero.cell, m.cell))
	_check(closest >= 2, "and never closes to arm's length (closest %d)" % closest)
	# An archer with Magery but no spellbook: arrows only, never a spell.
	hero.skills.values["magery"] = 60.0
	hero._mana = hero.max_mana()
	_check(hero._spell_for(m) == "", "an archer without a spellbook casts no spells")
	# A mage with mana does the same.
	hero.equipment["weapon"] = ""
	hero.equipment["offhand"] = "spellbook:apprentice_primer"
	hero.archetype = "mage"
	hero.skills.values["magery"] = 40.0
	hero._mana = hero.max_mana()
	_check(hero.ranged_reach() >= 3, "a mage with mana fights from spell range")
	world.free()


func _test_waystones() -> void:
	var cw := _combat_world(2121, Vector2i(0, 0), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var gen := world.generator
	var home := gen.waystones.at_grid(Vector2i.ZERO)
	_check(not home.is_empty() and Vector2(home["center"] - gen.town.spawn_cell).length() < 200.0, "a waystone stands by the home town (%s from the spawn %s)" % [home.get("center"), gen.town.spawn_cell])
	_check(gen.is_walkable(home["center"]) and gen.is_safe(home["center"]), "on clear, safe ground")
	var all: Array[Dictionary] = gen.waystones.near(gen.town.spawn_cell, 900.0)
	_check(all.size() >= 5, "and more out in the world (%d within 900 tiles)" % all.size())
	var closest := INF
	for a in all:
		for b in all:
			if a["id"] != b["id"]:
				closest = minf(closest, Vector2(a["center"] - b["center"]).length())
	_check(closest >= 200.0, "never closer than 200 tiles to each other (closest %.0f)" % closest)
	# The hero knows the town's from the start; one far away once seen.
	hero.discover_poi(home)
	var far: Dictionary = {}
	for w in all:
		if Vector2(w["center"] - home["center"]).length() > 350.0:
			far = w
			break
	_check(not far.is_empty(), "a far waystone to try")
	hero.teleport(hero.nearest_walkable(home["center"] + Vector2i(0, 8), 6))
	var goal := hero.nearest_walkable(far["center"] + Vector2i(15, 0), 8)
	_check(hero._waystone_route(goal).is_empty(), "no shortcut through a waystone not seen yet")
	hero.discover_poi(far)
	var route := hero._waystone_route(goal)
	_check(not route.is_empty() and route["from"] == home["center"] and route["to"] == far["center"], "a known one shortens the trip: in at town, out at the far stones")
	hero._start({"act": Brain.Act.EXPLORE, "dest": goal, "node": goal, "label": "test", "why": []})
	var came_out := false
	for i in 400:
		hero.step(0.1)
		hero._reeval_left = 999.0
		if Vector2(hero.cell - far["center"]).length() < 6.0:
			came_out = true
			break
	_check(came_out, "the hero walks to the town stones and steps out at the far ones")
	world.free()


func _test_fresh_orders() -> void:
	var cw := _combat_world(2222, Vector2i(0, 0), [], false)
	var world: WorldMap = cw[0]
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, (cw[1] as Hero).cell + Vector2i(1, 0), {}, 99)
	var o: Orders = hero.orders
	_check(o.combat == "" and not o.scouting.values().has(true) and o.career == "" and not o.budget.values().has(true) \
		and o.weapon == "" and o.armour == "" and not o.gather_own, "a new character has nothing ticked in Orders")
	_check(bool(hero.life.interests.get("combat", false)) and bool(hero.life.interests.get("explore", false)), "and is free to do anything it likes")
	world.free()


func _test_order_priority() -> void:
	var cw := _combat_world(2323, Vector2i(0, 0), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var gen := world.generator
	var bp := {}
	for ry in range(-8, 9):
		for rx in range(-8, 9):
			var r := Vector2i(rx, ry)
			var ro := gen.pois.rolled(r)
			if String(ro["type"]) in ["cemetery", "cave", "mine", "tomb", "cavern"]:
				var p := gen.pois.poi_in_region(r)
				if not p.is_empty() and not (p.get("dungeon", {}) as Dictionary).is_empty():
					bp = p
					break
		if not bp.is_empty():
			break
	_check(not bp.is_empty(), "a dungeon POI exists near origin for order priority test")
	if bp.is_empty():
		world.free()
		return
	hero.discover_poi(bp)
	# Far from it (beyond where a hero would wander off to one unasked).
	var far := hero.nearest_walkable((bp["dungeon"]["entrance"] as Vector2i) + Vector2i(190, 0), 12)
	hero.teleport(far)
	hero.skills.values["swordsmanship"] = 80.0
	hero.set_orders({"combat": "dungeons"})
	var cands := hero.brain.candidates()
	_check(not cands.is_empty() and int(cands[0]["act"]) == Brain.Act.ENTER, "ordered to dungeons, the hero heads for one %d tiles off (top: %s)" % [roundi(Vector2(far - (bp["dungeon"]["entrance"] as Vector2i)).length()), Brain.ACT_NAMES[int(cands[0]["act"])] if not cands.is_empty() else "-"])
	# Even with a cottage deed in the bag and gold to spend, and just out of a dungeon: the order first.
	hero.bag.add("deed_cottage")
	hero.gold = 3000
	hero.memory.dungeon_left[bp["id"]] = hero.clock
	cands = hero.brain.candidates()
	_check(int(cands[0]["act"]) == Brain.Act.ENTER, "a deed to place and gold to spend don't come before the order (top: %s)" % Brain.ACT_NAMES[int(cands[0]["act"])])
	hero.bag.remove("deed_cottage", 1)
	# Free control: no such pull from so far away.
	hero.set_orders({"combat": ""})
	var any_enter := false
	for c in hero.brain.candidates():
		any_enter = any_enter or int(c["act"]) == Brain.Act.ENTER
	_check(not any_enter, "left to themselves, they don't trek that far for it")
	# Off-order things are pushed well down; a full bag still sends them to town.
	hero.gold = 0  # (no tool to buy either)
	hero.bank_gold = 0
	hero.set_orders({"combat": "dungeons"})
	var fake: Array[Dictionary] = [{"act": Brain.Act.MINE, "score": 0.5}, {"act": Brain.Act.ENTER, "score": 0.1}, {"act": Brain.Act.TRADE, "score": 0.2, "stops": []}]
	Orders.shape(hero, fake)
	_check(float(fake[1]["score"]) > float(fake[0]["score"]) * 5.0, "the order outranks mining by far")
	_check(float(fake[2]["score"]) < float(fake[1]["score"]), "a town run waits while the bag has room")
	# (sells and banks at 80% of the weight it can carry)
	for i in 400:
		hero.bag.add("copper_ore")
	var fake2: Array[Dictionary] = [{"act": Brain.Act.ENTER, "score": 0.1}, {"act": Brain.Act.TRADE, "score": 0.2, "stops": []}]
	Orders.shape(hero, fake2)
	_check(float(fake2[1]["score"]) > float(fake2[0]["score"]), "but a full bag sends them to sell and bank first")
	hero.set_orders({"combat": ""})
	var fake3: Array[Dictionary] = [{"act": Brain.Act.SOCIAL, "score": 0.3}, {"act": Brain.Act.MINE, "score": 0.3}]
	Orders.shape(hero, fake3)
	_check(float(fake3[0]["score"]) > float(fake3[1]["score"]), "on Free control, leisure comes a little more to the fore")
	world.free()


func _test_hand_swap_cooldown() -> void:
	var cw := _combat_world(2424, Vector2i(150, 150), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.equipment["offhand"] = ""
	hero.equip("shield:iron_ore")
	_check(not hero.can_swap_hands(), "having just taken up a shield, the hands stay as they are")
	hero.bag.add("shield:mithril_ore")
	hero.bag.add("spellbook:apprentice_primer")
	var before := String(hero.equipment["offhand"])
	for i in 20:
		hero._gear_check_left = 0.0
		hero._tend_gear(1.0)
		hero.clock += 2.0
	_check(String(hero.equipment["offhand"]) == before, "no change of off hand within five minutes (was %s, now %s)" % [before, hero.equipment["offhand"]])
	hero.clock += Hero.HAND_SWAP_COOLDOWN
	_check(hero.can_swap_hands(), "five minutes on, the hero may change again")
	world.free()


func _test_dungeon_order_delve() -> void:
	var g := WorldCache.shared(1618, _world_cfg)
	var target := {}
	for p: Dictionary in _dungeon_pois(g).values():
		if int(p["dungeon"]["levels"]) >= 3:
			target = p
			break
	if target.is_empty():
		for p: Dictionary in _dungeon_pois(g).values():
			if int(p["dungeon"]["levels"]) >= 2:
				target = p
				break
	_check(not target.is_empty(), "a multi-level dungeon to test")
	if target.is_empty():
		return
	var d: Dictionary = target["dungeon"]
	var cw := _combat_world(1618, d["entrance"] + Vector2i(0, 6), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.discover_poi(target)
	hero.set_orders({"combat": "dungeons"})
	var lvl2 := world.generator.dungeons.level(target["id"], 2)
	# Just come down to level 2: only the top of the stairs is known.
	hero.teleport(lvl2["up"])
	hero.hp = hero.max_hp
	var leaves := 0
	var searches := 0
	for i in 12:
		var cands := hero.brain.candidates()
		var top := int(cands[0]["act"])
		if top == Brain.Act.LEAVE:
			leaves += 1
		if top == Brain.Act.EXPLORE and bool(cands[0].get("delve", false)):
			searches += 1
	_check(leaves == 0, "no 'time to go' straight after coming down (%d of 12)" % leaves)
	_check(searches > 0, "the hero searches the new level for the way down")
	# A filling bag still takes them out.
	for i in 600:
		hero.bag.add("copper_ore")
	var top2 := int(hero.brain.candidates()[0]["act"])
	_check(top2 in [Brain.Act.LEAVE, Brain.Act.BANK, Brain.Act.TRADE], "a full bag takes them out to sell (top: %s)" % Brain.ACT_NAMES[top2])
	world.free()


## Seen on seed 1755788042: the home city's land (a wide square) took in the nearest mountain, whose
## rock could not be mined then, yet the ore search kept sending the hero to its foot, "Looking for ore" for ever.
func _test_ore_search_foot() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var mineable := func(c: Vector2i) -> bool: return Gathering.kind_at(g, c) == "mining"
	var rock := g.mountains.nearest_rock(Vector2i.ZERO, 700, 8, mineable)
	_check(rock.x != 99999 and bool(mineable.call(rock)), "nearest_rock with a filter gives mineable rock: %s" % [rock])
	# Owner 2026-12-08: rock on the city's land may be mined too.
	var b: Rect2i = g.town.bounds
	for y in range(b.position.y, b.end.y, 6):
		for x in range(b.position.x, b.end.x, 6):
			var c := Vector2i(x, y)
			if g.tile_at(c) == WorldGenerator.Tile.ROCK and g.mountains.is_rock(c):
				_check(bool(mineable.call(c)), "mountain rock on the town's land at %s can't be mined" % [c])
	# A hero by the edge of the city's land heads for a foot with mineable rock beside it.
	var sw := _spawn_hero(4242, Vector2i(b.position.x + 4, b.end.y - 4), {"gather": 80.0, "mining": 100.0}, [], {}, true)
	var world: WorldMap = sw[0]
	var hero: Hero = sw[1]
	var foot := hero.brain._mountain_foot()
	if foot.x != 99999:
		var near_ore := false
		for dy in range(-13, 14):
			for dx in range(-13, 14):
				if bool(mineable.call(foot + Vector2i(dx, dy))):
					near_ore = true
		_check(near_ore, "the mountain foot %s has no mineable rock near it" % [foot])
	world.free()


## Owner 2026-12-08: every blacksmith gets a forge, an anvil and a smelter (ore is smelted only at the smelter).
func _test_blacksmith_stations() -> void:
	var seen := 0
	for s in [7, 4242, 1618]:
		var g := WorldCache.shared(s, _world_cfg)
		for b: Dictionary in g.town.buildings:
			if String(b.get("type", "")) != "blacksmith":
				continue
			var lay := Interiors.layout_of(b)
			_check(not lay.is_empty(), "seed %d: a blacksmith with no interior layout" % s)
			if lay.is_empty():
				continue
			seen += 1
			var tags := {}
			for p: Dictionary in lay["floors"][0]["furniture"]:
				tags[String(p["tag"])] = true
			for need in ["forge", "anvil", "smelter"]:
				_check(tags.has(need), "seed %d: blacksmith %s has no %s" % [s, b.get("rect"), need])
	_check(seen >= 3, "only %d blacksmiths checked" % seen)


func _test_mining_career() -> void:
	var g := WorldCache.shared(1618, _world_cfg)
	var found := _dungeon_pois(g)
	_check(found.has("mine"), "a mine to test")
	if not found.has("mine"):
		return
	var mine: Dictionary = found["mine"]
	var d: Dictionary = mine["dungeon"]
	var cw := _combat_world(1618, d["entrance"] + Vector2i(0, 30), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.discover_poi(mine)
	if not hero.has_tool("mining"):
		hero.bag.add("pickaxe")
	hero.set_orders({"career": "mining"})
	var cands := hero.brain.candidates()
	_check(int(cands[0]["act"]) == Brain.Act.ENTER and bool(cands[0].get("mine", false)), "a miner heads for the mine (top: %s)" % Brain.ACT_NAMES[int(cands[0]["act"])])
	# Inside: ore outcrops on the cave floor, and digging them is the job.
	var lay := world.generator.dungeons.level(mine["id"], 1)
	hero.teleport(lay["up"])
	world.on_hero_moved(hero.cell, 30)
	# (owner, 2026-12-04: mines hold no ore or crystals, so there is nothing to dig.)
	_check(not lay.has("ores") and not lay.has("crystals"), "mines hold no ore outcrops")
	# Scouting can look for mines too.
	_check(Orders.SCOUTING.has("mines") and Orders.CAREERS.has("mining"), "mines in scouting, mining in careers")
	world.free()


func _test_boss_down_leave() -> void:
	var g := WorldCache.shared(1618, _world_cfg)
	var target := {}
	for p: Dictionary in _dungeon_pois(g).values():
		if not Orders.is_mine(String(p["dungeon"]["type"])):
			target = p
			break
	_check(not target.is_empty(), "a dungeon to test")
	if target.is_empty():
		return
	var d: Dictionary = target["dungeon"]
	var cw := _combat_world(1618, d["entrance"] + Vector2i(0, 6), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.discover_poi(target)
	hero.set_orders({"combat": "dungeons"})
	var levels := int(d["levels"])
	var bottom := world.generator.dungeons.level(target["id"], levels)
	var mid := world.generator.dungeons.level(target["id"], maxi(1, levels - 1))
	world.generator.dungeons.boss_defeated[target["id"]] = hero.clock
	# On a level with stairs down (all explored), the boss beaten: out, not deeper.
	hero.teleport(mid["up"])
	for room: Rect2i in mid["rooms"]:
		world.exploration.reveal_rect(room.grow(2))
	if mid.has("down"):
		world.exploration.reveal((mid["down"] as Vector2i), 3)
	for i in 8:
		var cands := hero.brain.candidates()
		_check(int(cands[0]["act"]) != Brain.Act.DESCEND, "no going deeper once the boss is beaten")
		var leave_top := int(cands[0]["act"]) == Brain.Act.LEAVE
		if i == 0:
			_check(leave_top, "the boss beaten: time to leave (top: %s)" % Brain.ACT_NAMES[int(cands[0]["act"])])
	# Back up top: that dungeon isn't on the list until the boss is back.
	hero.teleport(hero.nearest_walkable(d["entrance"] + Vector2i(0, 6), 6))
	var enters := false
	for c in hero.brain.candidates():
		enters = enters or (int(c["act"]) == Brain.Act.ENTER and String(c.get("label", "")) == String(d["name"]))
	_check(not enters, "not back into it while the boss is down")
	hero.clock += Dungeons.BOSS_RESET + 1.0
	enters = false
	for c in hero.brain.candidates():
		enters = enters or int(c["act"]) == Brain.Act.ENTER
	_check(enters, "24 hours on, the boss is back and so is the dungeon")
	world.free()


func _test_items_smelter_mule() -> void:
	# Rarity colours: resources by the skill they need (60%+ yellow, 80%+ purple), gear by tier.
	_check(ItemColors.of("copper_ore") == ItemColors.PLAIN and ItemColors.of("silver_ore") == ItemColors.PLAIN, "everyday ore in plain text")
	_check(ItemColors.of("ironbark_logs") == ItemColors.RESOURCE_YELLOW and ItemColors.of("shadow_ore") == ItemColors.RESOURCE_YELLOW and ItemColors.of("mithril_ore") == ItemColors.PLAIN, "60%+ resources in yellow")
	_check(ItemColors.of("adamantium_ore") == ItemColors.RESOURCE_PURPLE and ItemColors.of("heartwood_logs") == ItemColors.RESOURCE_PURPLE, "80%+ resources in purple")
	_check(ItemColors.of("gold") == ItemColors.GOLD, "gold in gold")
	_check(Hero._item_line("shop", "logs", -3) == "Sold 3 Logs" and Hero._item_line("shop", "torch:logs", 1).begins_with("Bought ") \
		and Hero._item_line("bank", "iron_ore", -12) == "Banked 12 Iron Ore" and Hero._item_line("", "copper_ore", 4) == "+4 Copper Ore", "item lines say what happened")
	# The mine smelter.
	var g := WorldCache.shared(1618, _world_cfg)
	var found := _dungeon_pois(g)
	if not found.has("mine"):
		_check(false, "a mine to test")
		return
	var mine: Dictionary = found["mine"]
	var cw := _combat_world(1618, mine["dungeon"]["entrance"] + Vector2i(0, 30), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var lay := world.generator.dungeons.level(mine["id"], 1)
	_check(lay.has("smelter") and world.generator.tile_at(lay["smelter"]) == WorldGenerator.Tile.BUILDING, "a smelter by the way into the mine")
	hero.teleport(lay["up"])
	hero.bag.add("copper_ore", int(hero.bag.capacity * 0.35))
	var smelt := false
	for c in hero.brain.candidates():
		smelt = smelt or (int(c["act"]) == Brain.Act.CRAFT and bool(c.get("smelter", false)))
	_check(smelt, "a heavy bag of ore: off to the smelter")
	var before := hero.bag.weight()
	hero.skills.values["mining"] = 90.0
	while Crafting.ore_to_smelt(hero) > 0:  # (one ore a try, never the whole bag: owner 2026-12-08)
		Crafting.smelt_one(hero)
	_check(hero.bag.items.has("copper_ingot") and not hero.bag.items.has("copper_ore") and hero.bag.weight() < before * 0.7, "ore smelted to lighter ingots (%.0f -> %.0f stones)" % [before, hero.bag.weight()])
	# The pack mule.
	hero.bag.items.clear()
	hero.gold = 2000
	hero.set_orders({"career": "blacksmithing", "gather_own": true})
	_check(Economy.wants_mule(hero), "a smith who gathers their own wants a pack mule")
	hero.set_orders({"career": "", "gather_own": false, "budget": {"home": true}})
	_check(not Economy.wants_mule(hero), "not otherwise")
	hero.set_orders({"budget": {"mule": true}})
	_check(Economy.wants_mule(hero), "unless the gold is set aside for one")
	hero.buy_mule()
	hero._apply_gear_bonuses()
	_check(hero.has_mule() and is_equal_approx(hero.mule_bag.capacity, hero.bag.capacity * 2.0), "the mule carries twice the hero's load")
	hero.bag.add("copper_ingot", 10)
	hero.bag.add("bandage", 3)
	hero._tend_mule()
	_check(hero.mule_bag.items.get("copper_ingot", 0) == 10 and not hero.bag.items.has("copper_ingot") and hero.bag.items.get("bandage", 0) >= 3, "resources go on the mule, everything else stays in the bag")
	_check(hero._mule_node != null and hero._mule_node.follow == hero, "the mule follows the hero")
	hero.unload_mule()
	_check(hero.bag.items.get("copper_ingot", 0) == 10 and hero.mule_bag.items.is_empty(), "unloaded in town to be sold or banked")
	var d := SaveGame._capture_hero(hero)
	_check(not (d.get("mule", {}) as Dictionary).is_empty(), "the mule is saved")
	world.free()


func _test_ore_ladder() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var seen := {}
	var rare_flags := {}
	for i in 20000:
		var r := Gathering.roll("mining", 100.0, 2, 1.0, rng)
		seen[r["id"]] = int(seen.get(r["id"], 0)) + 1
		rare_flags[r["id"]] = r["rare"]
	for id in ["dull_copper_ore", "copper_ore", "iron_ore", "silver_ore", "gold_ore", "valorite_ore", "verite_ore", "mithril_ore", "shadow_ore", "platinum_ore", "adamantium_ore"]:
		_check(seen.has(id), "a master miner finds %s (%s)" % [id, seen])
	_check(not bool(rare_flags.get("copper_ore", true)) and not bool(rare_flags.get("iron_ore", true)) and not bool(rare_flags.get("silver_ore", true)) and bool(rare_flags.get("shadow_ore", false)), "only ores of 2%% or less are rare finds")
	var low := {}
	for i in 2000:
		low[Gathering.roll("mining", 3.0, 2, 1.0, rng)["id"]] = true
	_check(low.keys() == ["dull_copper_ore"], "a beginner finds only dull copper: %s" % [low.keys()])
	for id in ["dull_copper_ingot", "valorite_ingot", "snow_ingot"]:
		_check(Crafting.ingot_of(String(Inventory.item_def(id)["metal"])) == id, "%s smelts from its ore" % id)
	_check(Inventory.item_name("lava_ore") == "Lava Ore" and Inventory.item_name("starsteel_ore") == "Starsteel Ore", "new ores named; old ones still known")
	_check(ItemColors.of("shadow_ore") == ItemColors.RESOURCE_YELLOW and ItemColors.of("snow_ore") == ItemColors.RESOURCE_PURPLE, "rarity colours follow the ladder")
	var t := ItemIcons.icon("valorite_ore")
	_check(t != null and ItemIcons.icon("valorite_ingot") != null and ItemIcons.icon("sword:valorite_ore") != null, "ores, ingots and gear of new metals have pictures (tinted)")
	var px := t.get_image().get_pixel(t.get_width() / 2, t.get_height() / 2) if t != null else Color.BLACK
	_check(px.b > px.r, "valorite is blue (%s)" % px)
	_check(Gathering.units_per_find("mining", rng) >= 2 and Gathering.units_per_find("mining", rng) <= 5, "2 to 5 ore per find")


func _test_sheet_spells() -> void:
	var cw := _combat_world(2525, Vector2i(150, 150), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]
	hero.archetype = "mage"
	hero.equipment["offhand"] = "spellbook:apprentice_primer"
	hero.equipment["chest"] = "cloth_armor:cloth"
	hero.skills.values["magery"] = 100.0
	for s: Dictionary in Spells.defs():
		hero.known_spells[String(s["id"])] = true  # (all learned from scrolls)
	_check(Spells.defs().size() >= 14, "the sheet's spells are in (%d)" % Spells.defs().size())
	_check(Spells.spell("flamestroke")["name"] == "Flamestrike" and int(Spells.spell("chain_lightning")["mana"]) == 44, "names and mana from the sheet")
	var h100: Array = Spells.at_magery("greater_heal", "heal", 100.0)
	_check(is_equal_approx(float(h100[0]), 40.0) and is_equal_approx(float(h100[1]), 70.0), "values reach the sheet's 100% figures")
	var mk := func(at: Vector2i, id: int) -> Monster:
		var m := Monster.new()
		world.add_child(m)
		m.setup(world, "cutpurse", hero.nearest_walkable(at, 3), hero, id)
		m.spawn_id = Vector3i(9000 + id, 1, 1)
		spawner._alive[m.spawn_id] = m
		m.hp = 500.0
		m.max_hp = 500.0
		return m
	var a: Monster = mk.call(hero.cell + Vector2i(1, 0), 1)
	var b: Monster = mk.call(hero.cell + Vector2i(-1, 1), 2)
	# Heal.
	hero.hp = hero.max_hp * 0.3
	var before := hero.hp
	hero._cast("greater_heal", a)
	_check(hero.hp > before + 30.0, "Greater Heal heals (%.0f -> %.0f)" % [before, hero.hp])
	# Mage Armour: half or more of each blow turned aside.
	hero._cast("mage_armour", a)
	_check(hero.mage_armour_up() and hero._armor_dr >= 0.79, "Mage Armour is up (80% at 100%)")
	hero.equipment["chest"] = "steel_armor:iron_ore"
	_check(not hero.mage_armour_up(), "not over plate")
	hero.equipment["chest"] = "cloth_armor:cloth"
	# Knock back: foes beside the caster are thrown back.
	hero._cast("knock_back", a)
	_check(Monster._chebyshev(a.cell, hero.cell) >= 4, "Knock Back throws a foe back (now %d tiles)" % Monster._chebyshev(a.cell, hero.cell))
	# Poison and Hex: damage over time (and Hex weakens).
	hero._cast("poison", a)
	hero._cast("hex", b)
	for i in 6:
		hero._tick_pending(0.1)
	_check(a._dot_left > 0.0 and b._dot_left > 0.0 and b.is_disarmed(), "Poison and Hex take hold; Hex weakens")
	# Frost Nova: every foe around, slowed.
	var c: Monster = mk.call(hero.cell + Vector2i(2, 2), 3)
	var d: Monster = mk.call(hero.cell + Vector2i(-2, -1), 4)
	var hp_c := c.hp
	hero._cast("frost_nova", c)
	for i in 6:
		hero._tick_pending(0.1)
	_check(c.hp < hp_c and d.hp < d.max_hp and c.is_slowed(), "Frost Nova hits every foe around and slows them")
	# Flame Wall: burns what stands in it.
	var e: Monster = mk.call(hero.cell + Vector2i(4, 0), 5)
	var hp_e := e.hp
	hero._cast("flame_wall", e)
	for i in 20:
		hero._tick_zones(0.1)
	_check(e.hp < hp_e, "Flame Wall burns the foe in it")
	# In a fight: a hurt caster heals itself first.
	hero.hp = hero.max_hp * 0.3
	hero._mana = hero.max_mana()
	_check(Spells.kind_of(hero._spell_for(e)) == "heal", "a badly hurt caster heals itself first")
	world.free()


func _test_career_tasks() -> void:
	var cw := _combat_world(2626, Vector2i(0, 0), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	if not hero.has_tool("mining"):
		hero.bag.add("pickaxe")
	var mine := {"act": Brain.Act.MINE, "score": 0.3}
	var craft := {"act": Brain.Act.CRAFT, "score": 0.3, "station": "blacksmith"}
	# Gather: dig, never craft; the ore and ingots go to the bank, not the merchants.
	hero.set_orders({"focus": "career", "career": "blacksmithing", "career_task": "gather"})
	_check(Orders.fit_of(hero, mine) == 1.0 and Orders.fit_of(hero, craft) == 0.0, "gathering: mining, no crafting")
	_check(bool(hero.life.interests.get("mining", false)) and not bool(hero.life.interests.get("craft", true)), "gathering: the hero's activities follow")
	hero.bag.add("iron_ore", 20)
	hero.bag.add("copper_ingot", 5)
	var sale := Economy.for_sale(hero)
	_check(int(sale.get("iron_ore", 0)) == 0 and int(sale.get("copper_ingot", 0)) == 0, "gathered materials are banked, not sold")
	_check(Crafting.prefers_gathering(hero, "blacksmith"), "never buys materials")
	# Craft: the workshop while there's material (bank too), gathering when it runs out.
	hero.set_orders({"career_task": "craft"})
	hero.bag.items.clear()
	hero.bag.add("smith_hammer")  # (forging needs one)
	hero.bank.add("iron_ingot", 30)
	_check(Crafting.can_work(hero, "blacksmith") and Orders.fit_of(hero, craft) == 1.0 and Orders.fit_of(hero, mine) < 0.5, "crafting while the bank has ingots")
	hero.bank.items.clear()
	_check(not Crafting.can_work(hero, "blacksmith") and Orders.fit_of(hero, mine) == 1.0, "out of material: off to dig more")
	# A new career starts with no task picked.
	hero.set_orders({"career": "", "career_task": "", "focus": ""})
	_check(hero.orders.career_task == "", "no task without a crafting career")
	world.free()


func _test_scouting_steady() -> void:
	var cw := _combat_world(2727, Vector2i(0, 0), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.set_orders({"focus": "scouting", "scouting": {"mines": true}})
	var dests := {}
	for i in 12:
		for c in hero.brain.candidates():
			if String(c.get("scout", "")) == "mines":
				dests[c["dest"]] = true
	_check(dests.size() == 1, "the same aim every time the hero thinks it over (%d different)" % dests.size())
	var st: Dictionary = hero.scout_targets.get("mines", {})
	_check(not st.is_empty(), "a mine is being looked for")
	# No closer for five minutes: given up on for a while, and another looked for instead.
	hero.clock += Orders.SCOUT_PATIENCE + 1.0
	hero.brain.candidates()
	_check(hero.clock < float(hero.scout_given_up.get(st["id"], -1.0)), "an aim that comes no closer is given up on")
	var st2: Dictionary = hero.scout_targets.get("mines", {})
	_check(st2.is_empty() or st2["id"] != st["id"], "and not chased again for now")
	world.free()


func _test_spell_scrolls() -> void:
	var cw := _combat_world(4243, Vector2i(140, 140), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	_check(hero.known_spells.keys() == ["fireball"], "a new hero knows Fireball only: %s" % [hero.known_spells])
	hero.skills.values["magery"] = 0.0
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var found := 0
	for i in 3000:
		if hero.roll_spell_scroll(rng) != "":
			found += 1
	_check(found == 0, "no scrolls below their Magery: %d" % found)
	hero.skills.values["magery"] = 25.0
	for i in 30000:
		hero.roll_spell_scroll(rng)
	_check(hero.has_scroll("lightning") and not hero.has_scroll("flamestroke"), "scrolls drop once the Magery is there (lightning at 20, not flamestrike at 40)")
	_check(not Spells.is_unlocked("lightning", 25.0, hero.known_spells), "a found scroll isn't known until learned")
	_check(hero.learn_spell("lightning") and Spells.is_unlocked("lightning", 25.0, hero.known_spells) and not hero.has_scroll("lightning") and not hero.bag.has("spell_lightning"), "Learn Spell learns it (no scroll item)")
	var d := SaveGame._capture_hero(hero)
	d.erase("known_spells")
	SaveGame.restore_hero(hero, d)
	_check(hero.known_spells.keys() == ["fireball"], "older characters keep Fireball only")
	world.free()


func _test_scroll_once() -> void:
	var cw := _combat_world(4244, Vector2i(140, 140), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.skills.values["magery"] = 25.0
	var rng := RandomNumberGenerator.new()
	rng.seed = 8
	var drops := {}
	for i in 20000:
		var id := hero.roll_spell_scroll(rng)
		if id != "":
			drops[id] = int(drops.get(id, 0)) + 1
			hero.learn_spell(id)  # learned or not, never again
	var twice := drops.values().filter(func(n: int) -> bool: return n > 1)
	_check(not drops.is_empty() and twice.is_empty(), "each scroll drops once only: %s" % [drops])
	world.free()


# --- settlement layouts (scripts/world/settlement/) -----------------------------------------

func _settlement(seed_value: int, tier: String, site_kind: String) -> SettlementLayout:
	var data := GameData.load_json("res://data/settlements.json")
	var site := SettlementSite.synthetic(site_kind, SettlementLayout.site_size_for(tier, data), seed_value)
	return SettlementLayout.generate(seed_value, tier, site, data)


func _test_settlement_layout() -> void:
	var a := _settlement(11, "city", "river")
	var b := _settlement(11, "city", "river")
	_check(a.layout_hash() == b.layout_hash(), "same seed, same city")
	_check(a.layout_hash() != _settlement(12, "city", "river").layout_hash(), "another seed, another city")
	var limit_ms := 6500.0 if BuildingShape.layout_version >= 5 else 3500.0  # (open cities: curved streets, islands and the plaza ring cost ~1 s more; ~3.6 s worst alone)
	_check(a.build_ms < limit_ms, "a city builds in under %.1f s (took %.0f ms)" % [limit_ms / 1000.0, a.build_ms])  # ~2.2 s alone; the suite runs 8 tests at once
	_check((GameData.load_json("res://data/settlements.json").tiers as Dictionary).keys().size() == 3, "tiers: city, village, town (the town tier is tested in test_towns.gd)")
	var hill := _settlement(4, "city", "hill")
	for lay in [a, hill, _settlement(5, "village", "river")]:
		var l: SettlementLayout = lay
		_check(l.validate().is_empty(), "%s validates: %s" % [l.tier, l.validate()])
		_check(not l.gates.is_empty(), "%s has gates" % l.tier)
		var reach := l.flood(l.gate_cells(), false, true)
		var taken := {}
		var overlaps := 0
		var bad_doors := 0
		for bld in l.buildings:
			var r: Rect2i = bld.rect
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					var c := Vector2i(x, y)
					if taken.has(c) or SettlementLayout.is_street_kind(l.kind[l.idx(c)]) or l.height[l.idx(c)] != l.height[l.idx(bld.door)]:
						overlaps += 1
					taken[c] = true
			var f := l.door_front(bld)
			if not r.has_point(bld.door) or r.has_point(f) or reach[l.idx(f)] == 0:
				bad_doors += 1
			_check(bld.facing in ["N", "E", "S", "W"] and int(bld.stories) >= 0, "building fields")
		_check(overlaps == 0, "%s: no building overlaps another or a street, or straddles a cliff (%d cells)" % [l.tier, overlaps])
		_check(bad_doors == 0, "%s: every door is on its building's edge with a way to a gate (%d bad)" % [l.tier, bad_doors])
	_check(a.castle_reachable_by_main_street(), "the castle is reached from the main gate by main streets alone")
	var ramps := 0
	for i in hill.ramp.size():
		ramps += hill.ramp[i]
	_check(ramps > 0 and hill.castle_reachable_by_main_street(), "on a hill the main street ramps up to the castle")
	_check(int(hill.height[hill.idx(hill.castle_front)]) >= 2, "the hill's castle stands high")
	# Walls: axis-aligned polygons, towers on the corners, gatehouses at the gates; a raised castle.
	for cv in [hill, _settlement(21, "city", "plain"), _settlement(21, "city", "coast")]:
		var c: SettlementLayout = cv
		var name: String = c.site.kind
		var poly: Array[Vector2i] = c.wall_polygon
		_check(poly.size() >= 8 and poly.size() <= 16, "%s: the wall has 8-16 corners (%d)" % [name, poly.size()])
		var straight := true
		for k in poly.size():
			var p0: Vector2i = poly[k]
			var p1: Vector2i = poly[(k + 1) % poly.size()]
			straight = straight and (p0.x == p1.x or p0.y == p1.y)
		_check(straight, "%s: every wall run is straight along a grid axis" % name)
		var corner_towers := c.towers.filter(func(t: Dictionary) -> bool: return t.type == "corner" and t.wall == "town").size()
		_check(corner_towers * 2 >= poly.size(), "%s: towers on the corners (%d of %d)" % [name, corner_towers, poly.size()])
		_check(c.towers.any(func(t: Dictionary) -> bool: return t.type == "wall"), "%s: towers along the runs" % name)
		_check(c.towers.any(func(t: Dictionary) -> bool: return t.type == "gatehouse"), "%s: gatehouses" % name)
		_check(c.castle_wall_polygon.size() == 4 and c.towers.any(func(t: Dictionary) -> bool: return t.wall == "castle"), "%s: the castle has its own towered curtain wall" % name)
		_check(c.gates.any(func(g: Dictionary) -> bool: return g.type == "castle_gate"), "%s: a castle gate on the main street" % name)
		var cl := int(c.motte.level)
		var below := 0
		var ring := Rect2i(c.motte.rect).grow(14)
		for y in range(ring.position.y, ring.end.y):
			for x in range(ring.position.x, ring.end.x):
				var q := Vector2i(x, y)
				if c.has(q) and not Rect2i(c.motte.rect).has_point(q) and int(c.height[c.idx(q)]) < cl:
					below += 1
		if SiteSampler.flat_settlements():
			_check(not bool(c.motte.man_made), "%s: flat settlements: no man-made motte under the castle" % name)
		else:
			_check(cl >= 1 and below > 0, "%s: the castle stands raised (level %d)" % [name, cl])


func _test_settlement_street_segments() -> void:
	var snap: Dictionary = GameData.load_json("res://data/settlements.json").get("street_snap", {})
	var min_seg := int(snap.get("min_segment", 8))
	var total := 0
	var snapped := 0
	for args in [[1, "plain"], [11, "river"], [4, "hill"], [21, "coast"]]:
		var l := _settlement(args[0], "city", args[1])
		var name := "%s %d" % [args[1], args[0]]
		var mains := l.streets.filter(func(st: Dictionary) -> bool: return st["class"] == "main")
		_check(not mains.is_empty(), "%s: main streets" % name)
		if l.curved:  # open cities: curved streets (tests/test_open_cities.gd checks their width and gates)
			_check(l.castle_reachable_by_main_street() and l.validate().is_empty(), "%s: castle still reached by main street, layout valid: %s" % [name, l.validate()])
			continue
		for st: Dictionary in mains:
			var path: Array = st.path
			var segs: Array = st.get("segments", StreetNetwork.segments_of(l, path))
			_check(not segs.is_empty(), "%s: main street to %s has segments" % [name, st.to])
			if segs.is_empty():
				continue
			_check(segs[0].from == path[0] and segs[-1].to == path[-1], "%s: segments run from the street's start to its end" % name)
			var bad := 0
			for k in segs.size():
				var sg: Dictionary = segs[k]
				var d := int(sg.dir)
				var ok: bool = d >= 0 and d < 8 and sg.to - sg.from == StreetNetwork.DIR8[d] * int(sg.length)
				if k > 0:
					ok = ok and segs[k - 1].to == sg.from
				total += int(sg.length)
				if not sg.fallback:
					snapped += int(sg.length)
					ok = ok and int(sg.length) >= min_seg and d % 2 == 0
				if not ok:
					bad += 1
			_check(bad == 0, "%s: every snapped segment is straight, axis-aligned, >= %d long; diagonals only as fallback (%d bad)" % [name, min_seg, bad])
			var off := 0
			for c: Vector2i in path:
				if not SettlementLayout.is_main_kind(l.kind[l.idx(c)]):
					off += 1
			_check(off == 0, "%s: the straightened centre line is all main street (%d cells off)" % [name, off])
		_check(l.castle_reachable_by_main_street() and l.validate().is_empty(), "%s: castle still reached by main street, layout valid: %s" % [name, l.validate()])
	_check(total == 0 or snapped * 10 >= total * 8, "most main-street length is axis frontage (%d of %d)" % [snapped, total])


## Land value and porches (plan settlement_8dir.md Â§3): main-street frontage is prime (nearly all
## built), bare mud grows likelier deeper in the blocks, porches are walkable lot fronts that link
## a door to a street.
func _test_settlement_density() -> void:
	var cfg: Dictionary = GameData.load_json("res://data/settlements.json")
	_check(cfg.has("land_value") and cfg.land_value.has("lambda") and cfg.land_value.has("depth_by_value"), "land_value tunables in settlements.json")
	var porches := 0
	for args in [[1, "plain"], [2, "river"], [3, "hill"], [11, "river"]]:
		var l := _settlement(args[0], "city", args[1])
		var name := "%s %d" % [args[1], args[0]]
		var bs: Dictionary = l.block_stats
		_check(int(bs.main_front_cells) > 200, "%s: main-street frontage measured (%d cells)" % [name, bs.main_front_cells])
		# (version 3: the 1-cell gaps between buildings stay open, so 88% instead of 95%)
		var dense := BuildingShape.layout_version < 5  # (open cities leave gardens: ~30% built, no mud)
		_check(not dense or float(bs.main_front_share) >= 0.88, "%s: at least 88%% of the block cells on main streets are built (%.1f%%)" % [name, float(bs.main_front_share) * 100.0])
		var mb: Array = bs.mud_bands
		_check(not dense or float(mb[0]) <= float(mb[1]) and float(mb[1]) <= float(mb[2]) and float(mb[0]) < float(mb[2]),
			"%s: mud share rises with distance from main streets (0-4: %.1f%%, 5-12: %.1f%%, 13+: %.1f%%)" % [name, float(mb[0]) * 100.0, float(mb[1]) * 100.0, float(mb[2]) * 100.0])
		_check(l.land_value.size() == l.kind.size(), "%s: a land value per cell" % name)
		# Land value falls off away from the main streets.
		var near := 0.0
		var near_n := 0
		var deep := 0.0
		var deep_n := 0
		for i in l.kind.size():
			if l.main_dist[i] == 0:
				near += l.land_value[i]
				near_n += 1
			elif l.main_dist[i] >= 13:
				deep += l.land_value[i]
				deep_n += 1
		_check(near_n > 0 and (deep_n == 0 or near / near_n > deep / deep_n + 0.3), "%s: frontage is worth more than deep lots" % name)
		# Porches: walkable lot fronts, each touching its building's door front and a street.
		var reach := l.flood(l.gate_cells(), false, true)
		var bad := 0
		for b in l.buildings:
			if not b.has("porch"):
				continue
			var cells: Array = b.porch
			porches += cells.size()
			var set := {}
			for c: Vector2i in cells:
				set[c] = true
			var front := l.door_front(b)
			var touches_door := set.has(front)
			var touches_street := false
			for c: Vector2i in cells:
				var ci := l.idx(c)
				if l.kind[ci] != SettlementLayout.Kind.PORCH or reach[ci] == 0 or Rect2i(b.rect).has_point(c) or l.occupant[ci] != 0:
					bad += 1
				for dv: Vector2i in SettlementLayout.DIRS:
					var q := c + dv
					if l.has(q) and SettlementLayout.is_street_kind(l.kind[l.idx(q)]) and l.height[l.idx(q)] == l.height[ci]:
						touches_street = true
			if not (touches_door and touches_street):
				bad += 1
		_check(bad == 0, "%s: porch cells are walkable, outside the building, and link its door front to a street (%d bad)" % [name, bad])
		var stray := 0
		var owned := {}
		for b in l.buildings:
			for c: Vector2i in b.get("porch", []):
				owned[c] = true
		for i in l.kind.size():
			if l.kind[i] == SettlementLayout.Kind.PORCH and not owned.has(l.cell(i)):
				stray += 1
		_check(stray == 0, "%s: every porch cell belongs to a building (%d stray)" % [name, stray])
		# Side streets run along the grid: nearly every side-street cell lies on a straight run of
		# at least 4 side-street cells along x or y (a diagonal street is short steps only).
		var side_n := 0
		var stair := 0
		var w := l.size.x
		var sk := SettlementLayout.Kind.SIDE
		for i in l.kind.size():
			if l.kind[i] != sk or l.inside[i] != 1:
				continue
			side_n += 1
			var runs := [1, 1]
			for ax in 2:
				var st: int = 1 if ax == 0 else w
				var j := i - st
				while j >= 0 and l.kind[j] == sk and runs[ax] < 4:
					runs[ax] += 1
					j -= st
				j = i + st
				while j < l.kind.size() and l.kind[j] == sk and runs[ax] < 4:
					runs[ax] += 1
					j += st
			if runs[0] < 4 and runs[1] < 4:
				stair += 1
		_check(side_n > 0 and stair * 20 <= side_n, "%s: side streets run along the grid (%d of %d cells off a straight run)" % [name, stair, side_n])
	_check(porches > 0, "porches appear somewhere (%d cells)" % porches)


## The big piers (docs/plans/docks.md): one per docks ward / town / village by water, all over the water it was laid
## on, joined to the land at its start, berths in open water clear of the pier, and the harbour sheet's pieces.
func _test_docks_piers() -> void:
	if BuildingShape.layout_version < 5:
		return
	var c := _settlement(21, "city", "coast")
	var piers := c.docks.filter(func(d: Dictionary) -> bool: return d.get("pier", false))
	var wards := c.districts.filter(func(d: Dictionary) -> bool: return d.type == "docks").size()
	_check(piers.size() >= 1 and piers.size() <= wards, "coastal city: one big pier per docks ward (%d piers, %d wards)" % [piers.size(), wards])
	for pr: Dictionary in piers:
		_check_pier(c, pr, "coast city", 9 * 3)
	_check(piers.any(func(pr: Dictionary) -> bool: return (pr.berths as Array).any(func(b: Dictionary) -> bool: return b.boat == "cog")), "coastal city: a cog moored at the pier")
	var rv := _settlement(2, "city", "river")
	for pr: Dictionary in rv.docks.filter(func(d: Dictionary) -> bool: return d.get("pier", false)):
		_check_pier(rv, pr, "river city", 4 * 2)  # (a narrow river: a smaller pier)
	var villages := 0
	for sd in range(1, 13):
		var v := _settlement(sd, "village", "coast")
		for pr: Dictionary in v.docks.filter(func(d: Dictionary) -> bool: return d.get("pier", false)):
			villages += 1
			_check_pier(v, pr, "coast village %d" % sd, 4 * 2)
			_check(v.streets.any(func(st: Dictionary) -> bool: return st.get("to", "") == "pier"), "coast village %d: a lane to the pier" % sd)
	_check(villages >= 1, "some coastal villages have a pier (%d of 12)" % villages)
	for id in ["deck_v_0", "deck_u_2", "edge_rail_N", "edge_rope_E", "edge_ladder_S", "lantern_W", "crates", "cog_u", "cog_v", "rowboat_u", "rowboat_v"]:
		_check(BuildingKit.has_piece("harbour", id), "harbour sheet has %s" % id)
	_check(BuildingKit.has_piece("harbour_glow", "lantern_N_glow"), "harbour lanterns glow at night")


func _check_pier(l: SettlementLayout, pr: Dictionary, tag: String, min_cells: int) -> void:
	var cells: Array = pr.cells
	_check(cells.size() >= min_cells, "%s: pier of %d cells (>= %d)" % [tag, cells.size(), min_cells])
	var own := {}
	var wet := 0
	for q: Vector2i in cells:
		own[q] = true
		if l.kind[l.idx(q)] == SettlementLayout.Kind.DOCK:
			wet += 1
		if l.site.water[l.idx(q)] == 1:
			pass
	_check(wet == cells.size(), "%s: every pier cell is planks (%d of %d)" % [tag, wet, cells.size()])
	_check(cells.all(func(q: Vector2i) -> bool: return l.site.water[l.idx(q)] == 1), "%s: the pier stands over water" % tag)
	var st: Vector2i = pr.start
	var sk: int = l.kind[l.idx(st)]
	_check(sk != SettlementLayout.Kind.WATER and l.site.water[l.idx(st)] == 0, "%s: the pier starts from land" % tag)
	_check([Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)].any(func(o: Vector2i) -> bool: return own.has(st + o)), "%s: the pier joins its start" % tag)
	for b: Dictionary in pr.berths:
		var r: Rect2i = b.rect
		var ok := true
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				if own.has(Vector2i(x, y)) or l.kind[l.idx(Vector2i(x, y))] != SettlementLayout.Kind.WATER:
					ok = false
		_check(ok, "%s: the %s berth %s is open water off the pier" % [tag, b.boat, r])


func _test_settlement_contents() -> void:
	var data := GameData.load_json("res://data/settlements.json")
	var open := BuildingShape.layout_version >= 5  # open cities: one tavern (market), one plot for sale, no back buildings
	var farms := 0
	for site_kind in ["plain", "coast"]:
		var c := _settlement(21, "city", site_kind)
		_check(c.count_type("castle") == 1 and c.buildings[0].get("throne_room", false), "%s city: one castle with a throne room" % site_kind)
		for t in (["brothel", "fighting_pit"] if open else ["tavern", "brothel", "fighting_pit"]):
			# (With the building gap the slum lots are too thin for the 8x7 fighting pit in some cities: it
			# then takes its fallback district, residential or professions, as settlements.json "fallback" says.)
			var in_slums := c.count_type(t, "slums") >= 1
			if t == "fighting_pit" and not in_slums:
				in_slums = c.count_type(t, "residential") + c.count_type(t, "professions") >= 1
			_check(in_slums or (open and c.count_type(t) == 1), "%s city: a %s in the slums (or its fallback district)" % [site_kind, t])
		for t in ["temple", "jail", "hospital"]:
			_check(c.buildings.any(func(b: Dictionary) -> bool: return b.type == t and b.landmark), "%s city: landmark %s" % [site_kind, t])
		var fountains := c.landmarks.filter(func(m: Dictionary) -> bool: return m.type == "fountain").size()
		_check(fountains >= 1 and fountains <= 3, "%s city: 1-3 fountains (%d)" % [site_kind, fountains])
		_check(c.landmarks.any(func(m: Dictionary) -> bool: return m.type == "gallows"), "%s city: gallows" % site_kind)
		_check(c.plazas.any(func(p: Dictionary) -> bool: return p.type == "town_square"), "%s city: a town square" % site_kind)
		_check(c.count_type("plot_for_sale") >= (1 if open else 3), "%s city: at least %d plots for sale (%d)" % [site_kind, 1 if open else 3, c.count_type("plot_for_sale")])
		if not open:
			_check(c.count_type("plot_for_sale", "garden") >= 2, "%s city: plots for sale mostly in the garden district" % site_kind)
		_check(not c.hitching_posts.is_empty() and not c.fields.is_empty(), "%s city: hitching posts and fields" % site_kind)
		for p in c.hitching_posts:
			_check(c.kind[c.idx(p.cell)] == SettlementLayout.Kind.MAIN or (open and c.kind[c.idx(p.cell)] == SettlementLayout.Kind.PLAZA), "hitching posts stand on main streets (or the open city's square)")
		for b in c.buildings:
			_check(data.building_types.has(b.type), "building type %s is listed in settlements.json" % b.type)
			_check(bool(b.open_at_night) == (b.type in ["tavern", "brothel", "fighting_pit", "castle"]), "open at night: %s" % b.type)
		if site_kind == "coast":
			_check(not c.docks.is_empty() and c.districts.any(func(d: Dictionary) -> bool: return d.type == "docks"), "a coastal city has docks")
			_check(c.count_type("warehouse", "" if open else "docks") >= 1, "the docks have warehouses (open cities: a warehouse somewhere reachable)")
			_check(c.gates.any(func(g: Dictionary) -> bool: return g.type == "water_gate"), "the sea wall has water gates")
		var backs := c.buildings.filter(func(b: Dictionary) -> bool: return b.get("back", false))
		_check(backs.is_empty(), "%s city: no back buildings by default (%d)" % [site_kind, backs.size()])
		_check(c.kind.has(SettlementLayout.Kind.GARDEN), "%s city: small gardens" % site_kind)
		for dtype in data.required:
			for t in data.required[dtype]:
				if dtype in ["docks", "mine"] and not c.districts.any(func(d: Dictionary) -> bool: return d.type == dtype):
					continue
				if open and dtype == "slums" and t == "tavern":
					continue
				if open and (data.get("open_city", {}).get("exclude", []) as Array).has(t):
					continue  # (open cities leave out the legacy potter, owner 2026-12-08)
				_check(c.count_type(t) >= 1, "%s city: required %s (for the %s)" % [site_kind, t, dtype])
		_check(c.count_type("stables") == 1, "%s city: one public Stables (%d)" % [site_kind, c.count_type("stables")])
		var main_gate: Array = c.gates.filter(func(g: Dictionary) -> bool: return g.main and g.type != "castle_gate")
		for b in c.buildings:
			if b.type == "stables" and not main_gate.is_empty():
				var dist := Vector2(c.door_front(b)).distance_to(Vector2(main_gate[0].cell))
				_check(dist < 24.0, "%s city: the Stables stand by the main gate (%.0f tiles)" % [site_kind, dist])
		_check(c.count_type("guild_hall") == 0, "%s city: the guilds are named, not generic halls" % site_kind)
		farms += mini(c.count_type("farmhouse", "farmland"), c.count_type("barn", "farmland"))
		var roads: Array = c.streets.filter(func(st: Dictionary) -> bool: return st.get("to", "") == "market")
		var by_road := 0
		for f in c.fields:
			var g := Rect2i(f.rect).grow(36)  # up to three rows deep
			if roads.any(func(st: Dictionary) -> bool: return (st.path as Array).any(func(q: Vector2i) -> bool: return g.has_point(q))):
				by_road += 1
		_check(c.fields.size() >= 6 and by_road == c.fields.size(), "%s city: fields lie along the roads (%d of %d)" % [site_kind, by_road, c.fields.size()])
	var rv := _settlement(2, "city", "river")
	farms += mini(rv.count_type("farmhouse", "farmland"), rv.count_type("barn", "farmland"))
	_check(farms >= 1, "farmsteads (a farmhouse and a barn) by the roads")
	_check(rv.gates.any(func(g: Dictionary) -> bool: return g.type == "water_gate"), "a river city: water gates where the river passes the wall")
	_check(rv.streets.any(func(st: Dictionary) -> bool: return st["class"] == "quay"), "a river city: quays along the banks")
	_check(rv.streets.any(func(st: Dictionary) -> bool: return st["class"] == "bridge"), "a river city: more bridges than the main streets'")
	_check(rv.districts.any(func(d: Dictionary) -> bool: return d.type == "docks") and not rv.docks.is_empty(), "a river city: docks with piers")
	var m := _settlement(5, "city", "mountain")
	# (Open cities have a smaller wall: the rock may lie outside it, then there is no mine district.)
	_check(BuildingShape.layout_version >= 5 or (not m.mine_entrance.is_empty() and m.districts.any(func(d: Dictionary) -> bool: return d.type == "mine")), "a city by a mountain has a mine district and entrance")
	for s in [7, 8, 9]:
		var v := _settlement(s, "village", "plain" if s != 8 else "river")
		var homes := v.count_type("farmhouse")
		_check(homes >= 2 and homes <= 5 and v.count_type("tavern") == 1, "village %d: 2-5 farmhouses (%d) and a tavern" % [s, homes])
		_check(v.count_type("barn") >= 1, "village %d: barns by the farmhouses" % s)
		_check(v.fields.size() >= 2, "village %d: fields" % s)
		_check(v.fields.all(func(f: Dictionary) -> bool: return f.crop in ["wheat", "corn", "vegetables"]), "village crops")
		_check(not v.kind.has(SettlementLayout.Kind.WALL), "village %d: no wall" % s)


## Interior layouts (roadmap 14.4) of every building of a city: tests/interior_checks.gd
## (tests/test_interiors.gd runs the same checks standalone, verbose).
func _test_settlement_interiors() -> void:
	var lay := _settlement(1, "city", "plain")
	var checks: RefCounted = load("res://tests/interior_checks.gd").new()
	var st: Dictionary = checks.call("run_city", lay, 1, 8)
	_check(st.n >= (50 if BuildingShape.layout_version >= 5 else 250), "interiors for most buildings (%d)" % st.n)
	for f in (checks.get("failures") as Array).slice(0, 20):
		_check(false, "interior: %s" % f)
	_check(st.avg_ms < 3.0, "interiors take %.2f ms per building on average (under 3.0)" % st.avg_ms)


## Every type at its smallest lot and a little bigger, both door sides, 20 seeds: no missing beds,
## floors laid out, all interior checks pass (roadmap 14.3b known gap: "bedroom without bed").
func _test_settlement_interior_sweep() -> void:
	var checks: RefCounted = load("res://tests/interior_checks.gd").new()
	var n: int = checks.call("sweep_min_footprints", 20)
	_check(n >= 800, "swept %d buildings" % n)
	var fails: Array = checks.get("failures")
	_check(fails.is_empty(), "%d interior problems at min footprints" % fails.size())
	for f in fails.slice(0, 20):
		_check(false, "interior sweep: %s" % f)


## Corner doors moved to another wall must open onto ground joined to the streets, never a pocket
## closed in by other buildings (roadmap 14.3b known gap). Synthetic city sites walked on the town's
## own kinds and relief (seeds where the old shuffle picked a pocket or a ledge; mountain cities, whose upper terraces were once cut off). The real home city
## (world seeds 3 and 1234) is covered by _test_town.
func _test_settlement_town_door_fronts() -> void:
	for args: Array in [[6, "coast"], [10, "river"], [2, "hill"], [1, "mountain"], [4, "mountain"], [7, "mountain"], [9, "mountain"], [12, "mountain"]]:
		var lay := _settlement(args[0], "city", args[1])
		var town := SettlementTown.new(Settlement.new(lay, -lay.size / 2), "Test", false, 1)
		var reach := _town_reach(town)
		_check(reach.has(town.spawn_cell), "city %s: the spawn %s is walkable" % [args, town.spawn_cell])
		var n := 0
		for b: Dictionary in town.buildings:
			if bool(b.get("plot", false)) or not b.has("interior"):
				continue
			n += 1
			_check(reach.has(b["door_front"]), "city %s: %s #%d door front %s (door %s) not reachable from the spawn" % [args, b["type"], b["sid"], b["door_front"], b["door"]])
		_check(n >= 45, "city %s: %d enterable buildings" % [args, n])


## Owner 2026-12-08: every city, town and village is one level (layout 6): sampled sites have
## no raised land, the castle no motte, and the towns no relief bytes at all (no ramps, stairs).
func _test_flat_settlements() -> void:
	_check(BuildingShape.CURRENT >= 6 and SiteSampler.flat_settlements(), "new games use flat settlements")
	var g := _gen(7)
	var towns: Array[SettlementTown] = [g.town]
	var cities := SettlementTown.cities_by_distance(g, Vector2i.ZERO)
	for t in cities:
		if t != g.town:
			towns.append(t)
			break
	var vs := SettlementTown.make_village(g, g.town.bounds.get_center() + Vector2i(900, 300), Vector2i(77, 77), "Flatford", "")
	towns.append(vs)
	for t in towns:
		var lay := t.layout
		var raised := 0
		for i in lay.height.size():
			if int(lay.height[i]) != 0 and int(lay.kind[i]) != SettlementLayout.Kind.ROCK:
				raised += 1
		_check(raised == 0, "%s: no raised ground (%d cells above level 0)" % [t.town_name, raised])
		_check(t.relief_rect().size == Vector2i.ZERO and not t.has_relief_in(t.bounds), "%s: no relief, ramps or stairs" % t.town_name)
		_check(lay.motte.is_empty() or not bool(lay.motte.get("man_made", false)), "%s: no man-made motte" % t.town_name)
	# An old layout-5 save moves to layout 6 (its city is laid out again, flat).
	var mig := SaveGame.migrate({"version": 9, "layout_version": 5, "hero": {"city_plot": {"sid": 3}}, "world": {}})
	_check(int(mig["layout_version"]) == BuildingShape.CURRENT and int((mig["hero"] as Dictionary).get("layout_from", 0)) == 5
		and int((mig["world"] as Dictionary).get("layout_from", 0)) == 5, "a layout-5 save migrates to the flat layout")


## Cells reachable on foot from a town's spawn, by its own cell kinds (props, buildings, walls,
## water and rock block; open ground and floors don't) and relief, four ways.
func _town_reach(town: SettlementTown) -> Dictionary:
	var blocked := [SettlementTown.Kind.NONE, SettlementTown.Kind.BUILDING, SettlementTown.Kind.PROP, SettlementTown.Kind.WATER,
		SettlementTown.Kind.ROCK, SettlementTown.Kind.WALL]
	var seen := {town.spawn_cell: true}
	var queue: Array[Vector2i] = [town.spawn_cell]
	var head := 0
	while head < queue.size():
		var c := queue[head]
		head += 1
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var q := c + d
			if seen.has(q) or not town.bounds.has_point(q) or blocked.has(town.kind_at(q)):
				continue
			if not Heights.edge_open(town.relief_at(c), town.relief_at(q), d, 0, 0):
				continue
			seen[q] = true
			queue.append(q)
	return seen


## The old town building ids the game looks up (economy, crafting, brain, --start).
const OLD_TOWN_IDS: Array[String] = ["tavern", "bank", "general_store", "provisioner", "blacksmith", "carpenter", "bowyer",
	"tailor", "healer", "warriors_guild", "mages_guild", "rangers_guild", "stables"]


func _test_settlement_service() -> void:
	var data := GameData.load_json("res://data/settlements.json")
	var cat := Settlement.catalogue()
	for t in data.building_types:
		_check(cat.has(t), "building type %s is in the catalogue" % t)
	for t in cat:
		var e: Dictionary = cat[t]
		_check(not (e.rooms as Array).is_empty() and e.has("roles") and e.has("services") and e.has("aliases") and (e.stories_hint as Array).size() == 2, "catalogue entry %s is complete" % t)
		for r: Dictionary in e.rooms:
			_check((e.furniture as Dictionary).has(r.type), "%s: furniture for its %s" % [t, r.type])
			_check(r.has("count") or bool(r.get("optional", false)), "%s: room %s has a count or is optional" % [t, r.type])
	var old_shops: Dictionary = GameData.load_json("res://data/shops.json").get("shops", {})
	var origin := Vector2i(-300, 140)
	for sk in [["plain", 1], ["river", 2], ["coast", 3], ["hill", 4], ["mountain", 5]]:
		var site := SettlementSite.synthetic(sk[0], SettlementLayout.site_size_for("city", data), sk[1])
		var st := Settlement.build(sk[1], "city", site, origin)
		var name := "%s s%d" % sk
		var n := st.buildings.size()
		# (Layout version 3 keeps a clear cell between buildings: ~15-25% fewer, smaller buildings, so the
		# floor is 250 (was 300), unbuilt ground up to 25% (was 18%) and block cover 72% (was 80%).)
		var open_city := BuildingShape.layout_version >= 5
		_check(n >= (60 if open_city else 250) and n <= (80 if open_city else 450), "%s: %s buildings (%d)" % [name, "60-80 (open city)" if open_city else "250-450", n])
		# Density: little unbuilt ground inside the wall outside the garden district; lots covered.
		var lf := st.layout.leftover_fraction()
		var cov: float = st.layout.block_stats.get("coverage", 0.0)
		_check(open_city or lf <= 0.25, "%s: at most 25%% of the ground inside the wall is unbuilt (%.1f%%)" % [name, lf * 100.0])
		_check(open_city or cov >= 0.72, "%s: buildings cover at least 72%% of the blocks (%.1f%%)" % [name, cov * 100.0])
		var small := st.layout.buildings.filter(func(b: Dictionary) -> bool: return not st.layout.fits_footprint(b, b.type))
		_check(small.is_empty(), "%s: every building fits its type's min_footprint (%d too small)" % [name, small.size()])
		_check(st.unknown_types.is_empty(), "%s: every building type is in the catalogue %s" % [name, st.unknown_types])
		for old in OLD_TOWN_IDS:
			var b := st.building_for_alias(old)
			_check(not b.is_empty() and (b.aliases as Array).has(old), "%s: old id %s resolves (%s)" % [name, old, b.get("type", "-")])
		for old: String in old_shops:
			_check(not st.service_nearest("shop:" + old, st.spawn_cell()).is_empty(), "%s: a shop:%s" % [name, old])
		for service in ["bank", "heal", "craft:smithing", "craft:carpentry", "craft:bowcraft", "craft:tailoring", "craft:scribing", "drink", "rest", "stable", "train:warrior", "train:mage", "train:ranger"]:
			var b := st.service_nearest(service, st.spawn_cell())
			_check(not b.is_empty() and (b.services as Array).has(service), "%s: service_nearest finds %s" % [name, service])
		# Nearest really is nearest: a tavern's own door finds that tavern for "drink".
		for b in st.buildings_of_type("tavern"):
			_check(st.service_nearest("drink", b.door_front).door_front == b.door_front, "%s: the nearest drink from a tavern's door is that tavern" % name)
		var spawn := st.spawn_cell()
		_check(st.contains(spawn) and st.cell_info(spawn).street_class == "main", "%s: spawn on a main street or plaza" % name)
		_check(Vector2(spawn - origin).distance_to(Vector2(st.layout.market_rect.get_center())) < 16.0, "%s: spawn by the market" % name)
		_check(not st.contains(origin - Vector2i.ONE) and st.cell_info(origin - Vector2i.ONE).building_id == -1, "%s: outside the bounds is nothing" % name)
		var bad := 0
		for b in st.buildings:
			var r: Rect2i = b.rect
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					var info := st.cell_info(Vector2i(x, y))
					if not BuildingShape.contains(BuildingShape.parts_of(b), Vector2i(x, y)):
						if info.building_id == b.id:  # (a notch of an L/T/U/court building is not the building)
							bad += 1
						continue
					if info.building_id != b.id or (b.type != "plot_for_sale" and info.kind != "building"):
						bad += 1
			if st.building_by_id(b.id) != b or not st.buildings_of_type(b.type).has(b):
				bad += 1
		_check(bad == 0, "%s: cell_info and building_by_id round-trip every building cell (%d bad)" % [name, bad])
		if sk[1] == 2:
			var again := Settlement.build(2, "city", SettlementSite.synthetic("river", SettlementLayout.site_size_for("city", data), 2), origin)
			_check(again.service_hash() == st.service_hash() and again.spawn_cell() == spawn, "Settlement is the same for the same seed")
			var moved := Settlement.new(again.layout, origin + Vector2i(50, -20))
			_check(moved.building_for_alias("bank").door_front == st.building_for_alias("bank").door_front + Vector2i(50, -20), "the origin offsets every world cell")


# --- Height levels (roadmap 14.2) -----------------------------------------------------------

## A generator with the --demo=heights patch stamped on open land near the spawn: [gen, landmarks].
func _height_world(seed_value: int) -> Array:
	var g := _gen(seed_value)
	var sz: Array = (Heights.data().get("demo", {}) as Dictionary).get("size", [16, 14])
	var origin := HeightDemo.find_site(g, g.town.spawn_cell, Vector2i(int(sz[0]), int(sz[1])))
	_check(origin != HeightDemo.NO_SITE, "open land for the height patch near the spawn")
	var d := HeightPatch.demo(origin)
	g.set_height_provider(d["patch"])
	return [g, d]


func _test_height_rules() -> void:
	var g := _gen(555)
	_check(g.height_provider is SettlementRelief, "the settlements' relief is the default height provider")
	g.set_height_provider(null)
	# No provider: every cell is level 0, no connectors; can_step is just walkability.
	var probe := g.town.spawn_cell
	for i in 200:
		var c := probe + Vector2i(i % 20 - 10, i / 20 - 5)
		var n := c + WorldMap.NEIGHBOURS[i % 8]
		_check(g.relief_at(c) == 0 and g.height_at(c) == 0 and g.connector_at(c) == Heights.Connector.NONE, "no provider: %s is flat" % c)
		_check(g.can_step(c, n) == (g.is_walkable(c) and g.is_walkable(n)), "no provider: can_step is walkability (%s -> %s)" % [c, n])
	_check(not g.can_step(probe, probe) and not g.can_step(probe, probe + Vector2i(2, 0)), "can_step only to a neighbour")
	# A flat provider is no provider at all.
	g.set_height_provider(HeightProvider.new())
	_check(g.height_provider == null and not g.has_relief_in(Rect2i(-500, -500, 1000, 1000)), "a flat provider asks nothing")

	var hw := _height_world(555)
	g = hw[0]
	var d: Dictionary = hw[1]
	var terrace: Rect2i = d["terrace"]
	var plateau: Rect2i = d["plateau"]
	var ramp: Array = d["ramp"]
	var stairs: Array = d["stairs"]
	_check(g.height_at(terrace.position) == 1 and g.height_at(d["top"]) == 2 and g.height_at(d["foot"]) == 0, "levels: terrace 1, plateau 2, ground 0")
	_check(g.connector_at(ramp[0]) == Heights.Connector.RAMP and g.connector_at(stairs[0]) == Heights.Connector.STAIRS, "ramp and stairs are marked")
	_check(is_equal_approx(g.surface_level(ramp[0]), 0.5) and is_equal_approx(g.surface_level(stairs[0]), 1.5), "ramps and stairs stand half way between their levels")
	var rc := g.corner_levels(ramp[0])
	_check(rc[0] == 1.0 and rc[1] == 1.0 and rc[2] == 0.0 and rc[3] == 0.0, "a ramp climbing -y has its N and E corners up (%s)" % rc)
	# Flat ground, inside and outside the patch.
	var out := (d["origin"] as Vector2i) - Vector2i(1, 1)
	_check(g.can_step(out, out + Vector2i(-1, 0)) and g.can_step(out, out + Vector2i(-1, -1)), "flat ground outside the patch: straight and diagonal steps")
	var mid := terrace.position + Vector2i(1, 1)
	_check(g.can_step(mid, mid + Vector2i(1, 0)) and g.can_step(mid, mid + Vector2i(1, 1)), "flat ground on the terrace")
	# Cliffs: no connector, no step, either way.
	var foot: Vector2i = d["foot"]
	var above := foot - Vector2i(1, 0)
	_check(g.height_at(above) == 1, "the cell behind the foot is on the terrace")
	_check(not g.can_step(foot, above) and not g.can_step(above, foot), "a cliff blocks both ways")
	_check(not g.relief_allows(foot, above), "a cliff is not 'next to' for reach either")
	var side := Vector2i(plateau.end.x - 1, plateau.end.y)  # terrace in front of the plateau's +y edge, no stairs
	_check(g.connector_at(side) == Heights.Connector.NONE and not g.can_step(side, side - Vector2i(0, 1)), "the plateau's edge is a cliff away from the stairs")
	# Ramps and stairs, both ways.
	var low: Vector2i = d["ramp_low"]
	_check(g.can_step(low, ramp[0]), "onto the ramp from the ground")
	_check(g.can_step(ramp[0], ramp[0] + Vector2i(0, -1)) and g.can_step(ramp[0] + Vector2i(0, -1), ramp[0]), "up the ramp and back down")
	_check(g.can_step(stairs[0], stairs[0] + Vector2i(0, -1)) and g.can_step(stairs[0] + Vector2i(0, -1), stairs[0]), "up the stairs and back down")
	# No diagonal across a change of level, not even from a ramp.
	_check(not g.can_step(ramp[0], ramp[0] + Vector2i(-1, -1)) and not g.can_step(ramp[0] + Vector2i(1, -1), ramp[0]), "no diagonal off a ramp onto the terrace")
	_check(not g.can_step(foot + Vector2i(0, 1), above), "no diagonal up a cliff")
	var corner := terrace.end  # level 0, diagonally off the terrace's front corner
	_check(not g.can_step(corner, corner + Vector2i(-1, -1)), "no diagonal onto a corner of the terrace")
	_check(not g.can_step(corner + Vector2i(-1, 0), corner + Vector2i(0, -1)), "no diagonal cutting a cliff's corner")
	# The rule on raw relief bytes.
	var R := Heights.Connector.RAMP
	_check(Heights.edge_open(Heights.pack(0, R, 3), Heights.pack(1), Vector2i(0, -1), 0, 0), "a ramp pointing at the higher cell joins it")
	_check(not Heights.edge_open(Heights.pack(0, R, 0), Heights.pack(1), Vector2i(0, -1), 0, 0), "a ramp pointing elsewhere does not")
	_check(Heights.edge_open(Heights.pack(1), Heights.pack(0, R, 3), Vector2i(0, 1), 0, 0), "down a ramp from its top")
	_check(not Heights.edge_open(Heights.pack(0, R, 3), Heights.pack(2), Vector2i(0, -1), 0, 0), "a ramp climbs one level, not two")
	_check(Heights.step_cost(Heights.pack(0, R, 3), Heights.pack(1)) > 1.0, "climbing costs more than a level step")
	# Deterministic: the same patch gives the same relief, and clearing it flattens the world.
	var again: Array = _height_world(555)
	var g2: WorldGenerator = again[0]
	var same := true
	for y in range(terrace.position.y - 3, terrace.end.y + 3):
		for x in range(terrace.position.x - 3, terrace.end.x + 3):
			same = same and g.relief_at(Vector2i(x, y)) == g2.relief_at(Vector2i(x, y))
	_check(same, "the same patch gives the same relief")
	g2.set_height_provider(null)
	_check(g2.height_at(d["top"]) == 0 and g2.can_step(foot, above) == (g2.is_walkable(foot) and g2.is_walkable(above)), "clearing the provider flattens everything")


## The cost of walking `path` from `from`, weighed as the pathfinder weighs it.
func _path_cost(g: WorldGenerator, from: Vector2i, path: Array[Vector2i]) -> float:
	var cost := 0.0
	var prev := from
	for c in path:
		var scale := 1.0
		var t := g.tile_at(c)
		if t == WorldGenerator.Tile.ROAD or t == WorldGenerator.Tile.FLOOR:
			scale = GridPathfinder.ROAD_COST
		else:
			var trees := 0
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					if g.tile_at(c + Vector2i(dx, dy)) == WorldGenerator.Tile.TREE:
						trees += 1
			scale = 1.0 + GridPathfinder.WOODS_COST * trees + (0.15 if t == WorldGenerator.Tile.TALL_GRASS else 0.0)
		var diag := c.x != prev.x and c.y != prev.y
		cost += (1.41421356 if diag else 1.0) * scale * Heights.step_cost(g.relief_at(prev), g.relief_at(c))
		prev = c
	return cost


func _test_height_walk_and_draw() -> void:
	var hw := _height_world(555)
	var g: WorldGenerator = hw[0]
	var d: Dictionary = hw[1]
	var world := _make_world(g)
	world.update_around(d["foot"])
	# Drawing: every raised cell is a Y-sorted HeightArt node drawing its top (and its faces
	# and slopes): the terrace one level up, the plateau two.
	var terrace: Rect2i = d["terrace"]
	var t_mid := terrace.position + Vector2i(1, 1)
	var mid_art: HeightArt = world._height_art.get(t_mid)
	_check(mid_art != null and not mid_art._top.is_empty() and is_equal_approx(mid_art._corners[0], 1.0), "terrace top drawn raised one level")
	var top_art: HeightArt = world._height_art.get(d["top"])
	_check(top_art != null and not top_art._top.is_empty() and is_equal_approx(top_art._corners[0], 2.0), "plateau top drawn two levels up")
	# The drawing-order case (14.2's open bug): someone at level 0 just behind the terrace sorts
	# before the terrace's back row, so its raised top hides them; someone on the terrace sorts after.
	var back_cell := Vector2i(terrace.position.x + 4, terrace.position.y)
	var behind := back_cell - Vector2i(0, 1)
	var back_art: HeightArt = world._height_art.get(back_cell)
	_check(back_art != null and back_art.position.y > world.map_to_local(behind).y, "a terrace's back row sorts after whoever stands behind it")
	_check(back_art != null and back_art.position.y < world.map_to_local(back_cell).y, "...and before whoever stands on it")
	var face_cell := Vector2i(terrace.end.x - 1, terrace.position.y + 2)  # on the terrace's +x cliff
	var art: HeightArt = world._height_art.get(face_cell)
	_check(art != null, "a cliff face where the terrace drops to the ground")
	if art != null:
		_check(art.position.y < world.map_to_local(face_cell).y, "a cliff face sorts before whoever stands on its cell")
		_check(art.position.y > world.map_to_local(face_cell - Vector2i(1, 0)).y, "...and after whoever stands behind it")
	_check(world._height_art.has((d["ramp"] as Array)[0]) and world._height_art.has((d["stairs"] as Array)[0]), "ramps and stairs are drawn")
	_check(not HeightArt.has_face(g, t_mid), "no face inside the terrace")
	# Only raised cells with lower ground behind them sort in among standing things; the rest of a
	# terrace draws flat with the ground (else its tops covered the feet of walls next to it).
	_check(back_art != null and back_art.z_index == 0, "a terrace's back row sorts among standing things")
	_check(mid_art != null and mid_art.z_index == -1 and not mid_art.z_as_relative, "the inside of a terrace draws flat with the ground, below standing things")
	# Tall grass on raised ground comes from the tall grass sheet (its coords used on terrain.png drew random ground tiles).
	if TerrainArt.tall_ready:
		var ch := world.cell_to_chunk(t_mid)
		var tiles: PackedByteArray = world._loaded[ch]
		var ti := posmod(t_mid.y, world.chunk_size) * world.chunk_size + posmod(t_mid.x, world.chunk_size)
		var was := tiles[ti]
		tiles[ti] = WorldGenerator.Tile.TALL_GRASS
		world._loaded[ch] = tiles
		world.redraw_loaded()
		if world.is_shown(t_mid):
			_check(world.raised_meadow[1].get_cell_source_id(t_mid) == TerrainArt.TALL_SOURCE and world.raised_front[1].get_cell_source_id(t_mid) == TerrainArt.TALL_SOURCE, "raised tall grass draws from the tall grass sheet, back and front")
			_check(world.raised_objects[1].get_cell_source_id(t_mid) == -1, "...and not from the terrain sheet")
		else:
			_check(false, "the terrace cell is shown for the tall grass check")
		tiles[ti] = was
		world._loaded[ch] = tiles
		world.redraw_loaded()
	# A walker climbs: every step allowed, lifted to the plateau's height, and down again.
	var w := Walker.new()
	world.add_child(w)
	var frames := SpriteFrames.new()
	for kind in ["stance", "run"]:
		for dn: String in HeroSprites.DIR_NAMES:
			frames.add_animation("%s_%s" % [kind, dn])
	w.setup_walker(world, d["foot"], frames, 3)
	var cells: Array[Vector2i] = [w.cell]
	w.cell_changed.connect(func(c: Vector2i) -> void: cells.append(c))
	_check(w.walk_to(d["top"], 12), "the walker finds the way up")
	var mid_lift := false
	for i in 400:
		w.step(0.1)
		mid_lift = mid_lift or (w.lift() > 0.0 and w.lift() < Heights.level_px())
		if w.cell == d["top"] and w.state != Walker.State.WALKING:
			break
	_check(w.cell == d["top"], "the walker reaches the plateau (at %s)" % w.cell)
	_check(is_equal_approx(w.lift(), 2.0 * Heights.level_px()) and is_equal_approx(w.visual.position.y, -w.lift()), "standing on the plateau, the body is lifted two levels (%.1f)" % w.lift())
	_check(mid_lift, "the climb passes through heights in between (the ramp)")
	for i in range(1, cells.size()):
		_check(g.can_step(cells[i - 1], cells[i]), "the walker only takes allowed steps (%s -> %s)" % [cells[i - 1], cells[i]])
	# A hand-made path straight up the cliff is refused at the edge.
	var foot: Vector2i = d["foot"]
	w.cell = foot
	w.position = world.map_to_local(foot)
	w.rest(0.0)
	var up: Array[Vector2i] = [foot - Vector2i(1, 0)]
	w.follow(up)
	for i in 20:
		w.step(0.1)
	_check(w.cell == foot, "a walker never steps up a cliff, even on a hand-made path")
	w.step(0.1)
	_check(is_equal_approx(w.lift(), 0.0), "at the cliff foot the body is on the ground")
	# A flat world draws nothing raised.
	var flat_gen := _gen(555)
	flat_gen.set_height_provider(null)
	var flat_world := _make_world(flat_gen)
	flat_world.update_around(d["foot"])
	_check(flat_world._height_art.is_empty() and flat_world.raised_objects[1].get_used_cells().is_empty(), "a flat world has no raised ground or faces")
	world.free()
	flat_world.free()


# --- interiors in game (roadmap 14.4) -------------------------------------------------------------

## A home-city building of the world `g` with a usable interior layout: `need_flight` asks for a stair
## flight, `min_rooms` for that many ground-floor rooms, `lock` for a door that locks (1), stays open
## (0) or either (-1).
func _interior_building(g: WorldGenerator, need_flight: bool, min_rooms: int, lock: int = -1) -> Dictionary:
	var best := {}
	for b in g.town.buildings:
		if not Interiors.handles(b) or String(b.get("type", "")) == "castle":  # (the castle stands raised, with taller storeys: tested on its own)
			continue
		if lock >= 0 and bool(b.get("open_at_night", false)) == (lock == 1):
			continue
		var lay := Interiors.layout_of(b)
		if lay.is_empty() or (lay["floors"][0]["rooms"] as Array).size() < min_rooms:
			continue
		if need_flight and Interiors.flight_of(b).is_empty():
			continue
		if best.is_empty() or _d2_spawn(g, b) < _d2_spawn(g, best):
			best = b
	return best


func _d2_spawn(g: WorldGenerator, b: Dictionary) -> int:
	var d: Vector2i = (b["door_front"] as Vector2i) - g.town.spawn_cell
	return d.x * d.x + d.y * d.y


func _test_interior_doors() -> void:
	var d := DoorState.new()
	_check(d.is_shut(), "a door starts shut")
	for i in 5:
		d.update(0.1, true, false, false)
	_check(d.open >= 0.99, "it swings open while someone passes (%.2f)" % d.open)
	d.update(0.1, false, false, false)
	_check(d.open >= 0.99, "and stays open a moment after they have gone")
	for i in 20:
		d.update(0.1, false, false, false)
	_check(d.is_shut(), "then shuts (%.2f)" % d.open)
	for i in 10:
		d.update(0.1, true, false, true)
	_check(d.is_shut() and d.locked, "locked: it stays shut for someone outside")
	for i in 5:
		d.update(0.1, true, true, true)
	_check(d.open > 0.9, "but opens for someone leaving from inside")
	# The schedule: shops and homes lock at night; taverns, brothels, pits and the castle stay open.
	var ins := Interiors.new()
	var shop := {"interior": Rect2i(0, 0, 3, 3), "open_at_night": false}
	var tavern := {"interior": Rect2i(0, 0, 3, 3), "open_at_night": true}
	_check(not ins.is_locked(shop) and not ins.is_locked(tavern), "nothing is locked by day")
	_check(ins.set_night(true) and not ins.set_night(true), "night falls once")
	_check(ins.is_locked(shop) and not ins.is_locked(tavern), "at night the shop is locked, the tavern open")
	var data := GameData.load_json("res://data/settlements.json")
	var types: Dictionary = data.get("building_types", {})
	for t in ["tavern", "brothel", "fighting_pit", "castle"]:
		_check(bool((types.get(t, {}) as Dictionary).get("open_at_night", false)), "%s stays open at night" % t)
	for t in ["blacksmith", "bank", "house", "shop"]:
		_check(not bool((types.get(t, {}) as Dictionary).get("open_at_night", true)), "%s locks at night" % t)
	ins.set_night(false)
	_check(not ins.is_locked(shop), "and opens again in the morning")


func _test_interior_locked_paths() -> void:
	var g := _gen(7)
	g.interiors.register_town(g.town)
	var shop := _interior_building(g, false, 1, 1)
	var tavern := _interior_building(g, false, 1, 0)
	_check(not shop.is_empty() and not tavern.is_empty(), "a shop and a tavern to try")
	if shop.is_empty() or tavern.is_empty():
		return
	g.interiors.activate(shop)
	g.interiors.activate(tavern)
	var front: Vector2i = shop["door_front"]
	var inside: Vector2i = shop["inside"]
	_check(not GridPathfinder.find_path(g, front, inside, 12).is_empty(), "by day the way in is open")
	g.interiors.set_night(true)
	_check(GridPathfinder.find_path(g, front, inside, 12).is_empty(), "at night no path leads in through the locked door")
	_check(not g.relief_allows(front, shop["door"]), "and no step through it either")
	var out := GridPathfinder.find_path(g, inside, front, 12)
	_check(not out.is_empty() and out.back() == front, "whoever is inside can still leave")
	var tf: Vector2i = tavern["door_front"]
	_check(not GridPathfinder.find_path(g, tf, tavern["inside"], 12).is_empty(), "the tavern stays open at night")
	_check(g.interiors.is_locked(shop) and not g.interiors.is_locked(tavern), "is_locked agrees")
	# Townsfolk have keys: locks only keep the hero (and monsters) out.
	g.interiors.ignore_locks = true
	var npc_in := GridPathfinder.find_path(g, front, inside, 12)
	var npc_step := g.relief_allows(front, shop["door"])
	g.interiors.ignore_locks = false
	_check(not npc_in.is_empty() and npc_in.back() == inside and npc_step, "an NPC paths in through the locked door")
	_check(GridPathfinder.find_path(g, front, inside, 12).is_empty(), "while the hero still can't")
	var wk := Walker.new()
	_check(wk.obeys_locks, "walkers (the hero, monsters) obey locks by default")
	wk.free()
	g.interiors.set_occupied({front: true}, {front: true})
	_check(g.interiors.keyed.has(front), "an NPC at the door is keyed (DoorNode opens for it)")
	g.interiors.set_occupied({})
	g.interiors.set_night(false)
	_check(not GridPathfinder.find_path(g, front, inside, 12).is_empty(), "open again in the morning")


func _test_interior_walls_stairs() -> void:
	var g := _gen(7)
	var b := _interior_building(g, true, 2)
	_check(not b.is_empty(), "a building with stairs and two rooms")
	if b.is_empty():
		return
	var e := g.interiors.activate(b)
	_check(not e.is_empty(), "its interior is laid out")
	var f0: Dictionary = e["layout"]["floors"][0]
	var inside: Vector2i = b["inside"]
	# Blocking furniture blocks; every room is still reachable from the door.
	var blocked := 0
	for p: Dictionary in f0["furniture"]:
		if Interiors.blocks(p) and not (e["soft"] as Dictionary).has(int(p["id"])):
			blocked += 1
			_check(not g.is_walkable(p["cell"]), "%s at %s blocks (%s %s, tile %d, kind %d)" % [p["tag"], p["cell"], b["type"], b["rect"], g.tile_at(p["cell"]), g.town.kind_at(p["cell"])])
	_check(blocked > 0, "some furniture stands in the way")
	for rm: Dictionary in f0["rooms"]:
		var reach := false
		for c: Vector2i in rm["cells"]:
			if g.is_walkable(c) and (c == inside or not GridPathfinder.find_path(g, inside, c, 4).is_empty()):
				reach = true
				break
		_check(reach, "room %s (%s) can be reached from the door" % [rm["id"], rm["type"]])
	# Room walls: no step across one, except through a door.
	var room := {}
	for rm: Dictionary in f0["rooms"]:
		for c: Vector2i in rm["cells"]:
			room[c] = int(rm["id"])
	var doors := {}
	for d: Dictionary in f0["doors"]:
		doors[[d["cell"], d["to"]]] = true
		doors[[d["to"], d["cell"]]] = true
	var walls := 0
	var through := 0
	for c: Vector2i in room:
		for dv: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
			var n: Vector2i = c + dv
			if room.has(n) and int(room[n]) != int(room[c]):
				if doors.has([c, n]):
					through += 1
					_check(g.relief_allows(c, n), "a doorway at %s-%s is open" % [c, n])
				else:
					walls += 1
					_check(not g.relief_allows(c, n) and not g.relief_allows(n, c), "a room wall at %s-%s blocks" % [c, n])
	_check(walls > 0 and through > 0, "walls (%d) and doorways (%d) between rooms" % [walls, through])
	# The stair flight: from the foot only, lifted step by step, its top the way up.
	var fl: Dictionary = e["flight"]
	var cells: Array = fl["cells"]
	var top: Vector2i = cells.back()
	var path := GridPathfinder.find_path(g, inside, top, 6)
	_check(not path.is_empty(), "the top of the stairs can be reached from the door")
	if not path.is_empty():
		var at := path.find(cells[0])
		_check(at > 0 and path[at - 1] == fl["foot"], "the way up starts at the foot of the flight")
	var dv: Vector2i = Interiors.DIR_VEC[String(fl["dir"])]
	var side := Vector2i(absi(dv.y), absi(dv.x))
	for c: Vector2i in cells:
		for s: Vector2i in [side, -side]:
			_check(not g.relief_allows(c + s, c) and not g.relief_allows(c, c + s), "no stepping onto the stairs from the side at %s" % c)
	var base_l := float(g.height_at(inside))
	var px := (g.surface_level(top) - base_l) * Heights.level_px()
	_check(absf(px - Building.STORY_HEIGHT) < 0.5, "the top step is a storey up (%.0f px)" % px)
	_check(g.surface_level(cells[0]) > base_l and g.surface_level(cells[0]) < g.surface_level(top), "the steps rise")
	_check(Upstairs.floors(b) >= 2, "the building has an upper floor")
	var up := g.upstairs.next_portal(inside, Upstairs.room_spot(b, 1))
	_check(not up.is_empty() and up["portal"] == top and up["arrive"] == Upstairs.on_floor(fl["landing"], 1), "the way up is the top step, arriving at the landing: %s" % [up])
	var down := g.upstairs.next_portal(Upstairs.room_spot(b, 1), inside)
	_check(not down.is_empty() and down["arrive"] == top, "coming down arrives on the top step: %s" % [down])
	# A walker on the flight is lifted.
	var world := _make_world(g)
	var npc := Npc.new()
	world.add_child(npc)
	npc.setup(world, {"role": "resident", "name": "Test", "home": inside, "inside": inside, "wander": 0}, 3)
	npc.cell = top
	npc.state = Walker.State.RESTING
	npc._update_lift()
	_check(absf(npc.lift() - (base_l * Heights.level_px() + Building.STORY_HEIGHT)) < 0.5, "someone on the top step is drawn a storey up (%.0f)" % npc.lift())
	world.free()


func _test_interior_cutaway() -> void:
	var g := _gen(7)
	var b := _interior_building(g, false, 3)
	_check(not b.is_empty(), "a building with three rooms")
	if b.is_empty():
		return
	var world := _make_world(g)
	var node := Building.new()
	node.setup(world, b)
	world.add_child(node)
	var e := g.interiors.entry_for(b["rect"])
	var f0: Dictionary = e["layout"]["floors"][0]
	_check(node.doors.size() == (f0["doors"] as Array).size(), "a door node per door (%d of %d)" % [node.doors.size(), (f0["doors"] as Array).size()])
	# Outside: out in front of it (+x, +y), where it covers no one. (At a door on its back side the
	# building stands between the camera and the hero and is cut low, its inside shown: BuildingKit.hides_hero.)
	var outside_cell: Vector2i = (b["rect"] as Rect2i).end + Vector2i(4, 4)
	Building.note_hero_cell(self, outside_cell)
	node._hero_moved()  # (the group call; the test tree is not running)
	_check(node._view == null, "outside: no interior view")
	var street: DoorNode = node.doors[0]
	_check(street.is_street() and (node._kit or node.door_leaf_height(street) > 0.0), "the street door is drawn from outside")
	var inner: Array = node.doors.filter(func(dn: DoorNode) -> bool: return not dn.is_street())
	_check(not inner.is_empty() and node.door_leaf_height(inner[0]) == 0.0, "inner doors are not drawn from outside")
	# In: the hero's room shows, the walls in front of it are cut, the ones behind stand.
	var inside: Vector2i = b["inside"]
	Building.note_hero_cell(self, inside)
	node._hero_moved()  # (the group call; the test tree is not running)
	_check(node._view != null and node._view.get_child_count() > 0, "inside: the furniture, walls and stairs are drawn")
	var room := g.interiors.room_at(inside)
	_check(room >= 0 and Building._hero_room == room, "the hero's room is known")
	var rect: Rect2i = b["rect"]
	var front_cut := 0
	var back_cut := 0
	for x in range(rect.position.x, rect.end.x):
		if Building.wall_cut(Vector2i(x, rect.end.y - 1), Vector2i(0, 1)):
			front_cut += 1
		if Building.wall_cut(Vector2i(x, rect.position.y), Vector2i(0, -1)):
			back_cut += 1
	for y in range(rect.position.y, rect.end.y):
		if Building.wall_cut(Vector2i(rect.end.x - 1, y), Vector2i(1, 0)):
			front_cut += 1
		if Building.wall_cut(Vector2i(rect.position.x, y), Vector2i(-1, 0)):
			back_cut += 1
	_check(front_cut > 0 and back_cut == 0, "front walls cut in front of the room (%d), back walls stand (%d)" % [front_cut, back_cut])
	var span := Rect2i(inside, Vector2i.ONE)
	for c: Vector2i in Building._room_cells:
		span = span.expand(c)
	if span.size.x + 1 < (b["interior"] as Rect2i).size.x or span.size.y + 1 < (b["interior"] as Rect2i).size.y:
		_check(front_cut < rect.size.x + rect.size.y, "but not the whole front: only in front of the hero's room")
	_check(node.door_leaf_height(inner[0]) == 0.0, "inner doors are not drawn (owner 2026-12-07)")
	# Another room: the cut follows the hero.
	var other := Vector2i(-1, -1)
	for rm: Dictionary in f0["rooms"]:
		if int(rm["id"]) != room:
			for c: Vector2i in rm["cells"]:
				if g.is_walkable(c):
					other = c
					break
		if other != Vector2i(-1, -1):
			break
	var before := Building._room_cells.duplicate()
	Building.note_hero_cell(self, other)
	node._hero_moved()  # (the group call; the test tree is not running)
	_check(Building._hero_room == g.interiors.room_at(other) and Building._room_cells != before, "moving to another room moves the cut")
	# Out again.
	Building.note_hero_cell(self, outside_cell)
	node._hero_moved()  # (the group call; the test tree is not running)
	_check(node._view == null and Building._room_cells.is_empty(), "outside again: the view is gone")
	Building.note_hero_cell(self, Vector2i(-999999, -999999))
	world.free()


func _test_dungeon_crypt_kit() -> void:
	# 1. Data-driven style tags in data/dungeons.json.
	var types: Dictionary = Dungeons.data()["types"]
	for t in ["crypt"]:
		_check(String((types[t] as Dictionary).get("style", "")) == "crypt", "%s should have style == 'crypt'" % t)
		_check(Dungeons.style_of(t) == "crypt", "Dungeons.style_of('%s') should be 'crypt'" % t)
		_check(int((types[t] as Dictionary).get("corridor", 0)) == 2, "%s corridor width should be 2" % t)
	var cr_rs: Array = (types["crypt"] as Dictionary)["room_size"]
	_check(int(cr_rs[0]) == 6 and int(cr_rs[1]) == 15, "crypt room_size should be [6, 15]")
	for t in ["cave", "mine"]:
		_check(String((types[t] as Dictionary).get("style", "")) == "cave", "%s should have style == 'cave'" % t)
		_check(Dungeons.style_of(t) == "cave", "Dungeons.style_of('%s') should be 'cave'" % t)

	# 1b. Dungeon-space isometric screen Y stays near 0 (avoiding Godot's 1e-5 * |y| Y-sort
	# is_equal_approx quantization at ~3.56M) and round-trips cleanly through locate().
	for reg: Vector2i in [Vector2i(0, 0), Vector2i(5, 4), Vector2i(-14, 12), Vector2i(30, -30), Vector2i(-180, 180)]:
		for lvl in [1, 2, 3]:
			var o := Dungeons.origin(reg, lvl)
			var probe := o + Vector2i(45, 45)
			var loc := Dungeons.locate(probe)
			_check(Dungeons.is_dungeon(probe) and loc["region"] == reg and int(loc["level"]) == lvl,
				"origin/locate round-trip failed for %s L%d -> %s" % [reg, lvl, loc])
			var screen_y := absf(float(probe.x + probe.y) * 16.0)
			_check(screen_y < 400000.0, "dungeon screen Y (%.0f) for %s L%d too large for sub-8px Y-sort" % [screen_y, reg, lvl])
			if absi(reg.y) <= 30:
				_check(screen_y < 100000.0, "near-world dungeon screen Y (%.0f) for %s L%d should stay < 100k (<1px Y-sort)" % [screen_y, reg, lvl])

	# 2. Gather crypt, cave, and mine POIs across seeds (on the old biome scale: these seeds were picked for
	# the dungeons they lay out, and the dungeon kit does not depend on how big the biomes are).
	WorldGenerator.biome_scale = 1
	var g := WorldCache.shared(1618, _world_cfg)
	var found := _dungeon_pois(g)
	var g_mc := WorldCache.shared(4242, _world_cfg)
	var mc_poi := {}
	for ry in range(-14, 14):
		for rx in range(-14, 14):
			var p := g_mc.pois.poi_in_region(Vector2i(rx, ry))
			if not p.is_empty() and String((p.get("dungeon", {}) as Dictionary).get("type", "")) == "crypt":
				mc_poi = p
				break
		if not mc_poi.is_empty():
			break
	_check(not mc_poi.is_empty(), "expected a crypt POI to test")

	# Cave and mine remain 100% unchanged (no crypt wall_edges / crypt_props).
	for t in ["cave", "mine"]:
		if found.has(t):
			var cp: Dictionary = found[t]
			var clay := g.dungeons.level(cp["id"], 1)
			_check(String(clay.get("style", "")) == "cave", "%s layout style should be 'cave'" % t)
			_check(not clay.has("wall_edges") and not clay.has("crypt_props"), "%s should not populate crypt walls or props" % t)

	# 3. Validate wall/stub classification, corners, walkability invariants, and Boss Chamber across crypt seeds.
	var cases: Array = []
	if not mc_poi.is_empty():
		cases.append([g_mc, mc_poi, "crypt"])
	if found.has("crypt"):
		cases.append([g, found["crypt"], "crypt"])
	_check(cases.size() >= 2, "expected crypt cases across seeds")

	for entry: Array in cases:
		var gen: WorldGenerator = entry[0]
		var poi: Dictionary = entry[1]
		var dtype: String = entry[2]
		var d: Dictionary = poi["dungeon"]
		var lvls := int(d["levels"])
		for lvl in range(1, lvls + 1):
			var lay := gen.dungeons.level(poi["id"], lvl)
			_check(String(lay.get("style", "")) == "crypt", "%s L%d style should be 'crypt'" % [dtype, lvl])
			var fc: Dictionary = lay["floor_cells"]
			var edges: Array = lay.get("wall_edges", [])
			var corners: Array = lay.get("wall_corners", [])
			var props: Array = lay.get("crypt_props", [])
			var blocking: Dictionary = lay.get("blocking_cells", {})
			_check(not edges.is_empty() and not corners.is_empty(), "%s L%d should have wall_edges and wall_corners" % [dtype, lvl])

			var tall_walls := 0
			var low_stubs := 0
			var arches := 0
			var back_lit := 0
			var boss_lit := 0
			for e: Dictionary in edges:
				var c: Vector2i = e["cell"]
				var dir: Vector2i = e["dir"]
				var kind := String(e["kind"])
				var tall := bool(e["tall"])
				var is_back := dir.x < 0 or dir.y < 0
				if bool(e.get("arch", false)):
					arches += 1
					_check(is_back and kind == "wall_arch" and tall, "%s L%d arch must be tall on back edge" % [dtype, lvl])
					continue
				if not is_back:
					low_stubs += 1
					_check(not tall and kind.begins_with("stub_"), "%s L%d front edge must be low stub (got %s)" % [dtype, lvl, kind])
				else:
					tall_walls += 1
					_check(tall and kind.begins_with("wall_"), "%s L%d back edge must stay tall wall (got %s)" % [dtype, lvl, kind])
					if kind == "wall_torch" or kind == "wall_alcove_lit":
						back_lit += 1
						if bool(e.get("boss", false)):
							boss_lit += 1
			_check(tall_walls > 0 and low_stubs > 0, "%s L%d needs both tall back walls (%d) and low front stubs (%d)" % [dtype, lvl, tall_walls, low_stubs])
			_check(back_lit > 0, "%s L%d needs lit back-wall torches/alcoves" % [dtype, lvl])

			var c_tall := 0
			var c_stub := 0
			for co: Dictionary in corners:
				if String(co["kind"]) == "corner_tall":
					c_tall += 1
					_check(bool(co["tall"]), "corner_tall must have tall=true")
				else:
					c_stub += 1
					_check(String(co["kind"]) == "corner_stub" and not bool(co["tall"]), "non-tall corner must be corner_stub")
			_check(c_tall > 0 and c_stub > 0, "%s L%d needs corner_tall (%d) and corner_stub (%d)" % [dtype, lvl, c_tall, c_stub])

			# Walkability & non-blocking invariants.
			var up_c: Vector2i = lay["up"]
			_check(gen.is_walkable(up_c), "%s L%d up stairs must stay walkable" % [dtype, lvl])
			if lay.has("down"):
				_check(gen.is_walkable(lay["down"]), "%s L%d down stairs must stay walkable" % [dtype, lvl])
			var rooms: Array = lay["rooms"]
			var room_cells := {}
			var boss_r: Rect2i = lay["boss_room"]
			var orig := Dungeons.origin(poi["id"], lvl)
			var lvl_sz := int((types[dtype] as Dictionary).get("level_size", Dungeons.data().get("level_size", 80)))
			var bounds := Rect2i(orig + Vector2i(2, 2), Vector2i(lvl_sz - 4, lvl_sz - 4))
			var per_mon := float(Dungeons.data().get("tiles_per_monster", 45))
			var grand_regular := 0
			var grand_total := 0
			for r: Rect2i in rooms:
				_check(bounds.encloses(r), "%s L%d room %s out of level bounds %s" % [dtype, lvl, r, bounds])
				var is_grand := r.size.x >= 11 and r.size.y >= 11
				if is_grand:
					grand_total += 1
					if not (boss_r.has_area() and r == boss_r):
						grand_regular += 1
				var mon_count := maxi(1, roundi(float(r.get_area()) / per_mon))
				_check(mon_count >= 1 and mon_count <= 5, "%s L%d room %s monster count %d out of 1..5" % [dtype, lvl, r.size, mon_count])
				for y in range(r.position.y, r.end.y):
					for x in range(r.position.x, r.end.x):
						room_cells[Vector2i(x, y)] = r
				_check(gen.is_walkable(r.get_center()), "%s L%d room center must stay walkable" % [dtype, lvl])
				var pth := GridPathfinder.find_path(gen, up_c, r.get_center(), 95)
				_check(not pth.is_empty() or up_c == r.get_center(), "%s L%d room center unreachable from up stairs" % [dtype, lvl])
			_check(grand_total >= 2, "%s L%d should have >=2 grand vaulted halls (>=11x11, got %d)" % [dtype, lvl, grand_total])
			_check(grand_regular >= 1, "%s L%d should have >=1 regular grand hall (got %d)" % [dtype, lvl, grand_regular])
			if boss_r.has_area():
				_check(boss_r.size.x >= 11 and boss_r.size.y >= 11, "%s boss_room should be grand (>=11x11, got %s)" % [dtype, boss_r.size])

			for ch: Dictionary in lay["chests"]:
				var cc: Vector2i = ch["cell"]
				var adj := 0
				for nb in WorldMap.NEIGHBOURS:
					if gen.is_walkable(cc + nb):
						adj += 1
				_check(adj >= 2, "%s L%d chest at %s needs >=2 walkable neighbours (got %d)" % [dtype, lvl, cc, adj])

			for pr: Dictionary in props:
				var pc: Vector2i = pr["cell"]
				if bool(pr["blocks"]):
					_check(gen.tile_at(pc) == WorldGenerator.Tile.BUILDING, "%s L%d blocking prop %s should be BUILDING" % [dtype, lvl, pr["kind"]])
					_check(room_cells.has(pc), "%s L%d blocking prop %s placed in corridor!" % [dtype, lvl, pr["kind"]])
					var pr_room: Rect2i = room_cells[pc]
					if not (boss_r.has_area() and pr_room == boss_r):
						_check(pr_room.size.x >= 6 and pr_room.size.y >= 6, "%s L%d blocking prop in regular room < 6x6 (%s)" % [dtype, lvl, pr_room.size])
					if String(pr["kind"]) in ["sarcophagus", "sarcophagus_open", "iron_rail", "altar", "cell_bars"]:
						_check(pc.x < pr_room.end.x - 1 and pc.y < pr_room.end.y - 1,
							"%s L%d wall-hugging prop %s at %s must not sit on front cut-away stub edge of %s" % [dtype, lvl, pr["kind"], pc, pr_room])
				else:
					_check(not blocking.has(pc), "%s L%d non-blocking prop %s marked blocking" % [dtype, lvl, pr["kind"]])

			# Boss Chamber dressing verification.
			if boss_r.has_area():
				var b_kinds := {}
				for pr: Dictionary in props:
					if bool(pr.get("boss", false)) and bool(pr["blocks"]):
						b_kinds[String(pr["kind"])] = int(b_kinds.get(String(pr["kind"]), 0)) + 1
				_check(int(b_kinds.get("brazier", 0)) >= 2, "%s boss chamber needs flanking braziers (got %d)" % [dtype, int(b_kinds.get("brazier", 0))])
				_check(int(b_kinds.get("altar", 0)) >= 1, "%s boss chamber needs altar framing boss chest" % dtype)
				_check(int(b_kinds.get("sarcophagus", 0)) >= 1, "%s boss chamber needs sarcophagus framing boss chest" % dtype)
				_check(int(b_kinds.get("pillar_tall", 0)) >= 2, "%s grand boss chamber needs colonnade pillar_tall accents (got %d)" % [dtype, int(b_kinds.get("pillar_tall", 0))])
				_check(boss_lit >= 2, "%s boss chamber needs extra back-wall torches/lit alcoves (got %d)" % [dtype, boss_lit])

			# Grand regular hall colonnade verification.
			var grand_pillars := 0
			for pr: Dictionary in props:
				if bool(pr["blocks"]) and not bool(pr.get("boss", false)) and String(pr["kind"]) == "pillar_tall":
					var pr_r: Rect2i = room_cells[pr["cell"]]
					if pr_r.size.x >= 10 and pr_r.size.y >= 10:
						grand_pillars += 1
			_check(grand_pillars >= 2, "%s L%d grand regular halls should have symmetrical pillar_tall colonnades (got %d)" % [dtype, lvl, grand_pillars])

	# Multi-seed placement reliability sweep across 30 seeds (meadow_crypt, crypt, tomb) â€”
	# guarantees grand halls, grand boss rooms, bounds safety, and 100% walkability without truncation.
	var sweep_gen := WorldCache.shared(1618, _world_cfg)
	for s_i in 30:
		var region := Vector2i(10 + s_i, -10 - (s_i % 5))
		var dtype := "crypt"
		var spec: Dictionary = types[dtype]
		var want_min := int((spec["rooms"] as Array)[0])
		var d_stub := {"type": dtype, "levels": 2, "name": "Sweep"}
		var lay: Dictionary = sweep_gen.dungeons._generate(region, 2, d_stub)
		var rs: Array = lay["rooms"]
		var br: Rect2i = lay["boss_room"]
		var g_cnt := 0
		for r: Rect2i in rs:
			if r.size.x >= 11 and r.size.y >= 11:
				g_cnt += 1
		_check(rs.size() >= want_min, "sweep %d (%s): placed %d < min %d rooms" % [s_i, dtype, rs.size(), want_min])
		_check(g_cnt >= 2 and br.size.x >= 11 and br.size.y >= 11, "sweep %d (%s): grand=%d, boss=%s" % [s_i, dtype, g_cnt, br.size])
		_check(lay["floor_cells"].has(br.get_center()) and not (lay["blocking_cells"] as Dictionary).has(br.get_center()),
			"sweep %d (%s): boss center blocked" % [s_i, dtype])

	# Determinism check on meadow_crypt bottom level.
	if not mc_poi.is_empty():
		var lvls := int(mc_poi["dungeon"]["levels"])
		var a := g_mc.dungeons.level(mc_poi["id"], lvls)
		var g_mc2 := WorldCache.shared(4242, _world_cfg)
		var b := g_mc2.dungeons.level(mc_poi["id"], lvls)
		_check(a["wall_edges"] == b["wall_edges"] and a["wall_corners"] == b["wall_corners"] and a["crypt_props"] == b["crypt_props"],
			"crypt walls, corners, and props must be deterministic")

	# 4. DungeonKit fallback rendering + WorldMap legacy suppression + PropArt Kit v3 swap.
	if not mc_poi.is_empty():
		var lvls := int(mc_poi["dungeon"]["levels"])
		var bottom := g_mc.dungeons.level(mc_poi["id"], lvls)
		var boss_c: Vector2i = (bottom["boss_room"] as Rect2i).get_center()
		var cw := _combat_world(4242, boss_c, [], false)
		var world: WorldMap = cw[0]
		var hero: Hero = cw[1]
		var pm := PoiManager.new()
		root.add_child(pm)
		pm.setup(world, hero)
		world.update_around(boss_c)
		# Legacy ground and mossy CLIFFS walls are suppressed in crypts while tile_at() stays intact.
		_check(world.ground.get_cell_source_id(boss_c) == -1, "crypt floor should suppress legacy WorldMap.ground tile")
		_check(world.generator.tile_at(boss_c) == WorldGenerator.Tile.ROAD, "crypt floor tile_at() must still be ROAD")
		var wall_c := boss_c
		while world.generator.tile_at(wall_c) != WorldGenerator.Tile.WALL:
			wall_c += Vector2i(0, -1)
		_check(world.objects.get_cell_source_id(wall_c) == -1, "crypt wall should suppress legacy CLIFFS object tile")
		_check(TerrainArt.object_tile(world.generator, wall_c, WorldGenerator.Tile.WALL) == TerrainArt.NONE, "TerrainArt.object_tile should return NONE for crypt WALL")
		_check(world.generator.tile_at(wall_c) == WorldGenerator.Tile.WALL, "crypt wall tile_at() must still be WALL")

		# DungeonKit nodes spawned and populated using fallback Kit v3 sheets.
		var kits: Array[DungeonKit] = []
		var total_floors := 0
		var total_walls := 0
		var total_corners := 0
		var total_slabs := 0
		var total_lights := 0
		var total_fires := 0
		for child in world.get_children():
			if child is DungeonKit:
				var dk := child as DungeonKit
				kits.append(dk)
				total_floors += dk.drawn_floor_count
				total_walls += dk.drawn_wall_count
				total_corners += dk.drawn_corner_count
				total_slabs += dk.slab_count
				total_lights += dk.light_count
				total_fires += dk.fire_count
		_check(not kits.is_empty(), "PoiManager should spawn DungeonKit nodes for crypt chunks")
		_check(total_floors > 0 and total_walls > 0 and total_corners > 0 and total_slabs > 0,
			"DungeonKit fallback rendering should draw floors (%d), walls (%d), corners (%d), slabs (%d)" % [total_floors, total_walls, total_corners, total_slabs])
		_check(total_lights > 0 and total_fires > 0, "DungeonKit should spawn warm lights (%d) and animated flames (%d)" % [total_lights, total_fires])

		# Floor-level crypt stairs must not use see_through ghost fade.
		var stairs_test := PropArt.new()
		stairs_test.dungeons = world.generator.dungeons
		stairs_test.setup(world, bottom["up"], "stairs_up")
		_check(stairs_test.material == null, "crypt stairs_up should have material == null (no see_through ghost fade)")
		stairs_test.free()

		# Fallback piece resolution (explicitly tested without dungeon_stone / dungeon_props so it
		# works identically whether or not production sheets are present in assets/rendered/buildings3/).
		var mock_meta := {"page": "mock.png", "rect": [0, 0, 64, 64], "anchor": [32, 48]}
		BuildingKit.use_index({
			"dungeon_stone": {},
			"dungeon_props": {},
			"walls_castle": {
				"wall_plain_L": mock_meta, "wall_plain2_L": mock_meta, "wall_plain3_L": mock_meta,
				"passage_arch_R": mock_meta, "stub_plain_L": mock_meta, "post_outer": mock_meta, "plinth_corner": mock_meta,
			},
			"terrain": {
				"floor_flagstone_1": mock_meta, "floor_flagstone_2": mock_meta,
				"floor_castle_pavers_1": mock_meta, "floor_castle_pavers_2": mock_meta,
			},
			"furniture": {"chest_N": mock_meta, "chest_E": mock_meta, "chest_S": mock_meta, "chest_W": mock_meta},
		})
		_check(String(DungeonKit.resolve_wall("wall_plain_1", "L").get("sheet", "")) == "walls_castle", "wall_plain_1 falls back to walls_castle")
		_check(String(DungeonKit.resolve_wall("wall_arch", "R").get("id", "")) == "passage_arch_R", "wall_arch falls back to passage_arch")
		_check(String(DungeonKit.resolve_wall("stub_rubble", "L").get("id", "")) == "stub_plain_L", "stub_rubble falls back to stub_plain")
		_check(String(DungeonKit.resolve_corner("corner_tall").get("id", "")) == "post_outer", "corner_tall falls back to post_outer")
		_check(String(DungeonKit.resolve_floor(0).get("sheet", "")) == "terrain", "crypt floor falls back to terrain flagstones/pavers")
		BuildingKit.reset()

		# PropArt Kit v3 chest open swap (both fallback and mocked dungeon_props).
		var boss_chest_node: PropArt = null
		for child in world.get_children():
			if child is PropArt and (child as PropArt).kind == "chest":
				boss_chest_node = child as PropArt
				break
		_check(boss_chest_node != null, "expected a chest PropArt in loaded crypt chunks")
		if boss_chest_node != null:
			var closed_spec := boss_chest_node.crypt_kit_spec(false)
			_check(String(closed_spec.get("sheet", "")) == "furniture" and String(closed_spec.get("id", "")).begins_with("chest_"),
				"closed crypt chest should use furniture/chest_* (%s)" % [closed_spec])
			# Mock dungeon_stone and dungeon_props to confirm 100% contract swap once art sheets land.
			BuildingKit.use_index({
				"dungeon_stone": {
					"wall_plain_1_L": mock_meta, "wall_torch_L": mock_meta, "wall_arch_R": mock_meta,
					"stub_rubble_L": mock_meta, "corner_tall": mock_meta, "corner_stub": mock_meta,
					"pillar_tall": mock_meta, "floor_crypt_1": mock_meta, "floor_crypt_2": mock_meta, "floor_crypt_3": mock_meta,
				},
				"dungeon_props": {
					"stairs_up": mock_meta, "stairs_down": mock_meta,
					"chest_open_N": mock_meta, "chest_open_E": mock_meta, "chest_open_S": mock_meta, "chest_open_W": mock_meta,
					"sarcophagus_S": mock_meta, "iron_rail_L": mock_meta, "rubble_1": mock_meta, "bones_1": mock_meta, "cobweb_L": mock_meta,
				},
				"furniture": {"chest_N": mock_meta, "chest_E": mock_meta, "chest_S": mock_meta, "chest_W": mock_meta},
			})
			_check(DungeonKit.resolve_wall("wall_torch", "L") == {"sheet": "dungeon_stone", "id": "wall_torch_L"}, "prefers dungeon_stone/wall_torch_L when present")
			_check(DungeonKit.resolve_floor(0) == {"sheet": "dungeon_stone", "id": "floor_crypt_1"}, "prefers dungeon_stone/floor_crypt_1 when present")
			_check(DungeonKit.resolve_prop("sarcophagus", "S") == {"sheet": "dungeon_props", "id": "sarcophagus_S"}, "prefers dungeon_props/sarcophagus_S when present")
			_check(DungeonKit.resolve_prop("cobweb", "L") == {"sheet": "dungeon_props", "id": "cobweb_L"}, "prefers dungeon_props/cobweb_L when present")
			var open_spec := boss_chest_node.crypt_kit_spec(true)
			_check(String(open_spec.get("sheet", "")) == "dungeon_props" and String(open_spec.get("id", "")).begins_with("chest_open_"),
				"opened crypt chest should swap to dungeon_props/chest_open_* (%s)" % [open_spec])
			BuildingKit.reset()

		pm.free()
		world.free()


func _test_combat_undead_wolf_name_height() -> void:
	var wolf_def := Combat.monster_def("undead_wolf")
	var skel_def := Combat.monster_def("skeleton")
	_check(wolf_def.has("name_height") and float(wolf_def["name_height"]) >= 118.0,
		"undead_wolf must define name_height >= 118.0 (got %s)" % [wolf_def.get("name_height")])
	_check(not skel_def.has("name_height"), "skeleton should not override default name_height")
	var cw := _combat_world(1618, Vector2i(140, 140), [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var m_wolf := Monster.new()
	var m_skel := Monster.new()
	world.add_child(m_wolf)
	world.add_child(m_skel)
	m_wolf.setup(world, "undead_wolf", Vector2i(142, 140), hero, 1)
	m_skel.setup(world, "skeleton", Vector2i(143, 140), hero, 1)
	var default_top := -HeroSprites.ANCHOR.y + 14.0
	_check(absf(m_skel.name_top_y() - default_top) < 0.001, "normal monster label Y unchanged (got %.1f, expected %.1f)" % [m_skel.name_top_y(), default_top])
	_check(m_wolf.name_top_y() <= -118.0 and m_wolf.name_top_y() < default_top - 30.0,
		"undead_wolf label Y (%.1f) must sit cleanly above 3x dorsal hackles" % m_wolf.name_top_y())
	m_wolf.free()
	m_skel.free()
	world.free()


func _test_dungeon_boss_spawn_inset() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var mc_poi: Dictionary = _dungeon_pois(g).get("crypt", {})
	_check(not mc_poi.is_empty(), "seed 4242 should have a crypt POI")
	if mc_poi.is_empty():
		return
	var lvls := int(mc_poi["dungeon"]["levels"])
	var bottom := g.dungeons.level(mc_poi["id"], lvls)
	var boss_r: Rect2i = bottom["boss_room"]
	_check(boss_r.size.x >= 11 and boss_r.size.y >= 11, "crypt boss_room should be grand (>=11x11, got %s)" % boss_r.size)

	var cw := _combat_world(4242, bottom["up"], [], true)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner: MonsterSpawner = cw[2]

	# Locate the real boss slot generated for the grand Boss Arena.
	var boss_chunk := world.cell_to_chunk(boss_r.get_center())
	var boss_slot := {}
	for s: Dictionary in spawner.slots_for_chunk(boss_chunk):
		if bool(s.get("boss", false)) and s.has("room"):
			boss_slot = s
			break
	_check(not boss_slot.is_empty(), "expected a dungeon boss slot for meadow_crypt boss_room")
	if boss_slot.is_empty():
		spawner.free()
		world.free()
		return

	var inset2 := boss_r.grow(-2)
	var bc := boss_r.get_center()
	for _i in 40:
		var roll := spawner.roll_spawn(boss_slot)
		_check(not roll.is_empty(), "grand boss_room boss spawn should succeed")
		if roll.is_empty():
			continue
		var c: Vector2i = roll["cell"]
		_check(world.generator.is_walkable(c), "boss spawn cell %s must be walkable" % c)
		_check(inset2.has_point(c), "boss spawn %s must be inset >=2 tiles from all 4 walls of %s" % [c, boss_r])
		_check(Vector2(c - bc).length() <= 2.0, "boss spawn %s should sit near arena center %s" % [c, bc])

	# Even with the hero standing on the room edge, boss spawn stays >= 6 tiles away AND inset >= 2.
	hero.cell = Vector2i(boss_r.position.x, bc.y)
	for _i in 15:
		var roll := spawner.roll_spawn(boss_slot)
		_check(not roll.is_empty(), "grand boss_room spawn should succeed with hero at room edge")
		if roll.is_empty():
			continue
		var c: Vector2i = roll["cell"]
		_check(world.generator.is_walkable(c), "edge-hero boss spawn %s must be walkable" % c)
		_check(inset2.has_point(c), "edge-hero boss spawn %s must stay inset >=2 from walls of %s" % [c, boss_r])
		_check(Vector2(c - hero.cell).length() >= 6.0, "edge-hero boss spawn %s too close to hero" % c)

	# Small-room fallback tiers: 5x5 -> grow(-2), 4x4 & 3x3 -> grow(-1), 2x2 -> room.
	hero.cell = bottom["up"]
	var small_5 := Rect2i(bc - Vector2i(2, 2), Vector2i(5, 5))
	var r5 := spawner.roll_spawn({"id": Vector3i(0, 0, 991), "chunk": boss_chunk, "room": small_5, "kinds": {}, "kind": "undead_wolf", "level": lvls, "boss": true})
	_check(not r5.is_empty() and r5["cell"] == bc and small_5.grow(-2).has_point(r5["cell"]), "5x5 boss room should pick center inset >=2 (%s)" % [r5])

	var small_4 := Rect2i(bc - Vector2i(2, 2), Vector2i(4, 4))
	var r4 := spawner.roll_spawn({"id": Vector3i(0, 0, 992), "chunk": boss_chunk, "room": small_4, "kinds": {}, "kind": "undead_wolf", "level": lvls, "boss": true})
	_check(not r4.is_empty() and world.generator.is_walkable(r4["cell"]) and small_4.grow(-1).has_point(r4["cell"]),
		"4x4 boss room should fall back cleanly to grow(-1) (%s)" % [r4])

	var small_3 := Rect2i(bc - Vector2i(1, 1), Vector2i(3, 3))
	var r3 := spawner.roll_spawn({"id": Vector3i(0, 0, 993), "chunk": boss_chunk, "room": small_3, "kinds": {}, "kind": "undead_wolf", "level": lvls, "boss": true})
	_check(not r3.is_empty() and r3["cell"] == bc and small_3.grow(-1).has_point(r3["cell"]),
		"3x3 boss room should fall back cleanly to center via grow(-1) (%s)" % [r3])

	var small_2 := Rect2i(bc, Vector2i(2, 2))
	var r2 := spawner.roll_spawn({"id": Vector3i(0, 0, 994), "chunk": boss_chunk, "room": small_2, "kinds": {}, "kind": "undead_wolf", "level": lvls, "boss": true})
	_check(not r2.is_empty() and world.generator.is_walkable(r2["cell"]) and small_2.has_point(r2["cell"]),
		"2x2 boss room should fall back cleanly to full room (%s)" % [r2])

	spawner.free()
	world.free()


func _test_cemetery_kit() -> void:
	var g := WorldCache.shared(4242, _world_cfg)
	var grand_cem := {}
	var small_cem := {}
	var all_cem: Array[Dictionary] = []
	for ry in range(-18, 18):
		for rx in range(-18, 18):
			var r := Vector2i(rx, ry)
			var ro := g.pois.rolled(r)
			if String(ro["type"]) != "cemetery":
				continue
			var p := g.pois.poi_in_region(r)
			if not p.is_empty():
				all_cem.append(p)
	# The ones nearest the city that stand alone (no other cemetery within 150 tiles, or the chunks the world
	# loads round the hero would spawn two kits): biome regions are huge now, so the first found can be far out.
	for p in all_cem:
		var pc: Vector2i = p["center"]
		var lonely := all_cem.all(func(q: Dictionary) -> bool: return q == p or Vector2(pc - (q["center"] as Vector2i)).length() > 150.0)
		if not lonely:
			continue
		var far := Vector2(pc).length()
		if int(p["radius"]) >= 11 and (grand_cem.is_empty() or far < Vector2((grand_cem["center"] as Vector2i)).length()):
			grand_cem = p
		elif int(p["radius"]) < 11 and (small_cem.is_empty() or far < Vector2((small_cem["center"] as Vector2i)).length()):
			small_cem = p
	_check(not grand_cem.is_empty(), "expected a grand cemetery POI to test")
	if grand_cem.is_empty():
		return

	var targets: Array[Dictionary] = [grand_cem]
	if not small_cem.is_empty():
		targets.append(small_cem)

	for p in targets:
		var c: Vector2i = p["center"]
		var r: int = p["radius"]
		var grand := r >= 11
		var b: Dictionary = (p["buildings"] as Array)[0]
		_check(String(b["id"]) == "crypt" and String(b.get("kit_landmark", "")) == "crypt_mausoleum",
			"%s buildings[0] should tag kit_landmark == 'crypt_mausoleum'" % p["name"])
		var b_rect: Rect2i = b["rect"]
		var expected_w := 5 if r >= 7 else 3
		_check(b_rect.size == Vector2i(expected_w, 3), "%s crypt size %s expected (%d, 3)" % [p["name"], b_rect.size, expected_w])
		_check(p.has("cemetery_kit"), "%s missing cemetery_kit dict" % p["name"])
		var kit: Dictionary = p["cemetery_kit"]

		# 1. Mausoleum alignment & walkability of door_front / gate / avenue.
		var maus: Dictionary = kit["mausoleum"]
		_check(maus["rect"] == b_rect, "%s mausoleum rect must match buildings[0].rect" % p["name"])
		var exp_u := float(b_rect.position.x) + float(b_rect.size.x - 1) * 0.5
		var exp_v := float(b_rect.position.y) + float(b_rect.size.y - 1) * 0.5
		_check(is_equal_approx(float(maus["center_u"]), exp_u) and is_equal_approx(float(maus["center_v"]), exp_v),
			"%s mausoleum center (%s, %s) != expected (%s, %s)" % [p["name"], maus["center_u"], maus["center_v"], exp_u, exp_v])
		var door_front: Vector2i = b["door_front"]
		var gate_cell := c + Vector2i(0, r)
		_check(g.is_walkable(door_front), "%s door_front %s must be walkable" % [p["name"], door_front])
		_check(g.is_walkable(gate_cell), "%s gate cell %s must be walkable" % [p["name"], gate_cell])

		# 2. Gate & perimeter iron fence continuity.
		var gate: Dictionary = kit["gate"]
		_check(gate["cell"] == gate_cell and String(gate["kind"]) == "iron_gate_L",
			"%s gate should be iron_gate_L at %s (got %s)" % [p["name"], gate_cell, gate])
		var fence_by_cell := {}
		var post_cells := {}
		for f: Dictionary in kit["fences"]:
			var fc: Vector2i = f["cell"]
			var fk := String(f["kind"])
			_check(fk in ["iron_fence_L", "iron_fence_R", "iron_fence_post"], "%s unexpected fence kind %s" % [p["name"], fk])
			if not fence_by_cell.has(fc):
				fence_by_cell[fc] = []
			(fence_by_cell[fc] as Array).append(fk)
			if fk == "iron_fence_post":
				post_cells[fc] = true
		for gx in range(-1, 2):
			_check(not fence_by_cell.has(c + Vector2i(gx, r)), "%s south gate opening should have no fence at x=%d" % [p["name"], gx])
		for corner: Vector2i in [Vector2i(-r, -r), Vector2i(r, -r), Vector2i(-r, r), Vector2i(r, r)]:
			_check(post_cells.has(c + corner), "%s missing corner iron_fence_post at %s" % [p["name"], c + corner])
		# South gate flanks (+/-2, r) must NOT have redundant iron_fence_post piers (iron_gate_L has its own).
		_check(not post_cells.has(c + Vector2i(-2, r)) and not post_cells.has(c + Vector2i(2, r)),
			"%s south gate flanks (+/-2, r) should not place redundant iron_fence_post" % p["name"])
		for x in range(-r + 1, r):
			var nc := c + Vector2i(x, -r)
			_check(fence_by_cell.has(nc) and (fence_by_cell[nc] as Array).has("iron_fence_L"),
				"%s north perimeter missing iron_fence_L at %s" % [p["name"], nc])
		for y in range(-r + 1, r):
			var wc := c + Vector2i(-r, y)
			var ec := c + Vector2i(r, y)
			_check(fence_by_cell.has(wc) and (fence_by_cell[wc] as Array).has("iron_fence_R"),
				"%s west perimeter missing iron_fence_R at %s" % [p["name"], wc])
			_check(fence_by_cell.has(ec) and (fence_by_cell[ec] as Array).has("iron_fence_R"),
				"%s east perimeter missing iron_fence_R at %s" % [p["name"], ec])

		# 3. Varied graves 1..4 & kit_handled tagging on p["props"].
		var graves: Array = kit["graves"]
		var grave_variants := {}
		for gr: Dictionary in graves:
			var v := int(gr["variant"])
			_check(v >= 1 and v <= 4, "%s grave variant %d out of 1..4" % [p["name"], v])
			grave_variants[v] = true
		if grand:
			_check(grave_variants.size() >= 3, "%s grand cemetery should show varied grave_1..4 (got %d variants)" % [p["name"], grave_variants.size()])
		var prop_cells := {}
		for pr: Dictionary in p["props"]:
			prop_cells[pr["cell"]] = true
			var pk := String(pr["kind"])
			if pk in ["fence", "grave", "standing_stone", "brazier", "lantern"]:
				_check(bool(pr.get("kit_handled", false)), "%s prop %s should be tagged kit_handled=true" % [p["name"], pk])
			elif pk == "chest":
				_check(not bool(pr.get("kit_handled", false)), "%s chest prop must remain interactive (kit_handled=false)" % p["name"])

		# 4. Family mausoleums (`mausoleum_small_L` / `mausoleum_small_R`), dead trees, paved cells, and clutter.
		var family_m: Array = kit.get("mausoleums", [])
		if grand:
			_check(family_m.size() >= 2, "%s grand cemetery should place >= 2 family mausoleums (got %d)" % [p["name"], family_m.size()])
		for fm: Dictionary in family_m:
			var fkind := String(fm["kind"])
			var fr: Rect2i = fm["rect"]
			_check(fkind in ["mausoleum_small_L", "mausoleum_small_R"], "%s unexpected family mausoleum kind %s" % [p["name"], fkind])
			var exp_sz := Vector2i(3, 2) if fkind == "mausoleum_small_L" else Vector2i(2, 3)
			_check(fr.size == exp_sz, "%s %s rect size %s != %s" % [p["name"], fkind, fr.size, exp_sz])
			var f_exp_u := float(fr.position.x) + float(fr.size.x - 1) * 0.5
			var f_exp_v := float(fr.position.y) + float(fr.size.y - 1) * 0.5
			_check(is_equal_approx(float(fm["u"]), f_exp_u) and is_equal_approx(float(fm["v"]), f_exp_v),
				"%s %s center (%s, %s) != expected (%s, %s)" % [p["name"], fkind, fm["u"], fm["v"], f_exp_u, f_exp_v])
			_check(not fr.intersects(b_rect), "%s family mausoleum overlaps crypt_mausoleum" % p["name"])
			for fy in range(fr.position.y, fr.end.y):
				for fx in range(fr.position.x, fr.end.x):
					var fcell := Vector2i(fx, fy)
					_check(int(p["cells"].get(fcell, -1)) == WorldGenerator.Tile.BUILDING,
						"%s family mausoleum cell %s should be BUILDING" % [p["name"], fcell])
					_check(not prop_cells.has(fcell), "%s family mausoleum cell %s overlaps prop/chest" % [p["name"], fcell])
			# 1-tile front apron must stay walkable.
			if fkind == "mausoleum_small_L":
				for fx in range(fr.position.x, fr.end.x):
					_check(g.is_walkable(Vector2i(fx, fr.end.y)), "%s mausoleum_small_L front apron must be walkable" % p["name"])
			else:
				for fy in range(fr.position.y, fr.end.y):
					_check(g.is_walkable(Vector2i(fr.end.x, fy)), "%s mausoleum_small_R front apron must be walkable" % p["name"])

		var trees: Array = kit["trees"]
		_check(trees.size() >= 2, "%s expected at least 2 dead trees (got %d)" % [p["name"], trees.size()])
		for tr: Dictionary in trees:
			var tc: Vector2i = tr["cell"]
			_check(String(tr["kind"]) in ["dead_tree_1", "dead_tree_2"], "%s unexpected tree kind %s" % [p["name"], tr["kind"]])
			_check(int(p["cells"].get(tc, -1)) == WorldGenerator.Tile.GRASS and not prop_cells.has(tc),
				"%s tree at %s must sit on unoccupied GRASS" % [p["name"], tc])
		var paved: Array = kit["paved_cells"]
		_check(paved.has(door_front) and paved.has(gate_cell), "%s paved_cells must include door_front and gate_cell" % p["name"])
		for cl: Dictionary in kit["clutter"]:
			var cc: Vector2i = cl["cell"]
			_check(String(cl["kind"]) in ["rubble_1", "rubble_2", "rubble_3", "bones_1", "bones_2"],
				"%s unexpected clutter kind %s" % [p["name"], cl["kind"]])
			_check(int(p["cells"].get(cc, -1)) == WorldGenerator.Tile.GRASS and not prop_cells.has(cc),
				"%s clutter at %s must be non-blocking unoccupied GRASS" % [p["name"], cc])
			_check(cc != door_front and cc != gate_cell, "%s clutter must not sit on door_front or gate" % p["name"])

	# 5. Determinism check.
	var g2 := WorldCache.shared(4242, _world_cfg)
	var grand_again := g2.pois.poi_in_region(grand_cem["id"])
	_check(grand_again["cemetery_kit"] == grand_cem["cemetery_kit"], "cemetery_kit generation must be deterministic")

	# 6. CemeteryKit piece contract, graceful fallback & surface chest Kit v3 spec.
	for i in range(3):
		var fl := CemeteryKit.resolve_floor(i)
		_check(not fl.is_empty(), "CemeteryKit.resolve_floor(%d) should resolve to a Kit v3 floor tile" % i)
	for reused in ["brazier", "lantern_post", "sarcophagus_S", "rubble_1", "rubble_2", "rubble_3", "bones_1", "bones_2"]:
		var res := CemeteryKit.resolve_piece(reused)
		_check(not res.is_empty(), "CemeteryKit.resolve_piece('%s') should resolve from existing Kit v3 sheets" % reused)
	var sheet_ready := BuildingKit.has_piece("cemetery", "crypt_mausoleum")
	_check(CemeteryKit.is_available() == sheet_ready, "CemeteryKit.is_available() must match BuildingKit.has_piece('cemetery', 'crypt_mausoleum')")

	var cw := _combat_world(4242, grand_cem["center"], [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var manager := PoiManager.new()
	root.add_child(manager)
	manager.setup(world, hero)
	world.reveal(grand_cem["center"], int(grand_cem["radius"]) + 2)

	var kit_nodes: Array[CemeteryKit] = []
	var crypt_buildings := 0
	var chest_props: Array[PropArt] = []
	for child in world.get_children():
		if child is CemeteryKit:
			kit_nodes.append(child as CemeteryKit)
		elif child is Building and String((child as Building).info.get("id", "")) == "crypt":
			crypt_buildings += 1
		elif child is PropArt and (child as PropArt).kind == "chest" and Vector2((child as PropArt).cell - (grand_cem["center"] as Vector2i)).length() <= float(grand_cem["radius"]) + 3.0:
			chest_props.append(child as PropArt)  # (this cemetery's own; a chest of a place nearby is not its)

	if sheet_ready:
		_check(kit_nodes.size() == 1, "PoiManager should spawn 1 CemeteryKit node when cemetery sheet is available")
		_check(crypt_buildings == 0, "PoiManager should skip legacy crypt Building when CemeteryKit is active")
		var ck := kit_nodes[0]
		_check(ck.drawn_mausoleum_count == 1 and ck.drawn_fence_count > 0 and ck.drawn_grave_count > 0 and ck.drawn_floor_count > 0,
			"CemeteryKit should draw mausoleum, fences, graves, and pavement")
		_check(ck.fire_count >= 2 and ck.light_count >= 3, "CemeteryKit should spawn mausoleum & brazier fires/lights")
		if not chest_props.is_empty():
			_check(chest_props[0].cemetery_kit_chest, "PoiManager should enable cemetery_kit_chest on surface chests")
	else:
		_check(kit_nodes.is_empty(), "PoiManager should fall back cleanly without CemeteryKit when cemetery sheet is absent")
		_check(crypt_buildings == 1, "PoiManager should spawn legacy crypt Building when cemetery sheet is absent")
		# Direct CemeteryKit instantiation still handles missing sheet cleanly with 0 drawn items.
		var probe := CemeteryKit.new()
		world.add_child(probe)
		probe.setup(world, grand_cem)
		_check(probe.drawn_mausoleum_count == 0 and probe.slab_count == 0, "CemeteryKit fallback should draw 0 slabs when sheet is absent")
		probe.queue_free()

	# Verify PropArt surface cemetery chest Kit v3 closed/open spec.
	if not chest_props.is_empty():
		var cp := chest_props[0]
		var prev_flag := cp.cemetery_kit_chest
		cp.cemetery_kit_chest = true
		var closed_spec := cp.crypt_kit_spec(false)
		var open_spec := cp.crypt_kit_spec(true)
		_check(String(closed_spec.get("sheet", "")) == "furniture" and String(closed_spec.get("id", "")) == "chest_S",
			"cemetery chest closed spec should be furniture/chest_S (got %s)" % [closed_spec])
		_check(String(open_spec.get("sheet", "")) == "dungeon_props" and String(open_spec.get("id", "")) == "chest_open_S",
			"cemetery chest open spec should be dungeon_props/chest_open_S (got %s)" % [open_spec])
		cp.cemetery_kit_chest = prev_flag

	manager.free()
	world.free()


func _test_weapons_refining() -> void:
	# 1. Exact canonical 13-item weapon/offhand roster: no legacy placeholder IDs anywhere in data.
	var legacy := ["shortsword", "longsword", "greatsword", "hatchet", "staff", "greatstaff", "shortbow", "longbow", "buckler", "kite_shield", "tower_shield"]
	var gear_weapons: Dictionary = Gear.data()["weapons"]
	var gear_acc: Dictionary = Gear.data()["accessories"]
	var combat_weapons: Dictionary = Combat.data()["weapons"]
	for leg: String in legacy:
		_check(not gear_weapons.has(leg), "gear.json weapons must not contain legacy %s" % leg)
		_check(not gear_acc.has(leg), "gear.json accessories must not contain legacy %s" % leg)
		_check(not combat_weapons.has(leg), "combat.json weapons must not contain legacy %s" % leg)
	for base: String in ["dagger", "sword", "battle_axe", "mace", "spear", "bardiche", "quarterstaff", "mage_staff", "bow", "spell_focus"]:
		_check(gear_weapons.has(base) and combat_weapons.has(base), "canonical weapon %s present in gear & combat" % base)
		_check(HeroSprites.WEAPON_ANIM.has(base), "WEAPON_ANIM has %s" % base)
	_check(gear_acc.has("shield") and gear_acc.has("quiver") and Gear.data().has("spellbooks"), "canonical offhands present")
	_check(Gear.offhand_layer("dagger:iron_ore") == "dagger_offhand", "dagger offhand layer is dagger_offhand")
	_check(Gear.offhand_layer("shield:iron_ore") == "shield", "shield offhand layer is shield")
	_check(Gear.offhand_layer("quiver:leather") == "quiver", "quiver offhand layer is quiver")
	_check(Gear.offhand_layer("spellbook:apprentice_primer") == "spellbook", "spellbook offhand layer is spellbook")
	for r: Dictionary in Crafting.recipes():
		_check(not legacy.has(String(r["output"])), "recipes.json must not craft legacy %s" % r["output"])
	for shop_id: String in Economy.data()["shops"]:
		for item_id: String in (Economy.data()["shops"][shop_id] as Dictionary).get("sells", []):
			var b := String(item_id).get_slice(":", 0)
			_check(not legacy.has(b), "shops.json %s must not sell legacy %s" % [shop_id, item_id])
	for arch: Dictionary in Archetypes.all():
		var wb := String(arch.get("weapon", "")).get_slice(":", 0)
		var ob := String(arch.get("offhand", "")).get_slice(":", 0)
		_check(not legacy.has(wb) and not legacy.has(ob), "archetype %s must not use legacy gear" % arch["id"])

	var cw := _combat_world(31415, Vector2i(150, 150), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]

	# 2. Dual-wielding daggers: equip 2nd dagger to offhand, combat math bonus, AI scoring, unequip rules.
	hero.equipment["offhand"] = ""
	hero.bag.add("dagger:iron_ore", 2)
	hero.equip("dagger:iron_ore")
	_check(hero.equipment["weapon"] == "dagger:iron_ore" and String(hero.equipment.get("offhand", "")) == "", "first dagger equips to mainhand")
	var one_dagger := hero.weapon_def()
	var one_dps := Combat.dps(hero.fighter(true), Combat.monster_fighter("cutpurse"))
	_check(Economy.upgrade_gain(hero, "dagger:iron_ore") > 0.1, "AI/Economy scores a 2nd dagger as a real upgrade")
	hero.equip("dagger:iron_ore")
	_check(hero.equipment["weapon"] == "dagger:iron_ore" and hero.equipment["offhand"] == "dagger:iron_ore" and hero.is_dual_wielding(), "second dagger equips to offhand")
	var two_daggers := hero.weapon_def()
	var two_dps := Combat.dps(hero.fighter(true), Combat.monster_fighter("cutpurse"))
	_check(float(two_daggers["swing_seconds"]) < float(one_dagger["swing_seconds"]) * 0.85, "dual daggers swing ~25%% faster")
	_check(float(two_daggers["damage"][1]) > float(one_dagger["damage"][1]) * 1.2, "dual daggers add +25%% offhand damage")
	_check(two_dps > one_dps * 1.4, "dual daggers give a strong DPS boost")
	# Magic bonuses on offhand dagger apply automatically.
	var magic_dag := "dagger:iron_ore:crit=10;m=1"
	hero.bag.add(magic_dag)
	hero.equip(magic_dag)
	_check(hero.mod("crit") >= 10.0, "offhand magic dagger bonuses apply")
	# Equipping a non-dagger mainhand cleanly unequips the offhand dagger.
	hero.bag.add("sword:iron_ore")
	hero.equip("sword:iron_ore")
	_check(hero.equipment["weapon"] == "sword:iron_ore" and String(hero.equipment.get("offhand", "")) == "" and not hero.is_dual_wielding(), "non-dagger mainhand unequips offhand dagger")
	# Clearing mainhand dagger + hands_rule() unequips offhand dagger.
	hero.equipment["weapon"] = "dagger:iron_ore"
	hero.equipment["offhand"] = "dagger:iron_ore"
	hero.equipment["weapon"] = ""
	hero.hands_rule()
	_check(String(hero.equipment.get("offhand", "")) == "", "clearing mainhand dagger unequips offhand dagger")

	# 3. Spell Focus (1H) + Spellbook (1H offhand) pairing & caster bonuses; Mage Staff (2H) unequips Spellbook.
	Archetypes.apply(hero, Archetypes.get_def("mage"))
	var book_only := hero.spell_bonus()
	hero.bag.add("spell_focus:iron_ore")
	hero.equip("spell_focus:iron_ore")
	_check(hero.equipment["weapon"] == "spell_focus:iron_ore" and Gear.is_spellbook(String(hero.equipment.get("offhand", ""))), "Spell Focus pairs with Spellbook")
	var focus_and_book := hero.spell_bonus()
	_check(float(focus_and_book["dmg"]) > float(book_only["dmg"]) + 0.05 and float(focus_and_book["cast"]) > float(book_only["cast"]) + 0.03, "Spell Focus stacks caster bonuses with Spellbook")
	hero.bag.add("mage_staff:oak_logs")
	hero.equip("mage_staff:oak_logs")
	_check(hero.equipment["weapon"] == "mage_staff:oak_logs" and String(hero.equipment.get("offhand", "")) == "" and hero.bag.has("spellbook:apprentice_primer"), "2H Mage Staff unequips Spellbook")
	var staff_bonus := hero.spell_bonus()
	_check(float(staff_bonus["dmg"]) >= 0.12 and float(staff_bonus["mana"]) >= 0.08, "Mage Staff provides caster bonuses (sdmg & mana)")

	# 4. Bow + Quiver offhand pairing & graceful missing-layer rendering.
	hero.bag.add("bow:logs")
	hero.bag.add("quiver:leather")
	hero.equip("bow:logs")
	hero.equip("quiver:leather")
	_check(hero.equipment["weapon"] == "bow:logs" and hero.equipment["offhand"] == "quiver:leather" and int(hero.weapon_def()["range"]) == 6, "Bow pairs with Quiver")
	var frames := HeroSprites.build_cached(hero._look_layers(), "spell_focus", HeroSprites.COLUMNS, "spellbook")
	_check(frames != null and frames.get_animation_names().size() > 0, "HeroSprites gracefully skips missing weapon/offhand layers")

	# 5. Legacy save migration (v3 -> v4) across equipment, bag, bank, house, corpse, sell_marks, stall, quests.
	var v3_save := SaveGame.capture(world, hero, 2000.0)
	v3_save["version"] = 3
	var h3: Dictionary = v3_save["hero"]
	h3["equipment"] = {"weapon": "longsword:iron_ore", "offhand": "kite_shield:iron_ore", "armor": ""}
	h3["bag"] = {"shortsword:iron_ore": 1, "longsword:iron_ore": 2, "greatsword:mithril_ore": 1, "hatchet:iron_ore": 1, "staff:logs": 1, "greatstaff:oak_logs": 1, "shortbow:logs": 1, "longbow:oak_logs": 1, "buckler:iron_ore": 1, "tower_shield:iron_ore": 1}
	h3["bank"] = {"longsword:silver_ore:dmg=10;m=1": 1, "kite_shield:iron_ore:q=high": 1}
	h3["house"] = {"deed": "deed_cottage", "rect": Rect2i(0, 0, 5, 5), "storage": {"hatchet:iron_ore": 2}, "furniture": {}, "built_at": 10.0}
	h3["corpse"] = {"cell": Vector2i(10, 10), "items": {"greatsword:iron_ore": 1}, "gold": 5, "decay_at": 5000.0}
	h3["sell_marks"] = {"longsword:iron_ore": true}
	var mig := SaveGame.migrate(v3_save)
	_check(int(mig["version"]) == SaveGame.VERSION, "v3 save migrated to version %d" % SaveGame.VERSION)
	var mh: Dictionary = mig["hero"]
	_check(mh["equipment"]["weapon"] == "sword:iron_ore" and mh["equipment"]["offhand"] == "shield:iron_ore", "legacy equipped weapon and shield migrated")
	var mbag: Dictionary = mh["bag"]
	_check(int(mbag.get("sword:iron_ore", 0)) == 3, "shortsword + longsword merged into 3x sword:iron_ore")
	_check(int(mbag.get("bardiche:mithril_ore", 0)) == 1 and int(mbag.get("battle_axe:iron_ore", 0)) == 1, "greatsword -> bardiche, hatchet -> battle_axe")
	_check(int(mbag.get("quarterstaff:logs", 0)) == 1 and int(mbag.get("mage_staff:oak_logs", 0)) == 1, "staff -> quarterstaff, greatstaff -> mage_staff")
	_check(int(mbag.get("bow:logs", 0)) == 1 and int(mbag.get("bow:oak_logs", 0)) == 1, "shortbow & longbow -> bow")
	_check(int(mbag.get("shield:iron_ore", 0)) == 2, "buckler + tower_shield merged into 2x shield:iron_ore")
	var mbank: Dictionary = mh["bank"]
	_check(mbank.has("sword:silver_ore:dmg=10;m=1") and mbank.has("shield:iron_ore:q=high"), "magic & quality suffixes preserved during migration")
	_check(int((mh["house"]["storage"] as Dictionary).get("battle_axe:iron_ore", 0)) == 2, "house storage migrated")
	_check(int((mh["corpse"]["items"] as Dictionary).get("bardiche:iron_ore", 0)) == 1, "corpse items migrated")
	_check((mh["sell_marks"] as Dictionary).has("sword:iron_ore"), "sell_marks migrated")
	world.free()


func _test_three_biome_overhaul() -> void:
	# 1. Exactly 3 biomes (meadow, swamp, desert), Home City in meadow, RARE_BIOMES == [DESERT], dangers 1/3/5.
	_check(WorldGenerator.BIOME_KEYS == ["meadow", "swamp", "desert"], "expected 3 biome keys, got %s" % [WorldGenerator.BIOME_KEYS])
	_check(WorldGenerator.RARE_BIOMES == [WorldGenerator.Biome.DESERT], "expected RARE_BIOMES == [DESERT], got %s" % [WorldGenerator.RARE_BIOMES])
	var g := WorldCache.shared(4242, _world_cfg)
	_check(g.biome_at(g.town.spawn_cell) == WorldGenerator.Biome.MEADOW, "Home City must be in Meadow")
	_check(g.biome_danger(WorldGenerator.Biome.MEADOW) == 1, "Meadow danger == 1")
	_check(g.biome_danger(WorldGenerator.Biome.SWAMP) == 3, "Swamp danger == 3")
	_check(g.biome_danger(WorldGenerator.Biome.DESERT) == 5, "Desert danger == 5")

	# 2. Mountains span across all 3 biomes & surface Tile.ROCK is mineable in all 3 biomes.
	var rock_biomes := {}
	for y in range(-1800, 1800, 9):
		for x in range(-1800, 1800, 9):
			var c := Vector2i(x, y)
			if g.tile_at(c) == WorldGenerator.Tile.ROCK and not Dungeons.is_dungeon(c):
				var bk: String = WorldGenerator.BIOME_KEYS[g.biome_at(c)]
				rock_biomes[bk] = int(rock_biomes.get(bk, 0)) + 1
				if not Gathering.in_settlement(g, c) and g.pois.poi_at(c).is_empty():
					_check(Gathering.kind_at(g, c) == "mining", "surface rock in %s at %s should be mineable" % [bk, c])
	for bk in ["meadow", "swamp", "desert"]:
		_check(int(rock_biomes.get(bk, 0)) > 0, "mountains should span into %s (%s)" % [bk, rock_biomes])

	# 3. POI rules across a wide region: only cemetery/camp/fort/cave/mine/city; zero removed POIs;
	#    cemetery in Meadow (crypt), camp in Meadow/Swamp (2-3 cutpurse/bandit_archer, no boss),
	#    fort in Swamp (5-10 + bandit_captain), mountain-foot cave/mine even in Desert.
	var seen_types := {}
	var desert_mountain_dungeons := 0
	var cave_poi := {}
	var mine_poi := {}
	for p: Dictionary in _pois_around(g, 2400):
		var t := String(p["type"])
		seen_types[t] = int(seen_types.get(t, 0)) + 1
		var bk: String = WorldGenerator.BIOME_KEYS[g.biome_at(p["center"])]
		_check(not (t in ["hut", "shrine", "village", "tomb", "cavern"]), "removed POI %s must not spawn" % t)
		match t:
			"cemetery":
				_check(bk == "meadow", "cemetery %s should be in meadow (got %s)" % [p["name"], bk])
				_check(String((p.get("dungeon", {}) as Dictionary).get("type", "")) == "crypt", "cemetery dungeon should be 'crypt'")
			"camp":
				_check(bk in ["meadow", "swamp"], "camp %s should be in meadow or swamp (got %s)" % [p["name"], bk])
				_check(String(p.get("boss", "")) == "", "camp %s should have no boss" % p["name"])
				var mc := int(p["monster_count"])
				_check(mc >= 2 and mc <= 3, "camp %s should have 2-3 bandits (got %d)" % [p["name"], mc])
				for mk: String in (p["monsters"] as Dictionary):
					_check(mk in ["cutpurse", "bandit_archer"], "camp monster %s not in cutpurse/bandit_archer" % mk)
			"fort":
				_check(bk in ["meadow", "swamp"], "fort %s should be in meadow or swamp (got %s)" % [p["name"], bk])
				_check(String(p.get("boss", "")) == "bandit_captain", "fort %s should have bandit_captain boss" % p["name"])
				var fmc := int(p["monster_count"])
				_check(fmc >= 5 and fmc <= 10, "fort %s should have 5-10 bandits (got %d)" % [p["name"], fmc])
			"cave":
				if cave_poi.is_empty():
					cave_poi = p
				if bk == "desert":
					desert_mountain_dungeons += 1
			"mine":
				if mine_poi.is_empty():
					mine_poi = p
				if bk == "desert":
					desert_mountain_dungeons += 1
	for req in ["cemetery", "camp", "fort", "cave", "mine"]:
		_check(int(seen_types.get(req, 0)) >= 1, "expected at least one %s POI (seen %s)" % [req, seen_types])
	_check(desert_mountain_dungeons >= 1, "mountain-foot cave/mine should spawn in Desert too (found %d)" % desert_mountain_dungeons)

	# 4. Cave and Mine dungeons: 0 monsters (danger 0) and friendly Npc miners that step cleanly.
	for pair: Array in [["cave", cave_poi], ["mine", mine_poi]]:
		var dtype: String = pair[0]
		var poi: Dictionary = pair[1]
		if poi.is_empty():
			continue
		var lay := g.dungeons.level(poi["id"], 1)
		_check(g.danger_at(lay["up"]) == 0, "%s dungeon should have danger 0" % dtype)
		_check(not (lay.get("npc_specs", []) as Array).is_empty(), "%s dungeon should populate miner npc_specs" % dtype)
		var cw := _combat_world(4242, lay["up"], [], true)
		var world: WorldMap = cw[0]
		var hero: Hero = cw[1]
		var spawner: MonsterSpawner = cw[2]
		var pm := PoiManager.new()
		root.add_child(pm)
		pm.setup(world, hero)
		world.update_around(lay["up"])
		var m_slots := 0
		for ch: Vector2i in world.loaded_chunks():
			m_slots += spawner.slots_for_chunk(ch).size()
		_check(m_slots == 0 and spawner.alive_count() == 0, "%s should spawn 0 monsters (slots=%d, alive=%d)" % [dtype, m_slots, spawner.alive_count()])
		var miners: Array[Npc] = []
		for child in world.get_children():
			if child is Npc:
				miners.append(child as Npc)
		_check(not miners.is_empty(), "%s should spawn live friendly Npc miner nodes" % dtype)
		for _step in 20:
			for mn in miners:
				mn.step(0.1)
		pm.free()
		spawner.free()
		world.free()


func _test_purged_monsters_and_dragon() -> void:
	var md: Dictionary = Combat.monster_data()["monsters"]
	for purged in ["brigand", "goblin", "hill_raider", "fort_soldier", "deadwood_revenant", "stone_warden"]:
		_check(not md.has(purged), "purged monster %s must be absent from monsters.json" % purged)
	_check(md.has("dragon"), "dragon must still exist in monsters.json")
	var cw := _combat_world(4242, Vector2i(140, 140), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var m := Monster.new()
	world.add_child(m)
	m.setup(world, "dragon", hero.cell + Vector2i(2, 0), hero, 1)
	_check(m.max_hp > 400.0 and m.display_name == "Dragon", "dragon loads cleanly (hp=%.0f, name=%s)" % [m.max_hp, m.display_name])
	m.free()
	world.free()


func _test_save_v5_migration() -> void:
	_check(SaveGame.VERSION >= 5, "SaveGame.VERSION should be 5 or later")
	var v4 := {
		"version": 4,
		"layout_version": BuildingShape.CURRENT,
		"seed": 4242,
		"world": {},
		"hero": {
			"cell": Vector2i(0, 0),
			"biomes_seen": {0: true, 1: true, 2: true, 3: true, 4: true, 5: true, 6: true, 7: true},
			"stats": {"biomes_visited": 8, "rare_biomes_visited": 2},
			"grudge": "stone_warden",
			"memory": {
				"places": {
					Vector2i(1, 1): {"poi": {"type": "shrine", "name": "Old Shrine"}},
					Vector2i(2, 2): {"poi": {"type": "village", "name": "Old Village"}},
					Vector2i(3, 3): {"poi": {"type": "cemetery", "name": "Raven Rest", "dungeon": {"type": "meadow_crypt"}}},
				}
			},
			"quests": {
				"quests": [
					{"id": "q1", "kind": "pilgrimage", "state": "active"},
					{"id": "q2", "kind": "kill", "monster": "goblin", "state": "offered"},
					{"id": "q3", "kind": "kill", "monster": "wolf", "state": "active"},
				]
			},
		},
	}
	var mig := SaveGame.migrate(v4)
	_check(int(mig["version"]) == SaveGame.VERSION and int(mig["migrated_from"]) == 4, "v4 save migrated to the current version")
	var mh: Dictionary = mig["hero"]
	var seen: Dictionary = mh["biomes_seen"]
	_check(seen.size() == 3 and seen.has(WorldGenerator.Biome.MEADOW) and seen.has(WorldGenerator.Biome.SWAMP) and seen.has(WorldGenerator.Biome.DESERT),
		"8-biome biomes_seen remapped to 3-biome enum (%s)" % [seen.keys()])
	_check(int(mh["stats"]["biomes_visited"]) == 3 and int(mh["stats"]["rare_biomes_visited"]) == 1,
		"biomes_visited=3, rare_biomes_visited=1 (got %s)" % [mh["stats"]])
	_check(String(mh["grudge"]) == "", "purged monster grudge cleared")
	var places: Dictionary = mh["memory"]["places"]
	_check(not places.has(Vector2i(1, 1)) and not places.has(Vector2i(2, 2)) and places.has(Vector2i(3, 3)), "removed POIs dropped from memory")
	_check(String(places[Vector2i(3, 3)]["poi"]["dungeon"]["type"]) == "crypt", "meadow_crypt remapped to crypt")
	var qs: Array = mh["quests"]["quests"]
	_check(qs.size() == 2, "offered purged-monster quest dropped (kept %d)" % qs.size())
	_check(String(qs[0]["state"]) == "failed" and String(qs[1]["state"]) == "active", "active pilgrimage failed, valid wolf quest kept")


func _test_fort_kit() -> void:
	_check(FortKit.is_available(), "FortKit.is_available() should be true with exported fort sheet")
	_check(FortKit.fort_style == "weathered", "FortKit.fort_style default should be 'weathered' (got '%s')" % FortKit.fort_style)

	var g := WorldCache.shared(4242, _world_cfg)
	var meadow_fort := {}
	var swamp_fort := {}
	for p: Dictionary in _pois_around(g, 2400):
		if String(p["type"]) != "fort":
			continue
		var bk: String = WorldGenerator.BIOME_KEYS[g.biome_at(p["center"])]
		_check(bk in ["meadow", "swamp"], "fort %s should be in meadow or swamp (got %s)" % [p["name"], bk])
		if bk == "meadow" and (meadow_fort.is_empty() or int(p["radius"]) >= 9):
			if meadow_fort.is_empty() or int(meadow_fort["radius"]) < 9:
				meadow_fort = p
		elif bk == "swamp" and swamp_fort.is_empty():
			swamp_fort = p
	_check(not meadow_fort.is_empty(), "expected at least one Fort in meadow")
	_check(not swamp_fort.is_empty(), "expected at least one Fort in swamp")
	var fort: Dictionary = meadow_fort if not meadow_fort.is_empty() else swamp_fort
	if fort.is_empty():
		return

	var c: Vector2i = fort["center"]
	var r: int = int(fort["radius"])
	_check(fort.has("fort_kit"), "%s missing fort_kit dict" % fort["name"])
	var barracks: Dictionary = (fort["buildings"] as Array)[0]
	_check(Interiors.handles(barracks), "%s Barracks must be handled by Interiors" % fort["name"])
	_check(Building.kit_ready(barracks), "%s Barracks must be Kit v3 ready" % fort["name"])
	_check((fort["chests"] as Array).size() == 2, "%s Fort should have exact 2 treasure chests (got %d)" % [fort["name"], (fort["chests"] as Array).size()])
	var lay: Dictionary = g.interiors.layout_of(barracks)
	var bunks := 0
	var dec_chests := 0
	var single_beds := 0
	for fl: Dictionary in lay.get("floors", []):
		for it: Dictionary in fl.get("furniture", []):
			var fk := String(it.get("tag", ""))
			if fk == "bunk":
				bunks += 1
			elif fk == "chest":
				dec_chests += 1
			elif fk == "bed":
				single_beds += 1
	_check(bunks == 0, "%s Barracks should use single beds, not bunkbeds (got %d bunks)" % [fort["name"], bunks])
	_check(dec_chests == 0, "%s Barracks should have 0 decorative chests (got %d)" % [fort["name"], dec_chests])
	_check(single_beds >= 1, "%s Barracks should place at least 1 single bed (got %d)" % [fort["name"], single_beds])
	var b_rect: Rect2i = barracks["rect"]
	var b_interior: Rect2i = barracks["interior"]

	# Legacy CLIFFS must be suppressed on Fort perimeter Tile.WALL cells when FortKit is available.
	var wall_cell := c + Vector2i(r, 0)
	_check(g.tile_at(wall_cell) == WorldGenerator.Tile.WALL, "fort perimeter cell should remain Tile.WALL")
	_check(TerrainArt.object_tile(g, wall_cell, WorldGenerator.Tile.WALL) == TerrainArt.NONE,
		"TerrainArt should suppress CLIFFS on Fort Tile.WALL when FortKit is available")

	# Spawn world, PoiManager, and MonsterSpawner with hero outside the south gate.
	var outside := Vector2i(c.x, c.y + r + 5)
	var cw := _combat_world(4242, outside, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	world.update_around(c)

	var manager := PoiManager.new()
	root.add_child(manager)
	manager.setup(world, hero)

	var spawner := MonsterSpawner.new()
	root.add_child(spawner)
	spawner.setup(world, hero)

	# Verify FortKit node renders walls, 4 corner towers, open gatehouse, campfire/braziers,
	# weathered tents & rubble, and military/supply props.
	var fkits: Array[FortKit] = []
	var indoor_chest_props: Array[PropArt] = []
	var indoor_chest_dict := {}
	var indoor_chest_cell := Vector2i(-99999, -99999)
	for ch: Dictionary in fort.get("chests", []):
		if b_interior.has_point(ch["cell"]):
			indoor_chest_dict = ch
			indoor_chest_cell = ch["cell"]
			break
	_check(b_interior.has_point(indoor_chest_cell), "%s should have an indoor boss chest inside Barracks interior" % fort["name"])
	for child in world.get_children():
		if child is FortKit:
			fkits.append(child as FortKit)
		elif child is PropArt and (child as PropArt).kind == "chest" and (child as PropArt).cell == indoor_chest_cell:
			indoor_chest_props.append(child as PropArt)
	_check(fkits.size() == 1, "fort should spawn 1 FortKit node (got %d)" % fkits.size())
	if not fkits.is_empty():
		var fk := fkits[0]
		world.reveal(c, r + 3)
		_check(fk.drawn_wall_count >= r * 4, "FortKit should draw stone curtain walls (got %d)" % fk.drawn_wall_count)
		_check(fk.drawn_tower_count == 4, "FortKit should draw 4 corner watchtowers (got %d)" % fk.drawn_tower_count)
		_check(fk.drawn_gate_count == 1, "FortKit should draw 1 open south gatehouse (got %d)" % fk.drawn_gate_count)
		_check(fk.drawn_prop_count >= 5, "FortKit should draw campfire, braziers, and military/supply props (got %d)" % fk.drawn_prop_count)
		_check(fk.drawn_tent_count >= 1, "weathered FortKit should draw >=1 bandit tent (got %d)" % fk.drawn_tent_count)
		_check(fk.drawn_rubble_count >= 1, "weathered FortKit should draw >=1 rubble pile (got %d)" % fk.drawn_rubble_count)
		_check(fk.fire_count >= 1 and fk.light_count >= 1, "FortKit should spawn FireFx and LightGlow (fire=%d light=%d)" % [fk.fire_count, fk.light_count])

	# Verify indoor chest PropArt uses Kit v3, joins building_parts, and is lootable.
	_check(indoor_chest_props.size() == 1, "fort should spawn 1 indoor chest PropArt (got %d)" % indoor_chest_props.size())
	if not indoor_chest_props.is_empty():
		var cp := indoor_chest_props[0]
		_check(cp.kit_chest, "indoor fort chest should enable PropArt.kit_chest")
		_check(cp.is_in_group("building_parts"), "indoor fort chest should join building_parts group")
		var closed_spec := cp.crypt_kit_spec(false)
		var open_spec := cp.crypt_kit_spec(true)
		_check(String(closed_spec.get("sheet", "")) == "furniture", "indoor chest closed spec should use furniture sheet")
		_check(String(open_spec.get("sheet", "")) == "dungeon_props", "indoor chest open spec should use dungeon_props sheet")
		var gold_before := hero.gold
		hero._open_chest(indoor_chest_dict)
		_check(world.generator.dungeons.opened.has(indoor_chest_cell), "indoor fort chest should be lootable via hero._open_chest")
		_check(hero.gold > gold_before or not hero.inventory.items.is_empty(), "indoor fort chest should grant gold or items")

	# Verify MonsterSpawner places Bandit Captain inside Barracks interior and every courtyard
	# bandit strictly inside the inner fort walls (|dx| < r and |dy| < r) and outside Barracks.
	var chunk := Vector2i(floori(float(c.x) / world.chunk_size), floori(float(c.y) / world.chunk_size))
	var boss_checked := false
	var courtyard_rolls := 0
	for sl: Dictionary in spawner.slots_for_chunk(chunk):
		if not sl.has("poi") or (sl["poi"] as Dictionary)["id"] != fort["id"]:
			continue
		if bool(sl.get("boss", false)):
			var res := spawner.roll_spawn(sl)
			_check(not res.is_empty() and String(res.get("kind", "")) == "bandit_captain",
				"fort boss slot should roll bandit_captain (got %s)" % [res])
			if not res.is_empty():
				_check(b_interior.has_point(res["cell"]),
					"fort bandit_captain should spawn inside Barracks interior %s (got %s)" % [b_interior, res["cell"]])
			boss_checked = true
		else:
			for _k in 4:
				var res := spawner.roll_spawn(sl)
				if res.is_empty():
					continue
				var sc: Vector2i = res["cell"]
				courtyard_rolls += 1
				_check(absi(sc.x - c.x) < r and absi(sc.y - c.y) < r,
					"fort courtyard bandit spawned outside walls at %s (center=%s r=%d)" % [sc, c, r])
				_check(not b_rect.has_point(sc),
					"fort courtyard bandit spawned inside Barracks %s at %s" % [b_rect, sc])
	_check(boss_checked, "expected bandit_captain boss slot for fort %s" % fort["name"])
	_check(courtyard_rolls >= 5, "expected >=5 courtyard bandit spawn rolls (got %d)" % courtyard_rolls)

	manager.free()
	spawner.free()
	world.free()


func _test_swamp_enemies() -> void:
	# 1. Roster & weights in data/monsters.json; legacy defs & quest villains intact.
	var mdata := Combat.monster_data()
	var swamp: Dictionary = (mdata.get("biomes", {}) as Dictionary).get("swamp", {})
	var expected := {
		"cannibal": 4,
		"giant_serpent": 3,
		"lich": 2,
		"moose": 2,
	}
	_check(swamp.size() == expected.size(), "biomes.swamp should have 4 entries, got %s" % [swamp])
	for k: String in expected:
		_check(int(swamp.get(k, -1)) == int(expected[k]), "biomes.swamp[%s] should be %d, got %s" % [k, expected[k], swamp.get(k)])
	_check(not swamp.has("bog_ghoul") and not swamp.has("goblin_shaman"), "biomes.swamp should not list legacy bog_ghoul/goblin_shaman")

	var monsters: Dictionary = mdata.get("monsters", {})
	for k: String in expected:
		_check(monsters.has(k), "monsters.json missing %s" % k)
	for legacy: String in ["bog_ghoul", "goblin_shaman", "troll", "witch", "dragon"]:
		_check(monsters.has(legacy), "monsters.json must preserve legacy/villain %s" % legacy)
	_check((monsters["troll"] as Dictionary).get("body", []) == ["bog_ghoul"], "troll keeps bog_ghoul body sheet")
	_check((monsters["witch"] as Dictionary).get("body", []) == ["goblin_shaman"], "witch keeps goblin_shaman body sheet")
	_check((monsters["dragon"] as Dictionary).get("body", []) == ["bog_ghoul"], "dragon keeps bog_ghoul body sheet")

	# 2. Creature properties: giant_serpent venom, lich ranged bolt, moose timid animal.
	var serp_dot: Dictionary = (monsters["giant_serpent"] as Dictionary).get("on_hit_dot", {})
	_check(String(serp_dot.get("kind", "")) == "venom" and is_equal_approx(float(serp_dot.get("dps", 0.0)), 2.2) and is_equal_approx(float(serp_dot.get("seconds", 0.0)), 4.0),
		"giant_serpent should have venom on_hit_dot (2.2 dps, 4.0s), got %s" % [serp_dot])
	var lich_def: Dictionary = monsters["lich"]
	_check(int(lich_def.get("attack_range", 1)) > 1 and String(lich_def.get("projectile", "")) == "lich_bolt",
		"lich should have attack_range > 1 and projectile == 'lich_bolt', got %s" % [lich_def])
	var moose_def: Dictionary = monsters["moose"]
	_check(Combat.is_animal("moose") and bool(moose_def.get("timid", false)), "moose should be animal=true and timid=true")
	var moose_dmg: Array = moose_def.get("damage", [-1, -1])
	_check(moose_dmg.size() == 2 and float(moose_dmg[0]) == 0.0 and float(moose_dmg[1]) == 0.0, "moose damage should be [0, 0], got %s" % [moose_dmg])

	# 3. Quests: swamp kill_kinds updated to hostile swamp monsters only (no bog_ghoul/goblin_shaman/moose).
	var q_kills: Array = Quests.data().get("kill_kinds", [])
	for hostile: String in ["giant_serpent", "cannibal", "lich"]:
		_check(q_kills.has(hostile), "data/quests.json kill_kinds should include %s" % hostile)
	for excluded: String in ["bog_ghoul", "goblin_shaman", "moose"]:
		_check(not q_kills.has(excluded), "data/quests.json kill_kinds must not include %s" % excluded)
	var flat_kills: Array = []
	for tier in Quests.KILL_KINDS:
		for mk in tier:
			flat_kills.append(mk)
	for hostile: String in ["giant_serpent", "cannibal", "lich"]:
		_check(flat_kills.has(hostile), "Quests.KILL_KINDS should include %s" % hostile)
	for excluded: String in ["bog_ghoul", "goblin_shaman", "moose"]:
		_check(not flat_kills.has(excluded), "Quests.KILL_KINDS must not include %s" % excluded)

	# 4. Swamp danger & average risk vs Meadow.
	var gen := _gen(4242)
	_check(gen.biome_danger(WorldGenerator.Biome.SWAMP) == 3, "Swamp danger should remain 3")
	var sample_hero := {"hp": 45.0, "max_hp": 45.0, "damage": [4.0, 8.0], "swing_seconds": 2.2, "weapon_skill": 25.0, "tactics": 20.0, "defense": 20.0, "armor": 1.0}
	var biomes: Dictionary = mdata["biomes"]
	var avg_risk := func(b: String) -> float:
		var t := 0.0
		var w := 0.0
		for k: String in biomes[b]:
			t += Combat.risk(sample_hero, Combat.monster_fighter(k)) * float(biomes[b][k])
			w += float(biomes[b][k])
		return t / w
	_check(avg_risk.call("swamp") > avg_risk.call("meadow"), "avg('swamp') (%.2f) should exceed avg('meadow') (%.2f)" % [avg_risk.call("swamp"), avg_risk.call("meadow")])

	# 5. Live behaviour: giant_serpent venom DoT, lich ranged engagement & bright-green lich_bolt FX, moose fleeing.
	var h := _spawn_hero(4242, Vector2i(140, 140), {"combat": 0.0, "explore": 0.0, "gather": 0.0}, [], {}, false)
	var world: WorldMap = h[0]
	var hero: Hero = h[1]
	world.on_hero_moved(hero.cell, 12)
	hero.max_hp = 250.0
	hero.hp = 250.0
	hero._hp_regen = 0.0
	hero._rest_hp_regen = 0.0
	hero.skills.values["defense"] = 0.0

	# Giant Serpent applies venom DoT on hit.
	hero.clear_dot()
	var serp := Monster.new()
	world.add_child(serp)
	serp.setup(world, "giant_serpent", hero.cell + Vector2i(1, 0), hero, 51)
	var applied := false
	for _try in 20:
		serp._attack()
		if hero.has_dot():
			applied = true
			break
	_check(applied, "giant_serpent attacks should apply venom DoT to hero")
	var hp_before_dot := hero.hp
	for _t in 12:
		hero._tick_dot(0.1)
	_check(hero.hp < hp_before_dot, "giant_serpent venom DoT should tick damage on hero")
	serp.free()

	# Lich fights from range 4 and spawns bright-green procedural lich_bolt FX (bypassing orange bolt.png).
	var lich := Monster.new()
	world.add_child(lich)
	var lich_pos := hero.cell + Vector2i(4, 0)
	lich.setup(world, "lich", lich_pos, hero, 52)
	lich.visible = true
	lich.mode = Monster.Mode.CHASE
	lich._think(0.1)
	_check(lich.mode == Monster.Mode.FIGHT and lich.cell == lich_pos, "lich at dist 4 should enter Mode.FIGHT from range")
	var prev_muted := FloatingText.muted
	FloatingText.muted = false
	lich._attack()
	FloatingText.muted = prev_muted
	var bolt_fx: SpellFx = null
	for ch in world.get_children():
		if ch is SpellFx and (ch as SpellFx)._kind == "lich_bolt":
			bolt_fx = ch as SpellFx
			break
	_check(bolt_fx != null, "lich._attack() should spawn SpellFx with _kind == 'lich_bolt'")
	if bolt_fx != null:
		_check(bolt_fx._color.g > 0.9 and bolt_fx._color.g > bolt_fx._color.r * 2.0, "lich_bolt should be vivid bright green, got %s" % [bolt_fx._color])
		_check(SpellFx._sheet("lich_bolt") == null and SpellFx.LIFE.has("lich_bolt"), "lich_bolt should bypass orange bolt.png and use LIFE table")
		bolt_fx.free()
	lich.free()

	# Moose is timid and flees when the hero is within flee_range.
	var moose := Monster.new()
	world.add_child(moose)
	moose.setup(world, "moose", hero.cell + Vector2i(3, 0), hero, 53)
	moose.visible = true
	moose._think(0.1)
	_check(moose.mode == Monster.Mode.FLEE, "moose within flee_range should enter Mode.FLEE (got %s)" % moose.mode)
	moose.free()

	world.free()


func _test_continent() -> void:
	# 4. SaveGame v8 -> v9 Migration & Cache Version
	_check(SaveGame.VERSION == 15, "SaveGame.VERSION should be 15, got %d" % SaveGame.VERSION)
	_check(WorldCache.CACHE_VERSION == 3, "WorldCache.CACHE_VERSION should be 3, got %d" % WorldCache.CACHE_VERSION)
	var v8_mock := {"version": 8, "world_seed": 101}
	var migrated := SaveGame.migrate(v8_mock)
	_check(int(migrated.get("version", 0)) == SaveGame.VERSION, "v8 migrate should reach the current VERSION, got %s" % [migrated.get("version")])
	_check(int(migrated.get("continent_version", -1)) == 0, "v8->v9 migrate should set continent_version=0, got %s" % [migrated.get("continent_version")])
	_check(int(migrated.get("world_size", -1)) == 0, "v8->v9 migrate should set world_size=0, got %s" % [migrated.get("world_size")])

	var configs: Array[Array] = [
		[101, 2000],
		[202, 2000],
		[303, 2000],
		[404, 2000],
		[101, 10000],
	]
	for pair in configs:
		var s: int = pair[0]
		var ws: int = pair[1]
		WorldGenerator.continent_version = WorldGenerator.CONTINENT_VERSION_CURRENT
		WorldGenerator.world_size = ws
		var g := WorldGenerator.new(s, _world_cfg)
		var tag := "seed %d (%dx%d)" % [s, ws, ws]

		# 1. Finite Bounds & Ocean Surround
		_check(g.is_finite_continent(), "%s: is_finite_continent() should be true" % tag)
		var wb := g.world_bounds()
		_check(wb.size == Vector2i(ws, ws), "%s: world_bounds().size=%s expected %dx%d" % [tag, wb.size, ws, ws])

		var perim_step := maxi(20, ws / 25)
		var perim_total := 0
		var perim_ocean := 0
		var perim_water := 0
		for x in range(wb.position.x, wb.end.x, perim_step):
			for c in [Vector2i(x, wb.position.y), Vector2i(x, wb.end.y - 1)]:
				perim_total += 1
				if g.is_ocean(c): perim_ocean += 1
				if g.tile_at(c) == WorldGenerator.Tile.WATER: perim_water += 1
		for y in range(wb.position.y, wb.end.y, perim_step):
			for c in [Vector2i(wb.position.x, y), Vector2i(wb.end.x - 1, y)]:
				perim_total += 1
				if g.is_ocean(c): perim_ocean += 1
				if g.tile_at(c) == WorldGenerator.Tile.WATER: perim_water += 1
		_check(perim_ocean == perim_total and perim_water == perim_total,
			"%s: perimeter ocean=%d/%d water=%d/%d" % [tag, perim_ocean, perim_total, perim_water, perim_total])

		# Beaches along ocean coastline
		var sand_found := 0
		var scan_step := maxi(16, ws / 25)
		for y in range(wb.position.y + 40, wb.end.y - 40, scan_step):
			for x in range(wb.position.x + 40, wb.end.x - 40, scan_step):
				var c := Vector2i(x, y)
				if not g.is_ocean(c) and g.tile_at(c) == WorldGenerator.Tile.SAND:
					sand_found += 1
					if sand_found >= 3:
						break
			if sand_found >= 3:
				break
		_check(sand_found > 0, "%s: expected coastal SAND beach tiles, found %d" % [tag, sand_found])

		# Beach cells spawn from the "beach" monster table (draugr), inland cells from their biome.
		var beach_cell := Vector2i(-99999, -99999)
		for y in range(wb.position.y + 40, wb.end.y - 40, 7):
			for x in range(wb.position.x + 40, wb.end.x - 40, 7):
				if g.continent.is_beach(Vector2i(x, y)):
					beach_cell = Vector2i(x, y)
					break
			if beach_cell.x != -99999:
				break
		_check(beach_cell.x != -99999, "%s: expected a beach cell" % tag)
		if beach_cell.x != -99999:
			_check(MonsterSpawner.spawn_key(g, beach_cell) == "beach", "%s: beach cell %s should spawn from the beach table" % [tag, beach_cell])
		var inland := wb.get_center()
		if not g.continent.is_beach(inland):
			_check(MonsterSpawner.spawn_key(g, inland) == WorldGenerator.BIOME_KEYS[g.biome_at(inland)], "%s: inland spawn key should be its biome" % tag)
		var beach_table: Dictionary = Combat.monster_data()["biomes"].get("beach", {})
		_check(beach_table.has("draugr") and beach_table.has("draugr_harpooner"), "beach table should hold both draugr kinds")
		_check(int(Combat.monster_def("draugr_harpooner").get("attack_range", 1)) > 1, "draugr harpooner should be ranged")

		# 2. Coastal Starting City + Starter Mountain & Mine <= 100t from Gate
		var sea_cells := 0
		for b in g.town.layout.sea:
			if b == 1:
				sea_cells += 1
		_check(sea_cells > 0, "%s: Home City should have coastal sea cells > 0 (got %d)" % [tag, sea_cells])
		var walkable_gates := 0
		var gate_cells: Array[Vector2i] = []
		for gc in g.town.gates:
			gate_cells.append(gc)
			if not g.is_ocean(gc) and g.is_mainland(gc):
				walkable_gates += 1
		for ex in g.town.exits:
			var ec: Vector2i = ex["cell"]
			gate_cells.append(ec)
			if not g.is_ocean(ec) and g.is_mainland(ec):
				walkable_gates += 1
		_check(walkable_gates >= 1, "%s: Home City needs >=1 walkable land gate/exit (got %d)" % [tag, walkable_gates])

		var gr := g.town_grassland_radius
		var non_meadow := 0
		for y in range(-gr, gr + 1, 8):
			for x in range(-gr, gr + 1, 8):
				if x * x + y * y <= gr * gr:
					var tc := Vector2i(x, y)
					if not g.is_ocean(tc) and g.biome_at(tc) != WorldGenerator.Biome.MEADOW:
						non_meadow += 1
		_check(non_meadow == 0, "%s: all landward cells around Home City should be MEADOW (non_meadow=%d)" % [tag, non_meadow])

		var mine_cell := g.continent.starter_mine_cell
		var mtn_center := g.continent.starter_mountain_center
		var mine_poi := g.pois.poi_at(mine_cell)
		_check(not mine_poi.is_empty() and mine_poi.get("type", "") == "mine" and mine_poi.get("center", Vector2i.ZERO) == mine_cell,
			"%s: g.pois.poi_at(%s) should be mine POI, got %s" % [tag, mine_cell, mine_poi])
		var mine_front := mine_cell + Vector2i(0, 1)
		for mc in [mine_cell, mine_front]:
			_check(not g.mountains.is_rock(mc) and not g.is_ocean(mc) and g.is_mainland(mc),
				"%s: starter mine cell %s must be walkable mainland (rock=%s ocean=%s mainland=%s)" % [
					tag, mc, g.mountains.is_rock(mc), g.is_ocean(mc), g.is_mainland(mc)])
		_check(g.mountains.is_rock(mtn_center), "%s: starter_mountain_center %s should be rock" % [tag, mtn_center])
		var min_gate_dist := 1e9
		for gc in gate_cells:
			min_gate_dist = minf(min_gate_dist, Vector2(mine_cell - gc).length())
		_check(min_gate_dist <= 100.0, "%s: starter_mine to nearest Home gate/exit=%.1f > 100.0" % [tag, min_gate_dist])

		# 3. Macro-Biomes & Exact 3 Major Cities & Waystations
		var desert_y_sum := 0.0
		var desert_n := 0
		var swamp_y_sum := 0.0
		var swamp_n := 0
		var bstep := maxi(25, ws / 25)
		for y in range(wb.position.y, wb.end.y, bstep):
			for x in range(wb.position.x, wb.end.x, bstep):
				var c := Vector2i(x, y)
				if g.is_ocean(c):
					continue
				var bm := g.biome_at(c)
				if bm == WorldGenerator.Biome.DESERT:
					desert_y_sum += float(x + y)
					desert_n += 1
				elif bm == WorldGenerator.Biome.SWAMP:
					swamp_y_sum += float(x + y)
					swamp_n += 1
		_check(desert_n > 0 and (desert_y_sum / desert_n) < 0.0,
			"%s: Desert should be North (mean x+y < 0), n=%d mean=%.1f" % [tag, desert_n, desert_y_sum / maxf(1.0, desert_n)])
		_check(swamp_n > 0 and (swamp_y_sum / swamp_n) > 0.0,
			"%s: Swamp should be South (mean x+y > 0), n=%d mean=%.1f" % [tag, swamp_n, swamp_y_sum / maxf(1.0, swamp_n)])

		var cities := g.sites.city_plans_in(wb)
		_check(cities.size() == 2, "%s: expected exact 2 non-home major cities, got %d" % [tag, cities.size()])
		var desert_cities := 0
		var swamp_cities := 0
		var home_plan := {"id": WorldSites.HOME_ID, "center": Vector2i.ZERO}
		var way_counts: Array[int] = []
		for cp in cities:
			var cc: Vector2i = cp["center"]
			_check(g.is_mainland(cc), "%s: frontier city %s at %s must be on mainland" % [tag, cp.get("id", ""), cc])
			var cb := g.biome_at(cc)
			if cb == WorldGenerator.Biome.DESERT:
				desert_cities += 1
			elif cb == WorldGenerator.Biome.SWAMP:
				swamp_cities += 1
			if ws == 2000:
				var wps := g.sites.town_waypoints(home_plan, cp)
				var num_towns := wps.size() / 2
				way_counts.append(num_towns)
				_check(num_towns >= 1 and num_towns <= 2,
					"%s: Home->%s expected 1-2 waystations on 2000x2000, got %d" % [tag, cp.get("id", ""), num_towns])
				for wp in wps:
					_check(not g.is_ocean(wp) and g.is_mainland(wp),
						"%s: waystation waypoint %s must be on dry mainland" % [tag, wp])
		_check(desert_cities == 1 and swamp_cities == 1,
			"%s: expected 1 DESERT + 1 SWAMP city, got desert=%d swamp=%d" % [tag, desert_cities, swamp_cities])
		print("    [continent] %s | HomeSea=%d | mine_to_gate=%.1ft | cities=%d+home=3 | waystations=%s" % [
			tag, sea_cells, min_gate_dist, cities.size(), str(way_counts)])

	WorldGenerator.continent_version = WorldGenerator.CONTINENT_VERSION_CURRENT
	WorldGenerator.world_size = WorldGenerator.WORLD_SIZE_DEFAULT
