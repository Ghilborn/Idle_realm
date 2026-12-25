class_name Grey3D
extends RefCounted
## Stand-ins for the layers of World3DView that nobody has built yet: plain blocks in the right place and size, lit like
## everything else. Each goes as soon as the file of the real layer exists (World3DView.LAYERS); the real ones owe it nothing.

const STOREY := 2.14
## Tile -> [library picture, tone, height of the block that stands on it, its width]
const GROUND := {
	WorldGenerator.Tile.GRASS: ["turf", Vector3(0.56, 0.50, 0.42), 0.0, 0.0],
	WorldGenerator.Tile.TALL_GRASS: ["grass", Vector3(0.44, 0.42, 0.36), 0.0, 0.0],
	WorldGenerator.Tile.SAND: ["dirt", Vector3(0.50, 0.46, 0.40), 0.0, 0.0],
	WorldGenerator.Tile.WATER: ["sand_wet", Vector3(0.12, 0.20, 0.26), 0.0, 0.0],
	WorldGenerator.Tile.MARSH: ["swamp_mud", Vector3(0.30, 0.36, 0.30), 0.0, 0.0],
	WorldGenerator.Tile.TREE: ["turf", Vector3(0.50, 0.46, 0.38), 1.9, 0.34],
	WorldGenerator.Tile.ROCK: ["turf", Vector3(0.50, 0.46, 0.38), 0.5, 0.7],
	WorldGenerator.Tile.OUTCROP: ["scree", Vector3(0.5, 0.5, 0.5), 1.2, 1.0],
	WorldGenerator.Tile.ROAD: ["cobbles", Vector3(0.62, 0.57, 0.52), 0.0, 0.0],
}
const OTHER := ["dirt", Vector3(0.44, 0.42, 0.38), 0.0, 0.0]
const GREY := Vector3(0.55, 0.54, 0.52)

static var _lib := {}
static var _mat: ShaderMaterial


static func make(layer: String) -> WorldLayer3D:
	match layer:
		"Ground3D":
			return Ground.new()
		"SetLayer":
			return Houses.new()
		"PieceLayer":
			return Things.new()
		"ActorLayer":
			return People.new()
	return WorldLayer3D.new()


static func library() -> Dictionary:
	if _lib.is_empty():
		_lib = JSON.parse_string(FileAccess.get_file_as_string(GroundPatch.LIB))
	return _lib


static func material() -> ShaderMaterial:
	if _mat == null:
		_mat = SetLibrary.set_material()
		_mat.set_shader_parameter("stored", false)
	return _mat


static func drop_material() -> void:
	_mat = null


## Collects flat faces with a library picture on them into one mesh.
class Faces:
	var at := PackedVector3Array()
	var way := PackedVector3Array()
	var tangent := PackedFloat32Array()
	var tone := PackedColorArray()
	var uv := PackedVector2Array()

	## A face with the corner `o` and the sides `u`, `v` (seen from where u x v points away from).
	func face(o: Vector3, u: Vector3, v: Vector3, picture: String, colour: Vector3) -> void:
		var about: Dictionary = Grey3D.library()[picture]
		var n := v.cross(u).normalized()
		var t := u.normalized()
		var c := Color(colour.x, colour.y, colour.z, (float(about.layer) + 0.5) / 64.0)
		var span := float(about.span)
		for k: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			var p := o + u * k.x + v * k.y
			at.append(p)
			way.append(n)
			tangent.append_array([t.x, t.y, t.z, 1.0])
			tone.append(c)
			uv.append(Vector2(p.dot(t), p.dot(v.normalized())) / span)

	## The top and the two sides that the camera sees, and the two others for the shadow.
	func block(a: Vector3, size: Vector3, picture: String, colour: Vector3) -> void:
		var x := Vector3(size.x, 0, 0)
		var y := Vector3(0, size.y, 0)
		var z := Vector3(0, 0, size.z)
		face(a + y, x, z, picture, colour)
		face(a + z + y, x, -y, picture, colour)
		face(a + x + z + y, -z, -y, picture, colour)
		face(a + x + y, -x, -y, picture, colour)
		face(a + y, z, -y, picture, colour)

	## A gable roof over the rectangle, the ridge along its longer side.
	func roof(a: Vector3, size: Vector2, picture: String, colour: Vector3) -> void:
		var along := Vector3(size.x, 0, 0)
		var over := Vector3(0, 0, size.y)
		if size.y > size.x:
			var swap := along
			along = over
			over = swap
		var up := Vector3(0, over.length() * 0.42, 0)
		if size.y > size.x:
			face(a + along, -along, over / 2 + up, picture, colour)
			face(a + over, along, -over / 2 + up, picture, colour)
		else:
			face(a, along, over / 2 + up, picture, colour)
			face(a + over + along, -along, -over / 2 + up, picture, colour)
		for end: Vector3 in [a, a + along]:  # the gables, both ways round
			for turn: Array in [[end, end + over], [end + over, end]]:
				var p: Vector3 = turn[0]
				var q: Vector3 = turn[1]
				var c := Color(Grey3D.GREY.x, Grey3D.GREY.y, Grey3D.GREY.z, 0.5 / 64.0)
				var n := ((q - p).cross(end + over / 2 + up - p)).normalized() * -1.0
				for v: Vector3 in [p, q, end + over / 2 + up]:
					at.append(v)
					way.append(n)
					tangent.append_array([1.0, 0.0, 0.0, 1.0])
					tone.append(c)
					uv.append(Vector2(v.x + v.z, v.y) / 3.0)

	func mesh() -> ArrayMesh:
		var m := ArrayMesh.new()
		if at.is_empty():
			return m
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = at
		a[Mesh.ARRAY_NORMAL] = way
		a[Mesh.ARRAY_TANGENT] = tangent
		a[Mesh.ARRAY_COLOR] = tone
		a[Mesh.ARRAY_TEX_UV] = uv
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		return m

	func node() -> MeshInstance3D:
		var mi := MeshInstance3D.new()
		mi.mesh = mesh()
		mi.material_override = Grey3D.material()
		return mi


## One flat square per cell, with a plain block for every tree and rock.
class Ground extends WorldLayer3D:
	const ROWS := 4  # rows of cells in one go

	var _nodes := {}  # chunk -> MeshInstance3D
	var _half := {}  # chunk -> [Faces, next row]

	func load_chunk(chunk: Vector2i) -> bool:
		var n := world.chunk_size
		var origin := chunk * n
		if not _half.has(chunk):
			_half[chunk] = [Faces.new(), 0]
		var f: Faces = _half[chunk][0]
		var from: int = _half[chunk][1]
		for y in range(from, mini(n, from + ROWS)):
			for x in n:
				_cell(f, origin + Vector2i(x, y), Vector3(x, 0, y))
		_half[chunk][1] = from + ROWS
		if from + ROWS < n:
			return false
		_half.erase(chunk)
		free_node(chunk)
		var mi := f.node()
		mi.position = Iso3D.at(origin) - Vector3(0.5, 0.0, 0.5)
		add_child(mi)
		_nodes[chunk] = mi
		return true

	func _cell(f: Faces, cell: Vector2i, at: Vector3) -> void:
		var about: Array = GROUND.get(world.view_tile(cell), OTHER)
		at.y = Iso3D.up_of_px(world.generator.height_at(cell) * Heights.level_px())
		f.face(at, Vector3.RIGHT, Vector3.BACK, about[0], about[1])
		if at.y > 0.0:  # the two sides of a raised cell that can be seen
			f.face(at + Vector3.BACK, Vector3.RIGHT, Vector3.DOWN * at.y, "cliff", GREY)
			f.face(at + Vector3(1, 0, 1), Vector3.FORWARD, Vector3.DOWN * at.y, "cliff", GREY)
		if float(about[2]) > 0.0:
			var wide: float = about[3]
			f.block(at + Vector3((1.0 - wide) / 2.0, 0, (1.0 - wide) / 2.0), Vector3(wide, about[2], wide), "bark" if wide < 0.5 else "cliff", GREY)

	func free_node(chunk: Vector2i) -> void:
		if _nodes.has(chunk):
			(_nodes[chunk] as Node).queue_free()
			_nodes.erase(chunk)

	func free_chunk(chunk: Vector2i) -> void:
		_half.erase(chunk)
		free_node(chunk)

	func refresh(chunk: Vector2i, _rect: Rect2i) -> void:
		_half.erase(chunk)
		while not load_chunk(chunk):
			pass

	func is_ready(chunk: Vector2i) -> bool:
		return _nodes.has(chunk)

	func finish() -> void:
		Grey3D.drop_material()


## A finished building where the town has one, else a block with a roof; whoever the hero is in opens.
class Houses extends WorldLayer3D:
	var _sets: Array[SetNode] = []
	var _waiting: Array[Node3D] = []  # holders whose set still loads
	var _open: Node3D

	func wants(kind: String) -> bool:
		return kind == "building"

	func add_item(item: Dictionary) -> Variant:
		var b: Dictionary = item.data
		var r: Rect2i = b.rect
		var holder := Node3D.new()
		holder.set_meta("rect", r)
		holder.set_meta("chunk", item.chunk)
		var id := String(b.get("set", ""))
		if id != "" and not SetCatalogue.info(id).is_empty():
			holder.set_meta("data", b)
			SetLibrary.request(id, SetLibrary.plan_of(_side(b)))
			_waiting.append(holder)
			add_child(holder)
			return holder
		holder.position = Iso3D.at(r.position) - Vector3(0.5, 0.0, 0.5) + Vector3.UP * Iso3D.up_of_px(int(b.get("level", 0)) * Heights.level_px())
		var high := STOREY * maxi(1, int(b.get("box_stories", b.get("stories", 1))))
		var size := Vector2(r.size)
		var whole := Faces.new()
		whole.block(Vector3(0.05, 0, 0.05), Vector3(size.x - 0.1, high, size.y - 0.1), "plaster", GREY)
		whole.roof(Vector3(-0.2, high, -0.2), size + Vector2(0.4, 0.4), "slate", GREY)
		var low := Faces.new()
		low.block(Vector3.ZERO, Vector3(size.x, 0.02, size.y), "planks", GREY)
		low.block(Vector3.ZERO, Vector3(size.x, high, 0.2), "plaster", GREY)
		low.block(Vector3.ZERO, Vector3(0.2, high, size.y), "plaster", GREY)
		if b.has("door"):
			var d := Vector2((b.door as Vector2i) - r.position)
			var flat: bool = int(d.y) == r.size.y - 1 or int(d.y) == 0
			var mark := Vector3(d.x + 0.2, 0, d.y + 0.06) if flat else Vector3(d.x + 0.06, 0, d.y + 0.2)
			whole.block(mark, Vector3(0.6, 1.5, 0.9) if flat else Vector3(0.9, 1.5, 0.6), "oak", GREY)
		for f: Faces in [whole, low]:
			holder.add_child(f.node())
		(holder.get_child(1) as Node3D).visible = false
		add_child(holder)
		return holder

	func _side(b: Dictionary) -> String:
		return String({"+y": "S", "+x": "E", "-y": "N", "-x": "W"}.get(b.get("door_side", "+y"), "S"))

	func drop_item(item: Dictionary, made: Variant) -> void:
		_waiting.erase(made)
		_sets = _sets.filter(func(s: SetNode) -> bool: return s.get_parent() != made)
		if _open == made:
			_open = null
		for ch in (made as Node).get_children():
			if ch is SetNode:
				ch.queue_free()  # (it leaves the light grid only when it goes by itself)
		super.drop_item(item, made)

	func is_ready(chunk: Vector2i) -> bool:
		return not _waiting.any(func(h: Node3D) -> bool: return h.get_meta("chunk") == chunk)

	func step(_delta: float) -> void:
		for holder in _waiting:
			var b: Dictionary = holder.get_meta("data")
			if SetLibrary.ready(String(b.set), SetLibrary.plan_of(_side(b))):
				_waiting.erase(holder)
				var s := SetNode.new()
				s.clock = view.clock
				s.setup(String(b.set), _side(b), (b.rect as Rect2i).position, int(b.get("sid", 0)))
				s.position.y = Iso3D.up_of_px(int(b.get("level", 0)) * Heights.level_px())
				holder.add_child(s)
				s.join(view.grid)
				_sets.append(s)
				_open = null
				break  # one a frame
		for s in _sets:
			s.lamps = float(view.clock.now.lamps)
		var inside: Node3D = null
		for ch: Node3D in get_children():
			if (ch.get_meta("rect") as Rect2i).has_point(hero.cell) and not ch.is_queued_for_deletion():
				inside = ch
		if inside != _open:
			_show(_open, false)
			_show(inside, true)
			_open = inside

	func _show(holder: Node3D, open: bool) -> void:
		if holder == null or not is_instance_valid(holder) or holder.get_child_count() == 0:
			return
		if holder.get_child(0) is SetNode:
			(holder.get_child(0) as SetNode).open("in" if open else "closed")
		else:
			(holder.get_child(0) as Node3D).visible = not open
			(holder.get_child(1) as Node3D).visible = open


## Walls as blocks; everything loose as a small box.
class Things extends WorldLayer3D:
	func wants(kind: String) -> bool:
		return kind in ["wall", "prop", "kerb", "pier"]

	func add_item(item: Dictionary) -> Variant:
		var d: Dictionary = item.data
		var f := Faces.new()
		var from: Vector2i = item.cell
		match item.kind:
			"wall":
				from = (d.rect as Rect2i).position
				f.block(Vector3.ZERO, Vector3(d.rect.size.x, 3.4, d.rect.size.y), "castle", GREY)
			"kerb":
				f.block(Vector3(0.05, 0, 0.05), Vector3(0.9, 0.12, 0.9), "castle", GREY)
			"pier":
				return null  # (its shape is told in S5; the planks are water in the ground)
			_:
				var wide := 0.6 * maxi(1, int(d.get("size", 1)))
				if String(d.get("kind", "")).contains("fence"):
					f.block(Vector3(0.0, 0, 0.42), Vector3(1.0, 0.8, 0.16), "oak", GREY)
				else:
					f.block(Vector3(0.5 - wide / 2, 0, 0.5 - wide / 2), Vector3(wide, 0.7, wide), "oak", GREY)
		var mi := f.node()
		mi.position = Iso3D.at(from, Iso3D.up_of_px(world.generator.height_at(from) * Heights.level_px())) - Vector3(0.5, 0.0, 0.5)
		add_child(mi)
		return mi


## The hero as a body (where there is a screen); everybody else as a plain figure of the right height.
class People extends WorldLayer3D:
	var _bodies := {}  # Walker or Animal -> Node3D
	var _hero_body: Actor3D
	var _dressed: Array = []
	var _shape: ArrayMesh

	func setup(the_view: World3DView) -> void:
		super.setup(the_view)
		var pill := CapsuleMesh.new()
		pill.radius = 0.22
		pill.height = 1.65
		var a := pill.get_mesh_arrays()
		var tone := PackedColorArray()
		tone.resize((a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
		tone.fill(Color(GREY.x, GREY.y, GREY.z, (float(Grey3D.library().cloth.layer) + 0.5) / 64.0))
		a[Mesh.ARRAY_COLOR] = tone
		_shape = ArrayMesh.new()
		_shape.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		world.child_entered_tree.connect(_came)
		world.child_exiting_tree.connect(_went)
		for n in world.get_children():
			_came(n)

	func _came(n: Node) -> void:
		if not (n is Walker or n is Animal) or _bodies.has(n):
			return
		if n == hero and DisplayServer.get_name() != "headless":
			_hero_body = Actor3D.new()
			_hero_body.clock = view.clock
			_bodies[n] = _hero_body
		else:
			var mi := MeshInstance3D.new()
			mi.mesh = _shape
			mi.material_override = Grey3D.material()
			_bodies[n] = mi
		add_child(_bodies[n])

	func _went(n: Node) -> void:
		if _bodies.has(n):
			if n == hero:
				_hero_body = null
			(_bodies[n] as Node).queue_free()
			_bodies.erase(n)

	func step(delta: float) -> void:
		for n: Node2D in _bodies:
			if n == hero and _hero_body != null:
				continue
			var body: Node3D = _bodies[n]
			body.visible = n.visible
			body.position = Iso3D.from_px(n.position, view.zero, Iso3D.up_of_px((n as Walker).lift()) if n is Walker else 0.0) + Vector3.UP * 0.82
		if _hero_body == null:
			return
		var look := [hero.female, hero.equipment.duplicate(), hero.hair_style, hero.skin_color, hero.hair_color, hero._held_tool]
		if look != _dressed:
			_dressed = look
			_hero_body.dress(hero.female, hero.equipment, hero.hair_style, hero.skin_color, hero.hair_color, hero._held_tool)
		var at := view.place_of(hero)
		_hero_body.cell_pos = Vector2(at.x + Iso3D.origin.x - 0.5, at.z + Iso3D.origin.y - 0.5)
		_hero_body.height = at.y
		_hero_body.facing = hero._facing
		_hero_body.house = null
		for s: Node in view.get_node("SetLayer").get_children():
			if s.get_child_count() > 0 and s.get_child(0) is SetNode and (s.get_child(0) as SetNode).state != "closed":
				_hero_body.house = s.get_child(0)
		_hero_body.play(hero._walk_anim() if hero.state == Walker.State.WALKING else (hero._work_anim if hero.state == Walker.State.WORKING else "stance"))
		_hero_body.step(delta)

	func finish() -> void:
		if is_instance_valid(world):
			world.child_entered_tree.disconnect(_came)
			world.child_exiting_tree.disconnect(_went)
