class_name Pois
extends RefCounted
## Points of interest (data/pois.json): cemeteries, forts, camps, huts, shrines and
## villages, scattered across the world from the seed. The world is split into square
## regions; each may hold one location, whose type depends on the biome there. Every
## location rolls its own size and lays itself out procedurally:
##   cemetery - fenced yard (gate at the front), rows of graves, a stone crypt
##   fort     - square stone walls with a gate, dirt courtyard, a barracks
##   camp     - dirt clearing, central campfire, a ring of tents, palisade if large
##   hut      - a small cottage with a fenced garden
##   shrine   - an altar ringed by standing stones
##   village  - a small generated town (shops, houses, villagers) - a safe zone
##
## A location is a Dictionary: {id, type, label, name, center, radius, rect, cells
## (cell -> Tile), props ([{cell, kind}]), buildings ([...] as Town uses), monsters
## ({kind: weight}), monster_count, boss, npc_specs, town (Town or null), safe}.

const DATA_PATH := "res://data/pois.json"
const MARGIN := 3  # cleared ring around every location

var _gen_ref: WeakRef  # weak, so the generator and this don't keep each other alive
var region := 96
var _chance := 0.55
var _town_margin := 40
var _cache: Dictionary = {}  # region -> poi Dictionary (empty if none)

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
	var p := poi_in_region(region_of(cell))
	return p if not p.is_empty() and (p["rect"] as Rect2i).has_point(cell) else {}


func region_of(cell: Vector2i) -> Vector2i:
	return Vector2i(floori(float(cell.x) / region), floori(float(cell.y) / region))


## The location in a region (generated on first use), or an empty Dictionary.
func poi_in_region(r: Vector2i) -> Dictionary:
	if _cache.has(r):
		return _cache[r]
	if r.x * region >= Dungeons.BASE_X:
		return {}  # dungeon space has no surface locations
	_cache[r] = {}  # guard against re-entry while generating
	var p := _generate(r)
	_cache[r] = p
	return p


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
	return out


func _generate(r: Vector2i) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([_g().world_seed, "poi", r.x, r.y])
	if r == beginner_region():
		return _beginner(rng)
	if rng.randf() >= _chance:
		# Meadows hide more places of interest: a second chance there (its own dice, so other
		# regions are just as they were).
		var mid := r * region + Vector2i(region / 2, region / 2)
		var extra := float(data().get("meadow_extra_chance", 0.6))
		if _g().biome_at(mid) != WorldGenerator.Biome.MEADOW or _g().cell_random(mid, 41) >= extra:
			return {}
	var inset := 20
	var center := r * region + Vector2i(rng.randi_range(inset, region - inset), rng.randi_range(inset, region - inset))
	var types: Dictionary = data().get("types", {})
	var biome_key: String = WorldGenerator.BIOME_KEYS[_g().biome_at(center)]
	var type := _pick_type(types, biome_key, rng.randf())
	# A mountain in the region: caves and mines open at the foot of its cliffs.
	var anchored := false
	var foot := _mountain_foot(r, rng, inset)
	if foot.x != 99999 and rng.randf() < float(data().get("mountain_entrance_chance", 0.75)):
		center = foot
		type = "mine" if rng.randf() < 0.5 else "cave"
		anchored = true
	if type == "":
		return {}
	if type == "village":  # villages are big: keep the whole clearing inside the region
		center = r * region + Vector2i(region / 2 + rng.randi_range(-5, 5), region / 2 + rng.randi_range(-5, 5))
	var spec: Dictionary = types[type]
	var rr: Array = spec.get("radius", [4, 8])
	var radius := rng.randi_range(int(rr[0]), int(rr[1]))
	var p := {
		"id": r, "type": type, "label": spec.get("label", type.capitalize()), "center": center,
		"radius": radius, "rect": Rect2i(center - Vector2i(radius, radius), Vector2i(radius * 2 + 1, radius * 2 + 1)),
		"cells": {}, "props": [], "buildings": [], "monsters": spec.get("monsters", {}),
		"monster_count": roundi(radius * float(spec.get("monsters_per_radius", 0.0))),
		"boss": "", "npc_specs": [], "town": null, "safe": false, "anchored": anchored,
	}
	p["name"] = _name(type, rng)
	match type:
		"cemetery": _layout_cemetery(p, rng)
		"fort": _layout_fort(p, rng)
		"camp": _layout_camp(p, rng, spec)
		"hut": _layout_hut(p, rng, spec)
		"shrine": _layout_shrine(p, rng)
		"village": _layout_village(p, rng, spec)
		"cave", "mine", "tomb": _layout_entrance(p, rng, type, anchored)
		"cavern": _layout_entrance(p, rng, "cave", anchored)  # a desert cave
	# Dungeons below: a crypt under every cemetery, and the cave, mine or tomb itself.
	var dtype := String(spec.get("dungeon", "crypt" if type == "cemetery" else ""))
	if dtype != "":
		var dspec: Dictionary = (Dungeons.data()["types"] as Dictionary).get(dtype, {})
		var lv: Array = dspec.get("levels", [1, 2])
		var entrance: Vector2i = p["center"] if type != "cemetery" else (p["buildings"][0] as Dictionary)["door_front"]
		p["dungeon"] = {"type": dtype, "levels": rng.randi_range(int(lv[0]), int(lv[1])), "entrance": entrance,
			"name": "%s %s" % [p["name"], String(dspec.get("label", dtype.capitalize()))] if type == "cemetery" else String(p["name"])}
	# A cleared margin around the location (no trees or rocks), and a dirt path from its
	# front (+y) edge out to the margin, so it can always be approached.
	if type != "village":
		var inner: Rect2i = p["rect"]
		p["rect"] = inner.grow(MARGIN)
		var x := center.x
		for y in range(inner.end.y - 1, inner.end.y + MARGIN):
			var cell := Vector2i(x, y)
			var t := int(p["cells"].get(cell, -1))
			if t == -1 or t == WorldGenerator.Tile.GRASS:
				_put(p, cell, WorldGenerator.Tile.ROAD)
	# Keep clear of the home town and of quarries.
	var rect: Rect2i = p["rect"]
	if _g().town.clearing.grow(_town_margin).intersects(rect):
		return {}
	for c in [rect.position, rect.end, Vector2i(rect.position.x, rect.end.y), Vector2i(rect.end.x, rect.position.y), center]:
		if _g().is_quarry(c):
			return {}
	return p


static func _pick_type(types: Dictionary, biome_key: String, x: float) -> String:
	var total := 0.0
	for t: String in types:
		total += float((types[t]["biomes"] as Dictionary).get(biome_key, 0.0))
	if total <= 0.0:
		return ""
	var v := x * total
	for t: String in types:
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
func _layout_cemetery(p: Dictionary, rng: RandomNumberGenerator) -> void:
	var c: Vector2i = p["center"]
	var r: int = p["radius"]
	var crypt_w := 3 if r < 8 else 4
	_building(p, Vector2i(c.x - crypt_w / 2, c.y - r + 2), Vector2i(crypt_w, 3),
		{"id": "crypt", "name": "Crypt", "walls": "stone", "roof": "slate", "stories": 1, "sign": ""})
	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			var cell := c + Vector2i(x, y)
			var edge := absi(x) == r or absi(y) == r
			if edge:
				var gate := y == r and absi(x) <= 1
				if not gate:
					_prop(p, cell, "fence", true)
				continue
			if p["cells"].has(cell):
				continue
			# Graves in rows two apart, leaving a central aisle.
			if x != 0 and y % 2 == 0 and absi(x) % 2 == 1 and y > -r + 5 and rng.randf() < 0.85:
				_prop(p, cell, "grave", false)
			_put(p, cell, WorldGenerator.Tile.GRASS)
	_put(p, c + Vector2i(0, r), WorldGenerator.Tile.ROAD)


## Square stone walls with a gate on the front side, dirt courtyard, a barracks.
func _layout_fort(p: Dictionary, rng: RandomNumberGenerator) -> void:
	var c: Vector2i = p["center"]
	var r: int = p["radius"]
	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			var cell := c + Vector2i(x, y)
			var edge := absi(x) == r or absi(y) == r
			var gate := y == r and absi(x) <= 1
			if edge and not gate:
				_put(p, cell, WorldGenerator.Tile.WALL)
			else:
				_put(p, cell, WorldGenerator.Tile.ROAD)
	var bw := clampi(r - 1, 3, 7)
	_building(p, Vector2i(c.x - bw / 2, c.y - r + 2), Vector2i(bw, 3 + (1 if r >= 9 else 0)),
		{"id": "barracks", "name": "Barracks", "walls": "stone", "roof": "red", "stories": 2 if r >= 10 else 1, "sign": ""})
	# A few crates and a fire in the yard.
	for i in clampi(r / 3, 1, 4):
		var s := c + Vector2i(rng.randi_range(-r + 2, r - 2), rng.randi_range(1, r - 2))
		if int(p["cells"].get(s, -1)) == WorldGenerator.Tile.ROAD and s.x != c.x:
			_prop(p, s, "crate", true)
	_prop(p, c + Vector2i(0, r / 2), "campfire", true)


## Dirt clearing with a campfire, a ring of tents, and a palisade on big camps.
func _layout_camp(p: Dictionary, rng: RandomNumberGenerator, spec: Dictionary) -> void:
	var c: Vector2i = p["center"]
	var r: int = p["radius"]
	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			var d := Vector2(x, y).length()
			if d <= r - 0.5:
				_put(p, c + Vector2i(x, y), WorldGenerator.Tile.ROAD if d <= r - 1.5 else WorldGenerator.Tile.GRASS)
	_prop(p, c, "campfire", true)
	var tents := clampi(r - 1, 2, 8)
	var ring := maxf(2.5, r * 0.6)
	var offset := rng.randf() * TAU
	for i in tents:
		var a := offset + TAU * i / tents
		var t := c + Vector2i(roundi(cos(a) * ring), roundi(sin(a) * ring))
		if t != c and int(p["cells"].get(t, -1)) != WorldGenerator.Tile.BUILDING:
			_prop(p, t, "tent", true)
	if r >= int(spec.get("boss_min_radius", 7)):
		p["boss"] = spec.get("boss", "")
		for i in int(TAU * r):
			var a := TAU * i / int(TAU * r)
			var s := c + Vector2i(roundi(cos(a) * (r - 0.3)), roundi(sin(a) * (r - 0.3)))
			if absf(a - PI / 2.0) < 0.35:
				continue  # opening toward the front
			if not p["cells"].has(s) or int(p["cells"][s]) != WorldGenerator.Tile.BUILDING:
				_prop(p, s, "palisade", true)


## A small cottage with a fenced garden and a resident.
func _layout_hut(p: Dictionary, rng: RandomNumberGenerator, spec: Dictionary) -> void:
	var c: Vector2i = p["center"]
	var r: int = p["radius"]
	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			_put(p, c + Vector2i(x, y), WorldGenerator.Tile.GRASS)
	_building(p, c + Vector2i(-2, -2), Vector2i(3, 3),
		{"id": "house", "name": "Hut", "walls": "wood", "roof": "thatch", "stories": 1, "sign": ""})
	# Garden fence on the right side.
	for y in range(-1, 3):
		_prop(p, c + Vector2i(2, y), "fence", true)
	for x in range(0, 2):
		_prop(p, c + Vector2i(x, 3), "fence", true)
	var roles: Array = spec.get("residents", ["hermit"])
	var role: String = roles[rng.randi_range(0, roles.size() - 1)]
	var names: Array = GameData.load_json("res://data/town.json").get("names", ["Hermit"])
	var role_def: Dictionary = (GameData.load_json("res://data/town.json").get("npc_roles", {}) as Dictionary).get(role, {})
	p["npc_specs"].append({
		"role": role, "name": "%s the %s" % [names[rng.randi_range(0, names.size() - 1)], role_def.get("title", role.capitalize())],
		"body": role_def.get("body", ["clothes", "male_head1"]), "weapon": role_def.get("weapon", ""),
		"home": c + Vector2i(-1, 1), "workplace": p["name"], "wander": int(role_def.get("wander", 4)),
		"area": (p["rect"] as Rect2i),
	})
	p["safe"] = true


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


## A small generated town: a few shops, houses and villagers. Monsters stay away.
func _layout_village(p: Dictionary, rng: RandomNumberGenerator, spec: Dictionary) -> void:
	var cfg := GameData.load_json("res://data/town.json")
	# A village: a smaller square where two or three roads meet, a few houses, fields.
	# The village fills the location: houses out to its radius less a margin of fields.
	cfg["layout"] = {"radius": maxi(9, int(p["radius"]) - 5), "arms": rng.randi_range(2, 3), "main_width": 2,
		"lane_width": 2, "square_half": 4, "fields": 3}
	var house: Dictionary = (cfg.get("house", {}) as Dictionary).duplicate()
	house["count"] = rng.randi_range(3, 6)
	cfg["house"] = house
	cfg["clearing_margin"] = 4
	cfg["walls"] = false  # villages are open; only the home town is walled
	cfg.erase("farmland")
	cfg["guards"] = 1
	var shop_ids: Array = spec.get("shops", []).duplicate()
	var n: Array = spec.get("shop_count", [2, 3])
	var want := rng.randi_range(int(n[0]), int(n[1]))
	var chosen: Array = []
	while chosen.size() < want and not shop_ids.is_empty():
		chosen.append(shop_ids.pop_at(rng.randi_range(0, shop_ids.size() - 1)))
	var kept: Array = (cfg.get("buildings", []) as Array).filter(func(b: Dictionary) -> bool: return chosen.has(b["id"]))
	for b: Dictionary in cfg.get("buildings", []):
		if b["id"] == "tavern":  # every village has a tavern: placed first, a little smaller, so it always fits
			var inn := b.duplicate(true)
			inn["size"] = [9, 8]
			kept.push_front(inn)
	cfg["buildings"] = kept
	var town := Town.new(_g().world_seed, cfg, p["center"], ["village", p["id"]])
	town.town_name = p["name"]
	p["town"] = town
	p["rect"] = town.clearing
	p["radius"] = town.clearing.size.x / 2
	p["buildings"] = town.buildings
	p["outbuildings"] = town.outbuildings
	p["animals"] = town.animals
	p["npc_specs"] = town.npc_specs
	p["props"].append_array(town.props)
	p["safe"] = true
	p["natural_edge"] = true  # the cleared land is an organic shape that fades into the wild
	for y in range(town.clearing.position.y, town.clearing.end.y):
		for x in range(town.clearing.position.x, town.clearing.end.x):
			var cell := Vector2i(x, y)
			if not town.contains(cell):
				continue
			match town.kind_at(cell):
				Town.Kind.ROAD, Town.Kind.PLAZA:
					_put(p, cell, WorldGenerator.Tile.ROAD)
				Town.Kind.BUILDING, Town.Kind.PROP:
					_put(p, cell, WorldGenerator.Tile.BUILDING)
				Town.Kind.FLOOR:
					_put(p, cell, WorldGenerator.Tile.FLOOR)
				Town.Kind.GARDEN:
					_put(p, cell, WorldGenerator.Tile.TALL_GRASS)
				Town.Kind.FIELD:
					_put(p, cell, WorldGenerator.Tile.SAND)
				_:
					pass  # plain ground: drawn by the generator, fading out at the edge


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
		return cell
	return Vector2i(99999, 99999)


# --- The beginner dungeon ---------------------------------------------------------------------
# Every home town has an easy dungeon a short walk away: a cellar under an old ruin, two levels
# of rats, zombies and brittle skeletons with a Cellar Warden at the bottom (dungeons.json
# "beginner"). It takes the place of whatever location that region would have held.

const BEGINNER_DISTANCE := 150  # tiles from the town centre


## The region holding the beginner dungeon (one side of town, chosen by the seed).
func beginner_region() -> Vector2i:
	return region_of(beginner_center())


func beginner_center() -> Vector2i:
	var dirs: Array[Vector2i] = [Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)]
	var d: Vector2i = dirs[posmod(hash([_g().world_seed, "beginner"]), 4)]
	return _g().town.clearing.get_center() + d * BEGINNER_DISTANCE + Vector2i(d.y, d.x) * 12


## The beginner dungeon's location.
func beginner_poi() -> Dictionary:
	return poi_in_region(beginner_region())


func _beginner(rng: RandomNumberGenerator) -> Dictionary:
	var center := beginner_center()
	var radius := 5
	var names := ["The Old Cellars", "The Rat Warrens", "Mossgate Undercroft", "The Sunken Larder", "Old Brannoc's Cellar"]
	var p := {
		"id": region_of(center), "type": "cellar", "label": "Cellar", "center": center,
		"radius": radius, "rect": Rect2i(center - Vector2i(radius, radius), Vector2i(radius * 2 + 1, radius * 2 + 1)),
		"cells": {}, "props": [], "buildings": [], "monsters": {}, "monster_count": 0,
		"boss": "", "npc_specs": [], "town": null, "safe": false, "anchored": false, "beginner": true,
	}
	p["name"] = String(names[rng.randi_range(0, names.size() - 1)])
	# A cleared yard with a ruined wall stub, a hatch down into the cellars, and lanterns.
	for y in range(-radius, radius + 1):
		for x in range(-radius, radius + 1):
			var d := Vector2(x, y).length()
			if d <= radius + 0.5:
				_put(p, center + Vector2i(x, y), WorldGenerator.Tile.ROAD if d <= radius - 1.5 else WorldGenerator.Tile.GRASS)
	for x in range(-3, 4):
		if absi(x) > 1 and rng.randf() < 0.85:
			_put(p, center + Vector2i(x, -3), WorldGenerator.Tile.WALL)
	p["props"].append({"cell": center, "kind": "cellar_hatch"})
	_prop(p, center + Vector2i(-2, 1), "lantern", false)
	_prop(p, center + Vector2i(2, 1), "lantern", false)
	p["dungeon"] = {"type": "beginner", "levels": 2, "entrance": center, "name": String(p["name"])}
	var inner: Rect2i = p["rect"]
	p["rect"] = inner.grow(MARGIN)
	for y in range(inner.end.y - 1, inner.end.y + MARGIN):
		var cell := Vector2i(center.x, y)
		var t := int(p["cells"].get(cell, -1))
		if t == -1 or t == WorldGenerator.Tile.GRASS:
			_put(p, cell, WorldGenerator.Tile.ROAD)
	return p
