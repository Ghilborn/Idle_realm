class_name MinedHollows
extends RefCounted
## World rebuild S5-07: the hollow a mined rock leaves in the mountain's own stone. A rock's units left (ResourceNodes) say how deep it is; it
## closes again when the rock has grown back. Nothing of the game changes: the rock stays solid and the same rocks can be mined.
## The camera never turns, so the broken rock with its lip, its dark inside and its spill is a picture of a real form (hollow_sheet.py): how it
## looks, how open and how deep it lies, its colour. The material of the rocks that are dug into shows it instead of their skin, lit by the same
## light (rock_kit.gdshader with HOLLOW); what spills out lies on a sheet over the ground (CARD). Where no wall stands near the digger, the ground
## itself is broken open.
## Approved by the owner on 2027-01-01 ("Mined hollows approved as is"). --hollows=0: without them; --hollowshow=CELLS:SHARE or CELLS:SHARE:SECS: the hero digs so many rocks here (-1: one where no wall stands near).

const BLOW := 1.15  # seconds of --hollowshow for each blow
const MOST := 12  # hollows in the picture
const FILE := "res://data/world3d/hollows.json"

static var on := -1
static var _cfg := {}


class Hollow:
	var cell: Vector2i
	var foot: Vector3  # of the face it was dug into, or the middle of the far side of a pit
	var size := 1.0
	var row := 0  # of the sheet: 0, 1 in a wall, 2 in the ground
	var turn := 1.0  # -1: mirrored
	var before := 0.0  # so far towards the camera, and away from her, rock belongs to it
	var behind := 0.0
	var state := -1  # as it is drawn: 0, 1, 2
	var goal := 0
	var wait := 0.0
	var try := {}  # while its place is still looked for
	var cells: Array[Vector2i] = []  # the rocks that were mined into it


var mountains: Mountains3D
var all := {}  # cell -> Hollow, or null where no rock is near enough to be dug into
var moved := false  # since the mountain was drawn
var _look := 0.0
var _late := 0.0
var _show := {}


static func wanted() -> bool:
	if on < 0:
		on = int(not "--hollows=0" in OS.get_cmdline_user_args())
	return on == 1 and Mountains3D.wanted()


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _cfg


func _init(the_mountains: Mountains3D) -> void:
	mountains = the_mountains
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hollowshow="):
			var p := a.trim_prefix("--hollowshow=").split(":")
			_show = {"cells": int(p[0]), "share": float(p[1]) if p.size() > 1 else 1.0, "secs": float(p[2]) if p.size() > 2 else 0.0, "time": 0.0}


## How much of a rock has been taken out, 0 to 1.
static func taken(nodes: ResourceNodes, cell: Vector2i, now: float) -> float:
	if not nodes._state.has(cell):
		return 0.0
	var full := nodes.initial_units(cell)
	return 1.0 - float(nodes.units_left(cell, now)) / full if full > 0 else 0.0


static func state_of(share: float) -> int:
	var at: Array = cfg().states
	return -1 if share <= 0.0 else (0 if share < float(at[0]) else (1 if share < float(at[1]) else 2))


func step(delta: float) -> void:
	_late -= delta
	if _late <= 0.0 and not all.is_empty():  # (the ground under a spill may have been made later than the spill)
		_late = 1.5
		moved = true
	_look -= delta
	if _look <= 0.0:
		_look = 0.2
		look()
	if not _show.is_empty():
		_demo(delta)
	var until := Time.get_ticks_usec() + int(cfg().budget)
	for h: Hollow in hollows():
		while not h.try.is_empty() and Time.get_ticks_usec() < until:
			_fit(h)
		if h.state == h.goal or not h.try.is_empty():
			continue
		if h.goal > h.state:
			h.state = h.goal
			_puff(h)
			moved = true
			continue
		h.wait += delta
		if h.wait > float(cfg().closes):
			h.wait = 0.0
			h.state -= 1
			moved = true
			if h.state < 0:
				for c in h.cells:
					all.erase(c)


## What has been mined, and what has grown back.
func look() -> void:
	var nodes := mountains.world.resources
	if nodes == null:
		return
	var now := nodes.last_now
	if mountains.view != null and mountains.view.hero != null:
		now = maxf(now, mountains.view.hero.clock)
	for cell: Vector2i in nodes._state:
		if all.has(cell) or mountains.world.generator.tile_at(cell) != WorldGenerator.Tile.ROCK or Dungeons.is_dungeon(cell):
			continue
		if not mountains._chunks.get(mountains.world.cell_to_chunk(cell)) is Array:
			continue  # (not drawn now)
		if taken(nodes, cell, now) > 0.0:
			all[cell] = _joined(cell)
			if all[cell] == null:
				all[cell] = make(cell)
	for cell: Vector2i in all.keys():
		var h: Hollow = all[cell]
		if h == null:
			if taken(nodes, cell, now) <= 0.0:
				all.erase(cell)
		elif h.cell == cell:
			var sum := 0.0
			for c in h.cells:
				sum += taken(nodes, c, now)
			h.goal = state_of(sum)


## What is mined close beside a hollow goes into the same one.
func _joined(cell: Vector2i) -> Hollow:
	for h: Hollow in hollows():
		if Vector2(cell - h.cell).length() < float(cfg().apart):
			h.cells.append(cell)
			return h
	return null


func hollows() -> Array:
	return all.keys().filter(func(c: Vector2i) -> bool: return all[c] != null and all[c].cell == c).map(func(c: Vector2i) -> Hollow: return all[c])


## Stone breaks out: a little of the dust that his feet throw up, in the colour of the stone.
func _puff(h: Hollow) -> void:
	if mountains.view == null or mountains.view.hero == null or Vector2(mountains.view.hero.cell - h.cell).length() > 3.0:
		return
	for l: Variant in mountains.view.layers:
		if l is HeroFx and l.puffs != null:
			var side := Mountains3D.ACROSS
			for k: Vector2 in [Vector2(-0.45, 0.05), Vector2(0.05, 0.40), Vector2(0.50, 0.15)]:  # (to the side, before the wall)
				l._dust(Vector2(h.foot.x, h.foot.z) + Mountains3D.NEAR * k.y + side * k.x * h.size, Mountains3D.NEAR + side * k.x, cfg().dust, 0.55 + absf(k.x) * 0.5)


func forget(chunk: Vector2i) -> void:
	for cell: Vector2i in all.keys():
		if all.has(cell) and mountains.world.cell_to_chunk(cell) == chunk:
			for c: Vector2i in (all[cell].cells if all[cell] != null else [cell]):
				all.erase(c)
			moved = true


## The hollow that digging at a cell makes: in the first rock before whoever digs there, or in the ground where none stands near enough.
## Null: nobody would see it (he digs behind the mountain).
func make(cell: Vector2i) -> Hollow:
	var gen := mountains.world.generator
	var best := {}
	var open := false
	for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, -1), Vector2i(-1, 1)]:
		if not gen.is_walkable(cell + d):
			continue
		open = true
		var hit := first_rock(Vector2(cell + d) + Vector2(0.5, 0.5), -Vector2(d).normalized() if d.x + d.y > 0 else -Mountains3D.NEAR)
		if not hit.is_empty() and (best.is_empty() or float(hit.far) < float(best.far)):
			best = hit
	if not open:
		return null
	var h := Hollow.new()
	h.cell = cell
	h.cells = [cell]
	h.row = int(gen.cell_random(cell, 31) * 2.0)
	h.turn = 1.0 if gen.cell_random(cell, 32) < 0.5 else -1.0
	if best.is_empty():
		_to_ground(h)
	else:
		h.try = {"hit": best, "i": 0, "most": 0.0}
	return h


func _to_ground(h: Hollow) -> void:
	var mid := Vector2(h.cell) + Vector2(0.5, 0.5) - Mountains3D.NEAR * 0.5
	h.foot = Vector3(mid.x, mountains._ground(mid), mid.y)
	h.row = 2
	h.size = float(cfg().pit)


## Looks for the place on the face where the whole hollow finds rock: a little to the side, or smaller. One place at a time, for it takes a moment.
func _fit(h: Hollow) -> void:
	const AWAY: Array[float] = [0.0, 0.3, -0.3, 0.6, -0.6, 0.9, -0.9, 1.3, -1.3]
	var t: Dictionary = h.try
	var side := Vector3(Mountains3D.ACROSS.x, 0.0, Mountains3D.ACROSS.y)
	var near := Vector3(Mountains3D.NEAR.x, 0.0, Mountains3D.NEAR.y)
	var outline: Array = cfg().outline
	if not t.has("rocks"):
		t["first"] = Vector3(t.hit.at.x, t.hit.ground, t.hit.at.z) + near * 0.12
		t["rocks"] = _rocks_about(t.first)
	var size: float = cfg().sizes[int(t.i) / AWAY.size()]
	var away := AWAY[int(t.i) % AWAY.size()]
	t.i += 1
	var foot := _front(t.rocks, (t.first as Vector3) + side * away, size)
	var on := 0
	var low := 0.0
	var high := 0.0
	var hidden := 0.0  # how far rocks stand before it
	for p: Array in outline:  # [across, up] on the face
		var at := foot + side * float(p[0]) * size + Vector3(0.0, float(p[1]) * size, 0.0) - near * 0.16 * float(p[1]) * size
		var d := _skin(t.rocks, at)
		if d > -3.0 and d < 2.6:  # (the face may fall back, or a rock stand before it; only ground must not lie there)
			on += 1
			low = minf(low, d)
			high = maxf(high, d)
			hidden += maxf(d - 0.5, 0.0)
	var much := float(on) / outline.size() * (1.0 - absf(away) * 0.04) * (0.72 + 0.28 * size) - hidden / outline.size() * 0.35
	if much > float(t.most) and on >= 0.8 * outline.size():
		t.most = much
		h.size = size
		h.foot = foot
		h.before = high + 0.45
		h.behind = -low + 0.75
	if int(t.i) >= AWAY.size() * (cfg().sizes as Array).size() or float(t.most) > 0.93 or int(t.i) % AWAY.size() == 0 and float(t.most) > 0.72:
		if float(t.most) <= 0.0:
			_to_ground(h)
		h.try = {}


## Where the rock meets the ground as the camera sees it: what stands out before a place belongs to the face as well.
func _front(rocks: Array, at: Vector3, size: float) -> Vector3:
	var near := Vector3(Mountains3D.NEAR.x, 0.0, Mountains3D.NEAR.y)
	var far: Array[float] = []
	for x: float in [-0.7, -0.35, 0.0, 0.35, 0.7]:
		var n := -0.3
		var last := -0.3
		while n < 2.6:
			if _skin(rocks, at + Vector3(Mountains3D.ACROSS.x, 0.0, Mountains3D.ACROSS.y) * x * size + near * n) > 0.0:
				last = n
			elif n > last + 0.5:
				break
			n += 0.12
		far.append(last)
	far.sort()
	return at + near * clampf(far[3] - 0.06, -0.3, float(cfg().front))


## The rocks that the picture shows round a place, for _skin.
func _rocks_about(at: Vector3) -> Array:
	var out: Array = []
	var mid := ScreenSieve.on_screen(at)
	var chunk := mountains.world.cell_to_chunk(Vector2i(floori(at.x), floori(at.z)))
	for y in range(-1, 2):
		for x in range(-1, 2):
			var list: Variant = mountains._chunks.get(chunk + Vector2i(x, y))
			for e: Array in (list if list is Array else []):
				if e[0] != Mountains3D.SPRUCE and (e[4] as Rect2).grow_individual(2.2, 1.6, 2.2, 1.6).has_point(mid):
					var t: Transform3D = e[1]
					out.append([t, t.affine_inverse(), _solid(e[0])])
	return out


## How far before a place (towards the camera) the rock that she sees there lies; INF: she sees none.
func _skin(rocks: Array, at: Vector3) -> float:
	var best := -INF
	var from := at + ScreenSieve.TO_CAMERA * 6.0
	for r: Array in rocks:
		var hit: Dictionary = (r[2] as TriangleMesh).intersect_ray(r[1] * from, ((r[1] as Transform3D).basis * -ScreenSieve.TO_CAMERA).normalized())
		if not hit.is_empty():
			best = maxf(best, ((r[0] as Transform3D) * (hit.position as Vector3) - at).dot(ScreenSieve.TO_CAMERA))
	return best if best > -INF else INF


static func _solid(id: String) -> TriangleMesh:
	var mesh := Mountains3D.mesh_of(id)
	if not mesh.has_meta("tri"):
		mesh.set_meta("tri", mesh.generate_triangle_mesh())
	return mesh.get_meta("tri")


## The first rock that somebody at a place sees before him, looking a little to both sides.
func first_rock(from: Vector2, way: Vector2) -> Dictionary:
	var out := {}
	var far := float(cfg().reach)
	var world := mountains.world
	var chunk := world.cell_to_chunk(Vector2i(from.floor()))
	var ground := mountains._ground(from)
	for y in range(-1, 2):
		for x in range(-1, 2):
			var list: Variant = mountains._chunks.get(chunk + Vector2i(x, y))
			for e: Array in (list if list is Array else []):
				var t: Transform3D = e[1]
				if e[0] == Mountains3D.SPRUCE or Vector2(t.origin.x, t.origin.z).distance_to(from) > far + 8.0 * t.basis.x.length() or float(e[5]) < float(cfg().least_rock):
					continue
				var back := t.affine_inverse()
				for side: float in [0.0, -0.35, 0.35]:
					var w := way.rotated(side)
					var hit: Dictionary = _solid(e[0]).intersect_ray(back * Vector3(from.x, ground + 0.75, from.y), (back.basis * Vector3(w.x, 0.0, w.y)).normalized())
					if hit.is_empty():
						continue
					var p: Vector3 = t * (hit.position as Vector3)
					var d := Vector2(p.x - from.x, p.z - from.y).length() * (1.0 + absf(side) * 0.5)
					if d < far:
						far = d
						out = {"at": p, "far": d, "ground": mountains._ground(Vector2(p.x, p.z)) - mountains.rise(Vector2(p.x, p.z))}
	return out


## Is a rock (its entry in Mountains3D._chunks) cut by one of the hollows that are drawn?
func cuts(e: Array) -> bool:
	if e[0] == Mountains3D.SPRUCE:
		return false
	var box := ((e[1] as Transform3D) * mountains._box_of(e[0])).grow(0.1)
	for h: Hollow in hollows():
		if h.row < 2 and h.state >= 0 and box.grow(1.8 * h.size).has_point(h.foot + Vector3(0.0, 0.8 * h.size, 0.0)):
			return true
	return false


## The hollows nearest to the middle of the picture, for the materials; and the sheet on the ground that their spill lies on.
func tell(stuffs: Array, o: Vector3, middle: Vector3, card: MeshInstance3D) -> void:
	var list := hollows().filter(func(h: Hollow) -> bool: return h.state >= 0)
	list.sort_custom(func(a: Hollow, b: Hollow) -> bool: return a.foot.distance_squared_to(middle) < b.foot.distance_squared_to(middle))
	list = list.slice(0, MOST)
	var at := PackedVector4Array()
	var what := PackedVector4Array()
	at.resize(MOST)
	what.resize(MOST)
	for i in list.size():
		var h: Hollow = list[i]
		at[i] = Vector4(h.foot.x - o.x, h.foot.y, h.foot.z - o.z, h.size)
		what[i] = Vector4(h.row * 3 + h.state, h.turn, h.before, h.behind)
	for stuff: ShaderMaterial in stuffs:
		stuff.set_shader_parameter("hollows", list.size())
		stuff.set_shader_parameter("hollow_at", at)
		stuff.set_shader_parameter("hollow_is", what)
	card.visible = not list.is_empty()
	if list.is_empty():
		return
	const N := 7
	var v := PackedVector3Array()
	var idx := PackedInt32Array()
	var uv := PackedVector2Array()
	for h: Hollow in list:
		var sand := mountains._sand(Vector2(h.foot.x, h.foot.z))
		var first := v.size()
		for y in N + 1:
			for x in N + 1:
				var p := Vector2(h.foot.x, h.foot.z) + Mountains3D.ACROSS * (float(x) / N - 0.5) * 3.4 * h.size + Mountains3D.NEAR * lerpf(-0.5, 2.7, float(y) / N) * h.size
				var up := mountains._ground(p) - mountains.rise(p)
				if mountains.view.ground != null:
					up = maxf(up, mountains.view.ground.height_at(p))
				v.append(Vector3(p.x - o.x, up, p.y - o.z) + ScreenSieve.TO_CAMERA * float(cfg().over))
				uv.append(Vector2(sand, 0.0))
				if x < N and y < N:
					var i := first + y * (N + 1) + x
					idx.append_array([i, i + 1, i + N + 1, i + 1, i + N + 2, i + N + 1])
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_INDEX] = idx
	a[Mesh.ARRAY_TEX_UV] = uv
	var n := PackedVector3Array()
	n.resize(v.size())
	n.fill(Vector3.UP)
	a[Mesh.ARRAY_NORMAL] = n
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	card.position = Vector3.ZERO
	card.mesh = mesh


# --- to look at it -----------------------------------------------------------------------------------------------------

func _demo(delta: float) -> void:
	var hero: Hero = mountains.view.hero
	if hero == null:
		return
	var gen := mountains.world.generator
	if _show.has("cells_dug") and hero.cell != _show.stand:  # (the next place)
		_show.erase("cells_dug")
	if not _show.has("cells_dug"):
		if not mountains._chunks.get(mountains.world.cell_to_chunk(hero.cell)) is Array:
			return
		var found: Array = []
		for y in range(-9, 10):
			for x in range(-9, 10):
				var c := hero.cell + Vector2i(x, y)
				if Gathering.kind_at(gen, c) != "mining":
					continue
				for d: Vector2i in [Vector2i(0, 1), Vector2i(1, 0)]:
					if gen.is_walkable(c + d):
						var hit := first_rock(Vector2(c + d) + Vector2(0.5, 0.5), -Vector2(d))
						if int(_show.cells) < 0:  # (one in the ground)
							var h := make(c)
							while h != null and not h.try.is_empty():
								_fit(h)
							if h != null and h.row == 2:
								found.append([Vector2(x, y).length(), c, c + d])
						elif not hit.is_empty() and float(hit.far) > 0.55 and float(hit.far) < 1.5:
							found.append([float(hit.far) + Vector2(x, y).length() * 0.15, c, c + d])
		found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
		if found.is_empty():
			return
		var first: Vector2i = found[0][1]
		found.sort_custom(func(a: Array, b: Array) -> bool: return Vector2(a[1] - first).length() < Vector2(b[1] - first).length())
		var cells: Array[Vector2i] = []
		for f: Array in found:
			if not cells.has(f[1]) and cells.size() < absi(int(_show.cells)):
				cells.append(f[1])
		_show["cells_dug"] = cells
		print("HOLLOW cells ", cells, " hero at ", found[0][2])
		_show["stand"] = found[0][2]
		hero.teleport(found[0][2])
	var nodes := mountains.world.resources
	var cells: Array = _show.cells_dug
	_show.time = float(_show.time) + delta
	var done: float = _show.share
	if float(_show.secs) > 0.0:
		var turn := fmod(float(_show.time), float(_show.secs))
		done = minf(floorf(turn / BLOW), 8.0) / 8.0
		if turn < float(_show.get("turn", 0.0)):  # (once more from the start)
			all.clear()
			_look = 0.0
			moved = true
		_show["turn"] = turn
	for i in cells.size():
		var full := nodes.initial_units(cells[i])
		nodes._state[cells[i]] = {"left": int(full * (1.0 - clampf(done * cells.size() - i, 0.0, 1.0))), "regrow_at": 1.0e9}
	hero._hold_tool("pickaxe")
	if hero.state != Walker.State.WORKING:
		hero.work(1.0e6, "swing", cells[0])
