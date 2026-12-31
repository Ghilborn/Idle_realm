class_name Pois
extends RefCounted
## Points of interest (data/pois.json): cemeteries, forts, camps, huts, shrines and
## villages, scattered across the world from the seed. The world is split into square
## regions; each may hold one location, whose type depends on the biome there. Every
## location rolls its own size and lays itself out procedurally:
##   cemetery - fenced yard (gate at the front), rows of graves, a stone crypt
##   fort     - square stone walls with a gate, dirt courtyard, a barracks
##   camp     - dirt clearing, central campfire, a ring of tents, palisade if large
##   shrine   - an altar ringed by standing stones
##   village  - a SettlementLayout village (a green, a tavern, farmsteads, fields) - a safe zone
##   city     - an extra city (roadmap 14.10, planned by WorldSites; not tied to a region)
## Villages are common (roadmap 14.10): a region that rolls nothing may still get one (an "extra"
## village, data/world_sites.json "villages"), and every village has a kind its land suits
## (fishing, mining, farming, crossroads: "village_kind") that adds its own buildings.
##
## A location is a Dictionary: {id, type, label, name, center, radius, rect, cells
## (cell -> Tile), props ([{cell, kind}]), buildings ([...] as Town uses), monsters
## ({kind: weight}), monster_count, boss, npc_specs, town (SettlementTown or null), safe}.

const DATA_PATH := "res://data/pois.json"
const MARGIN := 3  # cleared ring around every location

var _gen_ref: WeakRef  # weak, so the generator and this don't keep each other alive
var region := 96
var _chance := 0.55
var _town_margin := 40
var _cache: Dictionary = {}  # region -> poi Dictionary (empty if none)
var _city_pois: Dictionary = {}  # city id -> city poi (its SettlementTown laid out on first use)
const NO_MAW := Vector2i(9999999, 0)
var _maws: Dictionary = {}  # region -> maw_of()
var _rolls: Dictionary = {}  # region -> _roll result (for spacing checks)

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


func _g() -> WorldGenerator:
	return _gen_ref.get_ref()


func _init(generator: WorldGenerator) -> void:
	_gen_ref = weakref(generator)
	var d := data()
	region = int(d.get("region", 96))
	_chance = float(d.get("chance", 0.55))
	_town_margin = int(d.get("town_margin", 40))


## The location covering `cell` (inside its rect), or an empty Dictionary.
func poi_at(cell: Vector2i) -> Dictionary:
	var g := _g()
	if g.sites != null:
		var cp := g.sites.city_plan_at(cell)
		if not cp.is_empty():
			return city_poi(cp)
		var tp := g.sites.town_plan_at(cell)
		if not tp.is_empty():
			return town_poi(tp)
	return place_at(cell)


## The location of a region that covers `cell`, or {}: no town or city. A new village reaches over the edge of its own region.
func place_at(cell: Vector2i) -> Dictionary:
	var r := region_of(cell)
	for v: Array in spills(r):
		if (v[1] as Rect2i).has_point(cell):
			var q := poi_in_region(v[0])
			if not q.is_empty() and (q["rect"] as Rect2i).has_point(cell):
				return q
	var p := poi_in_region(r)
	return p if not p.is_empty() and (p["rect"] as Rect2i).has_point(cell) else {}


var _spills: Dictionary = {}  # region -> spills()


## The villages of the regions round `r` whose land reaches into it: [region, land]. From the dice alone, nothing is laid out.
func spills(r: Vector2i) -> Array:
	if BuildingShape.layout_version < SettlementLayout.NEW_LOTS or r.x * region >= Dungeons.BASE_X or _g().sites == null:
		return []
	if not _spills.has(r):
		var out := []
		var here := Rect2i(r * region, Vector2i(region, region))
		var size := SettlementLayout.site_size_for("village", GameData.load_json(Settlement.LAYOUT_DATA_PATH))
		for y in range(-1, 2):
			for x in range(-1, 2):
				var q := r + Vector2i(x, y)
				if q == r or not bool(_extra_roll(q)["ok"]) or _near_city(q):
					continue
				var v := _extra_village_site(q)
				if not v.is_empty() and Rect2i((v["center"] as Vector2i) - size / 2, size).intersects(here):
					out.append([q, Rect2i((v["center"] as Vector2i) - size / 2, size)])
		_spills[r] = out
	return _spills[r]


func region_of(cell: Vector2i) -> Vector2i:
	return Vector2i(floori(float(cell.x) / region), floori(float(cell.y) / region))


## The location in a region (generated on first use), or an empty Dictionary.
func is_generated(r: Vector2i) -> bool:
	return _cache.has(r) or r.x * region >= Dungeons.BASE_X


func poi_in_region(r: Vector2i) -> Dictionary:
	if _cache.has(r):
		return _cache[r]
	if r.x * region >= Dungeons.BASE_X:
		return {}  # dungeon space has no surface locations
	_cache[r] = {}  # guard against re-entry while generating
	var p := _generate(r)
	_cache[r] = p
	return p


## A village of region `r` is laid out on a worker thread ahead of need (about a third of a second on a
## PC): false while that is under way, true when poi_in_region(r) won't be slow (any more).
var _village_task := -1
var _village_job: Dictionary = {}


func village_ready(r: Vector2i) -> bool:
	if _village_task != -1:
		if not ThreadJobs.is_done(_village_task):
			return _cache.has(r)
		finish_village_job()
	if _cache.has(r) or _village_done.has(r) or r.x * region >= Dungeons.BASE_X:
		return true
	if not _plan_ahead(r) or not _land_ahead(r):
		return false  # (city planning round it, the land under its spots: a step a call)
	var p := _generate(r, true)
	_village_done[r] = true
	if p.is_empty() or p["type"] != "village":
		return true
	WorldSites.warm_statics()
	GameData.load_json(Settlement.LAYOUT_DATA_PATH)
	if _g().sites != null:
		_g().sites.city_plans_in(Rect2i((p["center"] as Vector2i) - Vector2i(150, 150), Vector2i(300, 300)), 1)  # (what the land's sampling asks: planned on this thread)
	var job := {"gen": _g(), "p": p, "town": null}
	_village_job = job
	_village_task = ThreadJobs.start(func() -> void:
		var town := SettlementTown.make_village(job["gen"], p["center"], p["id"], String(p["name"]), String(p["village_kind"]))
		job["cells"] = Pois.village_cells(town)
		job["town"] = town)
	return false


## The city planning a village's dice read (WorldSites plans: each needs the scored spots of the nine
## city regions round it, tens of milliseconds apiece), made one spot a call. True when it is all done.
func _plan_ahead(r: Vector2i) -> bool:
	var sites := _g().sites
	if sites == null:
		return true
	var mid := r * region + Vector2i(region / 2, region / 2)
	var area := Rect2i(mid - Vector2i(160, 160), Vector2i(320, 320))
	var home_clear := float(sites._city_cfg.get("home_clear", 1000))
	if Vector2(area.get_center()).length() + 230.0 + sites._city_half * 1.42 < home_clear:
		return true
	var reach := int(ceil(float(sites._city_cfg.get("min_spacing", 850)) / sites.city_region))
	var r0 := sites.city_region_of(area.position)
	var r1 := sites.city_region_of(area.end)
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			var cr := Vector2i(rx, ry)
			if sites._plans.has(cr):
				continue
			for dy in range(-reach, reach + 1):
				for dx in range(-reach, reach + 1):
					var q := cr + Vector2i(dx, dy)
					if not sites._candidates.has(q):
						sites._candidate(q)
						return false
			sites.city_plan(cr)
			return false
	return true


var _land_memo: Dictionary = {}  # cell -> WorldSites.village_land(cell) (a millisecond or more each)


func _land_of(c: Vector2i) -> Dictionary:
	if not _land_memo.has(c):
		if _land_memo.size() > 4000:
			_land_memo.clear()
		_land_memo[c] = _g().sites.village_land(c)
	return _land_memo[c]


## Reads the land under the spots region `r`'s extra village may take (_extra_village_site), one a
## call, so that choosing among them is quick. True when all are read (or it can have no extra village).
func _land_ahead(r: Vector2i) -> bool:
	var sites := _g().sites
	if sites == null or not bool(_extra_roll(r)["ok"]):
		return true
	var cfg := sites.village_cfg()
	var mid := r * region + Vector2i(region / 2, region / 2)
	var shift := int(cfg.new_worlds.shift)
	var sstep := int(cfg.new_worlds.shift_step)
	for oy in range(-shift, shift + 1, sstep):
		for ox in range(-shift, shift + 1, sstep):
			var c := mid + Vector2i(ox, oy)
			if not _land_memo.has(c):
				_land_of(c)
				return false
	return true


func finish_village_job() -> void:
	if _village_task == -1:
		return
	ThreadJobs.wait(_village_task)
	_village_task = -1
	var p: Dictionary = _village_job["p"]
	SettlementTown.keep_village(hash([_village_job["gen"].world_seed, p["id"], p["center"], String(p["name"]), String(p["village_kind"])]), _village_job["town"])
	if _village_job.has("cells"):
		_village_cells[p["id"]] = _village_job["cells"]
	_village_job = {}


var _village_cells: Dictionary = {}  # region -> the clearing's tiles, read on the worker (see _layout_village)
var _village_done: Dictionary = {}  # regions village_ready has seen to


## All locations in regions overlapping a rectangle of cells.
func pois_in_rect(area: Rect2i) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var r0 := region_of(area.position)
	var r1 := region_of(area.end)
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			var p := poi_in_region(Vector2i(rx, ry))
			if not p.is_empty() and (p["rect"] as Rect2i).intersects(area):
				out.append(p)
			for v: Array in spills(Vector2i(rx, ry)):
				if (v[1] as Rect2i).intersects(area) and not Rect2i(r0, r1 - r0 + Vector2i.ONE).has_point(v[0]):
					var q := poi_in_region(v[0])
					if not q.is_empty() and (q["rect"] as Rect2i).intersects(area) and not out.has(q):
						out.append(q)
	if _g().sites != null and not Dungeons.is_dungeon(area.position):
		for cp in _g().sites.city_plans_in(area):
			out.append(city_poi(cp))
		for tp in _g().sites.town_plans_in(area):
			out.append(town_poi(tp))
	return out


## Already-generated locations overlapping `area` (never triggers layout of unloaded regions/villages).
func cached_pois_in_rect(area: Rect2i) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var r0 := region_of(area.position)
	var r1 := region_of(area.end)
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			var r := Vector2i(rx, ry)
			for v: Array in spills(r):
				var q: Dictionary = _cache.get(v[0], {})
				if not q.is_empty() and (q["rect"] as Rect2i).intersects(area) and not Rect2i(r0, r1 - r0 + Vector2i.ONE).has_point(v[0]) and not out.has(q):
					out.append(q)
			if not _cache.has(r):
				continue
			var p: Dictionary = _cache[r]
			if not p.is_empty() and (p["rect"] as Rect2i).intersects(area):
				out.append(p)
	return out


## Settlements that may stand in `area`, without laying any out: {center, reach, region} for a
## region whose dice make (or may make) it a village, {center, reach, plan} for an extra city;
## any exit of it is within `reach` of `center`. settlement_of() lays one out.
func settlement_candidates(area: Rect2i) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var r0 := region_of(area.position)
	var r1 := region_of(area.end)
	var vreach := 70.0 if BuildingShape.layout_version < SettlementLayout.NEW_LOTS else 90.0
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			var r := Vector2i(rx, ry)
			if r.x * region >= Dungeons.BASE_X:
				continue
			var ro := rolled(r)
			if ro["type"] == "village":
				out.append({"center": ro["center"], "reach": vreach, "region": r})
			elif bool(ro["nothing"]) and _g().sites != null and bool(_extra_roll(r)["ok"]):
				out.append({"center": r * region + Vector2i(region / 2, region / 2), "reach": vreach, "region": r})
	if _g().sites != null and not Dungeons.is_dungeon(area.position):
		for cp in _g().sites.city_plans_in(area):
			out.append({"center": cp["center"], "reach": float(cp["rect"].size.x) * 0.75, "plan": cp})
		for tp in _g().sites.town_plans_in(area):
			out.append({"center": tp["center"], "reach": float(tp["rect"].size.x) * 0.75, "plan": tp})
	return out


func settlement_of(cand: Dictionary) -> Dictionary:
	if cand.has("plan"):
		var plan: Dictionary = cand["plan"]
		return town_poi(plan) if String(plan.get("type", "")) == "town" else city_poi(plan)
	return poi_in_region(cand["region"])


## True for the locations that are settlements (villages, towns and the extra cities).
static func is_settlement(p: Dictionary) -> bool:
	var t := String(p.get("type", ""))
	return t == "village" or t == "city" or t == "town"


## The location of a planned town (a WorldSites town plan on a trade road), laid out the first time.
## Its type is "town" (its own POI type; the terrain and the roads treat it like a city's
## ground) with "tier": "town".
func town_poi(plan: Dictionary) -> Dictionary:
	var id: Vector2i = plan["id"]
	if _city_pois.has(id):
		return _city_pois[id]
	var town := _g().sites.town_for_plan(plan)
	var p := {
		"id": id, "type": "town", "tier": "town", "label": "Town", "name": String(plan["name"]), "center": plan["center"],
		"radius": town.clearing.size.x / 2, "rect": town.clearing, "cells": {}, "props": [], "chests": [],
		"buildings": town.buildings, "monsters": {}, "monster_count": 0, "boss": "", "npc_specs": [],
		"town": town, "safe": true, "anchored": false, "natural_edge": true, "city_kind": "town",
	}
	_city_pois[id] = p
	return p


## The location of a planned extra city (a WorldSites plan), laid out the first time (seconds).
func city_poi(plan: Dictionary) -> Dictionary:
	var id: Vector2i = plan["id"]
	if _city_pois.has(id):
		return _city_pois[id]
	var town := _g().sites.town_for(plan)  # (laid out on a worker thread ahead of time when it could be)
	var p := {
		"id": id, "type": "city", "label": "City", "name": String(plan["name"]), "center": plan["center"],
		"radius": town.clearing.size.x / 2, "rect": town.clearing, "cells": {}, "props": [], "chests": [],
		"buildings": town.buildings, "monsters": {}, "monster_count": 0, "boss": "", "npc_specs": [],
		"town": town, "safe": true, "anchored": false, "natural_edge": true, "city_kind": String(plan["kind"]),
	}
	_city_pois[id] = p
	return p


## The town of an extra city already laid out whose land holds `cell`, or null (never lays one out).
func built_city_town_at(cell: Vector2i) -> SettlementTown:
	for p: Dictionary in _city_pois.values():
		var t: SettlementTown = p["town"]
		if t.clearing.has_point(cell):
			return t
	return null


## Every extra city laid out so far (tests, tools).
func built_cities() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for p: Dictionary in _city_pois.values():
		out.append(p)
	return out


## With `plan_only`: the location before anything of it is laid out.
func _generate(r: Vector2i, plan_only: bool = false) -> Dictionary:
	var g := _g()
	var is_starter_mine := g.is_finite_continent() and r == region_of(g.continent.starter_mine_cell)
	if g.is_finite_continent() and not is_starter_mine:
		if not g.world_bounds().intersects(Rect2i(r * region, Vector2i(region, region))):
			return {}
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([g.world_seed, "poi", r.x, r.y])
	var tn0 := Time.get_ticks_usec()
	var near_city := false if is_starter_mine else _near_city(r)
	Prof.add("gen.near_city", tn0)
	if near_city:
		return {}  # an extra city's land (roadmap 14.10)
	var tg := Time.get_ticks_usec()
	var roll := _roll(r, rng)
	tg = Prof.add("gen.roll", tg)
	var type := String(roll["type"])
	var center: Vector2i = roll["center"]
	var anchored := bool(roll["anchored"])
	var extra_village := false
	if type == "" and bool(roll["nothing"]):
		var ev := _extra_village_site(r)
		tg = Prof.add("gen.extra_site", tg)
		if ev.is_empty():
			return {}
		# An extra village (14.10), with its own dice from here on.
		rng.seed = hash([_g().world_seed, "village_extra_poi", r.x, r.y])
		type = "village"
		center = ev["center"]
		extra_village = true
	if type == "":
		return {}
	if g.is_finite_continent() and not is_starter_mine:
		if not g.world_bounds().has_point(center) or not g.is_mainland(center):
			return {}
	var types: Dictionary = data().get("types", {})
	var spec: Dictionary = types.get(type, {})  # (a village has none: SettlementLayout knows it all)
	var biome_key: String = WorldGenerator.BIOME_KEYS[_g().biome_at(center)]
	var overrides: Dictionary = spec.get("biome_overrides", {})
	if overrides.has(biome_key):
		var ov: Dictionary = overrides[biome_key]
		spec = spec.duplicate()
		for k: String in ["radius", "monsters", "monsters_per_radius", "dungeon", "surface_chests", "boss"]:
			if ov.has(k):
				spec[k] = ov[k]
	var rr: Array = spec.get("radius", [4, 8])
	var radius := rng.randi_range(int(rr[0]), int(rr[1]))
	var monster_count := roundi(radius * float(spec.get("monsters_per_radius", 0.0)))
	if type == "fort":
		monster_count = clampi(roundi(lerpf(5.0, 10.0, float(radius - 6) / 6.0)), 5, 10)
	var p := {
		"id": r, "type": type, "label": spec.get("label", type.capitalize()), "center": center,
		"radius": radius, "rect": Rect2i(center - Vector2i(radius, radius), Vector2i(radius * 2 + 1, radius * 2 + 1)),
		"cells": {}, "props": [], "chests": [], "buildings": [], "monsters": spec.get("monsters", {}),
		"monster_count": monster_count,
		"boss": String(spec.get("boss", "")) if not spec.has("boss_min_radius") else "",
		"npc_specs": [], "town": null, "safe": false, "anchored": anchored,
	}
	p["name"] = _name(type, rng)
	if type == "village":
		p["extra"] = extra_village
		p["village_kind"] = _g().sites.village_kind(center) if _g().sites != null else ""
		if p["village_kind"] == "":
			p["village_kind"] = "crossroads"  # (a village on poor land: a stop on the way)
		if extra_village:
			var kn := _g().sites.village_name(String(p["village_kind"]), rng)
			if kn != "":
				p["name"] = kn
	if plan_only:
		return p
	match type:
		"cemetery":
			_layout_cemetery(p, rng, spec)
			Fences3D.iron(p["props"])
		"fort": _layout_fort(p, rng)
		"camp": _layout_camp(p, rng, spec)
		"shrine": _layout_shrine(p, rng)
		"village": _layout_village(p, rng, spec)
		"cave", "mine", "tomb": _layout_entrance(p, rng, type, anchored)
		"cavern": _layout_entrance(p, rng, "cave", anchored)  # a desert cave
		"swamp_grotto": _layout_swamp_grotto(p, rng)
		"corrupted_oasis": _layout_corrupted_oasis(p, rng)
		"shipwreck": _layout_shipwreck(p, rng)
	if bool(p.get("failed", false)):
		return {}
	# Dungeons below: a crypt under every cemetery, and the cave, mine, tomb, swamp grotto or corrupted oasis itself.
	var dtype := String(spec.get("dungeon", "crypt" if type == "cemetery" else ""))
	if dtype != "":
		var dspec: Dictionary = (Dungeons.data()["types"] as Dictionary).get(dtype, {})
		var lv_raw: Variant = dspec.get("levels", [1, 2])
		var lv_count: int = int(lv_raw) if not (lv_raw is Array) else rng.randi_range(int((lv_raw as Array)[0]), int((lv_raw as Array)[1]))
		var entrance: Vector2i = p["center"] if type != "cemetery" else (p["buildings"][0] as Dictionary)["door_front"]
		p["dungeon"] = {"type": dtype, "levels": lv_count, "entrance": entrance,
			"name": "%s %s" % [p["name"], String(dspec.get("label", dtype.capitalize()))] if type == "cemetery" else String(p["name"])}
	# A cleared margin around the location (no trees or rocks), and a dirt path from its
	# front (+y) edge out to the margin, so it can always be approached.
	if type != "village":
		var inner: Rect2i = p["rect"]
		p["rect"] = inner.grow(MARGIN)
		if type != "corrupted_oasis" and type != "shipwreck":
			var x := center.x
			for y in range(inner.end.y - 1, inner.end.y + MARGIN):
				var cell := Vector2i(x, y)
				var t := int(p["cells"].get(cell, -1))
				if t == -1 or t == WorldGenerator.Tile.GRASS:
					_put(p, cell, WorldGenerator.Tile.ROAD)
	# Keep clear of the home town and of quarries (Starter Mine only exempt from quarry/margin checks, never from home town rect).
	var rect: Rect2i = p["rect"]
	if is_starter_mine:
		if g.town.clearing.intersects(rect):
			return {}
	elif not _has_room(rect, center):
		return {}
	if type != "village" and spills(r).any(func(v: Array) -> bool: return (v[1] as Rect2i).intersects(rect)):
		return {}  # (a village's land)
	return p


## Is there room for a location with this land, or does the sea, the home town or a quarry take it?
func _has_room(rect: Rect2i, center: Vector2i) -> bool:
	var g := _g()
	if g.is_finite_continent():
		for corner in [rect.position, rect.end - Vector2i.ONE, Vector2i(rect.position.x, rect.end.y - 1), Vector2i(rect.end.x - 1, rect.position.y)]:
			if not g.world_bounds().has_point(corner) or not g.is_mainland(corner):
				return false
	if g.town.clearing.grow(_town_margin).intersects(rect):
		return false
	for c in [rect.position, rect.end, Vector2i(rect.position.x, rect.end.y), Vector2i(rect.end.x, rect.position.y), center]:
		if g.is_quarry(c):
			return false
	return true


## The middle of region `r`'s Corrupted Oasis when one really stands there, NO_MAW where the dice alone say so (rolled()) and a town, the
## sea or a quarry has its land: the ground sinks by this (DesertDunes), and must not where there is no crater. Lays nothing out.
func maw_of(r: Vector2i) -> Vector2i:
	if not _maws.has(r):
		var at := NO_MAW
		if String(rolled(r).get("type", "")) == "corrupted_oasis":
			var g := _g()
			if g.town == null:
				return at  # (the world is still being made: ask again)
			var p := _generate(r, true)
			if String(p.get("type", "")) == "corrupted_oasis" and _has_room(maw_rect(p["center"], p["radius"]).grow(MARGIN), p["center"]):
				at = p["center"]
		_maws[r] = at
	return _maws[r]


## The land of a Corrupted Oasis: round the middle of its bowl, not of its mouth.
static func maw_rect(c: Vector2i, radius: int) -> Rect2i:
	var clear_r := ceili(minf(float(radius), 26.0)) + 2
	var bowl := Vector2i(roundi(float(c.x) - 0.5), roundi(float(c.y) - 6.5))
	return Rect2i(bowl - Vector2i(clear_r, clear_r), Vector2i(clear_r * 2 + 1, clear_r * 2 + 1))


## The region's own dice up to its type (the same draws in the same order as before 14.10):
## {type, center, anchored, nothing}; `nothing` = the region rolled no location at all.
func _roll(r: Vector2i, rng: RandomNumberGenerator) -> Dictionary:
	var g := _g()
	if g.is_finite_continent():
		if r == region_of(g.continent.starter_mine_cell):
			return {"type": "mine", "center": g.continent.starter_mine_cell, "anchored": true, "nothing": false}
		if not g.world_bounds().intersects(Rect2i(r * region, Vector2i(region, region))):
			return {"type": "", "center": r * region + Vector2i(region / 2, region / 2), "anchored": false, "nothing": true}
	if rng.randf() >= _chance:
		# Meadows hide more places of interest: a second chance there (its own dice, so other
		# regions are just as they were).
		var mid := r * region + Vector2i(region / 2, region / 2)
		var mid_biome := _g().biome_at(mid)
		var extra := float(data().get("meadow_extra_chance", 0.6))
		if mid_biome == WorldGenerator.Biome.MEADOW and _g().cell_random(mid, 41) < extra:
			pass
		elif mid_biome == WorldGenerator.Biome.SWAMP and _g().cell_random(mid, 47) < float(data().get("swamp_grotto_chance", 0.30)):
			# Sunken Grottos roll on their own dice in otherwise empty swamp regions so existing
			# swamp forts/camps, roads, and saves stay untouched.
			var inset_s := 20
			var scenter := r * region + Vector2i(rng.randi_range(inset_s, region - inset_s), rng.randi_range(inset_s, region - inset_s))
			if _g().biome_at(scenter) != WorldGenerator.Biome.SWAMP:
				scenter = mid
			if g.is_finite_continent() and (not g.world_bounds().has_point(scenter) or not g.is_mainland(scenter)):
				return {"type": "", "center": scenter, "anchored": false, "nothing": true}
			if _g().mountains.is_ranged() and _rock_near(scenter):
				return {"type": "", "center": scenter, "anchored": false, "nothing": true}  # (as other locations: none is built over a range's rock)
			return {"type": "swamp_grotto", "center": scenter, "anchored": false, "nothing": false}
		elif mid_biome == WorldGenerator.Biome.DESERT:
			var co_roll := _try_corrupted_oasis_roll(r, mid)
			if not co_roll.is_empty():
				return co_roll
			var sw_roll := _try_shipwreck_roll(r)
			if not sw_roll.is_empty():
				return sw_roll
			return {"type": "", "center": mid, "anchored": false, "nothing": true}
		else:
			var sw_roll := _try_shipwreck_roll(r)
			if not sw_roll.is_empty():
				return sw_roll
			return {"type": "", "center": mid, "anchored": false, "nothing": true}
	var inset := 20
	var center := r * region + Vector2i(rng.randi_range(inset, region - inset), rng.randi_range(inset, region - inset))
	var types: Dictionary = data().get("types", {})
	var biome_key: String = WorldGenerator.BIOME_KEYS[_g().biome_at(center)]
	var type := _pick_type(types, biome_key, rng.randf())
	# A mountain in the region: caves and mines open at the foot of its cliffs in ALL 3 biomes
	# (including Desert, which has no normal surface POIs so `_pick_type` returns "").
	var anchored := false
	var foot := _mountain_foot(r, rng, inset)
	if foot.x != 99999 and rng.randf() < float(data().get("mountain_entrance_chance", 0.75)):
		center = foot
		type = "mine" if rng.randf() < 0.5 else "cave"
		anchored = true
	if type == "":
		var mid2 := r * region + Vector2i(region / 2, region / 2)
		if _g().biome_at(mid2) == WorldGenerator.Biome.DESERT:
			var co_roll2 := _try_corrupted_oasis_roll(r, mid2)
			if not co_roll2.is_empty():
				return co_roll2
		var sw_roll2 := _try_shipwreck_roll(r)
		if not sw_roll2.is_empty():
			return sw_roll2
		return {"type": "", "center": center, "anchored": false, "nothing": true}
	if not anchored and _g().mountains.is_ranged() and _rock_near(center):
		var sw_roll3 := _try_shipwreck_roll(r)
		if not sw_roll3.is_empty():
			return sw_roll3
		return {"type": "", "center": center, "anchored": false, "nothing": true}  # (ranges are broad at biome scale 2: no location is built over rock)
	if g.is_finite_continent() and (not g.world_bounds().has_point(center) or not g.is_mainland(center)):
		var sw_roll4 := _try_shipwreck_roll(r)
		if not sw_roll4.is_empty():
			return sw_roll4
		return {"type": "", "center": center, "anchored": false, "nothing": true}
	return {"type": type, "center": center, "anchored": anchored, "nothing": false}


## Coastal Beach POI ("shipwreck") roll in otherwise empty coastal regions (~60% chance,
## min_spacing >= 100 tiles along the coast -> averages once every 100-200 tiles).
func _try_shipwreck_roll(r: Vector2i) -> Dictionary:
	var cand := _shipwreck_candidate(r)
	if cand.is_empty():
		return {}
	var c: Vector2i = cand["center"]
	var prio: float = float(cand["prio"])
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			if dx == 0 and dy == 0:
				continue
			var nc := _shipwreck_candidate(r + Vector2i(dx, dy))
			if not nc.is_empty():
				if Vector2(c - (nc["center"] as Vector2i)).length() < 100.0 and float(nc["prio"]) > prio:
					return {}
	return {"type": "shipwreck", "center": c, "anchored": false, "nothing": false}


## Deterministic candidate sandy beach cell inside region `r` for a "shipwreck" Beach POI.
func _shipwreck_candidate(r: Vector2i) -> Dictionary:
	var g := _g()
	if not g.is_finite_continent():
		return {}
	var r_rect := Rect2i(r * region, Vector2i(region, region))
	if not g.world_bounds().intersects(r_rect):
		return {}
	var drng := RandomNumberGenerator.new()
	drng.seed = hash([g.world_seed, "shipwreck_roll", r.x, r.y])
	var chance := float(data().get("shipwreck_chance", 0.60))
	if drng.randf() >= chance:
		return {}
	var prio := drng.randf()
	var cands: Array[Vector2i] = []
	var inset := 8
	for ly in range(inset, region - inset + 1, 8):
		for lx in range(inset, region - inset + 1, 8):
			var c := r * region + Vector2i(lx, ly)
			if not g.world_bounds().has_point(c) or not g.is_mainland(c):
				continue
			if not g.continent.is_beach(c):
				continue
			var sdf: float = g.continent.coast_sdf(float(c.x), float(c.y))
			if sdf < 3.0 or sdf > 14.0:
				continue
			var check_rect := Rect2i(c - Vector2i(7, 7), Vector2i(15, 15))
			var corners_ok := true
			for corner: Vector2i in [check_rect.position, check_rect.end - Vector2i.ONE, Vector2i(check_rect.position.x, check_rect.end.y - 1), Vector2i(check_rect.end.x - 1, check_rect.position.y)]:
				if not g.world_bounds().has_point(corner) or not g.is_mainland(corner):
					corners_ok = false
					break
			if not corners_ok:
				continue
			if g.town.clearing.grow(_town_margin).intersects(check_rect):
				continue
			if g.is_quarry(c):
				continue
			if g.roads != null and not g.roads._busy and g.roads.is_warm(c) and g.roads.is_road(c):
				continue
			cands.append(c)
	if cands.is_empty():
		return {}
	var picked := cands[drng.randi_range(0, cands.size() - 1)]
	return {"center": picked, "prio": prio}


## Standalone Corrupted Oasis ("The Sunken Maw") roll in empty Desert regions (~28% chance),
## using its own independent RNG stream so existing caves/mines/oases/ruins/saves stay untouched.
func _try_corrupted_oasis_roll(r: Vector2i, mid: Vector2i) -> Dictionary:
	var g := _g()
	var chance := float(data().get("corrupted_oasis_chance", 0.28))
	if g.cell_random(mid, 53) >= chance:
		return {}
	var drng := RandomNumberGenerator.new()
	drng.seed = hash([g.world_seed, "corrupted_oasis_roll", r.x, r.y])
	# Keep the 2x bowl (clear_r=28 + MARGIN=3 centered at c + (-0.5, -6.5)) strictly inside this 96x96 region!
	var x_lo := 33
	var x_hi := maxi(x_lo, region - 33)
	var y_lo := 39
	var y_hi := maxi(y_lo, region - 27)
	var candidates: Array[Vector2i] = []
	for _try in 4:
		candidates.append(r * region + Vector2i(drng.randi_range(x_lo, x_hi), drng.randi_range(y_lo, y_hi)))
	candidates.append(r * region + Vector2i(region / 2, clampi(region / 2 + 4, y_lo, y_hi)))
	for cand in candidates:
		if _corrupted_oasis_site_clear(cand):
			return {"type": "corrupted_oasis", "center": cand, "anchored": false, "nothing": false}
	return {}


## True when `c` (and its 2x crater bowl) is deep inside open Desert and clear of mountains, water, oases, and roads.
func _corrupted_oasis_site_clear(c: Vector2i) -> bool:
	var g := _g()
	var bowl_i := Vector2i(roundi(float(c.x) - 0.5), roundi(float(c.y) - 6.5))
	if g.biome_at(c) != WorldGenerator.Biome.DESERT or g.biome_at(bowl_i) != WorldGenerator.Biome.DESERT:
		return false
	for off: Vector2i in [
		Vector2i(22, 0), Vector2i(-22, 0), Vector2i(0, 22), Vector2i(0, -22),
		Vector2i(16, 16), Vector2i(-16, 16), Vector2i(16, -16), Vector2i(-16, -16),
	]:
		if g.biome_at(bowl_i + off) != WorldGenerator.Biome.DESERT:
			return false
	if g.mountains != null and (_rock_near(c) or _rock_near(bowl_i)):
		return false
	if g.water != null and (g.water.depth(c.x, c.y, 0.0) > -18.0 or g.water.depth(bowl_i.x, bowl_i.y, 0.0) > -18.0):
		return false
	if g.desert_oases != null:
		if not g.desert_oases.oasis_near(bowl_i, 28.0).is_empty():
			return false
	if g.roads != null and not g.roads._busy and g.roads.is_warm(c):
		for dy in range(-12, 13, 4):
			for dx in range(-12, 13, 4):
				if g.roads.is_road(bowl_i + Vector2i(dx, dy)):
					return false
	return true


## Is there mountain rock within a location's footprint (about 26 tiles) of `c`?
func _rock_near(c: Vector2i) -> bool:
	var m := _g().mountains
	for dy in range(-26, 27, 6):
		for dx in range(-26, 27, 6):
			if m.is_rock(c + Vector2i(dx, dy)):
				return true
	return false


## Region `r`'s roll without generating it (cached; spacing checks).
func rolled(r: Vector2i) -> Dictionary:
	if not _rolls.has(r):
		var rng := RandomNumberGenerator.new()
		rng.seed = hash([_g().world_seed, "poi", r.x, r.y])
		_rolls[r] = _roll(r, rng)
	return _rolls[r]


## True when an extra city's site (grown by the villages' city_margin) meets region `r`.
func _near_city(r: Vector2i) -> bool:
	var g := _g()
	if g.sites == null:
		return false
	var margin := int(g.sites.village_cfg().get("city_margin", 24))
	var area := Rect2i(r * region, Vector2i(region, region))
	return not g.sites.city_plans_in(area, margin).is_empty() or not g.sites.town_plans_in(area, margin).is_empty()


## Region `r`'s dice for a village: {ok, priority}. Only the new worlds (layout version 9) have villages, in empty regions of the meadows
## away from the home city. (It asks for no layout and no land: the answer is the same whatever was asked before.)
func _extra_roll(r: Vector2i) -> Dictionary:
	const NO := {"ok": false, "priority": 0.0}
	var g := _g()
	if g.sites == null:
		return NO
	var cfg: Dictionary = g.sites.village_cfg().get("new_worlds", {})
	if cfg.is_empty() or BuildingShape.layout_version < int(cfg.min_version):
		return NO
	var mid := r * region + Vector2i(region / 2, region / 2)
	if r.x * region >= Dungeons.BASE_X or g.cell_random(mid, 141) >= float(cfg.extra_chance) or Vector2(mid).length() < float(cfg.home_clear):
		return NO
	if not (cfg.extra_biomes as Array).has(WorldGenerator.BIOME_KEYS[g.biome_at(mid)]) or not bool(rolled(r)["nothing"]):
		return NO
	if g.is_finite_continent():
		var land := Rect2i(mid, Vector2i.ONE).grow(int(cfg.reach))
		for c: Vector2i in [mid, land.position, land.end, Vector2i(land.position.x, land.end.y), Vector2i(land.end.x, land.position.y)]:
			if not g.world_bounds().has_point(c) or not g.is_mainland(c):
				return NO
	return {"ok": true, "priority": g.cell_random(mid, 142)}


## Where region `r`'s village stands: {center, kind}, or {} for none. The best spot round the region's middle for the kind its land suits;
## of two that are too near each other the one with the higher dice stays.
func _extra_village_site(r: Vector2i) -> Dictionary:
	var roll := _extra_roll(r)
	if not bool(roll["ok"]):
		return {}
	var sites := _g().sites
	var cfg := sites.village_cfg()
	var far := float(cfg.get("min_spacing", 150))
	var regions := ceili(far / region)
	for y in range(-regions, regions + 1):
		for x in range(-regions, regions + 1):
			if (x != 0 or y != 0) and Vector2(x, y).length() * region < far:
				var o := _extra_roll(r + Vector2i(x, y))
				if bool(o["ok"]) and float(o["priority"]) > float(roll["priority"]):
					return {}
	var mid := r * region + Vector2i(region / 2, region / 2)
	var shift := int(cfg.new_worlds.shift)
	var sstep := int(cfg.new_worlds.shift_step)
	var best := {}
	var most := -INF
	for oy in range(-shift, shift + 1, sstep):
		for ox in range(-shift, shift + 1, sstep):
			var c := mid + Vector2i(ox, oy)
			var land := _land_of(c)
			var kind := sites.village_kind_of(land)
			if kind == "":
				continue
			var score := WorldSites.kind_score(kind, land) - Vector2(ox, oy).length() * 0.002
			if score > most:
				most = score
				best = {"center": c, "kind": kind}
	return best


static func _pick_type(types: Dictionary, biome_key: String, x: float) -> String:
	var total := 0.0
	for t: String in types:
		if bool((types[t] as Dictionary).get("extra_only", false)):
			continue
		total += float((types[t]["biomes"] as Dictionary).get(biome_key, 0.0))
	if total <= 0.0:
		return ""
	var v := x * total
	for t: String in types:
		if bool((types[t] as Dictionary).get("extra_only", false)):
			continue
		v -= float((types[t]["biomes"] as Dictionary).get(biome_key, 0.0))
		if v < 0.0:
			return t
	return ""


static func _name(type: String, rng: RandomNumberGenerator) -> String:
	var n: Dictionary = (data().get("names", {}) as Dictionary).get(type, {})
	var a: Array = n.get("first", [""])
	var b: Array = n.get("second", [""])
	return String(a[rng.randi_range(0, a.size() - 1)]) + String(b[rng.randi_range(0, b.size() - 1)])


# --- Layouts ----------------------------------------------------------------------

func _put(p: Dictionary, c: Vector2i, tile: int) -> void:
	p["cells"][c] = tile


func _prop(p: Dictionary, c: Vector2i, kind: String, blocking: bool) -> void:
	p["props"].append({"cell": c, "kind": kind})
	if blocking:
		_put(p, c, WorldGenerator.Tile.BUILDING)


func _building(p: Dictionary, top_left: Vector2i, size: Vector2i, spec: Dictionary) -> void:
	var rect := Rect2i(top_left, size)
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			_put(p, Vector2i(x, y), WorldGenerator.Tile.BUILDING)
	var door := Vector2i(rect.position.x + size.x / 2, rect.end.y - 1)
	var b := spec.duplicate()
	b["rect"] = rect
	b["door"] = door
	b["door_front"] = door + Vector2i(0, 1)
	p["buildings"].append(b)
	_put(p, door + Vector2i(0, 1), WorldGenerator.Tile.ROAD)


## Fenced yard; gate in the middle of the front (+y) side; graves in rows; a crypt.
## Large cemeteries (r >= 11, e.g. Meadow Cemeteries) add a grand stone-paved central avenue,
## a horizontal cross-aisle dividing four grave quadrants, braziers, lanterns, standing stones
## and optional surface treasure chests in interior alcoves.
func _layout_cemetery(p: Dictionary, rng: RandomNumberGenerator, spec: Dictionary = {}) -> void:
	var c: Vector2i = p["center"]
	var r: int = p["radius"]
	var grand := r >= 11
	var crypt_w := 5 if r >= 7 else 3
	_building(p, Vector2i(c.x - crypt_w / 2, c.y - r + 2), Vector2i(crypt_w, 3),
		{"id": "crypt", "name": "Crypt", "walls": "stone", "roof": "slate", "stories": 1, "sign": "", "kit_landmark": "crypt_mausoleum"})
	var mausoleums: Array[Dictionary] = []
	var apron_cells: Dictionary = {}
	if not grand:
		var occupied: Dictionary = {}
		for y in range(-r, r + 1):
			for x in range(-r, r + 1):
				var cell := c + Vector2i(x, y)
				var edge := absi(x) == r or absi(y) == r
				if edge:
					var gate := y == r and absi(x) <= 1
					if not gate:
						_prop(p, cell, "fence", true)
						occupied[cell] = true
					continue
				if p["cells"].has(cell):
					occupied[cell] = true
					continue
				_put(p, cell, WorldGenerator.Tile.GRASS)
		_put(p, c + Vector2i(0, r), WorldGenerator.Tile.ROAD)
		occupied[c + Vector2i(0, r)] = true
		# Medium cemeteries (8 <= r < 11): place 1-2 decorative family mausoleums if clean slots fit.
		if r >= 8:
			var med_slots: Array = [
				[Vector2i(-4, 1), "mausoleum_small_R"],
				[Vector2i(2, 1), "mausoleum_small_L"],
			]
			for ms: Array in med_slots:
				var m := _try_place_family_mausoleum(p, occupied, apron_cells, c + (ms[0] as Vector2i), String(ms[1]), c, r)
				if not m.is_empty():
					mausoleums.append(m)
		# Graves in rows two apart, leaving a central aisle and family mausoleum aprons clear.
		for y in range(-r + 1, r):
			for x in range(-r + 1, r):
				var cell := c + Vector2i(x, y)
				if occupied.has(cell) or apron_cells.has(cell):
					continue
				if int(p["cells"].get(cell, -1)) != WorldGenerator.Tile.GRASS:
					continue
				if x != 0 and y % 2 == 0 and absi(x) % 2 == 1 and y > -r + 5 and rng.randf() < 0.85:
					_prop(p, cell, "grave", false)
					occupied[cell] = true
	else:
		var occupied: Dictionary = {}
		# Perimeter fence, wide south gate, grand central avenue, north Crypt courtyard,
		# and horizontal cross-aisle at y == c.y + 1 dividing four grave quadrants.
		for y in range(-r, r + 1):
			for x in range(-r, r + 1):
				var cell := c + Vector2i(x, y)
				var edge := absi(x) == r or absi(y) == r
				if edge:
					var gate := y == r and absi(x) <= 1
					if gate:
						_put(p, cell, WorldGenerator.Tile.ROAD)
					else:
						_prop(p, cell, "fence", true)
						occupied[cell] = true
					continue
				if p["cells"].has(cell):
					occupied[cell] = true
					continue
				var on_avenue := absi(x) <= 1 and y >= -r + 5
				var on_courtyard := y >= -r + 5 and y <= -r + 6 and absi(x) <= 2
				var on_cross := y == 1
				if on_avenue or on_courtyard or on_cross:
					_put(p, cell, WorldGenerator.Tile.ROAD)
				else:
					_put(p, cell, WorldGenerator.Tile.GRASS)
		# Frame the south gate and north Crypt courtyard with braziers, cross-aisle ends
		# with lanterns, and quadrant corners with standing stones.
		var fixtures: Array = [
			[Vector2i(-2, r - 1), "brazier"], [Vector2i(2, r - 1), "brazier"],
			[Vector2i(-3, -r + 5), "brazier"], [Vector2i(3, -r + 5), "brazier"],
			[Vector2i(-r + 2, 0), "lantern"], [Vector2i(r - 2, 0), "lantern"],
			[Vector2i(-2, 0), "standing_stone"], [Vector2i(2, 0), "standing_stone"],
			[Vector2i(-2, 2), "standing_stone"], [Vector2i(2, 2), "standing_stone"],
			[Vector2i(-r + 2, -r + 2), "standing_stone"], [Vector2i(r - 2, -r + 2), "standing_stone"],
			[Vector2i(-r + 2, r - 2), "standing_stone"], [Vector2i(r - 2, r - 2), "standing_stone"],
		]
		for f: Array in fixtures:
			var fc := c + (f[0] as Vector2i)
			if int(p["cells"].get(fc, -1)) == WorldGenerator.Tile.GRASS and not occupied.has(fc):
				_prop(p, fc, String(f[1]), true)
				occupied[fc] = true
		# Place 3-4 decorative gothic family mausoleums across the 4 grave quadrants,
		# facing inward toward the central avenue (+x) and cross-aisle (+y).
		var quad_candidates: Array = [
			# NW quadrant (west of avenue, north of cross-aisle)
			[[Vector2i(-5, -4), "mausoleum_small_R"], [Vector2i(-6, -3), "mausoleum_small_L"]],
			# NE quadrant (east of avenue, north of cross-aisle)
			[[Vector2i(4, -3), "mausoleum_small_L"], [Vector2i(3, -3), "mausoleum_small_L"]],
			# SW quadrant (west of avenue, south of cross-aisle)
			[[Vector2i(-5, 4), "mausoleum_small_R"], [Vector2i(-6, 4), "mausoleum_small_L"]],
			# SE quadrant (east of avenue, south of cross-aisle)
			[[Vector2i(4, 4), "mausoleum_small_L"], [Vector2i(3, 4), "mausoleum_small_L"]],
		]
		for qlist: Array in quad_candidates:
			for cand: Array in qlist:
				var m := _try_place_family_mausoleum(p, occupied, apron_cells, c + (cand[0] as Vector2i), String(cand[1]), c, r)
				if not m.is_empty():
					mausoleums.append(m)
					break
		# Neat rows of graves across the four quadrants (skipping mausoleums & their front aprons).
		for y in range(-r + 7, r - 1):
			if y == 0 or y == 1 or y == 2 or absi(y) % 2 != 1:
				continue
			for x in range(-r + 2, r - 1):
				if absi(x) < 3 or absi(x) % 2 != 1:
					continue
				var cell := c + Vector2i(x, y)
				if int(p["cells"].get(cell, -1)) == WorldGenerator.Tile.GRASS and not occupied.has(cell) and not apron_cells.has(cell) and rng.randf() < 0.85:
					_prop(p, cell, "grave", false)
					occupied[cell] = true
	# Optional surface treasure chests in distinct interior alcove cells.
	var sc: Array = spec.get("surface_chests", [])
	if sc.size() >= 2:
		var want := rng.randi_range(int(sc[0]), int(sc[1]))
		var prop_cells: Dictionary = {}
		for pr: Dictionary in p["props"]:
			prop_cells[pr["cell"]] = true
		var gate_cell := c + Vector2i(0, r)
		var door_cell: Vector2i = (p["buildings"][0] as Dictionary)["door_front"]
		var candidates: Array[Vector2i] = []
		if grand:
			candidates = [
				c + Vector2i(-r + 3, -r + 3), c + Vector2i(r - 3, -r + 3),
				c + Vector2i(-r + 3, r - 3), c + Vector2i(r - 3, r - 3),
				c + Vector2i(-4, -r + 3), c + Vector2i(4, -r + 3),
			]
		for i in range(candidates.size() - 1, 0, -1):
			var j := rng.randi_range(0, i)
			var tmp := candidates[i]
			candidates[i] = candidates[j]
			candidates[j] = tmp
		for y in range(-r + 2, r - 1):
			for x in range(-r + 2, r - 1):
				var cell := c + Vector2i(x, y)
				if not candidates.has(cell):
					candidates.append(cell)
		var placed := 0
		for cell in candidates:
			if placed >= want:
				break
			if int(p["cells"].get(cell, -1)) != WorldGenerator.Tile.GRASS or prop_cells.has(cell) or apron_cells.has(cell):
				continue
			if maxi(absi(cell.x - gate_cell.x), absi(cell.y - gate_cell.y)) <= 1:
				continue
			if maxi(absi(cell.x - door_cell.x), absi(cell.y - door_cell.y)) <= 1:
				continue
			var has_walkable := false
			for d in WorldMap.NEIGHBOURS:
				var nb := int(p["cells"].get(cell + d, -1))
				if nb == WorldGenerator.Tile.GRASS or nb == WorldGenerator.Tile.ROAD:
					has_walkable = true
					break
			if not has_walkable:
				continue
			_put(p, cell, WorldGenerator.Tile.BUILDING)
			p["props"].append({"cell": cell, "kind": "chest", "blocks": true})
			p["chests"].append({"cell": cell, "locked": rng.randf() < 0.4, "boss": false, "level": 2})
			prop_cells[cell] = true
			placed += 1
	p["cemetery_kit"] = _build_cemetery_kit(p, grand, mausoleums, apron_cells)


## Reserves a decorative family mausoleum (`mausoleum_small_L` 3x2 facing +y, or
## `mausoleum_small_R` 2x3 facing +x) on clean GRASS cells, keeping its 1-tile front apron walkable.
func _try_place_family_mausoleum(p: Dictionary, occupied: Dictionary, apron_cells: Dictionary,
		top_left: Vector2i, kind: String, c: Vector2i, r: int) -> Dictionary:
	var size := Vector2i(3, 2) if kind == "mausoleum_small_L" else Vector2i(2, 3)
	var rect := Rect2i(top_left, size)
	var crypt_b: Dictionary = (p["buildings"] as Array)[0]
	var door_front: Vector2i = crypt_b["door_front"]
	var gate_cell := c + Vector2i(0, r)
	# Footprint must stay inside the inner yard on unoccupied GRASS, clear of gate & crypt door_front.
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var cell := Vector2i(x, y)
			if absi(cell.x - c.x) >= r - 1 or absi(cell.y - c.y) >= r - 1:
				return {}
			if int(p["cells"].get(cell, -1)) != WorldGenerator.Tile.GRASS:
				return {}
			if occupied.has(cell) or apron_cells.has(cell):
				return {}
			if maxi(absi(cell.x - gate_cell.x), absi(cell.y - gate_cell.y)) <= 1:
				return {}
			if maxi(absi(cell.x - door_front.x), absi(cell.y - door_front.y)) <= 1:
				return {}
	# 1-tile front apron must stay walkable (GRASS or ROAD) and unoccupied.
	var apron: Array[Vector2i] = []
	if kind == "mausoleum_small_L":
		for x in range(rect.position.x, rect.end.x):
			apron.append(Vector2i(x, rect.end.y))
	else:
		for y in range(rect.position.y, rect.end.y):
			apron.append(Vector2i(rect.end.x, y))
	for ac in apron:
		var t := int(p["cells"].get(ac, -1))
		if (t != WorldGenerator.Tile.GRASS and t != WorldGenerator.Tile.ROAD) or occupied.has(ac):
			return {}
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var cell := Vector2i(x, y)
			_put(p, cell, WorldGenerator.Tile.BUILDING)
			occupied[cell] = true
	for ac in apron:
		apron_cells[ac] = true
	return {
		"kind": kind,
		"rect": rect,
		"u": float(rect.position.x) + float(rect.size.x - 1) * 0.5,
		"v": float(rect.position.y) + float(rect.size.y - 1) * 0.5,
	}


## Builds deterministic Kit v3 (A 2.0) above-ground Cemetery & Gothic Crypt Mausoleum data
## on `p["cemetery_kit"]` without perturbing walkability, `buildings[0]`, or surface chest RNG.
func _build_cemetery_kit(p: Dictionary, grand: bool, mausoleums: Array[Dictionary] = [], apron_cells: Dictionary = {}) -> Dictionary:
	var c: Vector2i = p["center"]
	var r: int = p["radius"]
	var crypt_b: Dictionary = (p["buildings"] as Array)[0]
	var crypt_rect: Rect2i = crypt_b["rect"]
	var door_front: Vector2i = crypt_b["door_front"]
	var gate_cell := c + Vector2i(0, r)

	var mausoleum := {
		"rect": crypt_rect,
		"center_u": float(crypt_rect.position.x) + float(crypt_rect.size.x - 1) * 0.5,
		"center_v": float(crypt_rect.position.y) + float(crypt_rect.size.y - 1) * 0.5,
	}

	# Perimeter wrought-iron fence runs + posts at corners and every 3 tiles.
	# Skip redundant `iron_fence_post` at the south gate flanks (`y == r and absi(x) == 2`)
	# because `iron_gate_L` already includes grand flanking stone piers & curb stubs.
	var fences: Array[Dictionary] = []
	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			var on_x := absi(x) == r
			var on_y := absi(y) == r
			if not on_x and not on_y:
				continue
			if y == r and absi(x) <= 1:
				continue  # 3-tile south gate opening
			var cell := c + Vector2i(x, y)
			if on_x and on_y:
				fences.append({"cell": cell, "kind": "iron_fence_post"})
				continue
			if on_y:
				fences.append({"cell": cell, "kind": "iron_fence_L"})
				if not (y == r and absi(x) == 2) and posmod(x + r, 3) == 0:
					fences.append({"cell": cell, "kind": "iron_fence_post"})
			else:
				fences.append({"cell": cell, "kind": "iron_fence_R"})
				if posmod(y + r, 3) == 0:
					fences.append({"cell": cell, "kind": "iron_fence_post"})

	var gate := {"cell": gate_cell, "kind": "iron_gate_L"}

	# Collect props handled by CemeteryKit and tag them `kit_handled = true` so PoiManager
	# skips legacy PropArt while keeping `p["props"]` 100% compatible with existing tests.
	var graves: Array[Dictionary] = []
	var standing_stones: Array[Dictionary] = []
	var braziers: Array[Dictionary] = []
	var lanterns: Array[Dictionary] = []
	var occupied: Dictionary = {}
	for pr: Dictionary in p["props"]:
		var pc: Vector2i = pr["cell"]
		occupied[pc] = true
		var kind := String(pr["kind"])
		match kind:
			"fence":
				pr["kit_handled"] = true
			"grave":
				pr["kit_handled"] = true
				var variant := posmod(hash([c.x, c.y, pc.x, pc.y, "grave_v"]), 4) + 1
				graves.append({"cell": pc, "variant": variant})
			"standing_stone":
				pr["kit_handled"] = true
				standing_stones.append({"cell": pc})
			"brazier":
				pr["kit_handled"] = true
				braziers.append({"cell": pc})
			"lantern":
				pr["kit_handled"] = true
				lanterns.append({"cell": pc})

	# Optional focal sarcophagi beside the north courtyard in grand cemeteries (non-blocking).
	var sarcophagi: Array[Dictionary] = []
	if grand:
		for off: Vector2i in [Vector2i(-3, -r + 6), Vector2i(3, -r + 6)]:
			var sc := c + off
			if int(p["cells"].get(sc, -1)) == WorldGenerator.Tile.GRASS and not occupied.has(sc) and not apron_cells.has(sc):
				sarcophagi.append({"cell": sc, "kind": "sarcophagus_S"})
				occupied[sc] = true

	# Gnarled dead trees flanking the mausoleum + 2 outer yard corners (grass & unoccupied).
	var trees: Array[Dictionary] = []
	var tree_groups: Array = [
		[Vector2i(-4, -r + 3), Vector2i(-5, -r + 3), Vector2i(-4, -r + 4)],
		[Vector2i(4, -r + 3), Vector2i(5, -r + 3), Vector2i(4, -r + 4)],
		[Vector2i(-r + 2, -r + 3), Vector2i(-r + 3, -r + 2), Vector2i(-r + 2, -r + 4)],
		[Vector2i(r - 2, r - 3), Vector2i(r - 3, r - 2), Vector2i(r - 2, r - 4)],
	]
	for gi in range(tree_groups.size()):
		for off: Vector2i in tree_groups[gi]:
			var tc := c + off
			if int(p["cells"].get(tc, -1)) != WorldGenerator.Tile.GRASS or occupied.has(tc) or apron_cells.has(tc):
				continue
			if maxi(absi(tc.x - gate_cell.x), absi(tc.y - gate_cell.y)) <= 1:
				continue
			if maxi(absi(tc.x - door_front.x), absi(tc.y - door_front.y)) <= 1:
				continue
			var tv := posmod(hash([c.x, c.y, tc.x, tc.y, "dead_tree"]), 2) + 1
			trees.append({"cell": tc, "kind": "dead_tree_%d" % tv})
			occupied[tc] = true
			break

	# Paved flagstone avenue, courtyard, cross-aisle, gate, and door_front cells (`floor_crypt_1..3`).
	var paved_set: Dictionary = {}
	var paved_cells: Array[Vector2i] = []
	for cell: Vector2i in p["cells"]:
		if int(p["cells"][cell]) == WorldGenerator.Tile.ROAD:
			paved_set[cell] = true
			paved_cells.append(cell)
	if not grand:
		for y in range(-r + 5, r + 1):
			var ac := c + Vector2i(0, y)
			if not paved_set.has(ac) and int(p["cells"].get(ac, -1)) == WorldGenerator.Tile.GRASS and not occupied.has(ac):
				paved_set[ac] = true
				paved_cells.append(ac)

	# Non-blocking floor clutter (`rubble_1..3`, `bones_1..2`) near perimeter walls & graves.
	var clutter: Array[Dictionary] = []
	var clutter_kinds: Array[String] = ["rubble_1", "rubble_2", "rubble_3", "bones_1", "bones_2"]
	for y in range(-r + 1, r):
		for x in range(-r + 1, r):
			var cell := c + Vector2i(x, y)
			if occupied.has(cell) or paved_set.has(cell) or apron_cells.has(cell):
				continue
			if int(p["cells"].get(cell, -1)) != WorldGenerator.Tile.GRASS:
				continue
			if maxi(absi(cell.x - gate_cell.x), absi(cell.y - gate_cell.y)) <= 1:
				continue
			if maxi(absi(cell.x - door_front.x), absi(cell.y - door_front.y)) <= 1:
				continue
			var near_wall := absi(x) == r - 1 or absi(y) == r - 1
			var h := posmod(hash([c.x, c.y, cell.x, cell.y, "cem_clutter"]), 100)
			if (near_wall and h < 14) or (not near_wall and h < 5):
				var ck := clutter_kinds[posmod(hash([c.x, c.y, cell.x, cell.y, "cem_ck"]), clutter_kinds.size())]
				clutter.append({"cell": cell, "kind": ck})

	return {
		"mausoleum": mausoleum,
		"mausoleums": mausoleums,
		"fences": fences,
		"gate": gate,
		"graves": graves,
		"sarcophagi": sarcophagi,
		"trees": trees,
		"standing_stones": standing_stones,
		"braziers": braziers,
		"lanterns": lanterns,
		"clutter": clutter,
		"paved_cells": paved_cells,
	}


## Square stone fort with 4 corner watchtowers, open 2-cell south gatehouse, enterable Kit v3
## stone Barracks (with Bandit Captain boss & lootable indoor chest), central tripod campfire,
## flanking braziers, military/supply courtyard props, and optional weathered bandit-occupation
## dressing (`p["fort_kit"]`).
func _layout_fort(p: Dictionary, rng: RandomNumberGenerator) -> void:
	var c: Vector2i = p["center"]
	var r: int = p["radius"]
	var occupied: Dictionary = {}

	# 1. Four 2x2 corner watchtowers tucked inside the perimeter corners.
	var tower_rects: Array[Rect2i] = [
		Rect2i(c.x - r, c.y - r, 2, 2),          # NW
		Rect2i(c.x + r - 1, c.y - r, 2, 2),      # NE
		Rect2i(c.x - r, c.y + r - 1, 2, 2),      # SW
		Rect2i(c.x + r - 1, c.y + r - 1, 2, 2),  # SE
	]
	var tower_cells: Dictionary = {}
	var kit_towers: Array[Dictionary] = []
	for tr in tower_rects:
		for ty in range(tr.position.y, tr.end.y):
			for tx in range(tr.position.x, tr.end.x):
				var tc := Vector2i(tx, ty)
				tower_cells[tc] = true
				occupied[tc] = true
				_put(p, tc, WorldGenerator.Tile.WALL)
		kit_towers.append({
			"rect": tr,
			"u": float(tr.position.x) + float(tr.size.x - 1) * 0.5,
			"v": float(tr.position.y) + float(tr.size.y - 1) * 0.5,
		})

	# 2. Perimeter stone curtain walls, 2-cell open south gatehouse at (c.x, c.y+r)..(c.x+1, c.y+r),
	#    and packed-dirt courtyard inside. Extend straight wall runs into the outer edges of the
	#    2x2 round corner towers (`absi(x) == r - 1` / `absi(y) == r - 1`) so walls plug flush into
	#    the cylindrical tower masonry with zero visual gap.
	var gate_cell := Vector2i(c.x, c.y + r)
	var solid := BuildingShape.layout_version >= 9  # (the 3D view: a gate five cells wide between two gatehouses, FortShape)
	if solid:
		p["fort_3d"] = true
		for i in 8:  # the gatehouses
			var gc := Vector2i(c.x + (FortShape.GATE + 1 if i < 4 else -FortShape.GATE - 2) + i % 2, c.y + r - 1 + (i / 2) % 2)
			tower_cells[gc] = true
			occupied[gc] = true
			_put(p, gc, WorldGenerator.Tile.WALL)
	var kit_walls: Array[Dictionary] = []
	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			var cell := c + Vector2i(x, y)
			var on_x := absi(x) == r
			var on_y := absi(y) == r
			var is_extreme_corner := on_x and on_y
			var is_gate := y == r and (x == 0 or x == 1 or solid and absi(x) <= FortShape.GATE)
			if (on_x or on_y) and not is_gate and not is_extreme_corner:
				var wid := ""
				if y == -r:
					wid = "town_wall_inner_plain_L"
				elif x == -r:
					wid = "town_wall_inner_plain_R"
				elif y == r:
					wid = "town_wall_outer_loop_L" if posmod(cell.x, 2) == 0 else "town_wall_outer_plain_L"
				else:
					wid = "town_wall_outer_loop_R" if posmod(cell.y, 2) == 0 else "town_wall_outer_plain_R"
				kit_walls.append({"cell": cell, "id": wid})
			if tower_cells.has(cell):
				continue
			if (on_x or on_y) and not is_gate:
				_put(p, cell, WorldGenerator.Tile.WALL)
				occupied[cell] = true
			else:
				_put(p, cell, WorldGenerator.Tile.ROAD)
	# Keep the south gate throat clear of courtyard props.
	for gy in range(r - 1, r + 1):
		for gx in range(0, 2):
			occupied[c + Vector2i(gx, gy)] = true

	# 3. Enterable Kit v3 Castle-stone Barracks in the north half of the courtyard.
	var bw := clampi(r - 2, 5, 8)
	var bh := 6 if r >= 10 else 5
	var stories := 2 if r >= 10 else 1
	var b_pos := Vector2i(c.x - bw / 2, c.y - r + 2)
	var b_rect := Rect2i(b_pos, Vector2i(bw, bh))
	var b_interior := b_rect.grow(-1)
	var b_door := Vector2i(b_rect.position.x + bw / 2, b_rect.end.y - 1)
	var b_door_front := b_door + Vector2i(0, 1)
	var b_inside := b_door + Vector2i(0, -1)
	var b_sid := absi(hash([p["id"], c, "fort_barracks"])) % 900000 + 1000

	for by in range(b_rect.position.y, b_rect.end.y):
		for bx in range(b_rect.position.x, b_rect.end.x):
			var bc := Vector2i(bx, by)
			occupied[bc] = true
			if b_interior.has_point(bc) or bc == b_door:
				_put(p, bc, WorldGenerator.Tile.FLOOR)
			else:
				_put(p, bc, WorldGenerator.Tile.BUILDING)
	_put(p, b_door_front, WorldGenerator.Tile.ROAD)
	occupied[b_door_front] = true
	occupied[b_door_front + Vector2i(-1, 0)] = true
	occupied[b_door_front + Vector2i(1, 0)] = true

	var barracks := {
		"id": "barracks",
		"type": "barracks",
		"name": "Barracks",
		"sid": b_sid,
		"placeholder": true,
		"district": "castle",
		"walls": "stone",
		"roof": "slate",
		"stories": stories,
		"box_stories": stories,
		"sign": "",
		"rect": b_rect,
		"interior": b_interior,
		"door_side": "+y",
		"door": b_door,
		"door_front": b_door_front,
		"inside": b_inside,
		"open_at_night": true,
	}
	p["buildings"].append(barracks)

	# 4. Lootable Kit v3 boss treasure chest INSIDE the Barracks (preferring the entry room so it
	#    is immediately visible with the Bandit Captain when the hero steps inside).
	var indoor_blocked: Dictionary = {b_inside: true}
	var entry_room_cells: Dictionary = {}
	var blay := Interiors.layout_of(barracks)
	if not blay.is_empty():
		var f0: Dictionary = blay["floors"][0]
		for rm: Dictionary in f0.get("rooms", []):
			var rcells: Array = rm.get("cells", [])
			if b_inside in rcells:
				for rc: Vector2i in rcells:
					entry_room_cells[rc] = true
				break
		for fp: Dictionary in f0.get("furniture", []):
			if Interiors.blocks(fp):
				for fc: Vector2i in Interiors.piece_cells(fp):
					indoor_blocked[fc] = true
		for st: Dictionary in f0.get("stairs", []):
			for sc: Vector2i in st.get("cells", []):
				indoor_blocked[sc] = true
			if st.has("foot"):
				indoor_blocked[st["foot"]] = true
	var indoor_chest := Vector2i(b_interior.position.x, b_interior.position.y)
	var best_score := -10000
	for iy in range(b_interior.position.y, b_interior.end.y):
		for ix in range(b_interior.position.x, b_interior.end.x):
			var ic := Vector2i(ix, iy)
			if indoor_blocked.has(ic):
				continue
			var free_nb := 0
			for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var nb := ic + d
				if b_interior.has_point(nb) and not indoor_blocked.has(nb):
					free_nb += 1
			if free_nb == 0:
				continue
			var in_entry := 50 if entry_room_cells.has(ic) else 0
			var score := in_entry + (b_interior.end.y - iy) * 10 + absi(ix - b_inside.x) * 3 + free_nb
			if score > best_score:
				best_score = score
				indoor_chest = ic
	p["props"].append({"cell": indoor_chest, "kind": "chest", "facing": "S", "indoor": true})
	p["chests"].append({"cell": indoor_chest, "locked": false, "boss": true, "level": 2})

	# 5. Central tripod campfire in the courtyard south of the Barracks doorway.
	var cf_y := clampi(b_rect.end.y + 2, c.y + 1, c.y + r - 3)
	var cf_cell := Vector2i(c.x, cf_y)
	if occupied.has(cf_cell):
		cf_cell = Vector2i(c.x, c.y + r - 3)
	_put(p, cf_cell, WorldGenerator.Tile.BUILDING)
	occupied[cf_cell] = true
	p["props"].append({"cell": cf_cell, "kind": "campfire", "kit_handled": true})

	# Keep a clean walk path from south gate through the courtyard to the Barracks door.
	var walkway: Dictionary = {}
	for wy in range(b_door_front.y, c.y + r + 1):
		walkway[Vector2i(c.x, wy)] = true
		walkway[Vector2i(c.x + 1, wy)] = true

	# 6. Flanking iron braziers (gate inner flanks + Barracks entrance flanks).
	var kit_braziers: Array[Dictionary] = []
	var brazier_spots: Array[Vector2i] = [
		Vector2i(c.x - 3, c.y + r - 2) if solid else Vector2i(c.x - 1, c.y + r - 1),
		Vector2i(c.x + 3, c.y + r - 2) if solid else Vector2i(c.x + 2, c.y + r - 1),
		Vector2i(b_door_front.x - 2, b_door_front.y),
		Vector2i(b_door_front.x + 2, b_door_front.y),
	]
	for bc in brazier_spots:
		if not occupied.has(bc) and int(p["cells"].get(bc, -1)) == WorldGenerator.Tile.ROAD:
			_put(p, bc, WorldGenerator.Tile.BUILDING)
			occupied[bc] = true
			p["props"].append({"cell": bc, "kind": "brazier", "kit_handled": true})
			kit_braziers.append({"cell": bc})

	# 7. Reserve 1-2 clearly visible courtyard spots for Option #2 ("weathered") bandit tents so
	#    toggling styles never overlaps tents onto clean courtyard props.
	var tent_reserved: Dictionary = {}
	var weathered_tents: Array[Dictionary] = []
	var tent_candidates: Array[Dictionary] = [
		{"kind": "tent_SE", "rect": Rect2i(c.x - r + 2, clampi(cf_cell.y - 2, b_rect.position.y + 1, c.y + r - 4), 2, 2)},
	]
	if r >= 8:
		tent_candidates.append({"kind": "tent_SW", "rect": Rect2i(c.x - r + 4, clampi(cf_cell.y - 3, b_rect.position.y + 2, c.y + r - 4), 2, 2)})
		tent_candidates.append({"kind": "tent_SW", "rect": Rect2i(c.x + 3, clampi(cf_cell.y - 1, b_rect.end.y + 1, c.y + r - 4), 2, 2)})
	for tc in tent_candidates:
		if weathered_tents.size() >= (2 if r >= 8 else 1):
			break
		var tr: Rect2i = tc["rect"]
		var fits := true
		for ty in range(tr.position.y, tr.end.y):
			for tx in range(tr.position.x, tr.end.x):
				var cell := Vector2i(tx, ty)
				if occupied.has(cell) or tent_reserved.has(cell) or walkway.has(cell) or int(p["cells"].get(cell, -1)) != WorldGenerator.Tile.ROAD:
					fits = false
					break
			if not fits:
				break
		if fits:
			for ty in range(tr.position.y, tr.end.y):
				for tx in range(tr.position.x, tr.end.x):
					var tcell := Vector2i(tx, ty)
					tent_reserved[tcell] = true
					_put(p, tcell, WorldGenerator.Tile.BUILDING)
			weathered_tents.append({
				"kind": String(tc["kind"]),
				"rect": tr,
				"u": float(tr.position.x) + float(tr.size.x - 1) * 0.5,
				"v": float(tr.position.y) + float(tr.size.y - 1) * 0.5,
			})

	# 8. Second lootable Kit v3 treasure chest in the courtyard (every fort has exact 2 chests: 1 indoors + 1 in yard).
	var yard_chest_spots: Array[Vector2i] = [
		Vector2i(b_rect.end.x + 1, b_rect.end.y - 1),
		Vector2i(b_rect.position.x - 2, b_rect.end.y - 1),
		Vector2i(c.x + 3, cf_cell.y),
		Vector2i(c.x - 3, cf_cell.y),
		Vector2i(c.x + 2, cf_cell.y + 1),
		Vector2i(c.x - 2, cf_cell.y + 1),
	]
	for yc in yard_chest_spots:
		if not occupied.has(yc) and not tent_reserved.has(yc) and not walkway.has(yc) \
				and int(p["cells"].get(yc, -1)) == WorldGenerator.Tile.ROAD:
			_put(p, yc, WorldGenerator.Tile.BUILDING)
			occupied[yc] = true
			p["props"].append({"cell": yc, "kind": "chest", "blocks": true, "facing": "S"})
			p["chests"].append({"cell": yc, "locked": rng.randf() < 0.4, "boss": false, "level": 1})
			break

	# 9. Military & outlaw courtyard props (both styles): weapon racks, training dummies, archery
	#    targets, and supply crates/barrels/sacks in visible courtyard wings.
	var kit_props: Array[Dictionary] = []
	var military_spots: Array[Array] = [
		[Vector2i(b_rect.position.x - 1, b_rect.end.y - 2), "furniture", "weapon_rack_E", false],
		[Vector2i(b_rect.end.x, b_rect.end.y - 2), "furniture", "weapon_rack_S", false],
		[Vector2i(c.x - r + 2, c.y + r - 4), "furniture", "training_dummy", false],
		[Vector2i(c.x - r + 3, c.y + r - 3), "furniture", "target_E", false],
		[Vector2i(c.x + r - 2, c.y - r + 3), "furniture", "training_dummy", false],
		[Vector2i(c.x + r - 2, c.y - r + 5), "furniture", "target_W", false],
		[Vector2i(c.x - r + 2, c.y - r + 3), "furniture", "target_S", false],
	]
	for ms in military_spots:
		var mc: Vector2i = ms[0]
		if not occupied.has(mc) and not tent_reserved.has(mc) and not walkway.has(mc) \
				and int(p["cells"].get(mc, -1)) == WorldGenerator.Tile.ROAD:
			_put(p, mc, WorldGenerator.Tile.BUILDING)
			occupied[mc] = true
			kit_props.append({"cell": mc, "sheet": String(ms[1]), "id": String(ms[2]), "tall": bool(ms[3])})

	var supply_pieces: Array[String] = [
		"crates_1", "crates_2", "crates_3",
		"barrels_1", "barrels_2", "barrels_3",
		"sacks_1", "sacks_2", "sacks_3",
	]
	var supply_spots: Array[Vector2i] = [
		Vector2i(c.x - r + 2, c.y + r - 2),
		Vector2i(c.x - r + 3, c.y + r - 2),
		Vector2i(c.x + r - 2, c.y + r - 2),
		Vector2i(c.x + r - 3, c.y + r - 2),
		Vector2i(b_rect.position.x - 1, b_rect.position.y + 1),
		Vector2i(b_rect.end.x, b_rect.position.y + 1),
		Vector2i(c.x - 2, cf_cell.y + 1),
		Vector2i(c.x + 2, cf_cell.y + 1),
		Vector2i(c.x - 3, cf_cell.y - 1),
		Vector2i(c.x + 3, cf_cell.y + 1),
	]
	var max_supplies := clampi(r - 1, 5, 9)
	var placed_supplies := 0
	for sc in supply_spots:
		if placed_supplies >= max_supplies:
			break
		if not occupied.has(sc) and not tent_reserved.has(sc) and not walkway.has(sc) \
				and int(p["cells"].get(sc, -1)) == WorldGenerator.Tile.ROAD:
			_put(p, sc, WorldGenerator.Tile.BUILDING)
			occupied[sc] = true
			var spid := supply_pieces[rng.randi_range(0, supply_pieces.size() - 1)]
			p["props"].append({"cell": sc, "kind": "crate", "kit_handled": true})
			kit_props.append({"cell": sc, "sheet": "dressing", "id": spid, "tall": false})
			placed_supplies += 1

	# 10. Option #2 ("weathered") non-blocking rubble piles near wall corners + outlaw camp clutter.
	var weathered_clutter: Array[Dictionary] = []
	var rubble_kinds: Array[String] = ["rubble_1", "rubble_2", "rubble_3"]
	var rubble_used: Dictionary = {}
	for y in range(-r + 1, r):
		for x in range(-r + 1, r):
			var cell := c + Vector2i(x, y)
			if occupied.has(cell) or tent_reserved.has(cell) or walkway.has(cell):
				continue
			if int(p["cells"].get(cell, -1)) != WorldGenerator.Tile.ROAD:
				continue
			# Bias visible rubble toward the north & west inner walls and corners (not hidden behind south/east walls).
			var near_visible_wall := x == -r + 1 or y == -r + 1 or x == -r + 2 or y == -r + 2
			var near_corner := absi(x) >= r - 2 and absi(y) >= r - 2
			var h := posmod(hash([c.x, c.y, cell.x, cell.y, "fort_rubble"]), 100)
			if (near_corner and h < 70) or (near_visible_wall and h < 32):
				var rk := rubble_kinds[posmod(hash([c.x, c.y, cell.x, cell.y, "fort_rk"]), rubble_kinds.size())]
				weathered_clutter.append({"cell": cell, "sheet": "dungeon_props", "id": rk, "floor": true})
				rubble_used[cell] = true
	# Extra outlaw camp clutter near the campfire / tents (sacks, log pile, barrels, bones).
	var camp_clutter_spots: Array[Array] = [
		[cf_cell + Vector2i(-1, 0), "dressing", "log_pile", false],
		[cf_cell + Vector2i(1, -1), "dressing", "sacks_3", false],
		[cf_cell + Vector2i(-2, -1), "dressing", "barrels_2", false],
		[cf_cell + Vector2i(2, 0), "dungeon_props", "bones_1", true],
		[cf_cell + Vector2i(-1, 1), "dungeon_props", "rubble_3", true],
	]
	for cc in camp_clutter_spots:
		var cell: Vector2i = cc[0]
		if not occupied.has(cell) and not tent_reserved.has(cell) and not walkway.has(cell) \
				and not rubble_used.has(cell) and int(p["cells"].get(cell, -1)) == WorldGenerator.Tile.ROAD:
			weathered_clutter.append({"cell": cell, "sheet": String(cc[1]), "id": String(cc[2]), "floor": bool(cc[3])})

	if solid:
		_fort_things(p, kit_props, weathered_tents, weathered_clutter)
	p["fort_kit"] = {
		"walls": kit_walls,
		"towers": kit_towers,
		"gate": {"cell": gate_cell},
		"campfire": {"cell": cf_cell},
		"braziers": kit_braziers,
		"props": kit_props,
		"weathered_tents": weathered_tents,
		"weathered_clutter": weathered_clutter,
	}


## The yard of a fort as the 3D view shows it: what the pictures of the kit named becomes props of its own.
func _fort_things(p: Dictionary, kit: Array[Dictionary], tents: Array[Dictionary], camp: Array[Dictionary]) -> void:
	var names := {"crates": "crates", "barrels": "barrels", "sacks": "sacks", "log_pile": "wood_pile", "training_dummy": "training_dummy", "target": "archery_target", "weapon_rack": "weapon_rack", "rubble": "rubble"}
	var turns := {"_E": 90.0, "_W": -90.0, "_S": 0.0}
	p["props"] = (p["props"] as Array).filter(func(q: Dictionary) -> bool: return q["kind"] != "crate")
	for k: Dictionary in kit + camp:
		var id := String(k["id"])
		for n: String in names:
			if n == "rubble" and posmod(hash([k["cell"], "few"]), 4) > 0:
				continue
			if id.begins_with(n):
				var turn: float = turns.get(id.right(2), float(posmod(hash([k["cell"], id]), 360)) if n in ["crates", "barrels", "sacks", "rubble"] else 0.0)
				if n == "weapon_rack":  # (its back to the wall of the barracks)
					turn = 90.0 if k["cell"].x > p["center"].x else -90.0
				p["props"].append({"cell": k["cell"], "kind": names[n], "turn": turn, "kit_handled": true})
				break
	for t: Dictionary in tents:
		p["props"].append({"cell": (t["rect"] as Rect2i).end - Vector2i.ONE, "kind": "tent", "kit_handled": true})


## Compact worn dirt clearing with a central campfire, 1 tent (Small, 66%) or 2 angled tents
## (Large, 34%) facing inward toward the fire, 1 lootable Kit v3 treasure chest, exact bandit
## rosters, and zero palisades.
func _layout_camp(p: Dictionary, rng: RandomNumberGenerator, spec: Dictionary) -> void:
	var c: Vector2i = p["center"]
	var is_small := rng.randf() < float(spec.get("small_chance", 0.66))
	var r := 4 if is_small else 5
	p["radius"] = r
	p["rect"] = Rect2i(c - Vector2i(r, r), Vector2i(r * 2 + 1, r * 2 + 1))

	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			var d := Vector2(x, y).length()
			if d <= r - 0.2:
				_put(p, c + Vector2i(x, y), WorldGenerator.Tile.ROAD if d <= r - 1.2 else WorldGenerator.Tile.GRASS)

	# Central campfire (1x1 blocking).
	_put(p, c, WorldGenerator.Tile.BUILDING)
	p["props"].append({"cell": c, "kind": "campfire", "kit_handled": true})

	# Tents (2x2 footprints, open fronts facing inward toward campfire `c`):
	#   tent_SE (+u / SE) at c + (-3, -1)..(-2, 0) -> center (c.x - 2.5, c.y - 0.5)
	#   tent_SW (+v / SW) at c + (-1, -3)..(0, -2) -> center (c.x - 0.5, c.y - 2.5)
	var tent_specs: Array[Dictionary] = []
	if is_small:
		if rng.randf() < 0.5:
			tent_specs.append({"kind": "tent_SE", "rect": Rect2i(c + Vector2i(-3, -1), Vector2i(2, 2)), "anchor": c + Vector2i(-2, -1)})
		else:
			tent_specs.append({"kind": "tent_SW", "rect": Rect2i(c + Vector2i(-1, -3), Vector2i(2, 2)), "anchor": c + Vector2i(-1, -2)})
	else:
		tent_specs.append({"kind": "tent_SE", "rect": Rect2i(c + Vector2i(-3, -1), Vector2i(2, 2)), "anchor": c + Vector2i(-2, -1)})
		tent_specs.append({"kind": "tent_SW", "rect": Rect2i(c + Vector2i(-1, -3), Vector2i(2, 2)), "anchor": c + Vector2i(-1, -2)})

	var pitched := {} if not camps_wanted() else TENTS_SMALL if is_small else TENTS_LARGE
	var tents: Array[Dictionary] = []
	for ts in tent_specs:
		if not pitched.is_empty():
			ts["rect"] = Rect2i(c + pitched[ts["kind"]][0], Vector2i(2, 2))
			ts["anchor"] = c + pitched[ts["kind"]][0]
		var tr: Rect2i = ts["rect"]
		for ty in range(tr.position.y, tr.end.y):
			for tx in range(tr.position.x, tr.end.x):
				_put(p, Vector2i(tx, ty), WorldGenerator.Tile.BUILDING)
		if pitched.is_empty():
			p["props"].append({"cell": ts["anchor"], "kind": "tent", "kit_handled": true})
		else:
			p["props"].append({"cell": ts["anchor"], "kind": "camp_tent", "turn": pitched[ts["kind"]][1], "x": 0.5, "z": 0.5, "kit_handled": true})
		tents.append({
			"kind": String(ts["kind"]),
			"rect": tr,
			"u": float(tr.position.x) + float(tr.size.x - 1) * 0.5,
			"v": float(tr.position.y) + float(tr.size.y - 1) * 0.5,
		})

	# 1 lootable Kit v3 treasure chest on a reachable cell beside the campfire & tent,
	# unoccluded by the tripod or tents and facing cleanly toward the camera/clearing.
	var chest_cell: Vector2i
	var chest_facing: String
	if is_small:
		if String(tents[0]["kind"]) == "tent_SE":
			chest_cell = c + Vector2i(1, -1)
			chest_facing = "S"
		else:
			chest_cell = c + Vector2i(-1, 1)
			chest_facing = "E"
	else:
		if rng.randf() < 0.5:
			chest_cell = c + Vector2i(1, -1)
			chest_facing = "S"
		else:
			chest_cell = c + Vector2i(-1, 1)
			chest_facing = "E"
	_put(p, chest_cell, WorldGenerator.Tile.BUILDING)
	p["props"].append({"cell": chest_cell, "kind": "chest", "blocks": true, "facing": chest_facing})
	p["chests"].append({"cell": chest_cell, "locked": rng.randf() < 0.35, "boss": false, "level": 1})

	# Exact enemy rosters (never weighted random) and zero bosses.
	var mlist: Array[String] = ["cutpurse", "bandit_archer"]
	if not is_small:
		mlist = ["cutpurse", "cutpurse", "bandit_archer"]
	p["monster_list"] = mlist
	p["monster_count"] = mlist.size()
	p["boss"] = ""
	if camps_wanted():
		_furnish_camp(p, c, String(tents[0]["kind"]) if is_small else "")
	p["camp_kit"] = {
		"size": "small" if is_small else "large",
		"campfire": {"cell": c},
		"tents": tents,
		"chest": {"cell": chest_cell, "facing": chest_facing},
	}


static var camps_on := -1  # 0 or 1: tests set it


## Camps with a lookout, a palisade and loot (S5-16)? --camps=0 switches it off; only in worlds of the new layout.
static func camps_wanted() -> bool:
	if camps_on >= 0:
		return camps_on == 1
	return not "--camps=0" in OS.get_cmdline_user_args() and BuildingShape.layout_version >= SettlementLayout.NEW_LOTS  # (asked anew: a save may be of an older one)


## What outlaws build and pile up round their fire: [kind, its cells from the fire, turn]. The place to come in lies in the south, and the
## ways to the chest, the tents and the fire stay open. `tent`: which one stands in a small camp, "" in a large one.
const CAMP_LARGE := [["camp_pot", [], 0.0], ["camp_palisade", [[-2, -5], [-1, -5]], 4.0], ["camp_palisade", [[0, -5], [1, -5]], -5.0], ["camp_palisade", [[-5, -1], [-5, 0]], 94.0], ["camp_palisade", [[-5, 1], [-5, 2]], 86.0],
	["camp_lookout", [[2, -4], [3, -4], [2, -3], [3, -3]], 0.0], ["camp_banner", [[-4, -3]], 34.0], ["brazier", [[4, -2]], 0.0], ["brazier", [[-3, -1]], 0.0], ["cage", [[-4, 3]], 20.0], ["crates", [[-3, 3]], 8.0], ["sacks", [[-2, 4]], 30.0], ["barrels", [[-3, 2]], 0.0],
	["camp_seat", [[0, 2], [1, 2]], -6.0], ["camp_seat", [[2, -1], [2, 0]], 84.0], ["camp_bed", [[3, 1], [4, 1]], -4.0], ["wood_pile", [[4, -1]], 90.0], ["camp_barrier", [[3, 3], [4, 3]], 38.0], ["camp_barrier", [[0, 4], [1, 4]], -8.0],
	["camp_skull", [[2, 3]], 20.0]]
const CAMP_SMALL := {
	"tent_SE": [["camp_pot", [], 0.0], ["camp_palisade", [[-1, -3], [0, -3]], 0.0], ["camp_banner", [[2, -2]], 12.0], ["crates", [[-2, 2]], 8.0], ["camp_seat", [[0, 2], [1, 2]], -6.0], ["camp_bed", [[2, 0], [3, 0]], -8.0], ["wood_pile", [[-4, 2]], 90.0], ["camp_skull", [[2, 3]], 20.0]],
	"tent_SW": [["camp_pot", [], 0.0], ["camp_palisade", [[-3, -1], [-3, 0]], 90.0], ["camp_banner", [[2, -2]], 12.0], ["crates", [[-2, 2]], 8.0], ["camp_seat", [[0, 2], [1, 2]], -6.0], ["camp_bed", [[2, 0], [3, 0]], -8.0], ["wood_pile", [[-3, 1]], 0.0], ["camp_skull", [[2, 3]], 20.0]]}
## Where the tents stand, seen from the fire: apart, each turned its own way, their mouths to the fire (the owner, 30 December). kind -> [first cell, degrees; 0 opens to the east].
const TENTS_LARGE := {"tent_SE": [Vector2i(-4, 0), -11.0], "tent_SW": [Vector2i(-2, -4), -101.0]}
const TENTS_SMALL := {"tent_SE": [Vector2i(-3, -1), -14.0], "tent_SW": [Vector2i(-1, -3), -76.0]}


func _furnish_camp(p: Dictionary, c: Vector2i, tent: String) -> void:
	for it: Array in (CAMP_LARGE if tent == "" else CAMP_SMALL[tent]):
		var cells: Array = (it[1] as Array).map(func(q: Array) -> Vector2i: return c + Vector2i(q[0], q[1]))
		var middle := Vector2.ZERO
		for q: Vector2i in cells:
			_put(p, q, WorldGenerator.Tile.BUILDING)
			middle += Vector2(q) / cells.size()
		var on: Vector2i = c if cells.is_empty() else cells.back()
		var off := Vector2.ZERO if cells.is_empty() else middle - Vector2(on)
		p["props"].append({"cell": on, "kind": it[0], "turn": it[2], "x": off.x, "z": off.y, "kit_handled": true})


## A dungeon entrance: a cave mouth in a rock outcrop, a timbered mine shaft with
## spoil heaps and crates, or a sunken tomb door ringed by graves and stones.
## The entrance cell (the centre) is walkable; stepping onto it leads below.
func _layout_entrance(p: Dictionary, rng: RandomNumberGenerator, type: String, anchored: bool = false) -> void:
	var c: Vector2i = p["center"]
	var r: int = p["radius"]
	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			var cell := c + Vector2i(x, y)
			var d := Vector2(x, y).length()
			if d > r + 0.5:
				continue
			if anchored and y < 0:
				continue  # the mountain stays behind the mouth
			_put(p, cell, WorldGenerator.Tile.ROAD if d <= r - 1.5 else WorldGenerator.Tile.GRASS)
	_put(p, c, WorldGenerator.Tile.ROAD)
	if anchored:
		_close_rock(p, c)
	match type:
		"cave":
			p["props"].append({"cell": c, "kind": "cave_mouth"})
			# Rocky outcrop behind the mouth (an anchored cave has the mountain itself).
			for x in range(-r if not anchored else 1, r + 1 if not anchored else 0):
				for y in range(-r, 0):
					if Vector2(x, y).length() <= r and rng.randf() < 0.75 and not (absi(x) <= 1 and y >= -1):
						_put(p, c + Vector2i(x, y), WorldGenerator.Tile.WALL)
		"mine":
			p["props"].append({"cell": c, "kind": "mine_entrance"})
			for i in rng.randi_range(2, 4):
				var s := c + Vector2i(rng.randi_range(-r + 1, r - 1), rng.randi_range(1, r - 1))
				if s.x != c.x:
					_prop(p, s, "crate", true)
			for x in range(-1, 2):
				if not anchored:
					_put(p, c + Vector2i(x, -1), WorldGenerator.Tile.WALL)
		"tomb":
			p["props"].append({"cell": c, "kind": "tomb_entrance"})
			var stones := clampi(r * 2, 6, 12)
			for i in stones:
				var a := TAU * i / stones
				var s := c + Vector2i(roundi(cos(a) * (r - 1)), roundi(sin(a) * (r - 1)))
				if s != c and absf(fposmod(a, TAU) - PI / 2.0) > 0.4:
					_prop(p, s, "standing_stone" if i % 2 == 0 else "grave", i % 2 == 0)


const MOUTH_HALF := 3  # cells of rock to each side of a mouth in a mountainside


## The mountain comes down to the mouth: the strip of open ground that lay between them (Mountains.is_rock is ragged, and the mouth stands
## a step out from it) becomes rock, so that no cave or mine opens in the open.
func _close_rock(p: Dictionary, c: Vector2i) -> void:
	var m := _g().mountains
	for x in range(-MOUTH_HALF, MOUTH_HALF + 1):
		var deep := 1
		while deep <= int(p["radius"]) and not m.is_rock(c + Vector2i(x, -deep)):
			deep += 1
		if deep > int(p["radius"]) and absi(x) == MOUTH_HALF:
			continue  # (the mountain ends beside it)
		for y in range(1, deep):
			_put(p, c + Vector2i(x, -y), WorldGenerator.Tile.ROCK)


const ENTRANCE_CELLS := 4  # side of the grotto's cave-mouth footprint (bog_dungeon sheet, 2x the old 2)
const CRATER_ENTRANCE_CELLS := 12  # side of the 2x expanded corrupted_oasis crater_pit footprint (12x12 cells)


## Sunken Grotto overworld entrance to the 3-floor Swamp Cave Dungeon (`bog_cave`):
## a 4x4 `bog_cave_entrance` mound (twice its old size, owner 2026-12-01) sitting behind the walkable threshold `c`, cleared of
## trees/rocks/water, with rotting plank approach walkways, flanking witch-lit braziers,
## gibbet post, rot fungi, and skull sludge on natural swamp ground.
func _layout_swamp_grotto(p: Dictionary, rng: RandomNumberGenerator) -> void:
	var c: Vector2i = p["center"]
	var r: int = p["radius"]
	var occupied: Dictionary = {}

	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			var cell := c + Vector2i(x, y)
			var d := Vector2(x, y).length()
			if d > r + 0.5:
				continue
			if BuildingShape.layout_version >= 9:  # (trodden mud before the mouth alone, the bog all round)
				var a := Vector2(x, y - 1).angle()
				var mud := Vector2(x, y - 1).length() <= 2.7 + 0.7 * sin(a * 3.0 + c.x) + 0.5 * cos(a * 5.0 - c.y) or y > 0 and absf(x + 0.6 * sin(y * 0.9)) <= 1.4  # (and the way that leads to it)
				_put(p, cell, WorldGenerator.Tile.ROAD if mud else WorldGenerator.Tile.MARSH)
				continue
			_put(p, cell, WorldGenerator.Tile.ROAD if d <= r - 1.5 else WorldGenerator.Tile.GRASS)

	# 4x4 `bog_cave_entrance` footprint immediately behind threshold `c` (facing +y / Blender -Y).
	var entrance_rect := Rect2i(c.x - 2, c.y - 4, ENTRANCE_CELLS, ENTRANCE_CELLS)
	for ey in range(entrance_rect.position.y, entrance_rect.end.y):
		for ex in range(entrance_rect.position.x, entrance_rect.end.x):
			var ec := Vector2i(ex, ey)
			_put(p, ec, WorldGenerator.Tile.BUILDING)
			occupied[ec] = true

	# Walkable threshold and muddy approach throat straight into the cave mouth.
	var throat: Dictionary = {}
	for ty in range(0, r + 1):
		for tx in range(-1, 2):
			var tc := c + Vector2i(tx, ty)
			if Vector2(tx, ty).length() <= r + 0.2:
				throat[tc] = true
				if tx == 0 or ty <= 1:
					_put(p, tc, WorldGenerator.Tile.ROAD)
	_put(p, c, WorldGenerator.Tile.ROAD)

	# Fallback prop if `bog_dungeon` sheet is not yet exported (skipped once SwampGrottoKit loads).
	p["props"].append({"cell": c, "kind": "cave_mouth", "kit_handled": true})

	var kit_props: Array[Dictionary] = []
	# Rotting plank walkways leading into the cave mouth (non-blocking, flat).
	for off: Vector2i in [Vector2i(0, 1), Vector2i(0, 2)]:
		var wc := c + off
		if not occupied.has(wc):
			kit_props.append({"cell": wc, "kind": "bog_plank_walkway", "blocks": false, "tall": false, "flat": true})

	# Flanking lit braziers, gibbet post, and dim rot fungi (blocking, outside the approach throat).
	var fixtures: Array[Array] = [
		[Vector2i(-3, 0), "bog_iron_brazier", false],
		[Vector2i(2, 0), "bog_iron_brazier", false],
		[Vector2i(3, 2), "bog_gibbet_post", true],
		[Vector2i(-3, -1), "bog_rot_fungi", false],
		[Vector2i(2, -1), "bog_rot_fungi", false],
	]
	if rng.randf() < 0.55:
		fixtures.append([Vector2i(-3, 3), "bog_stalagmite_tall", true])
	if BuildingShape.layout_version >= 9:  # (the owner, 29 December: "too much stuff right in front of entrance, unclear where entrance is": a fire on each side of the way in, nothing else)
		fixtures = [[Vector2i(-2, 1), "bog_iron_brazier", false], [Vector2i(2, 1), "bog_iron_brazier", false]]
	for f in fixtures:
		var fc := c + (f[0] as Vector2i)
		if occupied.has(fc) or throat.has(fc) or not p["cells"].has(fc):
			continue
		_put(p, fc, WorldGenerator.Tile.BUILDING)
		occupied[fc] = true
		kit_props.append({"cell": fc, "kind": String(f[1]), "blocks": true, "tall": bool(f[2]), "flat": false})

	# Non-blocking skull sludge accents around the damp clearing rim.
	for off: Vector2i in [Vector2i(-2, 0), Vector2i(2, 0), Vector2i(-2, 1), Vector2i(1, 2)]:
		var sc := c + off
		if not occupied.has(sc) and sc != c and p["cells"].has(sc) and rng.randf() < 0.7 and BuildingShape.layout_version < 9:
			kit_props.append({"cell": sc, "kind": "bog_skull_sludge", "blocks": false, "tall": false, "flat": true})

	if BuildingShape.layout_version >= 9:
		for k: Dictionary in kit_props:
			var kind: String = {"bog_iron_brazier": "brazier", "bog_gibbet_post": "cage"}.get(k["kind"], "")
			if kind != "":
				p["props"].append({"cell": k["cell"], "kind": kind, "turn": 25.0 if kind == "cage" else 0.0})
	p["swamp_grotto_kit"] = {
		"entrance": {
			"rect": entrance_rect,
			"u": float(entrance_rect.position.x) + float(entrance_rect.size.x - 1) * 0.5,
			"v": float(entrance_rect.position.y) + float(entrance_rect.size.y - 1) * 0.5,
			"kind": "bog_cave_entrance",
		},
		"props": kit_props,
	}


## Corrupted Oasis ("The Sunken Maw") desert surface sinkhole entrance to the 3-level
## `corrupted_oasis` dungeon — 2x expanded sunken dry empty-lakebed crater bowl (radius 24-26,
## feathered scorch fading smoothly into normal golden desert outside r ~29-31, ZERO buried ruins):
## - Core (r = 0..7.0): Central 12x12 gaping crimson `crater_pit` (the hole itself IS the dungeon
##   entrance) right behind walkable front portal lip `c` (`p["center"]`) at the bottom of the
##   smooth downhill crater depression (-1.65 levels).
## - Dense Corrupted Oasis Ring (r = 7.4..18.5): Nearly 360-degree dense grove of charred date palms,
##   Joshua trees, saguaros, deadwood, creeping purple vines, and outward-pointing `obsidian_fin_cyan_a/b`
##   fins tightly encircling the sinkhole, with ONE clear walkable entrance path cutting through the trees
##   directly to `c`. Zero 3D `scorched_earth_a/b` patches (continuous cracked volcanic charcoal earth is
##   rendered seamlessly by `DuneMeshView` + `dune_terrain.gdshader`).
func _layout_corrupted_oasis(p: Dictionary, rng: RandomNumberGenerator) -> void:
	var c: Vector2i = p["center"]
	var r: int = p["radius"]
	var prop_max_r: float = minf(float(r), 26.0)
	var clear_r: int = ceili(prop_max_r) + 2
	var occupied: Dictionary = {}

	# Central 12x12 gaping crimson crater pit immediately behind walkable portal lip `c` (the hole IS the entrance).
	var crater_rect := Rect2i(c.x - 6, c.y - 12, CRATER_ENTRANCE_CELLS, CRATER_ENTRANCE_CELLS)
	var crater_u := float(crater_rect.position.x) + float(crater_rect.size.x - 1) * 0.5
	var crater_v := float(crater_rect.position.y) + float(crater_rect.size.y - 1) * 0.5
	var crater_ctr := Vector2(crater_u, crater_v)
	var bowl_i := Vector2i(roundi(crater_u), roundi(crater_v))
	# Center the POI rect symmetrically around the sunken crater bowl so every bowl cell & prop stays inside.
	p["rect"] = maw_rect(c, r)

	# Organic desert sand clearing spanning the 2x sunken crater bowl & feathered transition rim.
	for y in range(-clear_r, clear_r + 1):
		for x in range(-clear_r, clear_r + 1):
			var cell := bowl_i + Vector2i(x, y)
			var dp := Vector2(cell) - crater_ctr
			var d := dp.length()
			var ang := atan2(dp.y, dp.x)
			var lobe := 1.45 * sin(ang * 5.0 + float(c.x) * 0.13) + 1.05 * cos(ang * 3.0 - float(c.y) * 0.17)
			if d <= prop_max_r + 1.5 + lobe:
				_put(p, cell, WorldGenerator.Tile.SAND)

	for cy in range(crater_rect.position.y, crater_rect.end.y):
		for cx in range(crater_rect.position.x, crater_rect.end.x):
			var ec := Vector2i(cx, cy)
			_put(p, ec, WorldGenerator.Tile.BUILDING)
			occupied[ec] = true

	# ONE clear, unmistakable entrance corridor cutting straight through the dense corrupted oasis trees
	# from the outer desert rim down to the front portal lip `c` (along +Y, i.e., SW/down-left approach).
	var entry_path: Dictionary = {}
	for ty in range(-1, 25):
		var half_w := 2 if ty < 13 else 3
		for tx in range(-half_w, half_w + 1):
			var tc := c + Vector2i(tx, ty)
			if not occupied.has(tc):
				entry_path[tc] = true
				if (Vector2(tc) - crater_ctr).length() <= float(clear_r):
					_put(p, tc, WorldGenerator.Tile.SAND)
	# Small open arrival pocket immediately around the portal lip `c` so the hero is never hidden by a trunk.
	for dy in range(-2, 3):
		for dx in range(-2, 3):
			var lc := c + Vector2i(dx, dy)
			if not occupied.has(lc) and Vector2(dx, dy).length() <= 2.4:
				entry_path[lc] = true
	_put(p, c, WorldGenerator.Tile.SAND)

	# Logical entrance marker (skipped visually by PoiManager since `crater_pit` itself is the entrance).
	p["props"].append({"cell": c, "kind": "cave_mouth", "kit_handled": true})

	var kit_props: Array[Dictionary] = []
	var prop_cells: Dictionary = {}
	var blocking_list: Array[Vector2i] = []

	var in_bowl := func(pc: Vector2i, max_dist: float = prop_max_r) -> bool:
		return (Vector2(pc) - crater_ctr).length() <= max_dist

	var near_blocking := func(pc: Vector2i, min_sep: float) -> bool:
		if min_sep <= 0.0:
			return false
		var sep2 := min_sep * min_sep
		for bc in blocking_list:
			if Vector2(pc - bc).length_squared() < sep2:
				return true
		return false

	# Standing props strictly within the 2x scorched crater bowl & feathered rim (r <= 26.0, ZERO buried ruins,
	# ZERO light-grey scorched_earth_a/b slabs — the shader renders continuous dark cracked charcoal earth!).
	var try_place := func(pc: Vector2i, kind: String, sheet: String, blocking: bool, tall: bool,
			min_sep: float = 0.0, sandstone: bool = false, keep_off_path: bool = true) -> bool:
		if occupied.has(pc) or prop_cells.has(pc) or not in_bowl.call(pc, prop_max_r):
			return false
		if pc == c:
			return false
		if (blocking or keep_off_path) and entry_path.has(pc):
			return false
		if blocking and near_blocking.call(pc, min_sep):
			return false
		if not p["cells"].has(pc):
			_put(p, pc, WorldGenerator.Tile.SAND)
		if blocking:
			_put(p, pc, WorldGenerator.Tile.BUILDING)
			occupied[pc] = true
			blocking_list.append(pc)
		prop_cells[pc] = true
		var entry := {
			"cell": pc, "kind": kind, "sheet": sheet,
			"blocks": blocking, "tall": tall, "flat": false,
		}
		if sandstone:
			entry["sandstone"] = true
		kit_props.append(entry)
		return true

	var cell_at := func(ang: float, dist: float) -> Vector2i:
		return Vector2i(roundi(crater_ctr.x + cos(ang) * dist), roundi(crater_ctr.y + sin(ang) * dist))

	# 1. 12-16 dramatic obsidian_fin_cyan_a/b fins ringing the crater rim & inner grove (r = 7.8..15.2),
	#    ALWAYS angled radially AWAY from the hole:
	#    - screen-right side (sx = dx - dy >= 0) -> obsidian_fin_cyan_a (leans up-right / away)
	#    - screen-left side  (sx = dx - dy <  0) -> obsidian_fin_cyan_b (leans up-left  / away)
	var fin_want := rng.randi_range(12, 16)
	var fin_placed := 0
	var fin_a0 := rng.randf() * TAU
	for attempt in range(fin_want * 6):
		if fin_placed >= fin_want:
			break
		var ang := fin_a0 + TAU * float(attempt) / float(fin_want) + rng.randf_range(-0.18, 0.18)
		var rr := rng.randf_range(7.8, 11.4) if fin_placed < 8 else rng.randf_range(11.6, 15.2)
		var pc: Vector2i = cell_at.call(ang, rr)
		var dp := Vector2(pc) - crater_ctr
		var sx := dp.x - dp.y
		var sy := dp.x + dp.y
		# Keep fins off the dead-center south meridian so every fin flares clearly outward left or right.
		if absf(sx) < 2.5 and sy > 0.0:
			continue
		var fk := "obsidian_fin_cyan_a" if sx >= 0.0 else "obsidian_fin_cyan_b"
		if try_place.call(pc, fk, "corrupted_oasis", true, true, 2.6):
			fin_placed += 1

	# 2. Dense corrupted oasis palm grove nearly completely surrounding the crater hole (~310 deg),
	#    parted cleanly ONLY along the single entrance path into `c`.
	var palm_kinds := ["palm_tall_a", "palm_tall_b", "palm_med", "palm_short"]

	# 2a. Inner tight oasis rim ring (r = 7.4..11.2): 22-26 charred date palms hugging the sinkhole rim.
	var inner_palm_want := rng.randi_range(22, 26)
	var inner_palms := 0
	var p_a0 := rng.randf() * TAU
	for attempt in range(inner_palm_want * 4):
		if inner_palms >= inner_palm_want:
			break
		var ang := p_a0 + TAU * float(attempt) / float(inner_palm_want) + rng.randf_range(-0.14, 0.14)
		var rr := rng.randf_range(7.4, 11.2)
		var pc: Vector2i = cell_at.call(ang, rr)
		var pk := String(palm_kinds[posmod(inner_palms + rng.randi_range(0, 1), palm_kinds.size())])
		if try_place.call(pc, pk, "desert_flora", true, true, 1.95):
			inner_palms += 1

	# 2b. Mid dense corrupted oasis belt (r = 11.0..15.8): 22-26 more charred palms creating a lush-turned-dead canopy.
	var mid_palm_want := rng.randi_range(22, 26)
	var mid_palms := 0
	var p_a1 := rng.randf() * TAU
	for attempt in range(mid_palm_want * 4):
		if mid_palms >= mid_palm_want:
			break
		var ang := p_a1 + TAU * float(attempt) / float(mid_palm_want) + rng.randf_range(-0.16, 0.16)
		var rr := rng.randf_range(11.0, 15.8)
		var pc: Vector2i = cell_at.call(ang, rr)
		var pk := String(palm_kinds[posmod(mid_palms + rng.randi_range(0, 2), palm_kinds.size())])
		if try_place.call(pc, pk, "desert_flora", true, true, 2.05):
			mid_palms += 1

	# 2c. Entrance path gateway trees flanking both sides of the clear trail (leading the eye straight to the hole!).
	for ty: int in [3, 7, 11, 15]:
		for side: int in [-1, 1]:
			var off_x: int = side * (3 if ty < 13 else 4)
			var gp := c + Vector2i(off_x, ty)
			var pk := String(palm_kinds[posmod(ty + (1 if side > 0 else 0), palm_kinds.size())])
			try_place.call(gp, pk, "desert_flora", true, true, 1.9)

	# 2d. Gnarled charred Joshua trees tucked into the mid/outer oasis grove (r = 10.5..18.5).
	var joshua_kinds := ["joshua_a", "joshua_b"]
	var josh_want := rng.randi_range(8, 11)
	var josh_placed := 0
	var j_a0 := rng.randf() * TAU
	for attempt in range(josh_want * 5):
		if josh_placed >= josh_want:
			break
		var ang := j_a0 + TAU * float(attempt) / float(josh_want) + rng.randf_range(-0.22, 0.22)
		var rr := rng.randf_range(10.5, 18.5)
		var pc: Vector2i = cell_at.call(ang, rr)
		var jk := String(joshua_kinds[josh_placed % joshua_kinds.size()])
		if try_place.call(pc, jk, "desert_flora", true, true, 2.4):
			josh_placed += 1

	# 2e. Charred saguaros & prickly pears woven through the oasis grove & fringe (r = 9.5..20.5).
	var cacti_kinds := ["saguaro_a", "saguaro_a", "prickly_pear_a", "prickly_pear_b", "prickly_pear_c"]
	var cacti_want := rng.randi_range(10, 14)
	var cacti_placed := 0
	for attempt in range(cacti_want * 5):
		if cacti_placed >= cacti_want:
			break
		var ang := rng.randf() * TAU
		var rr := rng.randf_range(9.5, 20.5)
		var pc: Vector2i = cell_at.call(ang, rr)
		var ck := String(cacti_kinds[posmod(cacti_placed + rng.randi_range(0, 1), cacti_kinds.size())])
		var is_tall := ck == "saguaro_a"
		if try_place.call(pc, ck, "desert_flora", is_tall, is_tall, 2.3 if is_tall else 0.0):
			cacti_placed += 1

	# 3. 36-46 creeping purple_vines_a/b/c tendrils climbing outward from the crater lip through the trees (r = 7.4..21.5).
	var vein_count := 9
	var vein_base := rng.randf() * TAU
	var vein_angles: Array[float] = []
	for vi in vein_count:
		vein_angles.append(vein_base + TAU * float(vi) / float(vein_count) + rng.randf_range(-0.16, 0.16))
	var vine_kinds := ["purple_vines_a", "purple_vines_b", "purple_vines_c"]
	var vine_want := rng.randi_range(36, 46)
	var vine_placed := 0
	for attempt in range(vine_want * 5):
		if vine_placed >= vine_want:
			break
		var va := vein_angles[attempt % vein_count] + rng.randf_range(-0.34, 0.34)
		var rr := rng.randf_range(7.4, 21.5)
		var pc: Vector2i = cell_at.call(va, rr)
		var vk := String(vine_kinds[posmod(vine_placed + rng.randi_range(0, 2), vine_kinds.size())])
		var vblock := (vine_placed % 6 == 0) and rr > 9.5 and rr < 18.0
		if try_place.call(pc, vk, "corrupted_oasis", vblock, false, 1.9):
			vine_placed += 1

	# 4. Deadwood logs, branches & dry charred undergrowth inside the oasis grove (r = 8.0..20.5).
	var dry_kinds := ["desert_log", "desert_branch", "shrub_twig", "shrub_straw", "dry_grass_tuft"]
	var dry_want := rng.randi_range(16, 22)
	var dry_placed := 0
	for attempt in range(dry_want * 4):
		if dry_placed >= dry_want:
			break
		var ang := rng.randf() * TAU
		var rr := rng.randf_range(8.0, 20.5)
		var pc: Vector2i = cell_at.call(ang, rr)
		var dk := String(dry_kinds[posmod(dry_placed + rng.randi_range(0, 2), dry_kinds.size())])
		if try_place.call(pc, dk, "desert_flora", false, false, 0.0):
			dry_placed += 1

	# 5. Sparse outer desert rim boulders/pebbles near the feathered edge (r = 19.0..25.5).
	var rock_kinds := [
		"rock_cluster_ochre", "rock_cluster_tan", "rock_cluster_red",
		"rock_blocks_gold", "rock_rubble_mound", "rock_pebbles", "rock_eroded",
	]
	var rock_want := rng.randi_range(8, 12)
	var rock_placed := 0
	for attempt in range(rock_want * 4):
		if rock_placed >= rock_want:
			break
		var ang := rng.randf() * TAU
		var rr := rng.randf_range(19.0, 25.5)
		var pc: Vector2i = cell_at.call(ang, rr)
		var rk := String(rock_kinds[posmod(rock_placed + rng.randi_range(0, 2), rock_kinds.size())])
		var rblock := rk != "rock_pebbles" and (rock_placed % 3 == 0)
		if try_place.call(pc, rk, "desert_flora", rblock, false, 2.4 if rblock else 0.0, true):
			rock_placed += 1

	p["corrupted_oasis_kit"] = {
		"crater": {
			"rect": crater_rect,
			"u": crater_u,
			"v": crater_v,
			"kind": "crater_pit",
		},
		"basin_radius": 22.0,
		"outer_radius": prop_max_r,
		"props": kit_props,
	}


## Washed-up coastal boat wreckage sitting on natural sandy beach, with a nearby lootable chest.
func _layout_shipwreck(p: Dictionary, rng: RandomNumberGenerator) -> void:
	var c: Vector2i = p["center"]
	p["safe"] = true
	p["wreck_kind"] = TerrainArt.BEACH_WRECK_NAMES[0 if rng.randf() < 0.5 else 1]
	_put(p, c, WorldGenerator.Tile.SAND)
	# Place 1 weathered treasure chest beside the wreck on sandy ground.
	var g := _g()
	var chest_cell := c + Vector2i(2, 0)
	var beside: Array[Vector2i] = [Vector2i(2, 0), Vector2i(-2, 0), Vector2i(0, 2), Vector2i(2, 1)]
	if BuildingShape.layout_version >= 9:  # (a wreck as long as a boat, drawn by the 3D view: nobody walks through her hull)
		chest_cell = c + Vector2i(-1, 3)
		beside = [Vector2i(-1, 3), Vector2i(2, 3), Vector2i(-2, 3), Vector2i(4, 1), Vector2i(-4, 1), Vector2i(-1, -3)]
		p["props"].append({"cell": c, "kind": "boat_wreck"})
		for cell: Vector2i in [Vector2i(-2, 0), Vector2i(-1, 0), Vector2i(0, 0), Vector2i(-2, -1), Vector2i(-1, -1), Vector2i(0, -1), Vector2i(1, 0), Vector2i(2, 1)]:
			_put(p, c + cell, WorldGenerator.Tile.BUILDING)
	for off in beside:
		var cand := c + off
		if g.continent != null and g.continent.is_beach(cand):
			chest_cell = cand
			break
	_put(p, chest_cell, WorldGenerator.Tile.SAND)
	p["props"].append({"cell": chest_cell, "kind": "chest", "blocks": true, "facing": "S"})
	p["chests"].append({"cell": chest_cell, "locked": rng.randf() < 0.35, "boss": false, "level": 1})


## An altar ringed by standing stones.
func _layout_shrine(p: Dictionary, rng: RandomNumberGenerator) -> void:
	var c: Vector2i = p["center"]
	var r: int = p["radius"]
	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			var d := Vector2(x, y).length()
			if d <= r + 0.5:
				_put(p, c + Vector2i(x, y), WorldGenerator.Tile.ROAD if d <= r - 0.5 else WorldGenerator.Tile.GRASS)
	_prop(p, c, "altar", true)
	var stones := clampi(r * 2, 4, 10)
	var offset := rng.randf() * TAU
	for i in stones:
		var a := offset + TAU * i / stones
		var s := c + Vector2i(roundi(cos(a) * r), roundi(sin(a) * r))
		if s != c and absf(fposmod(a, TAU) - PI / 2.0) > 0.3:
			_prop(p, s, "standing_stone", true)
	p["safe"] = true


## A village (SettlementLayout, roadmap 14.3): a green with a well, lanes out to the land
## round it, a tavern and a few farmsteads, strip fields. Laid out on the land itself (its site
## sampled from the world). Monsters stay away.
func _layout_village(p: Dictionary, _rng: RandomNumberGenerator, _spec: Dictionary) -> void:
	var town := SettlementTown.village(_g(), p["center"], p["id"], String(p["name"]), String(p.get("village_kind", "")))
	if town.building_named("tavern").is_empty():
		p["failed"] = true  # the land here won't take a village (a lake, a mountain)
		return
	p["town"] = town
	p["rect"] = town.clearing
	p["radius"] = town.clearing.size.x / 2
	p["buildings"] = town.buildings
	p["outbuildings"] = town.outbuildings
	p["animals"] = town.animals
	p["npc_specs"] = town.npc_specs
	p["props"].append_array(town.props)
	p["walls"] = town.wall_pieces
	p["safe"] = true
	p["natural_edge"] = true  # the cleared land fades into the wild at its edge
	if _village_cells.has(p["id"]):  # (read off the land on the worker thread that laid the village out)
		p["cells"] = _village_cells[p["id"]]
		_village_cells.erase(p["id"])
	else:
		p["cells"] = village_cells(town)


## The ground tiles a village's clearing puts down: cell -> tile (tens of milliseconds, so the
## worker that lays the village out reads them too).
static func village_cells(town: SettlementTown) -> Dictionary:
	var cells: Dictionary = {}
	for y in range(town.clearing.position.y, town.clearing.end.y):
		for x in range(town.clearing.position.x, town.clearing.end.x):
			var cell := Vector2i(x, y)
			var t := town.tile_kind(cell)
			if t >= 0:
				cells[cell] = t
	return cells


## Open ground at the foot of a mountain's cliffs in a region (where a cave or mine can
## open), or (99999, 99999) if the region has no mountain edge facing the camera.
func _mountain_foot(r: Vector2i, rng: RandomNumberGenerator, inset: int) -> Vector2i:
	var m := _g().mountains
	for i in 30:
		var q := r * region + Vector2i(rng.randi_range(inset, region - inset), rng.randi_range(inset, region - inset))
		if not m.is_rock(q):
			continue
		var c := q
		var out := false
		for s in 90:
			c += Vector2i(0, 1)  # south-west on screen: the faces the camera sees
			if not m.is_rock(c):
				out = true
				break
		if not out:
			continue
		var cell := c + Vector2i(0, 1)  # one step out, so the mouth has room in front
		if m.is_rock(cell) or cell.y >= (r.y + 1) * region - 8 or m.is_rock(cell + Vector2i(0, 1)):
			continue
		if range(2, 7).any(func(k: int) -> bool: return not m.is_rock(cell - Vector2i(0, k))):
			continue  # (only a thin rim: a tunnel wants a mountain behind it)
		return cell
	return Vector2i(99999, 99999)


## Legacy stubs (the beginner cellar dungeon was removed; Meadow Cemeteries replace it).
func beginner_region() -> Vector2i:
	return Vector2i(999999, 999999)


func beginner_poi() -> Dictionary:
	return {}
