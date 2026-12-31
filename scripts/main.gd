extends Node2D
## Sets up the world, the home city (its buildings, props and townsfolk streamed in with the
## chunks by SettlementStreamer), hero, camera and HUD, and keeps chunks loaded around the hero.

## World seed for a new game. 0 picks a random one; a saved game keeps its own.
@export var world_seed: int = 0

var generator: WorldGenerator
var world: WorldMap
var hero: Hero
var camera: Camera2D
var hud: Hud
var spawner: MonsterSpawner
var pois: PoiManager
var city: SettlementStreamer
var city_art: CityArtLoader  # the home city's art still loading (a start away from it), else null
var jump_fade: TeleportScreen
const SETTLE_SECONDS := 8.0
var _start_poi: Dictionary = {}
var _heights_demo: Dictionary = {}  # --demo=heights: the stamped patch (HeightDemo.stamp)
var _heights_tour: Array[Vector2i] = []
var _heights_tour_i := 0
var darkness: CanvasModulate
var watch: WatchMode  # the camera composes while nobody touches (--watch=1), else null
var view3d: World3DView  # the 3D view (--view3d=1 or the setting), else null
var _in_3d := false
## Started from the menus: the loading is spread over frames behind Session's loading screen,
## with Main and everything in it standing still until it's done. (Developer launches load in one go.)
var _staged := false
## Set once everything is in place: no saving or catching up before.
var _loaded := false
var _loaded_msec := 0
var _cache_writer: WorldCache.Writer  # taking / writing the world cache (a table a frame, then a worker)
var _cache_regions := -1  # road regions made when the cache was last written (-1 = not yet)
var _cache_msec := 0


func _ready() -> void:
	_in_3d = World3DView.wanted()
	Lighting.on_2d = not _in_3d
	var world_cfg := GameData.load_json("res://data/world_gen.json")
	var hero_cfg := GameData.load_json("res://data/hero.json")

	# Saving: on for normal play; developer options (fixed seed, start spots, demos) play
	# a throwaway game that neither loads nor overwrites the save. --new starts over.
	# A character chosen in the menus comes with its own save file (Session autoload).
	var session := get_node_or_null("/root/Session")
	var new_spec: Dictionary = {}
	StreetTest.asked_for()
	if StreetTest.version > 0:  # (a world of its own that is never saved)
		_staged = session != null and session.loading_shown()
	elif session != null and String(session.save_path) != "":
		_save_path = String(session.save_path)
		new_spec = (session.new_character as Dictionary).duplicate()
		session.new_character = {}
		_save_enabled = true
		_staged = session.has_method("loading_shown") and session.loading_shown()
	if _staged:
		process_mode = Node.PROCESS_MODE_DISABLED  # (nothing ticks half-built; see _loading_done)
	else:
		_save_enabled = not _has_dev_args() and _user_arg("save-file") != ""
	if _user_arg("save-file") != "":
		_save_path = "user://" + _user_arg("save-file").get_file()
	if _user_arg("layout") != "":  # dev: --layout=9 plays a world with the towns of that layout version (a throwaway game)
		BuildingShape.set_layout_version(int(_user_arg("layout")))
	if _user_arg("new") != "" or OS.get_cmdline_user_args().has("--new"):
		SaveGame.delete(_save_path)
		WorldCache.delete(_save_path)
	var save := SaveGame.read(_save_path) if _save_enabled else {}
	# Time away to catch up on after loading: it is played out on the loading screen itself (owner 2026-12-08:
	# no second "catching up" screen), so the loading takes the first part of the bar and the catching up the rest.
	if _staged and not save.is_empty() and _now() - float(save.get("saved_at", _now())) >= MIN_AWAY_SECONDS:
		_load_share = LOAD_SHARE_WITH_CATCH_UP
	var seed_arg := _user_arg("seed")
	if seed_arg != "":
		world_seed = int(seed_arg)
	if not save.is_empty():
		world_seed = int(save["seed"])
	elif new_spec.has("seed"):
		world_seed = int(new_spec["seed"])
	if world_seed == 0:
		world_seed = randi_range(1, 2_000_000_000)
	print("Idle Realm: world seed ", world_seed, " (loaded save)" if not save.is_empty() else "")

	_prof("start")
	await _load_step("Shaping the land…", 0.05)
	var pre: Dictionary = {}
	if _staged and session.has_prefetch_for(_save_path, new_spec):  # "Continue": the world was made while the menu was open
		var t_wait := Time.get_ticks_msec()
		while session.prefetch_busy():
			await _load_step("Shaping the land…", 0.05 + 0.25 * minf(1.0, (Time.get_ticks_msec() - t_wait) / 5000.0))
		pre = session.take_prefetch()
		generator = pre["generator"]
	elif _staged:  # (on a worker thread: the loading screen keeps moving; nothing else runs meanwhile)
		var made: Array = []
		var cache_path := WorldCache.path_for(_save_path)
		var seed_now := world_seed
		await _run_staged(func() -> void:  # (a valid world cache makes it a good deal quicker; else the long way, and one is written later)
			made.append(WorldGenerator.new(seed_now, world_cfg, WorldCache.read(cache_path, seed_now))), "Shaping the land…", 0.05, 0.3, 5000.0)
		generator = made[0]
	else:
		generator = WorldCache.shared(world_seed, world_cfg)  # (made anew, unless a picture run keeps its worlds: IDLEREALM_TEST_CACHE)
	if _in_3d:
		generator.hills = RollingHills.new(generator)
		DesertCity.begin(generator)  # (a city round the hero is made before the 3D view opens: its houses must know their land)
	_prof("generator")
	Dungeons.async_prewarm = true  # cave and mine levels are made on worker threads ahead of the hero (joined in _exit_tree)
	if _user_arg("demo") == "heights":
		_heights_demo = HeightDemo.stamp(generator)

	# The townsfolk's sprite sheets are made on worker threads from here on, beside the roads and the hero
	# (they were waited for on their own further down).
	var looks: Array = []
	var looks_made: Array = []
	var looks_group := -1
	# Away from the home city, its art is loaded slowly during play instead (CityArtLoader).
	var start_cell: Variant = (save.get("hero", {}) as Dictionary).get("cell", generator.town.spawn_cell)
	var art_later := _staged and pre.is_empty() and start_cell is Vector2i and not CityArtLoader.is_near(generator.town, start_cell)
	if _staged and pre.is_empty() and not art_later:
		looks = SettlementStreamer.townsfolk_looks(generator.town).filter(func(l: Array) -> bool:
			return not HeroSprites.is_cached(l[0], l[1], HeroSprites.WALK_ONLY_COLUMNS))
		looks_made.resize(looks.size())
		looks_group = WorkerThreadPool.add_group_task(func(i: int) -> void:
			looks_made[i] = HeroSprites.build(looks[i][0], looks[i][1], HeroSprites.WALK_ONLY_COLUMNS), looks.size())

	if _staged:  # the roads round where the hero will stand, a slice a frame (as for a teleport): placing
		# the hero (restoring a save) would otherwise route them all at once
		var at: Variant = (save.get("hero", {}) as Dictionary).get("cell", generator.town.spawn_cell)
		if at is Vector2i:
			if pre.is_empty():  # what placing the hero draws (the waystones, the props' art); made ahead, these are too
				await _run_staged(func() -> void:
					generator.waystones.near(at, 90.0)
					if not art_later and not _in_3d:
						SettlementStreamer.warm_up_scenery(), "Laying the roads…", 0.3, 0.36, 3000.0)
			var t_roads := Time.get_ticks_msec()
			while not generator.roads.warm_step(at, 60000):
				await _load_step("Laying the roads…", 0.3 + 0.2 * minf(1.0, (Time.get_ticks_msec() - t_roads) / 4500.0))
	await _load_step("Loading the world map…", 0.5)
	world = WorldMap.new()
	world.name = "WorldMap"
	world.draws = not _in_3d
	world.setup(generator, world_cfg)
	_prof("world.setup")
	add_child(world)
	# Far chunks fill in over the first frames (and while walking): set before the hero is placed,
	# or restoring a save (a teleport to the saved spot) drew every chunk round it at once (~18 s).
	world.slice_unloads = true
	world.defer_draws = true
	GroundBlend.threaded = true
	if not save.is_empty():
		SaveGame.restore_world(world, save.get("world", {}))
	await _load_step("Placing your hero…", 0.52)  # (each big piece of placing the hero gets a frame of its own)

	# The hero starts in the town plaza (or in a chosen biome, for testing).
	hero = Hero.new()
	hero.name = "Hero"
	world.add_child(hero)  # inside the world so it Y-sorts with trees, buildings and NPCs
	var saved_hero: Dictionary = save.get("hero", {})
	var klass := Archetypes.resolve(new_spec) if not new_spec.is_empty() else {}
	hero.saved_look = saved_hero
	hero.setup(world, saved_hero.get("cell", _start_cell()), Archetypes.hero_config(hero_cfg, klass), world_seed)
	_prof("hero.setup")
	if not saved_hero.is_empty():
		await _load_step("Loading your hero's save…", 0.54)
		SaveGame.restore_hero(hero, saved_hero)
		world.farm_changed()
		_prof("restore_hero")
		await _load_step("Settling your hero in…", 0.56)
		_settle_into_city()
		_prof("settle")
	elif not klass.is_empty():
		Archetypes.apply(hero, klass, new_spec.get("stats", {}), String(new_spec.get("name", "")))
		hero.set_female(bool(new_spec.get("female", false)))
		hero.set_features(new_spec)
		var offered := HeroLook.outfits(hero.female)  # the outfit chosen at creation (the first offered by default)
		if not offered.is_empty():
			hero.wear_outfit(String(new_spec.get("outfit", (offered[0] as Dictionary)["id"])))
		hero.life.aspiration = ""  # the dream is chosen once the class, skills and stats are known
		hero.life.adopt_priorities()
		hero.adventure_log.entries.clear()
		hero.say("start", {"name": hero.hero_name})
		hero.say("start_kit", {"class": Archetypes.display_name(hero.archetype), "kit": Archetypes.kit_text(klass)})
		hero.say("act_start", {"act": hero.story.current_name()})

	if Upstairs.is_upstairs(hero.cell):  # (a game started upstairs: furnish that floor now)
		world.ensure_upstairs(hero.cell)
	if _user_arg("female") != "":  # dev: --female wears the female build
		hero.set_female(true)
	if _user_arg("look") != "":  # dev: --look=braid:c9a35c:6f4128 (hair style, hair colour, skin colour; parts may be empty)
		var parts := (_user_arg("look") + "::").split(":")
		hero.set_features({"hair_style": parts[0], "hair_color": parts[1], "skin_color": parts[2]})
	if _user_arg("weapon-tier") != "":  # dev: --weapon-tier=4 shows that look of the tiered weapons (gear.json "weapon_tiers")
		(Gear.data()["weapon_tiers"] as Dictionary)["shown"] = clampi(int(_user_arg("weapon-tier")), 1, 4)
		hero._refresh_look()
	if _user_arg("wear") != "":  # dev: --wear=outfit_plate_chest:iron_ore,outfit_plate_legs:copper_ore wears these pieces and no other clothes
		for slot: String in ["chest", "legs", "feet", "hands", "head", "waist"]:
			hero.equipment[slot] = ""
		for id in _user_arg("wear").split(","):
			var g := Gear.parse(id)
			if not g.is_empty():
				hero.equipment[String(g["slot"])] = id
		hero._refresh_look()
	if _user_arg("outfit") != "":  # dev: --outfit=nomad wears that whole outfit (cosmetic pieces, Meshy hero) and no other clothes
		for slot: String in ["chest", "legs", "feet", "hands", "head", "waist", "ring", "ring2"]:
			hero.equipment[slot] = ""
		hero.wear_outfit(_user_arg("outfit"))
	hero.enable_hero3d(int(_user_arg("hero3d")))  # (--hero3d=256: that frame size; 0 = as sharp as the graphics quality setting says)
	if _user_arg("hero3d-tint") != "" and hero._hero3d != null:
		hero._hero3d.set_armor_tint(Color(0.14, 0.50, 1.0), 0.88, 1.75)
		hero._hero3d.set_weapon_tint(Color(1.0, 0.88, 0.14), 0.90, 1.95)
	if _user_arg("hero3d-reel") != "" and hero._hero3d != null:
		hero._hero3d.start_demo_reel(hero)
	if _user_arg("hero3d-capture") != "" and hero._hero3d != null:  # dev: pictures of an installed outfit (docs/outfit_install_guide.md)
		var capture: Node = (load("res://tools/hero3d_outfit_capture.gd") as GDScript).new()
		capture.call("setup", hero, _user_arg("hero3d-capture"), _user_arg("hero3d-outfit"), _user_arg("female") != "0")
		add_child(capture)
	if _user_arg("stations-capture") != "":  # dev: fast single-launch capture of all crafting stations
		var sc: Node = (load("res://tools/stations_capture.gd") as GDScript).new()
		sc.call("setup", self, hero, _user_arg("stations-capture"))
		add_child(sc)

	camera = Camera2D.new()
	# Default limits stop at 10 million pixels; dungeons live well out from the origin.
	camera.limit_left = -2_000_000_000
	camera.limit_top = -2_000_000_000
	camera.limit_right = 2_000_000_000
	camera.limit_bottom = 2_000_000_000
	camera.name = "Camera"
	var base_zoom := ArtScale.zoom(GameData.num(hero_cfg, "camera_zoom", 1.0))  # x art_scale (data/art.json)
	var zoom := base_zoom
	if _user_arg("zoom") != "":
		zoom = ArtScale.zoom(float(_user_arg("zoom")))  # developer option: a multiplier on the art scale; zoom out for overview screenshots
	_zoom_out_limit = minf(base_zoom, zoom)  # the starting view is the furthest out
	if not _has_dev_args():
		Settings.migrate_zoom()  # a zoom saved for the old, closer default is dropped once
	var saved_zoom: Variant = Settings.get_value("zoom_level")
	if saved_zoom is float and not _has_dev_args():
		zoom = clampf(float(saved_zoom), _zoom_out_limit, _zoom_in_limit)
	camera.zoom = Vector2(zoom, zoom)
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 6.0
	hero.add_child(camera)
	camera.make_current()
	if _in_3d:
		view3d = World3DView.new()
		view3d.setup(world, hero, camera)
		add_child(view3d)
	_prof("camera")
	await _load_step("Waking your hero…", 0.58)

	jump_warmer = JumpWarmer.new()
	jump_warmer.name = "JumpWarmer"
	jump_warmer.prepare = func(to: Vector2i, budget: int, full: bool) -> bool:
		if not world.prepare_jump(to, budget, false):  # (the chunks are drawn in after arriving: WorldMap.defer_next_update)
			return false
		var ts := Time.get_ticks_usec()
		var sheets_ok := spawner.prewarm_near(to)  # (a worker thread builds them, one kind at a time)
		Prof.add("jump.sheets", ts)
		return sheets_ok
	jump_warmer.targets = hero.jump_targets
	add_child(jump_warmer)
	death_fade = DeathFade.new()
	death_fade.name = "DeathFade"
	death_fade.prepare = func(to: Vector2i, budget: int) -> bool: return world.prepare_jump(to, budget, false) and spawner.prewarm_near(to) and world.jump_ready(to, false)
	add_child(death_fade)
	hero.death_gate = death_fade.begin
	hero.jump_warm = jump_warmer.is_warm
	hero.jump_want = jump_warmer.want
	hero.jump_gate = jump_warmer.begin  # far jumps: warmed in the background, the rest while the hero channels
	jump_fade = TeleportScreen.new()
	jump_fade.name = "JumpFade"
	add_child(jump_fade)
	hero.fade_gate = jump_fade.begin
	for fade: DeathFade in [death_fade, jump_fade]:
		fade.started = func() -> void: hero.veiled = true
		fade.settled = _arrival_drawn
		fade.finished = func() -> void: hero.veiled = false
	var night := DeathFade.new()  # a night's sleep: black for two seconds, then it is morning
	night.name = "SleepFade"
	add_child(night)
	night.make_plain(0.8)
	night._hold_s = 2.0
	night.started = func() -> void: hero.veiled = true
	night.finished = func() -> void: hero.veiled = false
	hero.sleep_gate = func(go: Callable) -> void: night.begin(hero.cell, go)
	jump_fade.wait_for(_arrival_drawn)
	jump_fade.progress = func() -> float: return world.view_progress(world.view_chunks(_view_rect()))

	hud = Hud.new()
	hud.name = "Hud"
	add_child(hud)
	hud.set_priorities(hero.priorities, hero.direction_priorities)
	# The hero runs its own life: the player only ticks what it may spend time on (no direction sliders).
	for d: String in hero.direction_priorities:
		hero.direction_priorities[d] = 0.0
	hero.life.autonomy = true
	hero.life.apply()
	hud.set_interests(hero.life.interests)
	hud.interest_changed.connect(func(key: String, on: bool) -> void:
		hero.set_interest(key, on)
		hud.set_interests(hero.life.interests)
		hud.show_life(hero))
	hud.show_orders(hero)
	hud.orders_changed.connect(func(d: Dictionary) -> void:
		hero.set_orders(d)
		hud.show_orders.call_deferred(hero)  # (rebuilt after the press that changed it)
		hud.show_life(hero))
	hero.life.changed.connect(func() -> void: _stats_dirty = true)
	hud.minimap.setup(world, hero)
	hud.show_character(hero.hero_name, hero.personality.traits)
	hud.map_view.setup(world, hero)
	print("Idle Realm: hero %s — %s" % [hero.hero_name, ", ".join(hero.personality.traits.map(func(t: Dictionary) -> String: return "%s (%s)" % [t["name"], t["intensity"]]))])

	hero.activity_changed.connect(hud.set_activity)
	hero.work_message.connect(func(text: String) -> void: hud.system_message(text, Color.WHITE))
	hero.item_message.connect(func(text: String, color: Color) -> void: hud.system_message(text, color))
	hero.scroll_found.connect(func(id: String) -> void: hud.show_notice("Spell Scroll found!", "%s found a Spell Scroll: %s.\n\n%s\n\nLearn it from the Spells tab." % [hero.hero_name, String(Spells.spell(id)["name"]), String(Spells.spell(id).get("text", ""))]))
	hero.cell_changed.connect(_on_hero_cell_changed)
	Building.note_hero_cell.call_deferred(get_tree(), hero.cell)  # in case the hero starts indoors
	hud.direction_priority_changed.connect(hero.set_direction_priority)
	hud.priority_changed.connect(hero.set_priority)
	hero.plan_changed.connect(_on_plan_changed)
	hero.boss_event_started.connect(_on_boss_event_started)
	hero.boss_event_resolved.connect(_on_boss_event_resolved)
	hud.watch_boss_pressed.connect(_commence_boss)
	hud.return_to_boss_pressed.connect(_on_return_to_boss_pressed)
	hud.boss_return_declined.connect(_on_boss_return_declined)
	hud.equip_requested.connect(func(id: String) -> void:
		if hero.player_equip(id):
			_refresh_panels())
	hud.withdraw_requested.connect(func(id: String) -> void:
		if hero.withdraw(id):
			_refresh_panels())
	hud.unequip_requested.connect(func(slot: String) -> void:
		if hero.player_unequip(slot):
			_refresh_panels())
	hud.exit_to_menu_pressed.connect(_exit_to_menu)
	hud.dev_mode_toggled.connect(hero.set_dev_mode)
	hud.tabs_toggled.connect(func(_open: bool) -> void: _frame_camera())
	if bool(Settings.get_value("dev_mode")):
		hero.set_dev_mode(true)
	hud.zoom_step.connect(_on_zoom_step)
	if view3d != null and WatchMode.wanted() > 0.0:
		watch = WatchMode.new()
		watch.may = func() -> bool: return not hud.tabs_open and not hud.is_asking() and not hero.is_ghost and not hero.dev_mode and not _catching_up and not death_fade.is_busy() and not jump_warmer.is_channelling()
		watch.setup(hero, hud, camera, view3d, _zoom_out_limit)
		add_child(watch)
	hud.set_zoom_limits(camera.zoom.x < _zoom_in_limit - 0.01, camera.zoom.x > _zoom_out_limit + 0.01)
	hud.item_selected.connect(_refresh_panels)
	hud.sell_toggled.connect(func(id: String) -> void:
		hero.toggle_sell(id)
		_refresh_panels())
	# Boss battles pause the world; Main and the HUD keep running to show the banner.
	if not _staged:
		process_mode = Node.PROCESS_MODE_ALWAYS
	hero.stats_changed.connect(func() -> void: _stats_dirty = true)
	hero.adventure_log.entry_added.connect(hud.add_log_entry)
	hero.skills.skill_gained.connect(func(id: String, amount: float, value: float) -> void:
		hud.skill_gain_message(Skills.display_name(id), amount, value))
	hero.adventure_log.entry_added.connect(_on_log_entry_for_messages)
	for entry in hero.adventure_log.entries:  # lines written before the HUD existed
		hud.add_log_entry(entry)
	_prof("hud+wiring")
	_refresh_panels()
	_prof("refresh_panels")
	if _user_arg("demo") == "boss":
		call_deferred("_demo_boss")
	elif _user_arg("demo") == "bog_witch":
		call_deferred("_demo_bog_witch")
	elif _user_arg("demo") == "spells":
		_demo_spells()
	elif _user_arg("demo") == "crimson_wendigo":
		call_deferred("_demo_crimson_wendigo")
	elif _user_arg("start") == "wendigo_boss":
		call_deferred("_frame_wendigo_boss")
	elif _user_arg("demo") == "retreat":
		call_deferred("_demo_retreat")
	elif _user_arg("demo") == "quests" or _user_arg("demo") == "questmap":
		# A few quests of different rarities for screenshots.
		get_tree().create_timer(0.4).timeout.connect(_demo_quests)
	elif _user_arg("demo") == "found":
		get_tree().create_timer(0.5).timeout.connect(func() -> void: FoundFlourish.spawn(hero, Vector2.ZERO, "quest_keepsake", Color("ffd34a"), "Found: cracked spectacles"))
	elif _user_arg("demo") == "zoomin":
		get_tree().create_timer(0.3).timeout.connect(func() -> void:
			_on_zoom_step(1)
			_on_zoom_step(1))
	elif _user_arg("demo") == "maptap":
		# The Map tab with a spot selected (for screenshots).
		hud.open_tab("Map")
		get_tree().create_timer(0.5).timeout.connect(func() -> void: hud.map_view.select_cell(hero.cell + Vector2i(14, -9)))
	elif _user_arg("demo") == "popups":
		# A few things coming and going, to see the popups above the hero.
		get_tree().create_timer(2.0).timeout.connect(func() -> void:
			hero.bag.add("salmon", 2)
			hero.bag.remove("bandage", 3)
			hero.gold += 25
			hero.bag.add("tuna"))
	elif _user_arg("demo") == "tasks":
		# The Hero tab scrolled down (for screenshots).
		get_tree().create_timer(1.0).timeout.connect(func() -> void: (hud._pages["Hero"] as ScrollContainer).scroll_vertical = int(_user_arg("scroll")) if _user_arg("scroll") != "" else 330)
	elif _user_arg("demo") == "spell":
		# Casts a spell (--spell=fireball) or a special attack (--special=whirlwind) at goblins, for screenshots.
		get_tree().create_timer(0.6).timeout.connect(_demo_spell)
	elif _user_arg("demo") == "heights" and not _heights_demo.is_empty():
		# The height test patch: with --at=... the hero stands still there (screenshots);
		# otherwise they walk a loop up the ramp, up the stairs, and back down.
		if _user_arg("at") != "":
			hero.set_process(false)
		else:
			_heights_tour = HeightDemo.tour(_heights_demo)
	elif _user_arg("demo") == "fishing":
		# A fishing rod and nothing but fishing to do (for screenshots).
		hero.bag.add("fishing_rod")
		for k: String in hero.priorities:
			hero.priorities[k] = 0.0
		hero.priorities["gather"] = 100.0
		hero.priorities["fishing"] = 100.0
	elif _user_arg("demo") == "craft":
		# Nothing to do but work at one station (--station=blacksmith|carpenter|bowyer|tailor, default blacksmith; --station=smelter
		# smelts ore; combine with --start=<same building> to begin inside it): the hero walks to the workshop and works, for screenshots and GIFs.
		var st := _user_arg("station") if _user_arg("station") != "" else "blacksmith"
		for k: String in hero.priorities:
			hero.priorities[k] = 0.0
		hero.priorities["craft"] = 100.0
		var smelt := st == "smelter"
		if smelt:
			st = "blacksmith"
			hero.bag.add("iron_ore", 20)
		hero.priorities[String(Crafting.STATION_SLIDER[st])] = 100.0
		hero.skills.values[String(Crafting.STATION_SKILL[st])] = 40.0
		hero.bank_gold = 3000
		hero.gold = 0
		if not smelt and Crafting.buyable_material(st) != "":
			hero.bag.add(Crafting.buyable_material(st), 30)  # (something to work on)
	if _user_arg("night") != "":  # start at nightfall, standing by the tavern (for screenshots)
		hero.life.day_offset = 0.0
		hero.clock = 1560.0
		var tv := generator.town.service_nearest("tavern", generator.town.spawn_cell, {"reachable": false})
		if not tv.is_empty():
			hero.teleport(tv["inside"])
	if _user_arg("hour") != "":  # developer option: start at this hour of the 24 h day (dusk falls about 19.3-20, night until 24)
		hero.life.day_offset = (World3DView.share_of(float(_user_arg("hour"))) if _in_3d else float(_user_arg("hour")) / 24.0) * float(Life.data()["day_seconds"]) - hero.clock
	if _user_arg("use") != "":
		_demo_use(_user_arg("use"))  # dev: --start=<building> --use=<station piece> works that piece (screenshots)
	if _user_arg("do") != "":
		_demo_do.call_deferred(_user_arg("do"))  # dev: --do=mining|lumberjacking|fishing|drink: at work at the nearest place for it (screenshots)
	if _user_arg("still") != "":
		hero.set_process(false)  # dev: --still=1 keeps the hero where it starts (screenshots)
	if _user_arg("horse") != "":
		hero.buy_horse(_user_arg("horse"))  # developer option: start with a horse
	if _user_arg("house") != "":
		_demo_house(_user_arg("house"))
	if _user_arg("stall") != "":
		_demo_stall()
	if _user_arg("forage") != "":
		_demo_forage(_user_arg("forage"))
	get_viewport().size_changed.connect(_frame_camera)

	# The hero knows their home town from the start.
	darkness = CanvasModulate.new()  # tints the world (not the HUD); darkens underground
	darkness.name = "Darkness"
	add_child(darkness)
	var lights := Lighting.new()  # torches, lanterns and lit windows glow through the dark
	lights.name = "Lights"
	add_child(lights)
	hero.make_lights()  # a faint glow, the torch (lit when dark) and any light trinket

	pois = PoiManager.new()
	pois.name = "Locations"
	add_child(pois)
	pois.setup(world, hero)
	if view3d != null:
		view3d.listen(pois)
	_prof("pois.setup")
	_tell_the_time()  # (a game that opens at night finds its people where they are at night)
	city = SettlementStreamer.new()
	city.name = "City"
	add_child(city)
	var warmed := false
	if not pre.is_empty():  # made ahead with the world
		for i in (pre["looks"] as Array).size():
			HeroSprites.put_cached(pre["looks"][i][0], pre["looks"][i][1], pre["built"][i], HeroSprites.WALK_ONLY_COLUMNS)
		warmed = true
	elif art_later:
		warmed = true  # (loaded as it goes: see below)
	elif _staged:  # the city's art (prop atlases, building kit, townsfolk looks: seconds) on worker threads
		if not save.has("hero") and not _in_3d:  # (else done before the hero was placed)
			await _run_staged(SettlementStreamer.warm_up_scenery, "Placing buildings and props…", 0.6, 0.7, 3000.0)
		var t_looks := Time.get_ticks_msec()
		while not WorkerThreadPool.is_group_task_completed(looks_group):
			await _load_step("Dressing the townsfolk…", 0.7 + 0.15 * minf(1.0, (Time.get_ticks_msec() - t_looks) / 3000.0))
		WorkerThreadPool.wait_for_group_task_completion(looks_group)
		for i in looks.size():
			HeroSprites.put_cached(looks[i][0], looks[i][1], looks_made[i], HeroSprites.WALK_ONLY_COLUMNS)
		warmed = true
	city.setup(world, generator.town, warmed)
	if view3d != null:
		view3d.listen(city)
	if art_later:
		city_art = CityArtLoader.new()
		city_art.name = "CityArt"
		add_child(city_art)
		city_art.setup(generator.town, not _in_3d)
	_prof("city.setup")

	spawner = MonsterSpawner.new()
	spawner.name = "Monsters"
	add_child(spawner)
	spawner.setup(world, hero)
	hero.spawner = spawner
	spawner.slice_spawns = true  # (the first load above was whole; from here chunks spawn a few slots a frame)
	if _user_arg("monster") != "":
		_place_monsters(_user_arg("monster").split(","))
	if not _staged:
		_set_pausable()

	_prof("pois+spawner")
	await _load_step("Routing the roads nearby…", 0.9)
	generator.roads.warm_around(hero.cell)  # route the roads round the start now, not as hitches in the first seconds
	_prof("roads warm")
	await _load_step("Opening the shops…", 0.93)
	# The hero's first decision looks up the tavern and the guilds: build those walk fields now, not as a hitch at frame 10.
	for svc: String in ["tavern", "warriors_guild", "rangers_guild", "mages_guild", "bank"]:
		hero.service_building(svc)
	generator.town.service_nearest("tavern", hero.cell, {"interiors": generator.interiors})  # (what Brain._taverns asks for the home city)
	_prof("services warm")
	world.update_around(hero.cell)
	_prof("update_around")
	city.flush(1)  # the city round the hero at once; the rest streams in over the next frames
	_prof("city.flush")
	var town_cells := world.exploration.reveal_rect(generator.town.clearing)
	_prof("reveal")
	world.cells_revealed.emit(town_cells)
	_prof("revealed")  # the minimap and the Map tab show the city from the start
	if not _start_poi.is_empty():
		world.update_around(hero.cell)
		world.reveal_rect(_start_poi["rect"])  # dev option: show the whole location
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	_prof("on_hero_moved")
	_frame_camera()
	if _user_arg("tab") != "":
		hud.open_tab(_user_arg("tab").capitalize())
		if _user_arg("orders") != "":
			hero.set_orders({"focus": "combat", "combat": "" if _user_arg("orders") == "none" else _user_arg("orders")})  # (screenshots: an order in force)
		if _user_arg("scroll") != "" and hud._pages.has(_user_arg("tab").capitalize()):
			var pg: Control = hud._pages[_user_arg("tab").capitalize()]
			get_tree().create_timer(1.5).timeout.connect(func() -> void: (pg as ScrollContainer).scroll_vertical = int(_user_arg("scroll")))
	hud.set_activity(hero.activity)

	if _staged:  # all the ground the screen can show, so nothing pops in once the game opens
		var chunks := world.view_chunks(_view_rect())
		var t_view := Time.get_ticks_msec()
		while not world.finish_view(chunks) and Time.get_ticks_msec() - t_view < 30000:
			await _load_step("Drawing the land and placing scenery…", 0.95 + 0.04 * minf(1.0, (Time.get_ticks_msec() - t_view) / 3000.0))
		city.flush_chunks(chunks)
		if view3d != null:
			await view3d.choose_step()
		_prof("view drawn")
	_loading_done()
	# A short while of carrying on with what the hero was doing. (After time away this waits until the
	# catching up is over: see _catch_up.)
	var away_now := _now() - float(save.get("saved_at", _now())) if not save.is_empty() else 0.0
	if _staged and away_now < MIN_AWAY_SECONDS:
		hero.settle(SETTLE_SECONDS, saved_hero.get("plan", {}))
	# Time away: the boss event (if one was waiting) and offline progress.
	if not save.is_empty():
		var extra := float(_user_arg("away")) if _user_arg("away") != "" else 0.0  # testing: pretend longer away
		_catch_up(_now() - float(save.get("saved_at", _now())) + extra, saved_hero.get("boss_event", {}))
		_offer_boss_return()  # a retreat while away, or one from before
	elif _user_arg("offline") != "":
		_catch_up(float(_user_arg("offline")), {})  # dev option: pretend we were away
	var autosave := Timer.new()
	autosave.name = "Autosave"
	autosave.wait_time = AUTOSAVE_SECONDS
	autosave.process_mode = Node.PROCESS_MODE_ALWAYS
	autosave.timeout.connect(save_game)
	add_child(autosave)
	autosave.start()
	_prof("before save")
	save_game()
	_update_info()
	_prof("ready end")
	if StreetTest.version > 0:
		add_child(StreetTest.new(self))
	if _user_arg("reveal") != "":  # dev: --reveal=R reveals a wide radius around the hero (for dungeon overview shots)
		world.reveal(hero.cell, maxi(8, int(_user_arg("reveal"))))
	if _user_arg("shot") != "":  # dev: --shot=C:/tmp/x.png[@seconds] saves the screen and quits
		var spec := _user_arg("shot").split("@")
		var wait := float(spec[1]) if spec.size() > 1 else 4.0
		get_tree().create_timer(wait).timeout.connect(func() -> void:
			if view3d != null:  # (a slow machine has not shown everything yet)
				for i in 40:
					if world.finish_view(world.view_chunks(_view_rect()), 400000):
						break
					await get_tree().process_frame
				view3d.ground.grass.work(Vector2(hero.cell), 0)
				for i in 3:
					await get_tree().process_frame
			get_viewport().get_texture().get_image().save_png(spec[0])
			get_tree().quit())


## Of the loading bar, the share the loading itself fills (the rest is for catching up on time away).
const LOAD_SHARE_WITH_CATCH_UP := 0.75
var _load_share := 1.0
## The catching up keeps the loading screen up (see _catch_up).
var _keep_loading_screen := false


## Started from the menus: says what is being done on the loading screen, and lets it be drawn.
func _load_step(step: String, done: float) -> void:
	if not _staged:
		return
	get_node("/root/Session").show_loading("", step, done * _load_share)
	await get_tree().process_frame


## Runs `job` on a worker thread while the loading screen keeps drawing; the bar moves from `from`
## towards `to` over about `expect_msec`. Nothing else runs meanwhile (Main stands still).
func _run_staged(job: Callable, step: String, from: float, to: float, expect_msec: float) -> void:
	var task := WorkerThreadPool.add_task(job)
	var t0 := Time.get_ticks_msec()
	while not WorkerThreadPool.is_task_completed(task):
		await _load_step(step, lerpf(from, to, minf(1.0, (Time.get_ticks_msec() - t0) / expect_msec)))
	WorkerThreadPool.wait_for_task_completion(task)


func _set_pausable() -> void:
	for n: Node in [world, spawner, pois, city]:
		n.process_mode = Node.PROCESS_MODE_PAUSABLE


## Everything is in place: the game starts ticking and the loading screen comes down
## (a "catching up" screen may follow straight away).
func _loading_done() -> void:
	_loaded = true
	_loaded_msec = Time.get_ticks_msec()
	if not _staged:
		return
	process_mode = Node.PROCESS_MODE_ALWAYS  # (boss battles pause the world; Main and the HUD keep running)
	_set_pausable()
	if _load_share < 1.0:
		_keep_loading_screen = true  # the catching up follows on this screen and takes it down
		return
	get_node("/root/Session").hide_loading()


## Developer options after `--` on the command line:
##   --seed=12345          fixed world seed
##   --start-biome=swamp   start the hero in a walkable cell well inside that biome
##   --tab=character       open a HUD tab at start (for screenshots)
##   --torch=N             (with --start=mine:L) start two cells in front of the Nth wall torch
##   --start=mountain      start the hero at the nearest mountain face (also: quarry)
##   --start=field         start inside a farm field's crops (walk through them; ground sway)
##   --start=shore         start the hero at the nearest lake shore (with --demo=fishing: fishing there)
##   --start=beach         start on the nearest sea beach (draugr country)
##   --monster=a,b         place these monster kinds a few cells from the hero (screenshots)
##   --start=oasis        start the hero right beside a lush desert oasis (pool, palms, reeds, ferns)
##   --start=desert_dunes  start in deep open desert right beside a tall sweeping dune ridge
##   --start=desert_ruin   start the hero right beside a sunken sandstone ruin (--ruin-kind=ruin_fallen_shrine to filter kind)
##   --zoom=0.4            camera zoom (overview screenshots)
##   --watch=1             watch mode after 40 s without a touch (--watch=5: after 5 s)
##   --view3d=1            the new 3D view (0: the 2D one), whatever the setting says; --grid3d=1 draws the cells in both
##   --hour=19.7           start at that hour of the day (dusk ~19.7, night 20+; for lighting screenshots)
##   --shot=C:/tmp/a.png@6 save a screenshot after 6 seconds, then quit
##   --start=blacksmith    ...or inside a town building (bank, healer, tailor, castle...; --outside=1: in the street before it)
##   --start=gate          ...or on the main street just outside the city's main gate (--outside=N cells out)
##   --start=castle_road   ...or on the main street up to the castle (--outside=N cells below its door)
##   --start=island        ...or in the street before the biggest planted island (open cities; --outside=N: N cells to the side)
##   --still=1             the hero stands still where it starts (screenshots)
##   --start=camp          ...or at a location: cemetery, fort, camp, swamp_grotto, corrupted_oasis
##   --start=cave          ...or inside a dungeon: meadow_crypt, crypt, cave[:level], mine[:level], bog_cave[:level], bog_boss, corrupted_cave[:level], wendigo_boss
##   --demo=boss           start a boss event at once (to see the banner)
##   --demo=spells         every spell effect in turn round the hero, one in 1.5 s, as a cast in play makes them (after 3 s)
##   --demo=bog_witch      jump to bog_cave floor 3 and start the Bog Witch boss fight immediately
##   --demo=crimson_wendigo jump to corrupted_oasis floor 3 and start the Crimson Wendigo boss fight immediately
##   --demo=retreat        ...and have it time out at once (to see the "Return to the boss" offer)
##   --demo=heights        a height-level test patch by the spawn (terrace, ramp, plateau, stairs,
##                         cliffs); the hero walks up and down it. --at=top|foot|terrace|ramp|stairs|behind
##                         stands the hero still at that spot instead (screenshots)
##   --stall=1             the hero has rented the market stall and laid wares on it
##   --house=villa         start with a house of that tier (cottage, stone_house, villa, tower, keep)
##   --forage=aloe         start by the nearest wild plant of that id (Foraging)
##   --farm=1              ...and every crop and fruit tree of its land planted at mixed stages (with --house)
##   --horse=riding_horse  start with a horse of that breed (pony, riding_horse, destrier)
##   --offline=3600        pretend the hero was away this many seconds (shows the summary)
##   --new                 start a new game, replacing the save
##   --nosave              play without loading or saving
##   --save-file=x.dat     use another save file in user:// (the boot check uses this)
##   --away=7200           when loading, pretend the game was closed this much longer
## Any developer option except --new, --save-file and --away plays a throwaway game that
## neither loads nor overwrites the save.
func _user_arg(key: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--%s=" % key):
			return a.get_slice("=", 1)
	return StreetTest.arg(key)


func _start_cell() -> Vector2i:
	if not _heights_demo.is_empty():
		return HeightDemo.start_cell(_heights_demo, _user_arg("at"))
	if _user_arg("cell").contains(","):  # dev: --cell=x,y starts at the nearest walkable cell to it (wall shots)
		var cp := _user_arg("cell").split(",")
		var c0 := Vector2i(int(cp[0]), int(cp[1]))
		for r in range(0, 12):
			for dy in range(-r, r + 1):
				for dx in range(-r, r + 1):
					if generator.is_walkable(c0 + Vector2i(dx, dy)):
						return c0 + Vector2i(dx, dy)
	var want := _user_arg("start")
	var demo := _user_arg("demo")
	if want == "" and demo == "bog_witch":
		want = "bog_boss"
	elif want == "" and demo == "crimson_wendigo":
		want = "wendigo_boss"
	if want == "wendigo_boss" or want == "corrupted_cave" or want.begins_with("corrupted_cave:"):
		var target_lvl := 1
		var near_boss := want == "wendigo_boss"
		if want.begins_with("corrupted_cave:"):
			target_lvl = maxi(1, int(want.get_slice(":", 1)))
		var best_p := _find_nearest_corrupted_oasis()
		if not best_p.is_empty():
			var d: Dictionary = best_p.get("dungeon", {})
			if not d.is_empty():
				var max_lvl := int(d["levels"])
				var lvl := max_lvl if near_boss else clampi(target_lvl, 1, max_lvl)
				var lay := generator.dungeons.level(best_p["id"], lvl)
				if not lay.is_empty():
					if near_boss:
						var br: Rect2i = lay.get("boss_room", Rect2i())
						if br.has_area():
							var spot := _pick_wendigo_boss_entry(lay, br)
							print("Idle Realm: starting inside %s level %d boss sanctum at %s" % [d["name"], lvl, spot])
							return spot
					if _user_arg("decline") != "" and lay.has("down"):
						return generator.dungeons.arrival_in(lay, true)
					if _user_arg("torch") != "":
						var seen_t := 0
						for t: Dictionary in lay.get("torches", []):
							if MineProps.facing(t["face"] as Vector2i) != "" and MineWalls.cell_state(lay["floor_cells"] as Dictionary, t["cell"] as Vector2i) == MineWalls.T:
								seen_t += 1
								if seen_t >= int(_user_arg("torch")):
									return (t["cell"] as Vector2i) + (t["face"] as Vector2i) * 2
					print("Idle Realm: starting inside %s (level %d/%d)" % [d["name"], lvl, max_lvl])
					return generator.dungeons.start_cell(best_p["id"], lvl)
	if want == "corrupted_oasis":
		var co_p := _find_nearest_corrupted_oasis()
		if not co_p.is_empty():
			_start_poi = co_p
			var c: Vector2i = co_p["center"]
			var d_start := int(_user_arg("dist")) if _user_arg("dist") != "" else 2
			for d in range(d_start, 8):
				if generator.is_walkable(c + Vector2i(0, d)):
					print("Idle Realm: starting at %s (corrupted_oasis, radius %d)" % [co_p["name"], co_p["radius"]])
					return c + Vector2i(0, d)
	if want == "bog_boss" or want == "bog_cave" or want.begins_with("bog_cave:"):
		var target_lvl := 1
		var near_boss := want == "bog_boss"
		if want.begins_with("bog_cave:"):
			target_lvl = maxi(1, int(want.get_slice(":", 1)))
		for r in range(200, 6000, 200):
			var best_p := {}
			var best_d2 := INF
			for p in generator.pois.pois_in_rect(Rect2i(-r, -r, r * 2, r * 2)):
				var d: Dictionary = p.get("dungeon", {})
				if not d.is_empty() and String(d.get("type", "")) == "bog_cave":
					var d2 := Vector2(p["center"] as Vector2i).length_squared()
					if d2 < best_d2:
						best_d2 = d2
						best_p = p
			if not best_p.is_empty():
				var d: Dictionary = best_p["dungeon"]
				var max_lvl := int(d["levels"])
				var lvl := max_lvl if near_boss else clampi(target_lvl, 1, max_lvl)
				var lay := generator.dungeons.level(best_p["id"], lvl)
				if lay.is_empty():
					continue
				if near_boss or lvl == max_lvl:
					var br: Rect2i = lay.get("boss_room", Rect2i())
					if br.has_area():
						var spot := _pick_bog_boss_entry(lay, br)
						print("Idle Realm: starting inside %s level %d near boss chamber at %s" % [d["name"], lvl, spot])
						return spot
				print("Idle Realm: starting inside %s (level %d/%d)" % [d["name"], lvl, max_lvl])
				return lay["up"]
	var want_level := 1  # (--start=mine:2 starts at level 2's entry, the bottom of the way down)
	if want.begins_with("mine:") or want.begins_with("cave:"):
		want_level = maxi(1, int(want.get_slice(":", 1)))
		want = want.get_slice(":", 0)
	if want in ["meadow_crypt", "crypt", "cave", "mine", "beginner"]:
		for r in range(200, 4000, 200):
			for p in generator.pois.pois_in_rect(Rect2i(-r, -r, r * 2, r * 2)):
				var d: Dictionary = p.get("dungeon", {})
				if not d.is_empty() and d["type"] == want:
					var lvl_now := clampi(want_level, 1, int(d["levels"]))
					var first := generator.dungeons.level(p["id"], lvl_now)
					print("Idle Realm: starting inside %s (level %d of %d)" % [d["name"], lvl_now, d["levels"]])
					if _user_arg("torch") != "" and not first.is_empty():  # dev: --torch=N starts two cells in front of the Nth wall torch of the level
						var seen := 0
						for t: Dictionary in first.get("torches", []):
							if MineProps.facing(t["face"] as Vector2i) != "" and MineWalls.cell_state(first["floor_cells"] as Dictionary, t["cell"] as Vector2i) == MineWalls.T:
								seen += 1
								if seen >= int(_user_arg("torch")):
									return (t["cell"] as Vector2i) + (t["face"] as Vector2i) * 2
					return generator.dungeons.start_cell(p["id"], lvl_now) if not first.is_empty() else first["up"]
	if want in ["cemetery", "fort", "camp", "swamp_grotto", "corrupted_oasis"]:
		var max_r := 8000 if want in ["swamp_grotto", "corrupted_oasis"] else 3000
		for r in range(200, max_r, 200):
			for p in generator.pois.pois_in_rect(Rect2i(-r, -r, r * 2, r * 2)):
				if p["type"] == want:
					_start_poi = p
					var c: Vector2i = p["center"]
					var d_start := (int(_user_arg("dist")) if _user_arg("dist") != "" else 2) if want in ["swamp_grotto", "corrupted_oasis"] else 0  # --dist=N: N cells below the door (screenshots)
					for d in range(d_start, 8):
						if generator.is_walkable(c + Vector2i(0, d)):
							print("Idle Realm: starting at %s (%s, radius %d)" % [p["name"], want, p["radius"]])
							return c + Vector2i(0, d)
	if want == "field":  # dev: inside the crops (an unfenced field cell with open neighbours), to walk through them (ground sway)
		var best_f := Vector2i.ZERO
		var best_d := INF
		for fc: Vector2i in generator.town.field_cells:
			var inner := true
			for dy in range(-2, 3):
				for dx in range(-2, 3):
					if not generator.town.field_cells.has(fc + Vector2i(dx, dy)) or not generator.is_walkable(fc + Vector2i(dx, dy)):
						inner = false
			var d := Vector2(fc - generator.town.spawn_cell).length()
			if inner and d < best_d:
				best_d = d
				best_f = fc
		if best_d < INF:
			print("Idle Realm: starting inside a field at %s" % best_f)
			return best_f
	if want == "docks":  # dev: at the land end of the home city's first pier
		for dk in generator.town.layout.docks:
			var dc: Vector2i = ((dk["start"] as Vector2i) if dk.has("start") else (dk.rect as Rect2i).get_center()) + generator.town.origin
			for r in range(0, 12):
				for dy in range(-r, r + 1):
					for dx in range(-r, r + 1):
						if generator.is_walkable(dc + Vector2i(dx, dy)):
							print("Idle Realm: starting on the docks at %s" % (dc + Vector2i(dx, dy)))
							return dc + Vector2i(dx, dy)
	if want == "boat":  # dev: on the plank beside the first cog berth that has a way to deep ocean (add --demo=fishing for the rod)
		for pier: Dictionary in generator.town.piers():
			for bi in (pier["berths"] as Array).size():
				var trip := Sailing.trip_for(generator, pier, bi)
				if not trip.is_empty():
					print("Idle Realm: starting at the boat berth, plank %s" % trip["embark"])
					return trip["embark"]
	if want == "fountain":  # dev: beside the market fountain (open cities)
		for lm in generator.town.layout.landmarks:
			if lm.type == "fountain":
				var fc: Vector2i = (lm.rect as Rect2i).end + generator.town.origin + Vector2i(1, 1)
				for r in range(0, 6):
					for dy in range(-r, r + 1):
						for dx in range(-r, r + 1):
							if generator.is_walkable(fc + Vector2i(dx, dy)):
								return fc + Vector2i(dx, dy)
	if want == "island" and not generator.town.layout.islands.is_empty():  # dev: in the street in front of the planted island nearest the spawn (open cities)
		var near: Dictionary = generator.town.layout.islands[0]
		for isl in generator.town.layout.islands:
			if (isl.cells as Array).size() > (near.cells as Array).size():  # (the biggest, round the fountain)
				near = isl
		var ic := Vector2i((near.centre as Vector2).round()) + generator.town.origin + Vector2i(int(_user_arg("outside")) if _user_arg("outside") != "" else 4, 4)
		for r in range(0, 10):
			for dy in range(-r, r + 1):
				for dx in range(-r, r + 1):
					if generator.is_walkable(ic + Vector2i(dx, dy)):
						print("Idle Realm: starting by a planted island at %s" % (ic + Vector2i(dx, dy)))
						return ic + Vector2i(dx, dy)
	if want == "stairs":  # dev: half way up the stair flight of the two-storey building nearest the spawn (14.4)
		var best := {}
		for b in generator.town.buildings:
			if Interiors.handles(b) and not Interiors.flight_of(b).is_empty() and (best.is_empty()
					or Vector2(b["door_front"] - generator.town.spawn_cell).length() < Vector2(best["door_front"] - generator.town.spawn_cell).length()):
				best = b
		if not best.is_empty():
			generator.interiors.activate(best)
			var steps: Array = Interiors.flight_of(best)["cells"]
			print("Idle Realm: starting on the stairs of the %s" % String(best.get("name", "?")))
			return steps[steps.size() / 2]
	if want in ["gate", "castle_road"]:  # dev: on the main street outside the main gate, or below the castle
		var c := _on_main_street(want, int(_user_arg("outside")) if _user_arg("outside") != "" else 10)
		print("Idle Realm: starting on the main street at %s (%s)" % [c, want])
		return c
	if want.begins_with("sid") and want.substr(3).is_valid_int():  # dev: --start=sid50 [--outside=N]: in the street in front of a building by its sid (roof shots)
		for sb: Dictionary in generator.town.buildings:
			if int(sb.get("sid", -1)) == int(want.substr(3)):
				if _user_arg("outside") == "corner":  # the corner nearest the camera: the whole building in view
					var rr: Rect2i = sb["rect"]
					for r in range(0, 6):
						for dd in range(-r, r + 1):
							for ee in range(-r, r + 1):
								var kk := int(OS.get_environment("IDLE_SHOT_K")) if OS.get_environment("IDLE_SHOT_K") != "" else 5
								var cc := Vector2i(rr.position.x + rr.size.x / 2 + kk + dd, rr.position.y + rr.size.y / 2 + kk + ee)
								if generator.is_walkable(cc) and generator.town.building_at(cc).is_empty():
									print("Idle Realm: starting by building sid %s (%s) at %s" % [sb["sid"], sb["type"], cc])
									return cc
				var sout := (sb["door_front"] as Vector2i) - (sb["door"] as Vector2i)
				for k in range(int(_user_arg("outside")) if _user_arg("outside") != "" else 6, 0, -1):
					var sc: Vector2i = (sb["door_front"] as Vector2i) + sout * k
					if generator.is_walkable(sc):
						return sc
				return sb["door_front"]
	if want != "" and _start_building(want).has("inside"):
		print("Idle Realm: starting inside the %s" % want)
		var bb := _start_building(want)
		if _user_arg("outside") != "":  # dev: --outside=N starts in the street N (at least 4) cells before the door
			var away := maxi(4, int(_user_arg("outside")))
			var out := (bb["door_front"] as Vector2i) - (bb["door"] as Vector2i)
			for k in range(away, 0, -1):
				var c: Vector2i = (bb["door_front"] as Vector2i) + out * k
				if generator.is_walkable(c):
					return c
			return bb["door_front"]
		var fl := int(_user_arg("floor"))  # dev: --floor=1 starts on an upper floor
		if fl > 0 and int(bb.get("stories", 1)) > fl:
			return Upstairs.room_spot(bb, fl)
		return bb["inside"]
	if want == "oasis" and generator.desert_oases != null:
		var oa := generator.desert_oases.nearest_oasis(Vector2i.ZERO, 6000)
		if not oa.is_empty():
			var ctr: Vector2i = oa["center"]
			var aim_r := float(oa["pool_r"]) + float(oa["wet_bank"]) + 1.5
			var best := ctr
			var best_err := INF
			var sr := ceili(float(oa["outer_r"]) + 2.0)
			for dy in range(-sr, sr + 1):
				for dx in range(-sr, sr + 1):
					var c := ctr + Vector2i(dx, dy)
					if not generator.is_walkable(c):
						continue
					var d := Vector2(dx, dy).length()
					# Prefer the camera-side (+x, +y) turf rim looking back across the pool and palms.
					var err := absf(d - aim_r) - (0.6 if (dx >= 0 and dy >= 0) else 0.0)
					if err < best_err:
						best_err = err
						best = c
			print("Idle Realm: starting beside a desert oasis at %s (pool center %s)" % [best, ctr])
			return best
	if want == "desert_dunes" and generator.desert_dunes != null:
		# Deterministic deep-desert dune ridge spot (>=24 cells from borders, clear of mountains/oases/roads/ruins).
		var best_c := Vector2i(999999, 0)
		for r in range(240, 4800, 16):
			for i in 64:
				var a := TAU * float(i) / 64.0
				var c := Vector2i(roundi(cos(a) * r), roundi(sin(a) * r))
				if generator.biome_at(c) != WorldGenerator.Biome.DESERT:
					continue
				if generator.desert_dunes.flat_weight(c) < 0.98:
					continue
				# Verify >=24 cells deep inside Desert and clear of mountains, oases, ruins, roads.
				var clear := true
				for d: Vector2i in [
					Vector2i(24, 0), Vector2i(-24, 0), Vector2i(0, 24), Vector2i(0, -24),
					Vector2i(18, 18), Vector2i(-18, 18), Vector2i(18, -18), Vector2i(-18, -18),
				]:
					var nb := c + d
					if generator.biome_at(nb) != WorldGenerator.Biome.DESERT or generator.mountains.is_rock(nb):
						clear = false
						break
				if not clear:
					continue
				if generator.desert_oases != null and (not generator.desert_oases.oasis_near(c, 16.0).is_empty() or not generator.desert_oases.ruin_near(c, 14).is_empty()):
					continue
				if not generator.pois.poi_at(c).is_empty() or generator.roads.is_road(c):
					continue
				if not generator.is_walkable(c):
					continue
				# Pick a scenic vantage sitting beside a tall sweeping dune crest (local peak >= 1.15 levels).
				var h0 := generator.desert_dunes.dune_height(Vector2(c))
				var local_peak := h0
				for od: Vector2i in [Vector2i(-6, 0), Vector2i(6, 0), Vector2i(0, -6), Vector2i(0, 6), Vector2i(-4, -4), Vector2i(4, 4)]:
					local_peak = maxf(local_peak, generator.desert_dunes.dune_height(Vector2(c + od)))
				if h0 >= 0.25 and h0 <= 1.25 and local_peak >= 1.15:
					best_c = c
					break
			if best_c.x != 999999:
				break
		if best_c.x != 999999:
			print("Idle Realm: starting in open desert dunes at %s (height=%.2f)" % [best_c, generator.desert_dunes.dune_height(Vector2(best_c))])
			return best_c
	if want == "desert_ruin" and generator.desert_oases != null:
		var want_kind := _user_arg("ruin-kind")
		var ru := generator.desert_oases.nearest_ruin(Vector2i.ZERO, 6000, want_kind)
		if ru.is_empty() and want_kind != "":
			ru = generator.desert_oases.nearest_ruin(Vector2i.ZERO, 6000)
		if not ru.is_empty():
			var anc: Vector2i = ru["anchor"]
			var best := anc
			var best_err := INF
			for dy in range(-6, 7):
				for dx in range(-6, 7):
					var c := anc + Vector2i(dx, dy)
					if not generator.is_walkable(c):
						continue
					var d := Vector2(dx, dy).length()
					if d < 2.2:
						continue
					var err := absf(d - 3.6) - (0.6 if (dx >= 0 and dy >= 0) else 0.0)
					if err < best_err:
						best_err = err
						best = c
			print("Idle Realm: starting beside sunken desert ruin (%s) at %s (anchor %s)" % [ru["type"], best, anc])
			return best
	if want == "marsh":  # dev: knee-deep in the middle of the nearest marsh
		for r in range(40, 4000, 8):
			for i in 64:
				var c := Vector2i(roundi(cos(TAU * i / 64.0) * r), roundi(sin(TAU * i / 64.0) * r))
				var deep := true
				for d: Vector2i in [Vector2i(4, 0), Vector2i(-4, 0), Vector2i(0, 4), Vector2i(0, -4), Vector2i.ZERO]:
					if generator.tile_at(c + d) != WorldGenerator.Tile.MARSH:
						deep = false
						break
				if deep:
					print("Idle Realm: starting in a marsh at %s" % c)
					return c
	if want == "beach" and generator.continent != null:
		for r in range(30, 1600, 3):
			for i in 256:
				var c := Vector2i(roundi(cos(TAU * i / 256.0) * r), roundi(sin(TAU * i / 256.0) * r))
				var sandy := true
				for d: Vector2i in [Vector2i.ZERO, Vector2i(3, 3), Vector2i(-3, 3), Vector2i(3, -3), Vector2i(-3, -3)]:
					if not generator.continent.is_beach(c + d) or generator.tile_at(c + d) != WorldGenerator.Tile.SAND:
						sandy = false
						break
				if sandy and generator.is_walkable(c) and generator.town.edge_distance(c) < -40:
					print("Idle Realm: starting on a beach at %s" % c)
					return c
	if want == "shore":
		for r in range(30, 700, 4):
			for i in 64:
				var c := Vector2i(roundi(cos(TAU * i / 64.0) * r), roundi(sin(TAU * i / 64.0) * r))
				if not generator.is_walkable(c):
					continue
				if _user_arg("start-biome") != "" and String(WorldGenerator.BIOME_KEYS[generator.biome_at(c)]) != _user_arg("start-biome").to_lower():
					continue
				for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:  # water on the camera side
					if Gathering.kind_at(generator, c + d) == "fishing":
						print("Idle Realm: starting at a shore at %s" % c)
						return c
	if want == "quarry" or want == "mountain":
		for r in range(40, 800, 4):
			for i in 64:
				var c := Vector2i(roundi(cos(TAU * i / 64.0) * r), roundi(sin(TAU * i / 64.0) * r))
				if not generator.is_walkable(c):
					continue
				var face := false
				for d: Vector2i in [Vector2i(-1, 0), Vector2i(0, -1)]:  # rock on the far side: a face the camera sees
					if Gathering.kind_at(generator, c + d) == "mining":
						face = true
				if not face:
					continue
				var rock := 0  # a real range, not a stray outcrop
				for dy in range(-10, 11, 2):
					for dx in range(-10, 11, 2):
						if generator.tile_at(c + Vector2i(dx, dy)) == WorldGenerator.Tile.ROCK:
							rock += 1
				if rock >= 45:
					print("Idle Realm: starting at a mountain face at %s" % c)
					return c
	if want == "open":  # dev: --start=open an open meadow clearing (plain grass all round, trees further off) away from the towns (outfit review shots)
		for r in range(200, 1800, 6):
			for i in 64:
				var c := Vector2i(roundi(cos(TAU * i / 64.0) * r), roundi(sin(TAU * i / 64.0) * r))
				if generator.biome_at(c) != WorldGenerator.Biome.MEADOW or generator.town.edge_distance(c) > -40:
					continue
				var clear := true
				for dy in range(-8, 9, 2):
					for dx in range(-8, 9, 2):
						var t := generator.tile_at(c + Vector2i(dx, dy))
						if (t != WorldGenerator.Tile.GRASS and t != WorldGenerator.Tile.TALL_GRASS) or not generator.is_walkable(c + Vector2i(dx, dy)):
							clear = false
				if not clear:
					continue
				var trees := 0
				for dy in range(-30, 31, 3):
					for dx in range(-30, 31, 3):
						if maxi(absi(dx), absi(dy)) >= 12 and generator.tile_at(c + Vector2i(dx, dy)) == WorldGenerator.Tile.TREE:
							trees += 1
				if trees >= 3:
					print("Idle Realm: starting in an open clearing at %s" % c)
					return c
	var biome_name := _user_arg("start-biome").to_lower()
	var biome := WorldGenerator.BIOME_KEYS.find(biome_name)
	if biome < 0:
		return generator.town.spawn_cell
	# Search outward in rings for a walkable cell well inside the requested biome.
	var depth := 8 if WorldGenerator.RARE_BIOMES.has(biome) else 20
	for r in range(60, 4000, 8):
		for i in 64:
			var a := TAU * i / 64.0
			var c := Vector2i(roundi(cos(a) * r), roundi(sin(a) * r))
			var deep := true
			for d: Vector2i in [Vector2i(depth, 0), Vector2i(-depth, 0), Vector2i(0, depth), Vector2i(0, -depth)]:
				if generator.biome_at(c + d) != biome:
					deep = false
					break
			if deep and generator.biome_at(c) == biome and generator.is_walkable(c):
				print("Idle Realm: starting in %s at %s" % [biome_name, c])
				return c
	return generator.town.spawn_cell


## Until saves are migrated (roadmap 14.7): a hero loaded where the city now stands, on a cell
## that is no longer walkable or inside one of its buildings, moves to the city's spawn.
func _settle_into_city() -> void:
	var c := hero.cell
	if Dungeons.is_dungeon(c) or Upstairs.is_upstairs(c):
		return
	var t := generator.town
	if generator.is_walkable(c) and not (t.contains(c) and not t.building_at(c).is_empty()):
		return
	print("Idle Realm: the saved spot %s is inside the new city; moving the hero to its spawn" % c)
	hero.teleport(t.spawn_cell)


## Developer option `--use=<tag>` (with `--start=<building>`): the hero works the station piece `tag` of that
## building the way the game has him work stations: standing at its front (seated at the loom and spinning wheel,
## on the chair set before it), bare hands, a hammer at the forge and anvil. For station screenshots.
func _demo_do(what: String) -> void:
	for id: String in ["pickaxe", "hatchet", "fishing_rod"]:
		hero.bag.add(id)
	if what == "drink":
		for b: Dictionary in hero.brain._taverns():
			for s: Dictionary in b["seats"]:
				hero.teleport(s.get("from", s["cell"]))
				hero.life.needs["social"] = 0.0
				hero.life.needs["fun"] = 0.0
				var plans: Array[Dictionary] = []
				hero.life.last_tavern = -1000.0
				hero.brain._add_tavern(plans)
				if not plans.is_empty():
					hero._start(plans[0])
				return
		return
	for r in range(1, 260):
		for c: Vector2i in _ring(hero.cell, r):
			if Gathering.kind_at(generator, c) != what:
				continue
			for d: Vector2i in [Vector2i(0, 1), Vector2i(1, 0)]:  # (the camera's side)
				if generator.is_walkable(c + d):
					hero.teleport(c + d)
					world.on_hero_moved(hero.cell, hero.reveal_radius())
					var act: int = {"mining": Brain.Act.MINE, "lumberjacking": Brain.Act.CHOP, "fishing": Brain.Act.FISH}[what]
					hero._start(hero.brain._plan(act, c + d, c, 1.0, what, [], 60.0, "swing"))
					print("Idle Realm: %s at %s from %s" % [what, c, c + d])
					return


static func _ring(mid: Vector2i, r: int) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for i in range(-r, r + 1):
		out.append_array([mid + Vector2i(i, -r), mid + Vector2i(i, r), mid + Vector2i(-r, i), mid + Vector2i(r, i)])
	return out


func _demo_use(tag: String) -> void:
	var b := _start_building(_user_arg("start"))
	if b.is_empty():
		return
	var lay := Interiors.layout_of(b)
	if lay.is_empty():
		return
	var furn: Array = lay["floors"][0]["furniture"]
	var listed := ""
	for p: Dictionary in furn:
		listed += " %s%s%s/%s" % [p["tag"], p["cell"], p["size"], p.get("facing", "")]
	print("Idle Realm: the %s %s holds%s" % [b.get("type", ""), Rect2i(b["rect"]), listed])
	var stand := {}
	if tag == "forge" or tag == "anvil":
		stand = Hero.station_stand(b) if String(b.get("type", "")) == "blacksmith" else {}
	for p: Dictionary in furn:
		if not stand.is_empty() or String(p["tag"]) != tag or p["use_cell"] == InteriorLayout.NONE:
			continue
		stand = Hero.piece_stand(lay, p)
	if stand.is_empty():
		print("Idle Realm: no %s in the %s" % [tag, b.get("type", "")])
		return
	hero.teleport(stand["cell"])
	if tag == "training_dummy" or tag == "target":
		# Practice with an owned, worn weapon (owner 2026-12-08): a plain sword when the throwaway hero has none.
		if String(hero.equipment.get("weapon", "")) == "":
			hero.bag.add("sword", 1)
			hero.equip("sword")
		hero._hold_tool("")
	else:
		hero._hold_tool("mace" if tag == "forge" or tag == "anvil" else "none")
	if stand.has("shift") and Vector2(stand["shift"]) != Vector2.ZERO:
		hero._nudge_by(stand["shift"], stand.get("ground", stand["shift"]))
	var seated := bool(stand.get("seat", false))
	if seated and not hero._has_sit_pose():
		hero._sprite.position.y += Npc.SIT_DROP + 6.0
	for k: String in hero.priorities:
		hero.priorities[k] = 0.0
	hero.work(1.0e9, ("sit" if hero._has_sit_pose() else "stance") if seated else "swing", stand["face"])
	for n in world.get_children():  # (a screenshot of the hero at work: townsfolk standing on his spot step out of it)
		if n is Npc and Monster._chebyshev((n as Npc).cell, stand["cell"]) <= 1:
			(n as Npc).visible = false
	print("Idle Realm: working the %s at %s%s, drawn %s off it" % [tag, stand["cell"], " (seated)" if seated else "", stand.get("shift", Vector2.ZERO)])


## The building a `--start=<name>` option means: the one offering that service nearest the
## market ("bank", "healer", "blacksmith", ... roadmap 14.6), else the main one of that type
## ("castle", "barn", ...), or {}.
func _start_building(want: String) -> Dictionary:
	var t := generator.town
	if want.begins_with("type:") or want.begins_with("vtype:"):
		# Dev: `--start=type:tavern` the home city's building of that exact type; `--start=vtype:tavern:2` the Nth (from 1)
		# village's, nearest first (a "tavern" service would find the inn).
		var parts := want.split(":")
		var wtype := String(parts[1])
		if parts[0] == "type":
			for b: Dictionary in t.buildings:
				if String(b.get("type", "")) == wtype and b.has("inside"):
					return b
		var nth := int(parts[2]) if parts.size() > 2 else 1
		var seen := 0
		var done := {}
		for r in range(400, 4000, 400):
			for p in generator.pois.pois_in_rect(Rect2i(-r, -r, r * 2, r * 2)):
				var vt: Variant = p.get("town", null)
				if vt is SettlementTown and vt != t and not done.has(vt) and (vt as SettlementTown).is_village:
					done[vt] = true
					for vb: Dictionary in (vt as SettlementTown).buildings:
						if String(vb.get("type", "")) == wtype and vb.has("inside"):
							seen += 1
							if seen == nth:
								return vb
		return {}
	var b := t.service_nearest(want, t.spawn_cell, {"reachable": false})
	if b.is_empty():
		b = t.building_named(want)
	if b.is_empty() and want != "" and not want.contains(":"):
		# (a trade the city lacks, e.g. the smelter of a mining village: the nearest village that has one)
		for r in range(400, 4000, 400):
			for p in generator.pois.pois_in_rect(Rect2i(-r, -r, r * 2, r * 2)):
				var vt: Variant = p.get("town", null)
				if vt is SettlementTown and vt != t:
					for vb: Dictionary in (vt as SettlementTown).buildings:
						if String(vb.get("type", "")) == want and vb.has("inside"):
							return vb
	return b


## A main-street cell `back` cells along it: outside the main gate ("gate"), or down the
## street from the castle's door ("castle_road").
func _on_main_street(which: String, back: int) -> Vector2i:
	var t := generator.town
	for st: Dictionary in t.layout.streets:
		if String(st.get("class", "")) != "main" or (st.get("path", []) as Array).is_empty():
			continue
		var path: Array = st["path"]
		if which == "castle_road":
			# In front of the castle's mound as the camera sees it (its +x +y corner), on open ground.
			var corner := t.layout.compound_rect.end + t.origin + Vector2i(back / 3, back / 3)
			for r in 12:
				for dy in range(-r, r + 1):
					for dx in range(-r, r + 1):
						var c := corner + Vector2i(dx, dy)
						if maxi(absi(dx), absi(dy)) == r and generator.is_walkable(c) and t.building_at(c).is_empty() and generator.height_at(c) == 0:
							return c
			return Vector2i(path[maxi(0, path.size() - 1 - back)]) + t.origin
		if which == "gate" and String(st.get("to", "")) == "market" and not t.gates.is_empty():
			var g: Vector2i = t.gates[0] - t.origin
			var best := 0
			for i in path.size():
				if (Vector2i(path[i]) - g).length_squared() < (Vector2i(path[best]) - g).length_squared():
					best = i
			if (Vector2i(path[best]) - g).length_squared() <= 9:
				return Vector2i(path[maxi(0, best - back)]) + t.origin
	return t.spawn_cell


func _on_hero_cell_changed(cell: Vector2i) -> void:
	world.on_hero_moved(cell, hero.reveal_radius())
	if world.catching_up:
		return
	Building.note_hero_cell(get_tree(), cell)  # cut away the building the hero is inside
	_update_info()


## Shift the camera so the hero sits in the middle of the visible world view
## (full screen when tabs are collapsed, top 60% when the tabs drawer is open).
## What the screen can show round the hero at the furthest zoom, in map pixels.
func _view_rect() -> Rect2:
	var zoom := minf(camera.zoom.x, _zoom_out_limit)
	var size := get_viewport().get_visible_rect().size / zoom
	return Rect2(hero.position + camera.offset - size * 0.5, size)


## Behind a fade, after a jump: draws what the screen will show (and has the city's art ready when the
## hero has landed there); true once it may clear.
func _arrival_drawn() -> bool:
	var chunks := world.view_chunks(_view_rect())
	if city_art != null and not city_art.done() and CityArtLoader.is_near(generator.town, hero.cell):
		city_art.hurry()
		return false
	if not world.finish_view(chunks, 80000):  # (the screen is black: long frames do not show)
		return false
	city.flush_chunks(chunks)
	return true


var _cam_down := 0.0
var _cam_up := 0.0  # 2D pixels: the camera climbs the hills of the 3D world with the hero


func _climb_camera(delta: float) -> void:
	var up := hero.lift()
	if up == _cam_up:
		return
	_cam_up = up if absf(up - _cam_up) > 200.0 or absf(up - _cam_up) < 0.05 else lerpf(_cam_up, up, 1.0 - exp(-4.0 * delta))
	camera.offset.y = _cam_down - _cam_up


func _frame_camera() -> void:
	var h := get_viewport().get_visible_rect().size.y
	var frac := hud.world_view_fraction() if hud != null else 1.0
	var hero_screen_y := h * frac * 0.5
	_cam_down = (h * 0.5 - hero_screen_y) / camera.zoom.y
	camera.offset = Vector2(0, _cam_down - _cam_up)
	_update_camera_bounds()


var _cam_bounds_overworld := false


func _update_camera_bounds() -> void:
	if camera == null or hero == null or generator == null or world == null:
		return
	var in_overworld := generator.is_finite_continent() and absi(hero.cell.x) < 50_000
	if in_overworld == _cam_bounds_overworld:
		return
	_cam_bounds_overworld = in_overworld
	if not in_overworld:
		camera.limit_left = -2_000_000_000
		camera.limit_top = -2_000_000_000
		camera.limit_right = 2_000_000_000
		camera.limit_bottom = 2_000_000_000
		return
	var wb := generator.world_bounds().grow(80)
	var corners: Array[Vector2] = [
		world.map_to_local(wb.position),
		world.map_to_local(Vector2i(wb.end.x, wb.position.y)),
		world.map_to_local(wb.end),
		world.map_to_local(Vector2i(wb.position.x, wb.end.y)),
	]
	var min_p := corners[0]
	var max_p := corners[0]
	for p in corners:
		min_p = min_p.min(p)
		max_p = max_p.max(p)
	camera.limit_left = int(floorf(min_p.x))
	camera.limit_top = int(floorf(min_p.y))
	camera.limit_right = int(ceilf(max_p.x))
	camera.limit_bottom = int(ceilf(max_p.y))


func _update_info() -> void:
	var c := hero.cell
	var place: String
	var danger := generator.danger_at(c)
	if Dungeons.is_dungeon(c):
		var at := Dungeons.locate(c)
		var d := generator.dungeons.dungeon_of(at["region"])
		place = "%s, level %d  %s" % [d.get("name", "Dungeon"), at["level"], "●".repeat(danger) + "○".repeat(5 - danger)]
	elif Upstairs.is_upstairs(c):
		var up := Upstairs.locate(c)
		var ub := generator.upstairs.building_at(up["world"])
		place = "%s, upstairs%s" % [String(ub.get("name", "Indoors")), (" (floor %d)" % (int(up["floor"]) + 1)) if Upstairs.floors(ub) > 2 else ""]
	elif generator.town.contains(c):
		place = "Town (safe)"
	else:
		var here := generator.pois.poi_at(c)
		var biome_name: String = String(here["name"]) if not here.is_empty() else ("Quarry" if generator.is_quarry(c) else WorldGenerator.BIOME_NAMES[generator.biome_at(c)])
		place = "%s  %s" % [biome_name, "●".repeat(danger) + "○".repeat(5 - danger)]
	hud.set_info("%s   ·   Bag %d/%d   ·   %s gold" % [
		place, int(hero.bag.weight()), int(hero.bag.capacity), _thousands(hero.gold + hero.bank_gold)])


static func _thousands(n: int) -> String:
	var s := str(n)
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return s + out


## Shows why the hero chose their current plan, e.g. "Mining · Born Miner, 12 tiles away".
func _on_plan_changed(plan: Dictionary) -> void:
	var reasons: Array = plan.get("reasons", [])
	var why := String(plan.get("label", ""))
	if not reasons.is_empty():
		why += "  ·  " + ", ".join(reasons.map(func(r: Variant) -> String: return String(r)))
	hud.set_why(why)


var _panel_refresh := 0.0
var jump_warmer: JumpWarmer
var death_fade: DeathFade


## The world cache (WorldCache): written a few seconds after loading when the world was made the long way, and again
## (at most every 5 minutes) once the hero has opened up a good many more road regions.
func _cache_tick() -> void:
	if not _save_enabled or not _loaded or generator == null or generator.roads == null:
		return
	if _cache_writer != null:
		if _cache_writer.step():
			_cache_writer.release()
			_cache_writer = null
			_cache_regions = generator.roads._ready_regions.size()
			_cache_msec = Time.get_ticks_msec()
		return
	var now := Time.get_ticks_msec()
	var regions := generator.roads._ready_regions.size()
	if _cache_regions < 0:
		if now - _loaded_msec < 500:
			return
		if generator.cache_used:
			_cache_regions = regions
			_cache_msec = now
			return
	elif regions < _cache_regions + 8 or now - _cache_msec < 300000:
		return
	_cache_writer = WorldCache.Writer.new(generator, WorldCache.path_for(_save_path))


## The app is being left: a world cache that has never been written is finished now (a few hundred ms at most),
## so closing early doesn't cost the next launch the long way again.
func _flush_cache() -> void:
	if not _save_enabled or not _loaded or generator == null or generator.roads == null:
		return
	if _cache_writer == null:
		if _cache_regions >= 0 or generator.cache_used:
			return
		_cache_writer = WorldCache.Writer.new(generator, WorldCache.path_for(_save_path))
	var t0 := Time.get_ticks_msec()
	while _cache_writer != null and Time.get_ticks_msec() - t0 < 2000:
		_cache_tick()
		OS.delay_msec(1)


## The locator line of the HUD: seed, hero cell, height level, biome and zoom (what a screenshot needs to be rendered again
## with `--seed=N --cell=x,y --zoom=Z`, Z being the multiplier the --zoom option takes; refreshed a few times a second).
func _locator_tick() -> void:
	if hero == null or hud == null or generator == null or Engine.get_process_frames() % 10 != 0:
		return
	var c := hero.cell
	var where := "%d,%d" % [c.x, c.y]
	if Dungeons.is_dungeon(c):
		where = "%s (%s)" % [where, Dungeons.space_key(c)]
	hud.set_locator("seed %d  cell %s  h%d  %s  zoom %.2f" % [world_seed, where, generator.height_at(c), WorldGenerator.BIOME_NAMES[generator.biome_at(c)], camera.zoom.x / ArtScale.zoom(1.0)])


func _process(delta: float) -> void:
	_cache_tick()
	if generator != null and generator.hills != null and hero != null and camera != null:
		_climb_camera(delta)
	if watch != null:
		watch.step(delta)
	_locator_tick()
	_update_camera_bounds()
	if _prof_t > 0 and _prof_frames < 3:
		_prof_frames += 1
		_prof("frame %d" % _prof_frames)
	if hero != null and hud != null and hud.dev_joystick != null and StreetTest.version == 0:
		hero.dev_input = hud.dev_joystick.input_vector() if hero.dev_mode else Vector2.ZERO
	_boss_tick()
	if generator != null and generator.sites != null and hero != null:
		var tp := Time.get_ticks_usec()
		generator.sites.prefetch_near(hero.cell)  # (extra cities are laid out on a worker thread)
		tp = Prof.add("sites.prefetch", tp)
		if not _catching_up and not jump_warmer.is_channelling() and not death_fade.is_busy():  # (a jump's own preparing drives the roads meanwhile)
			generator.roads.prelink_step(hero.cell)  # (roads ahead of the hero, a little a frame)
			Prof.add("roads.prelink", tp)
	if not _heights_tour.is_empty():
		_heights_tour_i = HeightDemo.drive(hero, _heights_tour, _heights_tour_i)
	# Circle of transparency follows the hero (centred on their body, not their feet).
	if WorldMap.see_through != null and hero != null:
		var st_on := 1.0 if bool(Settings.get_value("see_through")) else 0.0
		WorldMap.update_see_through(hero.global_position + Vector2(0, -30 - hero.lift()), hero.global_position.y, st_on)
		if WorldMap.mountain_material != null:
			WorldMap.mountain_material.set_shader_parameter("hero_pos", hero.global_position + Vector2(0, -30 - hero.lift()))
			WorldMap.mountain_material.set_shader_parameter("hero_base_y", hero.global_position.y)
			WorldMap.mountain_material.set_shader_parameter("enabled", st_on)
	if world != null and world.sway != null and hero != null:
		world.sway.step(delta, hero.global_position)  # grass parts round the hero and springs back
	# Underground is dark.
	if darkness and hero:
		var tint: Array = Life.data()["night_tint"]
		var dstyle := generator.dungeons.style_at(hero.cell) if hero.in_dungeon() else ""
		var want := Lighting.ambient_color(hero.life.night_amount(), Color(float(tint[0]), float(tint[1]), float(tint[2])), hero.in_dungeon(), dstyle)  # dusk falls, night passes, dawn breaks
		if view3d == null:  # (the 3D world has its own light, and what stays 2D over it is not darkened)
			darkness.color = darkness.color.lerp(want, clampf(delta * 3.0, 0.0, 1.0))
		Lighting.ambient = darkness.color
		Lighting.night = 0.85 if hero.in_dungeon() else hero.life.night_amount()
		_tell_the_time()
	if hud and hero:
		hud.set_task_progress(hero.task_progress())
		hud.set_status(hero)
		# Skills, bag and story change constantly; refresh the open tab now and then, a part a frame.
		_panel_refresh -= delta
		hud.refresh_step()
		if _panel_refresh <= 0.0 and _stats_dirty:
			_panel_refresh = PANEL_REFRESH_S
			_stats_dirty = false
			hud.refresh_tabs(hero)
			_update_info()


const PANEL_REFRESH_S := 1.5
var _stats_dirty := true


func _refresh_panels() -> void:
	hud.refresh_tabs(hero, true)
	_update_info()


## Notable log events also flash up as on-screen system messages.
func _on_log_entry_for_messages(entry: Dictionary) -> void:
	match String(entry.get("event", "")):
		"rare_find", "magic_find":
			hud.system_message(String(entry["text"]), ItemColors.of(String(entry.get("item_id", ""))) if entry.has("item_id") else Color("ffcf6b"))  # in the item's rarity colour
		"rare_biome", "house_built", "house_upgraded", "deed", "deed_crafted", "station_built":
			hud.system_message(String(entry["text"]), Color("ffcf6b"))  # amber, so it can't be mistaken for a skill gain
		"death":
			hud.system_message(String(entry["text"]), Color("ff6b5e"))
		"life":
			hud.system_message(String(entry["text"]), Color("d8b8ff"))  # lilac: the hero's own doings
		"act_complete", "act_start":
			hud.system_message(String(entry["text"]), Color("f0d68a"))
		"bag_full", "deposit", "new_biome", "skill_up", "kill", "resurrect", "flee", "discovered", "prayed", "rumour":
			hud.system_message(String(entry["text"]))


# --- Boss battles ---------------------------------------------------------------------

var _unfocused_since_boss := false


## The hero is ready for a one-time boss: pause everything and call the player.
func _on_boss_event_started(info: Dictionary) -> void:
	hud.hide_boss_return_offer()
	if bool(info.get("auto", false)):
		# The player sent the hero back to watch this one: straight into battle.
		hud.system_message("The battle with the %s begins!" % info["name"], Color("ffcf6b"))
		hero.commence_boss()
		return
	get_tree().paused = true
	_unfocused_since_boss = not get_window().has_focus()
	hud.show_boss_banner(String(info["name"]), String(info["place"]))
	hud.system_message("Boss battle ready: the %s of %s!" % [info["name"], info["place"]], Color("ffcf6b"))
	# Desktop: flash the taskbar. On Android this will be a phone notification.
	DisplayServer.window_request_attention()


func _commence_boss() -> void:
	if not hero.boss_pending():
		return
	get_tree().paused = false
	hud.hide_boss_banner()
	hero.commence_boss()


func _on_boss_event_resolved(outcome: String) -> void:
	get_tree().paused = false
	hud.hide_boss_banner()
	match outcome:
		"won": hud.system_message("Boss defeated!", Color("ffcf6b"))
		"retreated":
			hud.system_message("Nobody came to watch. Your hero retreated, and will try another day.")
			_offer_boss_return()


## Coming back to the game (window focus or app resume) counts as coming to watch.
## Leaving saves; coming back after a while catches up on the time away.
func _notification(what: int) -> void:
	if hero == null or not _loaded:
		return
	match what:
		NOTIFICATION_WM_CLOSE_REQUEST, NOTIFICATION_WM_GO_BACK_REQUEST, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT:
			save_game()
			_flush_cache()
			_left_at = _now()
			var session := get_node_or_null("/root/Session")
			if session != null and _save_enabled and OS.has_feature("mobile"):  # (a phone closes apps behind the player's back)
				session.mark_left(_save_path)
		NOTIFICATION_APPLICATION_RESUMED:
			if _left_at > 0.0 and _now() - _left_at >= MIN_AWAY_SECONDS and not hero.boss_pending():
				_catch_up(_now() - _left_at, {})
			_left_at = -1.0
	if not hero.boss_pending():
		return
	match what:
		NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED:
			_unfocused_since_boss = true
		NOTIFICATION_APPLICATION_FOCUS_IN, NOTIFICATION_APPLICATION_RESUMED:
			if _unfocused_since_boss:
				_commence_boss()


## Worker threads still reading the world are waited for before it goes.
func _exit_tree() -> void:
	Dungeons.async_prewarm = false
	if _cache_writer != null:
		_cache_writer.release()
		_cache_writer = null
	if generator == null:
		return
	generator.pois.finish_village_job()
	generator.roads.stop_prelink()
	if generator.sites != null:
		generator.sites.wait_all()
	GroundBlend.finish_jobs()
	ThreadJobs.finish_all()


func _boss_tick() -> void:
	if hero != null and hero.boss_pending():
		hud.update_boss_timer(hero.boss_seconds_left())
		hero.check_boss_timeout()


## Fast ring scan for the nearest Corrupted Oasis POI using lightweight `pois.rolled(r)` first.
func _find_nearest_corrupted_oasis(max_rings: int = 45) -> Dictionary:
	var best := {}
	var best_d2 := INF
	for ring in range(1, max_rings + 1):
		for ry in range(-ring, ring + 1):
			for rx in range(-ring, ring + 1):
				if absi(rx) != ring and absi(ry) != ring:
					continue
				var reg := Vector2i(rx, ry)
				var ro := generator.pois.rolled(reg)
				if String(ro.get("type", "")) != "corrupted_oasis":
					continue
				var p := generator.pois.poi_in_region(reg)
				if p.is_empty() or String(p.get("type", "")) != "corrupted_oasis":
					continue
				var d2 := Vector2(p["center"] as Vector2i).length_squared()
				if d2 < best_d2:
					best_d2 = d2
					best = p
		if not best.is_empty():
			return best
	return best


## Picks a walkable cell inside the Level 3 Corrupted Oasis boss sanctum 3-4 cells from the
## Crimson Wendigo AND close to the sanctum pillars + a blood pool so hero, boss, pillars,
## and blood pool frame cleanly inside a single 720x1280 capture.
func _pick_wendigo_boss_entry(lay: Dictionary, boss_room: Rect2i) -> Vector2i:
	var ctr := boss_room.get_center()
	var sanctum_entry: Vector2i = lay.get("boss_sanctum_entry", Vector2i(-999999, -999999))
	var pools: Dictionary = lay.get("blood_pools", {})
	var best := Vector2i(-999999, -999999)
	var best_score := INF
	for y in range(boss_room.position.y, boss_room.end.y):
		for x in range(boss_room.position.x, boss_room.end.x):
			var c := Vector2i(x, y)
			if not generator.is_walkable(c):
				continue
			var d_boss := Vector2(c - ctr).length()
			if d_boss < 2.6 or d_boss > 4.6:
				continue
			var score := absf(d_boss - 3.3) * 2.0
			if sanctum_entry.x > -900000:
				score += minf(Vector2(c - sanctum_entry).length(), 10.0) * 0.45
			var min_pool := 10.0
			for pc: Vector2i in pools:
				min_pool = minf(min_pool, Vector2(c - pc).length())
			score += min_pool * 0.35
			if c.y >= ctr.y:
				score -= 0.4  # slight preference for camera-side vantage
			if score < best_score:
				best_score = score
				best = c
	if best.x > -900000:
		return best
	return _pick_bog_boss_entry(lay, boss_room)


## Picks a walkable cell inside `boss_room` at a comfortable vantage distance (~3-4 tiles) from the
## center so the hero sees the Bog Witch and her arena cleanly without standing on her spawn cell.
func _pick_bog_boss_entry(lay: Dictionary, boss_room: Rect2i) -> Vector2i:
	var ctr := boss_room.get_center()
	var best := Vector2i(-999999, -999999)
	var best_err := INF
	for y in range(boss_room.position.y, boss_room.end.y):
		for x in range(boss_room.position.x, boss_room.end.x):
			var c := Vector2i(x, y)
			if not generator.is_walkable(c):
				continue
			var dist := Vector2(c - ctr).length()
			if dist < 2.2:
				continue
			# Slight preference for the camera-side (+y/+x) rim looking back into the chamber.
			var err := absf(dist - 3.4) - (0.35 if c.y >= ctr.y else 0.0)
			if err < best_err:
				best_err = err
				best = c
	if best.x > -900000:
		return best
	return lay["up"]


## Developer option --monster=a,b: places those monster kinds a few cells from the hero.
func _place_monsters(kinds: PackedStringArray) -> void:
	var spots: Array[Vector2i] = [Vector2i(3, 0), Vector2i(0, 4), Vector2i(-3, 1), Vector2i(2, -3), Vector2i(4, 3)]
	var n := 0
	for kind: String in kinds:
		if Combat.monster_def(kind).is_empty():
			push_warning("--monster: unknown kind %s" % kind)
			continue
		for t in spots.size():
			var c: Vector2i = hero.cell + spots[(n + t) % spots.size()]
			if not world.generator.is_walkable(c):
				continue
			var m := Monster.new()
			world.add_child(m)
			m.setup(world, kind, c, hero, 1234 + n, 1)
			spawner.adopt(m, "dev_monster_%d" % n)
			n += 1
			break


## Developer option --demo=spells.
func _demo_spells() -> void:
	await get_tree().create_timer(3.0).timeout
	for kind: String in ["bolt", "strike", "lash", "chain", "frost_wave", "nova", "bubble", "gas", "heal", "cure"]:
		var foe := hero.position + Vector2(-150, 40)
		var to: Array = {"bolt": [foe], "strike": [foe], "lash": [foe, 4.5, 140.0], "chain": [foe, foe + Vector2(90, 60)], "frost_wave": [hero.position + Vector2(-300, 80), 3.0, 9.0, 4.0],
			"nova": [3.0], "bubble": [6.0], "gas": [foe, null, 3.0]}.get(kind, [])
		if kind == "bubble":
			SpellFx.spawn(hero, kind, Vector2.ZERO, to, Color("7fb8ff"))
		else:
			SpellFx.spawn(world, kind, hero.position, to, Color("5fd04a"))
		await get_tree().create_timer(1.5).timeout


## Developer option --demo=bog_witch: jumps to floor 3 of `bog_cave` and starts the Bog Witch boss
## battle immediately so her combat and AoE spells can be tested and screenshotted right away.
func _demo_bog_witch() -> void:
	world.update_around(hero.cell)
	world.reveal(hero.cell, 10)
	# Give the throwaway demo hero enough survivability to showcase multiple Bog Witch AoE casts.
	hero.attributes["str"] = maxi(int(hero.attributes.get("str", 0)), 400)
	hero.recalc_stats()
	hero.hp = hero.max_hp
	for sid: String in ["swordsmanship", "tactics", "parrying"]:
		hero.skills.values[sid] = maxf(hero.skills.value(sid), 75.0)
	# Step spawner first so the natural floor-3 Bog Witch spawns before we search (prevents duplicate boss!).
	spawner.step(0.0)
	var boss: Monster = null
	for m in spawner.monsters_near(hero.cell, 32.0):
		if m.is_boss or m.kind == "bog_witch":
			boss = m
			break
	if boss == null:
		var kind := "bog_witch" if not Combat.monster_def("bog_witch").is_empty() else "witch"
		if kind != "bog_witch":
			push_warning("bog_witch not yet in data/monsters.json; falling back to witch for --demo=bog_witch")
		var target_cell := hero.cell + Vector2i(0, -3)
		var boss_region := Vector2i(-99999, 0)
		var depth := 3
		if Dungeons.is_dungeon(hero.cell):
			var at := Dungeons.locate(hero.cell)
			boss_region = at["region"]
			depth = int(at["level"])
			var lay := generator.dungeons.level(boss_region, depth)
			var br: Rect2i = lay.get("boss_room", Rect2i())
			if br.has_area():
				target_cell = br.get_center()
		var spot := hero.nearest_walkable(target_cell, 4)
		boss = Monster.new()
		world.add_child(boss)
		boss.setup(world, kind, spot, hero, 777, depth)
		boss.is_boss = true
		boss.boss_region = boss_region
		spawner.adopt(boss, "demo_bog_witch")
	world.reveal(boss.cell, 6)
	hero.start_boss_event(boss)
	if _user_arg("banner") == "":
		_commence_boss()


## Ensures STRICTLY ONE Level 3 Crimson Wendigo exists and sits cleanly at the center of the
## Boss Sanctum (3-4 tiles from the hero), reusing the spawner's real boss slot so a duplicate
## can never spawn on subsequent respawn ticks.
func _ensure_wendigo_boss_framed() -> Monster:
	world.update_around(hero.cell)
	world.reveal(hero.cell, 12)
	for _i in 4:
		spawner.spawn_step(50000)
	var target_cell := hero.cell + Vector2i(0, -3)
	var boss_region := Vector2i(-99999, 0)
	var depth := 3
	if Dungeons.is_dungeon(hero.cell):
		var at := Dungeons.locate(hero.cell)
		boss_region = at["region"]
		depth = int(at["level"])
		var lay := generator.dungeons.level(boss_region, depth)
		var br: Rect2i = lay.get("boss_room", Rect2i())
		if br.has_area():
			target_cell = br.get_center()
	var spot := hero.nearest_walkable(target_cell, 4)

	# Locate the real dungeon boss slot ID so our boss occupies that exact slot (prevents double spawn!).
	var has_real_slot := false
	var real_slot_id := Vector3i.ZERO
	var boss_chunk := world.cell_to_chunk(target_cell)
	for s: Dictionary in spawner.slots_for_chunk(boss_chunk):
		if bool(s.get("boss", false)) and String(s.get("kind", "")) == "crimson_wendigo":
			real_slot_id = s["id"]
			has_real_slot = true
			break

	# Collect every existing Crimson Wendigo / boss across spawner._alive and world children; keep ONE.
	var found: Array[Monster] = []
	for m: Monster in spawner.monsters_near(hero.cell, 120.0):
		if (m.is_boss or m.kind == "crimson_wendigo") and not found.has(m):
			found.append(m)
	for ch in world.get_children():
		if ch is Monster:
			var mm := ch as Monster
			if mm.is_alive() and (mm.is_boss or mm.kind == "crimson_wendigo") and not found.has(mm):
				found.append(mm)

	var boss: Monster = null
	for m in found:
		if has_real_slot and m.spawn_id == real_slot_id:
			boss = m
			break
	if boss == null and not found.is_empty():
		boss = found[0]
	for m in found:
		if m == boss:
			continue
		spawner._alive.erase(m.spawn_id)
		m.queue_free()

	if boss == null:
		boss = Monster.new()
		world.add_child(boss)
		boss.setup(world, "crimson_wendigo", spot, hero, 888, depth)
		boss.is_boss = true
		boss.boss_region = boss_region
		if has_real_slot:
			boss.spawn_id = real_slot_id
			spawner._alive[real_slot_id] = boss
			boss.died.connect(spawner._on_died)
		else:
			spawner.adopt(boss, "demo_crimson_wendigo")
	elif has_real_slot and boss.spawn_id != real_slot_id:
		spawner._alive.erase(boss.spawn_id)
		boss.spawn_id = real_slot_id
		spawner._alive[real_slot_id] = boss

	boss.home = spot
	boss.cell = spot
	boss.position = world.map_to_local(spot)
	boss.visible = true
	return boss


func _frame_wendigo_boss() -> void:
	var boss := _ensure_wendigo_boss_framed()
	world.reveal(boss.cell, 24)


## Developer option --demo=crimson_wendigo: jumps to floor 3 of `corrupted_oasis` and starts
## the Crimson Wendigo dancer boss battle immediately for live combat & VFX verification.
func _demo_crimson_wendigo() -> void:
	hero.attributes["str"] = maxi(int(hero.attributes.get("str", 0)), 450)
	hero._stats_updated()
	hero.hp = hero.max_hp
	for sid: String in ["swordsmanship", "tactics", "parrying"]:
		hero.skills.values[sid] = maxf(hero.skills.value(sid), 80.0)
	var boss := _ensure_wendigo_boss_framed()
	world.reveal(boss.cell, 16)
	boss.visible = true
	boss._dancer_cd.clear()
	boss._dancer_next_strafe = false
	hero.start_boss_event(boss)
	if _user_arg("banner") == "":
		_commence_boss()
		# Kick off the first dancer combat telegraph immediately so live action VFX show within ~1.5s.
		boss.mode = Monster.Mode.FIGHT
		boss.step(0.05)


## Developer option --demo=boss: put a one-time boss next to the hero and start the
## boss event straight away, to see the banner and the pause.
func _demo_boss() -> void:
	var spot := hero.nearest_walkable(hero.cell + Vector2i(3, 0), 4)
	var boss := Monster.new()
	world.add_child(boss)
	boss.setup(world, "bandit_captain", spot, hero, 1)
	boss.is_boss = true
	boss.spawn_id = Vector3i(0, 0, 999)
	world.reveal(spot, 2)
	hero.start_boss_event(boss)


## What the townsfolk go by.
func _tell_the_time() -> void:
	Npc.phase = String(hero.life.phase()["name"])
	Npc.hour = World3DView.hour_of(hero.life.day_share())
	Npc.hero_sells = Stall.rented(hero) and not Stall.items(hero).is_empty()


func _demo_stall() -> void:
	var at := Stall.site(hero)
	if not at.is_empty():
		hero.stall = {"cell": at.inside, "face": at.face, "paid_until": hero.clock + Stall.rent_seconds(), "items": {"sword:iron_ore": 3}, "last": hero.clock}


## Gives the hero a house of the named tier on a plot near the start, with some furniture
## and stored goods, and puts the hero at its door (for screenshots and play-testing).
func _demo_house(kind: String) -> void:
	var deed_id := "deed_" + kind
	if not Housing.is_deed(deed_id):
		push_warning("Unknown house: %s" % kind)
		return
	hero.priorities["build"] = 60.0
	# On the hero's own fenced land outside the city (owner 2026-12-20), given free.
	var land := Land.find_new(hero, Housing.size_of(deed_id))
	if not land.has_area():
		push_warning("No land found for the demo house")
		return
	Land.buy(hero, land, true)
	var plot := Land.house_rect(land, Housing.size_of(deed_id))
	hero.bag.add(deed_id)
	var h := Housing.place(hero, deed_id, plot)
	h.add_furniture("bed")
	h.add_furniture("storage_chest")
	if _user_arg("garden") != "":  # a furnished, decorated house (for screenshots)
		for piece in ["rug", "table_chairs", "hearth", "bookshelf", "painting", "flowerbed", "flowerbed", "veg_patch", "garden_bench", "lantern_post", "woodpile", "birdbath", "scarecrow"]:
			h.add_furniture(piece)
		if _user_arg("garden") == "all":
			for f: Dictionary in Housing.furniture_list():
				if String(f.get("effect", "")) == "station" and Housing.furniture_list().filter(func(g: Dictionary) -> bool: return String(g.get("effect", "")) == "station" and h.furniture_count(String(g["id"])) > 0).size() >= mini(h.station_slots(), 2):
					continue
				if h.furniture_count(String(f["id"])) == 0:
					h.add_furniture(String(f["id"]))
		Housing.sync_props(hero)
	if _user_arg("farm") != "":  # --farm=1: every plant of the land's biome planted at mixed stages (screenshots)
		_demo_farm()
	h.storage.add("logs", 30)
	h.storage.add("iron_ore", 12)
	h.storage.add("silver_ore", 3)
	hero.teleport(h.inside() if _user_arg("inside") != "" else h.door_front() + Vector2i(1, 2))  # --inside=1: start indoors
	if int(_user_arg("floor")) > 0:  # (--floor=1: upstairs)
		var up := generator.upstairs.building_at(h.inside())
		if Upstairs.floors(up) > int(_user_arg("floor")):
			hero.teleport(Upstairs.room_spot(up, int(_user_arg("floor"))))
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	if not _user_arg("inside") in ["", "2"]:  # (2: stays up, just inside the door)
		var rest := hero.brain._home_plan(["a quiet day in"])
		if not rest.is_empty():
			hero._start.call_deferred(rest)  # stay in and rest (for screenshots)
		Building.note_hero_cell.call_deferred(get_tree(), h.inside())
	print("Idle Realm: demo %s at %s" % [h.kind_name(), plot])


## Puts the hero by the nearest wild plant of that id (--forage=prickly_pear; screenshots), searching outward.
func _demo_forage(id: String) -> void:
	var from := hero.cell
	for r in range(1, 400):
		for dy in range(-r, r + 1):
			for dx in [-r, r] if absi(dy) != r else range(-r, r + 1):
				var c := from + Vector2i(dx, dy)
				if Foraging.plant_at(generator, c) == id:
					hero.teleport(c + Vector2i(1, 1))
					world.on_hero_moved(hero.cell, hero.reveal_radius())
					print("Idle Realm: demo forage %s at %s" % [id, c])
					return
	push_warning("No %s found near the start" % id)


## Plants every crop and fruit tree that grows on the demo land, at stages from young to ripe (--farm=1).
func _demo_farm() -> void:
	hero.skills.values[Farming.SKILL] = 100.0
	hero.bag.add("sickle")
	var t := Farming.now()
	var k := 0
	var list: Array[Dictionary] = Farming.plantable(hero)
	if _user_arg("farm") == "desert":  # (--farm=desert: the desert list whatever the land, to see the date palm and banana)
		list.assign(Farming.plants().filter(func(q: Dictionary) -> bool: return (q.get("biomes", []) as Array).has("desert")))
	for p: Dictionary in list:
		for share in ([0.1, 0.5, 2.0] if not Farming.is_tree(p) else [0.5, 2.0]):
			var at := Farming.free_spot(hero, Farming.cells_of(p))
			if at == Vector2i(-99999, -99999):
				break
			hero.bag.add(String(p["seed"]))
			Farming.plant(hero, at, String(p["id"]))
			hero.farm[at]["at"] = t - Farming.grow_seconds(p, false) * share
			k += 1
	world.farm_changed()
	var ids := {}
	for at: Vector2i in hero.farm:
		ids[hero.farm[at]["id"]] = int(ids.get(hero.farm[at]["id"], 0)) + 1
	print("Idle Realm: demo farm, %d plants %s on %s" % [k, ids, Land.rect_of(hero)])
	for at: Vector2i in hero.farm:
		if Farming.is_tree(Farming.plant_def(String(hero.farm[at]["id"]))):
			print("  tree %s at %s" % [hero.farm[at]["id"], at])
			if _user_arg("farm") in ["trees", "desert"]:
				hero.teleport.call_deferred(at + Vector2i(3, 3))  # (--farm=trees: stand by the trees, for screenshots)


# --- Saving and offline progress (milestone 11) --------------------------------------

const AUTOSAVE_SECONDS := 60.0
const MIN_AWAY_SECONDS := 60.0  # shorter absences aren't worth a summary
const CATCH_UP_FRAME_USEC := 20000  # catching up on time away: work per frame
var _catching_up := false

var _save_enabled := false
var _save_path := SaveGame.PATH
var _left_at := -1.0


func _now() -> float:
	return Time.get_unix_time_from_system()


## True when developer options are in use (they play a throwaway game).
func _has_dev_args() -> bool:
	for key in ["seed", "start", "start-biome", "ruin-kind", "house", "farm", "forage", "demo", "offline", "tab", "zoom", "hour"]:
		if _user_arg(key) != "":
			return true
	return OS.get_cmdline_user_args().has("--nosave")


func save_game() -> void:
	if not _save_enabled or hero == null or _catching_up or not _loaded:
		return
	SaveGame.write(SaveGame.capture(world, hero, _now()), _save_path)


## Works out what happened while the game was closed: a waiting boss battle either
## resumes (the player is here to watch now) or ran out of time (the hero retreated,
## and the rest of the time counts as normal offline progress).
func _catch_up(away: float, boss: Dictionary) -> void:
	if not boss.is_empty():
		var slot: Variant = boss.get("slot")
		var waited := _now() - float(boss.get("started", _now()))
		if boss.get("state", "") == "pending" and waited >= Hero.BOSS_WAIT_SECONDS:
			hero.memory.boss_retry[slot] = hero.clock + Hero.BOSS_RETRY_SECONDS
			hero.say("boss_retreat", {"monster": boss.get("name", "boss")})
			hero.boss_return = {"slot": slot, "name": boss.get("name", "boss"), "place": boss.get("place", "somewhere"),
				"cell": boss.get("cell", hero.cell)}
			away = waited - Hero.BOSS_WAIT_SECONDS  # the world was paused until then
		else:
			hero.memory.boss_retry.erase(slot)  # back in time to watch: go again now
			away = 0.0
	if away < MIN_AWAY_SECONDS or _catching_up:
		_drop_loading_screen()
		return
	_catching_up = true
	# Play the time away out over a few frames behind a progress screen; the world
	# doesn't tick on its own meanwhile (the catching up moves the hero and monsters).
	world.process_mode = Node.PROCESS_MODE_DISABLED
	spawner.process_mode = Node.PROCESS_MODE_DISABLED
	_show_catch_up(0.0)
	await get_tree().process_frame  # the progress screen appears before any of the work
	var out := OfflineProgress.begin(hero, away)
	while not OfflineProgress.run(hero, out, CATCH_UP_FRAME_USEC):
		_show_catch_up(OfflineProgress.progress(out))
		await get_tree().process_frame
	world.process_mode = Node.PROCESS_MODE_INHERIT
	spawner.process_mode = Node.PROCESS_MODE_INHERIT
	if _staged:
		var chunks := world.view_chunks(_view_rect())  # (the hero may have moved far while away)
		hero.veiled = true
		var t_view := Time.get_ticks_msec()
		while not world.finish_view(chunks) and Time.get_ticks_msec() - t_view < 15000:
			await get_tree().process_frame
		city.flush_chunks(chunks)
		hero.veiled = false
		hero.settle(SETTLE_SECONDS)
	hud.hide_catch_up()
	_drop_loading_screen()
	_catching_up = false
	var summary := OfflineProgress.finish(hero, out)
	var lines := OfflineProgress.summary_lines(hero, summary)
	hero.say("while_away", {"time": OfflineProgress.duration_text(away), "summary": lines[0]})
	print("Idle Realm: while you were away — ", " | ".join(lines))
	hero.teleport(hero.cell)  # redraw around the hero
	_refresh_panels()
	hud.show_away_summary(OfflineProgress.duration_text(away), OfflineProgress.summary_sections(summary))
	save_game()


## Catching up on time away: on the loading screen when the game has just been loaded (its last part of the
## bar), else (back from the background) on the HUD's own screen.
func _show_catch_up(done: float) -> void:
	if _keep_loading_screen:
		get_node("/root/Session").show_loading("", "Catching up with your hero…", _load_share + (1.0 - _load_share) * done)
	else:
		hud.show_catch_up(done)


## Takes the loading screen down if the catching up kept it up.
func _drop_loading_screen() -> void:
	if _keep_loading_screen:
		_keep_loading_screen = false
		get_node("/root/Session").hide_loading()


## After a retreat, offer to send the hero back to the boss (shown when the player is
## here: straight away, or after the "While you were away" summary).
func _offer_boss_return() -> void:
	if hero.boss_return.is_empty() or hero.returning_to_boss != null:
		return
	hud.show_boss_return_offer(String(hero.boss_return["name"]), String(hero.boss_return["place"]))


func _on_return_to_boss_pressed() -> void:
	if not hero.return_to_boss():
		hud.system_message("There's no boss to go back to.")


func _on_boss_return_declined() -> void:
	hero.cancel_boss_return()  # the hero will still try again by themselves another day


## Developer option --demo=retreat: a boss event whose 12 hours have already run out.
func _demo_retreat() -> void:
	_demo_boss()
	if hero.boss_pending():
		hero.boss_event["started"] = float(hero.boss_event["started"]) - Hero.BOSS_WAIT_SECONDS - 1.0


## "Save and exit to menu" (Character tab).
func _exit_to_menu() -> void:
	save_game()
	_flush_cache()
	var session := get_node_or_null("/root/Session")
	if session != null:
		session.back_to_menu()
	else:
		get_tree().change_scene_to_file("res://scenes/menu.tscn")


## Gives the hero a few quests (accepted and on offer) and opens the Quests tab, or the map
## with the first one's place pinned (`--demo=questmap`).
func _demo_quests() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for p in generator.pois.pois_in_rect(Rect2i(-700, -700, 1400, 1400)):
		hero.memory.places[p["id"]] = {"poi": p, "visited": false}
	var specs := [["npc", "gather", 0, "Mara the Weaver"], ["npc", "recover", 2, "Tobin the Cooper"], ["overheard", "slay", 3, ""],
		["npc", "craft", 1, "Elric the Brewer"], ["encounter", "deliver", 1, ""], ["found", "clear", 2, ""]]
	var n := 0
	for s in specs:
		var q := Quests.generate(hero, String(s[0]), rng, String(s[1]), {"giver": String(s[3]), "rarity": int(s[2])} if String(s[3]) != "" else {"rarity": int(s[2])})
		if q.is_empty():
			continue
		hero.quests.offer(q)
		if n < 3:
			hero.accept_quest(String(q["id"]))
		n += 1
	_refresh_panels()
	if _user_arg("demo") == "questmap":
		var pri := hero.quests.priority()
		var at := Quests.map_target(pri) if not pri.is_empty() else Quests.NONE
		hud.open_tab("Map")
		if at != Quests.NONE:
			hud.map_view.show_pin(at, String(pri["title"]))
	else:
		hud.open_tab("Quests")


# --- Zoom -------------------------------------------------------------------------------------

const ZOOM_STEP := 1.25
var _zoom_out_limit := 1.0  # the furthest out: the view the game starts with
var _zoom_in_limit := ArtScale.zoom(2.6)


## The +/- buttons: a step in or out, never further out than the starting view.
func _on_zoom_step(direction: int) -> void:
	var z := clampf(camera.zoom.x * (ZOOM_STEP if direction > 0 else 1.0 / ZOOM_STEP), _zoom_out_limit, _zoom_in_limit)
	if absf(z - _zoom_out_limit) < 0.02:
		z = _zoom_out_limit
	camera.zoom = Vector2(z, z)
	_frame_camera()
	if not _has_dev_args():  # (developer runs are throwaway and leave your settings alone)
		Settings.set_value("zoom_level", z)
	hud.set_zoom_limits(z < _zoom_in_limit - 0.01, z > _zoom_out_limit + 0.01)


## Screenshot demo: cutpurses near the hero, and a spell or special attack cast at them over and over.
func _demo_spell() -> void:
	hero.skills.values["magery"] = 100.0
	for sid: String in ["swordsmanship", "mace_fighting", "archery", "wrestling"]:
		hero.skills.values[sid] = 100.0
	var targets: Array[Monster] = []
	for off: Vector2i in [Vector2i(3, 0), Vector2i(3, 2), Vector2i(4, -1)]:
		var m := Monster.new()
		world.add_child(m)
		m.setup(world, "cutpurse", hero.nearest_walkable(hero.cell + off, 6), hero, randi())
		m.max_hp = 5000.0
		m.hp = 5000.0
		spawner.adopt(m, "demo_%d_%d" % [off.x, off.y])
		targets.append(m)
	world.reveal(hero.cell, 8)
	var spell := _user_arg("spell")
	var special := _user_arg("special")
	var timer := Timer.new()
	timer.wait_time = 2.8
	timer.timeout.connect(func() -> void:
		hero._mana = hero.max_mana()
		hero.fatigue = 0.0
		hero._special_cd = 0.0
		if spell != "":
			hero._begin_cast(spell, targets[0])
			get_tree().create_timer(Spells.cast_seconds(spell, hero.skills.value("arcane_lore"))).timeout.connect(func() -> void:
				hero._casting.clear()
				hero._cast(spell, targets[0]))
		elif special != "":
			hero._do_special(Specials.move(special), targets[0]))
	add_child(timer)
	timer.start()


## Load-time profiling (LOADPROF=1): milliseconds since the previous mark.
var _prof_t := 0
var _prof_frames := 0
func _prof(what: String) -> void:
	if not OS.has_environment("LOADPROF"):
		return
	var now := Time.get_ticks_msec()
	print("LOADPROF %-14s %6d ms (total %d)" % [what, now - _prof_t if _prof_t > 0 else 0, now])
	_prof_t = now
