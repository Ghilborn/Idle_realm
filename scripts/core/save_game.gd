class_name SaveGame
extends RefCounted
## Saving and loading (milestone 11). A save is one Dictionary written with
## FileAccess.store_var (keeps Vector2i, Rect2i and packed arrays intact):
##   version, saved_at (unix time), layout_version (BuildingShape: 1 = rectangular buildings only, 2 = L/T/U/court, 3 = plus a clear cell between buildings; missing = 1), seed
##   world: explored chunks, structures (the house), safe zones, dungeon state, rock and
##          tree depletion
##   hero:  everything about the hero (personality, skills, bag, bank, house, memory...)
## The world itself is never saved: it is regenerated from the seed.
## Writes go to a temp file first, then replace the old save, so a crash mid-write
## can't corrupt it.
## Versions: 1 = before the procedural city (14.3); 2 = the city (14.7: city house plots);
## 3 = worn pieces (shirt and legs slots, robes as a look; the body armour can be taken off);
## 4 = open cities (open_cities plan, BuildingShape layout 5: one for-sale plot, about 70 buildings)
##     + refined 13-item weapon/offhand roster (legacy weapon & shield IDs migrated).
## 5 = 3-biome world overhaul (Meadow, Swamp, Desert), purged legacy POIs/dungeons/monsters.
## 6 = biome_scale saved with the world (1 = the old small biome patches, 2 = regions ~1,600 tiles across; older saves are 1).
## 7 = caves and mines are MineLayout levels (organic tunnels, no stairs): chests opened and a hero standing
##     in the old caves are fixed on restore (`migrated_from` < 7).
## 10 = flat settlements (BuildingShape layout 6: no plateaus, stairs or ramps in cities, towns and villages): a save
##     made in layout 5 moves to layout 6 like the 3 -> 4 step (`layout_from`: house, plot and references re-resolved).
## 11 = the catch log (`fish_log`, `trophies`) and the 30 fish of data/fishing.json: an older save starts its log from the fish
##      in its bag and bank.
## 12 = a hero sailing (Sailing, data/sailing.json) is saved with its `voyage` (phase, trip, progress, boat position); an
##      older save has none and so is not sailing. Loading puts the hero back on the boat in the same phase; time away
##      plays the rest of the trip out (Sailing.catch_up).
## 13 = stamina is a real pool (`stamina`, saved instead of `fatigue`): an older save loads with a full pool.
## 16 = land (owner 2026-12-20): houses stand only on the hero's fenced land outside the city (`land`, Land). An older
##      save's city house moves out onto free land; a wilds house gets its land round it; a bare city plot is paid back.
## Older saves are migrated on reading (`migrate`), and the parts that need the regenerated
## world in restore_world / restore_hero (see `migrated_from`; `layout_from` = the layout the save
## was made in, when older than BuildingShape.CURRENT). Before the first migration the save file and
## user://characters/ are copied to user://backups/before_v<VERSION>/ (once).

const VERSION := 16
const NEW_CITY := 9  # the city layout into which every older save moves (world rebuild S3-07), as soon as new games have it
const NEW_CITY_BACKUP := "user://backups/before_new_city"
const OLDEST := 1  # the oldest version that can still be migrated
const PATH := "user://save.dat"
const LOG_KEEP := 300  # adventure log lines kept in the save
const BACKUP_DIR := "user://backups/before_v%d"
const CHARACTERS_DIR := "user://characters"
const SAFE_CELL_RADIUS := 40  # how far a hero standing in a now-blocked cell may be moved


static func exists(path: String = PATH) -> bool:
	return FileAccess.file_exists(path)


static func write(data: Dictionary, path: String = PATH) -> bool:
	var tmp := path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		push_error("SaveGame: cannot write %s (%d)" % [tmp, FileAccess.get_open_error()])
		return false
	f.store_var(data)
	f.close()
	var err := DirAccess.rename_absolute(tmp, path)
	if err != OK:
		push_error("SaveGame: cannot replace %s (%d)" % [path, err])
		return false
	return true


## Reading a save also sets the world's layout version (BuildingShape.layout_version): saves from
## before it was stored keep rectangular buildings (so a saved house never ends up under a new
## wall); a game with no save (a new one) gets the current layouts. Main reads its save just
## before it makes the world. `set_layout` false only peeks (the menu's character list: a world
## may be being made for "Continue" on a worker thread meanwhile).
static func read(path: String = PATH, set_layout: bool = true) -> Dictionary:
	LoadDetail.note("Reading the save " + path.get_file())
	if not exists(path):
		if set_layout:
			BuildingShape.set_layout_version(BuildingShape.CURRENT)
			WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
			WorldGenerator.continent_version = WorldGenerator.CONTINENT_VERSION_CURRENT
			WorldGenerator.world_size = WorldGenerator.WORLD_SIZE_DEFAULT
		return {}
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return {}
	var v: Variant = f.get_var()
	if typeof(v) != TYPE_DICTIONARY:
		push_warning("SaveGame: %s is not a usable save" % path)
		return {}
	var version := int((v as Dictionary).get("version", 0))
	if version < OLDEST or version > VERSION:
		push_warning("SaveGame: %s is not a usable save (version %d)" % [path, version])
		return {}
	if version < VERSION:
		backup_before_migration(path)
	var d := migrate(v)
	if BuildingShape.CURRENT >= NEW_CITY and int(d.get("layout_version", 1)) < NEW_CITY:
		backup_before_migration(path, NEW_CITY_BACKUP)
		move_to_layout(d, BuildingShape.CURRENT)
	if set_layout:
		BuildingShape.set_layout_version(int(d.get("layout_version", 1)))
		WorldGenerator.biome_scale = int(d.get("biome_scale", 1))  # (missing = made before the big biomes)
		WorldGenerator.continent_version = int(d.get("continent_version", 0))
		WorldGenerator.world_size = int(d.get("world_size", 0))
	return d


## Marks a save for the city of a newer layout `v` (world rebuild S3-07): the world is made again in it from the same seed, and what refers
## to the old city is found anew when the save is restored (restore_world, restore_hero: `layout_from`). Happens by itself once
## BuildingShape.CURRENT is NEW_CITY.
static func move_to_layout(d: Dictionary, v: int) -> void:
	var was := int(d.get("layout_version", 1))
	if was >= v:
		return
	for part: String in ["hero", "world"]:
		var p: Dictionary = d.get(part, {})
		p["layout_from"] = mini(int(p.get("layout_from", was)), was)
		d[part] = p
	var h: Dictionary = d["hero"]
	h.erase("plot_cache")
	(h.get("horse", {}) as Dictionary).erase("stable")
	d["layout_version"] = v


## Copies the save file and the characters folder to user://backups/before_v<VERSION>/ (or `root`), once (a
## copy already there is never overwritten, so the first, untouched one survives). Returns true if
## a backup of `path` exists afterwards.
static func backup_before_migration(path: String, root: String = BACKUP_DIR % VERSION) -> bool:
	DirAccess.make_dir_recursive_absolute(root)
	var dest := root.path_join(path.get_file())
	if not FileAccess.file_exists(dest):
		DirAccess.copy_absolute(path, dest)
	var chars_dest := root.path_join("characters")
	if not DirAccess.dir_exists_absolute(chars_dest) and DirAccess.dir_exists_absolute(CHARACTERS_DIR):
		_copy_dir(CHARACTERS_DIR, chars_dest)
	return FileAccess.file_exists(dest)


static func _copy_dir(from: String, to: String) -> void:
	DirAccess.make_dir_recursive_absolute(to)
	for f in DirAccess.get_files_at(from):
		if not f.ends_with(".tmp"):
			DirAccess.copy_absolute(from.path_join(f), to.path_join(f))
	for sub in DirAccess.get_directories_at(from):
		_copy_dir(from.path_join(sub), to.path_join(sub))


## Brings a save read from disk up to VERSION (data only; the parts that need the world happen
## when it is restored). Each step marks the world and hero parts with "migrated_from".
static func migrate(data: Dictionary) -> Dictionary:
	LoadDetail.note("Bringing the save up to date (version %d)" % int(data.get("version", 0)))
	var version := int(data.get("version", VERSION))
	if version >= VERSION:
		return data
	var d := data.duplicate(true)
	if version <= 1:
		# 1 -> 2: the old town is gone (14.3). Positions, the stabled horse and chosen house
		# plots were relative to it; skills, items, gold, bank, quests and the rest carry over.
		var h: Dictionary = d.get("hero", {})
		h.erase("plot_cache")
		var horse: Dictionary = h.get("horse", {})
		horse.erase("stable")  # (optional since 14.6: the nearest Stables)
		h["migrated_from"] = version
		var w: Dictionary = d.get("world", {})
		w["migrated_from"] = version
		d["hero"] = h
		d["world"] = w
	if version <= 2:
		# 2 -> 3: the shirt and legs slots. Nothing is taken away: a hero with a robe keeps it (now a
		# true robe). Leather and plate were whole outfits and are now a chest, so their wearers get
		# the matching leggings (together worth the old armour value). The free traveller's shirt and legwear
		# (no armour) go on, so taking the body armour off leaves clothes, not underwear.
		var h3: Dictionary = d.get("hero", {})
		var eq: Dictionary = (h3.get("equipment", {}) as Dictionary).duplicate()
		var start: Dictionary = Gear.data().get("starting", {})
		var legs_for := {"leather_armor": "outfit_leather_legs", "studded_armor": "outfit_leather_legs", "steel_armor": "outfit_plate_legs"}
		var worn := Gear.parse(String(eq.get("armor", "")))
		if not worn.is_empty() and legs_for.has(worn["base"]) and String(eq.get("legs", "")) == "":
			var q := Gear.quality(String(eq["armor"]))
			eq["legs"] = "%s:%s%s" % [legs_for[worn["base"]], worn["material"], ":q=" + q if q != "" else ""]
		for slot: String in ["shirt", "legs"]:
			if String(eq.get(slot, "")) == "" and String(start.get(slot, "")) != "":
				eq[slot] = String(start[slot])
		if h3.has("equipment"):
			h3["equipment"] = eq
		d["hero"] = h3
	if version <= 3:
		# 3 -> 4: open cities + canonical 13-item weapon/offhand roster.
		# Open cities: a save made in an older city layout moves to layout 5 (the world is
		# regenerated from the seed in the new layout): the city's buildings, plot and streets are
		# all new, so what refers to them is re-resolved on restore (hero cell, house, horse post,
		# quests, bookmarks: restore_world / restore_hero, `layout_from`).
		var h4: Dictionary = d.get("hero", {})
		var lv := int(d.get("layout_version", 1))
		if lv < BuildingShape.CURRENT:
			var w4: Dictionary = d.get("world", {})
			h4["layout_from"] = lv
			w4["layout_from"] = lv
			h4.erase("plot_cache")  # (old plot choices: rects and ids of a city that is gone)
			var horse4: Dictionary = h4.get("horse", {})
			horse4.erase("stable")
			d["world"] = w4
			d["layout_version"] = BuildingShape.CURRENT
		# Weapons refining: remap legacy weapon/shield IDs across equipment, bags, stall, and quests.
		_migrate_hero_gear_v4(h4)
		d["hero"] = h4
	if version <= 4:
		# 4 -> 5: 3-biome world overhaul (MEADOW=0, SWAMP=1, DESERT=2) & purged POIs/dungeons/monsters.
		var h5: Dictionary = d.get("hero", {})
		_migrate_hero_v5(h5)
		d["hero"] = h5
	if version <= 5:
		# 5 -> 6: biome regions became ~1,600 tiles across for new worlds; this world keeps its small ones.
		d["biome_scale"] = 1
	if version <= 6:
		# 6 -> 7: caves and mines were made again (MineLayout): the world and hero parts see `migrated_from` < 7
		var h7: Dictionary = d.get("hero", {})
		var w7: Dictionary = d.get("world", {})
		h7["migrated_from"] = mini(int(h7.get("migrated_from", version)), version)
		w7["migrated_from"] = mini(int(w7.get("migrated_from", version)), version)
		d["hero"] = h7
		d["world"] = w7
	if version <= 8:
		# 8 -> 9: finite continent layout; legacy infinite saves keep continent_version=0 and world_size=0.
		d["continent_version"] = 0
		d["world_size"] = 0
	if version <= 9:
		# 9 -> 10: flat settlements (layout 6). The cities are laid out again on level ground, so
		# what refers to them is re-resolved on restore, as in the 3 -> 4 step.
		var lv10 := int(d.get("layout_version", 1))
		if lv10 < BuildingShape.CURRENT:
			var h10: Dictionary = d.get("hero", {})
			var w10: Dictionary = d.get("world", {})
			h10["layout_from"] = mini(int(h10.get("layout_from", lv10)), lv10)
			w10["layout_from"] = mini(int(w10.get("layout_from", lv10)), lv10)
			h10.erase("plot_cache")
			var horse10: Dictionary = h10.get("horse", {})
			horse10.erase("stable")
			d["hero"] = h10
			d["world"] = w10
			d["layout_version"] = BuildingShape.CURRENT
	if version <= 10:
		# 10 -> 11: the catch log starts from the fish the hero holds (the old fish ids all still exist).
		var h11: Dictionary = d.get("hero", {})
		if not h11.has("fish_log"):
			var held: Dictionary = Fishing.log_from_items(h11.get("bag", {}))
			var banked: Dictionary = h11.get("bank", {})
			for id: String in Fishing.log_from_items(banked):
				held[id] = int(held.get(id, 0)) + int(banked[id])
			h11["fish_log"] = held
			h11["trophies"] = []
		# The Moonpike and the Black Pearl are gone: any held are paid out in gold at their old value.
		var refund := 0
		for store: String in ["bag", "bank"]:
			var items: Dictionary = h11.get(store, {})
			for id: String in ["moonpike", "pearl"]:
				if items.has(id):
					refund += int(items[id]) * (220 if id == "moonpike" else 900)
					items.erase(id)
		if refund > 0:
			h11["gold"] = int(h11.get("gold", 0)) + refund
		d["hero"] = h11
	# 11 -> 12: the voyage is new: a hero without one is not sailing, nothing to change.
	# 12 -> 13: stamina is a pool. Older heroes start with a full one (no `stamina` key = full).
	if version <= 12:
		var h12: Dictionary = d.get("hero", {})
		h12.erase("fatigue")
		h12["stamina"] = -1.0
		d["hero"] = h12
	# 13 -> 14: meals are new: a hero without a `meal` key has none, and no dishes in the bag.
	if version <= 13:
		var h13: Dictionary = d.get("hero", {})
		h13["meal"] = {}
		d["hero"] = h13
	# 15 -> 16: land (Land.migrate, once the world is back: restore_hero sees the hero's `migrated_from` < 16).
	if version <= 15:
		var h16: Dictionary = d.get("hero", {})
		h16["migrated_from"] = mini(int(h16.get("migrated_from", version)), version)
		d["hero"] = h16
	# 14 -> 15: one chest slot (the shirt and body armour slots merged: body armour wins, else the shirt);
	# no neck or wrist slot (an amulet or bracelet moves to the trinket slot, a necklace is sold for its worth).
	if version <= 14:
		var h14: Dictionary = d.get("hero", {})
		var eq14: Dictionary = (h14.get("equipment", {}) as Dictionary).duplicate()
		var chest := String(eq14.get("armor", ""))
		if chest == "":
			chest = String(eq14.get("shirt", ""))
		eq14.erase("armor")
		eq14.erase("shirt")
		if chest != "":
			eq14["chest"] = chest
		var sold := 0
		var worth := {"necklace": 30}
		for slot14: String in ["neck", "wrist"]:
			var worn := String(eq14.get(slot14, ""))
			eq14.erase(slot14)
			if worn == "":
				continue
			if worn.get_slice(":", 0) in ["amulet", "bracelet"] and String(eq14.get("trinket", "")) == "":
				eq14["trinket"] = worn
			elif worn.get_slice(":", 0) in ["amulet", "bracelet"]:
				var bag14: Dictionary = h14.get("bag", {})
				bag14[worn] = int(bag14.get(worn, 0)) + 1
				h14["bag"] = bag14
			else:
				sold += int(worth.get(worn.get_slice(":", 0), 0))
		for store14: String in ["bag", "bank"]:
			var items14: Dictionary = (h14.get(store14, {}) as Dictionary).duplicate()
			for id14: String in items14.keys():
				var b14 := id14.get_slice(":", 0)
				if worth.has(b14):
					sold += int(worth[b14]) * int(items14[id14])
					items14.erase(id14)
			if h14.has(store14):
				h14[store14] = items14
		var bag15: Dictionary = h14.get("bag", {})
		bag15["smith_hammer"] = int(bag15.get("smith_hammer", 0)) + 1  # forging needs a smith hammer now: every old hero gets one
		h14["bag"] = bag15
		if sold > 0:
			h14["gold"] = int(h14.get("gold", 0)) + sold
		if h14.has("equipment"):
			h14["equipment"] = eq14
		d["hero"] = h14
	d["migrated_from"] = version
	d["version"] = VERSION
	return d


const _V5_REMOVED_POIS := ["hut", "shrine", "village", "tomb", "cavern"]
const _V5_PURGED_MONSTERS := ["brigand", "goblin", "hill_raider", "fort_soldier", "deadwood_revenant", "stone_warden"]


static func _migrate_hero_v5(h: Dictionary) -> void:
	# Remap old 8-biome enum keys (0=GRASSLAND,1=FOREST,2=HILLS,3=SWAMP,4=DEADWOOD,5=PEAKS,6=MEADOW,7=DESERT)
	# onto 3-biome enum (0=MEADOW, 1=SWAMP, 2=DESERT); drop 5 (PEAKS).
	if h.has("biomes_seen") and h["biomes_seen"] is Dictionary:
		var old_seen: Dictionary = h["biomes_seen"]
		var new_seen := {}
		for k in old_seen:
			var bk := int(k)
			match bk:
				0, 1, 2, 6:
					new_seen[WorldGenerator.Biome.MEADOW] = true
				3, 4:
					new_seen[WorldGenerator.Biome.SWAMP] = true
				7:
					new_seen[WorldGenerator.Biome.DESERT] = true
		h["biomes_seen"] = new_seen
		if h.has("stats") and h["stats"] is Dictionary:
			var st: Dictionary = h["stats"]
			st["biomes_visited"] = new_seen.size()
			var rare_count := 0
			for rb in WorldGenerator.RARE_BIOMES:
				if new_seen.has(rb):
					rare_count += 1
			st["rare_biomes_visited"] = rare_count
	# Clear grudge if it points to a purged monster.
	if _V5_PURGED_MONSTERS.has(String(h.get("grudge", ""))):
		h["grudge"] = ""
	# Clear stale removed POI / dungeon references from hero memory.
	if h.has("memory") and h["memory"] is Dictionary:
		var mem: Dictionary = h["memory"]
		if mem.has("places") and mem["places"] is Dictionary:
			var places: Dictionary = mem["places"]
			var drop_ids: Array = []
			for id in places:
				var entry: Variant = places[id]
				if not (entry is Dictionary):
					continue
				var poi: Dictionary = (entry as Dictionary).get("poi", {})
				var ptype := String(poi.get("type", ""))
				if _V5_REMOVED_POIS.has(ptype):
					drop_ids.append(id)
					continue
				var dun: Dictionary = poi.get("dungeon", {})
				var dtype := String(dun.get("type", ""))
				if dtype == "tomb":
					drop_ids.append(id)
				elif dtype == "meadow_crypt":
					dun["type"] = "crypt"
			for id in drop_ids:
				places.erase(id)
	# Drop/fail stale quests referencing pilgrimage (shrines) or purged monsters.
	if h.has("quests") and h["quests"] is Dictionary:
		var qd: Dictionary = h["quests"]
		for list_key: String in ["offered", "active", "quests"]:
			if qd.has(list_key) and qd[list_key] is Array:
				var kept: Array = []
				for q in qd[list_key]:
					if not (q is Dictionary):
						kept.append(q)
						continue
					var qd_item: Dictionary = q
					var qkind := String(qd_item.get("kind", ""))
					var qmon := String(qd_item.get("monster", ""))
					var stale := qkind == "pilgrimage" or (qmon != "" and _V5_PURGED_MONSTERS.has(qmon))
					if stale:
						var qstate := String(qd_item.get("state", ""))
						if qstate == "offered":
							continue
						if qstate == "active":
							qd_item["state"] = "failed"
					kept.append(qd_item)
				qd[list_key] = kept


static func _migrate_item_counts(items: Dictionary) -> Dictionary:
	var out := {}
	for id: String in items:
		var nid := Gear.migrate_id(id)
		out[nid] = int(out.get(nid, 0)) + int(items[id])
	return out


static func _migrate_hero_gear_v4(h: Dictionary) -> void:
	if h.has("equipment"):
		var eq: Dictionary = (h["equipment"] as Dictionary).duplicate()
		for slot: String in eq:
			eq[slot] = Gear.migrate_id(String(eq[slot]))
		h["equipment"] = eq
	for key: String in ["bag", "bank", "mule_bag"]:
		if h.has(key) and h[key] is Dictionary:
			h[key] = _migrate_item_counts(h[key])
	if h.has("sell_marks") and h["sell_marks"] is Dictionary:
		var sm := {}
		for id: String in h["sell_marks"]:
			sm[Gear.migrate_id(id)] = h["sell_marks"][id]
		h["sell_marks"] = sm
	if h.has("house") and h["house"] is Dictionary:
		var hd: Dictionary = h["house"]
		if hd.has("storage") and hd["storage"] is Dictionary:
			hd["storage"] = _migrate_item_counts(hd["storage"])
	if h.has("corpse") and h["corpse"] is Dictionary:
		var cd: Dictionary = h["corpse"]
		if cd.has("items") and cd["items"] is Dictionary:
			cd["items"] = _migrate_item_counts(cd["items"])
	if h.has("stall") and h["stall"] is Dictionary:
		var st: Dictionary = h["stall"]
		if st.has("items") and st["items"] is Dictionary:
			st["items"] = _migrate_item_counts(st["items"])
		if st.has("stock") and st["stock"] is Array:
			for entry in st["stock"]:
				if entry is Dictionary and entry.has("id"):
					entry["id"] = Gear.migrate_id(String(entry["id"]))
	if h.has("quests") and h["quests"] is Dictionary:
		var qd: Dictionary = h["quests"]
		for list_key: String in ["offered", "active", "history"]:
			if qd.has(list_key) and qd[list_key] is Array:
				for q in qd[list_key]:
					if q is Dictionary and q.has("base"):
						q["base"] = Gear.migrate_id(String(q["base"]))


static func delete(path: String = PATH) -> void:
	if exists(path):
		DirAccess.remove_absolute(path)


# --- Capture ------------------------------------------------------------------------

static func capture(world: WorldMap, hero: Hero, now_unix: float) -> Dictionary:
	return {
		"version": VERSION,
		"saved_at": now_unix,
		"layout_version": BuildingShape.layout_version,
		"biome_scale": WorldGenerator.biome_scale,
		"continent_version": WorldGenerator.continent_version,
		"world_size": WorldGenerator.world_size,
		"seed": world.generator.world_seed,
		"world": _capture_world(world),
		"hero": _capture_hero(hero),
	}


static func _capture_world(world: WorldMap) -> Dictionary:
	var gen := world.generator
	return {
		"explored": world.exploration._chunks.duplicate(),
		"explored_count": world.exploration.explored_count,
		"structures": gen.structures.duplicate(),
		"safe_rects": gen.safe_rects.duplicate(),
		"chests_opened": gen.dungeons.opened.duplicate(),
		"defeated_bosses": gen.dungeons.defeated_bosses.duplicate(),
		"boss_defeated": gen.dungeons.boss_defeated.duplicate(),
		"resources": world.resources._state.duplicate(true),
	}


static func _capture_hero(h: Hero) -> Dictionary:
	var d := {
		"name": h.hero_name,
		"cell": h.cell,
		"plan": _plain_plan(h),
		"clock": h.clock,
		"stamina": h.stamina(),
		"meal": h.meal.duplicate(),
		"last_cook": h.last_cook,
		"hp": h.hp,
		"gold": h.gold,
		"bank_gold": h.bank_gold,
		"traits": h.personality.traits.duplicate(true),
		"skills": h.skills.values.duplicate(),
		"bag": h.bag.items.duplicate(),
		"bank": h.bank.items.duplicate(),
		"equipment": h.equipment.duplicate(),
		"glow_known": h.glow_known,
		"known_spells": h.known_spells.duplicate(),
		"found_scrolls": h.found_scrolls.duplicate(),
		"horse": h.horse.duplicate(),
		"mule": h.mule.duplicate(), "mule_bag": h.mule_bag.items.duplicate(),
		"orders": h.orders.to_dict(),
		"glow_left": h.glow_left,
		"priorities": h.priorities.duplicate(),
		"directions": h.direction_priorities.duplicate(),
		"stats": h.stats.duplicate(true),
		"story_act": h.story.act_index,
		"story_bonuses": h.story.bonuses.duplicate(),
		"log": h.adventure_log.entries.slice(maxi(0, h.adventure_log.entries.size() - LOG_KEEP)),
		"grudge": h.grudge_kind,
		"blessing_until": h.blessing_until,
		"biomes_seen": h._biomes_seen.duplicate(),
		"next_explore_log": h._next_explore_log,
		"memory": _capture_memory(h.memory),
		"plot_cache": h.plot_cache.duplicate(),
		"boss_return": h.boss_return.duplicate(),
		"sell_marks": h.sell_marks.duplicate(),
		"tool_wear": h.tool_wear.duplicate(),
		"stall": h.stall.duplicate(true),
		"quests": h.quests.to_dict(),
		"life": h.life.to_dict(),
		"mana": h.mana(), "tp_day": h.tp_day, "tp_used": h.tp_used, "bookmarks": h.bookmarks.duplicate(true),
		"attributes": h.attributes.duplicate(),
		"archetype": h.archetype,
		"female": h.female, "hair_style": h.hair_style, "hair_color": h.hair_color, "skin_color": h.skin_color,
		"returning_to_boss": h.returning_to_boss,
		"city_plot": h.city_plot.duplicate(),
		"land": Land.to_dict(h),
		"farm": Farming.to_dict(h),
		"fish_log": h.fish_log.duplicate(),
		"trophies": h.trophies.duplicate(),
	}
	if h.voyage != null:
		d["voyage"] = h.voyage.to_dict(h)  # (aboard a boat: the cell is on the water, the plan holds the trip)
	if h.house != null:
		d["house"] = {"deed": h.house.deed_id, "rect": h.house.rect, "storage": h.house.storage.items.duplicate(),
			"furniture": h.house.furniture.duplicate(), "built_at": h.house.built_at}
	if not h.boss_event.is_empty():
		# The boss itself isn't saved (monsters respawn); remember the event so loading
		# can either let the player watch now or count it as a retreat.
		d["boss_event"] = {"name": h.boss_event["name"], "place": h.boss_event["place"], "slot": h.boss_event["slot"],
			"state": h.boss_event["state"], "started": h.boss_event["started"], "cell": h.boss_event.get("cell", h.cell)}
	return d


## What the hero was doing, to take up again on loading ({} for fights, ghost runs and the like, and
## for a plan that holds a live object).
static func _plain_plan(h: Hero) -> Dictionary:
	var act := int(h.plan.get("act", -1))
	if h.plan.is_empty() or act in [Brain.Act.FIGHT, Brain.Act.FLEE, Brain.Act.GHOST, Brain.Act.BOSS_WAIT, Brain.Act.CHALLENGE] or not _is_plain(h.plan):
		return {}
	var kept: Dictionary = h.plan.duplicate(true)
	for k: String in ["making", "stepped", "crafted", "ledger_outer"]:  # (a half-made piece starts over)
		kept.erase(k)
	return kept


static func _is_plain(v: Variant) -> bool:
	if typeof(v) in [TYPE_OBJECT, TYPE_CALLABLE, TYPE_SIGNAL, TYPE_RID]:
		return false
	if v is Dictionary:
		for k: Variant in v:
			if not _is_plain(k) or not _is_plain(v[k]):
				return false
	elif v is Array:
		for x: Variant in v:
			if not _is_plain(x):
				return false
	return true


static func _capture_memory(m: HeroMemory) -> Dictionary:
	return {
		"last_town_visit": m.last_town_visit, "last_home_visit": m.last_home_visit, "last_prayer": m.last_prayer,
		"dungeon_left": m.dungeon_left.duplicate(), "boss_retry": m.boss_retry.duplicate(),
		"places": m.places.duplicate(true), "nodes": m._nodes.duplicate(true), "depleted": m._depleted.duplicate(),
		"blacklist": m._blacklist.duplicate(), "worked": m._worked.duplicate(), "known_count": m.known_count,
	}


# --- Restore ------------------------------------------------------------------------

## Puts the saved world state back. Call before the hero is created.
static func restore_world(world: WorldMap, w: Dictionary) -> void:
	var gen := world.generator
	world.exploration._chunks = (w.get("explored", {}) as Dictionary).duplicate()
	world.exploration.explored_count = int(w.get("explored_count", 0))
	gen.structures = (w.get("structures", {}) as Dictionary).duplicate()
	gen.safe_rects.assign(w.get("safe_rects", []))
	gen.dungeons.opened = (w.get("chests_opened", {}) as Dictionary).duplicate()
	if int(w.get("migrated_from", VERSION)) < 7:
		for oc: Variant in gen.dungeons.opened.keys():  # (chests of the old caves and mines: the new ones stand elsewhere)
			if oc is Vector2i and Dungeons.is_dungeon(oc) and Dungeons.uses_mine_layout(String(gen.dungeons.dungeon_of(Dungeons.locate(oc)["region"]).get("type", ""))):
				gen.dungeons.opened.erase(oc)
	gen.dungeons.defeated_bosses = (w.get("defeated_bosses", {}) as Dictionary).duplicate()
	gen.dungeons.boss_defeated = (w.get("boss_defeated", {}) as Dictionary).duplicate()
	world.resources._state = (w.get("resources", {}) as Dictionary).duplicate(true)
	if int(w.get("migrated_from", VERSION)) < 2 or int(w.get("layout_from", BuildingShape.layout_version)) < BuildingShape.layout_version:
		_migrate_world_v1(world)  # (v1: the old town's surroundings; a new layout: the old city's houses and clearings)


## A version-1 world, or one made in an older city layout: anything built or cleared where the
## city now stands is dropped, so the city's own ground shows; safe zones there go too.
static func _migrate_world_v1(world: WorldMap) -> void:
	var gen := world.generator
	var t := gen.town
	if t == null:
		return
	for c: Vector2i in gen.structures.keys():
		if t.contains(c):
			gen.structures.erase(c)
	var keep: Array[Rect2i] = []
	for r in gen.safe_rects:
		if not r.intersects(t.bounds):
			keep.append(r)
	gen.safe_rects.assign(keep)


## Puts the saved hero back over a freshly set-up hero (same seed, so the sprite and
## signal wiring are already in place).
static func restore_hero(h: Hero, d: Dictionary) -> void:
	h.hero_name = String(d.get("name", h.hero_name))
	var p := Personality.new()
	for t: Dictionary in d.get("traits", []):
		var entry := t.duplicate()
		entry["active"] = int(Personality.trait_def(entry["id"]).get("active_from", 1)) <= Personality.CURRENT_MILESTONE
		p.traits.append(entry)
	p._apply()
	h.personality = p
	h.skills.values.merge(d.get("skills", {}), true)
	for sk: String in h.skills.values:
		h.skills.values[sk] = maxf(float(h.skills.values[sk]), Skills.start())  # every skill starts at 20%
	if h.skills.values.has("unarmed"):  # Unarmed became Wrestling (v0.24)
		h.skills.values["wrestling"] = maxf(float(h.skills.values.get("wrestling", 0.0)), float(h.skills.values["unarmed"]))
		h.skills.values.erase("unarmed")
	h.bag.items = (d.get("bag", {}) as Dictionary).duplicate()
	h.bank.items = (d.get("bank", {}) as Dictionary).duplicate()
	h.gold = int(d.get("gold", 0))
	h.bank_gold = int(d.get("bank_gold", 0))
	h.equipment = (d.get("equipment", h.equipment) as Dictionary).duplicate()
	h.hands_rule()  # (older saves may hold a weapon and a spellbook together)
	h.ensure_torch()  # (saves from before torches)
	h.ensure_quiver()  # (saves from when bows shot arrows)
	h.glow_known = bool(d.get("glow_known", false))
	h.known_spells = (d.get("known_spells", {"fireball": true}) as Dictionary).duplicate()  # older saves: Fireball only
	h.known_spells["fireball"] = true
	h.found_scrolls = (d.get("found_scrolls", {}) as Dictionary).duplicate()
	h.horse = (d.get("horse", {}) as Dictionary).duplicate()
	h.mule = (d.get("mule", {}) as Dictionary).duplicate()
	h.mule_bag.items = (d.get("mule_bag", {}) as Dictionary).duplicate()
	if d.has("orders"):
		h.orders.from_dict(d["orders"])
	else:
		h.orders.from_interests(h.life.interests)  # (saves from before orders)
	h.life.interests = h.orders.interests()
	h.glow_left = float(d.get("glow_left", 0.0))
	h.priorities.merge(d.get("priorities", {}), true)
	h.direction_priorities.merge(d.get("directions", {}), true)
	h.stats.merge(d.get("stats", {}), true)
	h.story.act_index = int(d.get("story_act", 0))
	h.story.bonuses = (d.get("story_bonuses", {}) as Dictionary).duplicate()
	h.adventure_log.entries.assign(d.get("log", []))
	h.grudge_kind = String(d.get("grudge", ""))
	h.blessing_until = float(d.get("blessing_until", -1.0))
	h._biomes_seen = (d.get("biomes_seen", {}) as Dictionary).duplicate()
	h._next_explore_log = int(d.get("next_explore_log", Hero.EXPLORE_LOG_EVERY))
	h.clock = float(d.get("clock", 0.0))
	h._stamina = float(d.get("stamina", -1.0))  # (-1: full; saves before 13 had `fatigue`, dropped)
	h.last_cook = float(d.get("last_cook", -1.0e9))
	var saved_meal: Dictionary = (d.get("meal", {}) as Dictionary).duplicate()
	h.meal = saved_meal if float(saved_meal.get("left", 0.0)) > 0.0 else {}
	h.plot_cache = (d.get("plot_cache", {}) as Dictionary).duplicate()
	h.boss_return = (d.get("boss_return", {}) as Dictionary).duplicate()
	h.sell_marks = (d.get("sell_marks", {}) as Dictionary).duplicate()
	h.tool_wear = (d.get("tool_wear", {}) as Dictionary).duplicate()
	h.stall = (d.get("stall", {}) as Dictionary).duplicate(true)
	h.quests.from_dict(d.get("quests", {}))
	h._mana = float(d.get("mana", -1.0))
	h.tp_day = int(d.get("tp_day", -1))
	h.tp_used = int(d.get("tp_used", 0))
	h.bookmarks = (d.get("bookmarks", []) as Array).duplicate(true)
	h.life.from_dict(d.get("life", {}))
	h.archetype = String(d.get("archetype", ""))
	h.set_female(bool(d.get("female", false)))
	h.set_features(d)
	if d.has("attributes"):
		h.attributes = (d["attributes"] as Dictionary).duplicate()
	h.returning_to_boss = d.get("returning_to_boss", null)
	h.fish_log = (d.get("fish_log", {}) as Dictionary).duplicate()
	h.trophies = (d.get("trophies", []) as Array).duplicate()
	var relayout := int(d.get("layout_from", BuildingShape.layout_version)) < BuildingShape.layout_version
	var old_plot: Dictionary = (d.get("city_plot", {}) as Dictionary).duplicate()
	h.city_plot = {} if relayout else old_plot  # (a new layout: the old plot's id and rect mean nothing; see _restore_house_relayout)
	if not h.city_plot.is_empty() and CityPlots.plot(h.world().generator, int(h.city_plot["sid"])).is_empty():
		h.city_plot = {}  # (the city changed under the save: no such plot any more)
	_restore_memory(h.memory, d.get("memory", {}))
	h._apply_bonuses()
	h.hp = clampf(float(d.get("hp", h.max_hp)), 1.0, h.max_hp)
	h.is_ghost = false
	h._apply_gear_bonuses()
	h._refresh_look()
	var from := int(d.get("migrated_from", VERSION))
	var moved_from := Rect2i()  # where the house stood, if the layout change moved it
	var old_land := _land_rect(d)
	var shift := Vector2i.ZERO  # how far the hero's land went
	if relayout and old_land.has_area():
		shift = _move_land(h, d, old_land)
	if shift != Vector2i.ZERO:
		pass  # (the house went with it)
	elif relayout and old_land.has_area() and d.has("house") and old_land.encloses((d["house"] as Dictionary)["rect"]):
		var kept: Dictionary = d["house"]
		Housing.restore(h, String(kept["deed"]), kept["rect"], kept.get("storage", {}), kept.get("furniture", {}), float(kept.get("built_at", 0.0)))
	elif d.has("house"):
		var hd: Dictionary = d["house"]
		if from < 2 and not _old_house_fits(h, hd["rect"]):
			_refund_house(h, hd)
		elif relayout:
			moved_from = _restore_house_relayout(h, hd, old_plot)
		else:
			Housing.restore(h, String(hd["deed"]), hd["rect"], hd.get("storage", {}), hd.get("furniture", {}), float(hd.get("built_at", 0.0)))
	if relayout and not d.has("house") and not old_plot.is_empty():
		_reown_plot(h, old_plot)  # (a plot with no house on it: the city's one plot is theirs now)
	if shift == Vector2i.ZERO:
		Land.restore(h, d.get("land", {}) if d.get("land", {}) is Dictionary else {})
	var farm: Array = (d.get("farm", []) as Array).duplicate(true) if d.get("farm", []) is Array else []
	for crop: Dictionary in farm:
		crop["x"] = int(crop["x"]) + shift.x
		crop["y"] = int(crop["y"]) + shift.y
	Farming.restore(h, farm)
	var moved_out := Rect2i()  # (v16: where a city house stood before it moved out onto land)
	if from < 16:
		var moved := Land.migrate(h)  # (v16: houses only on the hero's own land outside the city)
		if String(moved["text"]) != "":
			h.say("life", {"text": String(moved["text"])})
		moved_out = moved["moved_from"]
	if relayout:
		_migrate_layout_references(h)
	if d.has("corpse"):  # (an old save: death leaves no corpse any more)
		var c: Dictionary = d["corpse"]
		h.return_belongings(c.get("items", {}), int(c.get("gold", 0)), c.get("worn", {}))
	if from < 2:
		h.teleport(h.world().generator.town.spawn_cell)  # the old town is gone: wake up in the city
		h.say("life", {"text": "%s wakes in the city that has grown where the old town stood. Skills, purse and bank are as they were." % h.hero_name})
	else:
		var at: Vector2i = d.get("cell", h.cell)
		if shift != Vector2i.ZERO and old_land.has_point(Upstairs.locate(at)["world"]):
			var there: Vector2i = Vector2i(Upstairs.locate(at)["world"]) + shift  # (at home: at the same place of the land that moved)
			at = h.house.inside() if h.house != null and h.house.rect.has_point(there) else _safe_cell(h, there)
		elif relayout and shift == Vector2i.ZERO and old_land.has_point(Upstairs.locate(at)["world"]) and h.world().generator.is_walkable(at):
			pass  # (at home, on land that stays as it is)
		elif relayout:
			at = _migrated_cell(h, at, moved_from)
		elif moved_out.has_area() and h.house != null and moved_out.has_point(Upstairs.locate(at)["world"]):
			at = h.house.inside()  # (v16: in the city house that moved out: in the same house, on its land)
		elif Upstairs.is_upstairs(at) and not h.world().generator.is_walkable(at):
			at = h.nearest_walkable(at, 6)  # (B4: an upper floor now has its layout's furniture where they stood)
		elif h.world().generator.hedge_at(at) or HouseShapes.stands_at(h.world().generator, at):
			at = h.nearest_walkable(at, 6)  # (saved before the hedges round the towns, or the bays and chimneys of its houses, were solid)
		elif from < 5 and Dungeons.is_dungeon(at) and not h.world().generator.is_walkable(at):
			at = h.world().generator.town.spawn_cell  # (v5: hero was in a dungeon removed by the 3-biome overhaul)
		elif from < 7 and Dungeons.is_dungeon(at) and not h.world().generator.is_walkable(at):
			at = h.world().generator.dungeons.safe_cell(at)  # (v7: the old cave or mine is gone: the level's way in)
		h.teleport(at)
	if d.has("voyage"):  # (last: the teleport above would end a trip)
		Sailing.restore(h, d["voyage"], d.get("plan", {}))  # back on the boat, in the phase it was saved in


# --- Land that a new city layout has grown over (world rebuild S3-07) --------------------------

static func _land_rect(d: Dictionary) -> Rect2i:
	var land: Variant = d.get("land", {})
	if not land is Dictionary or not (land as Dictionary).has("rect"):
		return Rect2i()
	var a: Array = land["rect"]
	return Rect2i(int(a[0]), int(a[1]), int(a[2]), int(a[3]))


## Is the hero's land still open country, or do the city, a place or a road of the new layout lie on it?
static func _land_stands(gen: WorldGenerator, land: Rect2i) -> bool:
	if gen.town != null and land.grow(2).intersects(gen.town.clearing):
		return false
	for y in range(land.position.y, land.end.y):
		for x in range(land.position.x, land.end.x):
			var c := Vector2i(x, y)
			if gen.structures.has(c):
				continue
			var t := gen.tile_at(c)
			if not Housing.FLAT.has(t) and t != WorldGenerator.Tile.TREE and not Land._natural_wall(gen, c):
				return false
	return gen.pois.poi_at(land.get_center()).is_empty()


## Land that cannot stay goes to the nearest open country of the same size, with its house, stored goods, furniture and what was paid for it
## (the crops: restore_hero). Returns how far it went, ZERO when it stays.
static func _move_land(h: Hero, d: Dictionary, land: Rect2i) -> Vector2i:
	var world := h.world()
	var gen := world.generator
	if _land_stands(gen, land):
		return Vector2i.ZERO
	var no_beach := func(r: Rect2i) -> bool: return Land._sand_share(gen, r) <= float(Land.data().get("max_sand_share", 0.25))
	var target := Housing.find_plot_near(gen, land.size, land.get_center(), 500, no_beach)
	if not target.has_area():
		target = Housing.find_plot_near(gen, land.size, land.get_center(), 500)
	if not target.has_area():
		return Vector2i.ZERO  # (never seen)
	var shift := target.position - land.position
	var hd: Dictionary = d.get("house", {})
	world.clear_structure(land)
	gen.safe_rects.erase(land)
	if not hd.is_empty():
		gen.safe_rects.erase((hd["rect"] as Rect2i).grow(int(Housing.data().get("plot", {}).get("margin", 2))))
	h.land = {}
	Land.buy(h, target, true)
	h.land["paid"] = int((d["land"] as Dictionary).get("paid", 0))
	if not hd.is_empty():
		var deed := String(hd["deed"])
		h.bag.add(deed, 1)  # (Housing.place takes one)
		var built := Housing.place(h, deed, Rect2i((hd["rect"] as Rect2i).position + shift, (hd["rect"] as Rect2i).size))
		built.built_at = float(hd.get("built_at", built.built_at))
		built.furniture = (hd.get("furniture", {}) as Dictionary).duplicate()
		built.storage.items = (hd.get("storage", {}) as Dictionary).duplicate()
		built.storage.capacity = built.capacity()
		Housing.sync_props(h)
	h.say("life", {"text": "The city has grown over %s's land. The city gave the same plot a little way off, with %s." % [h.hero_name,
		"the house, its contents and every crop" if not hd.is_empty() else "its fence and every crop"]})
	return shift


# --- Moving to the open-cities layout (save version 4) --------------------------------------

## A house from an older city layout: on the old city plot it goes to the city's new plot, else (or
## when the new plot can't hold it) out in the wilds nearest to where it stood; a wilds house that is
## still on open land stays. Furniture, stored goods and the house's age come along; a plot paid for
## and given up is paid back. Returns the old rect when the house moved (else Rect2i()).
static func _restore_house_relayout(h: Hero, hd: Dictionary, old_plot: Dictionary) -> Rect2i:
	var world := h.world()
	var gen := world.generator
	var rect: Rect2i = hd["rect"]
	var deed := String(hd["deed"])
	var margin := int(Housing.data().get("plot", {}).get("margin", 2))
	var on_old_plot := not old_plot.is_empty() and (old_plot["rect"] as Rect2i).encloses(rect)
	if not on_old_plot and gen.town != null and not rect.grow(margin + 4).intersects(gen.town.bounds) and Housing.plot_ok(gen, rect, rect):
		Housing.restore(h, deed, rect, hd.get("storage", {}), hd.get("furniture", {}), float(hd.get("built_at", 0.0)))
		return Rect2i()
	# The house moves. Its old ground comes back first.
	world.clear_structure(rect)
	gen.safe_rects.erase(rect.grow(margin))
	var size := Housing.size_of(deed)
	var target := Rect2i()
	var sid := -1
	if on_old_plot:
		for p in CityPlots.plots(gen):
			var r := CityPlots.house_rect(gen, p, size)
			if r.has_area():
				target = r
				sid = int(p["sid"])
				h.city_plot = {"sid": sid, "rect": p["rect"], "price": int(old_plot.get("price", p["price"]))}  # (paid for once already)
				break
	if not target.has_area():
		target = Housing.find_plot_near(gen, size, rect.get_center())
	if not target.has_area():
		_refund_house(h, hd)  # nowhere at all: nothing is lost, the deed goes back in the bag
		_pay_back_plot(h, old_plot)
		return Rect2i()
	if sid < 0:
		_pay_back_plot(h, old_plot)  # (the city has no plot for them any more: the price comes back)
	var built := Housing.place(h, deed, target)
	built.built_at = float(hd.get("built_at", built.built_at))
	built.furniture = (hd.get("furniture", {}) as Dictionary).duplicate()
	built.storage.items = (hd.get("storage", {}) as Dictionary).duplicate()
	built.storage.capacity = built.capacity()
	Housing.sync_props(h)
	h.say("life", {"text": "%s's %s has moved with the city: it stands %s now, with everything in it." % [
		h.hero_name, built.kind_name().to_lower(), "on the city's plot" if sid >= 0 else "out in the wilds"]})
	return rect


static func _pay_back_plot(h: Hero, old_plot: Dictionary) -> void:
	if not old_plot.is_empty():
		h.bank_gold += int(old_plot.get("price", 0))


## An owned plot with no house: the city's one plot becomes theirs.
static func _reown_plot(h: Hero, old_plot: Dictionary) -> void:
	for p in CityPlots.plots(h.world().generator):
		h.city_plot = {"sid": int(p["sid"]), "rect": p["rect"], "price": int(old_plot.get("price", p["price"]))}
		return
	_pay_back_plot(h, old_plot)


## True if a hero may stand on `c` in the new city: open ground, not in a building, not a dungeon.
static func _open_cell(h: Hero, c: Vector2i) -> bool:
	var gen := h.world().generator
	if Upstairs.is_upstairs(c) or Dungeons.is_dungeon(c) or not gen.is_walkable(c):
		return false
	if h.house != null and h.house.rect.has_point(c):
		return false
	var t := gen.town
	return t == null or not t.contains(c) or t.building_at(c).is_empty()


## The nearest open cell to `at` (rings out to SAFE_CELL_RADIUS), else the city spawn.
static func _safe_cell(h: Hero, at: Vector2i) -> Vector2i:
	if _open_cell(h, at):
		return at
	for r in range(1, SAFE_CELL_RADIUS + 1):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) == r and _open_cell(h, at + Vector2i(dx, dy)):
					return at + Vector2i(dx, dy)
	return h.world().generator.town.spawn_cell


## Where a hero from an older layout wakes: dungeons as they were; their own house, if it did not
## move; the new house's floor if they were in the one that moved; else the nearest open ground
## (an upper floor of a building that is gone counts as the ground below it).
static func _migrated_cell(h: Hero, at: Vector2i, moved_from: Rect2i) -> Vector2i:
	if Dungeons.is_dungeon(at):
		return at
	var loc := Upstairs.locate(at)
	var ground: Vector2i = loc["world"]
	if h.house != null:
		if moved_from.has_area():
			if moved_from.has_point(ground):
				return h.house.inside()  # (in the old house: in the same house, wherever it stands now)
		elif h.house.rect.has_point(ground) and h.world().generator.is_walkable(at):
			return at  # (their own house, which did not move)
	return _safe_cell(h, ground)


## Everything else that points into the old city: the horse's post, bookmarks, the memory of places
## and resource spots, quests. Re-resolved against the new city or dropped.
static func _migrate_layout_references(h: Hero) -> void:
	var gen := h.world().generator
	var town := gen.town
	if town == null:
		return
	# The horse tied at a post that is gone: the nearest post of the new city, else the Stables.
	if String(h.horse.get("where", "")) == "post":
		var old: Vector2i = h.horse.get("post", SettlementTown.NO_CELL)
		if not town.is_post(old):
			var np := town.post_for(old)
			if np == SettlementTown.NO_CELL:
				np = town.post_for(town.spawn_cell)
			if np != SettlementTown.NO_CELL:
				h.horse["post"] = np
			else:
				h.horse["where"] = "stables"
				h.horse.erase("post")
	h.horse.erase("stable")
	# Teleport bookmarks in a now-blocked cell move to open ground beside it.
	for b: Dictionary in h.bookmarks:
		var bc: Array = b.get("cell", [0, 0])
		var cell := Vector2i(int(bc[0]), int(bc[1]))
		if not Dungeons.is_dungeon(cell) and not Upstairs.is_upstairs(cell) and town.contains(cell) and not _open_cell(h, cell):
			var fixed := _safe_cell(h, cell)
			b["cell"] = [fixed.x, fixed.y]
	# Places the hero remembers: a location the new world no longer has is forgotten.
	var gone: Array = []
	for id in h.memory.places:
		var poi: Dictionary = (h.memory.places[id] as Dictionary).get("poi", {})
		if poi.has("center") and poi.has("id"):
			var now := gen.pois.poi_at(poi["center"])
			if now.is_empty() or now.get("id") != poi["id"]:
				gone.append(id)
	for id in gone:
		h.memory.places.erase(id)
	# Resource spots remembered inside the (new, larger) city are not gatherable there.
	for t in h.memory._nodes:
		var bucket: Dictionary = h.memory._nodes[t]
		for chunk in bucket.keys():
			var kept: Array[Vector2i] = []
			for c: Vector2i in bucket[chunk]:
				if not town.contains(c):
					kept.append(c)
			if kept.is_empty():
				bucket.erase(chunk)
			else:
				bucket[chunk] = kept
	_migrate_quests(h)


## Quests handed in at the home town go to its new plaza; a letter for a townsperson follows their new
## home or ends if they are gone; one whose site now lies inside the city is dropped (items dropped too).
static func _migrate_quests(h: Hero) -> void:
	var town := h.world().generator.town
	var log := h.quests
	for q: Dictionary in log.quests.duplicate():
		var state := String(q.get("state", ""))
		if state in ["done", "failed"]:
			continue
		var dead := false
		if String(q.get("turn_in_name", "")) == town.town_name:
			q["turn_in"] = town.plaza.get_center()
		if String(q.get("kind", "")) == "message":
			var who := String(q.get("dest_name", ""))
			var found := false
			for sp: Dictionary in town.npc_specs:
				if String(sp.get("name", "")) == who:
					q["site"] = sp["home"]
					found = true
					break
			dead = not found
		else:
			var site: Vector2i = q.get("site", Quests.NONE)
			var area: Rect2i = q.get("area", Rect2i())
			dead = (site != Quests.NONE and town.contains(site)) or (area.has_area() and area.intersects(town.bounds))
		if dead:
			if state == "offered":
				log.quests.erase(q)
			else:
				q["state"] = "failed"
				Quests.drop_quest_items(h, q)
				if log.priority_id == String(q.get("id", "")):
					log.priority_id = ""
	log.changed.emit()


## Version-1 house: still standing if it is on open land outside the city (the wilds plot
## rules, ignoring the house itself).
static func _old_house_fits(h: Hero, rect: Rect2i) -> bool:
	var gen := h.world().generator
	if gen.town != null and rect.grow(int(Housing.data().get("plot", {}).get("margin", 2)) + 4).intersects(gen.town.bounds):
		return false
	return Housing.plot_ok(gen, rect, rect)


## A version-1 house that no longer fits: taken down. Its storage goes to the bank, its
## furniture is refunded (data/city_plots.json "migration"), and the deed goes back in the bag,
## so the hero buys a city plot (or finds land) and builds it again: the fresh plot offer.
static func _refund_house(h: Hero, hd: Dictionary) -> void:
	var world := h.world()
	var gen := world.generator
	var rect: Rect2i = hd["rect"]
	var margin := int(Housing.data().get("plot", {}).get("margin", 2))
	world.clear_structure(rect)
	gen.safe_rects.erase(rect.grow(margin))
	for id: String in hd.get("storage", {}):
		h.bank.add(id, int(hd["storage"][id]))
	var share := float((CityPlots.data().get("migration", {}) as Dictionary).get("furniture_refund", 1.0))
	var refund := 0
	for id: String in hd.get("furniture", {}):
		refund += int(float(Housing.furniture(id).get("price", 0)) * share) * int(hd["furniture"][id])
	h.bank_gold += refund
	var deed := String(hd["deed"])
	h.bag.add(deed)
	h.say("life", {"text": "The old %s is gone with the old town. Its stores went to the bank, the furniture was paid back (%d gold), and the deed is back in the pack: time to find a plot." % [
		String(Housing.deed(deed).get("name", "house")).to_lower(), refund]})


static func _restore_memory(m: HeroMemory, d: Dictionary) -> void:
	if d.is_empty():
		return
	m.last_town_visit = float(d.get("last_town_visit", m.last_town_visit))
	m.last_home_visit = float(d.get("last_home_visit", m.last_home_visit))
	m.last_prayer = float(d.get("last_prayer", m.last_prayer))
	m.dungeon_left = (d.get("dungeon_left", {}) as Dictionary).duplicate()
	m.boss_retry = (d.get("boss_retry", {}) as Dictionary).duplicate()
	m.places = (d.get("places", {}) as Dictionary).duplicate(true)
	var nodes: Dictionary = d.get("nodes", {})
	for t: int in nodes:
		var bucket := {}
		for chunk: Vector2i in nodes[t]:
			var cells: Array[Vector2i] = []
			cells.assign(nodes[t][chunk])
			bucket[chunk] = cells
		m._nodes[t] = bucket
	m._depleted = (d.get("depleted", {}) as Dictionary).duplicate()
	m._blacklist = (d.get("blacklist", {}) as Dictionary).duplicate()
	m._worked = (d.get("worked", {}) as Dictionary).duplicate()
	m.known_count = int(d.get("known_count", 0))
