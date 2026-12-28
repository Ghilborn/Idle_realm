class_name RoofLife
extends RefCounted
## What people keep and do on a flat roof: little scenes with a purpose (an awning over a rug, a drying line, an oven with its wood), laid out
## anew for every house from its own dice, clear of the hatch, the parapet and each other. data/world3d/roofs.json says which scenes a style has
## and what stands in them; the loose things are the approved pieces of the street (st_*), in their own pictures.
## pieces() adds them to the plan of a closed house (KitHouse.put_right): they are part of its roof and go with it when it opens.

const BOOK := "res://data/world3d/roofs.json"
const SHEET := "kit4/roof_life"  # (KitHouse.find: the id is the model's own name)
const STEP := 0.25  # the places that are tried lie so far apart

static var _book := {}
static var _street := {}
static var _lock := Mutex.new()


static func book() -> Dictionary:
	_lock.lock()
	if _book.is_empty():
		_book = JSON.parse_string(FileAccess.get_file_as_string(BOOK))
	_lock.unlock()
	return _book


## The pieces of the street and the plants that stand on roofs: KitHouse melts them, so it must know their corners.
static func loose() -> Array[String]:
	var out: Array[String] = []
	for style: Variant in book().values():
		if style is Dictionary:
			var lists: Array = [style.get("at_hatch", []), style.get("at_corner", [])]
			for scene: Dictionary in style.scenes.values():
				lists.append(scene.items)
			for list: Array in lists:
				for it: Array in list:
					for id: String in (it[0] if it[0] is Array else [it[0]]):
						if (id.begins_with("st_") or id.begins_with("tr_") or id.ends_with("_half")) and not out.has(id):
							out.append(id)
	return out


## The picture array that a piece of the street is painted in, "" for the houses' own.
static func array_of(mesh: String) -> String:
	_lock.lock()
	if _street.is_empty():
		_street = JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/pieces/street.json"))
	_lock.unlock()
	var from := String((_street.get(mesh.trim_suffix("_lo").trim_suffix("_half"), {}) as Dictionary).get("array", "library"))
	return "" if from == "library" else from


## One roof while it is laid out. Lengths in cells from the north-west corner of the house, z to the south.
class Roof:
	var cells := {}  # Vector2i -> true
	var size := Vector2i.ZERO
	var from := Vector2.ZERO  # that corner, in the plan's own u and v
	var z := 0.0  # height of the deck, as the plan has it
	var gap := 0.0  # how thick the parapet is
	var taken: Array[Rect2] = []
	var middles: Array[Vector2] = []
	var tall: Array[bool] = []  # does what stands there hide what is behind it?
	var stage := Rect2()  # the raised part
	var out: Array = []
	var dice := 0
	var count := 0

	func roll(n := 1000) -> int:
		count += 1
		return posmod(hash([dice, count]), 100003) % n

	func on_deck(r: Rect2) -> bool:
		var q := r.grow(gap - 0.02)
		for c in range(floori(q.position.x), floori(q.end.x) + 1):  # (a notch of an L inside a long scene)
			if not cells.has(Vector2i(c, floori(q.position.y))) or not cells.has(Vector2i(c, floori(q.end.y))):
				return false
		for c in range(floori(q.position.y), floori(q.end.y) + 1):
			if not cells.has(Vector2i(floori(q.position.x), c)) or not cells.has(Vector2i(floori(q.end.x), c)):
				return false
		return true

	func is_clear(r: Rect2, room := 0.0) -> bool:
		return on_deck(r) and not taken.any(func(t: Rect2) -> bool: return t.grow(room).intersects(r))

	func put(mesh: String, at: Vector2, up := 0.0, turn := 0.0, big := 1.0, shift := 0.0, tone := 1.0) -> void:
		var p := {"sheet": SHEET, "id": mesh, "u": from.x + at.x - 0.5, "v": from.y + at.y - 0.5, "z": z + up * Iso3D.PX_UP, "role": "life", "turn": turn, "size": big}
		if shift != 0.0:
			p["shift"] = shift
		if tone != 1.0:
			p["tone"] = tone
		out.append(p)


## -> more pieces for the plan of a closed house, [] where its roof isn't flat or its style has no scenes.
static func pieces(view: Array) -> Array:
	var r := Roof.new()
	var style := ""
	var low := Vector2(INF, INF)
	var high := -Vector2(INF, INF)
	for p: Dictionary in view:
		if String(p.id).begins_with("flat_deck"):
			style = String(p.sheet).get_slice("roofs_flat_", 1)
			low = low.min(Vector2(p.u, p.v))
			high = high.max(Vector2(p.u, p.v))
			r.z = p.z
	if style == "" or not book().has(style):
		return []
	var b: Dictionary = book()[style]
	r.from = low
	r.size = Vector2i((high - low).round()) + Vector2i.ONE
	r.gap = b.parapet
	r.z += float(b.up) * Iso3D.PX_UP
	r.dice = hash([KitHouse._dice(view, Vector2i(low.round())), "roof"])  # (the game and the pictures of the kit know a house by nothing else alike)
	for p: Dictionary in view:
		if String(p.id).begins_with("flat_deck"):
			var c := Vector2i((Vector2(p.u, p.v) - low).round())
			r.cells[c] = true
			if p.id == "flat_deck_py_nx":  # the hatch, and room to climb out of it
				r.taken.append(Rect2(Vector2(c), Vector2(b.hatch[0], b.hatch[1])))
				r.middles.append(Vector2(c) + Vector2(0.5, 0.5))
				r.tall.append(false)
				for it: Array in b.get("at_hatch", []):
					_item(r, it, Vector2(c) + Vector2(0.5, 0.5), 0.0, 0.0)
	if b.has("bays"):
		_bays(r, view, b)
		return r.out
	var area := r.cells.size()
	var plans: Array = b.plans_small if area <= int(b.small) else b.plans
	var plan: Dictionary = plans[posmod(r.dice, plans.size())]
	var large := area >= int(b.large)  # (then it gets every kind of wall and step there is, or it stays one bare floor)
	if (plan.has("stage") or large) and mini(r.size.x, r.size.y) >= int(b.stage_from):
		_stage(r, String(plan.get("stage", "N")), b)
	for side: String in (["N", "W"] if large else [String(plan.get("divide", ""))]):
		if side != "" and mini(r.size.x, r.size.y) >= int(b.divide_from) and not (r.stage.has_area() and String(plan.get("stage", "N")) == side):
			_divide(r, side, b)
	var many := clampi(roundi(area * float(b.each)), int(b.least), int(b.most))
	var wanted: Array = plan.scenes.duplicate()
	var more: Array = b.more.duplicate()
	for i in more.size():  # (shuffled, so that nothing comes twice before everything has come once)
		var w: Array = more.pop_at(r.roll(more.size()))
		if not plan.scenes.any(func(o: Array) -> bool: return o[0] == w[0]):
			wanted.append(w)
	var k := 0
	while many > 0 and k < wanted.size() * (2 if large else 1):
		var w: Array = wanted[k % wanted.size()]
		k += 1
		if _scene(r, b.scenes[w[0]], String(w[1]), b):
			many -= 1
	for w: Array in b.get("last", []):  # (small things for the corners that are left)
		for i in maxi(1, roundi(area * float(w[2]))):
			_scene(r, b.scenes[w[0]], String(w[1]), b)
	_marks(r, view, b)
	return r.out


## Finds the best free place for a scene and puts its things there. where: "back" with its back at a far parapet, "side" at any parapet,
## "free" away from them, "stage" on the raised part (or at the back where there is none).
static func _scene(r: Roof, scene: Dictionary, where: String, b: Dictionary) -> bool:
	var best := -INF
	var spot := Rect2()
	var turned := false
	var room := float(b.room)
	var on_stage := where == "stage" and r.stage.has_area()
	for east: bool in [false, true]:
		var size := Vector2(scene.size[1], scene.size[0]) if east else Vector2(scene.size[0], scene.size[1])
		var last := Vector2(r.size) - Vector2(r.gap, r.gap) - size
		var y := r.gap
		while y <= last.y + 0.01:
			var x := r.gap
			while x <= last.x + 0.01:
				var q := Rect2(x, y, size.x, size.y)
				x += STEP
				if r.stage.has_area() and (on_stage != r.stage.encloses(q) or (not on_stage and r.stage.grow(0.1).intersects(q))):
					continue
				var luck := posmod(hash([r.dice, r.count, roundi(q.position.x * 8.0), roundi(y * 8.0), east]), 1000) / 1000.0
				var at_back := not r.on_deck(Rect2(q.position - (Vector2(STEP, 0.0) if east else Vector2(0.0, STEP)), size))
				var score := luck * 0.7
				if where == "back" or where == "stage":
					if not at_back:
						continue
				elif where == "free":
					score += 0.8 * minf(1.5, minf(minf(x - STEP, y), minf(last.x - q.position.x, last.y - y) + 0.2))
				elif where == "side":
					var edge := minf(minf(q.position.x, y), minf(last.x - q.position.x, last.y - y) + r.gap)
					if edge > r.gap + STEP:
						continue
					score += 0.6 if at_back else 0.9
				if not r.is_clear(q, room):
					continue
				var near := 4.0
				for i in r.middles.size():
					var off := q.get_center() - r.middles[i]
					near = minf(near, off.length())
					if not (r.tall[i] if off.x + off.y < 0.0 else bool(scene.get("tall", false))):
						continue
					if absf(off.x - off.y) < 2.6 and absf(off.x + off.y) < 4.2:  # (the camera looks along x = z)
						score -= 2.0
				score += near * 0.55
				if score > best:
					best = score
					spot = q
					turned = east
			y += STEP
	r.count += 1
	if best == -INF:
		return false
	r.taken.append(spot)
	r.middles.append(spot.get_center())
	r.tall.append(bool(scene.get("tall", false)))
	var up: float = float(b.stage_up) if on_stage else 0.0
	for it: Array in scene.items:
		_item(r, it, spot.get_center(), 90.0 if turned else 0.0, up)
	return true


## [model or a list of them, x, z, turn, size, up, how light]: x along the scene, z out of it, from its middle.
static func _item(r: Roof, it: Array, mid: Vector2, turn: float, up: float) -> void:
	var at := Vector2(it[1], it[2]) if turn == 0.0 else Vector2(it[2], -float(it[1]))
	var id := String(it[0][posmod(r.dice / 7 + r.middles.size(), (it[0] as Array).size())] if it[0] is Array else it[0])
	r.put(id, mid + at, up + (float(it[5]) if it.size() > 5 else 0.0), turn + (float(it[3]) if it.size() > 3 else 0.0), float(it[4]) if it.size() > 4 else 1.0, 0.0, float(it[6]) if it.size() > 6 else 1.0)


# --- a castle: stone bricks from parapet to parapet -------------------------------------------------------------------------------------------

## A castle's roof is all stone (owner, 2026-12-27: no turret, no wood, no lead): bricks in every cell inside the parapet's own. The watch has its
## things in some of the places of two or three cells into which the middle falls.
static func _bays(r: Roof, view: Array, b: Dictionary) -> void:
	var inner := {}
	var right := Vector2(-INF, 0.0)
	for p: Dictionary in view:
		var c := Vector2i((Vector2(p.u, p.v) - r.from).round())
		if p.id == "flat_deck":
			inner[c] = true
			r.put(b.bricks[posmod(c.x * 7 + c.y * 3 + (c.x * c.y) % 3, 4)], Vector2(c) + Vector2(0.5, 0.5))
		elif p.id == "flat_deck_py_px" and c.x > right.x:
			right = Vector2(c)
	var plan: Dictionary = b.plans[posmod(r.dice, (b.plans as Array).size())]
	var large := r.cells.size() >= int(b.large)
	r.taken.clear()
	r.middles.clear()
	r.tall.clear()
	if right.x >= 0.0:
		for it: Array in b.get("at_corner", []):
			_item(r, it, right + Vector2(0.5, 0.5), 0.0, 0.0)
		r.taken.append(Rect2(right, Vector2.ONE))
	var bays: Array[Rect2i] = []
	while true:
		var q := _largest(inner)
		if mini(q.size.x, q.size.y) < 2:
			break
		var y := q.position.y
		for deep: int in _parts(q.size.y, r.roll(2)):
			var x := q.position.x
			for long: int in _parts(q.size.x, r.roll(2)):
				bays.append(Rect2i(x, y, long, deep))
				x += long
			y += deep
		for cy in range(q.position.y, q.end.y):
			for cx in range(q.position.x, q.end.x):
				inner.erase(Vector2i(cx, cy))
	var many := clampi(roundi(bays.size() * float(b.share)), 1, int(b.most))
	var used: Array[Rect2i] = []
	for w: String in (b.all if large else plan.scenes):
		if many <= 0:
			break
		var scene: Dictionary = b.scenes[w]
		var best := -INF
		var spot := Rect2i()
		var turned := false
		for q in bays:
			if used.has(q):
				continue
			for east: bool in [false, true]:
				var need := Vector2(scene.size[1], scene.size[0]) if east else Vector2(scene.size[0], scene.size[1])
				if need.x > q.size.x - 0.2 or need.y > q.size.y - 0.2:
					continue
				var score := r.roll(100) / 100.0 - 0.12 * (q.size.x * q.size.y - need.x * need.y)
				for o in used:
					score += minf(3.0, Vector2(o.position).distance_to(Vector2(q.position))) * 0.25
				if score > best:
					best = score
					spot = q
					turned = east
		if best == -INF:
			continue
		used.append(spot)
		many -= 1
		for it: Array in scene.items:
			_item(r, it, Vector2(spot.position) + Vector2(spot.size) * 0.5, 90.0 if turned else 0.0, 0.0)
	for q in bays:
		r.taken.append(Rect2(q).grow(0.08))
	for w: Array in b.last:  # (beside the parapet)
		if w.size() > 3 and not large and not (w[3] as Array).has(plan.name):
			continue
		for i in maxi(1, roundi(r.cells.size() * float(w[2]))):
			_scene(r, b.scenes[w[0]], String(w[1]), b)


## A length in twos and threes, the odd ones at the ends or in the middle.
static func _parts(n: int, way: int) -> Array[int]:
	var out: Array[int] = []
	if n < 2:
		return out
	var twos: int = [0, 2, 1][n % 3]
	for i in (n - twos * 2) / 3:
		out.append(3)
	if twos == 1:
		out.insert(out.size() / 2 if out.size() % 2 == 0 else way * out.size(), 2)
	elif twos == 2:
		out.insert(0, 2)
		out.append(2)
	return out


## The largest rectangle of these cells.
static func _largest(cells: Dictionary) -> Rect2i:
	var best := Rect2i()
	for c: Vector2i in cells:
		var long := 1000
		var deep := 0
		while cells.has(c + Vector2i(0, deep)):
			var n := 0
			while n < long and cells.has(c + Vector2i(n, deep)):
				n += 1
			long = n
			deep += 1
			if long * deep > best.size.x * best.size.y and (mini(long, deep) >= 2 or best.size.x < 2):
				best = Rect2i(c, Vector2i(long, deep))
	return best


## A part of the roof lies a step higher, over a room with a higher ceiling: along the northern ("N") or the western wall ("W"), so that its edge
## is seen, and never under the hatch.
static func _stage(r: Roof, side: String, b: Dictionary) -> void:
	var from := Vector2i(ceili(float(b.hatch[0])), 0) if side == "N" else Vector2i(0, ceili(float(b.hatch[1])))
	var deep := clampi(roundi((r.size.y if side == "N" else r.size.x) * float(b.stage_share)), 2, 4)
	var to := Vector2i(r.size.x, deep) if side == "N" else Vector2i(deep, r.size.y)
	if side == "N":
		while to.x > from.x and not (r.cells.has(Vector2i(to.x - 1, 0)) and r.cells.has(Vector2i(to.x - 1, deep))):
			to.x -= 1
	else:
		while to.y > from.y and not (r.cells.has(Vector2i(0, to.y - 1)) and r.cells.has(Vector2i(deep, to.y - 1))):
			to.y -= 1
	if to.x - from.x < 2 or to.y - from.y < 2:
		return
	r.stage = Rect2(Vector2(from), Vector2(to - from))
	var m: Dictionary = b.stage
	for y in range(from.y, to.y):
		for x in range(from.x, to.x):
			var c := Vector2(x + 0.5, y + 0.5)
			r.put(m.top, c, 0.0, 0.0, 1.0, float(b.shift))
			if y == to.y - 1 and r.cells.has(Vector2i(x, y + 1)):
				r.put(m.edge, c, 0.0, 0.0)
			if x == to.x - 1 and r.cells.has(Vector2i(x + 1, y)):
				r.put(m.edge, c, 0.0, 90.0)
				if y == to.y - 1 and r.cells.has(Vector2i(x, y + 1)):
					r.put(m.corner, c)


## A low wall that parts the roof in two, from a far parapet ("N", "W") out to about its middle.
static func _divide(r: Roof, side: String, b: Dictionary) -> void:
	var along := r.size.x if side == "N" else r.size.y
	var deep := r.size.y if side == "N" else r.size.x
	var at := clampi(roundi(along * (0.42 + 0.2 * r.roll(100) / 100.0)), 3, along - 2)
	var long := maxi(2, roundi(deep * float(b.divide_share)))
	for i in long:
		var c := Vector2(at, i + 0.5) if side == "N" else Vector2(i + 0.5, at)
		if not r.cells.has(Vector2i(c + (Vector2(0.5, 0.0) if side == "N" else Vector2(0.0, 0.5)))) or not r.cells.has(Vector2i(c - (Vector2(0.5, 0.0) if side == "N" else Vector2(0.0, 0.5)))):
			long = i
			break
		r.put(b.divide.end if i == long - 1 else b.divide.wall, c, 0.0, 90.0 if side == "N" else 180.0)  # (its end shows)
	if long > 0:
		r.taken.append(Rect2(at - 0.2, 0.0, 0.4, long + 0.05) if side == "N" else Rect2(0.0, at - 0.2, long + 0.05, 0.4))


## The plaster's own story: patches where it was mended, and the worn way of the water to every spout.
static func _marks(r: Roof, view: Array, b: Dictionary) -> void:
	for i in clampi(roundi(r.cells.size() * float(b.get("patches", 0.0))), 0, 9):
		var list: Array = b.patch
		for _try in 8:
			var at := Vector2(r.roll(100), r.roll(100)) / 100.0 * Vector2(r.size)
			var q := Rect2(at - Vector2(0.75, 0.75), Vector2(1.5, 1.5))
			if r.is_clear(q, 0.0) and not r.stage.grow(0.1).intersects(q):
				r.put(list[r.roll(list.size())], at, 0.0, r.roll(4) * 90.0)
				r.taken.append(q.grow(-0.3))
				break
	if b.has("drain"):
		for p: Dictionary in view:
			if String(p.id) in ["parapet_L", "parapet_R"]:
				var turn := 90.0 if String(p.id).ends_with("R") else 0.0
				var c := Vector2(p.u, p.v) - r.from
				if KitHouse.walked(turn, c.x, c.y) == int(b.drain_at):
					r.put(b.drain, c + Vector2(0.5, 0.5), 0.0, turn)
