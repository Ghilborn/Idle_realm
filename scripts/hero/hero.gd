class_name Hero
extends Walker
## The player's hero. Has a rolled Personality, a Memory of what they've seen, Skills,
## a Bag (and a bank vault), life Stats, an Adventure Log and a Story of acts, and a
## Brain that picks the next plan. The Hero carries plans out:
##   travel (in hops of HOP_TILES for long trips) -> work on arrival -> short pause -> decide again
## While walking, the Brain re-checks every REEVAL_SECONDS and may switch plans.
## Gathering work is a series of swings; each swing takes one unit from the node.

signal activity_changed(text: String)
signal plan_changed(plan: Dictionary)
signal stats_changed()
## Short white status lines for the bottom-left of the screen ("You chop 1 Logs.").
signal work_message(text: String)
## A line for the on-screen feed about items gained or lost ("+4 Copper Ore", "Sold 3 Logs"), in the
## item's rarity colour (ItemColors).
signal item_message(text: String, color: Color)
signal scroll_found(spell_id: String)  # a Spell Scroll turned up: the HUD shows a notice to close
## Fishing, one cast at a time (see FishCast): a nibble, the fish taking the bait and the fight, then the result.
signal fish_nibble()
signal fish_hooked()
signal fish_caught(id: String)  # the item landed (a fish, or a treasure)
signal fish_escaped()
signal fish_trophy(id: String)  # an angler's trophy earned ("master_angler", "legendary_angler")

const HOP_TILES := 30.0
const HOP_STALL := 3  # hops without getting nearer, outside the city wall, before going through the city
const NO_GOAL := Vector2i(-99999, -99999)
const GATE_LEG_STEPS := 24  # outside the city wall: steps along the way round to a gate per leg
const CITY_SEARCH_TILES := 45.0  # in the city: places this near are first looked for in one search...
const CITY_SEARCH_MARGIN := 40  # ...over this much ground round them
const REEVAL_SECONDS := 4.0
const EXPLORE_LOG_EVERY := 2500  # tiles
const LOST_LOG_COOLDOWN := 90.0

## Screen directions as map-grid vectors (screen up = grid -x -y in this isometric layout).
const DIRECTION_VECTORS := {
	"n": Vector2(-1, -1), "e": Vector2(1, -1), "s": Vector2(1, 1), "w": Vector2(-1, 1),
}

var hero_name := "Hero"
var archetype := ""  # class chosen at creation (see data/archetypes.json)
var activity: String = ""
var personality: Personality
var memory := HeroMemory.new()
var skills := Skills.new()
var bag := Inventory.new(120.0)
var _popup_pending: Dictionary = {}  # item id (or "gold") -> net change, waiting to pop up
var _popup_timer := 0.0
var _wealth_seen := -1
## Uses left on the gathering tool in use, by kind ("mining", "lumberjacking"); a
## missing entry means a fresh tool. See tool_uses_left().
var tool_wear: Dictionary = {}
var _rock_check := 0.0
## Sprite layer of a tool shown in hand while gathering ("pickaxe", "hatchet"); "" =
## the equipped weapon.
var _held_tool := ""
## The figure that is seen: the hero in live 3D. (_sprite under it holds clear frames that only keep the time.)
var _hero3d: Hero3DSprite = null
## What was made, sold, banked... since the last town stop began (or over the time
## away); see Ledger.
var ledger: Dictionary = {}
var away: Dictionary = {}  # while catching up live on time away: what happened (see OfflineProgress)
var stall: Dictionary = {}  # the market stall (see Stall)
var quests := QuestLog.new()
var _quest_timer := 4.0
var _stall_check := 60.0
var bank := Inventory.new()
var house: House = null  # built from a deed (milestone 10)
var plot_cache: Dictionary = {}  # deed id -> Rect2i chosen for it
var land: Dictionary = {}  # the hero's fenced plot of land outside the city (Land, owner 2026-12-20): {rect, paid}
var land_props: Array = []  # the drawn fence pieces (PropArt; remade by Land.lay_fence, not saved)
var farm: Dictionary = {}  # the crops and fruit trees on the hero's land (Farming): anchor cell -> {id, at, last}
var city_plot: Dictionary = {}  # the city house plot the hero owns (CityPlots, 14.7): {sid, rect, price}
var plot_retry_at := -1.0  # clock time to look for a plot again after finding none
var adventure_log := AdventureLog.new()
var story := Story.new()
var brain: Brain
var life: Life  # needs, mood, wishes, friends: what the hero feels like doing
var plan: Dictionary = {}
var clock := 0.0  # seconds of game time this hero has lived
## 0 = fresh, 1 = worn out: the old reading of the stamina pool (1 - stamina / max). Reading it
## and writing it (a town stop sets 0, a training session adds some) both go through `_stamina`.
var fatigue: float:
	get:
		return 1.0 - stamina_fraction()
	set(v):
		_stamina = max_stamina() * (1.0 - clampf(v, 0.0, 1.0))
var heading := 0.0  # radians on the map grid; drifts randomly while exploring
## Life statistics (story act goals read these).
var stats := {
	"tiles_explored": 0, "resources_gathered": 0, "ore_mined": 0, "logs_chopped": 0,
	"rare_finds": 0, "deposits": 0, "town_visits": 0, "biomes_visited": 0,
	"rare_biomes_visited": 0, "skill_total": 0.0, "monsters_killed": 0, "deaths": 0, "pois_discovered": 0, "pois_visited": 0,
	"dungeons_entered": 0, "deepest_level": 0, "chests_opened": 0, "bosses_defeated": 0,
}

var wander_min_distance := 4
var path_search_margin := 10
var base_reveal_radius := 7
var explore_radius := 18.0
var explore_candidates := 16

## Activity priorities (0-100): explore, gather (shared out between mining, lumberjacking and fishing), combat, craft (shared out between smithing, woodworking, tailoring and scribing), build.
var priorities := {"explore": 50.0, "gather": 50.0, "mining": 50.0, "lumberjacking": 50.0, "fishing": 30.0, "foraging": 8.0, "farming": 25.0, "cooking": 15.0, "combat": 0.0, "craft": 0.0, "smithing": 50.0, "woodworking": 50.0, "tailoring": 50.0, "scribing": 50.0, "build": 0.0}
## Explore direction priorities, 0-100 each, keyed "n", "e", "s", "w".
var direction_priorities := {"n": 0.0, "e": 0.0, "s": 0.0, "w": 0.0}

var _base_move_speed := 3.0
var _base_capacity := 120.0
var _reeval_left := REEVAL_SECONDS
var _dirty := false
var _trip_length := 0.0
var _swing_left := 0.0
var _session: Dictionary = {}  # item id -> count gathered this work session
var _session_swings := 0
var _biomes_seen: Dictionary = {}
var _tiles_for_skill := 0  # tiles revealed since the last Exploration use
var _explore_seconds := 0.0
var _next_explore_log := EXPLORE_LOG_EVERY
var _last_lost_log := -1.0e9
var lost_streak := 0  # trips in a row that found no way (the brain looks further afield: even back the way it came)
var _fishing_line: FishingLine
## Fishing state for the presentation: the cast in progress (null between work sessions), what the last cast gave,
## the catch log (fish id -> times caught), the trophies earned, and whether the hero is in a boat (deep ocean is
## fished from a boat only; the sailing work sets it).
var _fish_cast: FishCast = null
var _cast_pause := 0.0  # seconds left before the next cast after a result
var fish_result := ""  # "", "caught" or "escaped": how the last cast ended
var fish_caught_id := ""  # what the last cast landed
var fish_water_kind := ""  # the water kind the line is in
var fish_log: Dictionary = {}
var trophies: Array = []
var on_boat := false
var voyage: Sailing = null  # a boat trip in progress (Sailing); saved with the hero
var sail_next_at := 0.0  # clock time before which the brain plans no new trip (no going back and forth)
var _fish_show: FishingShow
var _fish_wobble := Vector2.ZERO  # the fight's shake now added to the sprite's position
var _fish_move_cd := 0.0
var catch_banner: CatchBanner  # the catch moment in play (null when none)
const CAST_SECONDS := 1.25  # of throwing the line out (ActorRig.CAST), always over before a fish can nibble
const CAST_LETS_GO := 0.70  # ... and when the line flies
var _strike_left := 0.0  # seconds left of the strike pose after a bite, or of throwing the line out
var _last_biome := -1
var _bag_full_logged := false
var dev_mode := false
## Far jumps (waystone, Teleport, respawn) of at least this many tiles wait for main.gd's JumpWarmer:
## the hero stands channelling (a cast, a shimmer) while the ground there is made ready, then goes.
## `jump_gate` is Callable(to: Vector2i, go: Callable, min_wait: float).
const JUMP_FAR_TILES := 120.0
var jump_gate: Callable
var death_gate: Callable
## Callable(to, go): fades to black round a far jump (main.gd); unset in sims and tests.
var fade_gate: Callable
## True while the screen is black round a jump or death: the hero stands and nothing can see or hurt it.
var veiled := false
## Seconds left in which the hero sticks to what it was doing (just after the game opens).
var settle_left := 0.0  # Callable(to, go): the death screen (DeathFade.begin); unset in sims: respawn at once
var jump_warm: Callable  # Callable(to) -> bool: is the ground there prepared (JumpWarmer.is_warm)
var jump_want: Callable  # Callable(to): prepare that goal first (JumpWarmer.want)
var jumping := false  # waiting for the gate: the hero stands still
var _jump_cast := false  # channelling (a spell or a waystone), not just waiting
var _jump_fx := 0.0
var _jump_color := Color("9ad0ff")
var _jump_saved := {}  # state, _work_left, _work_anim from before the channel
var _jump_late := false  # inside `then` of a jump that waited (the plan's path was made from the old cell)
var dev_input := Vector2.ZERO
var _dev_portal_cd := 0.0

# --- Combat state ---------------------------------------------------------------
var max_hp := 60.0
var hp := 60.0
var gold := 0  # carried (all of it is lost on death)
var bank_gold := 0
## Equipped gear ids by slot ("weapon" is the main hand; "chest", "legs", ...), e.g. "longsword:iron_ore".
var equipment: Dictionary = {}
var is_ghost := false
var spawner: MonsterSpawner  # set by Main; null in tests without monsters
var grudge_kind := ""  # monster kind that last killed this hero (Vengeful heroes hunt it)
var _attack_left := 0.0
var _armor := 0.0
var _hp_regen := 0.12
var _rest_hp_regen := 1.0
var blessing_until := -1.0  # clock time a shrine blessing wears off
var _dungeon_since := 0.0
var _dot_left := 0.0
var _dot_rate := 0.0
var _dot_kind := ""
var _dot_tick := 0.0
var _dot_source: Monster = null


func setup(world_map: WorldMap, start_cell: Vector2i, cfg: Dictionary, rng_seed: int, forced: Personality = null) -> void:
	world_map.hero = self  # (PropArt reads the hero's market stall through the map)
	bag.changed.connect(_on_bag_changed)
	quests.changed.connect(_stats_updated)
	_rng.seed = rng_seed
	personality = forced if forced != null else Personality.roll(_rng)
	brain = Brain.new(self)
	life = Life.new(self)
	var names: Array = cfg.get("names", ["Hero"])
	hero_name = String(names[_rng.randi_range(0, names.size() - 1)])

	_base_move_speed = GameData.num(cfg, "move_speed_tiles", move_speed_tiles)
	town_walk_speed = GameData.num(cfg, "town_walk_speed", town_walk_speed)
	rest_time_min = GameData.num(cfg, "rest_time_min", rest_time_min)
	rest_time_max = GameData.num(cfg, "rest_time_max", rest_time_max)
	wander_min_distance = int(cfg.get("wander_min_distance", wander_min_distance))
	path_search_margin = int(cfg.get("path_search_margin", path_search_margin))
	base_reveal_radius = int(cfg.get("reveal_radius", base_reveal_radius))
	explore_radius = GameData.num(cfg, "explore_radius", explore_radius)
	explore_candidates = int(cfg.get("explore_candidates", explore_candidates))
	_base_capacity = float(Gathering.data().get("bag_capacity", 120))
	var pri: Dictionary = cfg.get("priorities", {})
	for k: String in priorities:
		priorities[k] = float(pri.get(k, priorities[k]))
	var dirs: Dictionary = cfg.get("explore_directions", {})
	for k: String in direction_priorities:
		direction_priorities[k] = float(dirs.get(k, 0.0))
	_apply_bonuses()
	life.adopt_priorities()
	orders.clear()  # a new character starts with no orders: it follows its own inclinations
	life.interests = orders.interests()

	var start_gear: Dictionary = Gear.data().get("starting", {})
	equipment = {"weapon": String(start_gear.get("weapon", "sword:iron_ore"))}
	for slot: String in ["chest", "legs", "feet"]:  # the traveller's clothes and boots (classes only change weapon, chest, off hand)
		if String(start_gear.get(slot, "")) != "":
			equipment[slot] = String(start_gear[slot])
	if not saved_look.is_empty():  # a saved hero: composed once, as they will look (not the starting outfit first)
		equipment = (saved_look.get("equipment", equipment) as Dictionary).duplicate()
		archetype = String(saved_look.get("archetype", ""))
		female = bool(saved_look.get("female", false))
		Gear.view_female = female
		set_features(saved_look)
		saved_look = {}
	var hc: Dictionary = Combat.data().get("hero", {})
	_apply_bonuses()  # health and carrying come from Strength
	hp = max_hp
	_armor = float(hc.get("armor", 0))
	_hp_regen = float(hc.get("hp_regen_per_sec", 0.12))
	_rest_hp_regen = float(hc.get("rest_hp_regen_per_sec", 1.0))
	bag.add("bandage", int(hc.get("starting_bandages", 15)))
	# Archetypes (character creation) can hand out tools and extra kit; by default the
	# hero starts with no gathering tools and must earn the gold for them.
	var kit: Dictionary = cfg.get("starting_items", {})
	for id: String in kit:
		bag.add(id, int(kit[id]))
	ensure_torch()  # everyone starts with a torch
	gold = int(cfg.get("starting_gold", 0))
	setup_walker(world_map, start_cell, HeroSprites.hero_clips(false), rng_seed)
	world_map.cells_revealed.connect(_on_cells_revealed)
	cell_changed.connect(_on_cell_changed)
	skills.skill_milestone.connect(_on_skill_milestone)
	skills.skill_used.connect(_on_skill_used)
	story.act_completed.connect(_on_act_completed)
	memory.last_town_visit = 0.0
	heading = _rng.randf_range(-PI, PI)
	say("start", {"name": hero_name})
	say("act_start", {"act": story.current_name()})
	_note_biome(start_cell)
	rest(0.5)
	_set_activity("Getting ready…")


# --- Accessors used by the Brain and HUD ----------------------------------------

func world() -> WorldMap:
	return _world


func rng() -> RandomNumberGenerator:
	return _rng


func reveal_radius() -> int:
	return maxi(2, base_reveal_radius + roundi(personality.k("reveal_radius"))
		+ int(skills.value("exploration") / 20.0) + roundi(story.bonus("reveal_radius")))


## Multiplier on rare-find chances from personality and story rewards.
func rare_multiplier() -> float:
	var blessed := float(_shrine_spec().get("blessing_rare_bonus", 0.1)) if is_blessed() else 0.0
	return (1.0 + personality.k("rare_seek")) * (1.0 + story.bonus("rare_chance") + blessed) * (1.0 + mod("luck") / 100.0)


## The combined preferred direction on the map grid (zero vector = no preference).
## Length grows with slider strength: 0 (none) up to ~1 (one slider at 100).
func preferred_direction() -> Vector2:
	var pref := Vector2.ZERO
	for k: String in DIRECTION_VECTORS:
		pref += (DIRECTION_VECTORS[k] as Vector2).normalized() * (direction_priorities[k] / 100.0)
	return pref


func direction_label() -> String:
	var ns: float = direction_priorities["n"] - direction_priorities["s"]
	var ew: float = direction_priorities["e"] - direction_priorities["w"]
	var parts: Array[String] = []
	if absf(ns) >= 5:
		parts.append("north" if ns > 0 else "south")
	if absf(ew) >= 5:
		parts.append("east" if ew > 0 else "west")
	return "-".join(parts) if not parts.is_empty() else "anywhere"


## How far along the current task is (0..1), for the HUD's progress bar:
## working = time spent (or node units used, when gathering), travelling = distance covered.
func task_progress() -> float:
	if state == State.WORKING:
		var act := int(plan.get("act", -1))
		var by_time := clampf(1.0 - _work_left / _work_total, 0.0, 1.0)
		if Brain.gather_kind(act) != "":
			# Whichever comes first: the node running out, or the session's time limit.
			var start := float(plan.get("units_at_start", 1))
			var left := float(_world.resources.units_left(plan["node"], clock))
			return maxf(by_time, clampf(1.0 - left / maxf(1.0, start), 0.0, 1.0))
		return by_time
	if state == State.WALKING and not plan.is_empty() and _trip_length > 0.0:
		var left := Vector2(plan["dest"] - cell).length()
		return clampf(1.0 - left / _trip_length, 0.0, 1.0)
	return 0.0


## Adds an adventure log line for an event (see data/log.json).
func say(event: String, params: Dictionary = {}) -> void:
	var p := params.duplicate()
	if not p.has("name"):
		p["name"] = hero_name
	adventure_log.add(event, p, clock, personality, _rng)


# --- Player input -------------------------------------------------------------

func set_direction_priority(dir: String, value: float) -> void:
	if direction_priorities.has(dir):
		direction_priorities[dir] = clampf(value, 0.0, 100.0)
		_dirty = true


func set_priority(key: String, value: float) -> void:
	if priorities.has(key):
		priorities[key] = clampf(value, 0.0, 100.0)
		_dirty = true


## Toggles developer exploration mode: pauses automation, makes enemies friendly,
## unlocks night doors, and lets the onscreen joystick drive hero movement directly.
func set_dev_mode(on: bool) -> void:
	if dev_mode == on:
		return
	dev_mode = on
	dev_input = Vector2.ZERO
	_dev_portal_cd = 0.0
	obeys_locks = not on
	if on:
		clear_dot()
		plan.clear()
		_path.clear()
		_step_t = 0.0
		_casting.clear()
		_drop_line()
		_dirty = false
		rest(0.0)
		_set_activity("Developer mode (manual control)")
		plan_changed.emit(plan)
	else:
		_dirty = true
		if _world != null and brain != null:
			_decide()


func _step_dev_control() -> void:
	if _world == null or dev_input.length() < DevJoystick.DEADZONE:
		return
	if state == State.WALKING and not _path.is_empty():
		return
	var origin := _world.map_to_local(cell)
	var want := dev_input.normalized()
	var best_cell := cell
	var best_dot := 0.35
	var gen := _world.generator
	for dx in [-1, 0, 1]:
		for dy in [-1, 0, 1]:
			if dx == 0 and dy == 0:
				continue
			var n := cell + Vector2i(dx, dy)
			if not gen.is_walkable(n) or not _allows(cell, n):
				continue
			var screen_dir := (_world.map_to_local(n) - origin).normalized()
			var d := screen_dir.dot(want)
			if d > best_dot:
				best_dot = d
				best_cell = n
	if best_cell != cell:
		var steps: Array[Vector2i] = [best_cell]
		var on := best_cell + (best_cell - cell)  # (a second cell ahead: at this speed one step at a time would stutter)
		if gen.is_walkable(on) and _allows(best_cell, on):
			steps.append(on)
		follow(steps)


func _dev_check_portal() -> void:
	if _world == null or _dev_portal_cd > 0.0:
		return
	var gen := _world.generator
	if Dungeons.is_dungeon(cell):
		var here := Dungeons.locate(cell)
		var reg: Vector2i = here["region"]
		var lvl: int = int(here["level"])
		var lay := gen.dungeons.level(reg, lvl)
		if not lay.is_empty():
			if cell == lay.get("up", Vector2i(-99999, 0)):
				_dev_portal_cd = 1.0
				if lvl <= 1:
					var d := gen.dungeons.dungeon_of(reg)
					if d.has("entrance"):
						teleport(d["entrance"])
				else:
					var prev := gen.dungeons.level(reg, lvl - 1)
					if prev.has("down"):
						teleport(prev["down"])
				return
			if lay.has("down") and cell == lay["down"]:
				var nxt := gen.dungeons.level(reg, lvl + 1)
				if nxt.has("up"):
					_dev_portal_cd = 1.0
					teleport(nxt["up"])
				return
	elif not Upstairs.is_upstairs(cell):
		var reg := gen.pois.region_of(cell)
		var d := gen.dungeons.dungeon_of(reg)
		if not d.is_empty() and cell == d.get("entrance", Vector2i(-99999, 0)):
			var first := gen.dungeons.level(reg, 1)
			if first.has("up"):
				_dev_portal_cd = 1.0
				teleport(first["up"])


# --- Behaviour ----------------------------------------------------------------

func step(delta: float) -> void:
	if jumping:
		if _jump_cast:  # channelling: a shimmer round the hero, the cast pose
			_jump_fx -= delta
			if _jump_fx <= 0.0:
				_jump_fx = 1.9 if CombatFx.shows() else 0.5
				if CombatFx.shows():
					CombatFx.charge("blink", 2.0)  # (it gathers in his hands)
				else:
					SpellFx.spawn(_world, "flash", position, [], _jump_color)
			_animate()
		return
	if veiled:
		return
	settle_left = maxf(0.0, settle_left - delta)
	if dev_mode:
		_popups_step(delta)
		clock += delta
		if _dev_portal_cd > 0.0:
			_dev_portal_cd = maxf(0.0, _dev_portal_cd - delta)
		_world.generator.interiors.follow(_world.generator, cell, false)
		_regen(delta)
		_regen_mana(delta)
		_update_mount()
		life.tick(delta)
		_tick_zones(delta)
		_step_dev_control()
		super.step(delta)
		return
	if boss_pending():
		return  # the world holds its breath until the player comes to watch (or time runs out)
	_popups_step(delta)
	_meal_step(delta)
	_quest_timer -= delta
	if _quest_timer <= 0.0:
		_quest_timer = 5.0
		Quests.tick(self)
	if _strike_left > 0.0:
		_strike_left -= delta
		if _strike_left <= 0.0:
			_work_anim = "stance"
	_fishing_fx_step(delta)
	clock += delta
	_world.generator.interiors.follow(_world.generator, cell, String(life.phase()["name"]) == "Night")  # night locks (14.4)
	_stall_check -= delta
	if _stall_check <= 0.0:
		_stall_check = 60.0
		_stall_news(Stall.tick(self))
	_rock_check -= delta
	if _rock_check <= 0.0:
		_rock_check = 15.0
		_world.restore_rocks(clock, [cell, path_end()])  # mined-out rocks grow back
	match state:
		State.WORKING:
			var act := int(plan.get("act", -1))
			stamina_step(delta, false)
			if act == Brain.Act.FISH:
				if voyage != null:
					voyage.step(self, delta)  # (sailing: its fishing phase calls _fish_tick)
				else:
					_fish_tick(delta)
				_fishing_fx_step(0.0)  # (the line and the show follow what the tick just did)
			elif Brain.gather_kind(act) != "":
				_swing_left -= delta
				if _swing_left <= 0.0:
					_swing()
			elif act == Brain.Act.FIGHT:
				_fight_tick(delta)
		State.WALKING:
			_ranged_engage()
			stamina_step(delta, true)
			_train_exploration(delta)
			_reeval_left -= delta
			if _reeval_left <= 0.0 and not plan.is_empty() and settle_left <= 0.0:
				_reeval_left = REEVAL_SECONDS
				var alt := brain.should_switch(plan)
				if not alt.is_empty():
					_start(alt)
	_regen(delta)
	_tick_dot(delta)
	_regen_mana(delta)
	_tend_gear(delta)
	_blink(delta)
	_rest_bubble(delta)
	_tick_sleep(delta)
	_show_working(state == State.WORKING and (String(plan.get("making", "")) != "" or int(plan.get("act", -1)) == Brain.Act.CRAFT))
	_update_mount()
	if _guard_left > 0.0:
		_guard_left -= delta
	life.tick(delta)
	_tick_pending(delta)
	_tick_zones(delta)
	if _dirty and state != State.WORKING and brain != null:
		_dirty = false
		_decide()
	super.step(delta)


## Exploration trains on time actually spent walking into new land, like any other
## skill's active-use time: every EXPLORE_SKILL_SECONDS of walking that revealed tiles
## counts as one use of that many seconds.
func _train_exploration(delta: float) -> void:
	_explore_seconds += delta
	var per_use := float(Skills.data().get("exploration_seconds_per_use", 15))
	if _explore_seconds < per_use:
		return
	if _tiles_for_skill > 0:
		skills.use("exploration", _explore_seconds, _rng)
		_stats_updated()
	_explore_seconds = 0.0
	_tiles_for_skill = 0


## A step closed under the hero's feet (an interior laid out or a door locked after the path was made):
## find a new way to the same place, keeping the plan, rather than giving the plan up. At most a few
## times in a row, so a goal shut off for good still ends in the usual rethink.
func _on_path_blocked() -> void:
	if not plan.is_empty() and plan.has("dest") and int(plan.get("reroutes", 0)) < 3:
		plan["reroutes"] = int(plan.get("reroutes", 0)) + 1
		_travel()
		return
	rest(0.25)


func _on_rest_finished() -> void:
	if dev_mode:
		rest(0.1)
		return
	_decide()


## Holds new decisions for `seconds` and, given the plan a save was made with, takes it up again.
func settle(seconds: float, saved_plan: Dictionary = {}) -> void:
	settle_left = seconds
	if dev_mode or voyage != null:
		return  # (steered by hand; or still aboard a boat, restored by the save)
	if is_ghost or saved_plan.is_empty() or not saved_plan.has("act") or not saved_plan.has("dest"):
		if plan.is_empty():
			rest(seconds)
		return
	plan = saved_plan.duplicate(true)
	plan.erase("via")
	_reeval_left = REEVAL_SECONDS
	_trip_length = Vector2((plan["dest"] as Vector2i) - cell).length()
	life.on_plan(plan)
	plan_changed.emit(plan)
	if cell == plan["dest"]:
		_begin_work()
	else:
		_travel()


func _decide() -> void:
	if settle_left > 0.0 and plan.is_empty() and hp > max_hp * 0.6:
		rest(settle_left)  # (still settling in: nothing new yet)
		return
	var td := Time.get_ticks_usec()
	var next := brain.decide(plan)
	td = Prof.add("hero.decide", td)
	_start(next)
	Prof.add("hero.start", td)


func _start(p: Dictionary) -> void:
	# Off to do something new, and the bank holds uniques that would help with it? The bank first.
	var trip := Loadout.wants_trip(self, p) if not is_ghost and not in_dungeon() and _world != null else ""
	var trip_bank := service_building("bank") if trip != "" else {}
	if trip != "" and trip_bank.is_empty():
		trip = ""  # no bank open (locked for the night, 14.4) within reach
	if trip != "":
		var run := brain.town_run_plan(["fetching gear for " + {"combat": "a fight", "mining": "mining", "lumberjacking": "woodcutting", "fishing": "fishing", "craft": "crafting", "explore": "the road"}.get(trip, trip)])
		if not run.is_empty():
			var bank_only: Array[String] = ["bank"]
			run["stops"] = bank_only
			var spot := stop_spot(trip_bank)
			run["dest"] = spot
			run["node"] = spot
			run["loadout"] = trip
			run["label"] = "Fetching gear from the bank"
			last_loadout_trip = clock
			p = run
	elif Loadout.focus_of(p) != "" and loadout_focus == "":
		loadout_focus = Loadout.focus_of(p)
	if p.has("dest") and not (int(p.get("act", -1)) in [Brain.Act.FIGHT, Brain.Act.FLEE, Brain.Act.GHOST, Brain.Act.HEAL]):
		var ws := _waystone_route(p["dest"])
		if not ws.is_empty():
			p["waystone"] = ws
	_end_making()  # (called away from the anvil: the ledger goes back)
	_get_up()
	if int(p.get("act", -1)) in [Brain.Act.FIGHT, Brain.Act.FLEE, Brain.Act.CHALLENGE]:
		_hold_tool("")  # weapon out
	if _sat_at != NO_SEAT:
		_stand_from_seat()  # (called away from his drink)
	_hold_booth(p.get("sit", NO_SEAT))
	plan = p
	_drop_line()
	_casting.clear()
	life.on_plan(plan)
	_reeval_left = REEVAL_SECONDS
	var act: int = plan["act"]
	if act == Brain.Act.EXPLORE or act == Brain.Act.SEARCH_ORE or act == Brain.Act.SEARCH_TREES:
		# The travel heading drifts toward where we're going, plus a random wobble.
		var ang := Vector2(plan["dest"] - cell).angle()
		heading = lerp_angle(heading, ang, 0.5) + _rng.randf_range(-0.6, 0.6)
	if act == Brain.Act.BANK and bag.is_full() and not _bag_full_logged:
		_bag_full_logged = true
		say("bag_full", {"weight": int(bag.weight())})
	if not (act in [Brain.Act.FIGHT, Brain.Act.FLEE, Brain.Act.HEAL, Brain.Act.GHOST, Brain.Act.REST]) \
			and Vector2(plan["dest"] - cell).length() > float(Spells.teleport_def()["min_saving_tiles"]):
		_try_teleport_for(plan["dest"])  # a long way: teleport if there are teleports left today
	_trip_length = Vector2(plan["dest"] - cell).length()
	plan_changed.emit(plan)
	if cell == plan["dest"]:
		_begin_work()
	else:
		_travel()


## How long a dungeon entrance with no way to it found is left alone (each search for a way round costs seconds).
const UNREACHABLE_PORTAL_S := 600.0


func _travel() -> void:
	var dest: Vector2i = plan["dest"]
	# Destination in another space (a dungeon level, or back up to the surface)? Head for
	# the portal that leads there first: the entrance, or the right set of stairs.
	var via := _world.generator.next_portal(cell, dest)
	plan["via"] = via
	if via.is_empty() and plan.has("waystone") and not bool(plan.get("waystone_used", false)):
		var ws: Dictionary = plan["waystone"]
		if Monster._chebyshev(cell, ws["from"]) <= 2:
			# Step through: out at the far stone, and on from there.
			if not _jump_ok((ws["to"] as Vector2i) + Vector2i(0, 1)):
				rest(1.0)  # (the far stone's ground is being prepared: wait by this one, then go)
				return
			plan["waystone_used"] = true
			SpellFx.spawn(_world, "flash", position, [], Color("7aa0ff"))
			jump_to((ws["to"] as Vector2i) + Vector2i(0, 1), func() -> void:
				SpellFx.spawn(_world, "flash", position, [], Color("7aa0ff"))
				say("life", {"text": "%s stepped through the waystone." % hero_name})
				_travel(), 3, float(Spells.teleport_def().get("waystone_cast_seconds", 0.5)), Color("7aa0ff"))
			return
		dest = nearest_walkable((ws["from"] as Vector2i) + Vector2i(0, 1), 2)
	if not via.is_empty():
		dest = via["portal"]
		if cell == dest:
			_use_portal(via)
			return
	if not in_dungeon() and (via.is_empty() or not Upstairs.is_upstairs(plan["dest"])):
		# (a dungeon entrance outside the wall is reached by a gate too: seen, a hero in the city making straight for
		# it, stuck against the wall with the long way-round search running every step)
		# The horse first (14.8): tied at a hitching post before walking into town, untied on
		# the way out; the Stables only for a night or a long stay.
		var hs := _horse_stop(dest) if via.is_empty() else {}
		if not hs.is_empty():
			if Monster._chebyshev(cell, hs["cell"]) <= 1:
				_at_horse_stop(hs)
				_travel()
				return
			dest = hs["cell"]
		# The home town's wall between here and there? Make for the best gate first:
		# the hero knows where its gates are, so no feeling along the wall for a way out.
		var town := _world.generator.town
		if town != null:
			var aim := dest
			dest = town.gate_waypoint(cell, dest)
			dest = _gate_not_dead_end(town, dest, aim)
			if dest == cell:
				dest = aim
				# Outside the wall, the city between here and a spot outside it on its far side, and the
				# hops going round and round in a pocket: through the city by its gates.
				if not plan.is_empty() and not town.inside_walls(cell) and not town.inside_walls(aim) \
						and (bool(plan.get("via_city", false)) or (not bool(plan.get("coarse_route", false)) and _hops_stalled(aim, Vector2(aim - cell).length()))):
					var through := town.city_crossing_waypoint(cell, aim)
					if through != cell:
						plan["via_city"] = true
						dest = through
			if _ride_leg(town, dest):
				return  # on horseback inside the wall: by main streets only
	var to := Vector2(dest - cell)
	var walled_town := _world.generator.town
	# With the horse, out of the wall (or at a gate) and bound for somewhere outside it: no walk that
	# cuts back through the city (it would lead the horse up side streets and out by a side gate; seen
	# on level cities). With no such way, "through the city" below goes in and out by main gates.
	var keep_out := not in_dungeon() and walled_town != null and not horse.is_empty() and horse_where() == "hero" \
			and walled_town.contains(cell) and not walled_town.inside_walls(cell) and not walled_town.inside_walls(dest)
	if to.length() <= HOP_TILES:
		if _walk_travel(dest, path_search_margin, keep_out):
			_set_activity(_travel_text())
			return
	# Outside the city wall making for a gate: hops in a straight line would cut across the
	# walled city (or into a lake beside it), so follow the way round the outside of the wall
	# (SettlementTown.outside_waypoint), a stretch at a time.
	if not in_dungeon() and walled_town != null and walled_town.gates.has(dest) and not walled_town.inside_walls(cell):
		var along := walled_town.outside_waypoint(cell, dest, GATE_LEG_STEPS)
		if along != cell and walk_to(along, path_search_margin + 6):
			_set_activity(_travel_text())
			return
	# Within the city the way between two near places can wind a long way round (long
	# buildings, terraces, the wall): one wide search before falling back on hops.
	if not in_dungeon() and walled_town != null and walled_town.contains(cell) and walled_town.contains(dest) \
			and to.length() <= CITY_SEARCH_TILES and walk_to(dest, CITY_SEARCH_MARGIN):
		_set_activity(_travel_text())
		return
	# Entering a fenced/walled POI (cemetery, fort) from behind: one wider search reaches the gate.
	if not in_dungeon() and to.length() <= 48.0 and not _world.generator.pois.poi_at(dest).is_empty() \
			and walk_to(dest, 32):
		_set_activity(_travel_text())
		return
	# Underground a level is small (80x80), so search all of it: corridors wind about
	# too much for hop points to find the way.
	if in_dungeon() and walk_to(dest, 90):
		_set_activity(_travel_text())
		return
	# Long trip (or a blocked short one): try hop points at a few angles and lengths.
	# (once a way round something big has been needed, keep to the coarse route: straight hops towards the
	# goal would lead straight back into the dead end that made it necessary, and the hero went round and round)
	for length in ([] if bool(plan.get("coarse_route", false)) else [HOP_TILES, HOP_TILES * 0.5]):
		for spread in [0.0, -0.4, 0.4, -0.8, 0.8, -1.2, 1.2]:
			var hop := _hop_point(to, float(length), float(spread))
			if hop != Vector2i(-99999, -99999) and Vector2(dest - hop).length() < to.length() \
					and _walk_travel(hop, path_search_margin + 6, keep_out):
				_set_activity(_travel_text())
				return
	# No hop leads on, outside the wall with the city between here and a spot outside it: through the city.
	if not in_dungeon() and walled_town != null and not plan.is_empty() and not bool(plan.get("via_city", false)) \
			and not walled_town.inside_walls(cell) and not walled_town.inside_walls(dest) \
			and walled_town.city_crossing_waypoint(cell, dest) != cell:
		plan["via_city"] = true
		_travel()
		return
	# Something big in the way (a mountain range, a lake): plot a rough route round it, on a
	# coarser and coarser map so even a very long way round is found.
	for tier: Array in [[4, 24], [8, 40], [16, 64]]:
		var way := GridPathfinder.coarse_waypoint(_world.generator, cell, dest, HOP_TILES * (1.0 + float(tier[0]) / 8.0), int(tier[0]), int(tier[1]))
		if way != Vector2i(-99999, -99999) and way != cell and walk_to(way, path_search_margin + 8):
			plan["coarse_route"] = true
			_note_dead_end_gate(way)
			_set_activity(_travel_text())
			return
	var act := int(plan.get("act", -1))
	if act == Brain.Act.BANK:
		# The bank must be reached eventually: wander a little to get unstuck, then retry.
		_choose_unstick_step()
		return
	# Can't get there: remember that for a while and think again.
	memory.blacklist(dest, clock)
	if not (plan.get("via", {}) as Dictionary).is_empty():
		memory.blacklist(plan["via"]["portal"], clock, UNREACHABLE_PORTAL_S)  # (the dungeon itself: its entrance)
	if plan.has("scout_id"):
		# A place being scouted for that there's no way to (across water, past mountains): leave it be for now.
		scout_given_up[plan["scout_id"]] = clock + Orders.SCOUT_GIVE_UP
		scout_targets.erase(String(plan.get("scout", "")))
	memory.blacklist(plan["node"], clock)
	lost_streak += 1
	if clock - _last_lost_log > LOST_LOG_COOLDOWN:
		_last_lost_log = clock
		say("lost")
	plan = {}
	rest(0.3)
	_set_activity("Rethinking…")


## walk_to, but with `keep_out` a path that goes back inside the home city's wall is turned down.
func _walk_travel(target: Vector2i, margin: int, keep_out: bool) -> bool:
	if not keep_out:
		return walk_to(target, margin)
	var town := _world.generator.town
	var path := GridPathfinder.find_path(_world.generator, cell, target, margin)
	if path.is_empty():
		return false
	for c in path:
		if town.inside_walls(c) and not town.is_gate(c):
			return false
	follow(path)
	return true


## A gate the hero came out of, found the land beyond it a dead end (the way on, by the coarse route, leads
## back inside the wall): not to be chosen again as the way out for this plan, or the hero walks out of it,
## back in, and out of it again for ever (seen on seed 2: the west gate looks the shortest way to a far
## south-west goal, with a mountain range behind it).
func _note_dead_end_gate(way: Vector2i) -> void:
	var town := _world.generator.town
	if town == null or town.gates.is_empty() or in_dungeon() or plan.is_empty():
		return
	if town.inside_walls(cell) or not town.inside_walls(way):
		return
	var near := town.gates[0]
	for g in town.gates:
		if Vector2(g - cell).length() < Vector2(near - cell).length():
			near = g
	var bad: Array = plan.get("dead_gates", [])
	if not bad.has(near):
		bad.append(near)
	plan["dead_gates"] = bad


## `gate` (what SettlementTown.gate_waypoint chose) unless this plan found it a dead end: then the
## best of the other gates, by distance there and from there to `aim`.
func _gate_not_dead_end(town: SettlementTown, gate: Vector2i, aim: Vector2i) -> Vector2i:
	var bad: Array = plan.get("dead_gates", [])
	if bad.is_empty() or not bad.has(gate) or town.inside_walls(aim):
		return gate
	var best := gate
	var best_d := INF
	for g in town.gates:
		if bad.has(g):
			continue
		var d := Vector2(g - cell).length() + Vector2(aim - g).length()
		if d < best_d:
			best_d = d
			best = g
	return best


## Counts the hops made towards `dest` that did not bring the hero nearer than the nearest so far
## (kept in the plan); true after HOP_STALL of them, when the hero is going round in a pocket.
func _hops_stalled(dest: Vector2i, dist: float) -> bool:
	if plan.get("hop_goal", NO_GOAL) != dest:
		plan["hop_goal"] = dest
		plan["hop_best"] = dist
		plan["hop_stall"] = 0
		return false
	if dist < float(plan["hop_best"]) - 3.0:
		plan["hop_best"] = dist
		plan["hop_stall"] = 0
	else:
		plan["hop_stall"] = int(plan["hop_stall"]) + 1
	return int(plan["hop_stall"]) >= HOP_STALL


## A walkable cell `length` tiles toward the destination, turned by `spread` radians. With the
## city wall about, never on the wrong side of it: on this side or the destination's (so a hero
## just out of a gate doesn't hop straight back in towards a goal across the wall).
func _hop_point(to: Vector2, length: float, spread: float) -> Vector2i:
	var p := cell + Vector2i((to.normalized().rotated(spread) * length).round())
	var town := _world.generator.town
	var walled := town != null and not town.gates.is_empty() and not in_dungeon()
	var here_in := walled and town.inside_walls(cell)
	var there_in := walled and town.inside_walls(cell + Vector2i(to.round()))
	for r in 4:
		for d: Vector2i in [Vector2i.ZERO, Vector2i(r, 0), Vector2i(-r, 0), Vector2i(0, r), Vector2i(0, -r)]:
			if _world.is_walkable(p + d) and not memory.is_blacklisted(p + d, clock):
				if walled:
					var hop_in := town.inside_walls(p + d)
					if hop_in != here_in and hop_in != there_in:
						continue
				return p + d
	return Vector2i(-99999, -99999)


## Walks somewhere nearby at random (keeping the plan) to get around an obstacle.
func _choose_unstick_step() -> void:
	for _i in 12:
		var t := cell + Vector2i(_rng.randi_range(-12, 12), _rng.randi_range(-12, 12))
		if _world.is_walkable(t) and walk_to(t, path_search_margin):
			_set_activity("Finding a way around…")
			return
	rest(1.0)


func _on_arrived() -> void:
	if dev_mode:
		_dev_check_portal()
		rest(0.0)
		return
	if plan.is_empty():
		rest()
		return
	if bool(plan.get("piece_walk", false)):  # across the workshop to the next piece's spot (_make_step)
		plan.erase("piece_walk")
		var station := _making_at()
		var next := String(plan.get("making", ""))
		if station != "" and next != "":
			if not _start_piece(station, next, _piece_spot(station, next)):
				_on_work_finished()  # (nothing left to work: the visit ends as usual)
			return
	var via: Dictionary = plan.get("via", {})
	if not via.is_empty() and cell == via["portal"]:
		_use_portal(via)
	elif cell == plan["dest"]:
		_begin_work()
	else:
		_travel()  # next hop


## Steps through an entrance or stairs to the linked spot, then carries on.
func _use_portal(via: Dictionary) -> void:
	var was_dungeon := Dungeons.is_dungeon(cell)
	teleport(via["arrive"])
	if Upstairs.is_upstairs(cell):
		_world.ensure_upstairs(cell)  # furnish the floor on first visit
	if Dungeons.is_dungeon(cell):
		var at := Dungeons.locate(cell)
		var d := _world.generator.dungeons.dungeon_of(at["region"])
		var lvl := int(at["level"])
		if not was_dungeon:
			stats["dungeons_entered"] += 1
			_dungeon_since = clock
			var poi := _world.generator.pois.poi_in_region(at["region"])
			if memory.places.has(poi.get("id", Vector2i(-1, -1))):
				memory.places[poi["id"]]["visited"] = true
			say("dungeon_enter", {"place": d.get("name", "the dark")})
		elif lvl > int(stats["deepest_level"]):
			say("dungeon_deeper", {"place": d.get("name", "the dark"), "level": lvl})
		stats["deepest_level"] = maxi(int(stats["deepest_level"]), lvl)
	elif was_dungeon:
		say("dungeon_leave")
		var left_poi := _world.generator.pois.poi_at(cell)
		if not left_poi.is_empty():
			memory.dungeon_left[left_poi["id"]] = clock
	_stats_updated()
	if cell == plan.get("dest", Vector2i(-99999, 0)):
		_begin_work()
	else:
		_travel()


## Moves the hero to `to` like teleport(), but a far jump waits for the ground there to be ready
## (jump_gate, set by main.gd: `to`, a Callable that makes the move, the least seconds to wait). Most
## of that is done in the background beforehand (`jump_targets`); the rest is finished while the hero
## channels. `cast` >= 0 channels for at least that long with the cast pose and a shimmer (spell,
## waystone); a negative `cast` (respawn) only waits when the ground is not ready. Without a gate
## (headless sims, tests) or for near ground it moves at once. `then` runs right after the move,
## either way.
## `snap` > 0 moves to the nearest walkable cell within that radius of `to` (looked up after the
## ground is ready: asking about far ground is what stalls).
func jump_to(to: Vector2i, then: Callable = Callable(), snap: int = 0, cast := -1.0, color := Color("9ad0ff")) -> void:
	if jump_gate.is_valid() and not jumping and Vector2(to - cell).length() > JUMP_FAR_TILES and (fade_gate.is_valid() or cast >= 0.0 or not _world.jump_ready(to, false)):
		jumping = true
		_path.clear()
		_jump_cast = cast >= 0.0
		_jump_color = color
		_jump_fx = 0.0
		if _jump_cast:
			_jump_saved = {"state": state, "left": _work_left, "anim": _work_anim}
			state = State.WORKING
			_work_left = 1.0e9
			_work_anim = "cast"
		var go := func() -> void:
			jumping = false
			if _jump_cast:
				state = _jump_saved["state"]
				_work_left = _jump_saved["left"]
				_work_anim = _jump_saved["anim"]
				_jump_cast = false
			_world.defer_next_update = true  # (the ground round the arrival is drawn in after it, not before)
			teleport(nearest_walkable(to, snap) if snap > 0 else to)
			_jump_late = true
			if then.is_valid():
				then.call()
			_jump_late = false
		var move := go
		if fade_gate.is_valid():
			move = func() -> void: fade_gate.call(to, go)  # (channel first, then go black and move)
		jump_gate.call(to, move, maxf(cast, 0.0))
		return
	teleport(nearest_walkable(to, snap) if snap > 0 else to)
	if then.is_valid():
		then.call()


## Moves the hero instantly to `to` (stairs, entrances, respawning).
func teleport(to: Vector2i) -> void:
	if voyage != null:
		voyage.abort(self)
	_path.clear()
	_step_t = 0.0
	var far := Vector2(to - cell).length() > 30.0
	cell = to
	position = _world.map_to_local(cell)
	if far:
		for ch in get_children():
			if ch is Camera2D:
				(ch as Camera2D).reset_smoothing()  # a jump (stairs, a dungeon, a spell): no long glide over the dark
	_world.on_hero_moved(cell, reveal_radius())
	cell_changed.emit(cell)


func in_dungeon() -> bool:
	return Dungeons.is_dungeon(cell)


## "idle" with no line in the water, else FishCast's phase: waiting, nibble, fighting, caught or escaped.
var fish_phase: String:
	get: return "idle" if _fish_cast == null else _fish_cast.phase_name()

## Seconds left in the current phase of the cast (0 when idle or over).
var fish_timer: float:
	get: return 0.0 if _fish_cast == null else _fish_cast.phase_left

## The rolled lengths of this cast: seconds from the cast to the nibble, and of the fight (0 until it starts).
var fish_wait_total: float:
	get: return 0.0 if _fish_cast == null else _fish_cast.wait_seconds
var fish_fight_total: float:
	get: return 0.0 if _fish_cast == null else _fish_cast.fight_seconds


## Seconds spent in the current dungeon visit.
func dungeon_time() -> float:
	return clock - _dungeon_since if in_dungeon() else 0.0


func _begin_work() -> void:
	lost_streak = 0
	var act := int(plan.get("act", -1))
	if Brain.gather_kind(act) != "":
		var gk := Brain.gather_kind(act)
		if not has_tool(gk):
			work_message.emit({"mining": "You need a pickaxe to mine.", "lumberjacking": "You need a battle axe to chop wood.", "fishing": "You need a fishing rod to fish."}[gk])
			_finish_plan()
			return
		if not _world.resources.available(plan["node"], clock) or bag.is_full():
			memory.deplete(plan["node"], clock, _world.resources.regrow_in(plan["node"], clock))
			_finish_plan()
			return
		if gk == "fishing" and plan.has("trip") and cell == (plan["trip"]["embark"] as Vector2i):
			voyage = Sailing.new(plan["trip"])  # at the dock: board the boat and sail out (Sailing)
			voyage.begin(self)
			return
		if gk == "fishing" and not Fishing.can_fish(Fishing.water_kind(_world.generator, plan["node"]), on_boat):
			work_message.emit("This water is too deep to fish from the shore.")
			memory.blacklist(plan["node"], clock, 3600.0)
			_finish_plan()
			return
		_hold_tool({"mining": "pickaxe", "lumberjacking": "battle_axe", "fishing": "fishing_rod"}.get(gk, ""))  # the right tool in hand
		plan["units_at_start"] = _world.resources.units_left(plan["node"], clock)
		_session.clear()
		_session_swings = 0
		_swing_left = _swing_time(act)
		work(float(Gathering.data().get("session_cap_seconds", 45)) * Gathering.swing_mult(gk), "stance" if gk == "fishing" or gk == "foraging" else "swing", plan["node"])
		if gk == "fishing":
			_drop_line()
			_make_line(_world.map_to_local(_open_water(plan["node"])) - _world.map_to_local(cell))
			_cast_pause = 0.0
			_start_cast()
			_fishing_fx_step(0.0)
		_set_activity(_work_text())
		work_message.emit({"mining": "You start digging at the rock.", "lumberjacking": "You start chopping the tree.", "fishing": "You cast your line into the water.", "foraging": "You start picking wild plants."}[gk])
	elif act == Brain.Act.TRADE:
		var stops: Array = plan.get("stops", [])
		var here: String = stops[0] if not stops.is_empty() else ""
		var sat := _sit_at_station(here)
		_hold_hammer(here)
		var king := Stall.king_near(self, cell) if here == "castle" else null
		if king != null:
			_audience_with_king(king)  # (a talk with the king; the rent is paid when it ends)
			work(float(Stall.data().get("audience_seconds", 9.0)), "stance", king.cell)
		else:
			work(3.0, "sit" if sat and _has_sit_pose() else "stance", _station_face(here, plan["node"]))  # (what is smelted or made then takes its own time, a piece at a time)
		_set_activity("At the %s…" % _building_label(here))
	elif act == Brain.Act.CHALLENGE:
		var boss: Monster = plan.get("target")
		if boss != null and is_instance_valid(boss) and boss.is_alive():
			start_boss_event(boss)
		else:
			_finish_plan()
	elif act == Brain.Act.FIGHT:
		var target: Monster = plan.get("target")
		if target == null or not is_instance_valid(target) or not target.is_alive():
			_finish_plan()
		elif Monster._chebyshev(cell, target.cell) >= 1 and Monster._chebyshev(cell, target.cell) <= ranged_reach() \
				and (ranged_reach() > 1 or _world.generator.relief_allows(cell, target.cell)):  # (never from the same tile; not up a cliff)
			_attack_left = _weapon_seconds() * 0.4  # in reach (arm's length, or bow or spell range): start
			work(1.0e9, "swing", target.cell)
			_set_activity("Fighting a %s…" % target.display_name)
		else:
			_chase(target)
	elif act == Brain.Act.SOCIAL and not bool(plan.get("tavern", false)) and not _start_chat():
		pass  # they have wandered off: following (or giving up)
	elif float(plan.get("work", 0.0)) > 0.0:
		if act == Brain.Act.SOCIAL and bool(plan.get("tavern", false)):
			_start_tavern()
		var face: Vector2i = _station_face(String(plan.get("station", "")), plan["node"]) if act == Brain.Act.CRAFT else plan["node"]
		if plan.has("sit") and _sat_at == plan["sit"]:
			face = cell + (plan["sit_face"] as Vector2i) - _sat_at  # (as seen from the bench he slid onto)
		var anim := String(plan.get("anim", "stance"))
		if act == Brain.Act.CRAFT:
			_hold_hammer(String(plan.get("station", "")))
		elif act == Brain.Act.TRAIN:
			_hold_tool("")  # (practice with the weapon he owns and wears: train_skill picked its skill)
		elif act == Brain.Act.FARM:
			_hold_tool("dagger" if anim == "swing" else "none")  # (the sickle, drawn with the dagger layer, to cut; bare hands to plant and pick)
		if act == Brain.Act.CRAFT and _sit_at_station(String(plan.get("station", ""))):
			anim = "sit" if _has_sit_pose() else "stance"
		work(float(plan["work"]), anim, face)
		if act == Brain.Act.HEAL:
			_begin_heal_cast()
		if act == Brain.Act.HOME:
			_go_to_bed()
		_set_activity(_work_text())
	else:
		if act == Brain.Act.SEARCH_ORE:
			# Reached the mountain foot without finding ore to mine: not this foot again for a while
			# (else the brain sends the hero straight back to it, looking for ore for ever).
			memory.blacklist(plan["dest"], clock, 600.0)
		_finish_plan()


func _swing_time(act: int) -> float:
	var skill := Brain.gather_kind(act)
	if skill == Foraging.KIND:
		return Foraging.swing_seconds(skills.value(Foraging.SKILL)) / (1.0 + story.bonus("gather_speed"))
	return Gathering.swing_seconds(skills.value(skill), story.bonus("gather_speed"), skill)


## One swing at a rock or tree: take a unit, roll for a rare find, maybe gain skill.
func _swing() -> void:
	var act := int(plan["act"])
	var kind := Brain.gather_kind(act)
	var node: Vector2i = plan["node"]
	_swing_left = _swing_time(act)
	if not _world.resources.available(node, clock):
		_work_left = 0.0
		return
	if kind == Foraging.KIND:
		_forage_swing(node)
		return
	var gen := _world.generator
	var danger := gen.biome_danger(gen.biome_at(node))
	_session_swings += 1
	if kind == "mining" and Housing.wants_to_build(self):
		skills.use("masonry", _swing_time(act) * 0.5, _rng)  # dressing stone for a house
	_wear_tool(kind)
	# Most swings by an unskilled miner find nothing; they still learn from trying.
	if _rng.randf() >= Gathering.find_chance(kind, skills.value(kind)):
		skills.use(kind, _swing_time(act), _rng)
		_stats_updated()
		_line_bite(false)
		work_message.emit({"lumberjacking": "You fail to chop any useful wood.", "mining": "You dig for a while but find no usable ore.", "fishing": "Nothing bites."}[kind])
		if not has_tool(kind):
			_work_left = 0.0  # the tool just broke
		return
	# A find yields a few units (fewer, bigger swings); each is rolled for rare finds.
	var want := Gathering.units_per_find(kind, _rng)
	var vein: Dictionary = {}
	if kind == "mining":  # one roll a swing, rarest first: every piece of it is that ore, and scarce ore is a small pile
		vein = Gathering.roll(kind, skills.value(kind), danger, rare_multiplier(), _rng)
		want = Gathering.units_of(kind, String(vein["id"]), want, _rng)
	var got := _world.resources.take(node, clock, want)
	if kind == "mining" and got > 0 and not Gathering.is_scarce(kind, String(vein["id"])) and _rng.randf() < mod("bonusore") / 100.0:
		got += 1  # the Pickaxe of Deep Veins turns up a little more
	var found := {}
	for i in got:
		if bag.is_full():
			break
		var result: Dictionary = vein if not vein.is_empty() else Gathering.roll(kind, skills.value(kind), danger, rare_multiplier(), _rng)
		bag.add(result["id"])
		found[result["id"]] = int(found.get(result["id"], 0)) + 1
		if not away.is_empty():
			away["gathered"][result["id"]] = int(away["gathered"].get(result["id"], 0)) + 1
			if result["rare"]:
				(away["rares"] as Array).append(Inventory.item_name(result["id"]))
		_session[result["id"]] = int(_session.get(result["id"], 0)) + 1
		stats["resources_gathered"] += 1
		stats[{"mining": "ore_mined", "lumberjacking": "logs_chopped", "fishing": "fish_caught"}[kind]] = int(stats.get({"mining": "ore_mined", "lumberjacking": "logs_chopped", "fishing": "fish_caught"}[kind], 0)) + 1
		if result["rare"]:
			stats["rare_finds"] += 1
			life.on_rare_find()
			say("rare_find", {"item_id": String(result["id"]), "item": Inventory.item_name(result["id"])})
			FoundFlourish.spawn(self, Vector2.ZERO, String(result["id"]), ItemColors.of(String(result["id"])), "Rare find!")
	_line_bite(not found.is_empty())
	var parts: Array[String] = []
	for id: String in found:
		parts.append("%d %s" % [int(found[id]), Inventory.item_name(id)])
	if not parts.is_empty() and not ItemPopup.enabled:
		work_message.emit("%s %s." % [{"lumberjacking": "Chopped", "mining": "Mined", "fishing": "Caught"}[kind], " and ".join(parts)])  # (the item lines say it otherwise)
	skills.use(kind, _swing_time(act), _rng)
	_stats_updated()
	if bag.is_full() or not _world.resources.available(node, clock) or not has_tool(kind):
		_work_left = 0.0  # stop this session; the brain decides what's next


## One picking at a berry bush, mushroom patch or herb clump (Foraging): a picking of the spot goes, 1-3 plants
## come, Herbalism rises. A plant the hero lacks the Herbalism for is left alone.
func _forage_swing(node: Vector2i) -> void:
	var id := Foraging.plant_at(_world.generator, node)
	var skill := skills.value(Foraging.SKILL)
	if id == "" or float(Foraging.plant_def(id)["unlock"]) > skill:
		_work_left = 0.0
		return
	_session_swings += 1
	_world.resources.take(node, clock, 1)
	var got := 0
	for i in Foraging.yield_units(_rng):
		if bag.is_full():
			break
		bag.add(id)
		got += 1
		if not away.is_empty():
			away["gathered"][id] = int(away["gathered"].get(id, 0)) + 1
		_session[id] = int(_session.get(id, 0)) + 1
		stats["resources_gathered"] += 1
		stats["plants_foraged"] = int(stats.get("plants_foraged", 0)) + 1
	if got > 0 and Foraging.is_rare(id):
		stats["rare_finds"] += 1
		life.on_rare_find()
		if not away.is_empty():
			(away["rares"] as Array).append(Inventory.item_name(id))
		say("rare_find", {"item_id": id, "item": Inventory.item_name(id)})
		FoundFlourish.spawn(self, Vector2.ZERO, id, ItemColors.of(id), "Rare find!")
	for fid in Foraging.fibre_finds(id, skill, _rng):  # (Blood Moss fibre: a very rare extra roll, plan v8)
		bag.add(fid)
		stats["rare_finds"] += 1
		if not away.is_empty():
			(away["rares"] as Array).append(Inventory.item_name(fid))
		say("rare_find", {"item_id": fid, "item": Inventory.item_name(fid)})
		FoundFlourish.spawn(self, Vector2.ZERO, fid, ItemColors.of(fid), "Rare find!")
	if got > 0 and not ItemPopup.enabled:
		work_message.emit("Picked %d %s." % [got, Inventory.item_name(id)])
	skills.use(Foraging.SKILL, _swing_time(Brain.Act.FORAGE), _rng)
	_stats_updated()
	if bag.is_full() or not _world.resources.available(node, clock):
		_work_left = 0.0  # this spot is picked clean (or the bag is full): the brain decides what's next


# --- Fishing, one cast at a time ---------------------------------------------------------------------
# A cast is a FishCast (waiting -> nibble -> fighting -> caught | escaped, see data/fishing.json); one cast takes one
# unit of the shoal and gives one result. fish_phase, fish_timer and fish_result are for the presentation.

## Casts the line (a unit of the shoal goes); false when the session is over (an empty shoal, a full bag, no rod).
func _start_cast() -> bool:
	var node: Vector2i = plan["node"]
	if not _world.resources.available(node, clock) or bag.is_full() or not has_tool("fishing"):
		_work_left = 0.0
		return false
	_world.resources.take(node, clock, 1)
	fish_water_kind = Fishing.water_kind(_world.generator, node)
	if fish_water_kind == "":
		fish_water_kind = "lake"
	_fish_cast = FishCast.new(fish_water_kind, skills.value("fishing"), _rng)
	fish_result = ""
	fish_caught_id = ""
	_session_swings += 1
	_wear_tool("fishing")
	if visual != null and is_instance_valid(visual) and away.is_empty():  # he throws the line out anew, after every catch too (owner 2027-01-01)
		_work_anim = "fish"
		_strike_left = CAST_SECONDS
	return true


func _fish_tick(delta: float) -> void:
	if _fish_cast == null:
		return
	if _fish_cast.is_done():
		_cast_pause -= delta
		if _cast_pause <= 0.0 and _start_cast():
			_cast_pause = 0.0
		return
	for ev in _fish_cast.step(delta):
		match ev:
			"nibble":
				_line_bite(false)
				fish_nibble.emit()
			"hooked":
				fish_hooked.emit()
			"caught":
				_land_catch(_fish_cast.item_id)
				_end_cast("caught")
			"escaped":
				work_message.emit("The fish got away.")
				_end_cast("escaped")


func _throws() -> bool:  # the rod still swings back: the line hangs from it
	return _work_anim == "fish" and _strike_left > CAST_SECONDS - CAST_LETS_GO


func _end_cast(result: String) -> void:
	fish_result = result
	_cast_pause = float((Fishing.data().get("timing", {}) as Dictionary).get("recast_pause", 1.0))
	skills.use("fishing", maxf(1.0, _fish_cast.elapsed), _rng)  # (a cast is practice, caught or not)
	_stats_updated()
	if result == "escaped":
		_show_escape()
		fish_escaped.emit()
	if bag.is_full() or not has_tool("fishing"):
		_work_left = 0.0  # stop this session; the brain decides what's next


## A landed catch (a fish or a treasure): into the bag, the stats, the catch log and the trophies.
func _land_catch(id: String) -> void:
	fish_caught_id = id
	record_catch(id)
	if not away.is_empty():
		away["gathered"][id] = int(away["gathered"].get(id, 0)) + 1
		if Fishing.is_super_rare(id):
			(away["rares"] as Array).append(Inventory.item_name(id))
	_session[id] = int(_session.get(id, 0)) + 1
	_line_bite(true)
	_show_catch(id)
	if not ItemPopup.enabled:
		work_message.emit("Caught %s." % Inventory.item_name(id))
	fish_caught.emit(id)
	if Fishing.is_super_rare(id):
		stats["rare_finds"] += 1
		life.on_rare_find()
		say("rare_find", {"item_id": id, "item": Inventory.item_name(id)})
		FoundFlourish.spawn(self, Vector2.ZERO, id, ItemColors.of(id), "Rare find!")


## Books one landed item (also used by the offline catch-up): the bag, the stats, the catch log and any
## trophy it completes. Treasure counts as a find but not as a fish.
func record_catch(id: String) -> void:
	bag.add(id)
	stats["resources_gathered"] += 1
	if Fishing.is_fish(id):
		stats["fish_caught"] = int(stats.get("fish_caught", 0)) + 1
		fish_log[id] = int(fish_log.get(id, 0)) + 1
		_award_trophies()


func _award_trophies() -> void:
	for t in Fishing.earned_trophies(fish_log):
		if not trophies.has(t):
			trophies.append(t)
			say("fish_trophy", {"trophy": Fishing.trophy_name(t)})
			work_message.emit("Trophy earned: %s!" % Fishing.trophy_name(t))
			if visual != null:
				Speech.say(self, "Trophy: %s!" % Fishing.trophy_name(t), Color("ffd34a"), 3.0)
			fish_trophy.emit(t)


## The catch log for the catch book: {"kinds": {kind: [{id, name, caught, count, super_rare}]}, "trophies": [ids],
## "normal_caught", "normal_total", "super_caught", "super_total"}.
func fish_milestones() -> Dictionary:
	var out := {"kinds": Fishing.milestones(fish_log), "trophies": trophies.duplicate(),
		"normal_caught": 0, "normal_total": 0, "super_caught": 0, "super_total": 0}
	for f: Dictionary in Fishing.all_fish():
		var key := "super" if f["rarity"] == "super_rare" else "normal"
		out[key + "_total"] = int(out[key + "_total"]) + 1
		if int(fish_log.get(f["id"], 0)) > 0:
			out[key + "_caught"] = int(out[key + "_caught"]) + 1
	return out


# --- Smelting and crafting, one piece at a time ---------------------------------------------------

## The workshop the plan is at work in ("" = none): a stop of a town run, or a crafting session.
func _making_at() -> String:
	match int(plan.get("act", -1)):
		Brain.Act.TRADE:
			var stops: Array = plan.get("stops", [])
			var here := String(stops[0]) if not stops.is_empty() else ""
			return here if here in Crafting.STATIONS else ""
		Brain.Act.CRAFT:
			return "smelter" if bool(plan.get("smelter", false)) else String(plan.get("station", "blacksmith"))
	return ""


## "smelt", "craft" or "": what comes next at `station`.
func _next_piece(station: String) -> String:
	# Smelting needs a smelter to stand at (owner 2026-12-08: never at the forge): a Blacksmith without one,
	# or whose smelter can't be reached this visit (no_smelt), smelts nothing.
	if (station == "blacksmith" or station == "smelter") and Crafting.ore_to_smelt(self) > 0 			and not bool(plan.get("no_smelt", false)) and (station == "smelter" or not _piece_spot(station, "smelt").is_empty()):
		return "smelt"
	if station == "smelter":
		return ""
	var session := int(plan.get("act", -1)) == Brain.Act.CRAFT
	if not session and not Crafting.wants_to_craft(self):
		return ""
	var most := int(Crafting.data().get("max_crafts_per_session" if session else "max_crafts_per_visit", 6))
	if int(plan.get("crafted", 0)) >= most or Crafting.choose(self, station).is_empty():
		return ""
	if _piece_spot(station, "craft").is_empty():
		return ""  # (no table to stand at: nothing is made, owner 2026-12-10)
	return "craft"


## Called as each stretch of work at a workshop ends: finishes the piece under way and starts the
## next. True while there is still work going on (the visit or session isn't over).
func _make_step() -> bool:
	var station := _making_at()
	if station == "":
		return false
	if not bool(plan.get("stepped", false)):  # arrived: set up
		plan["stepped"] = true
		plan["crafted"] = 0
		unload_mule()
		plan["ledger_outer"] = ledger  # (time away keeps one ledger for the whole absence)
		ledger = {}
		if int(plan.get("act", -1)) == Brain.Act.CRAFT and station != "smelter":
			Crafting.gather_materials(self, station)
	var doing := String(plan.get("making", ""))
	if doing == "smelt":
		# One line per melt, on how it went (owner 2026-12-08), instead of "Smelted Iron Ore" + "+Iron Ingot".
		quiet_bag += 1
		var melt := Crafting.smelt_one(self)
		quiet_bag -= 1
		if not melt.is_empty():
			item_message.emit(Crafting.smelt_line(melt), ItemColors.of(String(melt["ingot"])) if bool(melt["ok"]) else Color(0.75, 0.72, 0.68))
	elif doing == "craft":
		bag_context = "craft"
		Crafting.craft_one(self, station)
		plan["crafted"] = int(plan.get("crafted", 0)) + 1
		_flush_item_lines()
		bag_context = ""
	var next := _next_piece(station)
	plan["making"] = next
	if next == "":
		return false
	# Ore is smelted at the smelter only, never at the forge (owner 2026-12-08): walk over first when the
	# next piece is worked somewhere else in the building, and start it on arrival (_on_arrived).
	var spot := _piece_spot(station, next)
	if not spot.is_empty() and spot["cell"] != cell:
		_stand_from_seat()
		plan["piece_walk"] = true
		if walk_to(spot["cell"], 6):
			_set_activity("Over to the smelter…" if next == "smelt" else ("Over to the anvil…" if station == "blacksmith" else "Over to the table…"))
			return true
		plan.erase("piece_walk")
		if next == "craft":
			return false  # (can't reach the table: nothing is made anywhere else)
		if next == "smelt":  # (the smelter can't be reached: no smelting this visit, never at the forge)
			plan["no_smelt"] = true
			return _make_step_next(station)
	return _start_piece(station, next, spot)


## Picks the next piece again after the planned one was given up (see _make_step).
func _make_step_next(station: String) -> bool:
	plan["making"] = ""
	return _make_step()


## Where the hero works the next piece at `station`: the smelter for smelting at a Blacksmith, else the
## station's usual spot ({} when there is none).
func _piece_spot(station: String, next: String) -> Dictionary:
	if not Crafting.STATION_SKILL.has(station):
		return {}
	var b := service_building(station)
	if b.is_empty():
		return {}
	return piece_spot(b, "smelter") if next == "smelt" else station_stand(b)


## Starts working the next piece where the hero stands. False when there is nothing left to work.
func _start_piece(station: String, next: String, spot: Dictionary) -> bool:
	if next == "smelt" and station == "blacksmith" and (spot.is_empty() or spot["cell"] != cell):
		plan["no_smelt"] = true  # (never smelt anywhere but at the smelter)
		return _make_step_next(station)
	if next == "smelt" and not spot.is_empty():
		_hold_tool("none")
		if spot["cell"] == cell and _work_nudge == Vector2.ZERO and spot.has("shift"):
			_nudge_by(spot["shift"], spot.get("ground", spot["shift"]))
		work(float(Crafting.data().get("smelt_seconds", 3.0)), "stance", spot["face"])
		_set_activity("Smelting ore…")
		return true
	var seconds := float(Crafting.data().get("smelt_seconds", 3.0))
	var piece := {}
	if next == "craft":
		piece = Crafting.choose(self, station)
		seconds = Crafting.piece_seconds(piece["recipe"]) if not piece.is_empty() else float(Crafting.data().get("craft_seconds", 3.0))
	var seated := _sit_at_station(station)
	_hold_hammer(station)
	work(seconds, ("sit" if _has_sit_pose() else "stance") if seated else ("stance" if station == "smelter" else "swing"), _station_face(station, plan.get("node", cell)))
	_set_activity("Smelting ore…" if next == "smelt" else Crafting.piece_text(piece))  # what is being made, and from what
	return true


## Puts the ledger back after (or in the middle of) a stretch of piecework.
func _end_making() -> void:
	if not plan.has("ledger_outer"):
		return
	var outer: Dictionary = plan["ledger_outer"]
	Ledger.merge(outer, ledger)
	ledger = outer
	plan.erase("ledger_outer")
	plan.erase("making")


# --- Bed -------------------------------------------------------------------------------------------

## Callable(go: Callable): fades to black, calls `go`, fades back (main.gd); unset in sims.
var sleep_gate: Callable
var _abed := false
var _asleep := false  # a night's sleep under way
var _doze := 0.0
## Lying on the bed: the standing figure laid on its back along the bed. BED_MIDDLE is the middle of the mattress
## from the bed cell's centre, BED_HEAD the screen direction towards the pillow, BODY_HALF half the figure's height.
const BED_MIDDLE := Vector2(0, -16)
const BED_HEAD := Vector2(0.894, -0.447)
const BODY_HALF := 34.0
var _stood_at := Vector2.ZERO  # the sprite's own place, to put back on getting up


## The cell of the hero's bed on this floor (the cell they stand on when the bed is upstairs), or NO_STOP
## when there is no bed.
func bed_cell() -> Vector2i:
	if house == null or house.furniture_count("bed") <= 0:
		return NO_STOP
	for p in house.props:
		if p is PropArt and is_instance_valid(p) and (p as PropArt).kind == "bed":
			return (p as PropArt).cell
	return cell  # (a tall house: the bedroom upstairs is where they rest)


## At home: lie down on the bed. At night it is a real sleep, to morning.
func _go_to_bed() -> void:
	var bed := bed_cell()
	if bed == NO_STOP or Monster._chebyshev(bed, cell) > 6:
		return
	_abed = true
	_stood_at = _sprite.position
	_sprite.position = _world.map_to_local(bed) - _world.map_to_local(cell) + BED_MIDDLE - BED_HEAD * BODY_HALF
	_sprite.rotation = BED_HEAD.angle() + PI * 0.5
	_hold_tool("none")  # (nothing in the hands in bed)
	_lie()
	_asleep = away.is_empty() and String(life.phase()["name"]) == "Night"
	if _asleep:
		_doze = 2.5
		_work_left = maxf(_work_left, 60.0)  # (until the morning comes)


func _lie() -> void:
	var anim := "stance_s"
	if _sprite.sprite_frames != null and _sprite.sprite_frames.has_animation(anim):
		_sprite.animation = anim
		_sprite.stop()
		_sprite.frame = 0


func _animate() -> void:
	if _abed:
		_lie()
		return
	super._animate()
	if _hero3d != null:
		if _hero3d.reel_active:
			return
		var kind := "stance"
		if state == State.WALKING:
			kind = _walk_anim()
		elif state == State.WORKING:
			kind = _work_anim
		if _hero3d.is_riding():
			_hero3d.play_horse("run" if state == State.WALKING else "stand")
			kind = "stance"
		_hero3d.set_facing(_facing)
		_hero3d.play_anim(kind, ground_speed() if state == State.WALKING else 0.0)
		if _sprite != null:
			_hero3d.position = _sprite.position
			_hero3d.rotation = _sprite.rotation


## Shows the hero in live 3D (nothing without a screen).
func enable_hero3d(res_px: int = -1) -> void:
	if DisplayServer.get_name() == "headless":
		return
	if _hero3d == null:
		_hero3d = Hero3DSprite.new()
		_hero3d.name = "Hero3DSprite"
		if visual != null:
			visual.add_child(_hero3d)
	if res_px >= 64:
		_hero3d.set_resolution(res_px)
	if _sprite != null:
		_sprite.visible = false
	_sync_hero3d_look()
	_hero3d.set_facing(_facing)
	_hero3d.play_anim("stance")


func _sync_hero3d_look() -> void:
	if _hero3d == null:
		return
	_hero3d.apply_look(female, equipment, hair_style, skin_color, hair_color, _held_tool)


func _get_up() -> void:
	if not _abed:
		return
	_abed = false
	_asleep = false
	_sprite.rotation = 0.0
	_sprite.position = _stood_at
	_hold_tool("")
	HeroSprites.fit(_sprite)
	super._animate()


func _tick_sleep(delta: float) -> void:
	if not _asleep or _doze <= 0.0:
		return
	_doze -= delta
	if _doze > 0.0:
		return
	if sleep_gate.is_valid():
		sleep_gate.call(wake_in_the_morning)
	else:
		wake_in_the_morning()


## The night passes: the time of day moves on to just after dawn and the hero gets up rested.
## (Only the time of day: nothing else in the world is hurried along.)
func wake_in_the_morning() -> void:
	var day := float(Life.data()["day_seconds"])
	var f := fposmod(clock + life.day_offset, day) / day
	life.day_offset += (1.0 - f + 0.02) * day
	fatigue = 0.0
	_asleep = false
	if state == State.WORKING:
		_work_left = 0.01


func _on_work_finished() -> void:
	if voyage != null and voyage.work_finished(self):
		return  # (the fishing is over: sailing home)
	_get_up()
	if _make_step():
		return
	match int(plan.get("act", -1)):
		Brain.Act.MINE, Brain.Act.CHOP, Brain.Act.FISH, Brain.Act.FORAGE:
			var node: Vector2i = plan["node"]
			if not _world.resources.available(node, clock):
				memory.deplete(node, clock, _world.resources.regrow_in(node, clock))
			else:
				memory.deplete(node, clock, 0.0)  # counts as worked, still usable
			_log_session(int(plan["act"]))
		Brain.Act.TOWN:
			fatigue = 0.0  # a meal and a sit-down in town
			memory.last_town_visit = clock
			stats["town_visits"] += 1
			say("town_visit")
			life.on_town_visit()
			Quests.overhear(self)
			_hear_rumour()
			_stats_updated()
		Brain.Act.CRAFT:
			if bool(plan.get("smelter", false)):
				_smelt_at_mine()
			else:
				_craft_session(String(plan.get("station", "blacksmith")))
		Brain.Act.QUEST_WORK:
			Quests.finish_action(self, String(plan.get("quest", "")))
		Brain.Act.TRADE:
			_finish_stop()
			return  # moves on to the next shop, or ends the run
		Brain.Act.BUILD:
			_build_house()
		Brain.Act.SOCIAL:
			if bool(plan.get("tavern", false)):
				_finish_tavern()
			else:
				_finish_chat()
		Brain.Act.TRAIN:
			_finish_training()
		Brain.Act.HOME:
			_at_home()
		Brain.Act.FARM:
			_farm_work()
		Brain.Act.CHEST:
			_open_chest(plan.get("chest", {}))
		Brain.Act.VISIT:
			_finish_visit()
		Brain.Act.HEAL:
			if bool(plan.get("cast_started", false)):  # words spoken and mana spent at the start (_begin_heal_cast): it lands, or fizzles
				_cast(String(plan["spell"]), null)
			else:
				_apply_bandage()
		Brain.Act.GHOST:
			_resurrect()
		Brain.Act.BANK:
			var bandages := bag.remove("bandage", 9999)  # keep these on hand
			var value := bag.value()
			var moved := bag.move_all_to(bank)
			bag.add("bandage", bandages)
			moved -= Housing.keep_deeds_in_bag(self)
			bank_gold += gold
			gold = 0
			_bag_full_logged = false
			stats["town_visits"] += 1  # a bank trip is a trip to town too
			memory.last_town_visit = clock
			if moved > 0:
				stats["deposits"] += 1
				say("deposit", {"count": moved, "value": value})
			_stats_updated()
	_finish_plan()


## A farm job done (Farming): the plant set, or the harvest in the bag.
func _farm_work() -> void:
	var at: Vector2i = plan.get("farm_at", cell)
	var id := String(plan.get("plant", ""))
	var name_ := String(Farming.plant_def(id).get("name", id))
	if String(plan.get("task", "")) == "harvest":
		var got := Farming.harvest(self, at)
		if not got.is_empty() and int(got["count"]) > 0:
			note("made", Inventory.item_name(String(got["item"])), int(got["count"]), 0, "harvested")
			if not ItemPopup.enabled:
				work_message.emit("Harvested %d %s." % [int(got["count"]), Inventory.item_name(String(got["item"]))])
			if int(got.get("seeds", 0)) > 0:
				var sid := String(Farming.plant_def(id).get("seed", ""))
				work_message.emit("Found %d %s." % [int(got["seeds"]), Inventory.item_name(sid)])
	elif Farming.plant(self, at, id):
		work_message.emit("Planted %s." % name_.to_lower())
	_world.farm_changed()
	_stats_updated()


func fatigue_was_high() -> bool:
	return float(plan.get("score", 0.0)) >= 0.3 or fatigue > 0.5


func _log_session(act: int) -> void:
	# One line per ordinary resource gathered this session (rare finds were logged as they happened).
	var event: String = {"mining": "mined", "lumberjacking": "chopped", "fishing": "fished", "foraging": "foraged"}[Brain.gather_kind(act)]
	if _session.is_empty() and _session_swings > 0:
		say(event + "_nothing", {"swings": _session_swings})
	_session_swings = 0
	for id: String in _session:
		var def := Inventory.item_def(id)
		var is_rare := false
		for k in ["mining", "lumberjacking", "fishing", "foraging"]:
			for t: Dictionary in (Gathering.data()[k] as Dictionary).get("rare", []):
				if t["id"] == id and not bool(t.get("common", false)) and float(t["chance"]) <= Gathering.RARE_FIND_MAX:
					is_rare = true  # (only true rare finds: logged as they happened. Everyday ores are summed up here)
		if not is_rare:
			say(event, {"count": _session[id], "item": def["name"]})
	_session.clear()


func _finish_plan() -> void:
	_get_up()
	_stand_from_seat()
	if _held_tool == "mace" or _held_tool == "none" or (_held_tool == "dagger" and int(plan.get("act", -1)) == Brain.Act.FARM):
		_hold_tool("")  # (the smith's hammer is put down; the weapon back in hand after bench work)
	_end_making()
	plan = {}
	_show_working(false)
	_drop_line()
	if _held_tool == "fishing_rod":
		_hold_tool("")  # the rod is packed away; a pick or axe stays in hand until something else is wanted
	rest(_rng.randf_range(rest_time_min, rest_time_max))


## Shows a gathering tool in the hero's hand ("" = back to the equipped weapon).
func _hold_tool(layer: String) -> void:
	if layer == _held_tool:
		return
	_held_tool = layer
	_refresh_look()


# --- World events ---------------------------------------------------------------

func _on_cells_revealed(cells: Array[Vector2i]) -> void:
	memory.learn(_world, cells)
	if clock <= 0.0:
		return  # the home town, known from the start, doesn't count as exploring
	stats["tiles_explored"] += cells.size()
	_tiles_for_skill += cells.size()
	if int(stats["tiles_explored"]) >= _next_explore_log:
		say("explored", {"tiles": _thousands(_next_explore_log)})
		_next_explore_log += EXPLORE_LOG_EVERY
	_stats_updated()


func _on_cell_changed(c: Vector2i) -> void:
	_spot_waystones()
	if _trail.is_empty() or Vector2(c - _trail[-1]).length() < 3.0:
		_trail.append(c)
	else:
		_trail = [c]  # a jump (stairs, a teleport): the old trail leads nowhere from here
	if _trail.size() > 80:
		_trail.pop_front()
	_note_biome(c)
	Quests.on_cell(self, c)
	stats["tiles_walked"] = int(stats.get("tiles_walked", 0)) + 1  # 1 tile = 1 meter, for the time-away summary


func _note_biome(c: Vector2i) -> void:
	var gen := _world.generator
	if gen.town.contains(c) or Dungeons.is_dungeon(c) or Upstairs.is_upstairs(c):  # (no biome indoors)
		return
	var b := gen.biome_at(c)
	if b == _last_biome:
		return
	_last_biome = b
	if not _biomes_seen.has(b):
		_biomes_seen[b] = true
		stats["biomes_visited"] = _biomes_seen.size()
		var biome_name: String = WorldGenerator.BIOME_NAMES[b]
		if WorldGenerator.RARE_BIOMES.has(b):
			stats["rare_biomes_visited"] = int(stats["rare_biomes_visited"]) + 1
			say("rare_biome", {"biome": biome_name})
		elif b != WorldGenerator.Biome.MEADOW:
			say("new_biome", {"biome": biome_name})
		_stats_updated()


func _on_skill_milestone(id: String, value: int) -> void:
	life.on_skill_milestone(id)
	say("skill_up", {"skill": Skills.display_name(id), "value": "%d%%" % value})


func _on_act_completed(act: Dictionary) -> void:
	say("act_complete", {"act": act["name"], "reward": (act.get("reward", {}) as Dictionary).get("text", "")})
	_apply_bonuses()
	if not story.current().is_empty():
		say("act_start", {"act": story.current_name()})


func _stats_updated() -> void:
	stats["skill_total"] = skills.total()
	story.check(stats)
	stats_changed.emit()


## Re-applies personality and story bonuses to speed and bag size.
func _apply_bonuses() -> void:
	move_speed_tiles = _base_move_speed * personality.k("move_speed") * (1.0 + story.bonus("move_speed"))
	var sd := Attributes.data()
	bag.capacity = (float(sd.get("carry_base", 50)) + float(sd.get("carry_per_str", 3.5)) * stat("str")) * personality.k("carry") + story.bonus("carry") + float(stats.get("backpacks", 0)) * 15.0 + mod("carry")
	mule_bag.capacity = bag.capacity * MULE_CARRY
	var fraction := hp / max_hp if max_hp > 0.0 else 1.0
	max_hp = base_max_hp() + mod("hp")
	hp = clampf(max_hp * fraction, 0.0, max_hp) if hp > 0.0 else hp


static func _thousands(n: int) -> String:
	var s := str(n)
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return s + out


func _travel_text() -> String:
	return _task_text(_travel_text_plain())


## Plans made for a quest say so ("Mining… for “Supplies for Brookcross”").
func _task_text(text: String) -> String:
	var l := String(plan.get("label", ""))
	var i := l.find(" for “")
	if i >= 0 and int(plan.get("act", -1)) in [Brain.Act.MINE, Brain.Act.CHOP, Brain.Act.FISH, Brain.Act.SEARCH_ORE, Brain.Act.SEARCH_TREES, Brain.Act.SEARCH_WATER]:
		return text.trim_suffix("…") + l.substr(i)
	if int(plan.get("act", -1)) == Brain.Act.QUEST:
		return String(plan.get("label", text))
	return text


func _travel_text_plain() -> String:
	match int(plan.get("act", -1)):
		Brain.Act.EXPLORE: return "Exploring…"
		Brain.Act.SEARCH_ORE: return "Looking for ore…"
		Brain.Act.SEARCH_TREES: return "Looking for trees…"
		Brain.Act.MINE: return "Heading to a rock…"
		Brain.Act.CHOP: return "Heading to a tree…"
		Brain.Act.TOWN: return "Heading into town…"
		Brain.Act.BANK: return "Heading to the bank…"
		Brain.Act.FIGHT: return "Charging into battle…"
		Brain.Act.FLEE: return "Running for it!"
		Brain.Act.GHOST: return "Drifting toward the healer…"
		Brain.Act.VISIT: return "Off to see %s…" % String((plan.get("poi", {}) as Dictionary).get("name", "something"))
		Brain.Act.ENTER: return "Heading into %s…" % String(plan.get("label", "the dark"))
		Brain.Act.DESCEND: return "Going deeper…"
		Brain.Act.LEAVE: return "Making for the exit…"
		Brain.Act.CHEST: return "Going for a chest…"
		Brain.Act.TRADE: return "Off to the %s…" % _building_label(_next_stop())
		Brain.Act.BUILD: return "Off to build a house…" if house == null else "Off to build the new house…"
		Brain.Act.FISH: return "Heading to the water…"
		Brain.Act.FORAGE: return "Off to forage…"
		Brain.Act.FARM: return "Off to the farm…"
		Brain.Act.QUEST: return "On a quest…"
		Brain.Act.QUEST_WORK: return String(plan.get("label", "On a quest…"))
		Brain.Act.SEARCH_WATER: return "Looking for water…"
		Brain.Act.CRAFT: return "Off to the smelter…" if bool(plan.get("smelter", false)) else "Off to the %s…" % _building_label(String(plan.get("station", "blacksmith")))
		Brain.Act.HOME: return "Heading home…"
		Brain.Act.SOCIAL: return "Off to the tavern…" if bool(plan.get("tavern", false)) else "Off to see %s…" % String(plan.get("npc", "someone"))
		Brain.Act.TRAIN: return "Off to train…"
	return "Walking…"


func _work_text() -> String:
	return _task_text(_work_text_plain())


func _work_text_plain() -> String:
	match int(plan.get("act", -1)):
		Brain.Act.MINE: return "Mining…"
		Brain.Act.CHOP: return "Chopping wood…"
		Brain.Act.FISH: return "Fishing…"
		Brain.Act.FORAGE: return "Foraging…"
		Brain.Act.FARM: return ("Harvesting the %s…" if String(plan.get("task", "")) == "harvest" else "Planting %s…") % String(Farming.plant_def(String(plan.get("plant", ""))).get("name", "crops")).to_lower()
		Brain.Act.QUEST_WORK: return String(plan.get("label", "On a quest…"))
		Brain.Act.REST: return "Resting…"
		Brain.Act.TOWN: return "Chatting in town…"
		Brain.Act.BANK: return "Banking…"
		Brain.Act.HEAL: return "Bandaging wounds…"
		Brain.Act.GHOST: return "Being resurrected…"
		Brain.Act.CHEST: return "Opening a chest…"
		Brain.Act.BUILD: return "Building the %s…" % String(Housing.deed(String(plan.get("deed", ""))).get("name", "house")).to_lower()
		Brain.Act.HOME: return "Home, sweet home…"
		Brain.Act.SOCIAL, Brain.Act.TRAIN: return String(plan.get("label", "Busy")) + "…"
		Brain.Act.CRAFT: return "Smelting ore…" if bool(plan.get("smelter", false)) else {"blacksmith": "Hammering at the anvil…", "carpenter": "Sawing and carving…", "bowyer": "Stringing bows and stitching quivers…", "tailor": "Stitching away…"}.get(String(plan.get("station", "")), "Crafting…")
		Brain.Act.VISIT: return "Praying…" if String((plan.get("poi", {}) as Dictionary).get("type", "")) == "shrine" else (String(plan.get("label", "")) + "…" if bool(plan.get("revisit", false)) else "Looking around…")
	return "Working…"


func _set_activity(text: String) -> void:
	if text != activity:
		activity = text
		activity_changed.emit(text)


# --- Combat ---------------------------------------------------------------------

const WRESTLING_DAMAGE := 0.6


func can_be_attacked() -> bool:
	return not dev_mode and not is_ghost and hp > 0.0 and not jumping and not veiled  # (channelling a jump, or behind the black)


## A spellcaster first and foremost (a Mage, or anyone whose Magery outstrips their weapon
## skills): fights with spells and a spellbook (optionally paired with a 1H Spell Focus), or
## wrestles when out of mana. Magic needs a spellbook in the off hand: no book, no spells
## (fighting, Glow or Teleport). A spellbook or shield only conflicts with two-handed weapons.
## An off-hand dagger requires a dual-wield weapon in the main hand.
func hands_rule() -> void:
	var w := String(equipment.get("weapon", ""))
	var off := String(equipment.get("offhand", ""))
	if w != "" and Gear.is_two_handed(w) and (Gear.is_spellbook(off) or Gear.is_shield(off)):
		bag.items[w] = int(bag.items.get(w, 0)) + 1
		equipment["weapon"] = ""
		w = ""
	if off != "" and Gear.is_dual_wield(off) and not Gear.is_dual_wield(w):
		bag.items[off] = int(bag.items.get(off, 0)) + 1
		equipment["offhand"] = ""


func is_dual_wielding(weapon_id: String = "", offhand_id: String = "") -> bool:
	var w := weapon_id if weapon_id != "" else String(equipment.get("weapon", ""))
	var off := offhand_id if offhand_id != "" else offhand_kept()
	return w != "" and off != "" and Gear.is_dual_wield(w) and Gear.is_dual_wield(off)


func has_spellbook() -> bool:
	return Gear.is_spellbook(String(equipment.get("offhand", "")))


func is_caster() -> bool:
	if orders != null and orders.weapon != "":
		return orders.weapon == "magic"  # the player has said
	if archetype == "mage":
		return true
	var magery := skills.base("magery")
	return magery >= 15.0 and magery > maxf(skills.base("swordsmanship"), maxf(skills.base("mace_fighting"), skills.base("archery")))


func defense_skill() -> float:
	return skills.value("defense")


## Combat stats of the equipped weapon (its material scales the damage).
func weapon_def(id: String = "", offhand_override: String = "") -> Dictionary:
	var gear_id := id if id != "" else String(equipment.get("weapon", ""))
	var off_id := offhand_override if offhand_override != "" else offhand_kept()
	if id == "" and Gear.needs_quiver(gear_id) and not Gear.is_quiver(off_id):
		gear_id = ""  # a bow with no quiver can't shoot: down to bare hands (Wrestling)
	var w := Combat.weapon(Gear.weapon_base(gear_id)).duplicate()
	w["damage"] = Gear.weapon_damage(gear_id) if gear_id != "" else w.get("damage", [1, 4])
	if Gear.needs_quiver(gear_id) and Gear.is_quiver(off_id):
		# The quiver's bonuses: harder-hitting arrows, a quicker draw, a longer reach.
		var qs := Gear.quiver_stats(off_id)
		w["damage"] = [float(w["damage"][0]) * (1.0 + float(qs["dmg"])), float(w["damage"][1]) * (1.0 + float(qs["dmg"]))]
		w["swing_seconds"] = float(w.get("swing_seconds", 2.5)) / (1.0 + float(qs["speed"]))
		w["range"] = int(w.get("range", 1)) + int(qs["range"])
	elif gear_id != "" and off_id != "" and Gear.is_dual_wield(gear_id) and Gear.is_dual_wield(off_id):
		# Dual-wielding daggers: +25% swing speed and +25% of off-hand dagger effective damage.
		var off_dmg := Gear.weapon_damage(off_id)
		w["damage"] = [float(w["damage"][0]) + float(off_dmg[0]) * 0.25, float(w["damage"][1]) + float(off_dmg[1]) * 0.25]
		w["swing_seconds"] = float(w.get("swing_seconds", 1.8)) / 1.25
	# Strength hits harder; Dexterity swings faster.
	var sd := Attributes.data()
	var mult := 1.0 + float(sd.get("dmg_per_str", 0.003)) * stat("str")
	if String(w.get("skill", "")) == "wrestling":
		# Bare hands hit a little harder with Wrestling, but never like a real weapon (+60% at 100).
		mult *= 1.0 + WRESTLING_DAMAGE * skills.value("wrestling") / 100.0
	w["damage"] = [float(w["damage"][0]) * mult, float(w["damage"][1]) * mult]
	w["swing_seconds"] = float(w.get("swing_seconds", 2.5)) / (1.0 + float(sd.get("speed_per_dex", 0.005)) * stat("dex"))
	if id == "" and offhand_override == "":
		w["swing_seconds"] = float(w["swing_seconds"]) / (1.0 + mod("spd") / 100.0)  # worn attack speed
		if int(w.get("range", 1)) > 1:
			w["range"] = int(w["range"]) + int(mod("range"))
	elif offhand_override != "":
		# Include the candidate off-hand dagger's speed bonus when scoring dual-wield upgrades.
		var cur_off_spd := float(Gear.props(String(equipment.get("offhand", ""))).get("spd", 0))
		var new_off_spd := float(Gear.props(offhand_override).get("spd", 0))
		w["swing_seconds"] = float(w["swing_seconds"]) / (1.0 + maxf(0.0, mod("spd") - cur_off_spd + new_off_spd) / 100.0)
	return w


func _weapon_seconds() -> float:
	return float(weapon_def().get("swing_seconds", 2.5))


func armor_value() -> float:
	var total := _armor
	for slot: String in equipment:
		total += Gear.armor_value(String(equipment[slot]))
	return total


## This hero as a Combat fighter Dictionary (for risk estimates). Pass `weapon`/`armor`/`offhand`
## gear ids to see how a different piece of gear would do.
func fighter(full_health: bool = false, weapon: String = "", armor: String = "", offhand: String = "") -> Dictionary:
	var w := weapon_def(weapon, offhand)
	var arm := armor_value() if armor == "" else armor_value() - Gear.armor_value(String(equipment.get("chest", ""))) + Gear.armor_value(armor)
	return {
		"hp": max_hp if full_health else hp, "max_hp": max_hp, "damage": w.get("damage", [1, 4]),
		"swing_seconds": float(w.get("swing_seconds", 2.5)),
		"weapon_skill": skills.value(String(w.get("skill", "wrestling"))),
		"tactics": skills.value("tactics"), "defense": skills.value("defense"), "armor": arm,
	}


## Puts on a piece of gear; whatever was in that slot goes into the bag.
func equip(id: String) -> void:
	var g := Gear.parse(id)
	if g.is_empty():
		return
	quiet_bag += 1
	var slot: String = g["slot"]
	if slot == "ring" and String(equipment.get("ring", "")) != "" and String(equipment.get("ring2", "")) == "":
		slot = "ring2"  # a ring on each hand
	elif slot == "weapon" and Gear.is_dual_wield(id) and Gear.is_dual_wield(String(equipment.get("weapon", ""))):
		var cur_main := String(equipment.get("weapon", ""))
		var cur_off := String(equipment.get("offhand", ""))
		if not Gear.is_dual_wield(cur_off):
			slot = "offhand"  # a second dagger goes in the off hand
		else:
			var main_d := Gear.weapon_damage(cur_main)
			var off_d := Gear.weapon_damage(cur_off)
			slot = "offhand" if float(off_d[0]) + float(off_d[1]) <= float(main_d[0]) + float(main_d[1]) else "weapon"
	var old := String(equipment.get(slot, ""))
	if old != "":
		bag.add(old)
	bag.remove(id)
	equipment[slot] = id
	sell_marks.erase(id)
	if slot in ["weapon", "offhand"]:
		_note_hand_swap(id)
	if slot == "offhand":
		# A torch taken up by hand stands in for what was held, until daylight; anything else
		# held means the torch (if it was up) is simply away.
		_offhand_by_day = old if Gear.is_torch(id) and not Gear.is_torch(old) else ""
		var held := String(equipment.get("weapon", ""))
		if held != "" and Gear.is_two_handed(held) and (Gear.is_spellbook(id) or Gear.is_shield(id)):
			bag.add(held)  # a two-handed weapon needs both hands
			equipment["weapon"] = ""
	elif slot == "weapon":
		var off := String(equipment.get("offhand", ""))
		if off != "":
			if Gear.is_two_handed(id) and (Gear.is_spellbook(off) or Gear.is_shield(off) or Gear.is_dual_wield(off)):
				bag.add(off)  # a two-handed weapon needs both hands
				equipment["offhand"] = ""
			elif Gear.is_dual_wield(off) and not Gear.is_dual_wield(id):
				bag.add(off)  # off-hand dagger only pairs with a main-hand dagger
				equipment["offhand"] = ""
	quiet_bag -= 1
	_apply_gear_bonuses()
	_refresh_look()
	say("equip", {"item": Gear.name_of(id)})
	_stats_updated()


## Shows the equipped clothes, weapon and off-hand, or the tool in hand.
func _refresh_look() -> void:
	if _sprite != null:
		var frames := HeroSprites.hero_clips(_held_tool == "fishing_rod")
		if _sprite.sprite_frames != frames:
			var anim := _sprite.animation
			_sprite.sprite_frames = frames
			if frames.has_animation(anim):
				_sprite.play(anim)
	_sync_hero3d_look()


## Puts on the cosmetic pieces of an outfit (data/looks.json hero outfits; character creation), see HeroLook.dress.
func wear_outfit(outfit: String) -> void:
	equipment = HeroLook.dress(equipment, outfit, female)
	_refresh_look()


## [color, color2] of the ore or leather a piece of gear is made from (alpha 0 when it has no colour).
static func ore_colors(id: String) -> Array[Color]:
	var none: Array[Color] = [Color(0, 0, 0, 0), Color(0, 0, 0, 0)]
	var g := Gear.parse(id)
	if g.is_empty():
		return none
	var md := Gear.material_def(String(g.get("material", "")))
	if not String(md.get("family", "")) in ["metal", "leather", "cloth"] or not md.has("color"):
		return none
	return [Color(String(md["color"])), Color(String(md["color2"])) if md.has("color2") else Color(0, 0, 0, 0)]


func health_fraction() -> float:
	return clampf(hp / max_hp, 0.0, 1.0)


func healer_spot() -> Vector2i:
	var town := _world.generator.town
	var hb := service_building("healer")
	if hb.is_empty():
		hb = SettlementTown.find_service(_world.generator, "healer", cell, {"open_now": false, "reachable": false})
		return hb.get("door_front", town.spawn_cell)  # locked for the night: on the doorstep (14.4)
	return hb.get("inside", hb.get("door_front", town.spawn_cell))


## A monster hit the hero for `raw` damage (before Defense and armor).
func take_hit(attacker: Monster, raw: float) -> void:
	if not can_be_attacked():
		return
	raw = _parry(attacker, raw)
	if raw <= 0.0 or not can_be_attacked():
		return
	if _rng.randf() < mod("shrug") / 100.0:
		FloatingText.spawn(_world, position + Vector2(0, -24), "shrugged off", Color("c8d0d8"))
		return
	raw *= maxf(0.4, 1.0 - mod("dr") / 100.0)
	if mage_armour_up():
		raw *= 1.0 - _armor_dr  # Mage Armour
	if _guard_left > 0.0:
		raw *= GUARD_DAMAGE
	var dmg := Combat.mitigate(raw, defense_skill(), armor_value())
	hp -= dmg
	if mod("manaabsorb") > 0.0:
		_mana = minf(max_mana(), mana() + dmg * mod("manaabsorb") / 100.0)  # some of the blow becomes mana
	if hp <= 0.0 and mod("phoenix") > 0.0 and _phoenix_day != floori(clock / float(Spells.data()["day_seconds"])):
		_phoenix_day = floori(clock / float(Spells.data()["day_seconds"]))
		hp = max_hp / 3.0  # the Phoenix Feather: once a day, back from the brink
		FloatingText.spawn(_world, position + Vector2(0, -30), "Phoenix!", Color("ff9a3a"))
		say("life", {"text": "%s should have fallen, but the Phoenix Feather burned bright." % hero_name})
	FloatingText.spawn(_world, position, str(dmg), Color("ff5a4a"))
	skills.use("defense", float(attacker.def.get("swing_seconds", 2.5)), _rng)
	if hp <= 0.0:
		_die(attacker)
		return
	_stats_updated()
	# Under attack: fight back, or run if badly hurt (the brain decides which).
	var act := int(plan.get("act", -1))
	if act != Brain.Act.FIGHT and act != Brain.Act.FLEE:
		_start(brain.react_to_attack(attacker))
	elif act == Brain.Act.FIGHT and brain.should_flee():
		_start(brain.flee_plan(["badly hurt"]))


func dodged(attacker: Monster) -> void:
	FloatingText.spawn(_world, position, "miss", Color(1, 1, 1, 0.8))
	spend_defence("dodge")
	skills.use("defense", float(attacker.def.get("swing_seconds", 2.5)), _rng)


## Poison, venom, or a burn on the hero: `per_second` damage for `seconds` (a fresh dose replaces a weaker one).
func apply_dot(per_second: float, seconds: float, kind: String = "venom", source: Monster = null) -> void:
	if not can_be_attacked() or per_second <= 0.0 or seconds <= 0.0:
		return
	if per_second >= _dot_rate or _dot_left <= 0.0:
		_dot_rate = per_second
	_dot_left = maxf(_dot_left, seconds)
	_dot_kind = kind
	if source != null:
		_dot_source = source


func clear_dot() -> void:
	_dot_left = 0.0
	_dot_rate = 0.0
	_dot_kind = ""
	_dot_tick = 0.0
	_dot_source = null


func has_dot() -> bool:
	return _dot_left > 0.0


func _tick_dot(delta: float) -> void:
	if _dot_left <= 0.0:
		return
	if is_ghost or not can_be_attacked():
		clear_dot()
		return
	_dot_left -= delta
	_dot_tick += delta
	if _dot_tick >= 1.0:
		_dot_tick -= 1.0
		var dmg := maxi(1, roundi(_dot_rate))
		hp -= dmg
		FloatingText.spawn(_world, position + Vector2(0, -16), "%s -%d" % [_dot_kind, dmg], {"venom": Color("7ed957"), "poison": Color("8ad04a"), "bleed": Color("ff3b4a"), "crimson_curse": Color("d91e48")}.get(_dot_kind, Color("ff8a3a")))
		if hp <= 0.0:
			var killer: Monster = _dot_source if (_dot_source != null and is_instance_valid(_dot_source)) else null
			clear_dot()
			_die(killer)
			return
		_stats_updated()
	if _dot_left <= 0.0:
		clear_dot()


func _fight_tick(delta: float) -> void:
	var target: Monster = plan.get("target")
	if target == null or not is_instance_valid(target) or not target.is_alive():
		_casting.clear()
		_work_left = 0.0
		return
	if not _casting.is_empty():
		if _casting["target"] != target:
			_casting.clear()
		else:
			work(1.0e9, "swing", target.cell)
			_casting["left"] = float(_casting["left"]) - delta
			if float(_casting["left"]) <= 0.0:
				var done_id := String(_casting["id"])
				_casting.clear()
				_attack_left = 0.3
				_cast(done_id, target)
			return
	var dist := Monster._chebyshev(cell, target.cell)
	var spell_range := int(Spells.data()["range"])
	var spell := _spell_for(target)
	_kite_cd -= delta
	var casting := spell != "" and is_caster()
	if casting or _weapon_range() > 1:
		# Casters and archers keep their distance: step back when a foe is at arm's length, and
		# close in only to their range (never to melee) when out of it.
		var reach := spell_range if casting else _weapon_range()
		if dist <= KITE_TOO_CLOSE and _kite_cd <= 0.0 and _keep_distance(target, true, reach):
			return
		if dist > reach and _keep_distance(target, false, reach):
			return
	if dist > spell_range and not (Spells.kind_of(spell) in ["heal", "cure", "armor", "knock", "nova"]):
		spell = ""  # (self spells and novas need no reach)
	if spell == "" and (dist > _weapon_range() or (dist == 1 and not _world.generator.relief_allows(cell, target.cell))):
		_chase(target)
		return
	work(1.0e9, "swing", target.cell)  # keep facing the target
	_attack_left -= delta
	if _attack_left <= 0.0:
		if spell != "":
			_begin_cast(spell, target)
		else:
			spend_stamina(attack_stamina_cost())  # (an empty pool never stops a swing: only the slow walk below `low_below`)
			_attack_left = _weapon_seconds()
			_strike(target)


## True when a monster other than `except` stands on or is heading for `c`, or (for monsters)
## the hero is: no two fighters share a tile.
func tile_taken(c: Vector2i, except: Node = null) -> bool:
	if except != null and (c == cell or c == goal()):
		return true
	for m: Monster in _foes_near(c, 3.0):
		if m != except and (m.cell == c or m.goal() == c):
			return true
	return false


func _chase(target: Monster) -> void:
	var best := Vector2i(-99999, -99999)
	var best_d := INF
	for d in WorldMap.NEIGHBOURS:
		var c: Vector2i = target.cell + d
		if _world.is_walkable(c) and _world.generator.relief_allows(target.cell, c) and not tile_taken(c):
			var dd := Vector2(c - cell).length_squared()
			if dd < best_d:
				best_d = dd
				best = c
	if best != Vector2i(-99999, -99999):
		plan["dest"] = best
		if walk_to(best, 8):
			_set_activity("Chasing a %s…" % target.display_name)
			return
	_finish_plan()


func _strike(target: Monster) -> void:
	var me := fighter()
	var foe := target.fighter()
	var skill_id := String(weapon_def().get("skill", "wrestling"))
	var seconds := _weapon_seconds()
	var special := _special_for(target)
	if not special.is_empty():
		_do_special(special, target)
		_stats_updated()
		return
	skills.use(skill_id, seconds, _rng)
	skills.use("tactics", seconds, _rng)
	if _weapon_range() > 1:  # an arrow flies to the target
		MoveFx.spawn(_world, "arrows", position, [target.position], Color("e8e0c0"), 1)
	if _rng.randf() < Combat.hit_chance(float(me["weapon_skill"]), float(foe["defense"])):
		var raw := Combat.roll_damage(me["damage"], float(me["tactics"]), _rng)
		if target.hp > hp and mod("vsbig") > 0.0:
			raw *= 1.0 + mod("vsbig") / 100.0  # Giantsbane
		var crit := _rng.randf() < mod("crit") / 100.0
		if crit:
			raw *= 1.5 + mod("critdmg") / 100.0
			FloatingText.spawn(_world, target.position + Vector2(0, -34), "Critical!", Color("ffe060"))
		var dmg := Combat.mitigate(raw, float(foe["defense"]), float(foe["armor"]) * maxf(0.0, 1.0 - mod("pierce") / 100.0))
		target.take_hit(self, dmg)
		_weapon_procs(target, dmg)
		_worn_on_hit(target, dmg)
		if not target.is_alive():
			_on_kill(target)
	else:
		FloatingText.spawn(_world, target.position, "miss", Color(1, 1, 1, 0.8))
	_stats_updated()


func _on_kill(target: Monster) -> void:
	stats["monsters_killed"] += 1
	life.on_kill(Combat.risk(fighter(true), Combat.monster_fighter(target.kind)))
	Quests.on_kill(self, target)
	var loot := target.roll_loot()
	gold += int(loot["gold"])
	var picked: Array[String] = []
	var threshold := personality.k("loot_pickup_threshold")
	for id: String in loot["items"]:
		# Picky heroes leave cheap things behind; Scavengers take everything.
		if float(Inventory.item_def(id).get("value", 0)) / 50.0 < threshold - 0.25:
			continue
		if not bag.is_full():
			bag.add(id, int(loot["items"][id]))
			picked.append(Inventory.item_name(id))
			if not away.is_empty():
				away["loot"][id] = int(away["loot"].get(id, 0)) + int(loot["items"][id])
	var loot_text := "%d gold" % int(loot["gold"])
	if not picked.is_empty():
		loot_text += " and " + ", ".join(picked)
	say("kill", {"monster": target.display_name, "loot": loot_text})
	var drops := roll_drops("kill", "the " + target.display_name, target.is_boss)
	if not away.is_empty():
		away["kills"] = int(away["kills"]) + 1
		away["kills_by"][target.display_name] = int(away["kills_by"].get(target.display_name, 0)) + 1
		if Combat.is_animal(target.kind):
			away["hunted"] = int(away.get("hunted", 0)) + 1
		away["kill_gold"] = int(away["kill_gold"]) + int(loot["gold"])
		(away["magic_ids"] as Array).append_array(drops)
		for magic: String in drops:
			(away["magic"] as Array).append("%s (%s)" % [Gear.name_of(magic), MagicItems.describe(Gear.props(magic))])
	if target.is_boss:
		_boss_beaten(target)
	if target.kind == grudge_kind:
		say("revenge", {"monster": target.display_name})
		grudge_kind = ""
	_work_left = 0.0


func _apply_bandage() -> void:
	if bag.remove("bandage", 1) == 0:
		return
	var b: Dictionary = Combat.data().get("bandage", {})
	var amount := float(b.get("base_heal", 8)) + float(b.get("per_healing", 0.3)) * skills.value("healing") \
		+ float(b.get("per_anatomy", 0.1)) * skills.value("anatomy")
	var before := hp
	hp = minf(max_hp, hp + amount)
	FloatingText.spawn(_world, position, "+%d" % roundi(hp - before), Color("7ee07a"))
	var seconds := float(b.get("seconds", 5.0))
	skills.use("healing", seconds, _rng)
	skills.use("anatomy", seconds, _rng)
	_stats_updated()


func _regen(delta: float) -> void:
	if is_ghost or hp >= max_hp:
		return
	var rate := _hp_regen * (float(_shrine_spec().get("blessing_regen_mult", 2.0)) if is_blessed() else 1.0)
	if state == State.WORKING and int(plan.get("act", -1)) == Brain.Act.HOME:
		rate = _rest_hp_regen * home_rest_multiplier()
	elif state == State.WORKING and int(plan.get("act", -1)) == Brain.Act.REST:
		rate = _rest_hp_regen  # sitting down to patch up
	elif int(plan.get("act", -1)) == Brain.Act.FIGHT:
		rate = 0.0
	hp = minf(max_hp, hp + delta * rate * personality.k("hp_regen") * (1.0 + mod("hpregen") / 100.0))


func _die(killer: Monster) -> void:
	clear_dot()
	hp = 0.0
	is_ghost = true
	stats["deaths"] += 1
	_horse_taken()
	grudge_kind = killer.kind if (killer != null and personality.k("grudge") > 0.0) else ""
	# Gear and bag stay with the hero; the penalty is all the gold carried (the bank's is safe).
	gold = 0
	say("death", {"monster": killer.display_name if killer != null else "venom"})
	life.on_death()
	_boss_lost()
	# Respawn alive at the town healer straight away.
	_path.clear()
	var spot := respawn_spot(cell)
	var respawn := func() -> void:
		_resurrect()
		plan = {}
		rest(1.0)
	if death_gate.is_valid():  # "You died": black while the respawn ground is made ready
		jumping = true
		death_gate.call(spot, func() -> void:
			jumping = false
			_world.defer_next_update = true
			teleport(spot)
			respawn.call())
		return
	jump_to(spot, respawn)


func _resurrect() -> void:
	clear_dot()
	is_ghost = false
	hp = max_hp * float(Combat.data().get("resurrect_hp_fraction", 0.5))
	_sprite.modulate = Color.WHITE
	say("resurrect")
	_stats_updated()


# --- Points of interest -----------------------------------------------------------

## Called when a location first comes into view.
func discover_poi(p: Dictionary) -> void:
	var id: Vector2i = p["id"]
	if memory.places.has(id):
		return
	memory.places[id] = {"poi": p, "visited": false}
	stats["pois_discovered"] += 1
	life.on_new_place()
	Quests.on_poi_found(self, p)
	say("discovered", {"place": p["name"], "kind": String(p["label"]).to_lower()})
	_stats_updated()


func is_blessed() -> bool:
	return clock < blessing_until


func _shrine_spec() -> Dictionary:
	return ((Pois.data().get("types", {}) as Dictionary).get("shrine", {}) as Dictionary)


## Where a fallen hero comes back: the town healer, home, or the nearest discovered shrine.
func respawn_spot(death_cell: Vector2i) -> Vector2i:
	var best := healer_spot()
	var best_d := Vector2(best - death_cell).length()
	if house != null:
		var home := nearest_walkable(house.door_front(), 4)
		var hd := Vector2(home - death_cell).length()
		if hd < best_d:
			best_d = hd
			best = home
	for entry: Dictionary in memory.places.values():
		var p: Dictionary = entry["poi"]
		if p["type"] != "shrine":
			continue
		var spot := nearest_walkable(p["center"], 4)
		var d := Vector2(spot - death_cell).length()
		if d < best_d:
			best_d = d
			best = spot
	return best


## The walkable cell nearest to `target` within `radius` (or `target` itself).
func nearest_walkable(target: Vector2i, radius: int) -> Vector2i:
	if _world.is_walkable(target):
		return target
	for r in range(1, radius + 1):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) == r and _world.is_walkable(target + Vector2i(dx, dy)):
					return target + Vector2i(dx, dy)
	return target


func _finish_visit() -> void:
	var p: Dictionary = plan.get("poi", {})
	if p.is_empty():
		return
	var entry: Dictionary = memory.places.get(p["id"], {})
	if not entry.is_empty():
		entry["last_visit"] = clock
	if not entry.is_empty() and not bool(entry["visited"]):
		entry["visited"] = true
		stats["pois_visited"] += 1
	if p["type"] == "shrine":
		var s := _shrine_spec()
		blessing_until = clock + float(s.get("blessing_seconds", 600)) * personality.k("blessing_duration")
		memory.last_prayer = clock
		skills.use("devotion", 30.0, _rng)
		hp = max_hp
		say("prayed", {"place": p["name"]})
	elif bool(plan.get("revisit", false)):
		_poke_around(p)
	else:
		say("visited", {"place": p["name"], "kind": String(p["label"]).to_lower()})
	_stats_updated()


## In town, a Gossip hears about a location nobody has told them of yet.
func _hear_rumour() -> void:
	if _rng.randf() >= personality.k("poi_hints"):
		return
	var area := Rect2i(cell - Vector2i(260, 260), Vector2i(520, 520))
	var unknown: Array[Dictionary] = []
	for p in _world.generator.pois.pois_in_rect(area):
		if not memory.places.has(p["id"]):
			unknown.append(p)
	if unknown.is_empty():
		return
	var p: Dictionary = unknown[_rng.randi_range(0, unknown.size() - 1)]
	var to := Vector2(p["center"] - cell)
	var dirs := ["east", "south-east", "south", "south-west", "west", "north-west", "north", "north-east"]
	var screen := Vector2((to.x - to.y), (to.x + to.y) * 0.5)  # map -> screen direction
	var dir: String = dirs[posmod(roundi(screen.angle() / (PI / 4.0)), 8)]
	_world.reveal(p["center"], 3)
	say("rumour", {"place": p["name"], "kind": String(p["label"]).to_lower(), "dir": dir})
	discover_poi(p)


# --- Dungeons ---------------------------------------------------------------------

## Tries to open a chest: locked ones need a Lockpicking roll (it trains either way).
func _open_chest(chest: Dictionary) -> void:
	var dungeons := _world.generator.dungeons
	var at: Vector2i = chest["cell"]
	if dungeons.is_opened(chest, clock):
		return
	var lvl := int(chest.get("level", 1))
	if bool(chest.get("locked", false)):
		skills.use("lockpicking", 4.0, _rng)
		var chance := clampf(0.35 + skills.value("lockpicking") / 100.0 - 0.1 * (lvl - 1), 0.05, 0.95)
		if _rng.randf() >= chance:
			memory.blacklist(at, clock, 45.0)
			say("chest_locked")
			_stats_updated()
			return
	var loot := Dungeons.roll_chest(chest, _rng)
	dungeons.opened[at] = clock if bool(chest.get("boss", false)) else true
	gold += int(loot["gold"])
	var names: Array[String] = []
	for id: String in loot["items"]:
		if not bag.is_full():
			bag.add(id, int(loot["items"][id]))
			names.append("%d %s" % [int(loot["items"][id]), Inventory.item_name(id)])
	stats["chests_opened"] += 1
	var text := "%d gold" % int(loot["gold"])
	if not names.is_empty():
		text += ", " + ", ".join(names)
	say("chest_boss" if bool(chest.get("boss", false)) else "chest", {"loot": text})
	roll_drops("chest", "a chest", bool(chest.get("boss", false)))  # a magic item in every chest, now and then a unique one
	_stats_updated()


# --- One-time boss battles ----------------------------------------------------------
# A boss fight is an event the player gets to watch. When the hero is ready to take on a
# boss, the game pauses and notifies the player. The battle starts when they open the
# game to watch; if nobody comes within BOSS_WAIT_SECONDS of real time, the hero retreats
# and tries again later.

signal boss_event_started(info: Dictionary)
signal boss_event_resolved(outcome: String)

const BOSS_WAIT_SECONDS := 12.0 * 3600.0
const BOSS_RETRY_SECONDS := 2.0 * 3600.0  # game time before a retreated hero tries again

var boss_event: Dictionary = {}  # {monster, name, place, region, state: "pending"|"active", started}
var time_override := -1.0  # tests set this to control "real" time
## The boss the hero last walked away from (offered to the player as "Return to the boss").
var boss_return: Dictionary = {}
## Set when the player sends the hero back: that boss's slot. The battle then starts on
## arrival without waiting, since the player is watching.
var returning_to_boss: Variant = null


func now_unix() -> float:
	return time_override if time_override >= 0.0 else Time.get_unix_time_from_system()


func boss_pending() -> bool:
	return not boss_event.is_empty() and boss_event["state"] == "pending"


func is_boss_battle_with(m: Monster) -> bool:
	return not boss_event.is_empty() and boss_event["state"] == "active" and boss_event["monster"] == m


## Real seconds left before the hero gives up waiting for the player.
func boss_seconds_left() -> float:
	if not boss_pending():
		return 0.0
	return maxf(0.0, BOSS_WAIT_SECONDS - (now_unix() - float(boss_event["started"])))


## The hero is ready to face a boss: stop, and wait for the player to come and watch.
func start_boss_event(m: Monster) -> void:
	var place := "the wilds"
	if in_dungeon():
		place = String(_world.generator.dungeons.dungeon_of(Dungeons.locate(cell)["region"]).get("name", "the depths"))
	else:
		var p := _world.generator.pois.poi_at(m.cell)
		place = String(p.get("name", place))
	boss_event = {"monster": m, "name": m.display_name, "place": place, "region": m.boss_region,
		"state": "pending", "started": now_unix(), "slot": m.spawn_id, "cell": m.home,
		"auto": returning_to_boss != null and returning_to_boss == m.spawn_id}
	if boss_event["auto"]:
		returning_to_boss = null  # the player asked for this one: no waiting
	boss_return = {}
	plan = brain.boss_wait_plan(m)
	rest(1.0e9)  # stand ready
	_set_activity("Awaiting battle with the %s…" % m.display_name)
	say("boss_ready", {"monster": m.display_name, "place": place})
	boss_event_started.emit(boss_event.duplicate())


## The player opened the game to watch: the battle begins.
func commence_boss() -> void:
	if not boss_pending():
		return
	var m: Monster = boss_event["monster"]
	if not is_instance_valid(m) or not m.is_alive():
		boss_event = {}
		_finish_plan()
		return
	boss_event["state"] = "active"
	say("boss_begin", {"monster": m.display_name})
	_start(brain.fight_plan(m, ["boss battle"]))


## Nobody came to watch in time: the hero withdraws and will try another day.
func retreat_from_boss() -> void:
	if boss_event.is_empty():
		return
	memory.boss_retry[boss_event["slot"]] = clock + BOSS_RETRY_SECONDS
	say("boss_retreat", {"monster": boss_event["name"]})
	boss_return = {"slot": boss_event["slot"], "name": boss_event["name"], "place": boss_event["place"], "cell": boss_event.get("cell", cell)}
	boss_event = {}
	boss_event_resolved.emit("retreated")
	_start(brain.flee_plan(["no one came to watch"]) if not in_dungeon() else brain.leave_plan(["no one came to watch"]))


## Called every frame while the game is paused for a boss: retreat when time runs out.
func check_boss_timeout() -> void:
	if boss_pending() and boss_seconds_left() <= 0.0:
		retreat_from_boss()


func _boss_beaten(m: Monster) -> void:
	stats["bosses_defeated"] += 1
	say("boss_defeated", {"monster": m.display_name})
	boss_event = {}
	boss_event_resolved.emit("won")


func _boss_lost() -> void:
	if boss_event.is_empty():
		return
	memory.boss_retry[boss_event["slot"]] = clock + BOSS_RETRY_SECONDS
	boss_event = {}
	boss_event_resolved.emit("lost")


# --- Town runs ------------------------------------------------------------------------

func _building_label(id: String) -> String:
	var b := service_building(id) if id != "town" else {}
	return String(b.get("name", id.capitalize().replace("_", " ")))


## The nearest building offering `service` (a shop, the bank, the healer, a guild, the tavern...:
## data/settlement/services.json) that is open now and the hero can walk to from `from` (default:
## where the hero stands). In the village the hero is in when it has one, else in the home city;
## {} when there is none (roadmap 14.6).
func service_building(service: String, from: Vector2i = NO_STOP) -> Dictionary:
	if _world == null:
		return {}
	if service == "castle":
		return Stall.castle_site(self)  # (stand before the king: his throne room)
	if service == "stall":
		return Stall.site(self)  # (the rented market stall in the square: a spot to walk to, not a building)
	return SettlementTown.find_service(_world.generator, service, cell if from == NO_STOP else from)


## Where the hero stands to use a building: just inside the door (or at the door).
static func stop_spot(b: Dictionary) -> Vector2i:
	var w := station_stand(b)
	if not w.is_empty():
		return w["cell"]  # (a workshop: at its station, not just inside the door)
	return b.get("inside", b.get("door_front", NO_STOP))


## Where the hero stands to work the station of a trade building (the cell in front of its anvil, loom
## or bench) and the cell of the piece he faces: {cell, face}, or {} (not a workshop, or no such piece).
## An open walkable floor cell of this layout (nothing stands on it).
static func _stand_ok(lay: Dictionary, c: Vector2i) -> bool:
	for p: Dictionary in lay["floors"][0]["furniture"]:
		if bool(p.get("blocks", true)) and Rect2i(p["cell"], p["size"]).has_point(c):
			return false
	for r: Dictionary in lay["floors"][0]["rooms"]:
		if (r["cells"] as Array).has(c):
			return true
	return false


static func station_stand(b: Dictionary) -> Dictionary:
	var type := String(b.get("type", ""))
	if not Crafting.STATION_SKILL.has(type):
		return {}
	var lay := Interiors.layout_of(b)
	if lay.is_empty():
		return {}
	if type == "blacksmith":
		# The smith works at the forge's front, turned toward the anvil's side (owner 2026-12-07).
		var fg := {}
		var av := {}
		for p: Dictionary in lay["floors"][0]["furniture"]:
			if String(p["tag"]) == "forge" and p["use_cell"] != InteriorLayout.NONE:
				fg = p
			elif String(p["tag"]) == "anvil":
				av = p
		if not fg.is_empty() and not av.is_empty():
			# Square on to the anvil, from the open cell beside it that is nearest the forge.
			var ac: Vector2i = av["cell"]
			var best := Vector2i(-1, -1)
			var bd := 99
			for dd: Vector2i in [Vector2i(0, 1), Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, -1)]:
				var c := ac + dd
				var near := 0 if Rect2i(fg["cell"] as Vector2i - Vector2i.ONE, (fg["size"] as Vector2i) + Vector2i(2, 2)).has_point(c) and (c.x >= (fg["cell"] as Vector2i).x and c.x < (fg["cell"] as Vector2i).x + (fg["size"] as Vector2i).x or c.y >= (fg["cell"] as Vector2i).y and c.y < (fg["cell"] as Vector2i).y + (fg["size"] as Vector2i).y) else 1
				if near < bd and Rect2i(fg["cell"], fg["size"]).has_point(c) == false and _stand_ok(lay, c):
					bd = near
					best = c
			if best.x >= 0:
				return {"cell": best, "seat": false, "face": ac, "shift": InteriorView.anvil_shift(av)}
			var sc: Vector2i = fg["use_cell"]
			return {"cell": sc, "seat": false, "face": ac, "shift": InteriorView.anvil_shift(av)}
	var prefs: Array = InteriorLayout.rules().get("npc_roles", {}).get(type, [])
	for pref: String in prefs:
		for p: Dictionary in lay["floors"][0]["furniture"]:
			if String(p["tag"]) != pref or String(p["role_anchor"]) != "workstation" or p["use_cell"] == InteriorLayout.NONE:
				continue
			return piece_stand(lay, p)
	return {}


## Where the hero stands to use the first piece tagged `tag` in building `b` ({cell, seat, face, shift}), or {}.
static func piece_spot(b: Dictionary, tag: String) -> Dictionary:
	if tag == "":
		return {}
	var lay := Interiors.layout_of(b)
	if lay.is_empty():
		return {}
	for p: Dictionary in lay["floors"][0]["furniture"]:
		if String(p["tag"]) == tag and p["use_cell"] != InteriorLayout.NONE:
			return piece_stand(lay, p)
	return {}


## Where the hero works furniture piece `p` of layout `lay`: {cell, seat, face, shift}. He stands at its front (its
## use cell), seated only at the loom (on the chair set before it) and the spinning wheel (on the stool in its art),
## owner 2026-12-07. shift (map cells) draws him centred on a two-cell bench, between its two front cells, on a
## loom's chair as drawn, or on the spinning wheel's stool (owner 2026-12-08).
static func piece_stand(lay: Dictionary, p: Dictionary) -> Dictionary:
	var c: Vector2i = p["use_cell"]
	var pr := Rect2i(p["cell"], p["size"])
	var f := maxi(0, InteriorView.DIR_NAMES.find(String(p["facing"])))
	var rule: Dictionary = InteriorLayout.rules().get("pieces", {}).get(String(p["tag"]), {})
	var seated_piece := bool(rule.get("seat_front", false))
	var seat := seated_piece and bool(rule.get("seat_in_art", false))
	var shift := Vector2.ZERO
	var ground := Vector2(INF, INF)  # (where his shadow goes, when not under his drawn feet: a stool's feet)
	var row: Array = InteriorLayout._front_row(pr, f)
	if seat:
		var id := InteriorView.sprite_id(String(p["tag"]), f)
		var m: Dictionary = BuildingKit.sheet(InteriorView.FURNITURE_SHEET).get(id, {}) if id != "" else {}
		var st: Array = m.get("seat", [0.0, 0.0])
		shift = Vector2(float(st[0]), float(st[1]))
		var fl: Array = m.get("seat_floor", st)
		ground = Vector2(float(fl[0]), float(fl[1]))
	elif seated_piece:
		for q: Dictionary in lay["floors"][0]["furniture"]:  # the chair set in front of it: sit there
			var qc: Vector2i = q["cell"]
			if String(q["tag"]) == "chair" and String(q["role_anchor"]) == "seat" and not pr.has_point(qc) \
					and absi(qc.x - clampi(qc.x, pr.position.x, pr.end.x - 1)) + absi(qc.y - clampi(qc.y, pr.position.y, pr.end.y - 1)) == 1:
				c = qc
				seat = true
				shift = q.get("shift", Vector2.ZERO)
				break
	elif row.size() == 2 and row.has(c):
		var other: Vector2i = row[1] if row[0] == c else row[0]
		shift = Vector2(other - c) * 0.5
	if not seat and rule.has("stand_in"):
		shift -= Vector2(InteriorLayout.DIRS[f]) * float(rule["stand_in"])  # (art set back from its front: drawn up to it)
		shift += Vector2(InteriorLayout.DIRS[(f + 3) % 4]) * float(rule.get("stand_along", 0.0))  # (and along it, to the art's middle)
	return {"cell": c, "seat": seat, "face": Vector2i(clampi(c.x, pr.position.x, pr.end.x - 1), clampi(c.y, pr.position.y, pr.end.y - 1)), "shift": shift,
		"ground": shift if ground.x == INF else ground}


## The cell to face while working `station` where the hero stands (the piece in front of him), else `fallback`.
func _station_face(station: String, fallback: Vector2i) -> Vector2i:
	var b := service_building("blacksmith" if station == "smelter" else station)
	if b.is_empty():
		return fallback
	var w := station_stand(b)
	return w["face"] if not w.is_empty() and w["cell"] == cell else fallback


## The hammer at the forge and anvil; nothing in the hands at any other station (owner 2026-12-07).
func _hold_hammer(station: String) -> void:
	if not Crafting.STATION_SKILL.has(station) and station != "smelter":
		return  # (shops and the bank change nothing)
	var smith := station == "blacksmith" or station == "smelter"
	_hold_tool("mace" if smith else "none")  # (no hammer art yet: a mace stands in at the anvil; bare hands at any other station)
	var b := service_building("blacksmith" if smith else station)
	if not b.is_empty() and _work_nudge == Vector2.ZERO:
		var w := station_stand(b)
		if not w.is_empty() and w["cell"] == cell and w.has("shift"):
			_nudge_by(w["shift"], w.get("ground", w["shift"]))


## Draws the hero `sh` map cells off his cell while he works (centred on a bench, on a stool), undone on leaving.
func _nudge_by(sh: Vector2, ground: Vector2 = Vector2(INF, INF)) -> void:
	_work_nudge = Vector2((sh.x - sh.y) * 32.0, (sh.x + sh.y) * 16.0)
	_sprite.position += _work_nudge
	var g := sh if ground.x == INF else ground
	_shadow_nudge = Vector2((g.x - g.y) * 32.0, (g.x + g.y) * 16.0)
	_shift_shadow(_shadow_nudge)


## The shadow goes with the sprite when he is drawn off his cell (owner 2026-12-08: never floating beside it).
func _shift_shadow(d: Vector2) -> void:
	var sh := visual.get_node_or_null("Shadow") as Node2D if visual != null else null
	if sh != null:
		sh.position += d


func _sit_at_station(station: String) -> bool:
	var b := service_building("blacksmith" if station == "smelter" else station)
	if b.is_empty():
		return false
	var w := station_stand(b)
	if w.is_empty() or not bool(w.get("seat", false)) or w["cell"] != cell:
		return false
	if _sat_at == Vector2i(-99999, -99999) and not Npc.seat_taken.has(cell):
		Npc.seat_taken[cell] = self
		_sat_at = cell
		if not _has_sit_pose():
			_drop = Npc.SIT_DROP + 6.0  # (no sitting pose in these sheets: sinks a little, like a tavern patron)
			_sprite.position.y += _drop
	return true


## True when this hero's look has the rendered sitting pose (older cached looks and Flare sheets do not).
func _has_sit_pose() -> bool:
	if _hero3d != null:
		return true
	return _sprite != null and _sprite.sprite_frames != null and _sprite.sprite_frames.has_animation("sit_s")


## At the castle to rent the market stall: a few words with the king on his throne, who stops to hear them.
func _audience_with_king(king: Npc) -> void:
	var talk: Dictionary = Stall.data().get("audience", {})
	var secs := float(Stall.data().get("audience_seconds", 9.0))
	king.rest(secs + 1.0)
	var mine: Array = talk.get("hero", [])
	var his: Array = talk.get("king", [])
	if not mine.is_empty():
		Speech.say(self, String(mine[_rng.randi_range(0, mine.size() - 1)]), Color("fff3c4"), 2.6)
	if not his.is_empty():
		Speech.say(king, String(his[_rng.randi_range(0, his.size() - 1)]), Color("cfe0ff"), 2.8, 3.0)


## The king's word once the hero has paid (spoken as the stop ends; the gold changes hands next).
func _king_answers_after_rent() -> void:
	var king := Stall.king_near(self, cell)
	var done: Array = Stall.data().get("audience", {}).get("king_done", [])
	if king != null and not done.is_empty() and Stall.needs_rent(self):
		Speech.say(king, String(done[_rng.randi_range(0, done.size() - 1)]), Color("cfe0ff"), 2.6)


## Finished at one shop: craft, sell, buy, bank... then on to the next one.
func _finish_stop() -> void:
	var stops: Array = plan.get("stops", [])
	if stops.is_empty():
		_finish_plan()
		return
	var here: String = stops.pop_front()
	var notes: Array[String] = []
	unload_mule()  # (the mule's load to be sold or banked like the rest)
	var stepped := bool(plan.get("stepped", false))  # (made a piece at a time already: _make_step)
	if not stepped:
		ledger = {}
	if here in Crafting.STATIONS:
		bag_context = "craft"
		if not stepped:
			_craft_at(here)
		_flush_item_lines()
	bag_context = "bank" if here == "bank" else "shop"
	if here == "castle":
		_king_answers_after_rent()
	Economy.do_stop(self, here)
	_flush_item_lines()
	bag_context = ""
	notes.append_array(Ledger.describe(ledger))
	if here == "bank" and String(plan.get("loadout", "")) != "":
		var put_on := Loadout.apply(self, String(plan["loadout"]))
		if not put_on.is_empty():
			notes.append("put on %s for %s" % [", ".join(put_on), {"combat": "the fighting", "mining": "the mining", "lumberjacking": "the woodcutting", "fishing": "the fishing", "craft": "the workshop", "explore": "the road"}.get(String(plan["loadout"]), "what comes next")])
	if here in Crafting.STATIONS:
		notes.append_array(Housing.do_workshop(self, here))
	if here == "bank":
		_bag_full_logged = false
		stats["town_visits"] += 1
		memory.last_town_visit = clock
	if not notes.is_empty():
		say("trade", {"shop": _building_label(here), "summary": "; ".join(notes)})
	_stats_updated()
	_end_making()
	plan.erase("stepped")
	# Next stop, if any.
	while not stops.is_empty() and service_building(String(stops[0])).is_empty():  # (none open: locked for the night)
		stops.pop_front()
	if stops.is_empty():
		_finish_plan()
		return
	var door := stop_spot(service_building(String(stops[0])))
	plan["dest"] = door
	plan["node"] = door
	_trip_length = Vector2(door - cell).length()
	if cell == door:
		_begin_work()
	else:
		_travel()


func _next_stop() -> String:
	var stops: Array = plan.get("stops", [])
	return String(stops[0]) if not stops.is_empty() else "town"


## A crafting session at a workshop (in town, or at home). Returns notes for the log.
## Smelts ore first at a forge, then crafts up to max_crafts_per_visit pieces. What
## happened goes into the ledger (see Ledger.describe for the wording).
func _craft_at(station: String) -> void:
	# (No smelting here: ore is only ever smelted one piece at a time, each its own try, at a forge or
	# smelter as piecework: _make_step. Owner 2026-12-08: never a whole bag at once.)
	if not Crafting.wants_to_craft(self):
		return
	for _i in int(Crafting.data().get("max_crafts_per_visit", 6)):
		if Crafting.choose(self, station).is_empty():
			break
		Crafting.craft_one(self, station)


## A crafting session (the Craft slider): materials from the bank or the shop, smelting
## at the forge, a batch of pieces, then the rest sold to the merchant (good pieces wait for a
## trip to the market stall).
func _craft_session(station: String) -> void:
	var stepped := bool(plan.get("stepped", false))
	var outer: Dictionary = plan.get("ledger_outer", ledger) if stepped else ledger
	plan.erase("ledger_outer")
	if not stepped:  # (all at once: only when called outside the piecework)
		ledger = {}
		Crafting.gather_materials(self, station)  # (ore is smelted one piece at a time only: _make_step)
		for _i in int(Crafting.data().get("max_crafts_per_session", 12)):
			if Crafting.choose(self, station).is_empty():
				break
			Crafting.craft_one(self, station)
	Economy.do_stop(self, station)  # sells Crude work and leftovers, mends tools
	stats["craft_sessions"] = int(stats.get("craft_sessions", 0)) + 1
	var summary := Ledger.describe(ledger)
	Ledger.merge(outer, ledger)
	ledger = outer
	say("crafting", {"item": _building_label(station).to_lower(),
		"summary": "; ".join(summary) if not summary.is_empty() else "nothing came of it"})
	_stats_updated()


## Log line for stall sales since the last check.
func _stall_news(sold: Dictionary) -> void:
	if sold.is_empty():
		return
	var parts: Array[String] = []
	var total := 0
	for item: String in sold:
		parts.append(Ledger.count_text(int(sold[item][0]), item))
		total += int(sold[item][1])
	say("stall_sale", {"item": Ledger.join(parts), "value": total})
	_stats_updated()


# --- House (milestone 10) -----------------------------------------------------------

## How much faster resting is at home right now (1 when not at home).
func home_rest_multiplier() -> float:
	return (house.rest_multiplier() if house != null else 1.0) * (2.0 if mod("rest") > 0.0 else 1.0)  # a Hearthstone


## Places the deed from the plan on its plot (an upgrade replaces the old house).
func _build_house() -> void:
	var deed_id := String(plan.get("deed", ""))
	var rect: Rect2i = plan.get("plot", Rect2i())
	var at_land: Rect2i = plan.get("land", Rect2i())
	plot_cache.erase(deed_id)
	if not bag.has(deed_id) or not Housing.site_ok(self, rect, -1, at_land):
		return  # someone (something) got in the way; the brain will find another plot
	if not Land.buy(self, at_land if at_land.has_area() else Land.rect_of(self)):
		return  # can't pay for the land after all; the brain will think again
	skills.use(Housing.deed_skill(Housing.deed(deed_id)), float(plan.get("work", 20.0)), _rng)
	var upgrade := house != null
	var old_name := house.kind_name() if upgrade else ""
	Housing.place(self, deed_id, rect)
	stats["houses_built"] = int(stats.get("houses_built", 0)) + 1
	if upgrade:
		say("house_upgraded", {"item": house.kind_name(), "old": old_name})
	else:
		say("house_built", {"item": house.kind_name(), "biome": WorldGenerator.BIOME_NAMES[_world.generator.biome_at(house.center())]})
	_stats_updated()


## At home: put away what's being kept, craft at home workshops, and rest up.
func _at_home() -> void:
	if house == null:
		return
	var notes: Array[String] = []
	ledger = {}
	for st in house.stations():
		_craft_at(st)
	notes.append_array(Ledger.describe(ledger))
	var stored := Housing.store(self)
	if int(stored["count"]) > 0:
		notes.append("stored %d items" % int(stored["count"]))
	fatigue = 0.0
	_bag_full_logged = false
	stats["home_visits"] = int(stats.get("home_visits", 0)) + 1
	memory.last_home_visit = clock
	var groomed := _groom_horse()
	if groomed != "":
		notes.append(groomed)
	var chore := life.at_home()
	say("home", {"item": house.kind_name().to_lower(), "summary": "; ".join(notes) if not notes.is_empty() else (chore if chore != "" else "put the kettle on")})
	_stats_updated()


## A corpse in a save from before death stopped leaving one: its belongings come straight back.
func return_belongings(items: Dictionary, gold_amount: int, worn: Dictionary) -> void:
	for id: String in items:
		bag.add(id, int(items[id]))
	gold += gold_amount
	var slots: Array = worn.keys()
	slots.sort_custom(func(a: String, b: String) -> bool: return a == "weapon" and b != "weapon")
	for slot: String in slots:  # (the weapon before the off hand; a filled slot's piece goes in the bag)
		var id := String(worn[slot])
		var blocked := slot == "offhand" and Gear.is_two_handed(String(equipment.get("weapon", ""))) and not Gear.needs_quiver(String(equipment.get("weapon", "")))
		if String(equipment.get(slot, "")) == "" and not blocked:
			equipment[slot] = id
		else:
			bag.add(id)
	_stats_updated()


## The player pressed "Return to the boss": walk back (at normal speed) and fight it as
## soon as the hero gets there, without the usual wait. Returns false if there's nothing
## to return to.
func return_to_boss() -> bool:
	if boss_return.is_empty() or not boss_event.is_empty():
		return false
	var slot: Variant = boss_return["slot"]
	if Dungeons.beaten_today(_world.generator.dungeons.defeated_bosses, slot, clock):
		cancel_boss_return()
		return false
	memory.boss_retry.erase(slot)
	returning_to_boss = slot
	say("boss_return", {"monster": boss_return["name"], "place": boss_return["place"]})
	_start(brain.return_to_boss_plan())
	return true


## Gives up on a return trip (the boss is gone, or was beaten meanwhile).
func cancel_boss_return() -> void:
	returning_to_boss = null
	boss_return = {}


# --- Magic gear -----------------------------------------------------------------------

## Magic items the player has chosen to sell (sold at the next town run): id -> true.
var sell_marks: Dictionary = {}
## Stat bonuses from equipped magic gear: "str"/"dex"/"int" -> points.
var gear_stat_bonus: Dictionary = {}


## Recomputes skill and stat bonuses from everything worn.
func _apply_gear_bonuses() -> void:
	skills.bonuses.clear()
	gear_stat_bonus.clear()
	_mods.clear()
	skills.gain_mult = 1.0
	for slot: String in equipment:
		var props := Gear.props(String(equipment[slot]))
		for k: String in props:
			if k.begins_with("skill."):
				var sid := k.get_slice(".", 1)
				skills.bonuses[sid] = float(skills.bonuses.get(sid, 0.0)) + float(props[k])
			elif k in ["str", "dex", "int"]:
				gear_stat_bonus[k] = int(gear_stat_bonus.get(k, 0)) + int(props[k])
			elif k != MagicItems.NAME_KEY and k != MagicItems.MAGIC_KEY and props[k] is int:
				_mods[k] = float(_mods.get(k, 0.0)) + float(props[k])
	for k: String in MEAL_MODS:  # a meal eaten (Cooking): flat bonuses to the max hp / stamina / mana
		if int(meal.get(k, 0)) > 0:
			_mods[MEAL_MODS[k]] = float(_mods.get(MEAL_MODS[k], 0.0)) + float(meal[k])
	skills.gain_mult = 1.0 + mod("xp") / 100.0
	if _weapon_light != null:
		_update_lights()
	_apply_bonuses()
	_stats_updated()


## Player choice from the Bag tab: put on a magic item.
func player_equip(id: String) -> bool:
	if not bag.has(id) or Gear.parse(id).is_empty():
		return false
	equip(id)
	return true


## Player choice from the Bag tab: take off a worn item (it goes back in the bag).
func player_unequip(slot: String) -> bool:
	var id := String(equipment.get(slot, ""))
	if id == "" or (slot == "weapon" and not Gear.is_work_tool(id)):
		return false  # the hero always keeps a weapon in hand (a tool may be put down)
	equipment.erase(slot)
	bag.add(id)
	_apply_gear_bonuses()
	_refresh_look()
	return true


## Player choice from the Bag tab: sell this magic item at the next town run (or not).
func toggle_sell(id: String) -> void:
	if sell_marks.has(id):
		sell_marks.erase(id)
	else:
		sell_marks[id] = true
	_stats_updated()


## A chance at magic loot from a kill (or a chest, with `chance`). Returns the item or "".
func roll_magic_loot(chance: float, source: String) -> String:
	if _rng.randf() >= chance:
		return ""
	var item := MagicItems.roll(_rng, owned_uniques())
	if item == "":
		return ""
	bag.add(item)
	stats["magic_found"] = int(stats.get("magic_found", 0)) + 1
	FoundFlourish.spawn(self, Vector2.ZERO, item, Color("c58cff"), "Magic item!")
	say("magic_find", {"item_id": item, "item": Gear.name_of(item), "bonus": MagicItems.describe(Gear.props(item)), "source": source})
	return item


# --- Strength, Dexterity, Intelligence ---------------------------------------------------

## Trained stats (set at character creation, raised by use).
var attributes: Dictionary = Attributes.defaults()


## A stat including magic gear bonuses.
func stat(key: String) -> int:
	return int(attributes.get(key, 0)) + int(gear_stat_bonus.get(key, 0))


func stat_total() -> int:
	return int(attributes["str"]) + int(attributes["dex"]) + int(attributes["int"])


## Sets the starting stats (character creation); applies their effects.
func set_attributes(values: Dictionary) -> void:
	attributes = Attributes.normalize_start(values)
	_apply_bonuses()
	hp = max_hp


## Stamina (data/hero.json "stamina"): a real pool. Running and exploring drain it, melee swings
## and bow draws cost some, blocking and dodging cost most, resting, town stops and sleep fill it.
## An empty pool stops nothing: below `low_below` the hero just moves at `low_speed`.
static var _stam_cfg: Dictionary = {}
var _stamina := -1.0  # current stamina (-1: full, set on first use)


static func stam_cfg() -> Dictionary:
	if _stam_cfg.is_empty():
		_stam_cfg = (GameData.load_json("res://data/hero.json").get("stamina", {}) as Dictionary)
	return _stam_cfg


func _sc(key: String, default: float) -> float:
	return float(stam_cfg().get(key, default))


## The pool before gear and food: base plus a share per point of Dexterity.
func max_stamina_base() -> float:
	return _sc("base", 20.0) + _sc("per_dex", 1.0) * float(stat("dex"))


## What gear and food add to the pool (`mod("stamina")`): the HUD draws it as the bonus segment.
func stamina_bonus() -> float:
	return maxf(0.0, mod("stamina"))


func max_stamina() -> float:
	return max_stamina_base() + stamina_bonus()


func stamina() -> float:
	if _stamina < 0.0:
		_stamina = max_stamina()
	return minf(_stamina, max_stamina())


func stamina_fraction() -> float:
	return clampf(stamina() / maxf(1.0, max_stamina()), 0.0, 1.0)


## Spends `amount`; true if the pool had all of it. A short pool is emptied and nothing stops
## (the hero only slows down, see `stamina_speed`).
func spend_stamina(amount: float) -> bool:
	var had := stamina() + 0.0001 >= amount
	_stamina = maxf(0.0, stamina() - amount)
	return had


## What a melee swing (swing_cost) or a bow draw (draw_cost) costs, before gear and temperament.
func attack_stamina_cost() -> float:
	var c := stam_cfg()
	var secs := _weapon_seconds()
	var cost := 0.0
	if _weapon_range() > 1 and has_bow():
		cost = float(c.get("draw_base", 10.0)) + float(c.get("draw_per_second", 0.0)) * secs
	else:
		cost = float(c.get("swing_base", 5.0)) + float(c.get("swing_per_second", 0.0)) * secs
	return cost * stamina_cost_scale()


## A blow blocked (`block_cost`) or dodged (`dodge_cost`): the big drains of a fight. A block
## with nothing left in the pool turns nothing aside (false).
func spend_defence(kind: String) -> bool:
	var cost := float(stam_cfg().get(kind + "_cost", 0.0)) * stamina_cost_scale()
	return spend_stamina(cost)


## Gear that "tires less" (the old `stam` effect) and a personality that tires quickly.
func stamina_cost_scale() -> float:
	return maxf(0.4, 1.0 - mod("stam") / 100.0) * (personality.k("rest_need") if personality else 1.0)


## Running: a fight (chasing, closing in), a flight, a challenge. Walking costs nothing.
func hurried() -> bool:
	return int(plan.get("act", -1)) in [Brain.Act.FIGHT, Brain.Act.FLEE, Brain.Act.CHALLENGE]


## Stamina per second while moving (a rider is carried: none).
func move_stamina_rate() -> float:
	if is_mounted() or is_ghost:
		return 0.0
	return _sc("drain_hurry" if hurried() else "drain_walk", 0.0) * stamina_cost_scale()


## Share of the pool that comes back each second in the hero's present state.
func stamina_regen_rate() -> float:
	var r: Dictionary = stam_cfg().get("regen", {})
	if _asleep:
		return float(r.get("sleep", 0.5))
	if state == State.WALKING:
		return float(r.get("walk", 0.0))
	var act := int(plan.get("act", -1))
	if act == Brain.Act.HOME:
		return float(r.get("home", 0.15)) * home_rest_multiplier()
	if act == Brain.Act.REST:
		return float(r.get("rest", 0.08))
	if act == Brain.Act.FIGHT:
		return float(r.get("fight", 0.008))
	if Brain.gather_kind(act) != "" or act == Brain.Act.FISH:
		return float(r.get("gather", 0.004))
	return float(r.get("idle", 0.03))


## One step of stamina: moving drains it, standing and resting fill it. Never starves the hero:
## the pool empties and the hero only slows down (see `stamina_speed`); exhaustion costs no health.
func stamina_step(delta: float, moving: bool) -> void:
	if is_ghost:
		return
	var mx := max_stamina()
	var cur := stamina()
	if moving:
		cur -= move_stamina_rate() * delta
	else:
		cur += stamina_regen_rate() * mx * delta
	_stamina = clampf(cur, 0.0, mx)


## Pace now: full speed, and `low_speed` (60%) once the pool is under `low_below` (5%) of the max.
func stamina_speed() -> float:
	return 1.0 if stamina_fraction() >= _sc("low_below", 0.05) else _sc("low_speed", 0.6)


func max_mana() -> float:
	return base_max_mana() + mod("mp")


func base_max_mana() -> float:
	return float(stat("int"))


## Max hp before gear and food.
func base_max_hp() -> float:
	var sd := Attributes.data()
	return float(sd.get("hp_base", 50)) + float(sd.get("hp_per_str", 0.5)) * stat("str")


## What gear and food add to the max hp / mana (the HUD draws it as the bonus segment).
func hp_bonus() -> float:
	return maxf(0.0, mod("hp"))


func mana_bonus() -> float:
	return maxf(0.0, mod("mp"))


# --- Meals (Cooking): one at a time, a timed flat bonus to the max hp / stamina / mana ---------

const MEAL_MODS := {"hp": "hp", "stamina": "stamina", "mana": "mp"}
## The meal being digested: {id, name, hp, stamina, mana, left, total} (seconds), or {}.
var meal: Dictionary = {}
var _meal_check := 0.0
var _eat_left := 0.0
var last_cook := -1.0e9  # the clock when the hero last cooked a batch


func set_meal(m: Dictionary) -> void:
	meal = m
	_apply_gear_bonuses()


## Counts the meal down by `seconds` (play time, or time away); ends it at zero.
func meal_pass(seconds: float) -> void:
	if meal.is_empty():
		return
	meal["left"] = float(meal["left"]) - seconds
	if float(meal["left"]) <= 0.0:
		meal = {}
		_apply_gear_bonuses()


## Every few seconds: eat a dish from the bag if there is no meal (or a much better one), unless
## the hero is in a fight or fleeing. Eating takes a moment (an activity hint and a line).
func _meal_step(delta: float) -> void:
	meal_pass(delta)
	if _eat_left > 0.0:
		_eat_left -= delta
		return
	_meal_check -= delta
	if _meal_check > 0.0:
		return
	_meal_check = 4.0
	if is_ghost or hp <= 0.0 or _asleep:
		return
	var act := int(plan.get("act", -1))
	if act in [Brain.Act.FIGHT, Brain.Act.FLEE, Brain.Act.GHOST, Brain.Act.HEAL, Brain.Act.CHALLENGE, Brain.Act.BOSS_WAIT]:
		return
	var id := Cooking.meal_to_eat(self)
	if id == "" or not Cooking.eat(self, id):
		return
	_eat_left = float(Cooking.data().get("eat_seconds", 2.5))
	Speech.say(self, "Time for a bite: %s." % Inventory.item_name(id).to_lower(), Color("ffe9b0"), 2.2)
	say("life", {"text": "%s ate %s (%s)." % [hero_name, Inventory.item_name(id).to_lower(), Cooking.describe(meal)]})


func mana() -> float:
	if _mana < 0.0:
		_mana = max_mana()
	return minf(_mana, max_mana())


# --- Magic: mana, spells, special attacks, teleporting -------------------------------------------

var _mana := -1.0  # current mana (-1: full, set on first use)
var tp_day := -1  # game day of the teleports used so far
var tp_used := 0
var bookmarks: Array = []  # [{name, cell: [x, y]}]: places the hero can teleport to
var _special_cd := 0.0
var _casting: Dictionary = {}  # a spell being spoken: {id, target, left}


## Seconds until the spell being spoken leaves his hands; -1: he speaks none.
func cast_left() -> float:
	if not _casting.is_empty():
		return maxf(float(_casting["left"]), 0.0)
	if jumping and _jump_cast:
		return 1.0  # (as long as the ground there takes)
	if state == State.WORKING and bool(plan.get("cast_started", false)):
		return maxf(_work_left, 0.0)
	return -1.0
var _meditate_acc := 0.0
var _pending: Array = []  # spells and special attacks in flight: {t, hits: [{m, dmg, stun}]}
## A wrestler's hold or takedown braces the hero: blows land at GUARD_DAMAGE for a few seconds.
var _guard_left := 0.0
const GUARD_DAMAGE := 0.5


## Mana comes back by a share of the maximum every second, faster with Meditation, which
## has a chance to rise every second it does.
func _regen_mana(delta: float) -> void:
	var mx := max_mana()
	if _mana < 0.0:
		_mana = mx
	if _mana >= mx or is_ghost:
		return
	var sd := Spells.data()
	var rate := mx * float(sd["mana_regen_per_second"]) * (1.0 + float(sd["meditation_bonus"]) * skills.value("meditation") / 100.0) * (1.0 + mod("mpregen") / 100.0)
	_mana = minf(mx, _mana + rate * delta)
	_meditate_acc += delta
	if _meditate_acc >= 1.0:
		skills.use("meditation", _meditate_acc, _rng)
		_meditate_acc = 0.0


func _tick_pending(delta: float) -> void:
	if _special_cd > 0.0:
		_special_cd -= delta
	var i := 0
	while i < _pending.size():
		var p: Dictionary = _pending[i]
		p["t"] = float(p["t"]) - delta
		if float(p["t"]) > 0.0:
			i += 1
			continue
		_pending.remove_at(i)
		for h: Dictionary in p["hits"]:
			var m: Monster = h["m"]
			if not is_instance_valid(m) or not m.is_alive():
				continue
			if int(h["dmg"]) > 0:
				m.take_hit(self, int(h["dmg"]))
			if m.is_alive() and float(h.get("stun", 0.0)) > 0.0:
				m.stun(float(h["stun"]))
			if m.is_alive() and float(h.get("disarm", 0.0)) > 0.0:
				m.disarm(float(h["disarm"]))
			if m.is_alive() and h.has("dot"):
				m.dot(float(h["dot"][0]), float(h["dot"][1]), String(h["dot"][2]))
			if m.is_alive() and h.has("slow"):
				m.slow(float(h["slow"][0]), float(h["slow"][1]))
			if not m.is_alive():
				_on_kill(m)
	if not _pending.is_empty():
		_stats_updated()


func _foes_near(c: Vector2i, radius: float) -> Array[Monster]:
	if spawner == null:
		return []
	return spawner.monsters_near(c, radius)


## The spell to cast at `target` now ("" for none): the strongest it has the Magery and mana
## for that won't overkill, and only if it beats the weapon.
func _spell_for(target: Monster) -> String:
	if not has_spellbook():
		return ""
	var magery := skills.value("magery")
	var intel := float(stat("int"))
	var extra := _foes_near(target.cell, 4.0).size() - 1
	var book := spell_bonus()
	var mp := mana() / maxf(0.1, 1.0 - float(book["mana"]))
	var self_spell := _self_spell(magery, mp, target)  # a heal, the bubble
	if self_spell != "":
		return self_spell
	var special := _best_area_or_dot(magery, intel, mp, target)  # a cloud, a nova, a lash, a wave of ice
	if special != "":
		return special
	# A spellbook makes spells cheaper (so more of them are affordable) and harder-hitting.
	var id := Spells.choose(magery, intel, mana() / maxf(0.1, 1.0 - float(book["mana"])), target.hp, maxi(0, extra), known_spells)
	if id == "":
		# Every spell would overkill (the foe is nearly dead): a caster finishes it with the
		# cheapest spell anyway, rather than putting the book down to wrestle.
		return Spells.cheapest(magery, mana() / maxf(0.1, 1.0 - float(book["mana"])), known_spells) if is_caster() else ""
	var wd: Array = weapon_def().get("damage", [1, 4])
	var weapon_avg := (float(wd[0]) + float(wd[1])) / 2.0
	var total := Spells.average_damage(id, magery, intel) * (1.0 + float(book["dmg"])) * float(mini(Spells.targets(id), 1 + maxi(0, extra)))
	return id if total >= weapon_avg * 0.8 or is_caster() else ""


## Starts a cast: the words are spoken aloud (the cast takes longer for low Arcane Lore) and the spell goes off when they are done.
func _begin_cast(id: String, target: Monster) -> void:
	var s := Spells.spell(id)
	var book := spell_bonus()
	# Fizzling (data/spells.json `fizzle`): decided as the words begin, from the hero's own RNG.
	var fz := Spells.fizzle_chance(id, skills.value("magery"))
	_cast_fizzled = fizzle_force == 1 or (fizzle_force < 0 and _rng.randf() < fz)
	var spend := 1.0 if not _cast_fizzled else Spells.fizzle_mana_share()
	_mana = mana() - Spells.mana_cost(id, skills.value("magery")) * (1.0 - float(book["mana"])) * spend
	var secs := Spells.cast_seconds(id, skills.value("arcane_lore")) * (1.0 - float(book["cast"]))
	_casting = {"id": id, "target": target, "left": secs}
	CombatFx.charge(id, secs)
	skills.use("arcane_lore", secs, _rng)
	Speech.say(self, String(s["words"]), Color(String(s["color"])).lightened(0.45), secs)


## A healing spell cast on the spot (Act.HEAL): the words are spoken for the whole cast, the fizzle
## is rolled now like any cast, and the outcome (the heal, or *fizzled*) comes when the words end.
func _begin_heal_cast() -> void:
	var id := String(plan.get("spell", ""))
	if id == "" or Spells.spell(id).is_empty() or mana() < Spells.mana_cost(id, skills.value("magery")):
		return  # (no spell, or no mana left: the end of the plan bandages instead)
	var fz := Spells.fizzle_chance(id, skills.value("magery"))
	_cast_fizzled = fizzle_force == 1 or (fizzle_force < 0 and _rng.randf() < fz)
	var spend := Spells.fizzle_mana_share() if _cast_fizzled else 1.0
	_mana = mana() - Spells.mana_cost(id, skills.value("magery")) * spend
	plan["cast_started"] = true
	CombatFx.charge(id, float(plan.get("work", 1.2)))
	Speech.say(self, String(Spells.spell(id).get("words", "")), Color("bfffc0"), float(plan.get("work", 1.2)))


var _cast_fizzled := false  # the cast now being spoken will fizzle (set by _begin_cast, used by _cast)
var fizzle_force := -1  # tests: 0 never fizzle, 1 always, -1 by chance


## The cast fizzles: no effect, a grey word and a puff of black smoke; Magery still trains.
func _fizzle(id: String) -> void:
	stats["spells_cast"] = int(stats.get("spells_cast", 0)) + 1
	stats["spells_fizzled"] = int(stats.get("spells_fizzled", 0)) + 1
	skills.use("magery", Spells.cast_seconds(id, skills.value("arcane_lore")), _rng)
	Speech.say(self, "*fizzled*", Color("a8a8a8"), 0.4, 0.0, 14)
	SpellFx.spawn(_world, "smoke_puff", position, [], Color("2a2a2a"))
	say("fizzle", {"spell": String(Spells.spell(id).get("name", id))})
	_stats_updated()


func _cast(id: String, target: Monster) -> void:
	var s := Spells.spell(id)
	if s.is_empty():
		return  # (a spell that is out of the game, from an older plan)
	if _cast_fizzled:
		_cast_fizzled = false
		_fizzle(id)
		return
	if Spells.kind_of(id) != "damage":
		stats["spells_cast"] = int(stats.get("spells_cast", 0)) + 1
		skills.use("magery", Spells.cast_seconds(id, skills.value("arcane_lore")), _rng)
		_cast_special(id, target)
		FloatingText.spawn(_world, position, String(s["name"]), Color(String(s.get("color", "ffffff"))).lightened(0.3))
		_stats_updated()
		return
	stats["spells_cast"] = int(stats.get("spells_cast", 0)) + 1
	var magery := skills.value("magery")
	skills.use("magery", Spells.cast_seconds(id, skills.value("arcane_lore")), _rng)
	var victims: Array[Monster] = [target]
	var want := Spells.targets(id)
	var from := target
	while victims.size() < want:  # chain lightning leaps to the nearest foe not yet hit
		var nxt: Monster = null
		var nd := 4.5
		for m in _foes_near(from.cell, 4.5):
			if m in victims:
				continue
			var d := Vector2(m.cell - from.cell).length()
			if d < nd:
				nd = d
				nxt = m
		if nxt == null:
			break
		victims.append(nxt)
		from = nxt
	var r := Spells.damage_range(id, magery, float(stat("int")))
	var boost := 1.0 + float(spell_bonus()["dmg"])  # the spellbook
	r = [float(r[0]) * boost, float(r[1]) * boost]
	var hits: Array = []
	var spots: Array = []
	for m in victims:
		hits.append({"m": m, "dmg": roundi(_rng.randf_range(float(r[0]), float(r[1])))})
		spots.append(m.position)
	var kind := String(s["fx"])
	SpellFx.spawn(_world, kind, position, spots, Color(String(s["color"])))
	_pending.append({"t": Spells.flight(kind, Vector2(target.cell - cell).length()), "hits": hits})
	FloatingText.spawn(_world, position, String(s["name"]), Color(String(s["color"])).lightened(0.3))
	_stats_updated()


## The special attack to use against `target`, or {}.
func _special_for(target: Monster) -> Dictionary:
	if _special_cd > 0.0:
		return {}
	var skill_id := String(weapon_def().get("skill", "wrestling"))
	var near1 := _foes_near(target.cell, 1.5).size()
	var near2 := _foes_near(target.cell, 2.5).size()
	var me := fighter()
	var dmg: Array = me["damage"]
	var normal := (float(dmg[0]) + float(dmg[1])) / 2.0
	return Specials.choose(skill_id, skills.value(skill_id), 1.0 - fatigue, {1: maxi(1, near1), 2: maxi(1, near2)}, target.hp, normal)


func _do_special(m: Dictionary, target: Monster) -> void:
	var skill_id := String(weapon_def().get("skill", "wrestling"))
	fatigue = minf(1.0, fatigue + float(m["stamina"]))
	_special_cd = float(Specials.data()["cooldown_seconds"])
	var seconds := _weapon_seconds()
	skills.use(skill_id, seconds * 2.0, _rng)
	skills.use("tactics", seconds, _rng)
	var radius := float(int(m.get("aoe", 0))) + 0.5
	var centre := target.cell if String(m["fx"]) == "rain" else cell
	var victims: Array[Monster] = [target]
	if radius > 0.5:
		for f in _foes_near(centre, radius + (1.0 if centre == cell else 0.0)):
			if f != target:
				victims.append(f)
	var me := fighter()
	var hits: Array = []
	var spots: Array = []
	for v in victims:
		var foe := v.fighter()
		var total := 0
		for _b in int(m.get("hits", 1)):
			if _rng.randf() < Combat.hit_chance(float(me["weapon_skill"]), float(foe["defense"])):
				var raw := Combat.roll_damage(me["damage"], float(me["tactics"]), _rng) * float(m["mult"])
				total += Combat.mitigate(raw, float(foe["defense"]), float(foe["armor"]) * (1.0 - float(m.get("pierce", 0.0))))
		hits.append({"m": v, "dmg": total, "stun": float(m.get("stun", 0.0)), "disarm": float(m.get("disarm", 0.0))})
		spots.append(v.position)
	if float(m.get("guard", 0.0)) > 0.0:
		_guard_left = maxf(_guard_left, float(m["guard"]))  # braced: blows land softer
	MoveFx.spawn(_world, String(m["fx"]), position, spots, Color(String(m["color"])), int(m.get("hits", 1)))
	FloatingText.spawn(_world, position, String(m["name"]), Color(String(m["color"])).lightened(0.2))
	_pending.append({"t": 0.3 if String(m["fx"]) in ["arrows", "rain", "flurry", "dragon"] else 0.15, "hits": hits})


## A bow in hand that can shoot (with its quiver): the only way to hunt animals that run away.
func has_bow() -> bool:
	return Gear.needs_quiver(String(equipment.get("weapon", ""))) and _weapon_range() > 1


func _weapon_range() -> int:
	return maxi(1, int(weapon_def().get("range", 1)))


# --- Teleporting ---

func teleports_left() -> int:
	var day := floori(clock / float(Spells.data()["day_seconds"]))
	if day != tp_day:
		tp_day = day
		tp_used = 0
	return maxi(0, Spells.teleports_per_day(skills.value("magery")) + int(mod("teleports")) - tp_used)


func can_teleport() -> bool:
	var m := skills.value("magery")
	return not is_ghost and has_spellbook() and not in_dungeon() and Spells.can_teleport_at(m) and teleports_left() > 0 and mana() >= Spells.teleport_mana(m)


## Where the hero can teleport to: the town, plus bookmarks.
## Where a far jump may come next, soonest first (JumpWarmer prepares them in the background): the far
## waystone of the current plan, the Teleport marks, then where a fall would respawn. Raw cells, no
## walkability lookups (asking about far ground is what stalls).
func jump_targets() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	if _world == null or is_ghost or in_dungeon() or jumping:
		return out
	var respawn_first := hp < max_hp * 0.5 or int(plan.get("act", -1)) == Brain.Act.FIGHT  # (a fall is likelier: its spot first)
	var respawn: Array[Vector2i] = []
	var town0 := _world.generator.town
	if town0 != null:
		respawn.append(town0.spawn_cell)
	if house != null:
		respawn.append(house.door_front())
	if respawn_first:
		out.append_array(respawn)
	if plan.has("waystone") and not bool(plan.get("waystone_used", false)):
		out.append((plan["waystone"]["to"] as Vector2i) + Vector2i(0, 1))
	if has_spellbook() and Spells.can_teleport_at(skills.value("magery")):
		for mk: Dictionary in teleport_marks():
			out.append(mk["cell"])
	if not respawn_first:
		out.append_array(respawn)
	var far: Array[Vector2i] = []
	for c in out:
		if Vector2(c - cell).length() > JUMP_FAR_TILES and not far.has(c):
			far.append(c)
	return far


func teleport_marks() -> Array:
	var marks: Array = []
	var town := _world.generator.town
	if town != null:
		marks.append({"name": "town", "cell": town.spawn_cell})
	for b: Dictionary in bookmarks:
		marks.append({"name": String(b["name"]), "cell": Vector2i(int(b["cell"][0]), int(b["cell"][1]))})
	return marks


func add_bookmark(bname: String, at: Vector2i) -> void:
	for b: Dictionary in bookmarks:
		if String(b["name"]) == bname:
			b["cell"] = [at.x, at.y]
			return
	bookmarks.append({"name": bname, "cell": [at.x, at.y]})
	while bookmarks.size() > int(Spells.teleport_def()["max_bookmarks"]):
		bookmarks.remove_at(0)


func remove_bookmark(bname: String) -> void:
	for i in bookmarks.size():
		if String(bookmarks[i]["name"]) == bname:
			bookmarks.remove_at(i)
			return


## A long trip ahead? Teleport to the town or bookmark nearest the destination, if it
## saves enough walking and there are teleports and mana left today.
func _try_teleport_for(dest: Vector2i) -> bool:
	return false  # Teleport is a short blink now (see _blink): no jumps to town or bookmarks
	if not can_teleport() or Dungeons.is_dungeon(dest):
		return false
	var walk := Vector2(dest - cell).length()
	var best: Dictionary = {}
	var best_d := walk
	for mk: Dictionary in teleport_marks():
		var d := Vector2(dest - (mk["cell"] as Vector2i)).length()
		if d < best_d:
			best_d = d
			best = mk
	if best.is_empty() or walk - best_d < float(Spells.teleport_def()["min_saving_tiles"]) or not _world.is_walkable(best["cell"]):
		return false
	return teleport_to_mark(best)


## True when a far jump to `to` may start now: the ground there is prepared (or the jump is near, or
## there is no warmer: sims). Otherwise it asks for that goal to be prepared first and says no; the
## caller carries on with what it was doing and asks again later.
func _jump_ok(to: Vector2i) -> bool:
	if not jump_gate.is_valid() or Vector2(to - cell).length() <= JUMP_FAR_TILES:
		return true
	if jump_warm.is_valid() and bool(jump_warm.call(to)):
		return true
	if jump_want.is_valid():
		jump_want.call(to)
	return false


## Casts Teleport to a mark; false when its ground is not prepared yet (`force`: a jump the player
## ordered, which channels until it is).
func teleport_to_mark(mk: Dictionary, force := false) -> bool:
	if not force and not _jump_ok(mk["cell"]):
		return false
	var magery := skills.value("magery")
	var town := _world.generator.town
	if town == null or not town.contains(cell):
		add_bookmark("Last spot", cell)  # to come back to
	_mana = mana() - Spells.teleport_mana(magery)
	tp_used += 1
	skills.use("magery", float(Spells.teleport_def()["cast_seconds"]), _rng)
	Speech.say(self, String(Spells.teleport_def()["words"]), Color("bfe3ff"), float(Spells.teleport_def().get("jump_cast_seconds", 0.5)))
	SpellFx.spawn(_world, "flash", position, [], Color("9ad0ff"))
	jump_to(mk["cell"], func() -> void:
		SpellFx.spawn(_world, "flash", position, [], Color("9ad0ff"))
		say("magic", {"text": "%s casts Blink to %s. (%d left today)" % [hero_name, mk["name"], teleports_left()]})
		_stats_updated()
		if _jump_late and not plan.is_empty() and not is_ghost:
			if cell == plan.get("dest", Vector2i(-99999, 0)):
				_begin_work()
			else:
				_travel(), 0, float(Spells.teleport_def().get("jump_cast_seconds", 0.5)), Color("9ad0ff"))
	return true


## How fast work and travel tire this hero: nimble (high Dexterity) heroes last longer.
func stamina_drain() -> float:
	var ref := float(Attributes.data().get("fatigue_dex_ref", 30))
	return clampf((ref + 20.0) / (float(stat("dex")) + 20.0), 0.35, 1.6) * maxf(0.4, 1.0 - mod("stam") / 100.0)


## Each use of a skill may raise the stats it leans on (UO style), +1 at a time.
func _on_skill_used(id: String, seconds: float) -> void:
	var shares := Attributes.shares(id)
	for k: String in shares:
		if _rng.randf() < Attributes.gain_chance(int(attributes[k]), float(shares[k]), seconds, stat_total()):
			attributes[k] = int(attributes[k]) + 1
			_apply_bonuses()
			stats_changed.emit()
			if not skills.quiet:
				work_message.emit("Your %s has increased by 1. It is now %d." % [Attributes.NAMES[k], int(attributes[k])])
			if int(attributes[k]) % 10 == 0:
				say("stat_up", {"stat": Attributes.NAMES[k], "value": int(attributes[k])})


# --- Gathering tools --------------------------------------------------------------------

## Does the hero have the tool for `kind` ("mining" needs a pickaxe, "lumberjacking" a
## hatchet, carried or wielded)?
## Records a trade event (made, sold, smelted, banked...) in the ledger; see Ledger.
func note(cat: String, item: String, n: int, gold: int = 0, verb: String = "") -> void:
	Ledger.add(ledger, cat, item, n, gold, verb)
	if not away.is_empty():
		Ledger.add(away["ledger"], cat, item, n, gold, verb)  # stops reset the ledger; this keeps it all


## The plain tool of a kind of work, and the equipment slot that holds it (the slot of "pickaxe" is "pickaxe", ...).
const TOOL_FOR := {"mining": "pickaxe", "fishing": "fishing_rod", "lumberjacking": "woodaxe", "smithing": "smith_hammer", "farming": "sickle"}
const TOOL_SLOTS: Array[String] = ["pickaxe", "fishing_rod", "woodaxe", "hammer", "sickle"]


## The tool in use for a kind of gathering (a pickaxe, rod or woodaxe, or a battle_axe id), or "".
func tool_id(kind: String) -> String:
	var plain: String = TOOL_FOR.get(kind, "")
	if plain != "":
		var worn := String(equipment.get(String(Gear.parse(plain)["slot"]), ""))
		if worn != "":
			return worn  # in its slot (a unique one too: Pickaxe of Deep Veins, Angler's Rod)
		if bag.has(plain):
			return plain
		if kind != "lumberjacking":
			return ""
	if Gear.weapon_base(String(equipment.get("weapon", ""))) == "battle_axe":
		return String(equipment["weapon"])
	for id: String in bag.items:
		if Gear.weapon_base(id) == "battle_axe":
			return id
	return ""


static func tool_uses_max() -> int:
	return int(Gathering.data().get("tool_uses", 150))


## Uses left on the tool in use (0 without one).
func tool_uses_left(kind: String) -> int:
	if tool_id(kind) == "":
		return 0
	return int(tool_wear.get(kind, tool_uses_max()))


## One swing's wear; at zero the tool breaks and is gone.
func _wear_tool(kind: String) -> void:
	var id := tool_id(kind)
	if id == "" or Gear.is_unique(id):
		return  # (a unique tool never wears out)
	var left := tool_uses_left(kind) - 1
	if left > 0:
		tool_wear[kind] = left
		return
	tool_wear.erase(kind)
	var slot := String(Gear.parse(id).get("slot", ""))
	if slot != "" and String(equipment.get(slot, "")) == id:
		if slot == "weapon":
			equipment["weapon"] = ""
		else:
			equipment.erase(slot)
		_apply_gear_bonuses()
		_refresh_look()
	else:
		bag.remove(id, 1)
	stats["tools_broken"] = int(stats.get("tools_broken", 0)) + 1
	note("broke", Inventory.item_name(id), 1)
	say("tool_broke", {"item": Inventory.item_name(id)})
	work_message.emit("Your %s broke!" % Inventory.item_name(id))


func has_tool(kind: String) -> bool:
	if kind == Foraging.KIND:
		return true  # (plants are picked by hand)
	if tool_id(kind) != "":
		return true
	if kind != "lumberjacking":
		return false
	if Gear.weapon_base(String(equipment.get("weapon", ""))) == "battle_axe":
		return true
	for id: String in bag.items:
		if Gear.weapon_base(id) == "battle_axe":
			return true
	return false


## The hero standing, facing the viewer (for the paperdoll): a second 3D figure, drawn again only when their look changes.
var _portrait: Hero3DSprite
var _portrait_look := ""


func portrait_texture() -> Texture2D:
	if DisplayServer.get_name() == "headless" or not is_inside_tree():
		return null
	if _portrait == null:
		_portrait = Hero3DSprite.new()
		_portrait.visible = false
		add_child(_portrait)
		_portrait.set_resolution(1024)
	var look := str([female, equipment, hair_style, skin_color, hair_color])
	if look != _portrait_look:
		_portrait_look = look
		_portrait.apply_look(female, equipment, hair_style, skin_color, hair_color)
		_portrait.draw_still()
	return _portrait._viewport.get_texture()


# --- Fishing line -----------------------------------------------------------------------

func _drop_line() -> void:
	if _fishing_line != null and is_instance_valid(_fishing_line):
		_fishing_line.queue_free()
	_fishing_line = null
	_end_fishing_show()
	_strike_left = 0.0
	_fish_cast = null
	_cast_pause = 0.0


## Where the float lands: two or three cells out before him, in the most open water there; the cell he fishes when there is none.
func _open_water(node: Vector2i) -> Vector2i:
	var ahead := Vector2(node - cell).normalized()
	var best := node
	var most := 0.0
	for dy in range(-3, 4):
		for dx in range(-3, 4):
			var by := Vector2(dx, dy)
			var turned := by.normalized().dot(ahead)
			if by.length() < 1.9 or by.length() > 3.2 or turned < 0.7:
				continue
			var score := by.length() * 0.5 + turned * 4.0
			for ny in range(-1, 2):
				for nx in range(-1, 2):
					score += 1.0 if _world.tile_cached(cell + Vector2i(dx + nx, dy + ny)) == WorldGenerator.Tile.WATER else -3.0
			if score > most:
				most = score
				best = cell + Vector2i(dx, dy)
	return best


## A bite or catch at the end of a swing: the bobber dips and the hero strikes.
func _line_bite(caught: bool) -> void:
	if _fishing_line == null or not is_instance_valid(_fishing_line):
		return
	_fishing_line.bite(caught)
	if caught:
		_work_anim = "fish_hoist" if _held_tool == "fishing_rod" else "cast"  # the strike: the hoist
		_strike_left = 0.6


## The line exists while a rod is in hand ("carried" when not casting); its tip follows the rod every frame.
func _make_line(water_offset: Vector2) -> void:
	if visual == null or not is_instance_valid(visual):
		return
	_fishing_line = FishingLine.new()
	visual.add_child(_fishing_line)
	_fishing_line.setup(water_offset, _rod_tip)
	_fishing_line.set_state("carried")


var rod_at := Vector2.INF  # where the rod ends in the 3D view, from his feet (ActorLayer); INF: the 2D view asks its own picture


func _rod_tip() -> Vector2:
	if rod_at != Vector2.INF:
		return rod_at
	var live := _hero3d.held_point(true, true) if _hero3d != null else FishingShow.rod_tip_of(_sprite, female)
	if live != Vector2.INF:
		return live
	return FishingShow.rod_tip(_facing, "cast" if state == State.WORKING and _work_anim in ["cast", "fish_hoist"] else "stance")


## Drives the fishing presentation (line state, idle behaviours, fight shake) from the cast's phase.
## Nothing happens without a visual (offline and headless catch-up).
func _fishing_fx_step(delta: float) -> void:
	_fish_move_cd = maxf(0.0, _fish_move_cd - delta)
	if visual == null or not is_instance_valid(visual) or not away.is_empty():  # (no nodes while catching up)
		return
	var fishing := state == State.WORKING and _fish_cast != null and int(plan.get("act", -1)) == Brain.Act.FISH
	if _held_tool != "fishing_rod" and not fishing:
		if _fishing_line != null:
			_drop_line()
		return
	if _fishing_line == null or not is_instance_valid(_fishing_line):
		_make_line(Vector2(0, 40))
		if _fishing_line == null:
			return
	if not fishing:
		_end_fishing_show()
		_fishing_line.set_state("carried")
		return
	var phase := fish_phase
	_fishing_line.set_state(phase if not _throws() and phase in ["waiting", "nibble", "fighting", "caught"] else "carried")
	if _fish_show == null or not is_instance_valid(_fish_show):
		_fish_show = FishingShow.new()
		_fish_show.auto_step = false
		_fish_show.speaker = self
		_fish_show.rng.seed = hash([plan.get("node", Vector2i.ZERO), int(clock)])
		visual.add_child(_fish_show)
		_fish_show.behaviour_started.connect(_on_fish_behaviour)
		_fish_show.behaviour_ended.connect(_on_fish_behaviour_end)
		_fish_show.request_move_spot.connect(_on_fish_move_spot)
	_fish_show.ctx["caught"] = int(stats.get("fish_caught", 0))
	_fish_show.step(delta, phase)
	if _strike_left <= 0.0 and (_work_anim == "stance" or _work_anim.begins_with("fish_")):  # the angler's pose follows the phase
		_work_anim = {"nibble": "fish_nibble", "fighting": "fish_fight"}.get(phase, "fish_wait")
	if phase == "fighting":
		_fishing_line.set_reel(_fish_cast.fight_progress())
		_fishing_line.set_strain(_fish_show.strain)
	_apply_fish_wobble(_fish_show.wobble(clock) if _fish_show.strain > 0.0 else Vector2.ZERO)


func _apply_fish_wobble(w: Vector2) -> void:
	if _sprite != null:
		_sprite.position += w - _fish_wobble
	_fish_wobble = w


func _end_fishing_show() -> void:
	_apply_fish_wobble(Vector2.ZERO)
	if _fish_show != null and is_instance_valid(_fish_show):
		_fish_show.queue_free()
	_fish_show = null


func _on_fish_behaviour(b: Dictionary) -> void:
	if _strike_left <= 0.0:
		_work_anim = String(b.get("anim", "stance"))


func _on_fish_behaviour_end(_id: String, _interrupted: bool) -> void:
	if _strike_left <= 0.0:
		_work_anim = "stance"


## "Move spot": ends the session at a spot that has another fishable water cell near, which the brain then picks
## (the old spot rests for a minute); not again for three minutes.
func _on_fish_move_spot() -> void:
	if _fish_move_cd > 0.0 or plan.is_empty() or not plan.has("node"):
		return
	var here: Vector2i = plan["node"]
	for f: Dictionary in memory.find_nodes(WorldGenerator.Tile.WATER, cell, 12.0, clock, _rng, 0.0, 8):
		var n: Vector2i = f["node"]
		if n == here or Vector2(n - here).length() < 2.0 or not _world.resources.available(n, clock):
			continue
		if not Fishing.can_fish(Fishing.water_kind(_world.generator, n), on_boat):
			continue
		_fish_move_cd = 180.0
		memory.blacklist(here, clock, 60.0)
		_work_left = 0.01
		return


## The catch moment: banner, name and weight, the fish leaping out of the water.
func _show_catch(id: String) -> void:
	if visual == null or not is_instance_valid(visual) or get_parent() == null or not away.is_empty():
		return
	var rarity := "treasure" if Fishing.is_treasure(id) else String(Fishing.fish_def(id).get("rarity", "normal"))
	var def := Fishing.fish_def(id)
	var kg := float(def.get("weight", 0.0)) * (0.7 + 0.15 * float(int(fish_log.get(id, 0)) % 5))
	_new_banner().play(id, position, rarity, {"name": Inventory.item_name(id), "weight_kg": kg, "water_offset": _fish_water_offset()})


func _show_escape() -> void:
	if visual == null or not is_instance_valid(visual) or get_parent() == null or not away.is_empty():
		return
	var b := _new_banner()
	b.position = position
	b.z_index = 90
	b.play_escape(_fish_water_offset())


func _fish_water_offset() -> Vector2:
	if _fishing_line != null and is_instance_valid(_fishing_line):
		return _fishing_line.bobber_pos()
	return Vector2(0, 40)


func _new_banner() -> CatchBanner:
	if catch_banner != null and is_instance_valid(catch_banner):
		catch_banner.queue_free()
	catch_banner = CatchBanner.new()
	get_parent().add_child(catch_banner)
	catch_banner.finished.connect(catch_banner.queue_free)
	return catch_banner


# --- Item popups --------------------------------------------------------------------------

## Items coming into or leaving the bag are collected here and shown a few at a time
## as small floating pictures above the hero's head (see ItemPopup).
## (Items going between the bag and the hands or body, equipping and unequipping, show no popup.)
var quiet_bag := 0


func _on_bag_changed(id: String, delta: int) -> void:
	if ItemPopup.enabled and quiet_bag == 0:
		var key := bag_context + "|" + id
		_popup_pending[key] = int(_popup_pending.get(key, 0)) + delta


## What the bag changes are part of, for the wording: "" (out and about), "shop", "bank",
## "craft" or "smelt".
var bag_context := ""


func _popups_step(delta: float) -> void:
	if not ItemPopup.enabled:
		return
	if clock < 1.0 or FloatingText.muted:  # (loading a game, or catching up on time away)
		_popup_pending.clear()
		_wealth_seen = gold + bank_gold
		return
	var wealth := gold + bank_gold  # moving coins to the bank isn't spending them
	if _wealth_seen < 0:
		_wealth_seen = wealth
	elif wealth != _wealth_seen:
		var gk := bag_context + "|gold"
		_popup_pending[gk] = int(_popup_pending.get(gk, 0)) + wealth - _wealth_seen
		_wealth_seen = wealth
	_popup_timer -= delta
	if _popup_timer > 0.0 or _popup_pending.is_empty():
		return
	_popup_timer = 1.2
	_flush_item_lines(4)


## Turns the bag changes collected so far into feed lines (the biggest `most` of them; a flood,
## such as a bank run, is cut down to its biggest few).
func _flush_item_lines(most: int = 6) -> void:
	if _popup_pending.is_empty():
		return
	var keys: Array = _popup_pending.keys()
	keys.sort_custom(func(a: String, b: String) -> bool: return absi(int(_popup_pending[a])) > absi(int(_popup_pending[b])))
	var shown := 0
	for key: String in keys:
		var d := int(_popup_pending[key])
		_popup_pending.erase(key)
		if d == 0 or shown >= most:
			continue
		shown += 1
		var ctx := key.get_slice("|", 0)
		var id := key.get_slice("|", 1)
		item_message.emit(_item_line(ctx, id, d), ItemColors.of(id))


## "+4 Copper Ore", "Sold 3 Logs", "Bought Torch", "Banked 12 Iron Ore", "Smelted 10 Copper Ore"...
static func _item_line(ctx: String, id: String, d: int) -> String:
	var n := absi(d)
	var name := "gold" if id == "gold" else (Gear.name_of(id) if Gear.is_gear(id) else Inventory.item_name(id))
	var what := ("%d %s" % [n, name]) if n > 1 or id == "gold" else name
	if id == "gold":
		return ("+%d gold" % n) if d > 0 else ("-%d gold" % n)
	match ctx:
		"shop":
			return ("Bought " if d > 0 else "Sold ") + what
		"bank":
			return ("Took " if d > 0 else "Banked ") + what
		"craft":
			return ("Made " if d > 0 else "Used ") + what
		"smelt":
			return ("+%s" % what) if d > 0 else ("Smelted " + what)
		"mule":
			return ("Took from the mule: " if d > 0 else "Loaded on the mule: ") + what
	if ctx == "drop":
		return "Dropped " + what
	return ("+%s" % what) if d > 0 else ("-%s" % what)


# --- Quests ----------------------------------------------------------------------------------

## The player takes on an offered quest.
func accept_quest(id: String) -> void:
	if quests.accept(id):
		Quests.on_accept(self, quests.get_quest(id))
		_stats_updated()


## A quest action at the spot the hero has reached: searching, handing something over...
## The hero stops for `seconds` (with `anim`) and Quests.finish_action settles it.
func begin_quest_action(quest_id: String, text: String, seconds: float, anim: String) -> void:
	var reasons: Array[String] = []
	_start({"act": Brain.Act.QUEST_WORK, "dest": cell, "node": cell, "score": 1.0, "label": text, "reasons": reasons,
		"work": seconds, "anim": anim, "quest": quest_id})


# --- A life of their own: chats and training (see Life) ----------------------------------------

func set_interest(key: String, on: bool) -> void:
	life.set_interest(key, on)
	_dirty = true


func _npc_named(npc_name: String) -> Npc:
	for n in get_parent().get_children():
		if n is Npc and (n as Npc).npc_name == npc_name and npc_here(n):
			return n
	return null


## False for a townsperson away on an off-screen trip (14.5): hidden, its cell still where it set out.
static func npc_here(n: Npc) -> bool:
	return n.visible or not n.is_ghost()


## Arrived for a chat. If they've wandered off, follow (a few times); else stop them and talk.
## Returns false when not (yet) talking.
func _start_chat() -> bool:
	var npc := _npc_named(String(plan.get("npc", "")))
	if npc == null:
		_finish_plan()
		return false
	if Monster._chebyshev(cell, npc.cell) > 2:
		plan["tries"] = int(plan.get("tries", 0)) + 1
		if int(plan["tries"]) > 3:
			_finish_plan()
			return false
		plan["node"] = npc.cell
		plan["dest"] = brain._adjacent_spot(npc.cell)
		_travel()
		return false
	plan["node"] = npc.cell
	var chat: Dictionary = Life.data()["chat"]
	var secs := float(plan.get("work", 8.0))
	npc.rest(secs + 1.0)  # they stop to talk
	var friendly := life.friendship(npc.npc_name) >= float(Life.data()["friendship"]["levels"][2][0])
	var mine: Array = chat["friend"] if friendly and _rng.randf() < 0.5 else chat["hero"]
	var theirs: Array = chat["npc"]
	Speech.say(self, String(mine[_rng.randi_range(0, mine.size() - 1)]), Color("fff3c4"), 2.2)
	Speech.say(npc, String(theirs[_rng.randi_range(0, theirs.size() - 1)]), Color("cfe0ff"), 2.2, 2.8)
	if secs > 8.0:
		Speech.say(self, String(mine[_rng.randi_range(0, mine.size() - 1)]), Color("fff3c4"), 2.0, 5.8)
	return true


func _finish_chat() -> void:
	var npc := _npc_named(String(plan.get("npc", "")))
	if npc == null:
		return
	var note := life.chatted(npc.npc_name, npc.role)
	say("life", {"text": "%s %s." % [hero_name, note]})
	memory.last_town_visit = clock if _world.generator.town.contains(cell) else memory.last_town_visit
	if life.friendship(npc.npc_name) >= float(Life.data()["friendship"]["levels"][2][0]) and _rng.randf() < 0.25:
		_hear_rumour()  # friends pass on what they've heard
	_stats_updated()


func _finish_training() -> void:
	var skill_id := String(plan.get("skill", ""))
	if skill_id == "":
		return
	var before := skills.base(skill_id)
	life.trained(skill_id)
	say("life", {"text": "%s: %s now %.1f%% (%+.2f)." % [String(plan.get("label", "Training")), Skills.display_name(skill_id), skills.base(skill_id), skills.base(skill_id) - before]})
	_stats_updated()


const NO_SEAT := Vector2i(-99999, -99999)
var _sat_at := NO_SEAT
var _booth := NO_SEAT  # the bench of a booth he is on his way to: nobody else takes it, or the cell it is slid onto from
var _drop := 0.0  # how far the sprite was sunk for sitting
var _work_nudge := Vector2.ZERO
var _shadow_nudge := Vector2.ZERO


## Settling in for a drink: take the seat (if it's one), and a word to the room.
func _start_tavern() -> void:
	if bool(plan.get("cook", false)):  # at the hearth: cooking, not company
		Speech.say(self, "Let's see what's in the pot.", Color("ffe9b0"), 2.2)
		return
	var bench: Vector2i = plan.get("sit", NO_SEAT)
	if bench != NO_SEAT and Npc.seat_taken.get(bench, self) == self:
		_hold_booth(bench)
		_booth = NO_SEAT
		_sat_at = bench
		position = _world.map_to_local(bench)  # (he slides in; `cell` stays the floor beside the booth)
		_drop = Npc.SIT_DROP
		_sprite.position.y += _drop
	elif Npc.seat_taken.has(cell) == false and _is_tavern_seat(cell):
		Npc.seat_taken[cell] = self
		_sat_at = cell
		_drop = Npc.SIT_DROP
		_sprite.position.y += _drop
	var solo := String(plan.get("drink", "social")) == "solo"
	var lines: Array = Life.data()["chat"]["solo" if solo else "tavern"]
	Speech.say(self, String(lines[_rng.randi_range(0, lines.size() - 1)]), Color("fff3c4"), 2.4)
	if solo:
		return
	for n in get_parent().get_children():  # someone answers
		if n is Npc and (n as Npc).npc_name != "" and npc_here(n) and Monster._chebyshev(cell, (n as Npc).cell) <= 5:
			var theirs: Array = Life.data()["chat"]["npc"]
			Speech.say(n, String(theirs[_rng.randi_range(0, theirs.size() - 1)]), Color("cfe0ff"), 2.2, 3.0)
			break


func _is_tavern_seat(c: Vector2i) -> bool:
	for b: Dictionary in brain._taverns():
		for s: Dictionary in b.get("seats", []):
			if s["cell"] == c:
				return true
	return false


## The end of a cooking stretch at a hearth: a batch of dishes (best for what the hero likes), logged.
func _finish_cooking() -> void:
	last_cook = clock
	if bool(plan.get("fetch", true)):
		Cooking.fetch_from_bank(self)
	var made := Cooking.cook_session(self)
	var names: Array[String] = []
	for m: Dictionary in made:
		names.append(String(m["text"]))
	var where := "at the hearth at home" if bool(plan.get("at_home", false)) else "in the tavern kitchen"
	say("life", {"text": ("%s cooked %s %s." % [hero_name, ", ".join(names), where]) if not names.is_empty() else ("%s found nothing to cook %s." % [hero_name, where])})
	_stats_updated()


## Keeps the booth bench `c` for him (NO_SEAT: none), and gives up the one kept before.
func _hold_booth(c: Vector2i) -> void:
	if _booth != NO_SEAT and _booth != c and Npc.seat_taken.get(_booth) == self:
		Npc.seat_taken.erase(_booth)
	_booth = NO_SEAT
	if c != NO_SEAT and Npc.seat_taken.get(c, self) == self:
		Npc.seat_taken[c] = self
		_booth = c


func _stand_from_seat() -> void:
	_hold_booth(NO_SEAT)
	if _work_nudge != Vector2.ZERO:
		_sprite.position -= _work_nudge
		_shift_shadow(-_shadow_nudge)
		_work_nudge = Vector2.ZERO
		_shadow_nudge = Vector2.ZERO
	if _sat_at == Vector2i(-99999, -99999):
		return
	if Npc.seat_taken.get(_sat_at) == self:
		Npc.seat_taken.erase(_sat_at)
	if _sat_at != cell and position == _world.map_to_local(_sat_at):
		position = _world.map_to_local(cell)  # (out of the booth again)
	_sat_at = NO_SEAT
	_sprite.position.y -= _drop
	_drop = 0.0


## A drink is over: cheered up (company, fun, comfort), and a little better known to whoever was there.
func _finish_tavern() -> void:
	if bool(plan.get("cook", false)):
		_finish_cooking()
		return
	var solo := String(plan.get("drink", "social")) == "solo"
	life.drink(solo)
	life.last_tavern = clock
	var met := ""
	if not solo:
		for n in get_parent().get_children():
			if n is Npc and (n as Npc).npc_name != "" and npc_here(n) and Monster._chebyshev(cell, (n as Npc).cell) <= 5:
				met = life.chatted((n as Npc).npc_name, (n as Npc).role)
				break
	fatigue = maxf(0.0, fatigue - 0.3)
	memory.last_town_visit = clock if _world.generator.town.contains(cell) else memory.last_town_visit
	var where := "by the hearth at home" if bool(plan.get("at_home", false)) else "at the tavern"
	var text := ("%s had a quiet drink %s." % [hero_name, where]) if solo else ("%s spent a while drinking with the regulars%s." % [hero_name, (" and " + met) if met != "" else ""])
	say("life", {"text": text})
	_stats_updated()
## A while spent poking around a place already found: odds and ends turn up, now and then
## something good, and it makes a change from the usual work.
func _poke_around(p: Dictionary) -> void:
	var found: Array[String] = []
	var scout := 1.0 + skills.value("exploration") / 100.0  # a better scout turns up more
	if _rng.randf() < 0.25 * scout:  # (no gold here: gold only comes from foes, chests and sales)
		var odds := ["bandage", "cloth", "leather", "parchment", "iron_ore", "copper_ore", "logs"]
		var id := String(odds[_rng.randi_range(0, odds.size() - 1)])
		if not bag.is_full():
			bag.add(id, _rng.randi_range(1, 3))
			found.append(Inventory.item_name(id).to_lower())
	if _rng.randf() < 0.025:
		var m := roll_magic_loot(1.0, p["name"])
		if m != "":
			found.append(Gear.name_of(m))
	if _rng.randf() < 0.03 and not bag.is_full():  # now and then a trinket, lost long ago
		var tr := String(["wisp_light:trinket", "firefly_jar:trinket", "moonstone:trinket", "spell_glow", "spell_glow"][_rng.randi_range(0, 4)])
		bag.add(tr)
		found.append(Inventory.item_name(tr))
	skills.use("exploration", 30.0, _rng)
	life.fill("fun", 0.3)
	life.fill("purpose", 0.05)
	var what := String(p.get("label", "place")).to_lower()
	say("life", {"text": "%s spent a while poking around %s%s." % [hero_name, p["name"], (": found " + ", ".join(found)) if not found.is_empty() else ", but the %s gave up nothing today" % what]})


# --- Torches, trinkets, Glow and the off hand ---------------------------------------------------
# The off hand holds a spellbook (casters), a shield (fighters) or a torch. When it's dark (night,
# or underground) the hero wants light: a light trinket (Wisp Light...) or the Glow spell does it
# without giving anything up; failing those, a torch goes in the off hand, but only if that hand
# is free, or holds a mage's book underground. A fighter won't put the shield away for a torch
# (the player can, from the bag). By day the torch goes back in the bag and the book or shield
# comes back out. Without any light, the hero gives off only a faint glow.

const DARK_AT := 0.45  # Lighting.night above this counts as dark
var _offhand_by_day := ""  # what the torch replaced, to put back at dawn
var _own_light: LightGlow
var _torch_light: LightGlow
var _trinket_light: LightGlow
var _glow_light: LightGlow
var _weapon_light: LightGlow  # a unique weapon's glow (Glacier Staff, Dragonfang...)
var _wisp: Node2D
var _glow_orb: Node2D
var _gear_check_left := 0.0
var _heard_of_waystone := false  # learns of the home town's waystone on the first check
## Learned the Glow spell (from a Spell Scroll: Glow), and seconds left on the current one.
var glow_known := false
## Spells learned from Spell Scrolls ({id: true}); every hero starts knowing Fireball.
var known_spells: Dictionary = {"fireball": true}
## Spells whose scroll has been found ({id: true}): a scroll drops only once, ever.
var found_scrolls: Dictionary = {}


## The scroll item of a spell ("spell_<id>").
static func scroll_of(spell_id: String) -> String:
	return "spell_" + spell_id


## True when a spell's scroll has been found and the spell is ready to learn (Spells tab).
func has_scroll(spell_id: String) -> bool:
	return found_scrolls.has(spell_id) and not known_spells.has(spell_id)


## A kill may drop a Spell Scroll (1 in 75): only for a spell the hero has the Magery for and
## hasn't learned or found yet. Returns its spell id, or "".
func roll_spell_scroll(rng: RandomNumberGenerator) -> String:
	if rng.randf() >= float(Spells.data().get("scroll_chance", 0.0)):
		return ""
	var magery := skills.value("magery")
	var open: Array[String] = []
	for s: Dictionary in Spells.defs():
		var id := String(s["id"])
		if not known_spells.has(id) and not found_scrolls.has(id) and not has_scroll(id) and magery >= float(s["magery"]):
			open.append(id)
	if open.is_empty():
		return ""
	var id := open[rng.randi_range(0, open.size() - 1)]
	found_scrolls[id] = true  # (not an item: it unlocks Learn Spell on the Spells tab)
	say("life", {"text": "%s found a Spell Scroll: %s! It can be learned from the Spells tab." % [hero_name, String(Spells.spell(id)["name"])]})
	scroll_found.emit(id)
	return id


## Learns a spell whose scroll has been found. False if it hasn't been.
func learn_spell(spell_id: String) -> bool:
	if not has_scroll(spell_id):
		return false
	known_spells[spell_id] = true
	say("life", {"text": "%s learned the spell %s!" % [hero_name, String(Spells.spell(spell_id)["name"])]})
	_stats_updated()
	return true
var glow_left := 0.0


## Called once the hero is in the world (by Main): the faint glow, the torch's, the trinket's and Glow's lights.
func make_lights() -> void:
	_own_light = Lighting.add(self, 80.0, Color(1.0, 0.75, 0.5), Vector2(0, -40), 0.0, 0.35)
	_torch_light = Lighting.add(self, 230.0, Color(1.0, 0.67, 0.36), Vector2(10, -46), 0.14, 0.0)
	_trinket_light = Lighting.add(self, 200.0, Color(0.45, 0.65, 1.0), Vector2(-20, -60), 0.04, 0.0)
	var gd := Spells.glow_def()
	_glow_light = Lighting.add(self, float(gd["light"][0]), Color(String(gd["light"][1])), Vector2(22, -60), 0.05, 0.0)
	_weapon_light = Lighting.add(self, 150.0, Color.WHITE, Vector2(18, -40), 0.06, 0.0)
	_wisp = WispOrb.new()
	visual.add_child(_wisp)
	_glow_orb = WispOrb.new()
	(_glow_orb as WispOrb).tint = Color(String(gd["orb"]))
	(_glow_orb as WispOrb).side = 1.0
	visual.add_child(_glow_orb)
	var aura := SpellAura.new()
	aura.setup(self)
	visual.add_child(aura)
	var flame := TorchFlameFx.new()
	flame.setup(self)
	visual.add_child(flame)
	_update_lights()


func is_dark_here() -> bool:
	return in_dungeon() or Lighting.night > DARK_AT


## The off-hand piece the hero means to hold (the book or shield the torch stands in for).
func offhand_kept() -> String:
	var off := String(equipment.get("offhand", ""))
	return _offhand_by_day if Gear.is_torch(off) else off


func _has_trinket_light() -> bool:
	return not Gear.light_of(String(equipment.get("trinket", ""))).is_empty()


## Keeps the off hand and lights right, a few times a second and quietly (no log line each
## dusk): learns Glow from a scroll, casts it in the dark, lights or puts away the torch, holds
## the best book or shield it has, and wears a found trinket.
func _tend_gear(delta: float) -> void:
	if glow_left > 0.0:
		glow_left = maxf(0.0, glow_left - delta)
	_gear_check_left -= delta
	if _gear_check_left > 0.0:
		return
	_gear_check_left = 1.0
	if (_held_tool == "pickaxe" and not has_tool("mining")) or (_held_tool == "battle_axe" and not has_tool("lumberjacking")):
		_hold_tool("")  # it broke
	_tend_home_horse()
	_tend_horse_place()
	_tend_mule()
	if not _heard_of_waystone and _world != null and not Dungeons.is_dungeon(cell):
		_heard_of_waystone = true
		var home_ws := _world.generator.waystones.at_grid(Vector2i.ZERO)
		if not home_ws.is_empty():
			discover_poi(home_ws)  # the town's own waystone
	if bag.items.has("spell_glow"):
		bag.remove("spell_glow")
		if not glow_known:
			glow_known = true
			say("life", {"text": "%s read a Spell Scroll: Glow, and can now call up a blue orb of light in the dark." % hero_name})
	var dark := is_dark_here()
	# Glow, when it's dark and no trinket lights the way (not mid-cast).
	var gd := Spells.glow_def()
	if dark and glow_known and has_spellbook() and glow_left <= 0.0 and not _has_trinket_light() and _casting.is_empty() and mana() >= float(gd["mana"]):
		_mana = mana() - float(gd["mana"])
		glow_left = float(gd["seconds"])
		skills.use("magery", float(gd["cast_seconds"]), _rng)
		Speech.say(self, String(gd["words"]), Color(String(gd["orb"])), 1.5)
	var other_light := _has_trinket_light() or glow_left > 0.0
	var off := String(equipment.get("offhand", ""))
	var torch := _torch_in_bag()
	var hand_free := not Gear.is_quiver(off)  # in the dark the torch comes out (the shield or book waits in the bag); a bow needs its quiver
	# A caster in a fight wants the book in hand, torch or no torch.
	var caster_fighting := is_caster() and int(plan.get("act", -1)) == Brain.Act.FIGHT and _offhand_by_day != "" and Gear.is_spellbook(_offhand_by_day)
	if caster_fighting:
		other_light = true
	if dark and not other_light and torch != "" and not Gear.is_torch(off) and hand_free:
		_offhand_by_day = off
		_swap_offhand(torch)
	elif Gear.is_torch(off) and (not dark or other_light):
		var back := _offhand_by_day if _offhand_by_day != "" and bag.items.has(_offhand_by_day) else ""
		_offhand_by_day = ""
		_swap_offhand(back)
	# An empty off hand (or one holding less than the bag has): the best book, shield, quiver, or off-hand dagger.
	off = String(equipment.get("offhand", ""))
	if not Gear.is_torch(off) and can_swap_hands():
		for id: String in bag.items.keys():
			if (Gear.is_spellbook(id) or Gear.is_shield(id) or Gear.is_quiver(id)) and Economy.upgrade_gain(self, id) > 0.0:
				_swap_offhand(id)
				_note_hand_swap(id)
				say("equip", {"item": Gear.name_of(id)})
				break
			if Gear.is_dual_wield(id) and Gear.is_dual_wield(String(equipment.get("weapon", ""))) and Economy.upgrade_gain(self, id) > 0.02:
				equip(id)
				break
	# A magic item from the road worth wearing goes on (unique ones are the player's call).
	for id: String in bag.items.keys():
		if Gear.is_magic_tier(id) and not Gear.is_quiver(id) and not Gear.is_spellbook(id) and Economy.upgrade_gain(self, id) > 0.02 and (can_swap_hands() or not (String(Gear.parse(id)["slot"]) in ["weapon", "offhand"])):
			equip(id)
			break
	Loadout.wear_from_bag(self)  # the hero wears its own uniques: no need to ask
	for tslot: String in TOOL_SLOTS:  # a plain tool from the bag goes in its own slot
		if String(equipment.get(tslot, "")) == "":
			for id: String in bag.items.keys():
				if String(Gear.parse(id).get("slot", "")) == tslot and not Gear.is_unique(id):
					equip(id)
					break
	# A trinket found on the road: worn if the slot is empty.
	if String(equipment.get("trinket", "")) == "":
		for id: String in bag.items.keys():
			if Gear.is_trinket(id):
				bag.remove(id)
				equipment["trinket"] = id
				say("equip", {"item": Gear.name_of(id)})
				break
	_update_lights()


func _torch_in_bag() -> String:
	for id: String in bag.items:
		if Gear.is_torch(id):
			return id
	return ""


## Puts `id` (from the bag; "" for nothing) in the off hand; what was there goes in the bag.
## Weapon and off hand (book, shield, quiver) are changed by the hero at most once every
## HAND_SWAP_COOLDOWN seconds, so no flicking between book and shield. (Torches for the dark don't count.)
const HAND_SWAP_COOLDOWN := 300.0
var _hand_swap_at := -1.0e9


func can_swap_hands() -> bool:
	return clock - _hand_swap_at >= HAND_SWAP_COOLDOWN


func _note_hand_swap(id: String) -> void:
	if id != "" and not Gear.is_torch(id):
		_hand_swap_at = clock


func _swap_offhand(id: String) -> void:
	quiet_bag += 1
	var old := String(equipment.get("offhand", ""))
	if old != "":
		bag.add(old)
	if id != "":
		bag.remove(id)
	quiet_bag -= 1
	equipment["offhand"] = id
	_apply_gear_bonuses()
	_refresh_look()
	_stats_updated()


func _update_lights() -> void:
	if _torch_light == null:
		return
	var off := String(equipment.get("offhand", ""))
	var lit := Gear.is_torch(off)
	var tl := Gear.light_of(off) if lit else {}
	_torch_light.base_energy = 1.15 if lit else 0.0
	if lit:
		_torch_light.texture_scale = float(tl["radius"]) * LightGlow.RANGE / 64.0
	var trinket := String(equipment.get("trinket", ""))
	var l := Gear.light_of(trinket)
	_trinket_light.base_energy = 1.0 if not l.is_empty() else 0.0
	if not l.is_empty():
		_trinket_light.color = l["color"]
		_trinket_light.texture_scale = float(l["radius"]) * LightGlow.RANGE / 64.0
	var orb := String((Gear.parse(trinket).get("def", {}) as Dictionary).get("orb", "")) if trinket != "" else ""
	_wisp.visible = orb != ""
	if orb != "":
		(_wisp as WispOrb).tint = Color(orb)
	var glowing := glow_left > 0.0
	_glow_light.base_energy = 1.0 if glowing and not CombatFx.shows() else 0.0
	_glow_orb.visible = glowing and not CombatFx.shows()  # (there the orb is a real one: glow_orb.gd)
	var wg := weapon_glow()
	_weapon_light.base_energy = 0.9 if wg != "" else 0.0
	if wg != "":
		_weapon_light.color = Color(wg)
		_sprite.self_modulate = Color(1, 1, 1).lerp(Color(wg), 0.12)  # a touch of its colour on the hero
	else:
		_sprite.self_modulate = Color.WHITE
	# The faint glow of one's own is only needed with nothing else lit.
	_own_light.base_energy = 0.0 if lit or not l.is_empty() or glowing else 0.35


## Old saves and new heroes alike: everyone has a torch somewhere.
func ensure_torch() -> void:
	if Gear.is_torch(String(equipment.get("offhand", ""))) or _torch_in_bag() != "":
		return
	for id: String in bank.items:
		if Gear.is_torch(id):
			return
	bag.add("torch:logs")


var _badge: Node2D


## The "working" sign over the head while something is being smelted or made.
func _show_working(on: bool) -> void:
	if _badge == null:
		if not on or visual == null:
			return
		_badge = WorkingBadge.new()
		_badge.position = Vector2(0, -112)  # clear above the head (owner 2026-12-08: -74 covered the hero)
		_badge.z_index = 5
		visual.add_child(_badge)
	_badge.visible = on


## A little round sign with a hammer striking.
class WorkingBadge extends Node2D:
	var _t := 0.0

	func _process(delta: float) -> void:
		if visible:
			_t += delta
			queue_redraw()

	func _draw() -> void:
		draw_circle(Vector2.ZERO, 12.0, Color(0.1, 0.08, 0.06, 0.85))
		draw_arc(Vector2.ZERO, 12.0, 0.0, TAU, 28, Color(0.93, 0.78, 0.42), 1.8, true)
		var beat := fmod(_t * 1.6, 1.0)
		var swing := lerpf(-0.9, 0.35, minf(1.0, beat * 2.2)) if beat < 0.6 else lerpf(0.35, -0.9, (beat - 0.6) / 0.4)
		draw_set_transform(Vector2(3, 3), swing, Vector2.ONE)
		draw_line(Vector2(0, 0), Vector2(-7, -5), Color(0.62, 0.44, 0.24), 2.4, true)  # handle
		draw_set_transform(Vector2(3, 3) + Vector2(-7, -5).rotated(swing), swing + 0.62, Vector2.ONE)
		draw_rect(Rect2(-2.5, -4.5, 5.0, 9.0), Color(0.78, 0.8, 0.86))  # head
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		if beat > 0.4 and beat < 0.6:  # the strike
			for a: float in [-2.6, -1.9, -1.2]:
				draw_line(Vector2(-4, 5) + Vector2(2, 0).rotated(a), Vector2(-4, 5) + Vector2(5, 0).rotated(a), Color(1.0, 0.85, 0.4), 1.2, true)


## A glowing orb that floats and bobs beside the hero (the Wisp Light and kin).
class WispOrb extends Node2D:
	var tint := Color("8fc0ff")
	var side := -1.0  # -1 floats on the left, 1 on the right
	var _t := 0.0

	func _process(delta: float) -> void:
		_t += delta
		position = Vector2(22.0 * side + 4.0 * sin(_t * 0.9), -62 + 5.0 * sin(_t * 1.7 + side))
		queue_redraw()

	func _draw() -> void:
		for i in 4:
			draw_circle(Vector2.ZERO, 11.0 - i * 2.5, Color(tint.r, tint.g, tint.b, 0.12 + i * 0.12))
		draw_circle(Vector2.ZERO, 3.0, Color(1, 1, 1, 0.95))


# --- Parrying ----------------------------------------------------------------------------------

## How well the hero can parry right now: a shield's parry (about 1), a one-handed melee weapon
## alone a little (0.4), nothing with bare hands, a bow or a two-handed weapon without a shield.
func parry_factor() -> float:
	var off := String(equipment.get("offhand", ""))
	if Gear.is_shield(off):
		return Gear.parry_of(off)
	var w := String(equipment.get("weapon", ""))
	if w == "" or Gear.is_two_handed(w) or _weapon_range() > 1:
		return 0.0
	return float(Specials.data()["parrying"]["weapon_parry"])


## A blow coming in: Parrying takes some off and may react (deflect, counter, bash, perfect
## parry). Returns the raw damage left to take.
func _parry(attacker: Monster, raw: float) -> float:
	var pf := parry_factor()
	if pf <= 0.0:
		return raw
	if not spend_defence("block"):
		return raw  # nothing left to block with: the whole blow lands
	var p: Dictionary = Specials.data()["parrying"]
	var skill := skills.value("parrying")
	skills.use("parrying", float(attacker.def.get("swing_seconds", 2.5)), _rng)
	var left := raw * (1.0 - float(p["max_reduction"]) * skill / 100.0 * minf(pf, 1.2))
	for r: Dictionary in p["reactions"]:
		if skill < float(r["at"]) or (bool(r.get("shield_only", false)) and not Gear.is_shield(String(equipment.get("offhand", "")))):
			continue
		if _rng.randf() >= float(r["chance"]) * pf:
			continue
		FloatingText.spawn(_world, position + Vector2(0, -24), String(r["name"]), Color(String(r["color"])))
		if float(r.get("reflect", 0.0)) > 0.0:
			_hurt_back(attacker, roundi(raw * float(r["reflect"])))
		if float(r.get("stun", 0.0)) > 0.0 and attacker.is_alive():
			attacker.stun(float(r["stun"]))
		if bool(r.get("counter", false)) and attacker.is_alive():
			_strike_plain(attacker)
		if bool(r.get("negate", false)):
			left = 0.0
		break
	return left


func _hurt_back(attacker: Monster, amount: int) -> void:
	if amount <= 0 or not attacker.is_alive():
		return
	attacker.take_hit(self, amount)
	if not attacker.is_alive():
		_on_kill(attacker)


## An ordinary blow (no special), for counter attacks.
func _strike_plain(target: Monster) -> void:
	var me := fighter()
	var foe := target.fighter()
	if _rng.randf() < Combat.hit_chance(float(me["weapon_skill"]), float(foe["defense"])):
		var raw := Combat.roll_damage(me["damage"], float(me["tactics"]), _rng)
		_hurt_back(target, Combat.mitigate(raw, float(foe["defense"]), float(foe["armor"])))


# --- Kiting -------------------------------------------------------------------------------------
# Casters are squishy: they cast from up to Spells range (4 tiles), back away when a foe gets to
# arm's length, and only come as close as casting range. Out of mana they wrestle like anyone.

const KITE_TOO_CLOSE := 1  # a foe this close (tiles) sends a caster backing off
const KITE_COOLDOWN := 2.5  # seconds between backing-off moves, so a cast gets in between
var _kite_cd := 0.0


## Walks to a spot 3-4 tiles from `target` (`away`: the one farthest from every foe near;
## otherwise the nearest such spot to us). False if there's nowhere to go.
func _keep_distance(target: Monster, away: bool, reach: int = -1) -> bool:
	var spell_range := reach if reach > 0 else int(Spells.data()["range"])
	var foes := _foes_near(cell, 7.0)
	var best := Vector2i(-99999, -99999)
	var best_score := -INF
	for dy in range(-spell_range, spell_range + 1):
		for dx in range(-spell_range, spell_range + 1):
			var c := target.cell + Vector2i(dx, dy)
			var d := maxi(absi(dx), absi(dy))
			if d < spell_range - 1 or not _world.is_walkable(c) or _world.generator.is_safe(c) != _world.generator.is_safe(cell):
				continue
			var near_foe := 99.0
			for f in foes:
				near_foe = minf(near_foe, float(Monster._chebyshev(c, f.cell)))
			var travel := Vector2(c - cell).length()
			if away and travel > 6.0:
				continue
			var score := near_foe * 2.0 - travel * 0.5 if away else -travel + minf(near_foe, 3.0)
			if score > best_score:
				best_score = score
				best = c
	if best == Vector2i(-99999, -99999) or best == cell:
		return false
	if not walk_to(best, 6):
		return false
	plan["dest"] = best
	_kite_cd = KITE_COOLDOWN
	_set_activity(("Backing away from a %s…" if away else "Getting within range of a %s…") % target.display_name)
	return true


## A caster in a fight moves slowly (robes, a book in hand, words half spoken), so foes it backs
## away from can catch it up: kiting buys time for a spell or two, not an escape.
const CASTER_FIGHT_SPEED := 0.6


const DEV_SPEED := 4.0  # developer mode walks at 400 %


## Inside the home city's walls, on foot and not fighting, the hero walks at this share
## of the running speed (data/hero.json town_walk_speed).
var town_walk_speed := 1.0


func _town_walk() -> bool:
	if is_mounted() or dev_mode:
		return false
	if int(plan.get("act", -1)) == Brain.Act.FIGHT or _world == null or _world.generator == null or _world.generator.town == null:
		return false
	return _world.generator.town.inside_walls(cell)


func _speed_scale() -> float:
	if dev_mode:
		return DEV_SPEED
	if _town_walk():
		return town_walk_speed * (1.0 + mod("move") / 100.0) * stamina_speed()
	var worn := 1.0 + mod("move") / 100.0
	if int(plan.get("act", -1)) == Brain.Act.FIGHT and (is_caster() or _weapon_range() > 1):
		return CASTER_FIGHT_SPEED * worn * stamina_speed()  # casters and archers in a fight: kiting buys time, not escape
	if is_mounted():
		return Horses.speed(horse) * worn
	return worn * stamina_speed()  # (out of breath: slower)


func _walk_anim() -> String:
	if not is_mounted() and _held_tool == "fishing_rod":
		return "fish_carry"  # (walking with the rod held up in both hands)
	if is_mounted():
		return "stance"
	return "walk" if _town_walk() else HeroGait.kind_for(ground_speed())


## Spell bonuses from what's held, as fractions {cast, mana, dmg}: the spellbook and a staff or
## wand both count.
func spell_bonus() -> Dictionary:
	var a := Gear.spell_stats(String(equipment.get("offhand", "")))
	var b := Gear.spell_stats(String(equipment.get("weapon", "")))
	return {"cast": minf(0.6, float(a["cast"]) + float(b["cast"]) + mod("cast") / 100.0), "mana": minf(0.6, float(a["mana"]) + float(b["mana"]) + mod("mana") / 100.0), "dmg": float(a["dmg"]) + float(b["dmg"]) + mod("sdmg") / 100.0}


# --- Horses -----------------------------------------------------------------------------------
# A horse bought at the Stables (see Horses, Economy) is ridden out in the wilds and left in
# towns, villages, dungeons and fights. It's kept at the hero's house if they have one (waiting
# beside it while the hero is about, and groomed on each visit home), else at the Stables.

var horse: Dictionary = {}
var _home_horse: Animal
var _last_groom := -1.0e9


func is_mounted() -> bool:
	if horse.is_empty() or _world == null or is_ghost or in_dungeon() or horse_where() != "hero":
		return false
	if int(plan.get("act", -1)) == Brain.Act.FIGHT:
		return false
	var town := _world.generator.town
	if town != null and town.contains(cell):
		# The home city (14.8): ridden on main streets, plazas, gates and bridges inside the wall,
		# and on the city's land outside it (roads, fields); led on foot anywhere else.
		if town.inside_walls(cell):
			return town.rideable(cell)
		return town.building_at(cell).is_empty()
	return not _world.generator.is_safe(cell)  # on foot in villages and peaceful places


## Where the horse is: "hero" (with them), "stables" (at the town Stables), "home" or "post"
## (tied at the hitching post horse["post"], roadmap 14.8) or "held" (after a death, until paid for).
func horse_where() -> String:
	return String(horse.get("where", "hero"))


func horse_kept_at() -> String:
	return "home" if house != null else "stables"


## Puts the hero on the horse or back on their feet: horse and rider are one live 3D picture (Hero3DSprite.ride).
func _update_mount() -> void:
	var riding := is_mounted()
	if _hero3d != null:
		_hero3d.ride(horse if riding else {})
	var shadow := visual.get_node_or_null("Shadow") as Sprite2D if visual != null else null
	if shadow == null or (not riding and not _horse_shadow):
		return
	if not _horse_shadow:
		_foot_shadow = shadow.transform
	_horse_shadow = riding
	shadow.transform = Horses.shadow_place(_facing, String(horse.get("breed", "")), shadow.texture.get_size()) if riding else _foot_shadow


var _horse_shadow := false  # the shadow is the horse's, not the hero's own
var _foot_shadow := Transform2D.IDENTITY


## The horse waiting beside the house while the hero is on foot nearby.
func _tend_home_horse() -> void:
	if horse.is_empty() or house == null or _world == null:
		if _home_horse != null:
			_home_horse.visible = false
		return
	if _home_horse == null or not is_instance_valid(_home_horse):
		_home_horse = Animal.new()
		_home_horse.horse_look = horse
		_world.add_child(_home_horse)
		var r: Rect2i = house.rect
		_home_horse.setup(_world, "horse", Rect2i(Vector2i(r.end.x + 1, r.position.y), Vector2i(2, 3)), hash(horse["name"]))
		_home_horse._coat = Color(String(horse.get("coat", "6a4026")))
	_home_horse.visible = horse_where() == "home"


var _post_horse: Animal

## The horse standing tied beside its hitching post while the hero is about town on foot.
func _tend_post_horse() -> void:
	var at := tied_at()
	if at == NO_STOP or _world == null or _world.generator.town == null:
		if _post_horse != null and is_instance_valid(_post_horse):
			_post_horse.queue_free()
		_post_horse = null
		return
	var spot := _world.generator.town.post_side(at)
	if _post_horse != null and is_instance_valid(_post_horse) and _post_horse.area.position == spot:
		return
	if _post_horse != null and is_instance_valid(_post_horse):
		_post_horse.queue_free()
	_post_horse = Animal.new()
	_post_horse.horse_look = horse
	_world.add_child(_post_horse)
	_post_horse.setup(_world, "horse", Rect2i(spot, Vector2i.ONE), hash(horse["name"]))
	if spot != at:
		_post_horse.tie(at)
	_post_horse._coat = Color(String(horse.get("coat", "6a4026")))


## Brushing and feeding the horse at home: it pleases them both, and the bond grows.
func _groom_horse() -> String:
	if horse.is_empty() or house == null or horse_where() == "held":
		return ""
	var g: Dictionary = Horses.data()["groom"]
	if clock - _last_groom < float(g["cooldown_seconds"]):
		return ""
	_last_groom = clock
	horse["bond"] = minf(1.0, float(horse.get("bond", 0.0)) + float(g["bond"]))
	life.fill("comfort", float(g["comfort"]))
	life.fill("fun", float(g["fun"]))
	return "groomed %s" % horse["name"]


## Buys a horse at the Stables (Economy.do_stop).
func buy_horse(breed_id: String) -> void:
	horse = Horses.make(breed_id, _rng)
	stats["horses_bought"] = int(stats.get("horses_bought", 0)) + 1
	say("life", {"text": "%s bought %s, and can't stop grinning." % [hero_name, Horses.describe(horse)]})
	_stats_updated()


const NO_STOP := Vector2i(-99999, -99999)


## Where the horse is tied (a world cell) while horse_where() is "post", else NO_STOP.
func tied_at() -> Vector2i:
	if horse_where() != "post":
		return NO_STOP
	return horse.get("post", NO_STOP)


## True when the plan keeps the hero in town long enough to stable the horse (14.8): a stay of
## Horses "hitching" stay_seconds or more, or one of its night_acts in the Night phase.
func staying_in_town() -> bool:
	var hd: Dictionary = Horses.data().get("hitching", {})
	if float(plan.get("work", 0.0)) >= float(hd.get("stay_seconds", 120.0)):
		return true
	var act := int(plan.get("act", -1))
	if act < 0 or life == null or String(life.phase().get("name", "")) != "Night":
		return false
	return (hd.get("night_acts", []) as Array).has(Brain.Act.keys()[act])


func _going_home() -> bool:
	return house != null and int(plan.get("act", -1)) == Brain.Act.HOME


## The next horse stop on the way to `dest` in the home city (roadmap 14.8), or {}:
## {cell, do: "tie" | "untie" | "stable" | "fetch"}.
##  - Riding in, bound inside the wall: tie at the post nearest the goal ("tie"); staying the
##    night or long, the Stables instead ("stable"); going home, led home (no stop).
##  - Tied at a post: untie on leaving the walls, or to take it home ("untie"); it stays tied
##    for a night in town.
##  - At the Stables: fetched on the way out ("fetch").
func _horse_stop(dest: Vector2i) -> Dictionary:
	if horse.is_empty() or is_ghost or _world == null or in_dungeon():
		return {}
	var town := _world.generator.town
	if town == null:
		return {}
	var goal_v: Variant = plan.get("dest", dest)
	var aim: Vector2i = goal_v if goal_v is Vector2i else dest
	var into := town.inside_walls(aim)
	# Leaving = off the city's land altogether: a hop to the fields or just outside the wall
	# isn't worth walking back to the post for (nor the plan change after it that ties it again).
	var leaving := not town.contains(aim) and not Dungeons.is_dungeon(aim)
	match horse_where():
		"hero":
			if not into or _going_home():
				return {}
			if not staying_in_town():
				var post := town.post_for(aim)
				if post != SettlementTown.NO_CELL:
					return {"cell": post, "do": "tie"}
			var st := town.service_nearest("stables", cell, {"reachable": false})  # (open day and night)
			if not st.is_empty():
				return {"cell": st["door_front"], "do": "stable"}
		"post":
			var at := tied_at()
			# (Staying the night leaves it tied: a post is safe, and fetching it to the Stables
			# only to change plans on the way made the hero untie and tie it again.)
			if at != NO_STOP and town.contains(cell) and (leaving or _going_home()):
				return {"cell": at, "do": "untie"}
		"stables":
			if leaving:
				var at := stabled_at()
				if at != NO_STOP and (town.contains(cell) or Vector2(cell - at).length() < 30.0):
					return {"cell": at, "do": "fetch"}
	return {}


## The cell of the next horse stop on the way to `dest` (a post or a Stables door), or NO_STOP.
func _stable_stop(dest: Vector2i) -> Vector2i:
	return _horse_stop(dest).get("cell", NO_STOP)


## At a horse stop (_horse_stop): tie up, untie, stable or fetch.
func _at_horse_stop(hs: Dictionary) -> void:
	match String(hs.get("do", "")):
		"tie":
			_tie_horse(hs["cell"])
			say("life", {"text": "%s tied %s at a hitching post and walked on." % [hero_name, horse["name"]]})
		"untie":
			horse["where"] = "hero"
			horse.erase("post")
			say("life", {"text": "%s untied %s from the hitching post." % [hero_name, horse["name"]]})
		_:
			_at_stables()
			return
	_tend_post_horse()
	_stats_updated()


func _tie_horse(post: Vector2i) -> void:
	horse["where"] = "post"
	horse["post"] = post
	horse.erase("stable")


## Inside the city wall on horseback: the leg to `dest` by main streets only (14.8). True when
## the hero rides off along it.
func _ride_leg(town: SettlementTown, dest: Vector2i) -> bool:
	if dest == cell or not is_mounted() or not town.rideable(cell) or not town.rideable(dest):
		return false
	if not town.inside_walls(cell) and not town.inside_walls(dest):
		return false  # (outside the wall the ordinary walk does)
	var path := town.ride_path(cell, dest)
	if path.is_empty():
		return false
	follow(path)
	_set_activity(_travel_text())
	return true


## The door of the Stables the horse was left at (roadmap 14.6: a city may have more than one),
## or NO_STOP.
func stabled_at() -> Vector2i:
	if horse.has("stable"):
		return horse["stable"]
	if _world == null:
		return NO_STOP
	var st := _world.generator.town.service_nearest("stables", _world.generator.town.spawn_cell)
	return st.get("door_front", NO_STOP)


## Leaves the horse at the Stables nearest `at`.
func _stable_horse(at: Vector2i) -> void:
	horse["where"] = "stables"
	horse.erase("post")
	var st := _world.generator.town.service_nearest("stables", at, {"reachable": false})
	if st.is_empty():
		horse.erase("stable")
	else:
		horse["stable"] = st["door_front"]


## At the Stables: leave the horse (staying in town) or take it (heading out).
func _at_stables() -> void:
	if horse_where() == "hero":
		_stable_horse(cell)
		say("life", {"text": "%s left %s at the Stables for the night." % [hero_name, horse["name"]]})
	elif horse_where() == "stables":
		horse["where"] = "hero"
		horse.erase("stable")
		say("life", {"text": "%s fetched %s from the Stables." % [hero_name, horse["name"]]})
	_stats_updated()


## Keeps track of the horse as the hero moves: tied at the nearest post if the hero ends up off
## the main streets with it some other way (a teleport, say) while staying inside the wall, left
## at home on arriving there, taken along when setting out from home. A post the city doesn't
## have (an old save) sends the horse to the Stables.
func _tend_horse_place() -> void:
	_tend_post_horse()
	if horse.is_empty() or _world == null or is_ghost:
		return
	var town := _world.generator.town
	if town == null:
		return
	var aim_v: Variant = plan.get("dest", plan.get("node", goal()))
	var aim: Vector2i = aim_v if aim_v is Vector2i else goal()  # where the hero is really headed
	if horse_where() == "post" and not town.is_post(tied_at()):
		_stable_horse(town.spawn_cell)
	elif horse_where() == "hero" and town.inside_walls(cell) and not town.rideable(cell) and town.inside_walls(aim) \
			and not in_dungeon() and not staying_in_town() and not _going_home():
		var post := town.post_for(cell)  # (not when leading it out, to the Stables or home)
		if post != SettlementTown.NO_CELL:
			_tie_horse(post)
			_tend_post_horse()
	elif horse_where() == "home" and house != null and Vector2(cell - house.center()).length() <= 4.0 \
			and int(plan.get("act", -1)) != Brain.Act.HOME and not town.inside_walls(plan.get("dest", cell)):
		horse["where"] = "hero"  # off on its back from the front door
	elif horse_where() == "hero" and _going_home() and Vector2(cell - house.center()).length() <= 4.0:
		horse["where"] = "home"


## The hero has died: a horse with them is never lost, but is held at the Stables until a fee is paid.
func _horse_taken() -> void:
	if horse.is_empty() or horse_where() != "hero":
		return
	horse["where"] = "held"
	horse.erase("post")
	horse.erase("stable")
	say("life", {"text": "%s found the way to the Stables. Getting it back will cost %d gold." % [horse["name"], Horses.return_fee(horse)]})


## Pays the fee for a held horse (at the Stables); it is then there to be fetched.
func reclaim_horse() -> bool:
	if horse.is_empty() or horse_where() != "held" or not Economy.pay(self, Horses.return_fee(horse)):
		return false
	_stable_horse(cell)
	say("life", {"text": "%s paid for %s and has it back." % [hero_name, horse["name"]]})
	_stats_updated()
	return true


## Old saves (from when bows shot arrows): an archer gets a plain quiver.
func ensure_quiver() -> void:
	if not Gear.needs_quiver(String(equipment.get("weapon", ""))) or Gear.is_quiver(offhand_kept()):
		return
	for id: String in bag.items:
		if Gear.is_quiver(id):
			return
	bag.add("quiver:leather")


## On-hit effects of maces and staves (combat.json "procs"): a stun, a splash of the blow onto
## foes about the target, or slowing the foes nearby.
func _weapon_procs(target: Monster, dmg: int) -> void:
	var procs: Array = weapon_def().get("procs", [])
	for p: Dictionary in procs:
		if _rng.randf() >= float(p.get("chance", 0.0)):
			continue
		var col := Color(String(p.get("color", "ffe0a0")))
		if p.has("name"):
			FloatingText.spawn(_world, target.position + Vector2(0, -30), String(p["name"]), col)
		match String(p["kind"]):
			"stun":
				if target.is_alive():
					target.stun(float(p.get("seconds", 1.0)))
			"splash":
				var hurt := maxi(1, roundi(dmg * float(p.get("pct", 0.3))))
				for m in _foes_near(target.cell, float(p.get("radius", 1.6))):
					if m != target and m.is_alive():
						_hurt_back(m, hurt)
				MoveFx.spawn(_world, "slam", target.position, [target.position], col, 1)
			"slow":
				for m in _foes_near(target.cell, float(p.get("radius", 2.0))):
					if m.is_alive():
						m.slow(float(p.get("pct", 0.4)), float(p.get("seconds", 3.0)))


var _rest_say_left := 0.0


## "*resting*" over the hero's head while resting (at home, or anywhere), so it's plain at a
## glance that they're taking a break, not stuck.
func _rest_bubble(delta: float) -> void:
	var act := int(plan.get("act", -1))
	if state != State.WORKING or not (act == Brain.Act.HOME or act == Brain.Act.REST):
		_rest_say_left = 0.0
		return
	_rest_say_left -= delta
	if _rest_say_left <= 0.0:
		_rest_say_left = 4.0
		Speech.say(self, "*sleeping*" if _asleep else "*resting*", Color(0.86, 0.88, 1.0), 2.4 if _asleep else 3.8)


var _trail: Array[Vector2i] = []  # the last cells walked, oldest first (for retreating the way we came)


## Where the hero was about `steps` cells ago (the way it came), or its own cell.
func trail_back(steps: int) -> Vector2i:
	if _trail.is_empty():
		return cell
	return _trail[maxi(0, _trail.size() - 1 - steps)]


# --- Unique and magic item effects -------------------------------------------------------------

var _mods: Dictionary = {}  # effect key -> total over everything worn (see MagicItems)
var _phoenix_day := -1  # the game day the Phoenix Feather last saved the hero


## The total of an effect over everything worn (0 without it).
func mod(key: String) -> float:
	return float(_mods.get(key, 0.0))


## The glow colour of the wielded unique weapon (Glacier Staff...), or none.
func weapon_glow() -> String:
	var w := String(equipment.get("weapon", ""))
	if not Gear.is_unique(w):
		return ""
	return String(MagicItems.named(String(Gear.props(w)[MagicItems.NAME_KEY])).get("glow", "c58cff"))  # every unique weapon glows (purple, unless its own colour)


## What worn unique and magic items add to a blow that landed: life drawn back, fire, poison and
## burns, splashes onto foes nearby, chills, chain lightning, a stun, and now and then a
## second blow.
func _worn_on_hit(target: Monster, dmg: int) -> void:
	if mod("manaleech") > 0.0:
		_mana = minf(max_mana(), mana() + dmg * mod("manaleech") / 100.0)
	if mod("multishot") > 0.0 and _weapon_range() > 1:
		# A second arrow: at another foe in reach if there is one, else the same target.
		var other: Monster = target
		for m in _foes_near(cell, float(_weapon_range())):
			if m != target and m.is_alive():
				other = m
				break
		if other.is_alive():
			MoveFx.spawn(_world, "arrows", position, [other.position], Color("e8e0c0"), 1)
			_hurt_back(other, maxi(1, dmg / 2))
	if mod("leech") > 0.0:
		hp = minf(max_hp, hp + dmg * mod("leech") / 100.0)
	if mod("fire") > 0.0 and target.is_alive():
		_hurt_back(target, maxi(1, roundi(dmg * mod("fire") / 100.0)))
		FloatingText.spawn(_world, target.position + Vector2(0, -26), "fire", Color("ff6a2a"))
	for k in ["poison", "burn"]:
		if mod(k) > 0.0 and target.is_alive():
			target.dot(mod(k), 5.0, k)
	if mod("splash") > 0.0:
		var hurt := maxi(1, roundi(dmg * mod("splash") / 100.0))
		for m in _foes_near(target.cell, 1.8):
			if m != target and m.is_alive():
				_hurt_back(m, hurt)
	if mod("slow") > 0.0:
		for m in _foes_near(target.cell, 2.5):
			if m.is_alive():
				m.slow(mod("slow") / 100.0, 4.0)
	if mod("chain") > 0.0:
		var hit := 0
		for m in _foes_near(target.cell, 4.0):
			if hit >= int(mod("chain")):
				break
			if m != target and m.is_alive():
				SpellFx.spawn(_world, "chain", target.position, [m.position], Color("cfe6ff"))
				_hurt_back(m, maxi(1, dmg / 2))
				hit += 1
	if mod("stunms") > 0.0 and target.is_alive():
		target.stun(mod("stunms") / 1000.0)
	if mod("combo") > 0.0 and target.is_alive() and _rng.randf() < mod("combo") / 100.0:
		_strike_plain(target)  # a second blow on the heels of the first


## Rolls what a kill, chest or quest gives beyond its usual loot: a magic item (1 kill in 10,
## every chest) and, more rarely, a unique one. Adds them to the bag; returns their ids.
func roll_drops(source: String, from: String, boss: bool = false, rarity: int = 2) -> Array[String]:
	var out: Array[String] = []
	var luck := mod("luck")
	if _rng.randf() < MagicItems.chance("unique", source, boss, rarity, luck):
		out.append(MagicItems.roll(_rng, owned_uniques()))  # never one already owned
	if source == "kill":
		roll_spell_scroll(_rng)
		# Each colour rolled on its own: green 1 in 5, blue 1 in 10, yellow 1 in 50 (more from bosses).
		var tk: Dictionary = MagicItems.data()["drops"]["tier_kill"]
		for t in [1, 2, 3]:
			if _rng.randf() < minf(1.0, float(tk[str(t)]) * (1.0 + luck / 100.0) * (2.0 if boss else 1.0)):
				out.append(MagicItems.make_magic(MagicItems._pick_base(_rng), _rng, t))
	elif _rng.randf() < MagicItems.chance("magic", source, boss, rarity, luck):
		out.append(MagicItems.roll_magic(_rng, "boss" if boss else source))
	for item in out:
		if item == "":
			continue
		bag.add(item)
		var unique := Gear.is_unique(item)
		stats["magic_found"] = int(stats.get("magic_found", 0)) + 1
		if unique:
			stats["uniques_found"] = int(stats.get("uniques_found", 0)) + 1
		FoundFlourish.spawn(self, Vector2.ZERO, item, ItemColors.of(item), ItemColors.caption(item))
		say("magic_find", {"item": Gear.name_of(item), "bonus": MagicItems.describe(Gear.props(item)), "source": from})
	return out


## The unique items the hero owns anywhere (worn, in the bag, banked, stored at home): they
## won't drop again.
func owned_uniques() -> Dictionary:
	var out := {}
	var lists: Array = [equipment.values(), bag.items.keys(), bank.items.keys()]
	if house != null:
		lists.append(house.storage.items.keys())
	for list: Array in lists:
		for id in list:
			var p := Gear.props(String(id))
			if p.has(MagicItems.NAME_KEY):
				out[String(p[MagicItems.NAME_KEY])] = true
	return out


## The player asked for a banked unique item: it's sent for, into the bag (to wear, say).
func withdraw(id: String) -> bool:
	if not bank.has(id):
		return false
	bank.remove(id, 1)
	bag.add(id)
	_stats_updated()
	return true


var loadout_focus := ""  # what the worn uniques were picked for (see Loadout)
var last_loadout_trip := -1.0e9


## The player's standing orders (see Orders): strong suggestions for what to do.
var orders: Orders = Orders.new()
var scout_targets: Dictionary = {}  # scouting kind -> the place being looked for (Orders._scout_target)
var scout_given_up: Dictionary = {}  # place id -> clock until which it isn't looked for again


## New orders from the player: the activity interests follow, and the hero reconsiders.
func set_orders(d: Dictionary) -> void:
	orders.from_dict(d)
	life.interests = orders.interests()
	life.apply()
	_apply_gear_bonuses()


# --- Blink -------------------------------------------------------------------------------------
# Blink moves the caster BLINK_TILES along the way they're walking, no more often than once
# every BLINK_COOLDOWN seconds (and for mana). It never reaches town, bookmarks or portals.

const BLINK_TILES := 10
const BLINK_COOLDOWN := 5.0
var _blink_cd := 0.0


func _blink(delta: float) -> void:
	_blink_cd -= delta
	if _blink_cd > 0.0 or state != State.WALKING or _path.size() < BLINK_TILES + 2:
		return
	var m := skills.value("magery")
	if is_ghost or not has_spellbook() or in_dungeon() or Upstairs.is_upstairs(cell) or not Spells.can_teleport_at(m) or mana() < Spells.teleport_mana(m):
		return
	if int(plan.get("act", -1)) == Brain.Act.FIGHT:
		return
	var to: Vector2i = _path[BLINK_TILES - 1]
	if Vector2(to - cell).length() > BLINK_TILES + 1.5 or not _world.is_walkable(to):
		return
	_blink_cd = BLINK_COOLDOWN
	_mana = mana() - Spells.teleport_mana(m)
	skills.use("magery", float(Spells.teleport_def()["cast_seconds"]), _rng)
	var left := position
	_path = _path.slice(BLINK_TILES)
	_step_t = 0.0
	cell = to
	position = _world.map_to_local(cell)
	_world.on_hero_moved(cell, reveal_radius())
	cell_changed.emit(cell)
	SpellFx.spawn(_world, "blink", left, [position], Color("9ad0ff"))


## How far the hero can strike from right now: bow range (with a quiver), spell range for a
## caster with the mana for a spell, else 1 (arm's length).
func ranged_reach() -> int:
	if _weapon_range() > 1:
		return _weapon_range()
	if is_caster() and has_spellbook() and Spells.cheapest(skills.value("magery"), mana(), known_spells) != "":
		return int(Spells.data()["range"])
	return 1


## Walking into a fight with a bow or spells: stop as soon as the foe is in reach, and start.
func _ranged_engage() -> void:
	if int(plan.get("act", -1)) != Brain.Act.FIGHT:
		return
	var target: Variant = plan.get("target")
	if target == null or not is_instance_valid(target) or not (target as Monster).is_alive():
		return
	var reach := ranged_reach()
	if reach <= 1:
		return
	if Monster._chebyshev(cell, (target as Monster).cell) <= reach and _path.size() > 1:
		# Finish the step under way, then stop there and loose arrows / start casting.
		_path = _path.slice(0, 1)
		plan["dest"] = _path[0]


# --- Waystones ------------------------------------------------------------------------------------

var _ws_check := 0


## Waystones come into view: learned (the map shows them; the hero can travel by them).
func _spot_waystones() -> void:
	_ws_check += 1
	if _ws_check % 4 != 0 or _world == null or Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return
	for w in _world.generator.waystones.near(cell, float(reveal_radius()) + 8.0):
		discover_poi(w)


func known_waystones() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for entry: Dictionary in memory.places.values():
		if String((entry["poi"] as Dictionary).get("type", "")) == "waystone":
			out.append((entry["poi"] as Dictionary)["center"])
	return out


## A shortcut by waystone for a long trip: {from, to} (walk to `from`, step through, come out at
## `to`) when it saves a good walk (WAYSTONE_SAVING tiles), else {}.
const WAYSTONE_SAVING := 100.0


func _waystone_route(dest: Vector2i) -> Dictionary:
	if has_wagon_out() or in_dungeon() or Upstairs.is_upstairs(cell) or Dungeons.is_dungeon(dest) or Upstairs.is_upstairs(dest):
		return {}
	var known := known_waystones()
	if known.size() < 2:
		return {}
	var from := known[0]
	var to := known[0]
	for k in known:
		if Vector2(k - cell).length() < Vector2(from - cell).length():
			from = k
		if Vector2(k - dest).length() < Vector2(to - dest).length():
			to = k
	if from == to:
		return {}
	var walk := Vector2(dest - cell).length()
	var by_stone := Vector2(from - cell).length() + Vector2(dest - to).length()
	return {"from": from, "to": to} if walk - by_stone >= WAYSTONE_SAVING else {}


## Wagons can't go through waystones (see the trader's horse and wagon).
func has_wagon_out() -> bool:
	return false


# --- The mine's smelter -------------------------------------------------------------------------

## At a mine's smelter: the ore in the bag (and on the mule) becomes ingots, half the weight to
## carry home. Uses Mining, as smelting at the forge does.
func _smelt_at_mine() -> void:
	if bool(plan.get("stepped", false)):  # smelted an ore at a time: say what came of it
		var summary := Ledger.describe(ledger)
		_end_making()
		if not summary.is_empty():
			say("life", {"text": "%s at the mine's smelter: %s." % [hero_name, "; ".join(summary)]})
		_stats_updated()
		return
	# (Never the whole bag at once, owner 2026-12-08: the smelter works one ore at a time, each its own
	# try, as piecework (_make_step); arriving without that, nothing is smelted.)
	_stats_updated()


# --- Pack mule ----------------------------------------------------------------------------------
# A mule bought at the Stables trots after the hero and carries resources only (ore, ingots,
# logs, fish, cloth, leather), up to MULE_CARRY times what the hero can. What the hero gathers
# goes straight onto it; on a town run it is unloaded to be sold or banked.

const MULE_CARRY := 2.0
const MULE_PRICE := 250
var mule: Dictionary = {}
var mule_bag := Inventory.new(240.0)
var _mule_node: Animal


func has_mule() -> bool:
	return not mule.is_empty()


## Things a mule will carry: gathered resources and the raw and refined materials made from them.
static func is_resource(id: String) -> bool:
	if Gear.is_gear(id):
		return false
	if ItemColors.required(id) > 0.0 or Inventory.category(id) in ["ore", "ingot", "wood"]:
		return true
	if id in ["cloth", "leather", "parchment"]:
		return true
	for kind in ["mining", "lumberjacking", "fishing", "foraging"]:
		for it: Dictionary in (Gathering.data().get(kind, {}) as Dictionary).get("base", []):
			if String(it["id"]) == id:
				return true
	return false


## How loaded the hero is, mule and all (0..1): a town run comes when either is getting full.
func load_fraction() -> float:
	var f := bag.fill_fraction()
	if has_mule():
		f = maxf(f, mule_bag.fill_fraction())
	return f


func buy_mule() -> void:
	mule = {"name": ["Clover", "Bramble", "Pebble", "Thistle", "Mossy", "Biscuit", "Nettle", "Juniper"][_rng.randi_range(0, 7)]}
	mule_bag.capacity = bag.capacity * MULE_CARRY
	stats["mules_bought"] = int(stats.get("mules_bought", 0)) + 1
	say("life", {"text": "%s bought a pack mule, %s, to carry the heavy loads." % [hero_name, mule["name"]]})


## Every so often: resources in the bag go onto the mule (quietly), and the mule keeps up.
func _tend_mule() -> void:
	if not has_mule() or _world == null:
		if _mule_node != null and is_instance_valid(_mule_node):
			_mule_node.queue_free()
		_mule_node = null
		return
	if _mule_node == null or not is_instance_valid(_mule_node):
		_mule_node = Animal.new()
		_world.add_child(_mule_node)
		_mule_node.setup(_world, "mule", Rect2i(cell, Vector2i.ONE), hash(String(mule.get("name", "mule"))))
		_mule_node.position = position
		_mule_node.follow = self
	_mule_node.visible = not is_ghost and visible
	quiet_bag += 1
	for id: String in bag.items.keys():
		if not is_resource(id):
			continue
		var w := float(Inventory.item_def(id).get("weight", 1.0))
		var room := int(floor((mule_bag.capacity - mule_bag.weight()) / maxf(0.01, w)))
		var n := mini(int(bag.items[id]), room)
		if n > 0:
			bag.remove(id, n)
			mule_bag.add(id, n)
	quiet_bag -= 1


## Into town (or at the smelter): the mule's load comes into the bag to be sold, banked or smelted.
func unload_mule() -> void:
	if not has_mule() or mule_bag.items.is_empty():
		return
	quiet_bag += 1
	for id: String in mule_bag.items.keys():
		bag.add(id, int(mule_bag.items[id]))
	mule_bag.items.clear()
	quiet_bag -= 1


# --- The sheet's spells: self spells, clouds, novas, walls ----------------------------------------

var _armor_until := -1.0
var _armor_dr := 0.0
var _knock_cd := 0.0
var _zones: Array = []  # flame walls: {cells: [Vector2i], until, dps, burn, tick}; ice: {cells, until, slow, tick, mid, round}


func _knows(id: String, magery: float, mp: float) -> bool:
	return Spells.is_unlocked(id, magery, known_spells) and Spells.mana_cost(id, magery) <= mp


## A heal (badly hurt), Mage Armour (fight starting, none up, armour light enough) or Knock Back
## (a foe at arm's length, once every 8 seconds), or "".
func _self_spell(magery: float, mp: float, _target: Monster) -> String:
	if health_fraction() < 0.45:
		var missing := max_hp - hp
		for id in ["greater_heal", "heal"]:
			if _knows(id, magery, mp):
				var h: Array = Spells.at_magery(id, "heal", magery)
				if id == "heal" or missing >= float(h[0]):
					return id
	if is_caster() and clock >= _armor_until and _knows("mage_armour", magery, mp) and armor_allows_mage_armour(magery):
		return "mage_armour"
	if is_caster() and _knock_cd <= 0.0 and _knows("knock_back", magery, mp) and not _foes_near(cell, 1.5).is_empty():
		return "knock_back"
	return ""


## Mage Armour works over cloth (and light armour too at 100% Magery).
func armor_allows_mage_armour(magery: float) -> bool:
	var a := String(equipment.get("chest", ""))
	if a == "" or Gear.armor_value(a) <= 0.1:
		return true  # (bare, or only a shirt)
	var base := String(Gear.parse(a).get("base", ""))
	return base == "outfit_mage_chest" or (magery >= 100.0 and base == "outfit_leather_chest")


## The clouds, novas and walls: worth casting when they'd do more than the best plain blow.
func _best_area_or_dot(magery: float, intel: float, mp: float, target: Monster) -> String:
	var plain := Spells.choose(magery, intel, mp, target.hp, maxi(0, _foes_near(target.cell, 4.0).size() - 1), known_spells)
	var best := plain
	var best_v := Spells.expected_damage(plain, magery, intel, 1) if plain != "" else 0.0
	for s: Dictionary in Spells.defs():
		var id := String(s["id"])
		var kind := Spells.kind_of(id)
		if not (kind in ["hex", "dot", "nova", "arc", "line", "wall"]) or not _knows(id, magery, mp):
			continue
		if kind in ["hex", "dot"] and target._dot_left > 0.0:
			continue  # (already burning or poisoned)
		var around := _foes_near(cell, float(Spells.at_magery(id, "radius", magery))).size() if kind == "nova" else (_swept(id, target).size() if kind in ["arc", "line"] else 1)
		if kind in ["arc", "line"] and around < 2 and Spells.average_damage(id, magery, intel) > target.hp:
			continue  # (alone, a foe this weak is worth a smaller spell)
		if kind == "nova" and around < 2:
			continue  # a nova is for a crowd
		if kind == "wall" and Monster._chebyshev(target.cell, cell) < 2:
			continue  # no room to raise a wall between
		var v := Spells.expected_damage(id, magery, intel, around)
		if v > best_v * 1.15:
			best_v = v
			best = id
	return best if best != plain else ""


## Whom a lash or a wave of ice towards `target` catches: the target itself always.
func _swept(id: String, target: Monster) -> Array[Monster]:
	var s := Spells.spell(id)
	var way := Vector2(target.cell - cell)
	var reach := float(s["reach"])
	var out: Array[Monster] = [target]
	for m in _foes_near(cell, reach + 1.0):
		var off := Vector2(m.cell - cell)
		if m != target and (Spells.in_arc(off, way, reach, float(s["arc"])) if Spells.kind_of(id) == "arc" else Spells.in_line(off, way, reach, float(s["wide"]))):
			out.append(m)
	return out


## Casts one of the sheet's spells (not the plain blows, which _cast handles).
func _cast_special(id: String, target: Monster) -> void:
	var s := Spells.spell(id)
	var magery := skills.value("magery")
	var intel := float(stat("int"))
	var color := Color(String(s.get("color", "ffffff")))
	var boost := 1.0 + float(spell_bonus()["dmg"])
	match Spells.kind_of(id):
		"heal":
			var h: Array = Spells.at_magery(id, "heal", magery)
			var amount := _rng.randf_range(float(h[0]), float(h[1]))
			var before := hp
			hp = minf(max_hp, hp + amount)
			SpellFx.spawn(_world, "heal", position, [], color)
			FloatingText.spawn(_world, position, "+%d" % roundi(hp - before), Color("7ee07a"))
		"cure":
			SpellFx.spawn(_world, "cure", position, [], color)
		"armor":
			_armor_dr = float(Spells.at_magery(id, "dr", magery))
			var secs := float(Spells.at_magery(id, "seconds", magery))
			_armor_until = clock + secs
			SpellFx.spawn(self, "bubble", Vector2.ZERO, [secs], color)
		"knock":
			_knock_cd = 8.0
			var push := roundi(float(Spells.at_magery(id, "push", magery)))
			for m in _foes_near(cell, float(s.get("radius", 3.0))):
				var dir := Vector2(m.cell - cell)
				if dir == Vector2.ZERO:
					dir = Vector2(1, 0)
				var to := m.cell
				for i in range(push, 0, -1):
					var c := m.cell + Vector2i((dir.normalized() * i).round())
					if _world.is_walkable(c) and _world.generator.height_at(c) == _world.generator.height_at(m.cell) \
							and absf(_world.generator.surface_level(c) - _world.generator.surface_level(m.cell)) < 0.75:
						to = c
						break
				m.pushed_to(to)
			SpellFx.spawn(_world, "wave", position, [float(s.get("radius", 3.0))], color)
		"hex", "dot":
			if target == null or not is_instance_valid(target):
				return
			var secs := float(s.get("seconds", 5.0))
			var dps := 0.0
			if Spells.kind_of(id) == "hex":
				dps = Spells.average_damage(id, magery, intel) * boost / secs
			else:
				dps = float(Spells.at_magery(id, "dps", magery)) * boost * (1.0 + float(Spells.data()["damage_per_int"]) * intel)
			var dot_kind := "hex" if Spells.kind_of(id) == "hex" else "poison"
			var fx := String(s.get("fx", "cloud"))
			_pending.append({"t": Spells.flight(fx, Vector2(target.cell - cell).length()) if fx == "gas" else 0.35, "hits": [{"m": target, "dmg": 0, "dot": [dps, secs, dot_kind], "disarm": float(s.get("weaken", 0.0))}]})
			if fx == "gas":
				SpellFx.spawn(_world, "gas", position, [target.position, target, secs], color)
			else:
				SpellFx.spawn(_world, "cloud", target.position, [secs], color)
		"nova":
			var r := float(Spells.at_magery(id, "radius", magery))
			var dr: Array = Spells.damage_range(id, magery, intel)
			var hits: Array = []
			for m in _foes_near(cell, r):
				hits.append({"m": m, "dmg": roundi(_rng.randf_range(float(dr[0]), float(dr[1])) * boost), "slow": [float(s.get("slow", 0.4)), float(s.get("slow_seconds", 2.0))]})
			_pending.append({"t": 0.25, "hits": hits})
			SpellFx.spawn(_world, "nova", position, [r], color)
		"arc":
			if target == null or not is_instance_valid(target):
				return
			var burn: Array = Spells.damage_range(id, magery, intel)
			var lashed: Array = []
			for m in _swept(id, target):
				lashed.append({"m": m, "dmg": roundi(_rng.randf_range(float(burn[0]), float(burn[1])) * boost)})
			_pending.append({"t": Spells.flight("lash", 0.0), "hits": lashed})
			SpellFx.spawn(_world, "lash", position, [target.position, float(s["reach"]), float(s["arc"])] + lashed.map(func(h: Dictionary) -> Vector2: return (h["m"] as Monster).position).slice(1), color)
		"line":
			if target == null or not is_instance_valid(target):
				return
			_send_wave(id, s, target, magery, intel, boost, color)
		"wall":
			if target == null or not is_instance_valid(target):
				return
			# Three tiles across, a tile in front of the foe (on the caster's side), square to the line between.
			var dir := Vector2(cell - target.cell).normalized()
			var front := target.cell + Vector2i(dir.round())
			var side := Vector2i(Vector2(-dir.y, dir.x).round())
			var cells: Array[Vector2i] = [front - side, front, front + side, target.cell]
			var secs := float(s.get("seconds", 8.0))
			_zones.append({"cells": cells, "until": clock + secs, "dps": float(Spells.at_magery(id, "dps", magery)) * boost, "burn": float(s.get("burn_after", 3.0)), "tick": 0.0})
			var spots: Array = []
			for c in cells.slice(0, 3):
				spots.append(_world.map_to_local(c))
			spots.append(secs)
			SpellFx.spawn(_world, "wall", position, spots, color)


## Frost Wave: rolls from the caster over the target and on. Each foe is hit as it passes; the strip behind it stays ice for a while
## and slows those on it.
func _send_wave(id: String, s: Dictionary, target: Monster, magery: float, intel: float, boost: float, color: Color) -> void:
	var way := Vector2(target.cell - cell).normalized() if target.cell != cell else Vector2(1, 0)
	var speed := float(s["speed"])
	var cold: Array = Spells.damage_range(id, magery, intel)
	var slow: Array = [float(s["slow"]), float(s["slow_seconds"])]
	for m in _swept(id, target):
		var far := maxf(0.0, Vector2(m.cell - cell).dot(way))
		_pending.append({"t": 0.12 + far / speed, "hits": [{"m": m, "dmg": roundi(_rng.randf_range(float(cold[0]), float(cold[1])) * boost), "slow": slow}]})
	var ice := {}
	var side := way.orthogonal()
	var half := float(s["wide"]) * 0.5
	for i in range(1, int(float(s["reach"]) * 2.0) + 1):
		for j in range(-int(half * 2.0) + 1, int(half * 2.0)):
			ice[Vector2i((Vector2(cell) + way * i * 0.5 + side * j * 0.5).round())] = true
	_zones.append({"cells": ice.keys(), "until": clock + float(s["reach"]) / speed + float(s["ice_seconds"]), "slow": float(s["slow"]), "tick": float(s["reach"]) / speed,
		"mid": Vector2i((Vector2(cell) + way * float(s["reach"]) * 0.5).round()), "round": float(s["reach"]) * 0.5 + 2.0})
	SpellFx.spawn(_world, "frost_wave", position, [position + Vector2((way.x - way.y) * 32.0, (way.x + way.y) * 16.0) * float(s["reach"]), float(s["wide"]), speed, float(s["ice_seconds"])], color)


## Flame walls burn what stands in them (and a little after); Knock Back's wait runs down.
func _tick_zones(delta: float) -> void:
	if _knock_cd > 0.0:
		_knock_cd -= delta
	var i := 0
	while i < _zones.size():
		var z: Dictionary = _zones[i]
		if clock >= float(z["until"]):
			_zones.remove_at(i)
			continue
		z["tick"] = float(z["tick"]) - delta
		if float(z["tick"]) <= 0.0:
			z["tick"] = 0.5
			var cells: Array = z["cells"]
			if z.has("slow"):
				for m in _foes_near(z["mid"], float(z["round"])):
					if m.is_alive() and cells.has(m.cell):
						m.slow(float(z["slow"]), 0.8)
				i += 1
				continue
			for m in _foes_near(cells[1], 2.5):
				if cells.has(m.cell) and m.is_alive():
					m.take_hit(self, maxi(1, roundi(float(z["dps"]) * 0.5)))
					if m.is_alive():
						m.dot(float(z["dps"]) * 0.5, float(z["burn"]), "fire")
					else:
						_on_kill(m)
		i += 1


func mage_armour_up() -> bool:
	return clock < _armor_until and armor_allows_mage_armour(skills.value("magery"))


## Heal or Greater Heal, if the hero can cast one now (a spellbook in hand, the Magery and mana), else "".
func heal_spell_now() -> String:
	if not has_spellbook() or is_ghost:
		return ""
	var magery := skills.value("magery")
	var mp := mana() / maxf(0.1, 1.0 - float(spell_bonus()["mana"]))
	var missing := max_hp - hp
	for id in ["greater_heal", "heal"]:
		if _knows(id, magery, mp):
			var h: Array = Spells.at_magery(id, "heal", magery)
			if id == "heal" or missing >= float(h[0]):
				return id
	return ""


# --- Sex, hair and skin ---

var female := false
## Set before setup() when loading a save: the saved hero's data, for the first look.
var saved_look: Dictionary = {}
## Chosen at character creation (data/looks.json); "" = as the art is drawn.
var hair_style := ""
var hair_color := ""
var skin_color := ""


## Takes the hair and skin of a character-creation spec or a save.
func set_features(d: Dictionary) -> void:
	hair_style = String(d.get("hair_style", ""))
	hair_color = String(d.get("hair_color", ""))
	skin_color = String(d.get("skin_color", ""))
	if _sprite != null:
		_refresh_look()


## Switches the hero's look to the female build (or back).
func set_female(f: bool) -> void:
	female = f
	Gear.view_female = f  # (item names show this build's labels)
	if _sprite != null:
		_refresh_look()

