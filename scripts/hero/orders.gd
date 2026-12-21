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
const SCOUTING := ["roam", "towns", "dungeons", "mines", "pois"]
const CAREERS := ["", "blacksmithing", "tailoring", "woodworking", "mining", "fishing", "farming", "trader"]
const BUDGET := ["home", "decor", "horse", "mule", "drinking"]
const WEAPONS := ["", "swords", "maces", "bows", "magic"]
const ARMOURS := ["", "plain", "light", "medium", "heavy"]
const WEAPON_SKILL := {"swords": "swordsmanship", "maces": "mace_fighting", "bows": "archery", "magic": "magery"}
const ARMOUR_BASE := {"plain": "outfit_mage_chest", "light": "outfit_leather_chest", "medium": "outfit_chainmail_chest", "heavy": "outfit_plate_chest"}
## What a career asks of the activity engine (Life interests).
const CAREER_INTERESTS := {
	"blacksmithing": ["craft", "smithing", "gather", "mining"],
	"tailoring": ["craft", "tailoring"],
	"woodworking": ["craft", "woodworking", "gather", "lumberjacking"],
	"mining": ["gather", "mining"],
	"fishing": ["gather", "fishing"],
	"farming": ["gather"],
	"trader": [],
}
## Places that are cleared by fighting (with monsters about them).
const HOSTILE_POIS := ["camp", "fort", "cemetery"]

var combat := ""
var scouting := {"roam": true}
var career := ""
var budget := {"home": true, "decor": true, "horse": true, "drinking": true}
var weapon := ""
var armour := ""
var gather_own := false
var career_task := ""  # crafting careers: "craft" (make things; gather when the bank runs dry) | "gather" (bank the materials) | "" (some of each)
var focus := ""  # combat | scouting | career, picked before (or without) a sub-order; "" Free control


func to_dict() -> Dictionary:
	return {"combat": combat, "scouting": scouting.duplicate(), "career": career, "budget": budget.duplicate(),
		"weapon": weapon, "armour": armour, "gather_own": gather_own, "focus": focus, "career_task": career_task}


func from_dict(d: Dictionary) -> void:
	combat = String(d.get("combat", combat))
	scouting = (d.get("scouting", scouting) as Dictionary).duplicate()
	career = String(d.get("career", career))
	budget = (d.get("budget", budget) as Dictionary).duplicate()
	weapon = String(d.get("weapon", weapon))
	armour = String(d.get("armour", armour))
	gather_own = bool(d.get("gather_own", gather_own))
	focus = String(d.get("focus", focus))
	career_task = String(d.get("career_task", career_task))
	_one_focus()


## Only one of Combat, Scouting and Career at a time (older saves could have several):
## combat first, then career, then the first scouting pick.
func _one_focus() -> void:
	if career == "" or not CAREER_STATION.has(career):
		career_task = ""
	if combat != "" or career != "":
		if combat != "":
			career = ""
		scouting = {}
		focus = "combat" if combat != "" else "career"
		return
	for k in SCOUTING:
		if bool(scouting.get(k, false)):
			scouting = {k: true}
			focus = "scouting"
			return
	scouting = {}
	if not (focus in ["combat", "scouting", "career"]):
		focus = ""  # (a focus with no sub-order yet: the hero carries on as they please)


## Nothing picked (a new character): the hero chooses for itself, and spends on nothing in particular.
func clear() -> void:
	career_task = ""
	focus = ""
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
	if career_task == "gather":
		out["craft"] = false
		for k in ["smithing", "woodworking", "tailoring"]:
			out[k] = false
	if career_task != "" and career in ["blacksmithing", "woodworking"]:
		out["gather"] = true
		out["mining" if career == "blacksmithing" else "lumberjacking"] = true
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
	return {"combat_dungeons": dungeon, "combat_pois": poi, "farming": Land.has_land(hero)}


# --- Shaping the hero's choices ------------------------------------------------------------------

## How far an order lifts what it asks for above everything else. Survival (fleeing, bandaging,
## ghost runs) is decided before any of this, as must-dos, so it always comes first.
const ORDER_BONUS := 1.2
## Everything the order doesn't ask for is pushed well down (but still there as a fallback
## when the order has nothing to offer right now).
const OFF_ORDER := 0.12
## A town run to sell and bank holds its own once the bag is getting full.
const TOWN_RUN_FILL := 0.8  # selling and banking once the bag is 80% full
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
		if act == Brain.Act.SOCIAL and bool(c.get("tavern", false)) and not bool(c.get("cook", false)) and not o.wants("drinking"):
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
		if fit > 0.0 and not _tool_in_hand(hero, c):
			fit = 0.0  # (no pickaxe for the mine, no hatchet for the trees: the town run for one comes first)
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
				return 1.0 if bool(c.get("hunt", false)) else 0.4  # out on patrol, looking for something to fight
			return 0.0
		"dungeons":
			if act in [Brain.Act.ENTER, Brain.Act.DESCEND, Brain.Act.CHALLENGE, Brain.Act.BOSS_WAIT, Brain.Act.CHEST]:
				return 1.0
			if hero.in_dungeon() and act == Brain.Act.EXPLORE:
				return 1.0 if bool(c.get("delve", false)) else 0.8  # searching for the way down
			if hero.in_dungeon() and act == Brain.Act.FIGHT:
				return 0.8  # clearing the way down
			if act == Brain.Act.LEAVE and bool(c.get("done", false)):
				return 1.0  # cleared to the bottom: on to the next one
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
			var task_fit := _career_task_fit(hero, c)
			if task_fit >= 0.0:
				return task_fit
			if act == Brain.Act.CRAFT:
				return 1.0
			if act == Brain.Act.TRADE and _crafting_stop(c, o.career):
				return 1.0
			var gathers := {"blacksmithing": [Brain.Act.MINE, Brain.Act.SEARCH_ORE], "woodworking": [Brain.Act.CHOP, Brain.Act.SEARCH_TREES]}
			if act in (gathers.get(o.career, []) as Array):
				return 0.8  # materials for the trade
			return 0.0
		"mining":
			if act == Brain.Act.CRAFT and bool(c.get("smelter", false)):
				return 1.0  # ingots weigh half: more to carry home
			# Mines and caves first (an instance full of ore), the hills' rock faces after.
			if act == Brain.Act.ENTER and bool(c.get("mine", false)):
				return 1.2
			if act in [Brain.Act.MINE, Brain.Act.SEARCH_ORE]:
				return 1.0 if hero.in_dungeon() else 0.8
			if hero.in_dungeon() and act == Brain.Act.EXPLORE:
				return 0.9 if bool(c.get("delve", false)) else 0.6  # deeper into the workings for fresh seams
			return 0.0
		"fishing":
			return 1.0 if act in [Brain.Act.FISH, Brain.Act.SEARCH_WATER] else 0.0
		"farming":
			if act == Brain.Act.FARM:
				return 1.0
			if act == Brain.Act.TRADE and (c.get("stops", []) as Array).has("general_store") and Farming.wants_store(hero):
				return 0.9  # seeds (and a sickle) for the fields
			if act == Brain.Act.FORAGE:
				return 0.3  # (something to do between harvests)
			return 0.0
	return 0.0


const CAREER_STATION := {"blacksmithing": "blacksmith", "tailoring": "tailor", "woodworking": "carpenter"}


static func _crafting_stop(c: Dictionary, career: String) -> bool:
	return (c.get("stops", []) as Array).has(CAREER_STATION.get(career, ""))


## Plans that keep their score under orders: town runs once the bag is filling (selling and
## banking), finishing what's in hand, and fighting back against something already on the hero.
static func _keeps_place(hero: Hero, c: Dictionary) -> bool:
	var act := int(c["act"])
	if act in [Brain.Act.TRADE, Brain.Act.BANK]:
		# Selling and banking a full load, or buying a missing tool (a pickaxe for a miner, a
		# hatchet...): the order can't be carried out well without it.
		if hero.load_fraction() >= TOWN_RUN_FILL or _needs_order_tool(hero):
			c["score"] = float(c["score"]) + ORDER_BONUS * 1.5  # time to sell and bank, then back to it
			return true
		return false
	if act in [Brain.Act.FLEE, Brain.Act.HEAL, Brain.Act.GHOST, Brain.Act.QUEST_WORK]:
		return true
	if act == Brain.Act.CRAFT and bool(c.get("smelter", false)):
		return true  # smelting the ore down before the walk home
	if act == Brain.Act.LEAVE:
		# Out of a dungeon: for other orders, whenever it's time; under the dungeon order only for a
		# filling bag or a bad hurt (no "time to go" just after coming down a level).
		var delving := hero.orders.combat == "dungeons" or (hero.orders.career == "mining" and is_mine(String(hero.world().generator.dungeons.dungeon_of(Dungeons.locate(hero.cell)["region"]).get("type", ""))))
		return not delving or hero.load_fraction() >= TOWN_RUN_FILL or hero.health_fraction() < 0.5
	if act == Brain.Act.REST and hero.health_fraction() < 0.6:
		return true
	if act == Brain.Act.FIGHT:
		var t: Variant = c.get("target")
		if t != null and is_instance_valid(t) and t is Monster and Monster._chebyshev((t as Monster).cell, hero.cell) <= 4 and (t as Monster).mode in [Monster.Mode.CHASE, Monster.Mode.FIGHT]:
			return true  # it's already on the hero: fight back
	return false


static func _hostile(c: Dictionary) -> bool:
	return HOSTILE_POIS.has(String(c.get("poi_type", "")))


## Whether a place counts for a scouting kind. "towns" are villages and extra cities alike;
## "pois" are the other places that are neither towns nor dungeons.
static func scout_fits(kind: String, p: Dictionary) -> bool:
	var dun: Dictionary = p.get("dungeon", {})
	var town := Pois.is_settlement(p)
	match kind:
		"towns": return town
		"dungeons": return not dun.is_empty()
		"mines": return not dun.is_empty() and is_mine(String(dun["type"]))
		"pois": return not town and dun.is_empty()
	return false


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
	for kind: String in ["towns", "dungeons", "mines", "pois"]:
		if not o.scouts(kind):
			continue
		var best := {}
		var best_d := INF
		for p: Dictionary in gen.pois.pois_in_rect(area):
			if hero.memory.places.has(p["id"]) or hero.clock < float(hero.scout_given_up.get(p["id"], -1.0)):
				continue
			if not scout_fits(kind, p):
				continue
			var d := Vector2(p["center"] - hero.cell).length()
			if d < best_d:
				best_d = d
				best = p
		if best.is_empty() and kind == "towns" and gen.sites != null:
			var city_area := Rect2i(hero.cell - Vector2i(4000, 4000), Vector2i(8000, 8000))
			for cp: Dictionary in gen.sites.city_plans_in(city_area):
				if hero.memory.places.has(cp["id"]) or hero.clock < float(hero.scout_given_up.get(cp["id"], -1.0)):
					continue
				var d := Vector2((cp["center"] as Vector2i) - hero.cell).length()
				if d < best_d:
					best_d = d
					best = {"id": cp["id"], "type": "city", "label": "City", "name": cp["name"], "center": cp["center"], "radius": int(cp.get("radius", 96)), "rect": cp["rect"]}
		var st := _scout_target(hero, kind, best, skill)
		if st.is_empty():
			continue
		# Straight for the guess (one guess per place, kept until it's found): the long-trip routing
		# finds the way round lakes and over fords, so no zigzag along a shore as the aim swings.
		var dest := _walkable_near(gen, st["guess"], 12)
		if dest != NO_SPOT and Monster._chebyshev(dest, hero.cell) <= 2:
			# As close as the ground allows: follow the trail to the place itself, or, already
			# aiming for it, the scout has found it (it's just past the water or the rock).
			if st["guess"] != st["center"]:
				st["guess"] = st["center"]
				st["since"] = hero.clock
				dest = _walkable_near(gen, st["guess"], 12)
			elif st.has("poi"):
				hero.discover_poi(st["poi"])
				hero.scout_targets.erase(kind)
				continue
		if dest == NO_SPOT:
			continue
		var label: String = {"towns": "Scouting for towns", "dungeons": "Scouting for dungeons", "mines": "Scouting for mines", "pois": "Scouting for places"}[kind]
		var why: Array[String] = ["scouting orders", "Scouting %d%%" % roundi(skill)]
		var plan := brain._plan(Brain.Act.EXPLORE, dest, dest, explore_w * 0.9 - brain._travel(Vector2(dest - hero.cell).length()), label, why, 0.0, "")
		plan["scout"] = kind
		plan["scout_id"] = st["id"]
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


## An order always has something to offer: when none of the candidates is what was asked
## for, one is made (a patrol near town to hunt, the safest known dungeon, the nearest camp or
## fort), so the order comes first even when the usual reasons to go aren't there.
static func add_fallbacks(hero: Hero, out: Array[Dictionary], brain: Brain) -> void:
	var o: Orders = hero.orders
	if o.is_free() or hero.in_dungeon():
		return
	for c in out:
		if fit_of(hero, c) >= 1.0:
			return
	var gen := hero.world().generator
	var why: Array[String] = ["your orders"]
	match o.combat:
		"kill":
			# Out on patrol round town, looking for trouble.
			var rng := hero.rng()
			var town := gen.town
			for _i in 6:
				var a := rng.randf() * TAU
				var r := rng.randf_range(60.0, 150.0)
				var spot := _walkable_near(gen, town.spawn_cell + Vector2i(roundi(cos(a) * r), roundi(sin(a) * r)), 8)
				if spot != NO_SPOT and not gen.is_safe(spot):
					var p := brain._plan(Brain.Act.EXPLORE, spot, spot, 0.2, "Hunting for monsters", why, 0.0, "")
					p["hunt"] = true
					out.append(p)
					return
		"dungeons":
			# The safest dungeon the hero knows, however far and however recently left.
			var best := {}
			var best_s := INF
			for entry: Dictionary in hero.memory.places.values():
				var poi: Dictionary = entry["poi"]
				var d: Dictionary = poi.get("dungeon", {})
				if d.is_empty():
					continue
				if Dungeons.beaten_today(gen.dungeons.boss_defeated, poi["id"], hero.clock):
					continue  # (its boss is down for now)
				var first := gen.dungeons.level_if_ready(poi["id"], 1)
				if first.is_empty():
					continue
				var s := brain.dungeon_risk(d["type"], 1) * 400.0 + Vector2(d["entrance"] - hero.cell).length()
				if s < best_s:
					best_s = s
					var arr: Vector2i = first.get("arrive", first["up"])
					best = brain._plan(Brain.Act.ENTER, arr, arr, 0.2, String(d["name"]), why, 0.0, "")
			if not best.is_empty():
				out.append(best)
		"":
			if o.career == "mining" or (o.career == "blacksmithing" and o.career_task != ""):
				var mine := {}
				var mine_d := INF
				for entry: Dictionary in hero.memory.places.values():
					var mp: Dictionary = entry["poi"]
					var md: Dictionary = mp.get("dungeon", {})
					if md.is_empty() or not is_mine(String(md["type"])):
						continue
					var dd := Vector2(md["entrance"] - hero.cell).length()
					if dd >= mine_d:
						continue
					var first := gen.dungeons.level_if_ready(mp["id"], 1)
					if not first.is_empty():
						mine_d = dd
						var arr_m: Vector2i = first.get("arrive", first["up"])
						mine = brain._plan(Brain.Act.ENTER, arr_m, arr_m, 0.2, String(md["name"]), why, 0.0, "")
						mine["mine"] = true
				if not mine.is_empty():
					out.append(mine)
		"pois":
			var near := {}
			var near_d := INF
			for entry: Dictionary in hero.memory.places.values():
				var poi: Dictionary = entry["poi"]
				if not HOSTILE_POIS.has(String(poi.get("type", ""))):
					continue
				var dd := Vector2(poi["center"] - hero.cell).length()
				if dd < near_d:
					near_d = dd
					near = poi
			if not near.is_empty():
				var spot := hero.nearest_walkable(near["center"], 6)
				var p := brain._plan(Brain.Act.VISIT, spot, near["center"], 0.2, "Clearing %s" % near["name"], why, 20.0, "stance")
				p["poi"] = near
				p["poi_type"] = String(near["type"])
				p["revisit"] = true
				out.append(p)


## Mines and caves: dungeons whose ground is full of ore.
static func is_mine(dungeon_type: String) -> bool:
	return bool(((Dungeons.data()["types"] as Dictionary).get(dungeon_type, {}) as Dictionary).get("mineable", false))


## The crafting careers' task (Orders.career_task): how well a plan fits it, or -1 for no task
## set. "gather": dig or chop (mines first, smelting at the mine), never craft. "craft": the
## workshop while there's material (bag and bank), and off to gather more when it runs out.
static func _career_task_fit(hero: Hero, c: Dictionary) -> float:
	var o: Orders = hero.orders
	if o.career_task == "":
		return -1.0
	var act := int(c["act"])
	var smith := o.career == "blacksmithing"
	var gathering := false
	if smith:
		gathering = act in [Brain.Act.MINE, Brain.Act.SEARCH_ORE] or (act == Brain.Act.ENTER and bool(c.get("mine", false))) \
			or (act == Brain.Act.CRAFT and bool(c.get("smelter", false))) or (hero.in_dungeon() and act == Brain.Act.EXPLORE and bool(c.get("delve", false)))
	elif o.career == "woodworking":
		gathering = act in [Brain.Act.CHOP, Brain.Act.SEARCH_TREES]
	var crafting := (act == Brain.Act.CRAFT and not bool(c.get("smelter", false))) or (act == Brain.Act.TRADE and _crafting_stop(c, o.career))
	if o.career_task == "gather":
		return 1.0 if gathering else 0.0
	var stocked := Crafting.can_work(hero, String(CAREER_STATION.get(o.career, "")))
	if crafting:
		return 1.0 if stocked else 0.3
	if gathering:
		return 0.2 if stocked else 1.0
	return 0.0


## The order needs a tool the hero hasn't got (a pickaxe to mine, a hatchet to chop, a rod to
## fish), and there's the gold for it: a town run is part of the job.
static func _needs_order_tool(hero: Hero) -> bool:
	var o: Orders = hero.orders
	var kind := ""
	match o.career:
		"mining": kind = "mining"
		"fishing": kind = "fishing"
		"blacksmithing": kind = "mining" if o.career_task != "" or o.gather_own else ""
		"woodworking": kind = "lumberjacking" if o.career_task != "" or o.gather_own else ""
	if kind == "" or hero.has_tool(kind):
		return false
	return Economy.can_buy_tool(hero)


## Has the hero the tool a gathering plan needs (entering a mine counts as mining)?
static func _tool_in_hand(hero: Hero, c: Dictionary) -> bool:
	var act := int(c["act"])
	var kind := Brain.gather_kind(act)
	if kind == "":
		match act:
			Brain.Act.SEARCH_ORE: kind = "mining"
			Brain.Act.SEARCH_TREES: kind = "lumberjacking"
			Brain.Act.SEARCH_WATER: kind = "fishing"
			Brain.Act.ENTER:
				kind = "mining" if bool(c.get("mine", false)) and hero.orders.combat == "" else ""
	return kind == "" or hero.has_tool(kind)


## The place being scouted for (kind): kept until it's found, so the aim doesn't swing about each
## time the hero thinks again. {id, center, guess, since, best_d}, or {} if it was given up on.
## The guess is off by up to 40 tiles for a novice (spot on for a master); reaching it, the
## scout picks up the trail to the real place. No closer for SCOUT_PATIENCE seconds: given up
## for SCOUT_GIVE_UP seconds (out of reach for now: across water, past mountains).
const SCOUT_PATIENCE := 300.0
const SCOUT_GIVE_UP := 1800.0


static func _scout_target(hero: Hero, kind: String, nearest: Dictionary, skill: float) -> Dictionary:
	var st: Dictionary = hero.scout_targets.get(kind, {})
	if st.is_empty() or hero.memory.places.has(st["id"]) or hero.clock < float(hero.scout_given_up.get(st["id"], -1.0)):
		if nearest.is_empty():
			hero.scout_targets.erase(kind)
			return {}
		var rng := RandomNumberGenerator.new()
		rng.seed = hash([nearest["id"], hero.hero_name])
		var miss := 40.0 * (1.0 - skill / 100.0)
		var guess: Vector2i = nearest["center"] + Vector2i(roundi(rng.randf_range(-miss, miss)), roundi(rng.randf_range(-miss, miss)))
		st = {"id": nearest["id"], "poi": nearest, "center": nearest["center"], "guess": guess, "since": hero.clock, "best_d": Vector2(guess - hero.cell).length()}
		hero.scout_targets[kind] = st
	if Vector2((st["center"] as Vector2i) - hero.cell).length() <= float(hero.reveal_radius()) + 4.0 and st.has("poi"):
		hero.discover_poi(st["poi"])  # found it
		hero.scout_targets.erase(kind)
		return {}
	var d := Vector2((st["guess"] as Vector2i) - hero.cell).length()
	if d < float(st["best_d"]) - 15.0:
		st["best_d"] = d
		st["since"] = hero.clock
	elif hero.clock - float(st["since"]) > SCOUT_PATIENCE:
		hero.scout_given_up[st["id"]] = hero.clock + SCOUT_GIVE_UP
		hero.scout_targets.erase(kind)
		return {}
	if d <= 8.0 and st["guess"] != st["center"]:
		st["guess"] = st["center"]  # nothing here: but the trail leads on
		st["since"] = hero.clock
		st["best_d"] = Vector2((st["center"] as Vector2i) - hero.cell).length()
	return st
