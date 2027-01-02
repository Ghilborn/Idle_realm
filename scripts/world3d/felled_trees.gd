class_name FelledTrees
extends Node3D
## A tree that the hero fells (S4-02): it shivers under his axe, tips over in 1.2 seconds, strikes the ground with dust and leaves, loses its leaves and
## is gone. Its stump fades out soon after it, with the chips round it. Then the place is
## empty until the tree grows back: first a young one, then the tree itself.
## The game's own record says which trees are down (ResourceNodes); nothing here changes it. For all that stands on a cell of trees: those of meadow and wood, palms and Joshua trees
## (Plants3D), the dead trees of the swamp (SwampLayer), whose thickets go and come in a flurry of leaves. Not for the giant oak: it stays, and high mushrooms are not chopped. WoodLayer owns it. --felled=0 switches it off.

const FALL := 1.2  # seconds from the first crack to the ground
const LIES := 3.2  # seconds after which its leaves go
const SINKS := 4.3  # and the trunk
const GONE := 5.3
const STAYS := 6.3  # the stump, and it fades in
const FADES := 3.0  # seconds
const LOOK := 1.0  # seconds from one look at the game's record to the next
const REACH := 34  # cells round the hero where stumps are shown
const YOUNG_FROM := 0.5  # share of the time a tree takes to grow back from which on a young one stands there
const GROWS := 1.8  # seconds in which the young tree becomes the old one
const WAYS := 12  # directions a tree may fall in
const HIT := 0.52  # share of the axe's swing at which it strikes
const LEAVES := {"oak": Color(0.17, 0.26, 0.05), "birch": Color(0.27, 0.33, 0.07), "pine": Color(0.10, 0.16, 0.06), "willow": Color(0.22, 0.28, 0.10), "palm": Color(0.16, 0.26, 0.07)}
## What is not made by trees_town.py and has a material of its own: how thick its trunk is in its own units, how many of them are a unit of the world, what flies off it.
## And where it is cut, if that is not as everywhere (above its roots). It is stiff: it comes to lie on its crown, and crumbles away.
const STIFF := {"de_joshua": [0.28, 1.0, Color(0.20, 0.24, 0.10)], "de_joshua_b": [0.17, 1.0, Color(0.20, 0.24, 0.10)],
	"sw_dead": [0.24, 1.15, Color(0.16, 0.14, 0.09), 0.70]}
const DEAD := Color(0.27, 0.22, 0.16)  # inside a tree long dead

static var on := -1
static var _stuff: ShaderMaterial  # of the stumps
static var _fall: ShaderMaterial  # of the tree that falls
static var _cuts := {}  # [piece, level] -> what TreeCut made, as meshes
static var _splinter: ArrayMesh
static var _faint := {}  # shader -> the same, for what fades
static var _crumbles := {}  # shader -> the same, for what crumbles
static var _tumbles := {}  # piece -> its material while it falls

var view: World3DView
var plants: Plants3D
var swamp: SwampLayer
var down := {}  # cell -> {id, way: where it fell}
var scraps := Scraps3D.new()
var falling := {}  # the one tree that stands under his axe or falls: {cell, id, t (-1 = it stands), ...}
var felled := 0  # since the start
var _bare := {}  # cells of the swamp whose thicket is cut down
var _wait_first := 1  # (what was down when the game began goes without a flurry)
var _growing := {}  # cell -> {id, t}
var _fading := {}  # cell -> {t, nodes, stuffs}: stumps that go
var _wait := 0.0
var _tasks := {}  # [piece, level] -> [number of the worker's task, its result]
var _stumps := {}  # piece -> MultiMeshInstance3D
var _young := {}  # piece -> MultiMeshInstance3D
var _strips: MultiMeshInstance3D
var _seen := MeshInstance3D.new()
var _shade := MeshInstance3D.new()
var _dust: MultiMesh
var _dust_stuff := ShaderMaterial.new()
var _dust_left := 0.0
var _actors: ActorLayer
var _phase := 0.0
var _shiver := 0.0  # seconds since the last stroke


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--felled=0" in OS.get_cmdline_user_args())
	return on == 1


## leaf.gdshader with its part for what is cut.
static func _shader() -> Shader:
	var s := Shader.new()
	s.code = "#define FELLED\n" + (preload("res://shaders/world3d/leaf.gdshader") as Shader).code.replace("instance uniform", "uniform")
	return s


static func stuff() -> ShaderMaterial:
	if _stuff == null:
		_stuff = Pieces3D.leaf_material().duplicate()
		_stuff.shader = _shader()
		_fall = _stuff.duplicate()
	return _stuff


func setup(the_view: World3DView) -> void:
	name = "FelledTrees"
	view = the_view
	stuff()
	add_child(scraps)
	for mi: MeshInstance3D in [_seen, _shade]:
		mi.visible = false
		mi.lod_bias = 64.0  # (a Joshua tree would lose its heads)
		add_child(mi)
	_seen.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	_shade.layers = FrontLayer.BOTH
	var card := QuadMesh.new()
	card.size = Vector2.ONE
	_dust_stuff.shader = preload("res://shaders/world3d/hero_dust.gdshader")
	_dust_stuff.render_priority = 2
	_dust_stuff.set_shader_parameter("life", 1.9)
	_dust_stuff.set_shader_parameter("large", 2.7)
	card.material = _dust_stuff
	_dust = MultiMesh.new()
	_dust.transform_format = MultiMesh.TRANSFORM_3D
	_dust.use_colors = true
	_dust.use_custom_data = true
	_dust.mesh = card
	_dust.instance_count = 54
	var mi := MultiMeshInstance3D.new()
	mi.name = "Dust"
	mi.multimesh = _dust
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-4096, -64, -4096), Vector3(8192, 128, 8192))
	_dust.visible_instance_count = 0
	add_child(mi)


# --- the meshes --------------------------------------------------------------------------------------------------------

static func level() -> int:
	return 1 if Quality3D.step <= Plants3D.LIGHT else 0


static func _whole(id: String, lev: int) -> Mesh:
	return _model(id, lev) if is_stiff(id) else Plants3D.light_mesh(id, 1) if lev == 1 else Pieces3D.mesh_of(id, 0)


static func can(id: String) -> bool:
	return is_stiff(id) or Pieces3D.about().has(id) and String(Pieces3D.about()[id].get("kind", "")) in LEAVES


static func _family(id: String) -> String:
	return id.left(7) if id.begins_with("sw_") else id


static func is_stiff(id: String) -> bool:
	return STIFF.has(_family(id))


static func _model(id: String, lev: int) -> Mesh:
	if id.begins_with("sw_"):
		return SwampKit.dead_tree(int(id.get_slice("_", 2)))
	return Pieces3D.mesh_of(id, lev)


## What it is drawn with while it stands.
static func _own(id: String) -> ShaderMaterial:
	if id.begins_with("sw_"):
		return RockLayer.stuff()
	return Plants3D.solid_material(String(Pieces3D.about()[id].array)) if is_stiff(id) else Pieces3D.leaf_material()


## And while it falls: the same, but it can crumble (`crumble` 0 to 1).
static func _falling_stuff(id: String) -> ShaderMaterial:
	if not is_stiff(id):
		return _fall
	if not _tumbles.has(id):
		var m := _own(id).duplicate() as ShaderMaterial
		if not _crumbles.has(m.shader):
			var s := Shader.new()
			s.code = crumbling(m.shader.code)
			_crumbles[m.shader] = s
		m.shader = _crumbles[m.shader]
		_tumbles[id] = m
	return _tumbles[id]


static func crumbling(code: String) -> String:
	code = code.replace("instance uniform float dissolve", "uniform float dissolve")  # (the cut face beside it knows no such switch)
	return code.replace("void fragment() {", "uniform float crumble = 0.0;\nvoid fragment() {\n\tif (crumble > 0.0 && fract(sin(dot(floor((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz * 18.0), vec3(12.9898, 78.233, 37.719))) * 43758.5453) < crumble * 1.02) {\n\t\tdiscard;\n\t}")


## How far a tree reaches to its sides and how high it is, in its own units.
static func _big(id: String) -> Vector2:
	if not id.begins_with("sw_"):
		return Plants3D.size_of(id)
	var box := _model(id, 1).get_aabb()
	return Vector2(maxf(maxf(-box.position.x, box.end.x), maxf(-box.position.z, box.end.z)), box.end.y)


static func _trunk(id: String) -> float:
	return float(STIFF[_family(id)][0]) if is_stiff(id) else float(Pieces3D.about()[id].trunk)


static func cut_high(id: String) -> float:
	var s: Array = STIFF.get(_family(id), [])
	return float(s[3]) if s.size() > 3 else TreeCut.height(_trunk(id) / (float(s[1]) if not s.is_empty() else 1.0)) * (float(s[1]) if not s.is_empty() else 1.0)


static func _tone(id: String) -> Color:
	return STIFF[_family(id)][2] if is_stiff(id) else LEAVES[String(Pieces3D.about()[id].kind)]


func tree_on(cell: Vector2i) -> Array:
	var out := plants.tree_on(cell)
	return swamp.tree_on(cell) if out.is_empty() and swamp != null else out


## The two halves of a tree, cut by a worker; {} until it has finished. `now`: wait for it.
func cut_of(id: String, lev: int, now := false) -> Dictionary:
	var key := [id, lev]
	if _cuts.has(key):
		return _cuts[key]
	if not _tasks.has(key):
		var a := _model(id, lev).surface_get_arrays(0)  # (with the wood on its far side: it will be seen)
		var thick := _trunk(id)
		var stiff := is_stiff(id)
		var unit: float = STIFF[_family(id)][1] if stiff else 1.0
		var high := cut_high(id)
		var whole := stiff or String(Pieces3D.about()[id].kind) == "palm"
		var flesh := DEAD if id.begins_with("sw_") else Color(0, 0, 0, 0)
		var out := {}
		_tasks[key] = [WorkerThreadPool.add_task(func() -> void: out.merge(TreeCut.cut(a, high, thick, whole, stiff, unit, flesh))), out]
	if not now and not WorkerThreadPool.is_task_completed(_tasks[key][0]):
		return {}
	WorkerThreadPool.wait_for_task_completion(_tasks[key][0])
	var made: Dictionary = _tasks[key][1]
	_tasks.erase(key)
	made.points = made.top[Mesh.ARRAY_VERTEX]
	made.stump = TreeCut.mesh(made.stump, made.get("caps", []))
	made.top = TreeCut.mesh(made.top, made.get("top_caps", []))
	if is_stiff(id):
		for k: String in ["stump", "top"]:
			(made[k] as ArrayMesh).surface_set_material(0, _own(id) if k == "stump" else _falling_stuff(id))
			(made[k] as ArrayMesh).surface_set_material(1, _stuff)
	_cuts[key] = made
	return made


# --- every frame -------------------------------------------------------------------------------------------------------

func step(delta: float) -> void:
	if plants == null:
		for l in view.layers:
			if l is PieceLayer:
				plants = (l as PieceLayer)._plants
			elif l is ActorLayer:
				_actors = l
			elif l is SwampLayer:
				swamp = l
		if plants == null:
			return
	_watch(delta)
	_wait -= delta
	if swamp != null and swamp.changed:
		swamp.changed = false
		_wait = 0.0
	if _wait <= 0.0:
		_wait = LOOK
		look()
	_step_growing(delta)
	_step_fading(delta)
	scraps.step(delta)
	if _dust_left > 0.0:
		_dust_left -= delta
		_dust_stuff.set_shader_parameter("now", scraps.now)
		if _dust_left <= 0.0:
			_dust.visible_instance_count = 0


static func _is_down(s: Dictionary, now: float) -> bool:
	return int(s.left) <= 0 and not s.has("removed") and now < float(s.regrow_at)


## Which trees round the hero are down now, by the game's own record (which is only read).
func look() -> void:
	var hero := view.hero
	var state: Dictionary = view.world.resources._state
	var near := Rect2i(hero.cell - Vector2i.ONE * REACH, Vector2i.ONE * REACH * 2)
	var now := {}
	var bare := {}
	for cell: Vector2i in state:
		if not near.has_point(cell) or not _is_down(state[cell], hero.clock) or cell == falling.get("cell"):
			continue
		var tree := tree_on(cell)
		if tree.is_empty() and swamp != null and swamp.thicket_on(cell) != Vector3.INF:
			bare[cell] = true
			if not _bare.has(cell) and _wait_first <= 0:
				_flurry(swamp.thicket_on(cell))
		if tree.is_empty() or not can(tree[0]):
			continue
		var was: Dictionary = down.get(cell, {})
		now[cell] = was if not was.is_empty() else {"id": tree[0], "way": Vector2.from_angle(TAU * view.world.generator.cell_random(cell, 151))}
		now[cell].tree = tree[1]
		var ago := view.world.resources.regrow_seconds - (float(state[cell].regrow_at) - hero.clock)  # seconds since it fell
		now[cell].share = ago / maxf(view.world.resources.regrow_seconds, 1.0)
		if ago >= STAYS and not now[cell].has("bare"):
			now[cell].bare = true
			if ago < STAYS + FADES:
				_fade(cell, now[cell], ago - STAYS)
	for cell: Vector2i in down:
		if not now.has(cell) and near.has_point(cell) and cell != falling.get("cell") and not tree_on(cell).is_empty():
			_growing[cell] = {"id": down[cell].id, "t": 0.0}
	if down.has(falling.get("cell")):  # (its stump is there as soon as it tips)
		now[falling.cell] = down[falling.cell]
	down = now
	_bare = bare
	_wait_first -= 1
	_tell()
	_draw_stumps()


func _tell() -> void:
	if plants == null:
		return
	var out := {}
	for cell: Vector2i in down:
		out[cell] = true
	for cell: Vector2i in _growing:
		out[cell] = true
	if not falling.is_empty():
		out[falling.cell] = true
	var bare := {}
	for cell: Vector2i in down:
		if down[cell].has("bare") and (not _fading.has(cell) or float(_fading[cell].t) > FADES * 0.5) and float(down[cell].share) < YOUNG_FROM:
			bare[cell] = true
	plants.leave_out(out, bare)
	if swamp != null:
		out.merge(_bare)
		swamp.leave_out(out)


## A thicket is cut down.
func _flurry(at: Vector3) -> void:
	for i in 26:
		var way := Vector2.from_angle(TAU * _dice(i, 50)) * (0.4 + 1.3 * _dice(i, 51))
		scraps.throw(at + Vector3(way.x * 0.3, 0.2 + 0.9 * _dice(i, 52), way.y * 0.3), 0.4, Vector3(way.x, 1.0 + 1.8 * _dice(i, 53), way.y), 0.09 + 0.07 * _dice(i, 54), Color(0.10, 0.17, 0.09).lerp(Color(0.20, 0.22, 0.10), _dice(i, 55)), false, 0.1 * _dice(i, 56))


func _many(of: Dictionary, id: String, mesh: Mesh, stuff_: Material, sun: bool) -> MultiMeshInstance3D:
	if not of.has(id):
		var mi := MultiMeshInstance3D.new()
		mi.name = id
		mi.multimesh = MultiMesh.new()
		mi.multimesh.transform_format = MultiMesh.TRANSFORM_3D
		mi.material_override = stuff_  # (null: each part has its own)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if sun else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		of[id] = mi
	(of[id] as MultiMeshInstance3D).multimesh.mesh = mesh
	return of[id]


func _put(mi: MultiMeshInstance3D, list: Array) -> void:
	var mm := mi.multimesh
	if mm.instance_count < list.size():
		mm.instance_count = list.size() + 8
	for i in mm.instance_count:
		mm.set_instance_transform(i, list[mini(i, list.size() - 1)] if not list.is_empty() else Transform3D())
	mm.visible_instance_count = list.size()
	mi.visible = not list.is_empty()


func _draw_stumps() -> void:
	var stumps := {}
	var young := {}
	var strips: Array = []
	for cell: Vector2i in down:
		var d: Dictionary = down[cell]
		if not d.has("bare"):
			if not stumps.has(d.id):
				stumps[d.id] = []
			stumps[d.id].append(d.tree)
			strips.append(_strip(d.tree, cut_of(d.id, 0, true), d.way))
		if float(d.share) > YOUNG_FROM and WoodLayer.is_tree(view.world.generator, cell):
			if not young.has(d.id):
				young[d.id] = []
			young[d.id].append(_young_at(d.id, d.tree, (float(d.share) - YOUNG_FROM) / (1.0 - YOUNG_FROM)))
	for id: String in _stumps:
		if not stumps.has(id):
			_put(_stumps[id], [])
	for id: String in stumps:
		_put(_many(_stumps, id, cut_of(id, 0, true).stump, null if is_stiff(id) else _stuff, true), stumps[id])
	for id: String in _young:
		if not young.has(id):
			_put(_young[id], [])
	for id: String in young:
		_put(_many(_young, id, _model(id, 1) if is_stiff(id) else Plants3D.light_mesh(young_of(id), 2), _own(id), false), young[id])
	if _strips == null and not strips.is_empty():
		if _splinter == null:
			_splinter = TreeCut.splinters()
		_strips = _many({}, "splinters", _splinter, _stuff, false)
	if _strips != null:
		_put(_strips, strips)


## Where the splinters stand on a stump: across the way the tree fell.
static func _strip(tree: Transform3D, cut: Dictionary, way: Vector2) -> Transform3D:
	var size := tree.basis.x.length()
	var at := tree * Vector3(cut.middle.x, cut.high, cut.middle.y)
	return Transform3D(Basis(Vector3.UP, atan2(way.x, way.y)).scaled(Vector3.ONE * float(cut.wide) * size), at)


## What grows back first: the young one of its kind, or a small copy of the tree itself where there is none.
static func young_of(id: String) -> String:
	return "tr_%s_young" % id.get_slice("_", 1) if WoodLayer.has_ages() and WoodLayer.AGES.has(id.get_slice("_", 1)) else id


## The young tree where the old one stood. `grown`: 0 to 1.
func _young_at(id: String, tree: Transform3D, grown: float) -> Transform3D:
	var size := lerpf(0.34, 0.95, grown) if young_of(id) != id else lerpf(0.16, 0.40, grown)
	return Transform3D(tree.basis.scaled(Vector3.ONE * size), tree.origin)


# --- a stump that goes ------------------------------------------------------------------------------------------------

static func fainting(code: String) -> String:
	code = code.replace("instance uniform", "uniform")
	var i := code.find("render_mode ") + "render_mode ".length()
	code = code.insert(i, "depth_draw_always, ")
	return code.replace("void fragment() {", "uniform float faint = 1.0;\nvoid fragment() {\n\tif (faint < fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715)))) && IN_SHADOW_PASS) {\n\t\tdiscard;\n\t}\n\tALPHA = faint;")


static func _faint_stuff(of: ShaderMaterial) -> ShaderMaterial:
	if not _faint.has(of.shader):
		var s := Shader.new()
		s.code = fainting(of.shader.code)
		_faint[of.shader] = s
	var m := of.duplicate() as ShaderMaterial
	m.shader = _faint[of.shader]
	return m


## This stump and its splinters fade from now on (`t`: for so long already).
func _fade(cell: Vector2i, d: Dictionary, t: float) -> void:
	var cut := cut_of(d.id, 0, true)
	if _splinter == null:
		_splinter = TreeCut.splinters()
	var wood := _faint_stuff(_stuff)
	var f := {"t": t, "nodes": [], "stuffs": [wood]}
	for part in 2:
		var mi := MeshInstance3D.new()
		mi.mesh = _splinter if part else cut.stump
		mi.transform = _strip(d.tree, cut, d.way) if part else d.tree
		if part == 0 and is_stiff(d.id):
			f.stuffs.append(_faint_stuff(_own(d.id)))
			mi.set_surface_override_material(0, f.stuffs[1])
			mi.set_surface_override_material(1, wood)
		else:
			mi.material_override = wood
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if part else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		add_child(mi)
		f.nodes.append(mi)
	_fading[cell] = f


func _step_fading(delta: float) -> void:
	for cell: Vector2i in _fading.keys():
		var f: Dictionary = _fading[cell]
		f.t += delta
		if f.t > FADES * 0.5 and f.t - delta <= FADES * 0.5:
			_tell()  # (the dark at its foot goes)
		if f.t >= FADES:
			for n: Node in f.nodes:
				n.queue_free()
			_fading.erase(cell)
			continue
		for m: ShaderMaterial in f.stuffs:
			m.set_shader_parameter("faint", 1.0 - smoothstep(0.0, 1.0, float(f.t) / FADES))


# --- a tree that has grown back ----------------------------------------------------------------------------------------

func _step_growing(delta: float) -> void:
	for cell: Vector2i in _growing.keys():
		var g: Dictionary = _growing[cell]
		var tree := tree_on(cell)
		if tree.is_empty() or g.t >= GROWS:
			if g.has("node"):
				(g.node as Node).queue_free()
			_growing.erase(cell)
			_tell()
			continue
		if not g.has("node"):
			var mi := MeshInstance3D.new()
			mi.mesh = _whole(g.id, level())
			mi.material_override = _own(g.id)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
			g.node = mi
		g.t += delta
		var k := smoothstep(0.0, 1.0, float(g.t) / GROWS)
		g.node.transform = Transform3D((tree[1] as Transform3D).basis.scaled(Vector3.ONE * lerpf(0.40, 1.0, k)), (tree[1] as Transform3D).origin)


# --- under the axe, and down -------------------------------------------------------------------------------------------

## The tree the hero is at work on, or Vector2i.MAX.
func _under_axe() -> Vector2i:
	var hero := view.hero
	if hero.state != Walker.State.WORKING or int(hero.plan.get("act", -1)) != Brain.Act.CHOP or not hero.plan.get("node") is Vector2i:
		return Vector2i.MAX
	var node: Vector2i = hero.plan.node
	return node if maxi(absi(node.x - hero.cell.x), absi(node.y - hero.cell.y)) <= 2 else Vector2i.MAX


func _watch(delta: float) -> void:
	if falling.is_empty() or falling.t < 0.0:
		var at := _under_axe()
		if not falling.is_empty():
			var s: Dictionary = view.world.resources._state.get(falling.cell, {})
			if not s.is_empty() and _is_down(s, view.hero.clock):
				_tip()
			elif at != falling.cell:
				_end()
		if falling.is_empty() and at != Vector2i.MAX:
			_begin(at)
	if not falling.is_empty():
		if falling.t < 0.0:
			_stands(delta)
		else:
			_falls(delta)


func _begin(cell: Vector2i) -> void:
	if down.has(cell) or _growing.has(cell):
		return
	var tree := tree_on(cell)
	if tree.is_empty() or not can(tree[0]):
		return
	falling = {"cell": cell, "id": tree[0], "tree": tree[1], "t": -1.0, "lev": level()}
	cut_of(tree[0], falling.lev)  # (a worker has it ready long before the last stroke)
	cut_of(tree[0], 0)  # (the stump)
	_seen.mesh = _whole(tree[0], falling.lev)
	_shade.mesh = _model(tree[0], 2 if Quality3D.step < Plants3D.SUN_ON_LEAVES else 1)
	_shade.material_override = _own(tree[0])
	_falling_stuff(tree[0]).set_shader_parameter("crumble" if is_stiff(tree[0]) else "dissolve", 0.0)
	_fall.set_shader_parameter("fronds", float(tree[0].begins_with("tr_palm")))
	var foot: Vector3 = tree[1].origin
	_fall.set_shader_parameter("stands", Vector4(foot.x, foot.y, foot.z, 1.0))
	_fall.set_shader_parameter("slope", Vector2.ZERO)
	_fall.set_shader_parameter("whip", Vector3.ZERO)
	_fall.set_shader_parameter("withered", 0.0)
	_shiver = 9.0
	_place(Transform3D())
	_tell()


func _end() -> void:
	falling = {}
	_seen.visible = false
	_shade.visible = false
	plants.others = []
	_wait = 0.0
	_tell()


## Puts the tree up, moved by `by` (in the scene).
func _place(by: Transform3D) -> void:
	var tree: Transform3D = falling.tree
	var size := tree.basis.x.length()
	var big := _big(falling.id) * size
	var at := by * tree
	_seen.transform = at
	_shade.transform = at
	_seen.visible = true
	_shade.visible = true
	# (before the hero it goes see-through like every other tree)
	var place := view.place_of(view.hero)
	var mid: Vector3 = at * Vector3(0.0, big.y * 0.5 / size, 0.0)
	var flat := maxf(big.x, absf(mid.x - at.origin.x) + absf(mid.z - at.origin.z))
	var before: bool = falling.t < FALL * 0.8 and SeeThrough.reaches(tree.origin, big.x, big.y, place, 1.0)
	if is_stiff(falling.id) and falling.t >= 0.0:  # (the cut and the rest have each their own)
		_seen.material_override = null
		_seen.layers = 1
		before = false
	else:
		var m := _falling_stuff(falling.id)
		before = before and not falling.id.begins_with("de_")  # (these open round him by themselves)
		_seen.material_override = SeeThrough.inside(m) if before else m
		_seen.layers = FrontLayer.BIT if before else 1
	if falling.id.begins_with("de_"):
		_seen.set_instance_shader_parameter("hole", 2.0 if falling.t < 0.0 else maxf(1.0 - falling.t / 0.5, 0.0))  # (lying at his feet it hides nobody)
	if before and not is_stiff(falling.id):
		for k in ["stands", "slope", "whip", "withered"]:
			SeeThrough.inside(_fall).set_shader_parameter(k, _fall.get_shader_parameter(k))
	var was := plants.others.size()
	plants.others = [[tree.origin, maxf(big.x, flat), big.y]] if before else []
	if was != plants.others.size():
		plants._dirty = true


## How far the clip of his axe has run, 0 to 1.
func _swing() -> float:
	var a: Actor3D = _actors.bodies.get(view.hero) if _actors != null else null
	if a == null or a.body == null or a.body._anim_player == null or a.body._anim_player.current_animation == "":
		return -1.0
	var p: AnimationPlayer = a.body._anim_player
	return p.current_animation_position / maxf(p.current_animation_length, 0.01)


## From the tree to the hero, along the ground.
func _to_hero() -> Vector2:
	var p := view.place_of(view.hero) - (falling.tree as Transform3D).origin
	return Vector2(p.x, p.z).normalized() if Vector2(p.x, p.z).length() > 0.05 else Vector2(0.7, 0.7)


func _stands(delta: float) -> void:
	var s := _swing()
	_shiver += delta
	if s >= 0.0:
		if _phase < HIT and s >= HIT:
			_stroke()
		_phase = s
	var amount := 0.011 * exp(-_shiver * 5.5) * sin(_shiver * 46.0)
	var way := -_to_hero()
	_fall.set_shader_parameter("whip", Vector3.ZERO)
	_place(_turned((falling.tree as Transform3D).origin, way, amount))


static func _turned(round_: Vector3, way: Vector2, angle: float) -> Transform3D:
	var axis := Vector3.UP.cross(Vector3(way.x, 0.0, way.y)).normalized()
	var b := Basis(axis, angle)
	return Transform3D(b, round_ - b * round_)


func _dice(i: int, k: int) -> float:
	return float(posmod(hash([scraps.thrown, i, k]), 9973)) / 9973.0


## The axe strikes: chips fly to his side, a few leaves come down.
func _stroke() -> void:
	_shiver = 0.0
	var tree: Transform3D = falling.tree
	var size := tree.basis.x.length()
	var to := _to_hero()
	var thick := _trunk(falling.id) * size
	for i in 7:
		var way := to.rotated((_dice(i, 0) - 0.5) * 2.4) * (0.7 + 1.5 * _dice(i, 1))
		scraps.throw(tree.origin + Vector3(to.x * thick, 0.55 + 0.15 * _dice(i, 2), to.y * thick), 0.6, Vector3(way.x, 1.0 + 1.6 * _dice(i, 3), way.y), 0.07 + 0.05 * _dice(i, 4), Color(0.62, 0.42, 0.21).lerp(Color(0.80, 0.60, 0.36), _dice(i, 5)), true)
	var big := _big(falling.id) * size
	for i in 4:
		_leaf(i, tree.origin + Vector3((_dice(i, 6) - 0.5) * big.x * 1.3, big.y * (0.45 + 0.3 * _dice(i, 7)), (_dice(i, 8) - 0.5) * big.x * 1.3), big.y * 0.5, Vector3.ZERO)


func _leaf(i: int, at: Vector3, high: float, way: Vector3, later := 0.0) -> void:
	var tone := _tone(falling.id)
	scraps.throw(at, high, way, 0.10 + 0.07 * _dice(i, 11), tone.lerp(Color(0.38, 0.31, 0.06), 0.55 * _dice(i, 12)) * (0.8 + 0.5 * _dice(i, 13)), false, later)


## The last stroke: which way it falls, and its stump.
func _tip() -> void:
	var tree: Transform3D = falling.tree
	falling.t = 0.0
	falling.cut = cut_of(falling.id, falling.lev, true)
	falling.way = _which_way()
	felled += 1
	_seen.mesh = falling.cut.top
	_shade.mesh = _seen.mesh
	_shade.material_override = null if is_stiff(falling.id) else _fall
	var o := Vector2(Iso3D.origin)
	var foot := Vector2(tree.origin.x, tree.origin.z) + o
	var up := func(d: Vector2) -> float: return view.foot_at(foot + d)
	_fall.set_shader_parameter("slope", Vector2(up.call(Vector2(3, 0)) - up.call(Vector2(-3, 0)), up.call(Vector2(0, 3)) - up.call(Vector2(0, -3))) / 6.0)
	falling.rests = _rests(falling.cut, tree, falling.way) if is_stiff(falling.id) else 0.0
	var far: Vector2 = falling.way * 3.0
	falling.rise = atan2(up.call(far) - up.call(Vector2.ZERO), 3.0)
	var cell: Vector2i = falling.cell
	down[cell] = {"id": falling.id, "way": falling.way, "tree": tree, "share": 0.0}
	_draw_stumps()


## A stiff one does not come down flat: how far its crown holds it up, as an angle. (A few twigs go into the ground.)
static func _rests(cut: Dictionary, tree: Transform3D, way: Vector2) -> float:
	var b := tree.basis.orthonormalized().inverse() * Vector3(way.x, 0.0, way.y)
	var all: PackedFloat32Array = []
	var p: PackedVector3Array = cut.points
	for i in range(0, p.size(), maxi(1, p.size() / 1500)):
		var up := p[i].y - float(cut.high)
		if up > float(cut.wide) * 3.0:
			all.append(atan2(p[i].x * b.x + p[i].z * b.z - float(cut.wide), up))
	all.sort()
	return clampf(all[int(all.size() * 0.93)], 0.0, 0.62) if not all.is_empty() else 0.0


## Away from the hero, rather to the side of the screen than towards the camera, and not onto a neighbour if there is room elsewhere.
func _which_way() -> Vector2:
	var tree: Transform3D = falling.tree
	var me := _to_hero()
	var high := _big(falling.id).y * tree.basis.x.length()
	var gen := view.world.generator
	var foot := Vector2(tree.origin.x, tree.origin.z) + Vector2(Iso3D.origin)
	var best := -me
	var most := -INF
	for i in WAYS:
		var way := Vector2.from_angle(TAU * i / WAYS)
		var good := -way.dot(me) * 1.5 + absf(way.dot(Vector2(0.7071, -0.7071))) * 1.2 + 0.3 * gen.cell_random(falling.cell, 160 + i)
		if way.dot(me) > 0.30:
			good -= 8.0
		for k in range(1, ceili(high) + 1):
			var c := Vector2i((foot + way * k).floor())
			if not gen.is_walkable(c):
				good -= 0.6 if gen.tile_at(c) == WorldGenerator.Tile.TREE else 1.2
			var up := view.foot_at(foot + way * k) - tree.origin.y
			good -= 0.25 * absf(up) + (1.5 * maxf(up - 0.3, 0.0) if is_stiff(falling.id) else 0.0)  # (up a dune it would only lean)
		if good > most:
			most = good
			best = way
	return best


func _falls(delta: float) -> void:
	var was: float = falling.t
	falling.t += delta
	var t: float = falling.t
	if t >= GONE:
		_end()
		return
	var tree: Transform3D = falling.tree
	var size := tree.basis.x.length()
	var way: Vector2 = falling.way
	var cut: Dictionary = falling.cut
	var end := PI * 0.5 - 0.05 - float(falling.rise) - float(falling.rests)
	var u := minf(t / FALL, 1.0)
	var lean := smoothstep(0.0, 0.25, u)
	var run := maxf((u - 0.16) / 0.84, 0.0)
	var angle := end * (0.045 * lean + 0.955 * pow(run, 2.5)) + 0.006 * sin(t * 70.0) * (1.0 - smoothstep(0.1, 0.35, u))
	var fast := 2.5 * pow(run, 1.5) if t < FALL else 0.0  # (how fast it turns)
	var after := maxf(t - FALL, 0.0)
	if t > FALL:
		angle -= 0.075 * exp(-after * 5.5) * absf(sin(after * PI / 0.30))
	var thick := float(cut.wide) * size
	var high := float(cut.high) * size
	var edge := tree * Vector3(cut.middle.x, cut.high, cut.middle.y) + Vector3(way.x, 0.0, way.y) * thick
	var by := _turned(edge, way, angle)
	var off := smoothstep(0.55, 1.0, u)  # it slides off its stump
	by.origin += Vector3(way.x, 0.0, way.y) * off * (thick * 0.5 + 0.12) + Vector3.DOWN * high * off * off * 0.96
	by.origin += Vector3.DOWN * smoothstep(SINKS, GONE, t) * (thick * 2.6 + 0.35)
	var local := (tree.basis.orthonormalized().inverse() * Vector3(way.x, 0.0, way.y))
	var bend := -0.055 * fast / 2.5 if t < FALL else 0.060 * exp(-after * 4.0) * sin(after * 15.0)
	_fall.set_shader_parameter("whip", Vector3(local.x * bend, local.z * bend, _big(falling.id).y))
	_fall.set_shader_parameter("withered", clampf((t - LIES) / (SINKS - LIES + 0.3), 0.0, 1.0))
	if is_stiff(falling.id):
		_falling_stuff(falling.id).set_shader_parameter("crumble", clampf((t - LIES) / (GONE - LIES - 0.2), 0.0, 1.0))
	elif falling.id.begins_with("tr_palm"):
		_fall.set_shader_parameter("dissolve", clampf((t - LIES) / (GONE - LIES - 0.2), 0.0, 1.0))
	_place(by)
	if was < FALL and t >= FALL:
		_strikes()
	elif t < 0.5 and int(was * 12.0) != int(t * 12.0):  # (leaves come loose as it goes)
		var big := _big(falling.id) * size
		for i in 3:
			_leaf(i, by * (tree.origin + Vector3((_dice(i, 20) - 0.5) * big.x * 1.5, big.y * (0.5 + 0.4 * _dice(i, 21)), (_dice(i, 22) - 0.5) * big.x * 1.5)), big.y * 0.6, Vector3.ZERO)
	elif t > LIES and t < SINKS and int(was * 14.0) != int(t * 14.0):
		_loose(3, 0.5)


## It is down: dust along the trunk and from under the crown, leaves thrown up.
func _strikes() -> void:
	_loose(46, 1.0)
	var tree: Transform3D = falling.tree
	var size := tree.basis.x.length()
	var big := _big(falling.id) * size
	var way := Vector3(falling.way.x, 0.0, falling.way.y)
	var side := Vector3(-way.z, 0.0, way.x)
	var o := Vector2(Iso3D.origin)
	var n := _dust.instance_count
	for i in n:
		var far := big.y * (0.10 + 0.95 * _dice(i, 30))
		var wide := big.x * smoothstep(0.25, 0.6, far / big.y) * 0.9 + 0.15
		var s := -1.0 if i % 2 else 1.0
		var at := tree.origin + way * far + side * s * wide * (0.3 + 0.7 * _dice(i, 31))
		at.y = view.foot_at(Vector2(at.x, at.z) + o)
		var go := side * s * (0.5 + 0.9 * _dice(i, 32)) + way * 0.5 * (_dice(i, 33) - 0.3)
		_dust.set_instance_transform(i, Transform3D(Basis.IDENTITY, at))
		_dust.set_instance_custom_data(i, Color(go.x, go.z, fmod(scraps.now + 0.10 * _dice(i, 34), Scraps3D.ROUND), 0.26 + 0.20 * _dice(i, 35)))
		_dust.set_instance_color(i, Color(0.33, 0.27, 0.19))
	_dust.visible_instance_count = n
	_dust_left = 2.2


func _loose(many: int, strong: float) -> void:
	var tree: Transform3D = falling.tree
	var size := tree.basis.x.length()
	var big := _big(falling.id) * size
	var way := Vector3(falling.way.x, 0.0, falling.way.y)
	var side := Vector3(-way.z, 0.0, way.x)
	var o := Vector2(Iso3D.origin)
	for i in many:
		var at := tree.origin + way * big.y * (0.40 + 0.65 * _dice(i, 40)) + side * big.x * 1.8 * (_dice(i, 41) - 0.5)
		at.y = view.foot_at(Vector2(at.x, at.z) + o) + 0.1 + 0.9 * _dice(i, 42)
		var out := side * (_dice(i, 41) - 0.5) * 4.0 + way * (_dice(i, 43) - 0.3) * 1.6
		_leaf(i, at, at.y - view.foot_at(Vector2(at.x, at.z) + o), (out + Vector3.UP * (1.2 + 2.6 * _dice(i, 44))) * strong, 0.05 * _dice(i, 45))


# --- and the rest ------------------------------------------------------------------------------------------------------

func shift(by: Vector3) -> void:
	scraps.shift(by)
	for f: Dictionary in _fading.values():
		for n: Node3D in f.nodes:
			n.position += by
	if not falling.is_empty():
		falling.tree.origin += by
		var s: Vector4 = _fall.get_shader_parameter("stands")
		_fall.set_shader_parameter("stands", s + Vector4(by.x, by.y, by.z, 0.0))
	_dust.visible_instance_count = 0
	_wait = 0.0


func finish() -> void:
	for t: Array in _tasks.values():
		WorkerThreadPool.wait_for_task_completion(t[0])
	_tasks.clear()
	_cuts.clear()
	_stuff = null
	_fall = null
	_splinter = null
	_tumbles.clear()
	_faint.clear()
	_crumbles.clear()
