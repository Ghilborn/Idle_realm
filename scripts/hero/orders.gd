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

## How far an order lifts what it asks for above everything else. Survival (fleeing, bandaging,
## ghost and corpse runs) is decided before any of this, as must-dos, so it always comes first.
const ORDER_BONUS := 1.2
## Everything the order doesn't ask for is pushed well down (but still there as a fallback
## when the order has nothing to offer right now).
const OFF_ORDER := 0.12
## A town run to sell and bank holds its own once the bag is getting full.
const TOWN_RUN_FILL := 0.7
## Under Free control, leisure gets a lift: drinking and company, fishing, strolling in town, home.
const LEISURE := [Brain.Act.SOCIAL, Brain.Act.FISH, Brain.Act.SEARCH_WATER, Brain.Act.TOWN, Brain.Act.HOME]
const LEISURE_LIFT := 1.5

## Makes the orders outrank everything but survival and the odd town run: candidates the order
## asks for get ORDER_BONUS (a partial match gets half), town runs stay in play when the bag
## fills, self-defence stays in play, and the rest is pushed down.
static func shape(hero: Hero, out: Array[Dictionary]) -> void:
	var o: Orders = hero.orders
	for c in out:
		var act := int(c["act"])
		if act == Brain.Act.SOCIAL and bool(c.get("tavern", false)) and not o.wants("drinking"):
			c["score"] = -1.0
	if o.is_free():
		# Free control: the hero lives their life, and leisure (the tavern, company, fishing, town,
		# home) comes a little more to the fore.
		for c in out:
			if int(c["act"]) in LEISURE and float(c["score"]) > 0.0:
				c["score"] = float(c["score"]) * LEISURE_LIFT + 0.05
		return
	for c in out:
		var fit := fit_of(hero, c)
		var s := float(c["score"])
		if fit > 0.0:
			c["score"] = maxf(s, 0.05) + ORDER_BONUS * fit
			c["ordered"] = true
		elif _keeps_place(hero, c):
			pass
		else:
			c["score"] = s * OFF_ORDER if s > 0.0 else s


## How well a candidate plan fits the orders: 1 (just what was asked), 0.5 (on the way to it),
## 0 (something else).
static func fit_of(hero: Hero, c: Dictionary) -> float:
	var o: Orders = hero.orders
	var act := int(c["act"])
	var target: Variant = c.get("target")
	var foe: Monster = target as Monster if target != null and is_instance_valid(target) and target is Monster else null
	match o.combat:
		"kill":
			if act == Brain.Act.FIGHT:
				var near_town := foe != null and Vector2(foe.cell - hero.world().generator.town.spawn_cell).length() < 160.0
				return 1.0 if near_town else 0.6
			if act == Brain.Act.EXPLORE and not hero.in_dungeon():
				return 0.4  # out on patrol, looking for something to fight
			return 0.0
		"dungeons":
			if act in [Brain.Act.ENTER, Brain.Act.DESCEND, Brain.Act.CHALLENGE, Brain.Act.BOSS_WAIT, Brain.Act.CHEST]:
				return 1.0
			if hero.in_dungeon() and act in [Brain.Act.FIGHT, Brain.Act.EXPLORE]:
				return 0.8  # clearing the way down
			if act == Brain.Act.FIGHT and foe != null and not hero.in_dungeon():
				# Fighting through to the entrance: whatever guards it, or stands in the way.
				if _near_known_entrance(hero, foe.cell, 14.0):
					return 1.0
				if Monster._chebyshev(foe.cell, hero.cell) <= 7:
					return 0.9
			return 0.0
		"pois":
			if act == Brain.Act.VISIT and _hostile(c):
				return 1.0
			if act == Brain.Act.FIGHT and foe != null and HOSTILE_POIS.has(String(hero.world().generator.pois.poi_at(foe.home).get("type", ""))):
				return 1.0
			return 0.0
	if o.scouting.values().has(true):
		if act != Brain.Act.EXPLORE:
			return 0.0
		var kind := String(c.get("scout", ""))
		if o.scouts("roam"):
			return 1.0
		return 1.0 if kind != "" and o.scouts(kind) else 0.3
	match o.career:
		"blacksmithing", "tailoring", "woodworking":
			if act == Brain.Act.CRAFT:
				return 1.0
			if act == Brain.Act.TRADE and _crafting_stop(c, o.career):
				return 1.0
			var gathers := {"blacksmithing": [Brain.Act.MINE, Brain.Act.SEARCH_ORE], "woodworking": [Brain.Act.CHOP, Brain.Act.SEARCH_TREES]}
			if act in (gathers.get(o.career, []) as Array):
				return 0.8  # materials for the trade
			return 0.0
		"fishing":
			return 1.0 if act in [Brain.Act.FISH, Brain.Act.SEARCH_WATER] else 0.0
	return 0.0


const CAREER_STATION := {"blacksmithing": "blacksmith", "tailoring": "tailor", "woodworking": "carpenter"}


static func _crafting_stop(c: Dictionary, career: String) -> bool:
	return (c.get("stops", []) as Array).has(CAREER_STATION.get(career, ""))


## Plans that keep their score under orders: town runs once the bag is filling (selling and
## banking), finishing what's in hand, and fighting back against something already on the hero.
static func _keeps_place(hero: Hero, c: Dictionary) -> bool:
	var act := int(c["act"])
	if act in [Brain.Act.TRADE, Brain.Act.BANK]:
		if hero.bag.fill_fraction() >= TOWN_RUN_FILL:
			c["score"] = float(c["score"]) + ORDER_BONUS * 1.5  # time to sell and bank, then back to it
			return true
		return false
	if act in [Brain.Act.FLEE, Brain.Act.HEAL, Brain.Act.GHOST, Brain.Act.RECOVER, Brain.Act.QUEST_WORK, Brain.Act.LEAVE]:
		return true
	if act == Brain.Act.REST and hero.health_fraction() < 0.6:
		return true
	if act == Brain.Act.FIGHT:
		var t: Variant = c.get("target")
		if t != null and is_instance_valid(t) and t is Monster and Monster._chebyshev((t as Monster).cell, hero.cell) <= 4 and (t as Monster).mode in [Monster.Mode.CHASE, Monster.Mode.FIGHT]:
			return true  # it's already on the hero: fight back
	return false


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


## True if `c` is within `r` tiles of the entrance of a dungeon the hero knows.
static func _near_known_entrance(hero: Hero, c: Vector2i, r: float) -> bool:
	for entry: Dictionary in hero.memory.places.values():
		var d: Dictionary = (entry["poi"] as Dictionary).get("dungeon", {})
		if not d.is_empty() and Vector2(d["entrance"] - c).length() <= r:
			return true
	return false
