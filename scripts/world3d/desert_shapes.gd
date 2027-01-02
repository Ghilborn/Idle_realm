class_name DesertShapes
extends RefCounted
## What makes a clay house a house of the desert (docs/plans/world_rebuild, S5-30): lattice before upper windows, shades of striped linen, rugs and
## reed on the walls, painted doors, horns on the roof's corners, a dome or a vault up there, a walled court before the door.
## The houses stay the approved ones: this only adds to them. Models: tools/world3d/kit/desert_kit.py; shares: data/world3d/desert_shapes.json.
##
##   lay(town)         once, when a town is made: which house has a court or goods outside (they need room; their cells become solid) -> b.desert
##   scenes(b)         what its roof gets before everything else (RoofLife)
##   dress(view, b)    the closed house with all of it: KitHouse asks this on its thread
##
## --desertshapes=0 switches it off.

const BOOK := "res://data/world3d/desert_shapes.json"
const YARD := "desert_yard"  # KitHouse.find: what stands on the ground outside, it stays when the house opens
const GATE_FACE := 0.14  # the gate's front, from its middle, less the wall's own (desert_kit.py)
const FIRST: Array[String] = ["painted", "shade", "lamp", "crest", "lattice", "niche", "reed", "rug"]  # who chooses his place before whom
const UP_WINDOW := -0.27  # so much lower than on the ground floor the windows of an upper one lie in their wall

static var on := -1  # 0 or 1 once it is known; tests set it
static var _book := {}


static func wanted() -> bool:
	if on < 0:
		on = int(not "--desertshapes=0" in OS.get_cmdline_user_args() and SetCatalogue.in_towns())
	return on == 1


static func book() -> Dictionary:
	if _book.is_empty():
		_book = JSON.parse_string(FileAccess.get_file_as_string(BOOK))
	return _book


## A house of the kit, also when its rooms are a finished set. Not the hero's own homes: they are made one by one.
static func wears(b: Dictionary) -> bool:
	if DesertShell.wears(b):
		return wears(DesertShell.coat(b))
	if not wanted() or not b.has("door_front") or (HouseShapes.book().never as Array).any(func(s: String) -> bool: return String(b.type).begins_with(s)):
		return false
	if not bool(book().trades) and not _trade(b).is_empty():  # (homes only)
		return false
	if b.has("set") and not bool(SetCatalogue.info(String(b.set)).get("kit", false)):
		return false
	return (book().wall as Dictionary).has(KitHouse.style_of(b)) and DesertCity.is_house(b)


## What its walls can wear: {} for all of it.
static func _wall(b: Dictionary) -> Dictionary:
	return book().wall[KitHouse.style_of(b)]


## What this kind of house always wears (S5-34), {} for a home.
static func _trade(b: Dictionary) -> Dictionary:
	return (book().types as Dictionary).get(String(b.get("type", "")), {})


## The dice of a house for one question: 0 to 1.
static func _roll(b: Dictionary, what: String) -> float:
	return float(posmod(hash([int(b.get("sid", 0)), int(b.get("vseed", 0)), "desert", what]), 100003)) / 100003.0


# --- a court, goods outside: they need room ------------------------------------------------------------------------------------------------

static func lay(town: SettlementTown) -> void:
	if not wanted():
		return
	var ways := {}
	for b: Dictionary in town.buildings:
		b.erase("desert")
		if b.has("door_front"):
			for c in SettlementLayout.way_to_door(b.door_front, b.door_front - b.door):
				ways[c] = true
	for own: Dictionary in town.buildings:
		var b := DesertShell.coat(own) if DesertShell.wears(own) else own
		var clay := wears(b) and not _wall(b).has("kinds")  # (goods stand on the ground: any wall will do)
		if not clay and not (wears(b) and _trade(b).has("ware")):
			continue
		var h := _look(b)
		var has := {}
		if clay and _roll(b, "court") < float(book().share.court):
			var one := _court(town, h)
			if not one.is_empty():
				has["court"] = one
		if _trade(b).has("ware"):
			var one := _ware(town, h, ways, has.get("court", {}).get("cells", []))
			if not one.is_empty():
				has["ware"] = one
		if has.is_empty():
			continue
		own["desert"] = has
		for one: Dictionary in has.values():
			for c: Vector2i in one.cells + one.get("bare", []):
				if town.planting != null and town.plant_at(c) != 0:
					town.planting.codes[town.layout.idx(c - town.origin)] = SettlementPlanting.EMPTY
			for c: Vector2i in one.cells:
				town.block(c)


static func _look(b: Dictionary) -> HouseShapes.Look:
	var h := HouseShapes.Look.new()
	var style := KitHouse.style_of(b)
	h.b = b
	KitHouse._plan_lock.lock()
	h.storeys = int(BuildingKit.look(b).storeys)
	var full := BuildingKit.assemble(b, {"mode": "full", "roofs": KitHouse.planner(style)})
	var shops: Array = BuildingKit.cfg().get("shop_types", [])
	var boards: Dictionary = BuildingKit.k4_cfg().get("signs3d", {})
	KitHouse._plan_lock.unlock()
	h.dice = hash([int(b.get("sid", 0)), int(b.get("vseed", 0)), "desert"])
	h.view = KitHouse.put_right(full, b.type, shops, KitHouse._dice(full, (b.rect as Rect2i).position), boards)
	for c in BuildingShape.cells(BuildingShape.parts_of(b)):
		h.cells[c] = true
	HouseShapes._read(h)
	return h


## Before the door: a wall three cells out with a gate in it, as wide as book().court says, where all of it is open ground.
static func _court(town: SettlementTown, h: HouseShapes.Look) -> Dictionary:
	var many: Dictionary = book().court
	if not (many["for"] as Array).has(String(h.b.type)):
		return {}
	for w in h.walls:
		if not w.door or h.hung.any(func(q: Array) -> bool: return q[0] == w.f and HouseShapes._beside(q, w.at, 1.2)):
			continue
		for seat: int in ([-1, 1] if _roll(h.b, "seat") < 0.5 else [1, -1]):
			var from := mini(seat * int(many.seat), -seat * int(many.oven))
			var to := maxi(seat * int(many.seat), -seat * int(many.oven))
			var way := Vector2i(HouseShapes.SIDES[w.f])
			var along := Vector2i(HouseShapes._along(w.f))
			var solid: Array = []
			var bare: Array = []
			var good := true
			for a in range(from, to + 1):
				good = good and h.walls.any(func(o: Dictionary) -> bool: return o.f == w.f and o.out == w.out + along * a)
				for d in int(many.deep) + 1:
					var c: Vector2i = w.out + along * a + way * d
					if not HouseShapes.walks(town, c) or d < int(many.deep) and (town.is_street(c) or town.props.any(func(p: Dictionary) -> bool: return p.cell == c)):
						good = false
					if d < int(many.deep):  # (its walls, the seat at one side of the door and the oven at the other)
						(solid if a != 0 else bare).append(c)
			if good:
				return {"f": w.f, "at": w.at, "cells": solid, "bare": bare, "from": from, "to": to, "seat": seat}
	return {}


## What a trade puts out (S5-34): two cells at a wall that is seen, the nearest to the door that leave the street two cells wide and every way open.
static func _ware(town: SettlementTown, h: HouseShapes.Look, ways: Dictionary, court: Array) -> Dictionary:
	var best := {}
	var most := -INF
	var door := h.walls.filter(func(w: Dictionary) -> bool: return w.door)
	for w in h.walls:
		var way := Vector2i(HouseShapes.SIDES[w.f])
		var along := Vector2i(HouseShapes._along(w.f))
		var next := h.walls.filter(func(o: Dictionary) -> bool: return o.f == w.f and o.cell == w.cell + along)
		if next.is_empty() or w.door or next[0].door:
			continue
		var cells := [w.out, w.out + along]
		var windows := 0
		var good := true
		for o: Dictionary in [w, next[0]]:
			windows += int(String(o.row.id).contains("window"))
			good = good and not ways.has(o.out) and not court.has(o.out) and not town.props.any(func(p: Dictionary) -> bool: return p.cell == o.out) \
					and not h.hung.any(func(q: Array) -> bool: return q[0] == w.f and HouseShapes._beside(q, o.at, 0.9))
			for d in 3:
				good = good and HouseShapes.walks(town, o.out + way * d)
		if not good or HouseShapes._hides_door(town, w.at + Vector2(along) * 0.5 + Vector2(0.5, 0.5), way, along, Vector2(1.0, 1.0)) or not HouseShapes._stays_open(town, cells):
			continue
		var far := 9.0
		for o: Dictionary in door:
			far = minf(far, (w.at + Vector2(along) * 0.5).distance_to(o.at) + (0.0 if o.f == w.f else 4.0))
		var score := -far - 0.6 * windows
		if score > most:
			most = score
			best = {"f": w.f, "at": w.at, "cells": cells}
	return best


# --- on the house ---------------------------------------------------------------------------------------------------------------------

## Scenes for the roof (roofs.json) that come before all others: [name, where].
static func scenes(b: Dictionary) -> Array:
	if not wears(b):
		return []
	var trade := _trade(b)
	if trade.has("roof"):
		return trade.roof
	var area := BuildingShape.cells(BuildingShape.parts_of(b)).size()
	if area < int(book().roof_least):
		return []
	var share: Dictionary = book().share
	var r := _roll(b, "roof")
	return [["dome", "back"]] if r < float(share.dome) else ([["vault", "back"]] if r < float(share.dome) + float(share.vault) else [])


static func _at(p: Dictionary) -> Vector2:
	return Vector2(p.u, p.v)


## `mesh` where this wall piece stands, `side` along the wall from its middle, `up` over its foot, `out` from the wall.
static func _on(p: Dictionary, f: String, mesh: String, side := 0.0, up := 0.0, out := 0.0) -> Dictionary:
	var at: Vector2 = _at(p) + HouseShapes._along(f) * side * (1.0 if f == "L" else -1.0) + HouseShapes.SIDES[f] * out
	return {"sheet": RoofLife.SHEET, "id": mesh, "u": at.x, "v": at.y, "z": float(p.z) + up * Iso3D.PX_UP, "role": "life", "turn": 90.0 if f == "R" else 0.0}


## What stands before a wall, `side` along it (the way of _along) and `out` from it.
static func _yard(from: Vector2, f: String, mesh: String, side: float, out: float, turn := 0.0, big := 1.0) -> Dictionary:
	var at: Vector2 = from + HouseShapes._along(f) * side + HouseShapes.SIDES[f] * out
	return {"sheet": YARD, "id": mesh, "u": at.x, "v": at.y, "z": 0.0, "role": "life", "turn": turn + (90.0 if f == "R" else 0.0), "size": big}


static func dress(view: Array, b: Dictionary) -> Array:
	if not wears(b):
		return view
	var has: Dictionary = b.get("desert", {})
	var out: Array = []
	var add: Array = []
	var court: Dictionary = has.get("court", {})
	var linen := String(_trade(b).get("porch", _trade(b).get("shade", ["r", "a", "b", "r", "c"][int(_roll(b, "porch") * 4.99)])))
	for p: Dictionary in view:
		var id := String(p.id)
		if id.begins_with("porch_long") and (id.ends_with("_L") or id.ends_with("_R")):  # (slates on a porch belong to a wetter land)
			var n := int(id.trim_prefix("porch_long").left(1))
			add.append(_on(p, id.right(1), "ds_porch%d_%s" % [n, linen], 0.0 if id.ends_with("_L") else 1.0 - n))
			continue
		if id in ["lean_roof_L", "lean_roof_R", "lean_to2_L", "lean_to2_R", "lean_to3_L", "lean_to3_R"]:
			var n := maxi(1, int(id.trim_prefix("lean_to").left(1)))
			add.append(_on(p, id.right(1), "ds_lean%d" % n, 0.0 if id.ends_with("_L") else 1.0 - n))
			continue
		if id in ["porch_roof_L", "porch_roof_R"]:
			add.append(_on(p, id.right(1), "ds_shade_" + ("a" if linen == "r" else linen)))
			continue
		if not court.is_empty() and p.role == "wall" and float(p.z) < 1.0 and id == "wall_window_" + court.f and _meets(_at(p), court):  # (its wall meets the house there)
			p = p.duplicate()
			p.id = "wall_plain_" + court.f
		out.append(p)
	if not court.is_empty():
		_walls_of(court, b, add)
	var ware: Dictionary = has.get("ware", {})
	if not ware.is_empty():
		var goods: Variant = _trade(b).ware
		if goods is Array and goods[0] is String:
			goods = goods[int(_roll(b, "goods") * goods.size())]
		if goods is String:
			add.append(_yard(ware.at, ware.f, goods, 0.5, 0.0))
		else:
			for it: Array in goods:  # [piece, along the wall from the middle, out from it, degrees, size, how high it stands]
				add.append(_yard(ware.at, ware.f, it[0], 0.5 + float(it[1]), float(it[2]), float(it[3]), float(it[4])).merged({"z": (float(it[5]) if it.size() > 5 else 0.0) * Iso3D.PX_UP}, true))
		var over := String(_trade(b).get("shade", ["a", "b", "c"][int(_roll(b, "ware") * 2.99)]))
		add.append(_on({"u": ware.at.x, "v": ware.at.y, "z": 0.0}, ware.f, "ds_shade_" + over, 0.5 if ware.f == "L" else -0.5))
	_small(view, b, court, add)
	return out + add


## Is this the place of the house's wall where a side of the court meets it?
static func _meets(at: Vector2, court: Dictionary) -> bool:
	return absf((at - court.at).dot(HouseShapes.SIDES[court.f])) < 0.1 and roundi((at - court.at).dot(HouseShapes._along(court.f))) in [int(court.from), int(court.to)]


static func _walls_of(court: Dictionary, b: Dictionary, add: Array) -> void:
	var f: String = court.f
	var at: Vector2 = court.at
	var many: Dictionary = book().court
	var far := float(many.deep) - 0.5
	for a in range(int(court.from), int(court.to)):
		if a != -1 and a != 0:
			add.append(_yard(at, f, "ds_court", a + 0.5, far))
	for a: int in [court.from, court.to]:
		add.append(_yard(at, f, "ds_court_pier", a, far))
		for d in range(1, int(many.deep)):
			add.append(_yard(at, f, "ds_court", a, d, 90.0))
		add.append(_yard(at, f, "ds_court_end", a, 0.0, 90.0))
	add.append(_yard(at, f, "ds_court_gate", 0.0, far))
	add.append(_yard(at, f, "ds_lamp", 0.79, far + GATE_FACE).merged({"glow": 0.6, "z": -0.62 * Iso3D.PX_UP}, true))
	var k := int(_roll(b, "seat") * 997.0)
	var seat := float(court.seat)
	var mid := seat * (float(many.seat) - 1.45)
	var hot := -seat * (float(many.oven) - 0.86)
	var abc: String = ["a", "b", "c"][k % 3]
	add.append_array([_yard(at, f, "adobe_awning_" + abc, mid, 1.12, 0.0, 0.84), _yard(at, f, "adobe_rug_" + ["a", "b"][k % 2], mid, 1.2, 0.0, 0.9), _yard(at, f, "adobe_cushions", mid, 1.2, 0.0, 0.95),
		_yard(at, f, "adobe_oven", hot, 0.95), _yard(at, f, "adobe_jar", hot * 1.3, 1.85, 40.0, 0.9), _yard(at, f, "adobe_pot", seat, 2.05, 20.0, 1.0)])


## The small things: three to five kinds of them, no two of the same place.
static func _small(view: Array, b: Dictionary, court: Dictionary, add: Array) -> void:
	var door := {}
	var spots := {"lattice": [], "rug": [], "niche": [], "reed": []}
	var hung := view.filter(func(p: Dictionary) -> bool: return (p.role in ["addon", "sign", "dressing"] or String(p.id).begins_with("shop_") or String(p.id).begins_with("balcony")) and float(p.z) < 200.0)
	var many := {"L": 0, "R": 0}
	for p: Dictionary in view:
		var id := String(p.id)
		var f := id.right(1)
		if p.role != "wall" and p.role != "door" or not (id.ends_with("_L") or id.ends_with("_R")):
			continue
		var low := float(p.z) < 1.0
		if low and (p.role == "door" or id.contains("door")):
			door = p
			continue
		if low and b.has("desert") and b.desert.has("ware") and f == b.desert.ware.f and absf((_at(p) - b.desert.ware.at).dot(HouseShapes._along(f)) - 0.5) < 1.1 and absf((_at(p) - b.desert.ware.at).dot(HouseShapes.SIDES[f])) < 0.1:
			continue
		if not court.is_empty() and low and f == court.f and _meets(_at(p), court):
			continue
		if hung.any(func(o: Dictionary) -> bool: return _at(o).distance_to(_at(p)) < (1.2 if low else 0.6) and absf(float(o.z) - float(p.z)) < 60.0):
			continue
		many[f] += 1
		if id.begins_with("upper_window"):
			spots.lattice.append(p)
		elif id.contains("_plain"):
			spots.rug.append(p)
			if low:
				spots.niche.append(p)
		elif low and id.begins_with("wall_window"):
			spots.reed.append(p)
	if spots.reed.is_empty():
		spots.reed = spots.lattice.duplicate()
	var can: Array = []
	var bare := not door.is_empty() and not hung.any(func(o: Dictionary) -> bool: return _at(o).distance_to(_at(door)) < 1.3)
	if not door.is_empty():
		can.append("painted")
		can.append("lamp")
		if bare:
			can.append("shade")
		if view.any(func(p: Dictionary) -> bool: return String(p.id) == "parapet_" + String(door.id).right(1) and _at(p).distance_to(_at(door)) < 0.1):
			can.append("crest")
	for what: String in spots:
		if not (spots[what] as Array).is_empty():
			can.append(what)
	var wall := _wall(b)
	if wall.has("kinds"):
		can = can.filter(func(what: String) -> bool: return (wall.kinds as Array).has(what))
	can.sort_custom(func(x: String, y: String) -> bool: return _roll(b, x) < _roll(b, y))
	var want := int(book().least) + int(_roll(b, "many") * (int(book().most) - int(book().least) + 0.999))
	if can.has("lattice"):  # (a house of two storeys always has one: nothing else says desert from so far)
		can.erase("lattice")
		can.push_front("lattice")
	var trade := _trade(b)
	var must: Array = (trade.get("kinds", []) as Array).filter(func(what: String) -> bool: return can.has(what))
	can = must + can.filter(func(what: String) -> bool: return not must.has(what))
	want = maxi(want, must.size())
	var used: Array = []
	var k := int(_roll(b, "colour") * 997.0)
	can = can.slice(0, want)
	can.sort_custom(func(x: String, y: String) -> bool: return FIRST.find(x) < FIRST.find(y))
	for what: String in can:
		if spots.has(what):
			var list: Array = spots[what]
			list.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return _place(b, x) < _place(b, y))
			var n := 0
			for p: Dictionary in list:
				var f := String(p.id).right(1)
				var up := 0.0 if float(p.z) < 1.0 else UP_WINDOW
				if n >= int(trade.get("rugs", book().many[what]) if what == "rug" else book().many[what]) or used.any(func(q: Vector3) -> bool: return q.distance_to(Vector3(p.u, p.v, float(p.z) / 40.0)) < (2.1 if what == "lattice" else 1.1)):
					continue
				if what == "rug" and up != 0.0 and view.any(func(q: Dictionary) -> bool: return String(q.id).begins_with("wall_door") and _at(q).distance_to(_at(p)) < 0.1):
					up += 0.12
				used.append(Vector3(p.u, p.v, float(p.z) / 40.0))
				add.append(_on(p, f, {"lattice": "ds_lattice", "rug": ["ds_rug_a", "ds_rug_b"][(k + n) % 2], "niche": "ds_niche", "reed": "ds_reed"}[what], 0.0, up if what != "lattice" else 0.0, float(wall.get("reed_out", 0.0)) if what == "reed" else 0.0))
				n += 1
			continue
		var f := String(door.id).right(1)
		match what:
			"painted":
				add.append(_on(door, f, "ds_painted"))
			"shade":
				add.append(_on(door, f, "ds_shade_" + String(trade.get("shade", ["a", "b", "c"][k % 3]))))
			"lamp":
				for s: float in [-0.86, 0.86]:
					if view.any(func(p: Dictionary) -> bool: return String(p.id).begins_with("wall_plain") and _at(p).distance_to(_at(_on(door, f, "", signf(s)))) < 0.1):
						add.append(_on(door, f, "ds_lamp", s).merged({"glow": 0.5}))
						break
			"crest":
				for p: Dictionary in view:
					if String(p.id) == "parapet_" + f and _at(p).distance_to(_at(door)) < 0.1:
						add.append(_on(p, f, "ds_crest", 0.0, -0.05))
	if wall.has("kinds"):
		return
	if bool(trade.get("horns", false)) or can.size() < int(book().least) or _roll(b, "horns") < float(book().share.horns):
		for p: Dictionary in view:
			if String(p.id).begins_with("pier_"):
				var q := _on(p, "L", "ds_horn", 0.0, -0.05)
				q.turn = float(KitHouse.find(p.sheet, p.id).turn)
				add.append(q)


static func _place(b: Dictionary, p: Dictionary) -> float:
	return _roll(b, "%s %s" % [_at(p) - Vector2((b.rect as Rect2i).position), p.z])
