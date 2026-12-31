class_name TownMarket
extends RefCounted
## The market of a new city (S3-10, the owner, 30 December): stalls of five shapes and several colours all round the square, at any angle, their fronts to the
## fountain, a merchant at every one, and in the home city one under flags that the hero can rent (Stall).
##   lay(town)       once, when a town is made: the stalls -> town.market, town.props; what each stands on becomes solid
##   people(town)    the merchants and those who come to buy (their own dice: everybody else keeps name and day)
## A stall: {cell, turn (whole degrees, 0 = its front to +y), body (cells it stands on), at (places for customers; the hero stands at the last one of their own),
## rent, look (the shape: "kinds" in market.json, PieceLayer draws it), dye (colour of its cloth, "" = as painted), stand (the cell of its merchant), from (where
## they come from), lean (from the middle of that cell to where they stand, in cells)}. Under a roof nobody would see a merchant (looked at from every side), so
## there they stand beside the counter; in the open stall they stand inside.
## Numbers: data/settlement/market.json.

const BOOK := "res://data/settlement/market.json"
const PIECES := "res://data/world3d/pieces/street.json"  # (the sizes of what is drawn)
const SIDES: Array[Vector2i] = [Vector2i(0, 1), Vector2i(1, 0), Vector2i(0, -1), Vector2i(-1, 0)]
const NOBODY := Vector2i(-99999, -99999)


static var _book := GameData.load_json(BOOK)  # (both are asked thousands of times for a town, on another thread)
static var _pieces := GameData.load_json(PIECES)


static func book() -> Dictionary:
	return _book


## How many times as long the piece is that this stall is made round as market.json counts on (1.0: a stall that does not grow).
static func times(look: String) -> float:
	var grows: Dictionary = book().kinds[look].get("grows", {})
	return 1.0 if grows.is_empty() else maxf(float(grows.least), float(_pieces[grows.piece].size[2]) / float(grows.long))


## What the book says of a stall, for a piece `by` times as long.
static func kind_of(look: String, by: float) -> Dictionary:
	var kind: Dictionary = book().kinds[look]
	if not kind.has("grows") or is_equal_approx(by, 1.0):
		return kind
	var out_of := kind.duplicate(true)
	var more := by - 1.0
	for key: String in ["size", "stand"]:
		for i in (kind[key] as Array).size():
			out_of[key][i] = float(kind[key][i]) + more * float(kind.grows[key][i])
	for i in (kind.at as Array).size():
		out_of.at[i] = float(kind.at[i]) + more * float(kind.grows.at)
	return out_of


## A place of the stall's own (x along the counter, y out to the customers) on the map, from the middle of its cell.
static func out(turn: float, p: Vector2) -> Vector2:
	var a := deg_to_rad(turn)
	return Vector2(cos(a) * p.x + sin(a) * p.y, -sin(a) * p.x + cos(a) * p.y)


## The cells under a rectangle of the stall's own, `edge` wider on every side.
static func _under(c: Vector2i, turn: float, r: Rect2, edge: float) -> Array[Vector2i]:
	var list: Array[Vector2i] = []
	var wide := r.grow(edge)
	var far := ceili(maxf(wide.position.length(), wide.end.length()) + 1.0)
	var a := deg_to_rad(turn)
	for y in range(-far, far + 1):
		for x in range(-far, far + 1):
			if wide.has_point(Vector2(cos(a) * x - sin(a) * y, sin(a) * x + cos(a) * y)):
				list.append(c + Vector2i(x, y))
	return list


static func _cell_at(c: Vector2i, turn: float, p: Vector2) -> Vector2i:
	return c + Vector2i(out(turn, p).round())


## All of a stall of this kind there, or {} where it does not fit: `free` holds what is open and not kept, `taken` what others stand on.
static func _try(c: Vector2i, turn: float, look: String, open: Dictionary, taken: Dictionary, kept: Dictionary) -> Dictionary:
	var kind := kind_of(look, times(look))
	var size: Array = kind.size  # [left, back, right, front]
	var r := Rect2(size[0], size[1], float(size[2]) - float(size[0]), float(size[3]) - float(size[1]))
	var body := _under(c, turn, r, 0.3)
	for q in body:
		if not open.has(q) or taken.has(q) or kept.has(q):
			return {}
	var solid := {}
	for q in body:
		solid[q] = true
	var room := _under(c, turn, Rect2(float(size[0]) * 0.8, float(size[3]) + 0.5, (float(size[2]) - float(size[0])) * 0.8, 1.6), 0.0)
	for q in room:
		if not open.has(q) or taken.has(q):
			return {}
	var at: Array[Vector2i] = []
	for x: float in kind.at:
		for far: float in [0.7, 1.2, 1.7]:
			var q := _cell_at(c, turn, Vector2(x, float(size[3]) + far))
			if not solid.has(q) and not at.has(q):
				at.append(q)
				break
	var place := Vector2(kind.stand[0], kind.stand[1])
	var stand := _cell_at(c, turn, place)
	var from := stand
	if look == "stall_open":
		stand = c
		from = _cell_at(c, turn, Vector2(0.0, float(size[1]) - 0.9))
	elif solid.has(stand):
		body.erase(stand)  # (a corner of its rectangle where nothing stands)
	for q: Vector2i in at + [from]:
		if not open.has(q) or taken.has(q) or q != from and q == stand:
			return {}
	if at.size() < 2 or (look != "stall_open" and at.has(stand)):
		return {}
	return {"cell": c, "turn": turn, "body": body, "room": room, "at": at, "rent": false, "look": look, "dye": "", "stand": stand, "from": from, "lean": out(turn, place) - Vector2(stand - c)}


static func lay(town: SettlementTown) -> void:
	var r := town.plaza
	var well := r.get_center()
	for p: Dictionary in town.props:
		if p.kind == "fountain" and r.has_point(p.cell):
			well = p.cell
	var lanes := {}
	for st: Dictionary in town.layout.streets:
		for q: Vector2i in st.get("path", []):
			if r.has_point(q + town.origin):
				lanes[q + town.origin] = true
	var open := {}
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if town._bare(Rect2i(x, y, 1, 1)):
				open[Vector2i(x, y)] = true
	var home := town.bounds.has_point(Vector2i.ZERO)  # (its king rents a stall out)
	var can: Array[Array] = []  # [cell, turn, how well it lies]
	for c: Vector2i in open:
		var to := Vector2(well - c)
		if to.length() < 4.5 or maxi(absi(c.x - town.spawn_cell.x), absi(c.y - town.spawn_cell.y)) < 5:
			continue
		var by := Vector2i(town.stage.cell) - c if not town.stage.is_empty() else Vector2i(99, 99)
		if maxi(absi(by.x), absi(by.y)) < 5 or -by.x - by.y > 0 and -by.x - by.y < 11 and absi(by.x - by.y) < 6:  # (people listen there, and it would hide the minstrel)
			continue
		var dice := float(posmod(hash([c, town.origin, "angle"]), 1000)) / 999.0
		var s := -0.25 * absf(to.length() - float(book().ring)) + dice * 0.8 - (0.6 if lanes.has(c) else 0.0)
		if -to.x - to.y > 0.0 and -to.x - to.y < 10.0 and absf(to.x - to.y) < 5.0:  # (it would stand before the fountain)
			s -= 6.0
		can.append([c, float(roundi(rad_to_deg(atan2(to.x, to.y)) + (dice - 0.5) * 2.0 * float(book().askew))), s])
	var want := clampi(open.size() / int(book().one_per), int(book().least), int(book().most))
	var taken := {}  # what the stalls stand on
	var kept := {}  # ... and the room before and behind them
	var looks: Array = book().looks
	var first := posmod(hash([town.origin, "looks"]), looks.size())
	var missed := 0
	while town.market.size() < want and missed < looks.size():
		var own := home and town.market.is_empty()
		var look: String = "stall_hero" if own else looks[(first + town.market.size() + missed) % looks.size()]
		if town.market.filter(func(m: Dictionary) -> bool: return m.look == look).size() >= int(book().kinds[look].get("most", 99)):
			missed += 1
			continue
		var best := {}
		var most := -INF
		for o in can:
			var c: Vector2i = o[0]
			var s: float = o[2]
			if own:  # near the fountain, its front to the camera
				s = -Vector2(well - c).length() - 0.12 * absf(angle_difference(deg_to_rad(o[1]), deg_to_rad(45.0))) * 40.0 + (-50.0 if o[2] < -5.0 else 0.0)
			for m in town.market:
				s -= maxf(0.0, 6.5 - Vector2(m.cell - c).length()) * (0.9 if m.look == look else 0.35)
			if s <= most:
				continue
			var there := _try(c, o[1], look, open, taken, kept)
			if there.is_empty() or not _all_reached(town, open, taken, there):
				continue
			most = s
			best = there
		if best.is_empty():
			missed += 1
			continue
		missed = 0
		for q: Vector2i in best.body:
			taken[q] = true
		for q: Vector2i in best.room + best.at + [best.from]:
			kept[q] = true
		best.erase("room")
		if own:
			best.rent = true
		elif not book().kinds[look].get("plain", false):
			best.dye = _dye(town, look, first)
		town.market.append(best)
	for m in town.market:
		town.props.append({"cell": m.cell, "kind": "stall", "turn": m.turn, "rent": m.rent, "look": m.look, "dye": m.dye})
		for q: Vector2i in m.body:
			town.block(q)
			town.grass_props.erase(q)
			town.paved_props[q] = true



## The colour that stalls of this shape have least here, and all stalls together after that.
static func _dye(town: SettlementTown, look: String, first: int) -> String:
	var dyes: Array = book().dyes
	var best := ""
	var least := 9999
	for i in dyes.size():
		var dye: String = dyes[(first + i) % dyes.size()]
		var n := 0
		for m in town.market:
			if m.dye == dye and not m.rent and not book().kinds[m.look].get("plain", false):
				n += 10 if m.look == look else 1
		if n < least:
			least = n
			best = dye
	return best

## With one more stall there: does everybody still get to every counter, and to the minstrel?
static func _all_reached(town: SettlementTown, open: Dictionary, taken: Dictionary, one: Dictionary) -> bool:
	var body := {}
	for q: Vector2i in one.body:
		body[q] = true
	var seen := {town.spawn_cell: true}
	var next: Array[Vector2i] = [town.spawn_cell]
	while not next.is_empty():
		var c: Vector2i = next.pop_back()
		for f in SIDES:
			var n := c + f
			if open.has(n) and not taken.has(n) and not seen.has(n) and not body.has(n):
				seen[n] = true
				next.append(n)
	for m: Dictionary in town.market + [one]:
		for q: Vector2i in m.at + [m.from]:
			if not seen.has(q):
				return false
	return town.stage.is_empty() or seen.has(town.stage.from)


## The one the hero can rent, {} without one.
static func to_rent(town: SettlementTown) -> Dictionary:
	for m in town.market:
		if m.rent:
			return m
	return {}


## A name nobody else in town has, while there are any left.
static func _name(pool: Array, h: int, used: Dictionary) -> String:
	if pool.is_empty():
		return "Robin"
	for k in pool.size():
		var one := String(pool[posmod(h / 7 + k, pool.size())])
		if not used.has(one):
			used[one] = true
			return one
	return String(pool[posmod(h / 7, pool.size())])


static func people(town: SettlementTown) -> void:
	var names: Array = book().names
	var names_f: Array = book().names_f
	var sellers: Array = book().sellers
	var used := {}
	for s in town.npc_specs:  # (who has no trade to be told by should not be the second of that name in the square)
		var called := String(s.name).get_slice(" ", 0)
		if used.has(called) and s.role == "resident":
			s.name = _name(names_f if String(s.look.get("outfit", "")).contains("_f_") else names, hash([called, s.home]), used)
		used[called] = true
	for i in town.market.size():
		var m: Dictionary = town.market[i]
		var h := hash([town.seed_for_looks(), "stall", i])
		var female := posmod(h, 2) == 1 and not names_f.is_empty()
		var late := PieceLayer.own_hour(m.cell)
		var hours: Array = book().hours
		var routine := {"shift": "hours", "hours": [float(hours[0]) + late, float(hours[1]) + late], "work": [m.from], "still": true, "sleep": m.from,
			"stall": {"cell": m.stand, "from": m.from, "at": m.at, "lean": m.lean, "face": Vector2(m.stand) + out(m.turn, Vector2(0.0, 3.0))}}  # (the face as Vector2: it is no place to go)
		if m.rent:
			routine["hired"] = true  # (stands there only while the hero has wares on it)
		var house := town._house_for(m.cell, int(SettlementTown.roles_data().get("house_capacity", 2)))
		if not house.is_empty():
			routine["sleep"] = house["inside"]
		var seats := town._tavern_seats_near(m.cell)
		if not seats.is_empty():
			routine["evening_seats"] = seats
		town.npc_specs.append({"role": "stallkeeper", "name": "%s the Stallkeeper" % _name(names_f if female else names, h, used),
			"look": PeopleLook.townsperson(String(sellers[posmod(h / 13, sellers.size())]), female, h), "wander": 0, "home": m.from, "inside": routine["sleep"], "area": town.bounds,
			"routine": routine})
	var idler: Array = town.npc_specs.filter(func(s: Dictionary) -> bool: return (s.get("routine", {}) as Dictionary).has("idle"))
	if idler.is_empty() or town.market.is_empty():
		return
	for i in int(book().shoppers):  # people with a purse and time: the day goes from one stall to the next
		var h := hash([town.seed_for_looks(), "shopper", i])
		var female := posmod(h, 2) == 0 and not names_f.is_empty()
		var home: Dictionary = town._house_for(town.market[i % town.market.size()].cell, int(SettlementTown.roles_data().get("house_capacity", 2)))
		var at: Vector2i = home["inside"] if not home.is_empty() else idler[0].home
		var routine: Dictionary = (idler[0].routine as Dictionary).duplicate()
		routine["inside"] = at
		routine["browse_share"] = float(book().shopper_share)
		routine["shop_until"] = float(book().hours[1]) - 0.5
		town.npc_specs.append({"role": "resident", "name": _name(names_f if female else names, h, used), "look": PeopleLook.townsperson("resident", female, h),
			"wander": idler[0].wander, "home": at, "inside": at, "area": town.bounds, "routine": routine})
