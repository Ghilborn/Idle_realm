class_name FishLayer
extends WorldLayer3D
## Living fish in the waters (owner, 1 January 2027: "add fish to rivers, streams, swamps, ponds lakes and ocean shorelines, and oasis and any other water I missed"). FishLife says where
## they go; here they are drawn, all kinds in one draw: every fish is the same bare net of triangles, and fish.gdshader takes the points of its kind out of a picture of numbers (_bodies)
## and bends them. Their shades on the bed are the second draw. The waters are drawn first and the fish over them, tinted by what stands over their backs, or a river would hide them.
## Models: tools/world3d/fish. --fish3d=0 leaves them out.

const SKINS := "res://assets/world3d/fish/fish_skins.png"
const MODELS := "res://assets/world3d/fish/fish_%s.glb"
const CORNERS := 414  # of the light bodies, at most (138 triangles)

static var on := -1
static var _meshes := {}  # id -> Mesh

var life := FishLife.new()
var _swarm: MultiMeshInstance3D
var _shades: MultiMeshInstance3D
var _rows := {}  # kind -> its row in the picture of bodies
var _waters := {}  # water -> its place in the shader's list
var _wake: WakeLayer
var _float_was := Vector2.INF
var _struck := 0.0
var _feet := Vector2.INF
var _pace := 0.0


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--fish3d=0" in OS.get_cmdline_user_args())
	return on == 1


## The body of a fish.
static func mesh_of(id: String) -> Mesh:
	if _meshes.is_empty():
		for kind: String in Fishing.KINDS:
			if ResourceLoader.exists(MODELS % kind):
				var scene: Node = (load(MODELS % kind) as PackedScene).instantiate()
				for n: Node in scene.find_children("*", "MeshInstance3D", true, false):
					_meshes[String(n.name)] = (n as MeshInstance3D).mesh
				scene.free()
	return _meshes.get(id)


## The picture of a caught fish, painted from the same model: for the banner over the hero, or small for the bag. "" = there is none, the old one stays.
static func picture(id: String, small := false) -> String:
	var path := "res://assets/world3d/fish/items/%s%s.png" % [id, "_small" if small else ""]
	return path if wanted() and FishLife.about().species.has(id) and ResourceLoader.exists(path) else ""


## All light bodies as one picture of numbers: three rows for each kind (place and part, which way it looks, where on the skins), a column for each corner of its triangles.
static func _bodies(kinds: Array) -> ImageTexture:
	var data := PackedFloat32Array()
	data.resize(CORNERS * 3 * kinds.size() * 4)
	for i in kinds.size():
		var mesh := mesh_of(kinds[i])
		if mesh == null:
			continue
		var winds: bool = FishLife.about().species[kinds[i]].get("winds", false)
		var a := mesh.surface_get_arrays(0)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
		var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
		var part: PackedVector2Array = a[Mesh.ARRAY_TEX_UV2]
		var index: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		for c in mini(index.size(), CORNERS):
			var p := index[c]
			var at := (i * 3 * CORNERS + c) * 4
			data[at] = v[p].x
			data[at + 1] = v[p].y
			data[at + 2] = v[p].z
			data[at + 3] = part[p].x + (2.0 if part[p].y < 0.5 else 0.0) + (4.0 if winds else 0.0)  # (2 more: it lies on its side; 4 more: it winds like an eel)
			at += CORNERS * 4
			data[at] = n[p].x
			data[at + 1] = n[p].y
			data[at + 2] = n[p].z
			at += CORNERS * 4
			data[at] = uv[p].x
			data[at + 1] = uv[p].y
	return ImageTexture.create_from_image(Image.create_from_data(CORNERS, kinds.size() * 3, false, Image.FORMAT_RGBAF, data.to_byte_array()))


func setup(the_view: World3DView) -> void:
	super(the_view)
	if not wanted():
		return
	var a := FishLife.about()
	life.rng.seed = hash([world.generator.world_seed, "fish"])
	life.sound = _sound
	life.in_the_way = _by_rock
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/fish.gdshader")
	m.render_priority = 2
	m.set_shader_parameter("skins", load(SKINS))
	m.set_shader_parameter("foam", load(Water3D.SEA % "foam"))
	m.set_shader_parameter("bodies", _bodies((a.species as Dictionary).keys()))
	for k: String in a.species:
		_rows[k] = _rows.size()
	var tones := PackedVector4Array()
	var glares := PackedVector2Array()
	for k: String in a.waters:
		var w: Dictionary = a.waters[k]
		_waters[k] = tones.size()
		tones.append(Vector4(w.tone[0], w.tone[1], w.tone[2], w.hides))
		glares.append(Vector2(w.glare, w.get("light", 1.0)))
	m.set_shader_parameter("waters", tones)
	m.set_shader_parameter("glares", glares)
	var net: Array = []
	net.resize(Mesh.ARRAY_MAX)
	var nothing := PackedVector3Array()
	nothing.resize(CORNERS)
	net[Mesh.ARRAY_VERTEX] = nothing
	var bare := ArrayMesh.new()
	bare.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, net)
	_swarm = _many(bare, m)
	m = ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/fish_shade.gdshader")
	m.render_priority = -1  # (under the water)
	_shades = _many(AmbientLife._quad(), m)


func _many(mesh: Mesh, stuff: Material) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = int(FishLife.about().most)
	mm.visible_instance_count = 0
	mm.custom_aabb = AABB(Vector3(-4096, -64, -4096), Vector3(8192, 128, 8192))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = stuff
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi


## FishLife.sound: the water at a place.
func _sound(p: Vector2) -> Array:
	var c := Vector2i(p.floor())
	var g := view.ground
	if g == null or _wake == null or absi(c.x) > 45000 or g.kind_drawn(c) == Ground3D.NOTHING or view.house_at(c) != null:
		return []
	var w := _wake._water_at(p)
	if w.is_empty():
		return []
	var deep := float(w[0]) - g.height_at(p)
	if deep < 0.12:
		return []
	for bad: Vector2i in Water3D.foul:  # (nothing lives in the black water before a grotto)
		if p.distance_to(Vector2(bad)) < float(Water3D.foul[bad]):
			return []
	return [w[0], deep, w[1], water_kind(world.generator, c)]


## Stones and cattails stand in ponds and in the surf, not in rivers.
func _by_rock(p: Vector2) -> bool:
	var gen := world.generator
	var c := Vector2i(p.floor())
	if gen.ponds != null and gen.ponds.brooks != null and gen.ponds.brooks.at(c) == 1:
		return water_kind(gen, c) == "stream" and gen.tile_at(c) == WorldGenerator.Tile.WATER  # (the gravel that a stream carries into its pond)
	p -= Vector2(0.5, 0.5)
	c = Vector2i(p.round())
	if gen.tile_at(c) == WorldGenerator.Tile.WATER and not gen.is_ocean(c) and gen.region_value(c * 2, 9) > 0.50:  # (the cattails along an overgrown bank)
		for o in ShoreLayer.ROUND:
			if gen.tile_at(c + o) != WorldGenerator.Tile.WATER:
				return true
	for y in range(-1, 2):
		for x in range(-1, 2):
			var q := c + Vector2i(x, y)
			if Vector2(q).distance_to(p) > 0.9 or gen.tile_at(q) != WorldGenerator.Tile.WATER:
				continue
			if gen.is_ocean(q):
				if gen.cell_random(q, 181) <= 0.05:  # (StrandLayer's in the surf)
					return true
				continue
			var square := Vector2i(floori(q.x / float(ShoreLayer.GROUP)), floori(q.y / float(ShoreLayer.GROUP)))  # (ShoreLayer's in ponds)
			if q == square * ShoreLayer.GROUP + Vector2i(1 + int(gen.cell_random(square, 171) * (ShoreLayer.GROUP - 1)), 1 + int(gen.cell_random(square, 172) * (ShoreLayer.GROUP - 1))):
				return true
	return false


## What kind of water a cell is for the fish that live there ("" for none): Fishing's kinds, and streams too narrow for the large ones.
static func water_kind(gen: WorldGenerator, c: Vector2i) -> String:
	if gen.ponds != null and gen.ponds.brooks != null and gen.ponds.brooks.at(c) == 1:
		for b in gen.ponds.brooks.round_(Rect2(Vector2(c), Vector2.ZERO)):
			var f := b.field(Vector2(c))
			if f.x < 0.15:
				return "ocean" if b.sea and f.y < 1.0 else "river" if b.sea else "stream"
	return Fishing.water_kind(gen, c)


func step(delta: float) -> void:
	if not wanted():
		return
	if _wake == null:
		for l: Node in view.layers:
			if l is WakeLayer:
				_wake = l
	var here := view.ground_of(hero.cell)
	var there := Quality3D.step > 0 and not hero.in_dungeon() and view.house_at(hero.cell) == null and absi(here.x) < 45000
	visible = there
	if not there or delta <= 0.0:
		return
	var at := view.place_of(hero)
	var o := Vector2(Iso3D.origin)
	var feet := Vector2(at.x, at.z) + o
	_pace = lerpf(_pace, feet.distance_to(_feet) / delta if _feet != Vector2.INF and feet.distance_to(_feet) < 2.0 else 0.0, 1.0 - exp(-delta * 6.0))
	_feet = feet
	var shy := float(FishLife.about().shy)
	var feared: Array = [[feet, shy * (0.55 if _pace < 0.3 else 1.0), 1.0]]
	if Boat3D.aboard != null:
		feared[0][1] = 1.9
	_struck -= delta
	if not Fishing3D.stir.is_empty():  # his float: where it strikes, and where a hooked one tears about
		var s := Fishing3D.stir[0]
		if Fishing3D.stir[1].z < -0.25:
			_float_was = Vector2(s.x, s.y)
			_struck = 0.25
	if _struck > 0.0:
		feared.append([_float_was, 2.1, 0.9])
	life.step(minf(delta, 0.1), feet, feared)
	for f in life.fish:
		if f.splash > 0.0 and _wake != null and _wake.has_method("_splash"):
			_wake._splash(f.at - o, Vector2.ZERO, float(life.water_at(f.at)[0]) if not life.water_at(f.at).is_empty() else f.up, f.splash * clampf(f.size, 0.5, 1.4))
			f.splash = 0.0
	_show(o)


func _show(o: Vector2) -> void:
	var n := 0
	var a := FishLife.about()
	var mm := _swarm.multimesh
	for f in life.fish:
		var w := life.water_at(f.at)
		if w.is_empty() or n >= mm.instance_count:
			continue
		var turn := Basis(Vector3.UP, PI * 0.5 - f.head)
		var nose := Basis(Vector3.RIGHT, -f.pitch)
		mm.set_instance_transform(n, Transform3D((turn * nose).scaled_local(Vector3.ONE * f.size), Vector3(f.at.x - o.x, f.up, f.at.y - o.y)))
		mm.set_instance_custom_data(n, Color(fmod(f.beat, TAU), f.swing * float(a.species[f.kind].get("sway", 1.0)), f.bend, f.there))
		mm.set_instance_color(n, Color(float(w[0]) - f.up, _waters[f.water], _rows[f.kind], 1.0 if f.leap > 0.0 else 0.0))
		var bed := float(w[0]) - float(w[1])
		var off := Vector3.ZERO
		if view.clock.now.has("sun_dir"):
			var way: Vector3 = view.clock.now.sun_dir
			if way.y < -0.2:
				off = Vector3(way.x, 0.0, way.z) / -way.y * minf(f.up - bed, 0.5)
		_shades.multimesh.set_instance_transform(n, Transform3D(turn.scaled_local(Vector3(f.size * 0.30, 1.0, f.size * 0.95)), Vector3(f.at.x - o.x + off.x, bed + 0.03, f.at.y - o.y + off.z)))
		_shades.multimesh.set_instance_custom_data(n, Color(f.there, 0, 0, 0))
		n += 1
	for mi: MultiMeshInstance3D in [_swarm, _shades]:
		mi.multimesh.visible_instance_count = n
		mi.visible = n > 0


func refresh(_chunk: Vector2i, _rect: Rect2i) -> void:
	life.forget()


func load_chunk(_chunk: Vector2i) -> bool:
	life.forget()
	return true


func finish() -> void:
	_meshes.clear()
