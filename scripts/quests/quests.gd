class_name Quests
extends RefCounted
## Quests: procedural generation (a short two-sentence story built from data/quests.json),
## the rules that move a quest along (kills, items carried, arriving somewhere, handing
## in), rewards, and the things that start them (talking to NPCs, overheard gossip, finding
## places and items, chance encounters). State lives in hero.quests (QuestLog).
##
## Quest fields: id, state (offered / active / done / failed), kind, rarity (0-4), title, text,
## source, source_line, giver, stage (do / go / return), need, have, item, monster, site
## (where to go, or NONE), area (clear: the place's rect), turn_in (cell), turn_in_name,
## dest_name, reward {gold, items, magic, skill, skill_gain}, villain, place.

const NONE := Vector2i(99999, 99999)
## Commissions only go to heroes who practise the trade (this much skill in it).
const CRAFT_SKILL_MIN := 15.0

const SOURCES := {
	"npc": ["kill", "gather", "craft", "fish", "deliver", "find", "recover", "clear", "message", "scout", "pilgrimage", "bounty"],
	"overheard": ["clear", "recover", "slay", "kill", "fish", "deliver", "bounty", "scout"],
	"encounter": ["deliver", "find", "kill", "gather", "recover", "scout", "pilgrimage", "message"],
	"found": ["clear", "kill"],
}
const KILL_KINDS := [["cutpurse", "brigand", "goblin"], ["hill_raider", "goblin_shaman", "bog_ghoul", "skeleton"]]
const GATHER_KIND := {"ore": "mining", "ingot": "mining", "wood": "lumberjacking"}

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json("res://data/quests.json")
	return _data


static func rarity_def(r: int) -> Dictionary:
	return (data()["rarities"] as Array)[clampi(r, 0, 4)]


static func rarity_name(r: int) -> String:
	return String(rarity_def(r)["name"])


static func rarity_color(r: int) -> Color:
	return Color(String(rarity_def(r)["color"]))


# --- Generation -----------------------------------------------------------------------------

## A new quest for `source` ("npc", "overheard", "encounter", "found"). `kind` forces a type;
## ctx may carry giver (a name), poi (a discovered place), rarity (forced). {} if nothing fits.
static func generate(hero: Hero, source: String, rng: RandomNumberGenerator, kind: String = "", ctx: Dictionary = {}) -> Dictionary:
	var kinds: Array = [kind] if kind != "" else _shuffled_kinds(source, rng)
	for k: String in kinds:
		var r := int(ctx.get("rarity", -1))
		if r < 0:
			r = _roll_rarity(k, rng, 1 if hero.quests.since_uncommon >= 2 else 0)  # every third offer is at least uncommon
		var q := _build(hero, k, r, source, rng, ctx)
		if not q.is_empty() and not hero.quests.has_similar(q):
			return q
	return {}


static func _shuffled_kinds(source: String, rng: RandomNumberGenerator) -> Array:
	var weights: Dictionary = {}
	var types: Dictionary = data()["types"]
	var pool: Array = []
	for k: String in SOURCES.get(source, []):
		weights[k] = float((types[k] as Dictionary).get("weight", 1))
		pool.append(k)
	var out: Array = []
	while not pool.is_empty():
		var total := 0.0
		for k: String in pool:
			total += float(weights[k])
		var x := rng.randf() * total
		var pick: String = pool[0]
		for k: String in pool:
			x -= float(weights[k])
			if x <= 0.0:
				pick = k
				break
		out.append(pick)
		pool.erase(pick)
	return out


static func _roll_rarity(kind: String, rng: RandomNumberGenerator, min_rarity: int = 0) -> int:
	var allowed: Array = (data()["types"][kind] as Dictionary)["rarities"]
	var better := allowed.filter(func(r): return int(r) >= min_rarity)
	if not better.is_empty():
		allowed = better
	var total := 0.0
	for r in allowed:
		total += float(rarity_def(int(r))["weight"])
	var x := rng.randf() * total
	for r in allowed:
		x -= float(rarity_def(int(r))["weight"])
		if x <= 0.0:
			return int(r)
	return int(allowed[0])


static func _pick(list: Array, rng: RandomNumberGenerator) -> Variant:
	return list[rng.randi_range(0, list.size() - 1)]


static func _cap(s: String) -> String:
	return s.left(1).to_upper() + s.substr(1) if s != "" else s


static func _title_case(s: String) -> String:
	var words: Array[String] = []
	for w in s.split(" "):
		words.append(_cap(w) if not (w in ["of", "the", "a", "an", "and"]) else w)
	return " ".join(words)


static func _plural(name: String, n: int) -> String:
	return name if n == 1 else Ledger.plural(name)


static func _town(hero: Hero) -> SettlementTown:
	return hero.world().generator.town


## Places the hero has discovered, of the given types.
static func _known_places(hero: Hero, types: Array) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for entry: Dictionary in hero.memory.places.values():
		var p: Dictionary = entry["poi"]
		if String(p.get("type", "")) in types:
			out.append(p)
	return out


## A walkable open cell between min_d and max_d tiles from the home town (or NONE).
static func _random_site(hero: Hero, rng: RandomNumberGenerator, min_d: float, max_d: float) -> Vector2i:
	var gen := hero.world().generator
	for i in 60:
		var a := rng.randf() * TAU
		var d := rng.randf_range(min_d, max_d)
		var c := Vector2i((Vector2.RIGHT.rotated(a) * d).round())
		if gen.is_walkable(c) and not gen.town.contains(c) and gen.pois.poi_at(c).is_empty() and not Dungeons.is_dungeon(c) \
				and gen.tile_at(c) in [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS]:
			return c
	return NONE


## "the Forest to the north-east of Stoneport", measured the way the screen shows north.
static func describe_site(hero: Hero, cell: Vector2i) -> String:
	var gen := hero.world().generator
	var v := Vector2(cell - gen.town.plaza.get_center())
	var screen := Vector2(v.x - v.y, (v.x + v.y) * 0.5)  # screen right, screen down
	var ang := fposmod(atan2(-screen.y, screen.x), TAU)  # 0 = east, counter-clockwise
	var names := ["east", "north-east", "north", "north-west", "west", "south-west", "south", "south-east"]
	var dir: String = names[int(round(ang / (TAU / 8.0))) % 8]
	return "the %s to the %s of %s" % [WorldGenerator.BIOME_NAMES[gen.biome_at(cell)], dir, gen.town.town_name]


static func _build(hero: Hero, kind: String, rarity: int, source: String, rng: RandomNumberGenerator, ctx: Dictionary) -> Dictionary:
	var d := data()
	var gen := hero.world().generator
	var town := gen.town
	var rd := rarity_def(rarity)
	var scale := float(rd["scale"])
	var names: Dictionary = d["names"]
	var things: Dictionary = d["things"]
	var giver := String(ctx.get("giver", ""))
	var generic := giver == ""
	if generic:
		match source:
			"overheard": giver = String(_pick(["a stranger", "a tavern gossip", "a nervous clerk"], rng))
			"encounter": giver = String(_pick(names["travellers"], rng))
			_: giver = "the %s bounty board" % town.town_name
	var q := {
		"kind": kind, "rarity": rarity, "source": source, "giver": giver, "stage": "do", "need": 1, "have": 0,
		"item": "", "monster": "", "site": NONE, "area": Rect2i(), "turn_in": town.plaza.get_center(), "turn_in_name": town.town_name,
		"dest_name": "", "villain": "", "place": "", "spawned": false, "created": hero.clock,
	}
	var slots := {
		"giver": giver, "town": town.town_name, "trouble": String(_pick(things["troubles"], rng)),
		"enemy": String(_pick(things["enemy_words"], rng)), "adventurer": String(_pick(names["adventurers"], rng)),
		"count": 1, "item": "", "monsters": "", "dest": "", "thing": "", "place": "", "fort": "", "villain": "", "where": "", "quality": "", "letter": "", "recipient": "", "building": "", "shrine": "",
	}
	var title := ""
	var skill := "exploration"
	match kind:
		"kill":
			var tier: Array = KILL_KINDS[mini(rarity, 1)]
			var mk := String(_pick(tier, rng))
			var mname := String(Combat.monster_def(mk).get("name", mk))
			q["monster"] = mk
			q["need"] = roundi(rng.randf_range(6.0, 11.0) * (1.0 + 0.3 * rarity))
			q["site"] = _hunt_site(hero, mk, rng)
			slots["count"] = q["need"]
			slots["monsters"] = Ledger.plural(mname).to_lower()
			title = "Thin out the %s" % Ledger.plural(mname)
			skill = "tactics"
		"gather":
			var opts: Array = []
			for e: Dictionary in d["gather_items"]:
				if int(e["rarity"]) <= rarity and int(e["rarity"]) >= rarity - 1 and can_get(hero, String(e["id"])):
					opts.append(e)
			if opts.is_empty():
				return {}
			var e: Dictionary = _pick(opts, rng)
			var cr: Array = e["count"]
			q["item"] = e["id"]
			q["need"] = roundi(rng.randf_range(float(cr[0]), float(cr[1])) * sqrt(scale))
			slots["count"] = q["need"]
			slots["item"] = _plural(Inventory.item_name(String(e["id"])), int(q["need"])).to_lower()
			title = "Supplies for %s" % (giver if not generic else town.town_name)
			skill = "mining" if Inventory.category(String(e["id"])) in ["ore", "ingot"] else ("fishing" if Gathering.data().get("fishing", {}).get("base", []).any(func(b: Dictionary) -> bool: return b["id"] == e["id"]) else "lumberjacking")
		"craft":
			var opts: Array = []
			for e: Dictionary in d["craft_items"]:
				if int(e["rarity"]) <= rarity and int(e["rarity"]) >= rarity - 1 and hero.skills.base(String(e["skill"])) >= CRAFT_SKILL_MIN:
					opts.append(e)
			if opts.is_empty():
				return {}  # not a crafter (yet): no commissions
			var e: Dictionary = _pick(opts, rng)
			var cr: Array = e["count"]
			q["item"] = e["base"]
			q["need"] = roundi(rng.randf_range(float(cr[0]), float(cr[1])) * (1.0 + 0.15 * rarity))
			slots["count"] = q["need"]
			slots["item"] = _plural(String(Gear.base_def(String(e["base"])).get("name", e["base"])), int(q["need"])).to_lower()
			slots["quality"] = " (standard quality or better)" if rarity >= 1 else ""
			title = "Commission: %s" % Gear.base_def(String(e["base"])).get("name", e["base"])
			skill = String(e["skill"])
		"fish":
			var opts: Array = []
			for e: Dictionary in d["fish"]:
				if int(e["rarity"]) <= rarity and int(e["rarity"]) >= rarity - 1 and can_get(hero, String(e["id"])):
					opts.append(e)
			if opts.is_empty():
				return {}
			var e: Dictionary = _pick(opts, rng)
			q["item"] = e["id"]
			slots["item"] = Inventory.item_name(String(e["id"])).to_lower()
			title = "The elusive %s" % Inventory.item_name(String(e["id"]))
			skill = "fishing"
		"deliver":
			var villages := _known_places(hero, ["village"])
			if villages.is_empty():
				return {}
			var v: Dictionary = _pick(villages, rng)
			q["site"] = v["center"]
			q["stage"] = "go"
			q["dest_name"] = String(v["name"])
			q["item"] = "quest_package"
			slots["dest"] = v["name"]
			slots["thing"] = String(_pick(things["packages"], rng))
			title = "Package for %s" % v["name"]
		"return":
			var dests := _known_places(hero, ["village"])
			var dname := town.town_name
			var dcell := town.plaza.get_center()
			if not dests.is_empty() and rng.randf() < 0.6:
				var v: Dictionary = _pick(dests, rng)
				dname = String(v["name"])
				dcell = v["center"]
			q["stage"] = "return"
			q["turn_in"] = dcell
			q["turn_in_name"] = dname
			q["dest_name"] = dname
			q["item"] = "quest_keepsake"
			slots["dest"] = dname
			slots["thing"] = String(ctx.get("thing", _pick(things["keepsakes"], rng)))
			q["thing"] = String(slots["thing"])
			title = "A lost %s" % String(slots["thing"])
		"find":
			var site := _random_site(hero, rng, 50.0, 200.0)
			if site == NONE:
				return {}
			q["site"] = site
			q["stage"] = "go"
			q["item"] = "quest_keepsake"
			q["thing"] = String(_pick(things["keepsakes"], rng))
			q["place"] = describe_site(hero, site)
			slots["place"] = q["place"]
			slots["thing"] = "the " + String(q["thing"])
			title = "Lost: %s" % String(q["thing"])
		"recover":
			var site := _random_site(hero, rng, 70.0, 260.0)
			if site == NONE:
				return {}
			q["site"] = site
			q["stage"] = "go"
			q["item"] = "quest_remains"
			q["place"] = describe_site(hero, site)
			slots["place"] = q["place"]
			title = "Remains of %s" % String(slots["adventurer"])
			if generic and source == "npc":
				pass
		"clear":
			var poi: Dictionary = ctx.get("poi", {})
			if poi.is_empty():
				var forts := _known_places(hero, ["fort", "camp", "cemetery"])
				if forts.is_empty():
					return {}
				poi = _pick(forts, rng)
			q["site"] = poi["center"]
			q["area"] = (poi["rect"] as Rect2i).grow(6)
			q["need"] = clampi(int(poi.get("monster_count", 6)), 5, 14)
			q["dest_name"] = String(poi["name"])
			slots["fort"] = poi["name"]
			title = "Retake %s" % poi["name"]
			skill = "tactics"
		"slay":
			var key := "dragon" if rarity >= 4 else String(_pick(["troll", "witch"], rng))
			var v: Dictionary = (d["villains"] as Dictionary)[key]
			var site := _random_site(hero, rng, 140.0, 320.0)
			if site == NONE:
				return {}
			var vname := "%s %s" % [_pick(v["name_parts"], rng), _pick(v["epithets"], rng)]
			q["monster"] = v["monster"]
			q["villain"] = vname
			q["site"] = site
			q["stage"] = "go"
			q["place"] = describe_site(hero, site)
			slots["villain"] = vname
			slots["where"] = v["where"]
			title = "Slay %s" % vname
			skill = "tactics"
		"bounty":
			var mk := String(_pick(KILL_KINDS[mini(rarity, 1)], rng))
			var site := _hunt_site(hero, mk, rng)
			if site == NONE:
				site = _random_site(hero, rng, 80.0, 220.0)
			if site == NONE:
				return {}
			var vname := "%s %s %s" % [_pick(names["outlaw_first"], rng), _pick(names["outlaw_last"], rng), _pick(names["outlaw_titles"], rng)]
			q["monster"] = mk
			q["villain"] = vname
			q["site"] = site
			q["stage"] = "go"
			q["place"] = describe_site(hero, site)
			slots["villain"] = vname
			slots["place"] = q["place"]
			slots["monsters"] = Ledger.plural(String(Combat.monster_def(mk).get("name", mk))).to_lower()
			skill = "tactics"
		"scout":
			var site := _random_site(hero, rng, 90.0, 260.0)
			if site == NONE:
				return {}
			q["site"] = site
			q["stage"] = "go"
			q["place"] = describe_site(hero, site)
			slots["place"] = q["place"]
			skill = "exploration"
		"pilgrimage":
			var shrines := _known_places(hero, ["shrine"])
			if shrines.is_empty():
				return {}
			var s: Dictionary = _pick(shrines, rng)
			q["site"] = s["center"]
			q["stage"] = "go"
			q["dest_name"] = String(s["name"])
			slots["shrine"] = String(s["name"])
			skill = "devotion"
		"message":
			# A letter for somebody in the home town, at their place of work.
			var people: Array = town.npc_specs.filter(func(sp: Dictionary) -> bool: return String(sp.get("workplace", "")) not in ["", "House", "Market Square", "Farm"] and String(sp["name"]) != giver)
			if people.is_empty():
				return {}
			var who: Dictionary = _pick(people, rng)
			q["site"] = who["home"]
			q["stage"] = "go"
			q["dest_name"] = String(who["name"])
			q["item"] = "quest_package"
			slots["recipient"] = String(who["name"])
			slots["building"] = String(who["workplace"])
			slots["letter"] = String(_pick(things["letters"], rng))
			q["thing"] = String(slots["letter"])
		_:
			return {}
	# The story: what happened (the hook), a line or two of colour, and what's wanted (the ask).
	# Every part has many variants with slots filled from big pools, so stories rarely repeat.
	var hook_list: Array = (d["hooks"] as Dictionary)[kind]
	var hooks: Array = hook_list.filter(func(h: String) -> bool: return not (generic and h.contains("{giver}")))
	if hooks.is_empty():
		hooks = hook_list
	var hook := String(_pick(hooks, rng))
	var asks: Array = (d["asks"] as Dictionary)[kind]
	var ask := String(_pick(asks, rng))
	if generic and ask.contains("{giver}"):
		ask = ask.replace("{giver}", "the " + town.town_name + " guildhall")
	var colour: Array = (d["colour"] as Array).duplicate()
	if generic:
		colour = colour.filter(func(c: String) -> bool: return not c.contains("{giver}"))
	var lines: Array[String] = []
	for i in rng.randi_range(1, 2):
		if colour.is_empty():
			break
		lines.append(String(colour.pop_at(rng.randi_range(0, colour.size() - 1))))
	slots["mannerism"] = String(_pick(things["mannerisms"], rng))
	slots["blame"] = String(_pick(things["blames"], rng))
	slots["weather"] = String(_pick(things["weathers"], rng))
	var stake := String(_pick(things["stakes"], rng))
	slots["stake"] = stake
	slots["stake_lower"] = stake.left(1).to_lower() + stake.substr(1)
	slots["time"] = String(_pick(things["times"], rng))
	slots["time_short"] = String(_pick(things["times_short"], rng))
	slots["excuse"] = String(_pick(things["excuses"], rng)).replace("{town}", town.town_name)
	slots["landmark"] = String(_pick(things["places_of_note"], rng))
	slots["giver_short"] = giver.get_slice(" the ", 0) if not generic else town.town_name
	slots["Monsters"] = _title_case(String(slots["monsters"]))
	slots["item_title"] = _title_case(String(slots["item"]))
	slots["thing_title"] = String(q.get("thing", slots["thing"])).trim_prefix("the ")
	var ps := String(q.get("place", ""))
	slots["place_short"] = ps.get_slice(" to the ", 0).trim_prefix("the ") if ps != "" else "the wilds"
	var story := [hook] + lines + [ask]
	var parts: Array[String] = []
	for s: String in story:
		parts.append(_cap(s.format(slots)))
	q["text"] = " ".join(parts)
	var titles: Array = (d["titles"] as Dictionary).get(kind, [])
	if title == "" or rng.randf() < 0.7:
		title = String(_pick(titles, rng)).format(slots) if not titles.is_empty() else title
	q["title"] = _cap(title)
	q["source_line"] = _source_line(source, giver, rng)
	q["reward"] = _reward(kind, rarity, int(q["need"]), String(q["item"]), skill, rng)
	return q


static func _source_line(source: String, giver: String, rng: RandomNumberGenerator) -> String:
	match source:
		"npc": return "Asked by %s" % giver
		"overheard": return String(_pick(data()["overheard"], rng)).trim_suffix(": ").trim_suffix(":")
		"encounter": return "Met on the road: %s" % giver
		"found": return "Stumbled upon"
	return ""


static func _reward(kind: String, rarity: int, need: int, item: String, skill: String, rng: RandomNumberGenerator) -> Dictionary:
	var d := data()
	var base := float((d["rewards"]["base_gold"] as Dictionary).get(kind, 20))
	var mult := float(rarity_def(rarity)["reward"])
	var gold := base * mult * (1.0 + 0.05 * need) * rng.randf_range(0.9, 1.15)
	var items := {}
	if rarity >= 1:
		items["bandage"] = 4 * rarity
	if rarity >= 2:
		items[String(["iron_ingot", "silver_ore", "oak_logs"][rng.randi_range(0, 2)])] = 3 * rarity
	# Every quest pays in magic as well as coin (the rarest, in two pieces).
	var magic := int((d["rewards"]["magic_items"] as Dictionary).get(String(rarity_def(rarity)["id"]), 1))
	return {"gold": roundi(gold * float(d["rewards"].get("gold_multiplier", 1.0))), "items": items, "magic": magic, "skill": skill, "skill_gain": 0.05 * mult}


## A place far enough away to hunt `monster_kind`: a cell in a biome where it spawns.
static func _hunt_site(hero: Hero, monster_kind: String, rng: RandomNumberGenerator) -> Vector2i:
	var gen := hero.world().generator
	var table: Dictionary = (Combat.monster_data().get("biomes", {}) as Dictionary)
	for i in 80:
		var a := rng.randf() * TAU
		var dist := rng.randf_range(80.0, 260.0)
		var c := Vector2i((Vector2.RIGHT.rotated(a) * dist).round())
		var key: String = WorldGenerator.BIOME_KEYS[gen.biome_at(c)]
		if gen.is_walkable(c) and (table.get(key, {}) as Dictionary).has(monster_kind):
			return c
	return NONE


# --- Progress -------------------------------------------------------------------------------

static func count_carried(hero: Hero, q: Dictionary) -> int:
	var n := 0
	for inv: Inventory in [hero.bag, hero.bank]:
		for id: String in inv.items:
			if _counts_for(q, id):
				n += int(inv.items[id])
	return n


static func _counts_for(q: Dictionary, id: String) -> bool:
	match String(q["kind"]):
		"gather", "fish":
			return id == String(q["item"])
		"craft":
			return Gear.is_gear(id) and Gear.weapon_base(id) == String(q["item"]) and not Gear.is_magic(id) \
				and (int(q["rarity"]) < 1 or Gear.quality(id) != "low")
	return false


## What the hero's inventory says about gather / craft / fish quests (called often).
static func refresh(hero: Hero) -> void:
	var log := hero.quests
	for q in log.active():
		match String(q["kind"]):
			"gather", "craft", "fish":
				q["have"] = mini(count_carried(hero, q), int(q["need"]))
				if String(q["stage"]) == "do" and int(q["have"]) >= int(q["need"]):
					q["stage"] = "return"
					hero.say("quest", {"text": "%s: everything is ready. Time to hand it in." % q["title"]})
					log.changed.emit()
				elif String(q["stage"]) == "return" and int(q["have"]) < int(q["need"]):
					q["stage"] = "do"  # sold or lost some


static func on_kill(hero: Hero, m: Monster) -> void:
	var log := hero.quests
	for q in log.active():
		var counted := false
		match String(q["kind"]):
			"kill":
				counted = m.kind == String(q["monster"]) and String(q["stage"]) == "do"
			"clear":
				counted = String(q["stage"]) == "do" and (q["area"] as Rect2i).has_point(m.cell)
			"slay", "bounty":
				counted = String(m.quest_id) == String(q["id"])
		if counted:
			q["have"] = mini(int(q["have"]) + 1, int(q["need"]))
			if int(q["have"]) >= int(q["need"]):
				q["stage"] = "return"
				hero.say("quest", {"text": "%s: done in the field. Back to %s for the reward." % [q["title"], q["turn_in_name"]]})
			log.changed.emit()


## Called whenever the hero enters a cell: arriving at a site starts the action there (searching,
## handing something over), and arriving where a quest is handed in starts that.
static func on_cell(hero: Hero, cell: Vector2i) -> void:
	var acting_now := int(hero.plan.get("act", -1)) == Brain.Act.QUEST_WORK
	for q in hero.quests.active():
		if bool(q.get("acting", false)):
			if acting_now:
				continue
			q["acting"] = false  # interrupted (a fight, a flight...): try again when back
		if acting_now:
			return
		var stage := String(q["stage"])
		var site: Vector2i = q["site"]
		if stage == "go" and site != NONE:
			var d := Vector2(cell - site).length()
			if String(q["kind"]) in ["slay", "bounty"] and not bool(q["spawned"]) and d <= 50.0:
				_spawn_villain(hero, q)
			if d <= 5.0:
				match String(q["kind"]):
					"deliver", "message":
						_begin_action(hero, q, "hand_over", 3.0, "Handing over the package…" if String(q["kind"]) == "deliver" else "Handing over the letter…", "stance")
					"scout":
						_begin_action(hero, q, "survey", 12.0, "Surveying the land…", "cast")
					"pilgrimage":
						_begin_action(hero, q, "pray", 9.0, "Praying at the shrine…", "cast")
					"recover":
						_begin_action(hero, q, "search", 8.0, "Searching for the remains…", "cast")
					"find":
						_begin_action(hero, q, "search", 8.0, "Searching for the %s…" % String(q.get("thing", "lost item")), "cast")
		elif stage == "return":
			var home: Vector2i = q["turn_in"]
			if Vector2(cell - home).length() <= 6.0 and _can_hand_in(hero, q):
				_begin_action(hero, q, "hand_in", 2.5, "Handing in the quest…", "stance")


## Does the hero have what the quest needs handed over (counted quests need the goods)?
static func _can_hand_in(hero: Hero, q: Dictionary) -> bool:
	match String(q["kind"]):
		"gather", "craft", "fish":
			return count_carried(hero, q) >= int(q["need"])
	return true


## The hero stops and gets on with it for a few seconds (see Hero.begin_quest_action).
static func _begin_action(hero: Hero, q: Dictionary, action: String, seconds: float, text: String, anim: String) -> void:
	q["acting"] = true
	q["action"] = action
	hero.begin_quest_action(String(q["id"]), text, seconds, anim)


## The action is over: a search turns something up (with the flourish), a hand-over completes.
static func finish_action(hero: Hero, id: String) -> void:
	var q := hero.quests.get_quest(id)
	if q.is_empty():
		return
	q["acting"] = false
	match String(q.get("action", "")):
		"search":
			var item := String(q["item"])
			hero.bag.add(item)
			q["stage"] = "return"
			var what := "the %s" % String(q["thing"]) if q.has("thing") else "the remains"
			hero.say("quest", {"text": "%s: found %s! Time to take it home." % [q["title"], what]})
			FoundFlourish.spawn(hero, Vector2.ZERO, item, rarity_color(int(q["rarity"])).lightened(0.2),
				("Found: %s" % q["thing"]) if q.has("thing") else "Found the remains")
			hero.quests.changed.emit()
		"survey", "pray":
			q["stage"] = "return"
			var done_text := "seen all there is to see" if String(q["action"]) == "survey" else "the prayers are said"
			hero.say("quest", {"text": "%s: %s. Back to %s." % [q["title"], done_text, q["turn_in_name"]]})
			if String(q["action"]) == "survey":
				hero.world().reveal(q["site"], 14)
			hero.quests.changed.emit()
		"hand_over":
			complete(hero, q)
		"hand_in":
			_hand_in(hero, q)


static func _hand_in(hero: Hero, q: Dictionary) -> void:
	match String(q["kind"]):
		"gather", "craft", "fish":
			var need := int(q["need"])
			for inv: Inventory in [hero.bag, hero.bank]:
				for id: String in inv.items.keys():
					if need > 0 and _counts_for(q, id):
						need -= inv.remove(id, need)
			if need > 0:
				return  # not enough after all
	complete(hero, q)


static func _spawn_villain(hero: Hero, q: Dictionary) -> void:
	var spot := hero.nearest_walkable(q["site"], 8)
	var m := Monster.new()
	hero.world().add_child(m)
	var depth := 6 if int(q["rarity"]) >= 4 else (3 if String(q["kind"]) == "slay" else 2 + int(q["rarity"]) / 2)
	m.setup(hero.world(), String(q["monster"]), spot, hero, hash(String(q["id"])), depth)
	m.display_name = String(q["villain"])
	m.quest_id = String(q["id"])
	if hero.spawner != null:
		hero.spawner.adopt(m, String(q["id"]))
	q["spawned"] = true
	hero.say("quest", {"text": "%s is here! %s" % [q["villain"], "Steel yourself."]})


## The work is done: the quest moves to Completed, its rewards waiting for the player to look
## over and claim with Finish (see collect). Magic items are rolled now, so they can be inspected.
static func complete(hero: Hero, q: Dictionary) -> void:
	var r: Dictionary = q["reward"]
	var magic: Array = []
	for i in maxi(1, int(r.get("magic", 0))):
		magic.append(MagicItems.roll_magic(hero.rng(), "quest"))  # every quest pays a coloured item
	if hero.rng().randf() < MagicItems.chance("unique", "quest", false, int(q.get("rarity", 2)), hero.mod("luck")):
		var u := MagicItems.roll(hero.rng(), hero.owned_uniques())
		if u != "":
			magic.append(u)  # and sometimes a unique one (never one already owned)
	r["magic_ids"] = magic
	drop_quest_items(hero, q)
	hero.stats["quests_done"] = int(hero.stats.get("quests_done", 0)) + 1
	hero.life.on_quest_done()
	hero.quests.finish(q, "ready")
	hero.say("quest", {"text": "%s quest complete: %s. The reward is waiting for you in the Quests tab." % [rarity_name(int(q["rarity"])), q["title"]]})
	hero._stats_updated()


## The player pressed Finish: the rewards are handed over.
static func collect(hero: Hero, id: String) -> void:
	var q := hero.quests.get_quest(id)
	if q.is_empty() or String(q["state"]) != "ready":
		return
	var r: Dictionary = q["reward"]
	hero.gold += int(r.get("gold", 0))
	for item_id: String in r.get("items", {}):
		hero.bag.add(item_id, int(r["items"][item_id]))
	for m: String in r.get("magic_ids", []):
		hero.bag.add(m)
		hero.stats["magic_found"] = int(hero.stats.get("magic_found", 0)) + 1
		hero.say("magic_find", {"item": Gear.name_of(m), "bonus": MagicItems.describe(Gear.props(m)), "source": "a grateful %s" % String(q["giver"])})
	if not (r.get("magic_ids", []) as Array).is_empty():
		FoundFlourish.spawn(hero, Vector2.ZERO, String(r["magic_ids"][0]), Color("c58cff"), "Quest reward!")
	var sk := String(r.get("skill", ""))
	if sk != "" and hero.skills.values.has(sk):
		hero.skills.values[sk] = minf(100.0, float(hero.skills.values[sk]) + float(r.get("skill_gain", 0.0)))
	hero.quests.finish(q, "done")
	hero.say("quest", {"text": "Collected the reward for %s. %s" % [q["title"], reward_text(q)]})
	hero._stats_updated()


## The rewards, one line each, for the Completed card (magic items by name and bonus).
static func reward_lines(q: Dictionary) -> Array[String]:
	var r: Dictionary = q["reward"]
	var out: Array[String] = ["%d gold" % int(r.get("gold", 0))]
	for id: String in r.get("items", {}):
		out.append("%dx %s" % [int(r["items"][id]), Inventory.item_name(id)])
	for m: String in r.get("magic_ids", []):
		out.append("%s (%s)" % [Gear.name_of(m), MagicItems.describe(Gear.props(m))])
	var sk := String(r.get("skill", ""))
	if sk != "" and float(r.get("skill_gain", 0.0)) > 0.0:
		out.append("+%.1f%% %s" % [float(r["skill_gain"]), Skills.display_name(sk)])
	return out


static func drop_quest_items(hero: Hero, q: Dictionary) -> void:
	var id := String(q.get("item", ""))
	if id.begins_with("quest_"):
		hero.bag.remove(id, 99)


# --- Accepting, steering, texts --------------------------------------------------------------

static func on_accept(hero: Hero, q: Dictionary) -> void:
	if String(q["kind"]) in ["deliver", "message"]:
		hero.bag.add("quest_package")
	hero.say("quest", {"text": "Took on a %s quest: %s." % [rarity_name(int(q["rarity"])).to_lower(), q["title"]]})
	refresh(hero)


## Where the hero should go for a quest right now (NONE: nothing particular, just carry on).
static func destination(hero: Hero, q: Dictionary) -> Vector2i:
	match String(q["stage"]):
		"go":
			return q["site"]
		"return":
			return q["turn_in"]
		"do":
			if String(q["kind"]) in ["kill", "clear"] and q["site"] != NONE:
				var d := Vector2((q["site"] as Vector2i) - hero.cell).length()
				return q["site"] if d > 30.0 else NONE  # once there, just fight what turns up
	return NONE


## Multiplier for how much the hero wants an activity ("mining", "lumberjacking", "fishing",
## "combat", "craft"): quests being worked on make the matching work more attractive.
static func boost(hero: Hero, activity: String) -> float:
	var m := 1.0
	for q in hero.quests.active():
		if String(q["stage"]) != "do":
			continue
		var wants := ""
		match String(q["kind"]):
			"gather":
				var id := String(q["item"])
				var cat := Inventory.category(id)
				if cat in GATHER_KIND:
					wants = String(GATHER_KIND[cat])
				elif Gathering.data().get("fishing", {}).get("base", []).any(func(b: Dictionary) -> bool: return b["id"] == id) \
						or Gathering.data().get("fishing", {}).get("rare", []).any(func(b: Dictionary) -> bool: return b["id"] == id):
					wants = "fishing"
				elif id.ends_with("logs"):
					wants = "lumberjacking"
			"fish": wants = "fishing"
			"craft": wants = "craft"
			"kill", "clear", "bounty": wants = "combat"
		if wants == activity:
			m = maxf(m, 4.0 if String(q["id"]) == hero.quests.priority_id else 1.8)
	return m


## The craft base the hero should make first (a craft quest being worked on), or "".
static func wanted_craft(hero: Hero) -> String:
	for q in hero.quests.active():
		if String(q["kind"]) == "craft" and String(q["stage"]) == "do":
			return String(q["item"])
	return ""


static func reward_text(q: Dictionary) -> String:
	var r: Dictionary = q["reward"]
	var parts: Array[String] = ["%d gold" % int(r.get("gold", 0))]
	for id: String in r.get("items", {}):
		parts.append("%dx %s" % [int(r["items"][id]), Inventory.item_name(id)])
	var magic := int(r.get("magic", 0))
	if magic > 0:
		parts.append("a magic item" if magic == 1 else "%d magic items" % magic)
	return "Reward: " + ", ".join(parts)


static func progress_text(hero: Hero, q: Dictionary) -> String:
	var stage := String(q["stage"])
	if String(q["state"]) == "offered":
		return ""
	if String(q["state"]) == "ready":
		return "Done! Press Finish to claim the reward."
	match String(q["kind"]):
		"kill", "clear":
			if stage == "do":
				return "Defeated %d / %d" % [int(q["have"]), int(q["need"])]
		"gather", "craft", "fish":
			if stage == "do":
				return "Collected %d / %d" % [int(q["have"]), int(q["need"])]
	match stage:
		"go":
			return "Head for %s" % (String(q["place"]) if String(q["place"]) != "" else String(q["dest_name"]))
		"return":
			return "Return to %s" % q["turn_in_name"]
	return "In progress"


# --- Things that start quests ----------------------------------------------------------------

## Every few seconds: refresh counts, and see whether anything starts a quest.
static func tick(hero: Hero) -> void:
	refresh(hero)
	var lim: Dictionary = data()["limits"]
	var rng := hero.rng()
	# NPCs nearby may have something for the hero.
	var cooldown := float(lim.get("offer_cooldown_seconds", 1500))
	for n in hero.get_parent().get_children():
		if not (n is Npc):
			continue
		var npc := n as Npc
		if npc.npc_name == "" or not Hero.npc_here(npc) or Vector2(npc.cell - hero.cell).length() > 3.5:
			continue
		if hero.clock - float(hero.quests.npc_seen.get(npc.npc_name, -1.0e9)) < cooldown:
			continue
		hero.quests.npc_seen[npc.npc_name] = hero.clock
		if can_offer(hero) and rng.randf() < float(lim.get("npc_offer_chance", 0.5)):
			var q := generate(hero, "npc", rng, "", {"giver": npc.npc_name})
			if not q.is_empty():
				_offer(hero, q, "%s has a job for you." % npc.npc_name)
	# Out in the wild: a chance meeting, or something lying in the road.
	var gen := hero.world().generator
	if hero.in_dungeon() or gen.is_safe(hero.cell) or hero.state != Walker.State.WALKING:
		return
	if not can_offer(hero):
		return
	if rng.randf() < float(lim.get("encounter_chance", 0.04)) * 0.5:
		var q := generate(hero, "encounter", rng)
		if not q.is_empty():
			_offer(hero, q, "%s stops you on the road." % _cap(String(q["giver"])))
	elif rng.randf() < float(lim.get("find_chance", 0.025)) * 0.5:
		var thing := String(_pick(data()["things"]["keepsakes"], rng))
		var q := generate(hero, "found", rng, "return", {"thing": thing, "rarity": 1})
		if not q.is_empty():
			q["source_line"] = "Found by the road"
			hero.bag.add("quest_keepsake")
			FoundFlourish.spawn(hero, Vector2.ZERO, "quest_keepsake", Color("ffd34a"), "Found: %s" % thing)
			_offer(hero, q, "A %s lies in the road." % thing)


## Overhearing gossip on a visit to town.
static func overhear(hero: Hero) -> void:
	var lim: Dictionary = data()["limits"]
	if hero.clock - hero.quests.last_overheard < 900.0 or not can_offer(hero):
		return
	hero.quests.last_overheard = hero.clock
	if hero.rng().randf() < float(lim.get("overhear_chance", 0.3)):
		var q := generate(hero, "overheard", hero.rng())
		if not q.is_empty():
			_offer(hero, q, "You overhear something interesting.")


## A place has just come into view (a fort, camp or graveyard may need clearing).
static func on_poi_found(hero: Hero, p: Dictionary) -> void:
	if String(p.get("type", "")) in ["fort", "camp", "cemetery"] and hero.rng().randf() < 0.6 \
			and can_offer(hero):
		var q := generate(hero, "found", hero.rng(), "clear", {"poi": p, "rarity": 2 if String(p["type"]) != "fort" else 3})
		if not q.is_empty():
			_offer(hero, q, "%s looks like trouble." % p["name"])


## Offers are rationed: about two or three a day (a day away counts as 12 game hours).
static func can_offer(hero: Hero) -> bool:
	var lim: Dictionary = data()["limits"]
	return hero.clock - hero.quests.last_offer >= float(lim.get("min_gap_seconds", 16200)) \
		and hero.quests.offered().size() < int(lim.get("offered", 6))


static func _offer(hero: Hero, q: Dictionary, why: String) -> void:
	hero.quests.last_offer = hero.clock
	hero.quests.since_uncommon = 0 if int(q["rarity"]) >= 1 else hero.quests.since_uncommon + 1
	hero.quests.offer(q)
	hero.say("quest", {"text": "%s New %s quest: %s." % [why, rarity_name(int(q["rarity"])).to_lower(), q["title"]]})
	hero._stats_updated()


## The place to show on the map for a quest: where to go now, else where to hand it in.
static func map_target(q: Dictionary) -> Vector2i:
	if String(q["state"]) != "active":
		return NONE
	var site: Vector2i = q["site"]
	match String(q["stage"]):
		"go":
			return site
		"return":
			return q["turn_in"]
		"do":
			if site != NONE:
				return site
	return q["turn_in"]


## Can the hero gather this at all yet? Rare ores, woods and fish need some skill first
## (within a few points of what they require: close enough to get there doing the quest).
static func can_get(hero: Hero, id: String) -> bool:
	for kind in ["mining", "lumberjacking", "fishing"]:
		for t: Dictionary in (Gathering.data().get(kind, {}) as Dictionary).get("rare", []):
			if String(t["id"]) == id:
				return hero.skills.base(kind) >= float(t["required"]) - 5.0
	return true


## What an active quest needs the hero to spend time on, by priority key ("gather", "mining",
## "combat", "craft", "smithing"...), with how much it matters (the priority quest most).
static func needs(hero: Hero) -> Dictionary:
	var out := {}
	for q in hero.quests.active():
		if String(q["stage"]) != "do" and String(q["kind"]) != "bounty":
			continue
		var w := 1.6 if String(q["id"]) == hero.quests.priority_id else 1.0
		var keys: Array = []
		match String(q["kind"]):
			"gather":
				var gk := ""
				for kind in ["mining", "lumberjacking", "fishing"]:
					if boost(hero, kind) > 1.0:
						gk = kind
				keys = ["gather", gk] if gk != "" else ["gather"]
			"fish":
				keys = ["gather", "fishing"]
			"craft":
				keys = ["craft"]
				var base := String(q["item"])
				for e: Dictionary in data()["craft_items"]:
					if String(e["base"]) == base:
						keys.append({"blacksmithing": "smithing", "carpentry": "woodworking", "tailoring": "tailoring"}.get(String(e["skill"]), ""))
			"kill", "clear", "bounty":
				keys = ["combat"]
		for k in keys:
			if String(k) != "":
				out[String(k)] = maxf(float(out.get(String(k), 0.0)), w)
	return out


## A short "for a quest" note for the task bar when this activity is what a quest needs.
static func task_note(hero: Hero, key: String) -> String:
	for q in hero.quests.active():
		if needs_for(q).has(key):
			return " for “%s”" % q["title"]
	return ""


static func needs_for(q: Dictionary) -> Array:
	match String(q["kind"]):
		"gather", "fish": return ["gather", "mining", "lumberjacking", "fishing"]
		"craft": return ["craft"]
		"kill", "clear", "bounty": return ["combat"]
	return []
