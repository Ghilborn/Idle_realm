class_name Orders
extends RefCounted
## The player's standing orders: strong suggestions that shape what the hero chooses to do (the
## hero's needs, mood and wishes still decide how much of each, and when).
##   combat    "" | "kill" (fight what turns up, nearer town) | "dungeons" (clear known
##             dungeons) | "pois" (clear known camps, forts, graveyards...)
##   scouting  one of roam (free roam), towns (follow roads to new towns), dungeons, pois
##   (only one of combat, scouting and career is picked at a time)
##   career    "" | blacksmithing | tailoring | woodworking | fishing | farming | trader
##   budget    any of home (and bigger homes later), decor (furniture and home workshops),
##             horse, drinking
##   weapon    "" | swords | maces | bows | magic;  armour  "" | plain | light | medium | heavy
##   gather_own  never buy crafting materials: gather them

const COMBAT := ["", "kill", "dungeons", "pois"]
const SCOUTING := ["roam", "towns", "dungeons", "pois"]
const CAREERS := ["", "blacksmithing", "tailoring", "woodworking", "fishing", "farming", "trader"]
const BUDGET := ["home", "decor", "horse", "drinking"]
const WEAPONS := ["", "swords", "maces", "bows", "magic"]
const ARMOURS := ["", "plain", "light", "medium", "heavy"]
const WEAPON_SKILL := {"swords": "swordsmanship", "maces": "mace_fighting", "bows": "archery", "magic": "magery"}
const ARMOUR_BASE := {"plain": "cloth_armor", "light": "leather_armor", "medium": "studded_armor", "heavy": "steel_armor"}
## What a career asks of the activity engine (Life interests).
const CAREER_INTERESTS := {
	"blacksmithing": ["craft", "smithing", "gather", "mining"],
	"tailoring": ["craft", "tailoring"],
	"woodworking": ["craft", "woodworking", "gather", "lumberjacking"],
	"fishing": ["gather", "fishing"],
	"farming": [],
	"trader": [],
}
## Places that are cleared by fighting (with monsters about them).
const HOSTILE_POIS := ["camp", "fort", "cemetery", "tomb"]

var combat := ""
var scouting := {"roam": true}
var career := ""
var budget := {"home": true, "decor": true, "horse": true, "drinking": true}
var weapon := ""
var armour := ""
var gather_own := false


func to_dict() -> Dictionary:
	return {"combat": combat, "scouting": scouting.duplicate(), "career": career, "budget": budget.duplicate(),
		"weapon": weapon, "armour": armour, "gather_own": gather_own}


func from_dict(d: Dictionary) -> void:
	combat = String(d.get("combat", combat))
	scouting = (d.get("scouting", scouting) as Dictionary).duplicate()
	career = String(d.get("career", career))
	budget = (d.get("budget", budget) as Dictionary).duplicate()
	weapon = String(d.get("weapon", weapon))
	armour = String(d.get("armour", armour))
	gather_own = bool(d.get("gather_own", gather_own))
	_one_focus()


## Only one of Combat, Scouting and Career at a time (older saves could have several):
## combat first, then career, then the first scouting pick.
func _one_focus() -> void:
	if combat != "" or career != "":
		if combat != "":
			career = ""
		scouting = {}
		return
	for k in SCOUTING:
		if bool(scouting.get(k, false)):
			scouting = {k: true}
			return
	scouting = {}


## Nothing picked (a new character): the hero chooses for itself, and spends on nothing in particular.
func clear() -> void:
	combat = ""
	scouting = {}
	career = ""
	budget = {}
	weapon = ""
	armour = ""
	gather_own = false


## No combat, scouting or career picked: the hero follows its own inclinations.
func is_free() -> bool:
	return combat == "" and not scouting.values().has(true) and career == ""


## Orders from old-style activity interests (older saves, class starting sliders).
func from_interests(i: Dictionary) -> void:
	combat = "kill" if bool(i.get("combat", false)) else ""
	scouting = {"roam": bool(i.get("explore", false))}
	career = ""
	if bool(i.get("smithing", false)) and bool(i.get("craft", false)):
		career = "blacksmithing"
	elif bool(i.get("tailoring", false)) and bool(i.get("craft", false)):
		career = "tailoring"
	elif bool(i.get("woodworking", false)) and bool(i.get("craft", false)):
		career = "woodworking"
	elif bool(i.get("fishing", false)):
		career = "fishing"
	if combat == "" and scouting.values().count(true) == 0 and career == "":
		scouting["roam"] = true
	_one_focus()


## The activity interests (Life) these orders amount to.
func interests() -> Dictionary:
	var out := {}
	for k: String in Life.MAIN_KEYS + Life.SHARE_KEYS:
		out[k] = is_free()  # nothing picked: anything goes
	if is_free():
		out["build"] = wants("home") or wants("decor")
		return out
	out["combat"] = combat != ""
	out["explore"] = scouting.values().has(true)
	for k: String in CAREER_INTERESTS.get(career, []):
		out[k] = true
	# A gatherer of their own materials also fells and digs for the trade.
	if gather_own and career in ["blacksmithing", "woodworking"]:
		out["gather"] = true
	out["build"] = wants("home") or wants("decor")
	return out


func wants(key: String) -> bool:
	if not budget.values().has(true):
		return true  # nothing ticked: the hero spends as it sees fit
	return bool(budget.get(key, false))


func scouts(key: String) -> bool:
	return bool(scouting.get(key, false))


## Which options can be picked yet: dungeon/poi orders once one is known; farming with a home.
static func available(hero: Hero) -> Dictionary:
	var dungeon := false
	var poi := false
	for entry: Dictionary in hero.memory.places.values():
		var p: Dictionary = entry["poi"]
		if not (p.get("dungeon", {}) as Dictionary).is_empty():
			dungeon = true
		if HOSTILE_POIS.has(String(p.get("type", ""))):
			poi = true
	return {"combat_dungeons": dungeon, "combat_pois": poi, "farming": hero.house != null}


# --- Shaping the hero's choices ------------------------------------------------------------------

## Leans the brain's candidate plans toward the orders (strong suggestions, not rules).
static func shape(hero: Hero, out: Array[Dictionary]) -> void:
	var o: Orders = hero.orders
	var town := hero.world().generator.town
	for c in out:
		var act := int(c["act"])
		var mult := 1.0
		match o.combat:
			"kill":
				if act == Brain.Act.FIGHT:
					var t: Variant = c.get("target")
					var near := t != null and is_instance_valid(t) and Vector2((t as Monster).cell - town.spawn_cell).length() < 140.0
					mult *= 1.6 if near else 0.8
				elif act in [Brain.Act.ENTER, Brain.Act.DESCEND]:
					mult *= 0.5
			"dungeons":
				if act in [Brain.Act.ENTER, Brain.Act.DESCEND, Brain.Act.CHEST, Brain.Act.CHALLENGE]:
					mult *= 2.5
				elif act == Brain.Act.FIGHT:
					mult *= 1.4 if hero.in_dungeon() else 0.8
			"pois":
				if act == Brain.Act.VISIT and _hostile(c):
					mult *= 2.5
				elif act == Brain.Act.FIGHT:
					var t2: Variant = c.get("target")
					if t2 != null and is_instance_valid(t2) and HOSTILE_POIS.has(String(hero.world().generator.pois.poi_at((t2 as Monster).home).get("type", ""))):
						mult *= 1.6
		if act == Brain.Act.EXPLORE and not o.scouts("roam") and o.scouting.values().has(true) and String(c.get("scout", "")) == "":
			mult *= 0.4  # free roaming isn't what was asked for: the scouting targets come first
		if act == Brain.Act.SOCIAL and bool(c.get("tavern", false)) and not o.wants("drinking"):
			mult = 0.0
		if mult != 1.0:
			c["score"] = float(c["score"]) * mult if float(c["score"]) > 0.0 else float(c["score"])


static func _hostile(c: Dictionary) -> bool:
	return HOSTILE_POIS.has(String(c.get("poi_type", "")))


## Scouting targets: an unknown town along the roads, or a dungeon or other place nobody has
## shown the hero yet. How close the guess lands depends on Scouting skill.
static func add_scouting(hero: Hero, out: Array[Dictionary], brain: Brain, explore_w: float) -> void:
	var o: Orders = hero.orders
	if explore_w <= 0.0 or hero.in_dungeon():
		return
	var gen := hero.world().generator
	var skill := hero.skills.value("exploration")
	var reach := 260.0 + skill * 3.0  # a better scout hears of places further off
	var area := Rect2i(hero.cell - Vector2i(int(reach), int(reach)), Vector2i(int(reach) * 2, int(reach) * 2))
	for kind: String in ["towns", "dungeons", "pois"]:
		if not o.scouts(kind):
			continue
		var best := {}
		var best_d := INF
		for p: Dictionary in gen.pois.pois_in_rect(area):
			if hero.memory.places.has(p["id"]):
				continue
			var t := String(p["type"])
			var fits := (kind == "towns" and t == "village") or (kind == "dungeons" and not (p.get("dungeon", {}) as Dictionary).is_empty()) \
				or (kind == "pois" and t != "village" and (p.get("dungeon", {}) as Dictionary).is_empty())
			if not fits:
				continue
			var d := Vector2(p["center"] - hero.cell).length()
			if d < best_d:
				best_d = d
				best = p
		if best.is_empty():
			continue
		# The scout's guess: off by up to 40 tiles for a novice, spot on for a master.
		var miss := 40.0 * (1.0 - skill / 100.0)
		var rng := hero.rng()
		var guess: Vector2i = best["center"] + Vector2i(roundi(rng.randf_range(-miss, miss)), roundi(rng.randf_range(-miss, miss)))
		var to := Vector2(guess - hero.cell)
		var dest := guess if to.length() <= 45.0 else hero.cell + Vector2i((to.normalized() * 45.0).round())
		if kind == "towns":
			dest = _along_road(gen, hero.cell, dest)
		dest = _walkable_near(gen, dest, 10)
		if dest == NO_SPOT:
			continue
		var label: String = {"towns": "Scouting for towns", "dungeons": "Scouting for dungeons", "pois": "Scouting for places"}[kind]
		var why: Array[String] = ["scouting orders", "Scouting %d%%" % roundi(skill)]
		var plan := brain._plan(Brain.Act.EXPLORE, dest, dest, explore_w * 0.9 - brain._travel(Vector2(dest - hero.cell).length()), label, why, 0.0, "")
		plan["scout"] = kind
		out.append(plan)


## Towards `goal` by the roads, if a road runs that way near here.
static func _along_road(gen: WorldGenerator, from: Vector2i, goal: Vector2i) -> Vector2i:
	var best := goal
	var best_score := INF
	var dir := Vector2(goal - from).normalized()
	for c: Vector2i in gen.roads.cells_in(Rect2i(from - Vector2i(40, 40), Vector2i(80, 80))):
		var v := Vector2(c - from)
		if v.length() < 12.0 or v.normalized().dot(dir) < 0.5:
			continue
		var s := Vector2(goal - c).length()
		if s < best_score:
			best_score = s
			best = c
	return best


const NO_SPOT := Vector2i(-99999, -99999)


## The nearest walkable cell to `c` within `r` tiles (rings outward), or NO_SPOT.
static func _walkable_near(gen: WorldGenerator, c: Vector2i, r: int) -> Vector2i:
	if gen.is_walkable(c):
		return c
	for ring in range(1, r + 1):
		for dy in range(-ring, ring + 1):
			for dx in range(-ring, ring + 1):
				if maxi(absi(dx), absi(dy)) == ring and gen.is_walkable(c + Vector2i(dx, dy)):
					return c + Vector2i(dx, dy)
	return NO_SPOT
