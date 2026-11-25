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
## 4 = refined 13-item weapon/offhand roster (legacy weapon & shield IDs migrated).
## Older saves are migrated on reading (`migrate`), and the parts that need the regenerated
## world in restore_world / restore_hero (see `migrated_from`).

const VERSION := 4
const OLDEST := 1  # the oldest version that can still be migrated
const PATH := "user://save.dat"
const LOG_KEEP := 300  # adventure log lines kept in the save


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
## before it makes the world.
static func read(path: String = PATH) -> Dictionary:
	if not exists(path):
		BuildingShape.set_layout_version(BuildingShape.CURRENT)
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
	var d := migrate(v)
	BuildingShape.set_layout_version(int((v as Dictionary).get("layout_version", 1)))
	return d


## Brings a save read from disk up to VERSION (data only; the parts that need the world happen
## when it is restored). Each step marks the world and hero parts with "migrated_from".
static func migrate(data: Dictionary) -> Dictionary:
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
		var legs_for := {"leather_armor": "leather_legs", "studded_armor": "leather_legs", "steel_armor": "plate_legs"}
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
		# 3 -> 4: canonical 13-item weapon & offhand roster. Remap legacy weapon/shield IDs in
		# equipment, bag, bank, mule_bag, house storage, corpse, sell_marks, stall, and quests.
		var h4: Dictionary = d.get("hero", {})
		_migrate_hero_gear_v4(h4)
		d["hero"] = h4
	d["migrated_from"] = version
	d["version"] = VERSION
	return d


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
		"clock": h.clock,
		"fatigue": h.fatigue,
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
	}
	if h.house != null:
		d["house"] = {"deed": h.house.deed_id, "rect": h.house.rect, "storage": h.house.storage.items.duplicate(),
			"furniture": h.house.furniture.duplicate(), "built_at": h.house.built_at}
	if h.has_corpse():
		d["corpse"] = {"cell": h.corpse.cell, "items": h.corpse.items.duplicate(), "gold": h.corpse.gold, "decay_at": h.corpse.decay_at}
	if not h.boss_event.is_empty():
		# The boss itself isn't saved (monsters respawn); remember the event so loading
		# can either let the player watch now or count it as a retreat.
		d["boss_event"] = {"name": h.boss_event["name"], "place": h.boss_event["place"], "slot": h.boss_event["slot"],
			"state": h.boss_event["state"], "started": h.boss_event["started"], "cell": h.boss_event.get("cell", h.cell)}
	return d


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
	gen.dungeons.defeated_bosses = (w.get("defeated_bosses", {}) as Dictionary).duplicate()
	gen.dungeons.boss_defeated = (w.get("boss_defeated", {}) as Dictionary).duplicate()
	world.resources._state = (w.get("resources", {}) as Dictionary).duplicate(true)
	if int(w.get("migrated_from", VERSION)) < 2:
		_migrate_world_v1(world)


## A version-1 world: anything built or cleared where the city now stands (the old town's
## surroundings) is dropped, so the city's own ground shows; safe zones there go too.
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
	h.fatigue = float(d.get("fatigue", 0.0))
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
	h.city_plot = (d.get("city_plot", {}) as Dictionary).duplicate()
	if not h.city_plot.is_empty() and CityPlots.plot(h.world().generator, int(h.city_plot["sid"])).is_empty():
		h.city_plot = {}  # (the city changed under the save: no such plot any more)
	_restore_memory(h.memory, d.get("memory", {}))
	h._apply_bonuses()
	h.hp = clampf(float(d.get("hp", h.max_hp)), 1.0, h.max_hp)
	h.is_ghost = false
	h._apply_gear_bonuses()
	h._refresh_look()
	var from := int(d.get("migrated_from", VERSION))
	if d.has("house"):
		var hd: Dictionary = d["house"]
		if from < 2 and not _old_house_fits(h, hd["rect"]):
			_refund_house(h, hd)
		else:
			Housing.restore(h, String(hd["deed"]), hd["rect"], hd.get("storage", {}), hd.get("furniture", {}), float(hd.get("built_at", 0.0)))
	if d.has("corpse"):
		var c: Dictionary = d["corpse"]
		var at: Vector2i = c["cell"]
		if from < 2 and not Dungeons.is_dungeon(at) and not h.world().generator.is_walkable(at):
			at = h.nearest_walkable(at, 12)  # (a corpse where a city building now stands)
		h.restore_corpse(at, c.get("items", {}), int(c.get("gold", 0)), float(c.get("decay_at", h.clock)))
	if from < 2:
		h.teleport(h.world().generator.town.spawn_cell)  # the old town is gone: wake up in the city
		h.say("life", {"text": "%s wakes in the city that has grown where the old town stood. Skills, purse and bank are as they were." % h.hero_name})
	else:
		var at: Vector2i = d.get("cell", h.cell)
		if Upstairs.is_upstairs(at) and not h.world().generator.is_walkable(at):
			at = h.nearest_walkable(at, 6)  # (B4: an upper floor now has its layout's furniture where they stood)
		h.teleport(at)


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
