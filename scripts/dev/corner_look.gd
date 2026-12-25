class_name CornerLook
extends RefCounted
## The finished corner (docs/plans/world_rebuild, S2-37): with --corner=1 the inn on the market square of seed 7's home city stands as
## the owner is shown it, dressed by hand from data/world3d/corner.json. Only what is seen changes; the game knows nothing of it.
##   godot --path . -- --view3d=1 --corner=1 --seed=7 --cell=21,-12 --still=1 --hour=11 [--doors=open]

const FILE := "res://data/world3d/corner.json"
const STEP := 0.24  # units along the kerb from one plant of a bed to the next

static var _on := -1
static var _cfg := {}


static func on() -> bool:
	if _on < 0:
		_on = 1 if OS.get_cmdline_user_args().has("--corner=1") else 0
	return _on == 1


static func make() -> CornerLook:
	return CornerLook.new() if on() else null


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _cfg


static func leaves_out(kind: String) -> bool:
	return on() and (cfg().without as Array).has(kind)


static func plants(code: String, as_ever: Array) -> Array:
	return cfg().plants.get(code, as_ever) if on() else as_ever


## False while the houses it wants to change are not there yet. The things are told to every layer as if the town had made them, so that
## the lamps shine.
func set_up(view: World3DView) -> bool:
	var world := view.world
	if world.generator.world_seed != int(cfg().seed):
		return true
	for layer: Variant in view.layers:
		if layer is SetLayer and not _restyle(layer):
			return false
	for t: Dictionary in cfg().things:
		var item := world.item_3d("prop", Vector2i(t.cell[0], t.cell[1]), t)
		view._on_item_made(item.chunk, item)
	for r: Array in cfg().beds:
		view.add_child(_bed(view, Rect2i(r[0], r[1], r[2], r[3])))
	view.add_child(_foot(view))
	return true


func _restyle(houses: SetLayer) -> bool:
	var found := []
	for s: Dictionary in cfg().style:
		var lot: SetLayer.Lot = houses._at.get(Vector2i(s.cell[0], s.cell[1]))
		if lot == null:
			return false
		found.append([lot, s.style])
	for f: Array in found:
		var lot: SetLayer.Lot = f[0]
		var item := lot.item.duplicate()
		item.data = _with_lantern(lot.b, f[1])
		houses._free(lot)
		houses.add_item(item)
	return true


## The house in another style, with a lantern at its door.
static func _with_lantern(b: Dictionary, style: String) -> Dictionary:
	var out := b.duplicate()
	for i in 600:
		out["vseed"] = int(b.get("vseed", 0)) + i
		if KitHouse.style_of(out) == style and bool(BuildingKit.look(out).get("lantern", false)) and bool(BuildingKit.look(out).get("porch", false)):
			return out
	return KitHouse.in_style(b, style)


## Flowers in patches along the inside of an island's kerb: white in front, then roses, tall ones and small bushes behind.
static func _bed(view: World3DView, rect: Rect2i) -> Node3D:
	var gen := view.world.generator
	var sets := {"rose": [], "white": [], "tall": [], "green": []}
	for line: Dictionary in view.ground.kerb.rings_in(Rect2(rect)):
		for i in int(line.long / STEP):
			var dice := func(n: int) -> float: return gen.cell_random(Vector2i(rect.position.x * 1000 + i, rect.position.y), n)
			if gen.cell_random(Vector2i(int(i * STEP / 2.2), rect.position.y), 303) > 0.72:  # a gap
				continue
			var on := KerbLines.place(line, i * STEP)
			var in_ward := Vector2(-on[1].y, on[1].x)
			if not view.ground.is_turf(Vector2i((on[0] + in_ward * 0.9).floor())):
				in_ward = -in_ward
			for row in 2:
				var roll: float = dice.call(304 + row * 10)
				var what := ("white" if roll < 0.5 else "rose") if row == 0 else ("tall" if roll < 0.30 else ("green" if roll < 0.52 else ""))
				if what == "":
					continue
				var far: Vector2 = {"white": Vector2(0.42, 0.62), "rose": Vector2(0.60, 0.95), "tall": Vector2(1.0, 1.3), "green": Vector2(1.05, 1.5)}[what]
				var big: Vector2 = {"white": Vector2(0.72, 1.05), "rose": Vector2(0.80, 1.25), "tall": Vector2(0.75, 1.1), "green": Vector2(0.38, 0.62)}[what]
				var p: Vector2 = on[0] + in_ward * lerpf(far.x, far.y, dice.call(301 + row * 10))
				var at := Iso3D.place(rect.position, 0.0) + Vector3(p.x - rect.position.x - 0.5, 0.0, p.y - rect.position.y - 0.5)
				at.y = Iso3D.up_of_px(gen.height_at(Vector2i(p.floor())) * Heights.level_px())
				sets[what].append(Transform3D(Basis(Vector3.UP, dice.call(306 + row * 10) * TAU).scaled(Vector3.ONE * lerpf(big.x, big.y, dice.call(305 + row * 10))), at))
	return _plant(sets, "Bed")


## What grows in the joint between a wall and the paving.
static func _foot(view: World3DView) -> Node3D:
	var gen := view.world.generator
	var sets := {"white": [], "rose": [], "green": [], "tall": []}
	for l: Array in cfg().foot:
		var a := Vector2(l[0], l[1])
		var b := Vector2(l[2], l[3])
		for i in int(a.distance_to(b) / 0.26):
			var dice := func(n: int) -> float: return gen.cell_random(Vector2i(i, int(a.x * 7.0)), n)
			var roll: float = dice.call(320)
			var what := "white" if roll < 0.30 else ("rose" if roll < 0.62 else ("green" if roll < 0.74 else "tall"))
			var p := a.move_toward(b, (i + dice.call(321) * 0.6) * 0.26)
			var at := Iso3D.place(Vector2i(p.floor()), 0.0) + Vector3(fposmod(p.x, 1.0) - 0.5, 0.0, fposmod(p.y, 1.0) - 0.5)
			at.y = Iso3D.up_of_px(gen.height_at(Vector2i(p.floor())) * Heights.level_px())
			var size: float = {"white": 0.62, "rose": 0.70, "green": 0.36, "tall": 0.72}[what] * lerpf(0.8, 1.15, dice.call(322))
			sets[what].append(Transform3D(Basis(Vector3.UP, dice.call(323) * TAU).scaled(Vector3.ONE * size), at))
	return _plant(sets, "Foot")


static func _plant(sets: Dictionary, title: String) -> Node3D:
	var out := Node3D.new()
	out.name = title
	for what: String in sets:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = Pieces3D.mesh_of("tr_bush_green" if what == "green" else "tr_bed_" + what)
		mm.instance_count = sets[what].size()
		for i in mm.instance_count:
			mm.set_instance_transform(i, sets[what][i])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = Pieces3D.leaf_material()
		out.add_child(mi)
	out.add_child(_earth(sets))
	return out


## The earth and the shade under them.
static func _earth(sets: Dictionary) -> MultiMeshInstance3D:
	var all: Array[Transform3D] = []
	for what: String in sets:
		for t: Transform3D in sets[what]:
			all.append(Transform3D(Basis.from_scale(Vector3.ONE * t.basis.x.length() * (1.5 if what == "green" else 0.95)), t.origin + Vector3.UP * PieceLayer.LIFT))
	return PieceLayer.shade(all)

