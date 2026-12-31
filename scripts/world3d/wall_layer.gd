class_name WallLayer
extends WorldLayer3D
## The walls of cities and castles in the stone of the castle houses (docs/plans/world_rebuild, S3-09): on since the owner's yes of 2026-12-27 (--walls3d=0: without). Without it
## PieceLayer shows the plain blocks of Grey3D as before, and this layer does nothing.
##
## The game says which cells are wall (SettlementTown.wall_pieces); pieces() puts together what stands on one of them out of the parts of
## tools/world3d/pieces/fort.py, by its neighbours alone, so that it does not matter in which order the cells come. Each cell is melted once, without
## what faces away from the camera; the cells that are in the picture and behind no house are then drawn as ONE mesh, chosen again on another
## thread whenever the hero has gone a step or two. Those that stand before him are a second mesh, in FrontLayer's picture, and fade like the trees.
## A few rough faces throw the shadow of them all.

const NUMBERS := "res://assets/world3d/pieces/fw_numbers.res"  # tools/world3d/pieces/fort_numbers.gd
const LIGHT_TO := 2  # up to this quality step each stone is one facet
const LONG := 8  # cells until the stones come again (fort.py)
const HOP := 3  # so far they are moved on from one line of wall to the next
const RHYTHM := 16  # cells along a wall until loops and torches come again
const LOOPS := [2, 7, 13]
const TORCH := 10
const WALK := 3.4  # how high the walk lies
const PARAPET := 3.7  # the parapet without its merlons
const MERLONS := 4.14
const SILL := 0.3
const SHIELD := 1.25  # over the arch's keystone: its size and place
const SHIELD_AT := Vector3(0.0, 3.62, 0.86)
const UNDER := 0.5
const MOSS := Color(0.150, 0.190, 0.072)  # on the stone of the castle houses, times its picture
const STONE := 36.5 / 64.0  # the picture of the blocks, as the corners name it
const REACH := 0.75  # how far a cell of wall reaches from its middle, ledge and all
const MOVE := 0.8  # units the hero goes until it is looked again what is in the picture
const MARGIN := 1.2  # units that are drawn round the picture meanwhile
const BACK := 64.0  # the shaders ask a thing's foot whether it is before the hero: for a long wall each point of it answers (see_through.gdshaderinc), so its foot lies far behind
const SOUTH := Vector2i(0, 1)
const EAST := Vector2i(1, 0)
const NORTH := Vector2i(0, -1)
const WEST := Vector2i(-1, 0)
const SIDES: Array[Vector2i] = [SOUTH, EAST, NORTH, WEST]
const FLAME := [118.0, Color(1.0, 0.65, 0.30), 0.13, 0.62]  # a torch for LampKeeper: radius in 2D pixels, colour, flicker, energy
const GATE_FLAME := [150.0, Color(1.0, 0.65, 0.30), 0.13, 0.95]  # one beside a gate: the street's bright spot
const TORCH_FLAME := 0.32  # the size of its fire (Fx3D)
const CUP := 0.11  # from the front of a torch to the middle of its cup
const FLAME_OUT := 1.0  # from the middle of the wall

static var on := -1
static var _numbers := {}
static var _plans := {}  # town -> plan()


## What stands on one cell (a tower: on all of its cells).
class Piece:
	var what := "wall"  # or "tower", "gate"
	var about := {}  # of a tower or a gate: its entry in plan()
	var item := {}
	var cell := Vector2i.ZERO
	var side := REACH  # how far it reaches from the middle of its box
	var high := MERLONS
	var hung: Array = []  # what hangs on it in the owner's own pictures, melted
	var torches: Array[Vector3] = []  # the cups of its torches, in cells from _home
	var list: Array = []  # its parts for KitHouse.melt, in cells from _home; [] until it is asked for
	var arrays: Array = []  # the same melted
	var leads: Array = []  # what the cell to its left has of the stones between them (light ones), for when only one of the two fades
	var box := AABB()  # in cells of the world
	var frame := Rect2()  # that box on the screen
	var behind: Array = []  # the houses that can hide it
	var dark := PackedVector3Array()  # what throws its shadow, from _home
	var green := true  # moss grows on it
	var plane := Vector2.ZERO  # the upright plane through its middle, for what fades (set_lit.gdshader, FRONT_LARGE)


## A stretch of wall that hides what is wholly behind it, as long as none of it fades.
class Hides:
	extends ScreenSieve.Cover
	var cells: Array[Vector2i] = []
	var fading := {}

	func solid() -> bool:
		return not cells.any(func(c: Vector2i) -> bool: return fading.has(c))


var all := {}  # cell, or for a tower and a gate its name -> Piece
var shown := 0  # cells drawn now (tests, the probe)
var _home := Vector2i.ZERO  # everything is reckoned from here
var _fading := {}  # cell -> true: before the hero
var _mesh: MeshInstance3D
var _front: MeshInstance3D
var _hung: MeshInstance3D  # the owner's tapestries and shields at the gates
var _hung_front: MeshInstance3D
var _shade: MeshInstance3D
var _fires: Node3D  # holds the flames of the torches
var _burning := {}  # Piece -> its flames
var _in_sight: Array[Piece] = []
var _task := -1
var _out: Array = []  # from the thread: [arrays, arrays of what fades, corners of the shadow]
var _now := 0  # what is drawn, as a hash
var _asked := 0
var _light := true
var _dirty := false
var _new_cells := false
var _looked := Vector3.INF
var _looked_for := 0
var _covers_for := -1
var _things: WorldLayer3D  # who shows what this layer has no pieces for yet
var _houses: SetLayer
var _time := 0.0


static func wanted() -> bool:
	if on < 0:
		on = int(not "--walls3d=0" in OS.get_cmdline_user_args())
	return on == 1


static func numbers() -> Dictionary:
	if _numbers.is_empty():
		_numbers = (load(NUMBERS) as Resource).get_meta("numbers")
	return _numbers


# --- what stands on a cell ----------------------------------------------------------------------------------------------

## What of the town's walls stands on a cell: "wall", "tower", "gate", "water" or "".
static func kind_at(town: SettlementTown, cell: Vector2i) -> String:
	var lay := town.layout
	var c := cell - town.origin
	if lay == null or not lay.has(c):
		return ""
	match int(lay.kind[lay.idx(c)]):
		SettlementLayout.Kind.WALL:
			return "wall"
		SettlementLayout.Kind.TOWER:
			return "tower"
		SettlementLayout.Kind.GATE:
			return "gate"
		SettlementLayout.Kind.WATER_GATE:
			return "water"
	return ""


## The towers of a town that are drawn, and which cells of its towers a wall runs through: {towers: [{rect, gate}], at: cell -> its number there,
## through: cell -> true, gates: [{rect, castle, by: the number of the tower that it is drawn with}],
## rings: the outlines of the town's wall and the castle's, from the town's origin}. Of two that overlap (the generator puts a
## gatehouse beside a tower of the wall) the gatehouse stands; what is left of the other is a bastion no higher than the wall.
static func plan(town: SettlementTown) -> Dictionary:
	var id := town.get_instance_id()
	if _plans.has(id):
		return _plans[id]
	var out := {"towers": [], "at": {}, "through": {}, "gates": [], "rings": []}
	for ring: Array in [town.layout.wall_polygon, town.layout.castle_wall_polygon]:
		out.rings.append(PackedVector2Array(ring.map(func(v: Vector2i) -> Vector2: return Vector2(v))))
	var all_ := town.wall_pieces.filter(func(p: Dictionary) -> bool: return p.kind in ["tower", "gatehouse"])
	for gatehouses: bool in [true, false]:
		for p: Dictionary in all_:
			var r: Rect2i = p.rect
			if (p.kind == "gatehouse") != gatehouses or out.towers.any(func(t: Dictionary) -> bool: return (t.rect as Rect2i).intersects(r)):
				continue
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					out.at[Vector2i(x, y)] = out.towers.size()
			out.towers.append({"rect": r, "gate": gatehouses, "castle": p.owner == "castle"})
	for g: Dictionary in town.layout.gates:
		if not String(g.type) in ["gate", "castle_gate"] or (g.members as Array).is_empty():
			continue
		var r := Rect2i(town.layout.cell(int(g.members[0])) + town.origin, Vector2i.ONE)
		for j in g.members:
			r = r.merge(Rect2i(town.layout.cell(int(j)) + town.origin, Vector2i.ONE))
		if mini(r.size.x, r.size.y) > 1 or maxi(r.size.x, r.size.y) < 5 or maxi(r.size.x, r.size.y) > 9:
			continue  # (no straight one: nothing spans it)
		var way := EAST if r.size.x > r.size.y else SOUTH
		var ends := [r.position - way, r.end - Vector2i.ONE + way].map(func(c: Vector2i) -> int: return out.at.get(c, -1))
		if ends[0] >= 0 and ends[1] >= 0:
			out.gates.append({"rect": r, "castle": g.type == "castle_gate", "by": ends[0], "ends": ends})
	for ring: Array in [town.layout.wall_polygon, town.layout.castle_wall_polygon]:
		for i in ring.size():
			var a: Vector2i = ring[i] + town.origin
			var b: Vector2i = ring[(i + 1) % ring.size()] + town.origin
			var way := (b - a).sign()
			while true:
				var n: int = out.at.get(a, -1)
				if n >= 0:
					var r: Rect2i = out.towers[n].rect
					if r.size.x < 3 or a != r.get_center():
						out.through[a] = true
				if a == b:
					break
				a += way
	for g: Dictionary in out.gates:  # (there the jambs of the arch stand)
		out.through.erase((g.rect as Rect2i).position - (EAST if g.rect.size.x > g.rect.size.y else SOUTH))
		out.through.erase((g.rect as Rect2i).end - Vector2i.ONE + (EAST if g.rect.size.x > g.rect.size.y else SOUTH))
	_plans[id] = out
	return out


## As kind_at(), but for the cells of a tower that a wall runs through, and with the rest of a large tower's cells as open ground: it is round.
static func drawn_at(town: SettlementTown, cell: Vector2i) -> String:
	var k := kind_at(town, cell)
	if k != "tower":
		return k
	var p := plan(town)
	if not p.at.has(cell) or p.through.has(cell):
		return "wall"
	var r: Rect2i = p.towers[p.at[cell]].rect
	return "tower" if r.size.x < 3 or cell == r.get_center() else "round"


## Is this cell outside the wall that `castle` names, the castle's or the town's?
static func outside(town: SettlementTown, cell: Vector2i, castle: bool) -> bool:
	var ring: PackedVector2Array = plan(town).rings[int(castle)]
	return ring.size() < 3 or not Geometry2D.is_point_in_polygon(Vector2(cell - town.origin), ring)


## The parts of a cell of wall: [[name, quarter turns to the left]]; a third entry: only when the cell to its left is not drawn with it.
## `kind`: cell -> what kind_at() says; `out`: cell -> is it outside?
static func pieces(cell: Vector2i, kind: Callable, out: Callable, light: bool) -> Array:
	var list: Array = []
	var open := {}
	var outer := {}
	for d in SIDES:
		open[d] = not String(kind.call(cell + d)) in ["wall", "tower"]
		outer[d] = open[d] and bool(out.call(cell + d))
	for i in 2:
		var d := SIDES[i]
		var right := EAST if i == 0 else NORTH
		var v := number(cell, i)
		var end := "_lo" if light else ""
		if open[d]:
			var face := "out" if outer[d] else "in"
			var goes_on := func(to: Vector2i) -> bool:
				return kind.call(to) == "wall" and not String(kind.call(to + d)) in ["wall", "tower"] and bool(out.call(to + d)) == bool(outer[d])
			list.append(["%s_%d%s%s" % [face, v, "_cut" if light and not goes_on.call(cell + right) else "", end], i])
			if light and not goes_on.call(cell - right):
				list.append(["%s_%d_lead_lo" % [face, v], i])
			elif light:
				list.append(["%s_%d_lead_lo" % [face, v], i, true])
			list.append(["foot_%d%s" % [v, end], i])
			list.append([("rim_%d%s" % [v % 4, end]) if outer[d] else ("kerb_%d%s" % [v, end]), i])
			var hung := hangs(cell, i, kind, outer[d])
			if hung != "":
				list.append([hung + end, i])
		if open[-d]:
			list.append([("rimback_%d%s" % [v % 4, end]) if outer[-d] else ("kerbback_%d%s" % [v, end]), i])
	var along := 1 if (open[EAST] or open[WEST]) and not (open[SOUTH] or open[NORTH]) else 0
	list.append(["walk_%d%s" % [number(cell, along) % 4, "_lo" if light else ""], along])
	for i in 4:  # its corners: south-east, north-east, north-west, south-west
		var a := SIDES[i]
		var b := SIDES[(i + 1) % 4]
		if open[a] and open[b]:
			var both: bool = outer[a] and outer[b]
			if i != 2:  # (nobody sees the stones of the far one)
				list.append(["quoin_%s_%s%s" % ["out" if both else "in", ["se", "ne", "", "sw"][i], "_lo" if light else ""], 0 if i == 0 else i + 10])
			if both:
				list.append(["pier" + ("_lo" if light else ""), i])
		elif not open[a] and not open[b] and not String(kind.call(cell + a + b)) in ["wall", "tower"] and bool(out.call(cell + a + b)):
			list.append(["post" + ("_lo" if light else ""), i])
	return list


## Which of the LONG cells of stones it shows, on its south (0) or east (1) side: they follow each other from left to right.
static func number(cell: Vector2i, side: int) -> int:
	return posmod(cell.x + HOP * cell.y if side == 0 else HOP * cell.x - cell.y, LONG)


## An arrow loop, a torch or nothing on the south (0) or east (1) side of a cell. Not beside a corner, a tower or a gate.
static func hangs(cell: Vector2i, side: int, kind: Callable, outer: bool) -> String:
	var right := EAST if side == 0 else NORTH
	for d: Vector2i in [right, -right]:
		if kind.call(cell + d) != "wall" or String(kind.call(cell + d + SIDES[side])) in ["wall", "tower"]:
			return ""
	var step_ := posmod(cell.x if side == 0 else -cell.y, RHYTHM)
	return "torch" if step_ == TORCH else "loop" if outer and step_ in LOOPS else ""


## Where the torches of an item of the game's list burn: [[cell, place in cells, how brightly]]. For LampKeeper.
static func flames(gen: WorldGenerator, data: Dictionary) -> Array:
	var out: Array = []
	if not wanted():
		return out
	var cell: Vector2i = (data.rect as Rect2i).position
	var town := FortShape.at(gen, cell)
	if town == null:
		return out
	if data.kind != "wall":
		var pl := plan(town)
		var n: int = pl.at.get(cell, -1)
		if data.kind == "gatehouse" and n >= 0 and pl.towers[n].rect == data.rect:
			for h: Array in hangs_at_gate(town, pl.towers[n]):
				if h[0] == "torch":
					var a := deg_to_rad(h[1])
					var at := Vector2(cell) + Vector2(data.rect.size) * 0.5 + Vector2(sin(a), cos(a)) * (1.42 if data.rect.size.x > 2 else 0.97) * 1.32
					out.append([Vector2i(at.floor()), at, GATE_FLAME])
		return out
	var kind := func(c: Vector2i) -> String: return drawn_at(town, c)
	for i in 2:
		if not kind.call(cell + SIDES[i]) in ["wall", "tower"] and hangs(cell, i, kind, false) == "torch":
			out.append([cell + SIDES[i], Vector2(cell) + Vector2(0.5, 0.5) + Vector2(SIDES[i]) * FLAME_OUT, FLAME])
	return out


## How a part lies: turned by quarters to the left; from 10 on a corner stone that is only moved to its own corner.
static func lies(turn: int) -> Transform3D:
	match turn:
		11:
			return Transform3D(Basis.IDENTITY, Vector3(0.0, 0.0, -1.0))
		13:
			return Transform3D(Basis.IDENTITY, Vector3(-1.0, 0.0, 0.0))
	return Transform3D(Basis(Vector3.UP, PI * 0.5 * turn), Vector3.ZERO)


# --- coming and going ------------------------------------------------------------------------------------------------------

func setup(the_view: World3DView) -> void:
	super(the_view)
	if not wanted():
		return
	ResourceLoader.load_threaded_request(NUMBERS)
	_home = Iso3D.origin
	_mesh = _node("Walls", 1, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	_front = _node("WallsBefore", FrontLayer.BIT, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	_hung = _node("Hung", 1, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	_hung_front = _node("HungBefore", FrontLayer.BIT, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	_fires = Node3D.new()
	add_child(_fires)
	_shade = _node("WallsShade", FrontLayer.BOTH, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)
	_shade.material_override = KitHouse._plain()


func _node(called: String, on_layers: int, casts: GeometryInstance3D.ShadowCastingSetting) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = called
	mi.layers = on_layers
	mi.cast_shadow = casts
	mi.position = -Vector3(BACK, 0.0, BACK)
	add_child(mi)
	return mi


func wants(kind: String) -> bool:
	return kind == "wall" and wanted()


func add_item(item: Dictionary) -> Variant:
	var kind := String(item.data.kind)
	if kind == "water_gate":  # (still to be made)
		return _others().add_item(item)
	var r: Rect2i = item.data.rect
	var made: Array[Piece] = []
	if kind == "wall":
		made.append(_wall_piece(item, r.position))
	else:
		var town := FortShape.at(world.generator, r.position)
		if town == null:
			return _others().add_item(item)
		made = _tower_pieces(item, r, town)
	for p in made:
		p.frame = ScreenSieve.frame(p.box)
		p.green = not DesertCity.at(world.generator, p.cell)
		all[key_of(p)] = p
	_dirty = true
	_new_cells = true
	return made


static func key_of(p: Piece) -> Variant:
	return p.cell if p.what == "wall" else "%s %s" % [p.what, p.cell]


func _wall_piece(item: Dictionary, cell: Vector2i) -> Piece:
	var p := Piece.new()
	p.item = item
	p.cell = cell
	p.box = AABB(Vector3(cell.x + 0.5 - REACH, _up(cell) - UNDER, cell.y + 0.5 - REACH), Vector3(REACH * 2.0, MERLONS + UNDER, REACH * 2.0))
	return p


## A tower, the cells of wall that run into it, and the arch of the gate that is drawn with it.
func _tower_pieces(item: Dictionary, r: Rect2i, town: SettlementTown) -> Array[Piece]:
	var made: Array[Piece] = []
	var pl := plan(town)
	var n: int = pl.at.get(r.position, -1)
	var mine: bool = n >= 0 and pl.towers[n].rect == r and bool(pl.towers[n].gate) == (item.data.kind == "gatehouse")
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var c := Vector2i(x, y)
			if (mine or not pl.at.has(c)) and drawn_at(town, c) == "wall":
				made.append(_wall_piece(item, c))
	if not mine:
		return made
	var p := Piece.new()
	p.what = "tower"
	p.about = pl.towers[n]
	p.item = item
	p.cell = r.position
	p.side = r.size.x * 0.5 + 0.3
	p.high = 9.0 if r.size.x > 2 or p.about.gate else 5.9
	p.box = AABB(Vector3(r.position.x - 0.3, _up(p.cell) - UNDER, r.position.y - 0.3), Vector3(r.size.x + 0.6, p.high + UNDER, r.size.y + 0.6))
	made.append(p)
	for g: Dictionary in pl.gates:
		if g.by == n:
			var a := Piece.new()
			a.what = "gate"
			a.about = g
			a.item = item
			a.cell = (g.rect as Rect2i).position
			a.side = maxf(g.rect.size.x, g.rect.size.y) * 0.5 + 0.4
			a.high = 5.8
			var grown := Rect2(g.rect).grow_individual(0.45, 0.45, 0.45, 0.45)
			a.box = AABB(Vector3(grown.position.x, _up(a.cell), grown.position.y), Vector3(grown.size.x, a.high, grown.size.y))
			made.append(a)
	return made


func drop_item(item: Dictionary, made: Variant) -> void:
	if not made is Array:
		_others().drop_item(item, made)
		return
	for p: Piece in made:
		if all.get(key_of(p)) == p:
			all.erase(key_of(p))
	_dirty = true
	_new_cells = true


func _others() -> WorldLayer3D:
	if _things == null:
		for l in view.layers:
			if l is PieceLayer:
				_things = l
	return _things


func _up(cell: Vector2i) -> float:
	return Iso3D.up_of_px(world.generator.height_at(cell) * Heights.level_px())


func is_ready(_chunk: Vector2i) -> bool:
	return _task < 0 and (not _dirty or not view.rig.camera.is_inside_tree())  # (nobody looks: nothing is chosen)


func finish() -> void:
	_plans.clear()
	_wait()


func _wait() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1


func shift(by: Vector3) -> void:
	super(by)
	_looked = Vector3.INF


# --- every frame -------------------------------------------------------------------------------------------------------------

func step(delta: float) -> void:
	if not wanted():
		return
	_time += delta
	if _new_cells:
		_know_covers()
	if _task >= 0 and (delta == 0.0 or WorkerThreadPool.is_task_completed(_task)):
		_wait()
		_put_up()
	if _task < 0:
		_choose()
		if _task >= 0 and delta == 0.0:  # (nothing moves behind a loading screen)
			_wait()
			_put_up()
	var flame := KitHouse._mean_one(KitLight.CANDLE) * float(view.clock.now.lamps) * FireLight.at(_time, 0.5)
	for p: Piece in _burning:
		for i in (_burning[p] as Array).size():
			Fx3D.shine(_burning[p][i], float(view.clock.now.lamps) * FireLight.at(_time, float(posmod(hash([p.cell, i]), 997))))
	_mesh.set_instance_shader_parameter("fire_b", flame)
	_front.set_instance_shader_parameter("fire_b", flame)


## Looks which cells are to be drawn, and has them put together when they are others than now.
func _choose() -> void:
	var cam := view.rig.camera
	if not cam.is_inside_tree():
		return
	if _houses == null:
		for l in view.layers:
			if l is SetLayer:
				_houses = l
	var light := Quality3D.step <= LIGHT_TO
	if light != _light:
		_light = light
		for p: Piece in all.values():
			p.list = []
			p.arrays = []
			p.leads = []
			p.hung = []
		_dirty = true
	var at := view.place_of(hero)
	var others: Array = _houses.covers.filter(func(c: ScreenSieve.Cover) -> bool: return not c is Hides)
	var outdoors := hero.visible and _houses.open_house == null
	var size := cam.get_viewport().get_visible_rect().size
	var half := Vector2(cam.size * 0.5 * size.x / maxf(size.y, 1.0), cam.size * 0.5) + Vector2.ONE * MARGIN
	var sun: Vector3 = view.clock.now.sun_dir if view.clock.live_sun else Vector3.UP
	var state := hash([others.map(func(c: ScreenSieve.Cover) -> bool: return c.solid()), outdoors, _houses.covers_for, (half * 2.0).round(), (sun * 20.0).round()])
	if not _dirty and state == _looked_for and cam.position.distance_squared_to(_looked) < MOVE * MOVE:
		return
	_looked = cam.position
	_looked_for = state
	_dirty = false
	var picture := Rect2(ScreenSieve.on_screen(cam.position + Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y)) - half, half * 2.0)
	var world_at := at + Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y)
	var near: Array[AABB] = []
	var plain: Array[Piece] = []
	var fades: Array[Piece] = []
	var dark: Array[Piece] = []
	_fading.clear()
	var rect := Rect2()
	for p: Piece in all.values():
		if sun.y < 0.0 and picture.intersects(Still3D.shadow_frame(p.box, sun)):
			dark.append(p)
		if not picture.intersects(p.frame):
			continue
		if _covers_for != _houses.covers_for or p.behind.is_empty():
			p.behind = [ScreenSieve.behind(p.box.grow(-0.1), others)]
		if (p.behind[0] as Array).any(func(c: ScreenSieve.Cover) -> bool: return c.solid()):
			continue
		var foot := p.box.get_center() - Vector3(0.0, p.box.size.y * 0.5 - UNDER, 0.0)
		var side := p.side if p.what != "wall" else 0.0
		var nears := outdoors and foot.x + foot.z + side > world_at.x + world_at.z - 0.6 - MOVE - ShadowKeeper.AHEAD
		if nears and SeeThrough.reaches(foot, p.side, p.high, world_at, MOVE + ShadowKeeper.AHEAD):
			near.append(AABB(p.box.position - Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y), p.box.size))
		if nears and foot.x + foot.z + side > world_at.x + world_at.z - 0.6 - MOVE and SeeThrough.reaches(foot, p.side, p.high, world_at, MOVE):
			fades.append(p)
			p.plane = _plane_of(p)
			_fading[key_of(p)] = true
			rect = rect.merge(p.frame) if rect.has_area() else p.frame
		else:
			plain.append(p)
	_covers_for = _houses.covers_for
	var here := ScreenSieve.on_screen(Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y))
	view.front.walls = Rect2(rect.position - here, rect.size) if rect.has_area() else rect
	view.front.each_wall = near
	shown = plain.size() + fades.size()
	_in_sight = plain + fades
	var ids := func(l: Array[Piece]) -> Array: return l.map(func(p: Piece) -> int: return p.get_instance_id())
	_asked = hash([ids.call(plain), ids.call(fades), ids.call(dark), _light])
	if _asked == _now:
		return
	for l: Array[Piece] in [plain, fades]:
		for p in l:
			if p.arrays.is_empty() and p.list.is_empty():
				p.list = _parts(p)
				p.torches = _torches(p.list)
	for p in dark:
		if p.dark.is_empty():
			p.dark = _dark_of(p)
	var out: Array = []
	_out = out
	_task = WorkerThreadPool.add_task(func() -> void:
		out.append(join(plain, _home))
		out.append(join(fades, _home, true))
		var v := PackedVector3Array()
		for p in dark:
			v.append_array(p.dark)
		out.append(v)
		for l: Array[Piece] in [plain, fades]:
			var some: Array[Piece] = l.filter(func(p: Piece) -> bool: return not p.hung.is_empty())
			out.append(_joined(some.map(func(p: Piece) -> Array: return p.hung), some.map(func(p: Piece) -> Vector2: return p.plane) if l == fades else [])), true, "WallLayer")  # (high priority: an ordinary job can wait behind one that itself waits for the main thread (HeroSprites), while step() waits here)


## Which way the wall runs there and where its middle is, from the mesh's own corner.
func _plane_of(p: Piece) -> Vector2:
	var c := p.box.get_center() - Vector3(_home.x - BACK, 0.0, _home.y - BACK)
	var along_x := p.box.size.x > p.box.size.z + 1.0
	var along_z := p.box.size.z > p.box.size.x + 1.0
	if p.what == "wall":
		along_x = all.has(p.cell + EAST) or all.has(p.cell + WEST)
		along_z = all.has(p.cell + SOUTH) or all.has(p.cell + NORTH)
	if along_x == along_z:
		return Vector2(2.0, (c.x + c.z) * sqrt(0.5))
	return Vector2(1.0, c.z) if along_x else Vector2(0.0, c.x)


func _parts(p: Piece) -> Array:
	var town := FortShape.at(world.generator, p.cell)
	var out: Array = []
	if town == null:
		return out
	var list: Array = []  # [name, where it lies from the corner of its cell]
	match p.what:
		"wall":
			var castle: bool = p.item.data.get("owner", "") == "castle"
			for q: Array in pieces(p.cell, func(c: Vector2i) -> String: return drawn_at(town, c), func(c: Vector2i) -> bool: return outside(town, c, castle), _light):
				list.append([q[0], lies(q[1]).translated(Vector3(0.5, 0.0, 0.5)), q.size() > 2])
		"tower":
			list = tower_parts(town, p.about, _light)
		"gate":
			list = gate_parts(town, p.about, _light)
	var at := Vector3(p.cell.x - _home.x + BACK, _up(p.cell), p.cell.y - _home.y + BACK)
	for q: Array in list:
		out.append({"mesh": "fw_" + q[0] + " wall", "model": numbers()[q[0]], "at": (q[1] as Transform3D).translated(at), "lead": q.size() > 2 and q[2], "hung": String(q[0]).begins_with("tapestry") or String(q[0]).begins_with("shield")})
	return out


## The parts of a tower: [[name, where it lies from the corner of its rect]].
static func tower_parts(town: SettlementTown, about: Dictionary, light: bool) -> Array:
	var through: Dictionary = plan(town).through
	var c := (about.rect as Rect2i).get_center()
	return tower_list(about, hangs_at_gate(town, about), [through.has(c + SOUTH), through.has(c + EAST)], light)


## `hangs`: hangs_at_gate(); `doors`: does a wall's walk come in from the south, from the east?
static func tower_list(about: Dictionary, hangs_: Array, doors: Array, light: bool) -> Array:
	var end := "_lo" if light else ""
	var r: Rect2i = about.rect
	var wide := r.size.x > 2
	var mid := Vector3(r.size.x * 0.5, 0.0, r.size.y * 0.5)
	var list: Array = [["tower%d%s%s" % [3 if wide else 2, "gate" if about.gate else "", end], Transform3D(Basis.IDENTITY, mid)]]
	if wide:  # the doors from the walk
		for i in 2:
			if doors[i]:
				list.append(["walkdoor3" + end, Transform3D(Basis(Vector3.UP, PI * 0.5 * i), mid)])
	for h: Array in hangs_:
		var turned := Basis(Vector3.UP, deg_to_rad(h[1]))
		var far := 1.42 if wide else 0.97
		if h[0] == "torch":
			list.append(["torch" + end, Transform3D(turned, mid + turned * Vector3(0.0, 0.30, far - 0.562))])
		else:
			var size := 1.0 if wide else 0.78
			list.append(["tapestry" + end, Transform3D(turned.scaled(Vector3.ONE * size), mid + turned * Vector3(0.0, 3.72, far + 0.10 + 0.07 * size))])
	return list


## What hangs on a gatehouse, on the side of the gate that the camera sees: [[what, how far round from the south, in degrees]].
static func hangs_at_gate(town: SettlementTown, about: Dictionary) -> Array:
	var pl := plan(town)
	var n: int = pl.at.get(about.rect.position, -1)
	for g: Dictionary in pl.gates:
		if n in g.ends:
			var along_x: bool = g.rect.size.x > g.rect.size.y
			var way := (1.0 if n == g.ends[0] else -1.0) * (1.0 if along_x else -1.0)  # towards the arch
			var front := 0.0 if along_x else 90.0
			return [["torch", front + way * (12.0 if about.rect.size.x > 2 else 4.0)], ["tapestry", front - way * 4.0]]
	return []


## The arch between two gatehouses.
static func gate_parts(town: SettlementTown, about: Dictionary, light: bool) -> Array:
	var end := "_lo" if light else ""
	var r: Rect2i = about.rect
	var along_x := r.size.x > r.size.y
	var outer := outside(town, r.get_center() + (SOUTH if along_x else EAST) * 2, about.castle)
	var long := float(maxi(r.size.x, r.size.y))
	var turned := Basis(Vector3.UP, 0.0 if along_x else PI * 0.5)
	var mid := Vector3(r.size.x * 0.5, 0.0, r.size.y * 0.5)
	return [["gate_%s%s%s" % ["out" if outer else "in", "_castle" if about.castle else "", end], Transform3D(turned * Basis.from_scale(Vector3(long / 7.0, 1.0, 1.0)), mid)],
		["shield" + end, Transform3D(turned.scaled(Vector3.ONE * SHIELD), mid + turned * SHIELD_AT)]]


## On another thread: all these cells as one surface.
static func join(list: Array[Piece], home: Vector2i, fading := false) -> Array:
	for p in list:
		if p.arrays.is_empty():
			p.arrays = _melted(p.list.filter(func(q: Dictionary) -> bool: return not q.lead and not q.hung), home, p.green)
			p.leads = _melted(p.list.filter(func(q: Dictionary) -> bool: return q.lead), home, p.green)
			var things := p.list.filter(func(q: Dictionary) -> bool: return q.hung)
			if not things.is_empty():
				p.hung = KitHouse.melt(things, null, true)
			p.list = []
	var all_of: Array = list.map(func(p: Piece) -> Array: return p.arrays)
	if fading:
		var here := {}
		for p in list:
			here[key_of(p)] = true
		var led := list.filter(func(p: Piece) -> bool: return not (here.has(p.cell + WEST) or here.has(p.cell + SOUTH)) and not (p.leads[Mesh.ARRAY_VERTEX] as PackedVector3Array).is_empty())
		all_of.append_array(led.map(func(p: Piece) -> Array: return p.leads))
		return _joined(all_of, (list + led).map(func(p: Piece) -> Vector2: return p.plane))
	return _joined(all_of)


## `planes`: one for each, for what fades.
static func _joined(all_of: Array, planes := []) -> Array:
	var pos := PackedVector3Array()
	var nor := PackedVector3Array()
	var tan_ := PackedFloat32Array()
	var col := PackedColorArray()
	var uvs := PackedVector2Array()
	var idx := PackedInt32Array()
	var uv2 := PackedVector2Array()
	for k in all_of.size():
		var a: Array = all_of[k]
		var first := pos.size()
		pos.append_array(a[Mesh.ARRAY_VERTEX])
		nor.append_array(a[Mesh.ARRAY_NORMAL])
		tan_.append_array(a[Mesh.ARRAY_TANGENT])
		col.append_array(a[Mesh.ARRAY_COLOR])
		uvs.append_array(a[Mesh.ARRAY_TEX_UV])
		if not planes.is_empty():
			var at := PackedVector2Array()
			at.resize(pos.size() - first)
			at.fill(planes[k])
			uv2.append_array(at)
		var n := idx.size()
		idx.append_array(a[Mesh.ARRAY_INDEX])
		for i in range(n, idx.size()):
			idx[i] += first
	if pos.is_empty():
		return []
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = pos
	out[Mesh.ARRAY_NORMAL] = nor
	out[Mesh.ARRAY_TANGENT] = tan_
	out[Mesh.ARRAY_COLOR] = col
	out[Mesh.ARRAY_TEX_UV] = uvs
	if not uv2.is_empty():
		out[Mesh.ARRAY_TEX_UV2] = uv2
	out[Mesh.ARRAY_INDEX] = idx
	return out


## `list` as one surface, and what does not repeat with the stones: light and dark that drift along the walls, moss and damp that climb here and there
## from the foot (not in a desert), dark runs under the parapet.
static func _melted(list: Array, home: Vector2i, green: bool) -> Array:
	var made := KitHouse.melt(list, null, true)
	var v: PackedVector3Array = made[Mesh.ARRAY_VERTEX]
	var c: PackedColorArray = made[Mesh.ARRAY_COLOR]
	for i in v.size():
		var x := v[i].x - BACK + home.x
		var z := v[i].z - BACK + home.y
		var y := v[i].y
		var k := 1.0 + 0.075 * (sin(x * 0.83 + y * 0.31) * sin(z * 0.71 - y * 0.47 + 2.1) + 0.5 * sin(x * 1.7 - z * 1.3 + 0.7))
		var u := x + z
		if y > 1.6 and y < WALK:
			k *= 1.0 - 0.20 * smoothstep(0.35, 0.95, sin(u * 2.9 + 0.4) * sin(u * 0.63 + 1.9)) * smoothstep(1.6, 2.9, y)
		var q := Color(c[i].r * k, c[i].g * k, c[i].b * k, c[i].a)
		if green and y < 1.5 and absf(c[i].a - STONE) < 0.004:
			var climbs := 0.45 + 0.85 * maxf(0.0, sin(u * 0.41 + 0.9) * sin(u * 0.97 + z * 0.3)) + 0.16 * sin(u * 4.7)
			var m := 0.62 * (1.0 - smoothstep(climbs * 0.35, climbs, y))
			var light := (q.r + q.g + q.b) / 0.42 * 0.5 + 0.35
			q = Color(lerpf(q.r, MOSS.r * light, m), lerpf(q.g, MOSS.g * light, m), lerpf(q.b, MOSS.b * light, m), q.a)
		c[i] = q
	made[Mesh.ARRAY_COLOR] = c
	return made


func _put_up() -> void:
	_now = _asked
	var place := Vector3(_home.x - Iso3D.origin.x - BACK, 0.0, _home.y - Iso3D.origin.y - BACK)
	var stuff := KitHouse._material("library", false, not all.is_empty() and DesertCity.at(world.generator, all.keys()[0]))
	for i in 2:
		var mi := _mesh if i == 0 else _front
		mi.position = place
		mi.material_override = stuff if i == 0 else SeeThrough.inside(stuff, true)
		mi.mesh = _surface(_out[i])
		mi.visible = mi.mesh != null
	var pictures := KitHouse._material("models_in", false)
	for i in 2:
		var mi := _hung if i == 0 else _hung_front
		mi.position = place
		mi.material_override = pictures if i == 0 else SeeThrough.inside(pictures, true)
		mi.mesh = _surface(_out[3 + i])
		mi.visible = mi.mesh != null
	_fires.position = place
	_light_torches()
	_shade.position = place
	var a := []
	if not (_out[2] as PackedVector3Array).is_empty():
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = _out[2]
	_shade.mesh = _surface(a)
	_shade.visible = _shade.mesh != null
	_out = []


static func _torches(list: Array) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for q: Dictionary in list:
		if String(q.mesh).begins_with("fw_torch"):
			var v: PackedVector3Array = q.model.arrays[Mesh.ARRAY_VERTEX]
			var box := AABB(v[0], Vector3.ZERO)
			for p in v:
				box = box.expand(p)
			out.append((q.at as Transform3D) * Vector3(box.get_center().x, box.end.y - 0.03, box.end.z - CUP))
	return out


## A living flame in the cup of every torch that is drawn now.
func _light_torches() -> void:
	for p: Piece in _burning.keys():
		if not _in_sight.has(p):
			for f: Node3D in _burning[p]:
				f.queue_free()
			_burning.erase(p)
	for p in _in_sight:
		if _burning.has(p):
			continue
		var made: Array[Node3D] = []
		for at in p.torches:
			var node := Fx3D.make("flame", at, TORCH_FLAME)
			(node as GeometryInstance3D).set_instance_shader_parameter("fades", 1.0)
			_fires.add_child(node)
			made.append(node)
		if not made.is_empty():
			_burning[p] = made


static func _surface(a: Array) -> ArrayMesh:
	if a.is_empty():
		return null
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return mesh


## The triangles that are drawn now: [walls, what fades of them, their shadow, what hangs at gates, what fades of that].
func triangles() -> Array[int]:
	var out: Array[int] = []
	for mi: MeshInstance3D in [_mesh, _front, _shade, _hung, _hung_front]:
		var m := mi.mesh as ArrayMesh if mi != null else null
		out.append(0 if m == null else (m.surface_get_array_index_len(0) if m.surface_get_array_index_len(0) > 0 else m.surface_get_array_len(0)) / 3)
	return out


# --- its shadow ----------------------------------------------------------------------------------------------------------------

func _dark_of(p: Piece) -> PackedVector3Array:
	var town := FortShape.at(world.generator, p.cell)
	if town == null:
		return PackedVector3Array()
	var corner := Vector3(p.cell.x - _home.x + BACK, _up(p.cell), p.cell.y - _home.y + BACK)
	if p.what == "tower":
		return tower_shade(p.about, corner)
	if p.what == "gate":
		return gate_shade(p.about, corner)
	var castle: bool = p.item.data.get("owner", "") == "castle"
	return shade(p.cell, func(c: Vector2i) -> String: return drawn_at(town, c), func(c: Vector2i) -> bool: return outside(town, c, castle), Vector3(p.cell.x - _home.x + BACK, _up(p.cell), p.cell.y - _home.y + BACK))


## A cell of wall as the sun needs it: a side for each edge that is open, up to the parapet, a card for its merlon, and its top; a little inside of what
## is seen, or it would lie in its own shadow. `at`: the corner of the cell.
static func shade(cell: Vector2i, kind: Callable, out: Callable, at: Vector3) -> PackedVector3Array:
	var v := PackedVector3Array()
	var mid := at + Vector3(0.5, 0.0, 0.5)
	for d in SIDES:
		if String(kind.call(cell + d)) in ["wall", "tower"]:
			continue
		var outer := bool(out.call(cell + d))
		var way := Vector3(absi(d.y), 0.0, absi(d.x))
		if d == SOUTH or d == EAST or outer:  # (the far side of a wall without a parapet: the others and the top do)
			_card(v, mid + Vector3(d.x, 0.0, d.y) * 0.47 - way * 0.5, way, -UNDER, PARAPET if outer else WALK - 0.05)
		if outer:
			_card(v, mid + Vector3(d.x, 0.0, d.y) * 0.527 - way * 0.28, way * 0.56, PARAPET - 0.1, MERLONS)
	var a := at + Vector3(0.0, WALK - 0.06, 0.0)
	v.append_array([a, a + Vector3.RIGHT, a + Vector3(1, 0, 1), a, a + Vector3(1, 0, 1), a + Vector3.BACK])
	return v


static func tower_shade(about: Dictionary, at: Vector3) -> PackedVector3Array:
	var v := PackedVector3Array()
	var wide: bool = about.rect.size.x > 2
	var mid := at + Vector3(about.rect.size.x * 0.5, 0.0, about.rect.size.y * 0.5)
	var r := 1.32 if wide else 0.87
	var deck := (6.0 if wide else 5.6) if about.gate else 5.5 if wide else 5.0
	var roof: bool = wide or about.gate
	var steps := [[r, -UNDER], [r, deck - 0.3], [r + 0.1, deck - 0.3], [r + 0.1, deck + SILL]]
	if roof:
		var q := r + 0.10 - 0.42
		steps.append_array([[q, deck + SILL], [q, deck + 0.95], [q + 0.24, deck + 0.95], [0.0, deck + 2.17 + 0.62 * q]])
	else:
		steps.append([0.0, deck - 0.05])
	for i in 8:
		var a := Vector3(sin(TAU * i / 8.0), 0.0, cos(TAU * i / 8.0))
		var b := Vector3(sin(TAU * (i + 1) / 8.0), 0.0, cos(TAU * (i + 1) / 8.0))
		for k in steps.size() - 1:
			var r0: float = steps[k][0]
			var r1: float = steps[k + 1][0]
			var h0 := Vector3.UP * float(steps[k][1])
			var h1 := Vector3.UP * float(steps[k + 1][1])
			v.append_array([mid + a * r0 + h0, mid + b * r0 + h0, mid + b * r1 + h1])
			if r1 > 0.0:
				v.append_array([mid + a * r0 + h0, mid + b * r1 + h1, mid + a * r1 + h1])
		_card(v, mid + a.lerp(b, 0.5).normalized() * (r + 0.09) - (b - a).normalized() * 0.25, (b - a).normalized() * 0.5, deck + SILL - 0.05, deck + 0.74)
	return v


## The arch: what hangs over the way, its merlons.
static func gate_shade(about: Dictionary, at: Vector3) -> PackedVector3Array:
	var v := PackedVector3Array()
	var along_x: bool = about.rect.size.x > about.rect.size.y
	var x := Vector3.RIGHT if along_x else Vector3.BACK
	var z := Vector3.BACK if along_x else Vector3.RIGHT
	var long := float(maxi(about.rect.size.x, about.rect.size.y))
	for s: float in [0.08, 0.92]:
		_card(v, at + z * s, x * long, 3.76, 5.2)
		_card(v, at + z * s, x * long * 0.17, 3.0, 3.76)
		_card(v, at + z * s + x * long * 0.83, x * long * 0.17, 3.0, 3.76)
		for i in int(long):
			_card(v, at + z * (s * 1.2 - 0.1) + x * (i + 0.22), x * 0.56, 5.1, 5.64)
	var a := at + z * 0.08 + Vector3.UP * 4.84
	v.append_array([a, a + x * long, a + x * long + z * 0.84, a, a + x * long + z * 0.84, a + z * 0.84])
	return v


static func _card(v: PackedVector3Array, from: Vector3, along: Vector3, low: float, high: float) -> void:
	var a := from + Vector3.UP * low
	var up := Vector3.UP * (high - low)
	v.append_array([a, a + along, a + along + up, a, a + along + up, a + up])


# --- what it hides ----------------------------------------------------------------------------------------------------------------

## Tells SetLayer, who keeps the list, of every straight stretch of wall there is.
func _know_covers() -> void:
	if _houses == null:
		return
	_new_cells = false
	var list: Array[ScreenSieve.Cover] = []
	for way: Vector2i in [EAST, SOUTH]:
		for k: Variant in all:
			if not k is Vector2i:
				continue
			var c: Vector2i = k
			if all.has(c - way) or not all.has(c + way):
				continue
			var hides := Hides.new()
			hides.fading = _fading
			var n := 0
			while all.has(c + way * n):
				hides.cells.append(c + way * n)
				n += 1
			hides.boxes.append(AABB(Vector3(c.x, _up(c) - UNDER, c.y), Vector3(n if way == EAST else 1, WALK + UNDER, n if way == SOUTH else 1)))
			list.append(hides)
	_houses.set_others(list)
