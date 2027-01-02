extends Node3D
## Pictures of the trees, hedges and bushes, and the count of their draw calls (stages/stage_2.md, S2-14).
##   godot --path . --resolution 1080x1620 res://tools/world3d/pieces/trees_look.tscn -- --shot=/tmp/trees --looks=day,night,blocky
##       [--view=sheet|family|levels|lane|street|hero|sixty|one|side] [--px=97] [--many=8] [--zoom=1.0] [--wind=0.35] [--level=0]
## sheet: every piece, with a person for its size. levels: near, middle and far side by side. lane: a village lane by a lamp.
## one: each kind close up with its name, both sizes and a person; --only=Oak,Birch. hero: a crown between the hero and the camera. sixty: 60 trees; prints what they cost.

const LOOKS := {"day": [12.0, 0.0], "morning": [8.0, 0.0], "golden": [18.4, 0.0], "night": [22.0, 0.0], "blocky": [12.0, 0.0625],
	"fine": [12.0, 0.03], "coarse": [12.0, 0.125], "blocky_night": [22.0, 0.0625]}
const CLOSE := {"Oak": ["tr_oak_a", "tr_oak_b"], "Birch": ["tr_birch_a", "tr_birch_b"], "Willow": ["tr_willow_a", "tr_willow_b"], "Pine": ["tr_pine_a", "tr_pine_b"], "OakAges": ["tr_oak_young", "tr_oak_old"], "BirchAges": ["tr_birch_young", "tr_birch_old"], "WillowAges": ["tr_willow_young", "tr_willow_old"], "PineAges": ["tr_pine_young", "tr_pine_old"], "Hedge": [], "Bushes": ["tr_bush_hazel", "tr_bush_rose"]}
const TREES := ["tr_oak_a", "tr_oak_b", "tr_birch_a", "tr_birch_b", "tr_willow_a", "tr_willow_b"]

var args := {}
var clock := SkyClock.new()
var grid := LightGrid.new()
var cam := Camera3D.new()
var pieces: Pieces3D
var middle := Vector2.ZERO
var people: Array[Actor3D] = []


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	if args.has("autumn"):
		Pieces3D.leaf_material().set_shader_parameter("autumn", float(args.autumn))
	var we := WorldEnvironment.new()
	we.environment = SkyClock.film()
	add_child(we)
	clock.environment = we.environment
	clock.sun = SkyClock.make_sun()
	add_child(clock.sun)
	add_child(grid)
	add_child(cam)
	Iso3D.origin = Vector2i.ZERO
	Quality3D.apply(int(args.get("quality", "5")), get_viewport(), clock, grid)
	RenderingServer.global_shader_parameter_set("w3_wind", Vector4(0.8, 0.6, float(args.get("wind", "0.35")), 0.6))
	pieces = Pieces3D.new()
	pieces.level = int(args.get("level", "0"))
	add_child(pieces)
	var road := func(_c: Vector2i) -> int: return GroundBlend.GRASS
	var view: String = args.get("view", "sheet")
	if view == "side":
		await _side(we.environment)
		get_tree().quit()
		return
	if view == "one":
		for kind: String in CLOSE:
			if not args.has("only") or kind in String(args.only).split(","):
				await _close(kind)
		get_tree().quit()
		return
	match view:
		"family":
			_family()
		"levels":
			_levels()
		"lane":
			road = _lane()
		"street":
			road = _street()
		"hero":
			_hero()
		"sixty":
			_sixty()
		_:
			_sheet()
	pieces.build()
	_ground(road)
	pieces.position.y = -0.1
	for look: String in String(args.get("looks", "day")).split(","):
		await _picture(look)
	if view == "sixty" or view == "street":
		await _cost()
	get_tree().quit()


## A place on the screen in units (right, down) from the middle -> the ground.
func _spot(right: float, down: float) -> Vector3:
	return Vector3(middle.x + right * 0.7071 + down * 1.4142, 0.0, middle.y - right * 0.7071 + down * 1.4142)


func _person(p: Vector3, look := "common", woman := false) -> void:
	var a := Actor3D.new()
	add_child(a)
	a.clock = clock
	a.dress(woman, HeroLook.dress({}, look, woman))
	a.cell_pos = Vector2(p.x - 0.5, p.z - 0.5)
	a.height = -0.1
	a.play("stance")
	people.append(a)


func _sheet() -> void:
	var rows := [[-5.0, [["tr_oak_a", -5.0], ["tr_birch_a", 0.4], ["tr_oak_b", 5.4]]],
		[2.6, [["tr_willow_a", -4.6], ["tr_oak_b", 1.2], ["tr_birch_b", 6.0]]], [5.4, [["tr_bush_hazel", 3.6], ["tr_bush_rose", 6.0]]]]
	for r: Array in rows:
		for t: Array in r[1]:
			pieces.put(t[0], _spot(t[1], r[0]), 20.0)
	var c := _spot(-4.8, 8.2)
	c = Vector3(roundf(c.x), 0, roundf(c.z))
	for i in 5:
		pieces.put("tr_hedge", c + Vector3(i, 0, 0), 180.0 * (i % 2))
	pieces.put("tr_hedge_corner", c + Vector3(5, 0, 0))
	pieces.put("tr_hedge", c + Vector3(5, 0, 1), 90.0)
	pieces.put("tr_hedge_end", c + Vector3(5, 0, 2), -90.0)
	_person(_spot(1.2, 6.2))
	for p: Vector3 in [_spot(1.6, 7.4), _spot(-1.6, 1.2)]:
		grid.add(Vector2(p.x, p.z), Color(3.2, 1.75, 0.75) * 1.2, 8.5)


## The four kinds of tree together with the hero, for a phone: --px=97 is the game's own zoom.
func _family() -> void:
	for t: Array in [["tr_oak_a", -1.75, -1.9, 20.0], ["tr_birch_a", 3.5, -1.4, 0.0], ["tr_birch_a", -3.4, 6.8, 30.0], ["tr_willow_a", 1.9, 7.4, float(args.get("turn", "0"))]]:
		pieces.put(t[0], _spot(t[1], t[2] * 1.0), t[3])
	_person(_spot(0.4, 0.5))
	for p: Vector3 in [_spot(-0.4, 0.9), _spot(-1.9, 8.0)]:
		grid.add(Vector2(p.x, p.z), Color(3.2, 1.75, 0.75) * 1.2, 8.5)


func _levels() -> void:
	for i in 3:
		var p := Pieces3D.new()
		p.level = i
		add_child(p)
		p.position.y = -0.1
		var j := 0
		for id: String in String(args.get("ids", "tr_oak_a,tr_birch_b,tr_bush_rose")).split(","):
			p.put(id, _spot(-6.4 + i * 6.4, -2.6 + j * 3.2), 20.0)
			j += 1
		p.build()


func _lane() -> Callable:
	middle = Vector2(0, 0)
	for t: Array in [["tr_oak_a", -6.2, -3.4, 0.0], ["tr_willow_a", 5.6, -5.0, 70.0], ["tr_birch_a", 7.6, 0.2, 10.0], ["tr_birch_b", 6.3, 1.5, 200.0], ["tr_oak_b", -5.4, 2.6, 40.0],
			["tr_bush_rose", -2.9, 2.5, 0.0], ["tr_bush_hazel", 4.0, -1.2, 90.0], ["tr_birch_a", 0.4, -6.6, 0.0], ["tr_birch_b", 2.0, -6.2, 80.0], ["tr_bush_hazel", -7.4, 4.6, 0.0],
			["tr_oak_b", -5.6, 9.4, 120.0], ["tr_birch_b", 5.9, 8.4, 60.0], ["tr_oak_b", 1.6, 9.9, 0.0], ["tr_bush_rose", 3.4, 6.0, 90.0]]:
		pieces.put(t[0], _spot(t[1], t[2]), t[3])
	for i in 9:
		if i != 4:
			pieces.put("tr_hedge", Vector3(-6.0 + i, 0, -2.5), 180.0 * (i % 2))
	pieces.put("tr_hedge_end", Vector3(3.0, 0, -2.5))
	_person(Vector3(1.0, 0, 0.6))
	_person(Vector3(1.9, 0, 0.1), "common", true)
	for p: Vector2 in [Vector2(-0.4, -1.6), Vector2(7.0, 2.4)]:
		grid.add(p, Color(3.2, 1.75, 0.75) * 1.3, 8.5)
	return func(c: Vector2i) -> int: return Ground3D.MAIN_STREET if c.y >= -1 and c.y <= 2 else GroundBlend.GRASS


## The street with oaks on both sides that a phone shows at the game's own zoom: --many=8 of them.
func _street() -> Callable:
	middle = Vector2(0.5, 0.5)
	var many := int(args.get("many", "8"))
	var at := [[-3.0, -4.6, 0], [4.2, -5.0, 1], [-4.4, 5.4, 1], [2.9, 6.4, 0], [-8.6, -6.0, 1], [9.4, -3.6, 0], [8.0, 7.6, 1], [-10.4, 6.6, 0], [0.6, -9.6, 1], [-2.6, 11.0, 1]]
	for i in mini(many, at.size()):
		pieces.put(String(args.get("ids", "tr_oak_a,tr_oak_b")).split(",")[at[i][2]], Vector3(at[i][0], 0, at[i][1]), 20.0 + i * 77.0, 1.0 - 0.04 * (i % 3))
	_person(Vector3(1.0, 0, 0.6))
	_person(Vector3(1.9, 0, 0.1), "common", true)
	for p: Vector2 in [Vector2(-1.4, -2.3), Vector2(6.0, 3.3)]:
		grid.add(p, Color(3.2, 1.75, 0.75) * 1.3, 8.5)
	return func(c: Vector2i) -> int: return Ground3D.MAIN_STREET if c.y >= -1 and c.y <= 2 else GroundBlend.GRASS


## The game's own ground: the approved grass and paving, with the kerb between them.
func _ground(kind_at: Callable) -> Node3D:
	var all := Node3D.new()
	add_child(all)
	var g := Ground3D.new()
	g.low = -0.1
	all.add_child(g)
	g.setup_made(Rect2i(-3, -3, 6, 6), kind_at)
	g.work(middle, 0)
	var kerb := Kerb3D.new()
	kerb.lines = KerbLines.new(func(c: Vector2i) -> int: return KerbLines.PAVED if kind_at.call(c) == Ground3D.MAIN_STREET else KerbLines.LOOSE)
	kerb.position.y = -0.1
	all.add_child(kerb)
	for y in range(-2, 2):
		for x in range(-2, 2):
			kerb.load_chunk(Vector2i(x, y))
	return all


func _hero() -> void:
	_person(Vector3(0, 0, 0))
	pieces.put("tr_oak_a", Vector3(1.9, 0, 1.6), 30.0)
	pieces.put("tr_willow_b", Vector3(-4.0, 0, 3.2), 0.0)
	pieces.put("tr_birch_a", Vector3(3.6, 0, -3.8), 0.0)
	RenderingServer.global_shader_parameter_set("w3_hero", Vector4(0, -0.1, 0, 2.5))


func _sixty() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in 60:
		pieces.put(TREES[i % TREES.size()], _spot((i % 8 - 3.5) * 4.1 + rng.randf_range(-1, 1), (i / 8 - 3.5) * 4.0 + rng.randf_range(-1, 1)), rng.randf_range(0, 360), rng.randf_range(0.9, 1.1))


func _aim(zoom: float) -> void:
	Iso3D.aim(cam, Vector3(middle.x, 0, middle.y), 1280.0 / zoom)


func _picture(look: String) -> void:
	var l: Array = LOOKS[look]
	RenderingServer.global_shader_parameter_set("w3_voxel", l[1])
	clock.apply(clock.at(l[0]))
	grid.strength = 0.3 + 0.7 * float(clock.now.lamps) if l[0] > 18.0 else 0.0
	var many := {"sheet": 1.08, "sixty": 0.72, "hero": 1.9, "levels": 1.45}
	_aim(float(args.get("zoom", "1")) * float(many.get(args.get("view", "sheet"), 1.5)))
	if args.has("px"):
		Iso3D.aim(cam, Vector3(middle.x, 0, middle.y), DisplayServer.window_get_size().y / float(args.px) * Iso3D.PX)
	for i in 5:
		for a in people:
			a.step(0.14)
		grid.step(0.3, middle)
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var path := "%s_%s.png" % [args.get("shot", "/tmp/trees"), look]
	get_viewport().get_texture().get_image().save_png(path)
	print("SHOT ", path, " calls ", _calls(), " triangles ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))


func _calls() -> int:
	return RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)


## Draw calls and triangles with the trees less those without them: the picture and the sun's shadows together.
func _cost() -> void:
	var got: Array[Vector2i] = []
	for on: bool in [true, false]:
		pieces.visible = on
		for i in 4:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		got.append(Vector2i(_calls(), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)))
	var d := got[0] - got[1]
	print("SIXTY %s: %d trees, %d draw calls, %d triangles, level %d" % ["OK" if d.x <= 20 and (pieces.count() == 60 or args.view == "street") else "FAIL", pieces.count(), d.x, d.y, pieces.level])


## One kind, as large as the window allows, on plain grass.
func _close(kind: String) -> void:
	for a in people:
		a.queue_free()
	people.clear()
	pieces.free()
	pieces = Pieces3D.new()
	pieces.level = int(args.get("level", "0"))
	add_child(pieces)
	pieces.position.y = -0.1
	var box := Rect2()  # what is seen, in units on the screen: right and up
	if kind == "Hedge":
		var cells := {}  # a garden's edge: all four corners, a gap in front and one behind
		for x in 7:
			for z in 5:
				if (x in [0, 6] or z in [0, 4]) and not Vector2i(x, z) in [Vector2i(3, 4), Vector2i(6, 1)]:
					cells[Vector2i(x - 3, z - 2)] = true
		var laid := Hedges3D.plan(cells)
		for c: Vector2i in laid:
			pieces.put(laid[c][0], Vector3(c.x, 0, c.y), laid[c][1])
		Pieces3D.about()["tr_bush_green"] = Pieces3D.about()["tr_bush_hedge"]
		pieces.put("tr_bush_green", Vector3(-0.9, 0, 0.1), 20.0)  # (the bush that it has to match)
		_person(Vector3(0.9, 0, 0.3))
		box = Rect2(-4.0, -2.9, 8.0, 5.9)
	else:
		var big := _seen(CLOSE[kind][0])
		var small := _seen(CLOSE[kind][1])
		pieces.put(CLOSE[kind][0], _spot(0, 0), 20.0)
		var next := big.end.x + 0.9
		_person(_spot(next, 0.5))
		next += 0.9 - small.position.x
		pieces.put(CLOSE[kind][1], _spot(next, 0), 20.0)
		small.position.x += next
		box = big.merge(small)
	pieces.build()
	var ground := _ground(func(_c: Vector2i) -> int: return GroundBlend.GRASS)
	var words := Label.new()
	words.text = kind
	words.add_theme_font_size_override("font_size", 44)
	words.add_theme_constant_override("outline_size", 12)
	words.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.6))
	words.position = Vector2(28, 20)
	add_child(words)
	var l: Array = LOOKS[args.get("looks", "day")]
	RenderingServer.global_shader_parameter_set("w3_voxel", l[1])
	clock.apply(clock.at(l[0]))
	grid.strength = 0.0
	var window := get_viewport().get_visible_rect().size
	var high := maxf(box.size.y + 1.5, (box.size.x + 0.7) * window.y / window.x)
	if args.has("px"):  # so many pixels a unit: 97 is the game's own zoom on a phone 1080 wide
		high = DisplayServer.window_get_size().y / float(args.px)
	Iso3D.aim(cam, Vector3.ZERO, high * Iso3D.PX)
	cam.position += cam.basis.x * box.get_center().x + cam.basis.y * (box.get_center().y - 0.15)
	cam.position += cam.basis.x * float(args.get("right", "0")) + cam.basis.y * float(args.get("up", "0"))
	for i in 5:
		for a in people:
			a.step(0.14)
		grid.step(0.3, Vector2.ZERO)
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var path := "%s_%s.png" % [args.get("shot", "/tmp/one"), kind.to_lower()]
	get_viewport().get_texture().get_image().save_png(path)
	print("SHOT ", path)
	ground.queue_free()
	words.queue_free()


## One piece on black, seen level from the side, beside pictures of real trees: --only=tr_willow_a [--turn=20] [--px=100]
func _side(e: Environment) -> void:
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color.BLACK
	e.fog_enabled = false
	pieces.put(args.get("only", "tr_willow_a"), Vector3.ZERO, float(args.get("turn", "20")))
	pieces.build()
	var tall := (Pieces3D.mesh_of(args.get("only", "tr_willow_a"), pieces.level).get_aabb()).size.y
	var under := MeshInstance3D.new()  # (nothing of what lies below the ground is seen)
	var box := BoxMesh.new()
	box.size = Vector3(30.0, 4.0, 30.0)
	under.mesh = box
	var black := StandardMaterial3D.new()
	black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	black.albedo_color = Color.BLACK
	under.material_override = black
	under.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	under.position.y = -2.1
	add_child(under)
	var l: Array = LOOKS[args.get("looks", "morning")]
	clock.apply(clock.at(l[0]))
	grid.strength = 0.0
	Iso3D.aim(cam, Vector3.ZERO, DisplayServer.window_get_size().y / float(args.get("px", "110")) * Iso3D.PX)
	cam.near = 0.1
	cam.far = 200.0
	cam.rotation = Vector3(0.0, PI / 4.0, 0.0)
	cam.position = Vector3(0.0, tall * 0.5, 0.0) + cam.basis.z * 40.0
	for i in 5:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var path := "%s_side.png" % args.get("shot", "/tmp/tree")
	get_viewport().get_texture().get_image().save_png(path)
	print("SHOT ", path)


## How much of the screen a piece takes, in units right and up from its foot.
func _seen(id: String) -> Rect2:
	var turn := Basis(Vector3.UP, deg_to_rad(20.0))
	var look := Basis.from_euler(Iso3D.TILT * PI / 180.0)
	var out := Rect2()
	for v in Pieces3D.mesh_of(id).surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
		out = out.expand(Vector2((turn * v).dot(look.x), (turn * v).dot(look.y)))
	return out.grow(0.45) if id.contains("oak") else out  # (tufts are spread by the shader)
