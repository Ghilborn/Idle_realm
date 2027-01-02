class_name KitHouse
extends Node3D
## Any building of the generator, put together from kit pieces (docs/plans/world_rebuild, S1-21, S2-27; GUIDE.md 12). What stands comes
## from BuildingKit.assemble, the rooms from InteriorLayout; kit.json says which model each piece is. Same function names as SetNode, so
## the lab, the walkers and the camera do not care which of the two stands there.
##
##   KitHouse.request(b)           starts the work on another thread (b: the settlement's own dictionary)
##   KitHouse.ready(b)             is it done?
##   var k := KitHouse.new(); k.setup(b)     false when the kit lacks pieces for it: `problem` says which, and nothing is drawn
##   k.prepare()                   the hero comes near: the rooms are made too, so that open("in") does not wait
##
## A closed house is one mesh and its door. Rooms, low walls and roof rows are made when it opens and go when it has been closed a while.
## Houses with the same pieces share their meshes. Light: KitLight, all of it live.

const KIT := "res://data/world3d/kit.json"
const FILES := "res://assets/world3d/kit/%s.glb"
const UNSEEN := "res://data/world3d/kit/unseen.json"  # tools/world3d/kit_unseen.py: what stands behind other parts of its own model
const STREET := "res://assets/world3d/pieces/%s.glb"  # the things of the street and the plants that stand on roofs (RoofLife)
const NUMBERS := "res://data/world3d/kit/numbers.res"  # tools/world3d/kit_numbers.gd
const FULL_SHADE := 5  # from this quality step on a house throws the shadow of every beam
const KEEP := 40  # finished houses that stay in memory though nobody uses them
const KEEP_ROOMS := 4
const BLOCK := 4.5  # a closed house longer than this is drawn in several blocks, so that what lies outside the picture is left out
const BLOCK_SUN := 9.0  # and what throws its shadow
const DROP_AFTER := 6.0  # seconds closed until the rooms go
const EVEN := Vector2(0.10, 0.13)  # how much of the fire and of the lamps is everywhere in the rooms
const EAVES := 2.41  # the height of the eave line over a one-storey house
const SAG := 0.010  # how far a ridge hangs in its middle, for each unit of its length
const EAVE_OUT := 0.92  # how far a roof's eave lies from the middle of its lowest cell
const STUB := 0.58  # the top of a low wall in the opened view: the near corner posts end there (the pieces with "clip")
const RIM := "rim"  # _low_walls
const WAVE := 0.022  # how uneven a slope is
const JOINED := ["sandstone"]  # no small roof by itself beside the main one: JoinedRoof plans these
const TURNED_ROOF := preload("res://scripts/world3d/turned_roof.gd")
const BACK := 0.15  # the inner face of an outer wall, from the outer edge of its cells
const TURN := {"S": 0.0, "E": 90.0, "N": 180.0, "W": 270.0}
const WAYS := {"S": Vector2i(0, 1), "N": Vector2i(0, -1), "E": Vector2i(1, 0), "W": Vector2i(-1, 0)}
## Furniture that kit.json has no row for yet, by the nearest thing there is. A row in kit.json wins. turn_add as there; "run": one for each
## cell, side by side; "tall": it may not be squeezed lower.
const MORE := {
	"table": {"mesh": "side_table", "one": "small_table"}, "bar_counter_return": {"mesh": "sn_bar_1", "whole": {}},
	"bed": {"mesh": "bed_m"}, "bunk": {"mesh": "bed_m"}, "straw_bed": {"mesh": "bed_m"}, "sickbed": {"mesh": "bed_m"}, "couch": {"mesh": "settle"},
	"chest": {"mesh": "chest"}, "strongbox": {"mesh": "chest"}, "wardrobe": {"mesh": "bookshelf_m"},
	"oven": {"mesh": "hearth"}, "hearth": {"mesh": "hearth"}, "smoker": {"mesh": "hearth"}, "cauldron": {"mesh": "yard_dye_vats"},
	"saddle_rack": {"mesh": "yard_tool_rack_out"},
	"fish_rack": {"mesh": "yard_drying_hides"}, "net_rack": {"mesh": "yard_drying_hides"}, "meat_hook": {"mesh": "yard_herbs_hanging"},
	"sack": {"mesh": "yard_sacks_1"}, "hay": {"mesh": "yard_hay_bales"}, "trough": {"mesh": "yard_trough_out"}, "bucket": {"mesh": "yard_quench_barrel"},
	"fish_tub": {"mesh": "yard_quench_barrel"}, "stone_pile": {"mesh": "yard_coal_heap"}, "timber_stack": {"mesh": "yard_log_pile"},
	"pew": {"mesh": "bench"}, "alchemist_table": {"mesh": "side_table"}, "scribe_table": {"mesh": "side_table"}, "enchanter_table": {"mesh": "side_table"},
	"fletching_bench": {"mesh": "side_table"}, "loom": {"mesh": "yard_cloth_bolts"}, "spinning_wheel": {"mesh": "yard_cloth_bolts"}, "throne": {"mesh": "armchair"},
	"privy_seat": {"mesh": "chest"}, "banner": {"mesh": ""}, "ring": {"mesh": ""}, "candle_stand": {"mesh": "candles"},
	"mirror": {"mesh": "chest"}, "armour_stand": {"mesh": "yard_tool_rack_out"}, "training_dummy": {"mesh": "yard_sawhorse"}, "target": {"mesh": "yard_hay_bales"},
	"stall": {"mesh": "yard_hay_bales"}, "cell_bars": {"mesh": "room_wall"}, "cart": {"mesh": "yard_crates_3"}, "boat": {"mesh": "yard_log_pile"}}
const AS_IT_IS := ["booth", "round_table", "taproom_chair", "chair", "armchair", "stool", "candle_stand", "anvil", "keg", "barrel", "bellows"]  # never squeezed
const HANDY := {"booth": 0.79, "keg": 0.0}  # tops that are not the top of the model
const PULL := {"anvil": 0.18, "bellows": 0.25, "chair": 0.12, "taproom_chair": -0.02, "armchair": -0.05, "bench": 0.0}  # nearer to what it faces than the middle of its cell
const BACKING := 0.85  # past the number of its picture (all else has 0.5): set_lit.gdshader knows a lining by it
const LININGS := {"": 14, "_thatch": 16, "_clay": 15, "_log": 17}  # the end of a roof sheet's name -> the picture under its holes
const FLOOR := 0.006  # how high a floor lies over the ground of its storey
const BOARDS := 5  # floor boards beside each other in one cell, as narrow as the old kit's
const BOARD := 1.75  # how long one is
const GAP := 0.007  # the joints of all floors
const STAINED: Array[String] = ["ds_dome", "ds_vault"]  # models with coloured glass before a lamp that burns all night
const COALS: Array[String] = ["sn_forge_m", "sn_smelter_m"]  # models with painted coals or molten metal that glow
const OAK := [28.5 / 64.0, 1.6, Color(0.47, 0.375, 0.315)]  # the sculpted faces of library_faces.json: the layer a vertex names, how many units its picture covers, the tint
const FLAG := [26.5 / 64.0, 2.0, Color(0.47, 0.43, 0.365), Color(0.325, 0.30, 0.26)]  # the light stones and the dark ones
const EARTH := [30.5 / 64.0, 3.0, Color(0.225, 0.185, 0.150)]
const TILE := [27.5 / 64.0, 3.0, Color(0.50, 0.235, 0.135), Color(0.35, 0.135, 0.095)]
const PANE := Vector3(1.6, 1.75, 1.75)  # how bright the sky stands in a window seen from inside
const DAY_IN := 2.0  # and how much of it falls into the room
const DAY_LAMPS := 4
const DARK_PANE := 60  # layers of the library
const GLOW_C := 63
const CANDLE := KitLight.CANDLE  # (tools/world3d/kit/sheet.gd and pieces/doors_look.gd ask for it here)
const FLAT := ["carpet", "banner", "ring"]

var id := ""  # style and type, for the lab
var b := {}
var cell := Vector2i.ZERO  # the north-west corner of its rect
var size := Vector2i.ONE
var state := "closed"  # closed, in, up_in
var lamps := 1.0  # how far the lamps are lit now
var strength := {"A": 1.0, "B": 1.0, "C": 1.0}
var awake := Vector2.ONE  # how brightly the windows downstairs and upstairs are lit, seen from the street (SetLayer._evening)
var fire := {"A": Vector3.ZERO, "B": Vector3.ZERO, "C": Vector3.ZERO}
var by_itself := true
var clock: SkyClock
var dressing := ""
var swap := false
var problem := ""  # why it does not stand
var make_ms := 0.0  # on the other thread, the last thing made
var main_ms := 0.0  # on the main thread, for that

var _parts := {}  # name -> Array[MeshInstance3D], what is there now
var _gone := {}
var _wait := {}
var _fx: Array = []  # [node, group or "", the state it shows in]
var _clock := 0.0
var _seed := 7
var _storey := Iso3D.STOREY
var _storeys := 1
var _goods: Array = [null, null]  # Pieces3D of the ground floor and of the one above
var _goods_tones: Array[Vector3] = []
var _grid: LightGrid
var _burning: Array = []  # [number in the grid, colour, group, the state it shines in or "" for the street]
var _skin: Made
var _rooms: Made
var _shut_for := 0.0
var veil := 0.0  # SetNode.VEILED: it stands before the hero's room and is nearly gone
var hero := Vector3.INF  # where he stands, while there is a hole
var shell := false  # only the closed house: the rooms are those of a finished set that stands here too (DesertShell)
var hole := 0.0  # 1: a soft hole round the hero, who is behind it (set_lit.gdshader)
var _open_door := false
var shadows: ShadowKeeper  # knows whose shadow is seen; null: all are drawn
var _dark: Array[MeshInstance3D] = []  # throws the shadow of "whole"
var _cast_for := -1
var _sifted := -1  # sift: 0 = nothing of it is in the picture, 1 = some, 2 = all; + 10 on Ultra
var _swung := 0.0

static var _kit := {}
static var _lock := Mutex.new()
static var _numbers := {}  # model -> read_model()
static var _stale := {}  # model -> it must still be read again
static var _tangents := {}
static var _fronts := {}  # model and quarter turn -> the model without what faces away from the camera
static var _jobs := {}  # house and kind -> Job
static var _plan_lock := Mutex.new()
static var _made := {}  # key of the pieces -> Made
static var _order: Array[int] = []  # the longest unused first
const OWN := 37  # the layers from here are a style's own (kit.json, "own"), sculpted for it: tools/world3d/kit/sculpt
const HOP := 1  # how far, in units, the picture of the next row of cells is moved on
static var _mats := {}
static var _flat := {}  # model -> its few triangles for _shade()


## What a thread works on.
class Job:
	var b := {}
	var corner := Vector2i.ZERO
	var inside := false
	var style := ""
	var full: Array = []  # as the generator plans it
	var before: Array = []  # the pieces with the roof of before (TURNED_ROOF), for the dice: under a new roof the stall, the dressing and the windows stay where they were
	var view: Array = []  # put_right()
	var shops: Array = []
	var boards := {}  # type of house -> its shop sign, for the trades the 2D kit has none for
	var room: Array = []
	var rim: Array = []  # low walls all round (RIM)
	var upper: Array = []
	var flight: Array = []
	var layout := {}
	var floor_kind := "planks"
	var up := 0.0  # the floor of the upper storey, in units
	var storeys := 1  # as it is seen from outside
	var closed: Job  # the house itself, when these are its rooms and it is done
	var task := -1
	var problem := ""
	var main_ms := 0.0
	var made: Made


## The meshes of a house, shared by all with the same pieces.
class Made:
	var key := 0
	var inside := false
	var parts := {}  # name -> [[mesh, picture array]]
	var triangles := {}  # name -> how many
	var solids := {}  # part -> the plain copy that throws its shadow, in an opened house
	var bound := Rect2()  # all of `frames`
	var frames := {}  # block of "whole" -> what it takes up on the screen (ScreenSieve), from the node on
	var shades: Array[ArrayMesh] = []  # what throws the shadow of "whole" (_shade), of each of its blocks (BLOCK_SUN)
	var shade_corners := {}  # one of those meshes -> ShadowKeeper.outermost
	var ms := 0.0
	var users := 0
	var smoke := Vector3.INF  # the mouth of its chimney pot
	var torches: Array[Vector3] = []  # where the torch beside its door burns
	var pots := 0.1  # half as wide as that
	var leaf := {}  # {hinge, angle}: "front_door" is the leaf alone and swings (Door3D); empty: it is shut or open
	var street: Array = []  # lamps outside: [Vector2, power, reach, true for the door's: it shines through the open door]
	var lights: Array = [[], []]  # KitLight.plan of both floors
	var tops: Array = [[], []]  # [{at, slot, room, turn}]
	var panes: Array = [[], []]  # the windows of the far walls of both floors, where the day comes in
	var steam: Array = []  # [where, how big, floor]: over the smith's trough
	var fires := {}  # [floor, id of the piece] -> [where it burns, how big]: a fireplace that is not the kit's
	var inner := {}  # [floor, cell, "N" or "W"]: a full wall between two rooms stands on that side of the cell
	var lifted := {}  # a part whose own ground lies higher: how high (the plants of a roof sway from there)
	var flat := false  # its roof is
	var laddered := {}  # rooms whose shelves have their ladder
	var stand_ins := {}  # furniture that has no model of its own yet


## Lying quads that make a model like those of read_model().
class Quads:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var t := PackedFloat32Array()
	var c := PackedColorArray()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()

	## r: x and z; pic: the piece of the picture, its u along x (or along z).
	func lay(r: Rect2, y: float, along_x: bool, pic: Rect2, tone: Color) -> void:
		var a := v.size()
		v.append_array([Vector3(r.position.x, y, r.position.y), Vector3(r.end.x, y, r.position.y), Vector3(r.end.x, y, r.end.y), Vector3(r.position.x, y, r.end.y)])
		if along_x:
			uv.append_array([Vector2(pic.position.x, pic.end.y), pic.end, Vector2(pic.end.x, pic.position.y), pic.position])
		else:
			uv.append_array([Vector2(pic.position.x, pic.end.y), pic.position, Vector2(pic.end.x, pic.position.y), pic.end])
		for i in 4:
			n.append(Vector3.UP)
			t.append_array([1.0, 0.0, 0.0, 1.0] if along_x else [0.0, 0.0, 1.0, -1.0])
			c.append(tone)
		idx.append_array([a, a + 1, a + 2, a, a + 2, a + 3])

	## A nail: less than a pixel, so half a square of the same size will do (four corners all the same: set_lit.gdshader counts in fours).
	func dot(at: Vector2, big: float, y: float, tone: Color) -> void:
		lay(Rect2(at, Vector2.ONE * big * sqrt(2.0)), y, true, Rect2(0.3, 0.3, 0.01, 0.01), tone)
		idx.resize(idx.size() - 3)

	func model() -> Dictionary:
		var out := []
		out.resize(Mesh.ARRAY_MAX)
		out[Mesh.ARRAY_VERTEX] = v
		out[Mesh.ARRAY_NORMAL] = n
		out[Mesh.ARRAY_TANGENT] = t
		out[Mesh.ARRAY_COLOR] = c
		out[Mesh.ARRAY_TEX_UV] = uv
		out[Mesh.ARRAY_INDEX] = idx
		return {"arrays": out, "run": PackedFloat32Array()}


static func kit() -> Dictionary:
	_lock.lock()
	if _kit.is_empty():
		_kit = JSON.parse_string(FileAccess.get_file_as_string(KIT))
	_lock.unlock()
	return _kit


# --- what the kit has --------------------------------------------------------------------------------------------------------------

## The row of kit.json for a piece of the generator, {} when it has none. Walls, add-ons and roofs must be there under their own sheet: a log
## wall that is missing may not come out as a timber one.
static func find(sheet: String, id_: String) -> Dictionary:
	var s := sheet.trim_prefix("kit4/")
	if s == "roof_life":  # (RoofLife names the model itself)
		return {"mesh": id_, "turn": 0, "part": "roof"}
	if s == DesertShapes.YARD:
		return {"mesh": id_, "turn": 0, "part": "base"}
	var pieces: Dictionary = kit().pieces
	if pieces.has(s + "/" + id_):
		return pieces[s + "/" + id_]
	return {} if s.begins_with("walls4_") or s.begins_with("addons4_") or s.begins_with("roofs_") else pieces.get(id_, {})


static func style_of(b_: Dictionary) -> String:
	return String(BuildingKit.look(b_).get("k4", ""))  # (it has a lock of its own: with _plan_lock the game would wait until another house is planned)


## The 3D view begins: every castle building has the castle's flat stone roof, whatever its outline (owner, 2026-12-27).
static func begin() -> void:
	BuildingKit.flat_corners = ["castlestone"]
	BuildingKit.forget_looks()


## Who plans the roof of a house in this style (JOINED). things.json "turned_roofs": the styles approved before that, where only the houses that had
## a small roof by itself are planned anew (the owner, 2026-12-27: "Yes, do both"). An empty list gives all of them their old roofs back.
static func planner(style: String) -> GDScript:
	return JoinedRoof if JOINED.has(style) else TURNED_ROOF if (PieceLayer.cfg().turned_roofs as Array).has(style) else BuildingKit.ROOF_PLAN


## Has somebody made walls in this style?
static func has_style(style: String) -> bool:
	return kit().pieces.has("walls4_%s/wall_plain_L" % style)


## Every piece of a building that has no model, as "sheet/id", in all views. An empty list: it can stand.
static func lacks(b_: Dictionary) -> Array[String]:
	var out: Array[String] = []
	for view: Dictionary in [{"mode": "full", "roofs": planner(style_of(b_))}, {"mode": "full", "door_open": true, "roofs": planner(style_of(b_))}, {"mode": "inside"}]:
		_plan_lock.lock()
		var all := BuildingKit.assemble(b_, view)
		_plan_lock.unlock()
		_lacking(all, out)
		_lacking(steps(all) if view.mode == "inside" else put_right(all, b_.get("type", ""), BuildingKit.cfg().get("shop_types", []), 0, BuildingKit.k4_cfg().get("signs3d", {})), out)
	return out


static func _lacking(list: Array, out: Array[String]) -> void:
	for p: Dictionary in list:
		if find(p.sheet, p.id).is_empty():
			var n := String(p.sheet).trim_prefix("kit4/") + "/" + String(p.id)
			if not out.has(n):
				out.append(n)


## Reads the numbers of all models: call it from the loading screen, on any thread. Without it the first house takes that long more.
static func warm() -> void:
	kit()
	_book()


## The generator's own lists, on the main thread: other parts of the game read them too, without a lock.
static func read_sheets() -> void:
	_plan_lock.lock()
	BuildingKit.cfg()
	for f in BuildingKit._warm_sheets():
		BuildingKit.sheet(f)
	_plan_lock.unlock()


static func _book() -> Dictionary:
	_lock.lock()
	if _numbers.is_empty():
		if ResourceLoader.exists(NUMBERS):
			ResourceLoader.load_threaded_request(NUMBERS)  # (a plain load() on another thread leaves the engine a token behind)
			_numbers = ResourceLoader.load_threaded_get(NUMBERS).get_meta("numbers")
		if OS.has_feature("editor"):  # (a model made since then: slow, but right)
			for f in DirAccess.get_files_at(FILES.get_base_dir()):
				var n := f.trim_suffix(".glb")
				if f.ends_with(".glb") and String((_numbers.get(n, {}) as Dictionary).get("md5", "")) != FileAccess.get_md5(FILES % n):
					_stale[n] = true
			for n in RoofLife.loose():
				if String((_numbers.get(n, {}) as Dictionary).get("md5", "")) != FileAccess.get_md5(file_of(n)):
					_stale[n] = true
		for cover: String in LININGS:
			_numbers["lining" + cover] = _lining(LININGS[cover])
		_glaze(_numbers.get("lantern", {}))
		for n in COALS:
			_kindle(_numbers.get(n, {}))
		for n in STAINED:
			_stain(_numbers.get(n, {}))
	_lock.unlock()
	return _numbers


## Tells what holds painted coals from other models (their layers less a third), so that set_lit.gdshader can let the coals glow and flicker.
static func _kindle(model: Dictionary) -> void:
	if model.is_empty():
		return
	var c: PackedColorArray = model.arrays[Mesh.ARRAY_COLOR]
	for i in c.size():
		c[i].a = (floorf(c[i].a * 64.0) + 0.15) / 64.0
	model.arrays[Mesh.ARRAY_COLOR] = c


## Tells the coloured glass of a dome or vault from windows (its layer and a quarter more).
static func _stain(model: Dictionary) -> void:
	if model.is_empty():
		return
	var c: PackedColorArray = model.arrays[Mesh.ARRAY_COLOR]
	for i in c.size():
		if floorf(c[i].a * 64.0) == 62.0:
			c[i].a = 62.75 / 64.0
	model.arrays[Mesh.ARRAY_COLOR] = c


## Tells the glass of a wall lantern from windows (its layer less a quarter) and says in red and green how high and how far across each
## corner lies, so that set_lit.gdshader can draw one flame behind it.
static func _glaze(model: Dictionary) -> void:
	if model.is_empty():
		return
	var arrays: Array = model.arrays
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var way: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var c: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var box := AABB()
	for i in at.size():
		if floorf(c[i].a * 64.0) == 62.0:
			box = AABB(at[i], Vector3.ZERO) if box.size == Vector3.ZERO and box.position == Vector3.ZERO else box.expand(at[i])
	for i in at.size():
		if floorf(c[i].a * 64.0) == 62.0:
			var p := at[i] - box.get_center()
			c[i] = Color(p.y / box.size.y + 0.5, Vector3.UP.cross(way[i]).dot(p) / box.size.x + 0.5, 0.5, 62.25 / 64.0)
	arrays[Mesh.ARRAY_COLOR] = c


## A dark block one cell wide, its top at 0: what is seen where the generator plans no piece of a far slope, instead of the ground behind.
static func _lining(layer: int) -> Dictionary:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var t := PackedFloat32Array()
	var c := PackedColorArray()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for face: Array in [[Vector3.UP, Vector3.RIGHT, Vector3.BACK], [Vector3.BACK, Vector3.RIGHT, Vector3.DOWN], [Vector3.RIGHT, Vector3.FORWARD, Vector3.DOWN]]:
		var first := v.size()
		for k: Vector2 in [Vector2(-0.5, -0.5), Vector2(0.5, -0.5), Vector2(0.5, 0.5), Vector2(-0.5, 0.5)]:
			v.append(((face[0] as Vector3) * 0.5 + face[1] * k.x + face[2] * k.y - Vector3(0.0, 0.5, 0.0)) * Vector3(0.82, 0.5, 0.82))
			n.append(face[0])
			t.append_array([face[1].x, face[1].y, face[1].z, 1.0])
			c.append(Color(0.36, 0.36, 0.38, (layer + BACKING) / 64.0))
			uv.append((k + Vector2(0.5, 0.5)) / 1.6)
		idx.append_array([first, first + 1, first + 2, first, first + 2, first + 3])
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_NORMAL] = n
	a[Mesh.ARRAY_TANGENT] = t
	a[Mesh.ARRAY_COLOR] = c
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = idx
	return {"md5": "", "arrays": a, "run": PackedFloat32Array(), "box": AABB(Vector3(-0.41, -0.5, -0.41), Vector3(0.82, 0.5, 0.82))}


## Models that have changed since tools/world3d/kit_numbers.gd ran.
static func stale() -> Array:
	_book()
	return _stale.keys()


## The corners of a model out of its file: {md5, arrays, run (how fast each corner's picture runs on along a wall, [] where none does), box}.
## Only on the main thread, and slow: it waits for the graphics chip.
static func read_model(mesh: String) -> Dictionary:
	var own_ := own_array(mesh)
	var root := (load(file_of(mesh)) as PackedScene).instantiate()
	var levels := root.find_children("*", "MeshInstance3D", true, false)
	var a: Array = ((levels[1 if own_ == "leaf" and mesh.ends_with("_lo") else 0] as MeshInstance3D).mesh as Mesh).surface_get_arrays(0)
	root.free()
	if mesh.ends_with("_half"):  # (a street's thing with about half its triangles between the same corners: for a roof, where it is seen from farther off)
		var im := ImporterMesh.new()
		im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a)
		im.generate_lods(25.0, 60.0, [])
		if im.get_surface_lod_count(0) > 0:
			a[Mesh.ARRAY_INDEX] = im.get_surface_lod_indices(0, 0)
	for i in Mesh.ARRAY_MAX:
		if not i in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TANGENT, Mesh.ARRAY_COLOR, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_INDEX] and not (own_ == "leaf" and i == Mesh.ARRAY_TEX_UV2):
			a[i] = null
	var fast := PackedFloat32Array()
	var any := false
	var col: PackedColorArray = a[Mesh.ARRAY_COLOR]
	fast.resize(col.size())
	for i in col.size():
		fast[i] = 0.0 if mesh.ends_with("_m") or own_.begins_with("models_") or own_ == "leaf" else float((kit().run as Dictionary).get(str(int(col[i].a * 64.0)), 0.0))  # (_m: the owner's models have layers of their own)
		any = any or fast[i] > 0.0
	var box := AABB((a[Mesh.ARRAY_VERTEX] as PackedVector3Array)[0], Vector3.ZERO)
	for v in (a[Mesh.ARRAY_VERTEX] as PackedVector3Array):
		box = box.expand(v)
	var out := {"md5": FileAccess.get_md5(file_of(mesh)), "arrays": a, "run": fast if any else PackedFloat32Array(), "box": box}
	if own_ != "":
		out["own"] = own_
	return out


## Where a model lies. (The plants keep both their meshes in one file.)
static func file_of(mesh: String) -> String:
	if mesh.begins_with("st_") and not mesh.ends_with("_m"):  # (_m: a room's, of the kit)
		return STREET % mesh.trim_suffix("_half")
	return STREET % mesh.trim_suffix("_lo") if mesh.begins_with("tr_") else FILES % mesh.trim_suffix("_half")


## The picture array sculpted for this model's style ("" when it has none): its layers OWN to OWN + 7 are drawn from there.
static func own_array(mesh: String) -> String:
	if mesh.begins_with("tr_"):
		return "leaf"
	if mesh.begins_with("st_") and not mesh.ends_with("_m"):  # (_m: a room's, of the kit)
		return RoofLife.array_of(mesh)
	var all: Dictionary = kit().get("own", {})
	for start: String in all:
		if mesh.begins_with(start):
			return all[start]
	return ""


## The picture arrays of its own that a house of this style wears: asked for when the first one is laid out, not in every town.
static func own_arrays(b_: Dictionary) -> Array[String]:
	var out: Array[String] = []
	var own_ := own_array(style_of(b_) + "_")
	if own_ != "":
		out.append(own_)
	return out


## One mesh with a surface for each picture array: the faces in the layers from OWN go to the array of their style. -> [mesh, the arrays]
static func dressed(a: Array, own_: String, common := "library") -> Array:
	var mesh := ArrayMesh.new()
	if own_ == "":
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		return [mesh, [common]]
	var col: PackedColorArray = a[Mesh.ARRAY_COLOR]
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var names: Array = []
	var mine := PackedByteArray()
	mine.resize(col.size())
	for i in col.size():
		var layer := int(col[i].a * 64.0)
		mine[i] = 1 if layer >= OWN and layer < OWN + 8 else 0
	for which in 2:
		var to := PackedInt32Array()  # each corner's number in the new surface, one more
		to.resize(col.size())
		var from := PackedInt32Array()
		var list := PackedInt32Array()
		for k in idx:
			if mine[k] == which:
				if to[k] == 0:
					from.append(k)
					to[k] = from.size()
				list.append(to[k] - 1)
		if list.is_empty():
			continue
		var out := []
		out.resize(Mesh.ARRAY_MAX)
		var pos := PackedVector3Array()
		var nor := PackedVector3Array()
		var tan_ := PackedFloat32Array()
		var c := PackedColorArray()
		var uv := PackedVector2Array()
		var n := from.size()
		pos.resize(n)
		nor.resize(n)
		tan_.resize(n * 4)
		c.resize(n)
		uv.resize(n)
		var v0: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var n0: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
		var t0: PackedFloat32Array = a[Mesh.ARRAY_TANGENT]
		var u0: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
		for i in n:
			var k := from[i]
			pos[i] = v0[k]
			nor[i] = n0[k]
			c[i] = col[k]
			uv[i] = u0[k]
			for j in 4:
				tan_[i * 4 + j] = t0[k * 4 + j]
		out[Mesh.ARRAY_VERTEX] = pos
		out[Mesh.ARRAY_NORMAL] = nor
		out[Mesh.ARRAY_TANGENT] = tan_
		out[Mesh.ARRAY_COLOR] = c
		out[Mesh.ARRAY_TEX_UV] = uv
		out[Mesh.ARRAY_INDEX] = list
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, out)
		names.append(own_ if which == 1 else common)
	return [mesh, names]


static func _refresh() -> void:
	for n: String in _stale:
		if _stale[n]:
			_numbers[n] = read_model(n)
			_stale[n] = false
			if n == "lantern":
				_glaze(_numbers[n])
			elif n in COALS:
				_kindle(_numbers[n])


# --- asking for a house ------------------------------------------------------------------------------------------------------------

static func _house_key(b_: Dictionary, inside_: bool) -> int:
	return hash([int(b_.get("sid", 0)), b_.rect, b_.get("type", ""), b_.get("door", 0), b_.get("parts", []), b_.get("vseed", 0), b_.get("box_stories", 1), inside_, b_.get("shapes"), b_.get("home") if inside_ else null])


## Starts making the house, or its rooms, on another thread.
static func request(b_: Dictionary, inside_ := false) -> void:
	var key := _house_key(b_, inside_)
	if _jobs.has(key):
		return
	var t0 := Time.get_ticks_usec()
	var j := Job.new()
	j.b = b_
	j.corner = (b_.rect as Rect2i).position
	j.inside = inside_
	if inside_ and ready(b_):
		j.closed = _jobs[_house_key(b_, false)]
	_jobs[key] = j
	if not _stale.is_empty() or _numbers.is_empty():
		_book()
		_refresh()
	j.main_ms = (Time.get_ticks_usec() - t0) / 1000.0
	j.task = WorkerThreadPool.add_task(_work.bind(j), true, "KitHouse")  # (high priority, as WallLayer's: an ordinary job can wait behind one that itself waits for the main thread, while _take() waits here: the game stood still)


## Asks the generator for the pieces. BuildingKit keeps what it has looked up, so one thread at a time (_plan_lock); its sheets are all
## read in read_sheets().
static func _plan(j: Job) -> void:
	j.style = style_of(j.b)
	j.shops = BuildingKit.cfg().get("shop_types", [])
	j.boards = BuildingKit.k4_cfg().get("signs3d", {})
	if not has_style(j.style):
		j.problem = "no kit pieces in the style \"%s\"" % j.style
		return
	j.up = BuildingKit.storey_z(BuildingKit.look(j.b), 1) / Iso3D.PX_UP
	j.storeys = int(BuildingKit.look(j.b).storeys)
	j.full = BuildingKit.assemble(j.b, {"mode": "full", "roofs": planner(j.style)}) if j.closed == null else j.closed.full
	if j.closed != null:
		j.before = j.closed.before
	elif j.full.any(func(p: Dictionary) -> bool: return p.has("turned")):
		j.before = BuildingKit.assemble(j.b, {"mode": "full"})
	if not j.inside:
		j.rim = BuildingKit.assemble(j.b, {"mode": "occluded"})
		j.floor_kind = InteriorView.floor_of(j.b)
		return
	j.room = BuildingKit.assemble(j.b, {"mode": "inside"})
	j.layout = HomeRooms.layout_of(j.b)
	j.floor_kind = InteriorView.floor_of(j.b)
	if (j.layout.get("floors", []) as Array).size() > 1:
		var above := j.b.duplicate()
		above["door"] = Vector2i(-999999, -999999)
		above["door_front"] = above["door"]
		j.upper = BuildingKit.assemble(above, {"mode": "inside"})
		j.flight = InteriorView.flight_pieces(j.b, Interiors.flight_of(j.b) if not j.b.has("home") else j.layout.floors[0].stairs[0])
	if j.b.has("home"):  # (its walls are those of its own kind, its furniture that of an ordinary home)
		j.b = j.b.duplicate()
		j.b["type"] = HomeRooms.LIKE


static func ready(b_: Dictionary, inside_ := false) -> bool:
	var j: Job = _jobs.get(_house_key(b_, inside_))
	return j != null and (j.task < 0 or WorkerThreadPool.is_task_completed(j.task))


## The pieces that the closed house is made of, as put_right left them ([] when the kit cannot build it). Waits for the thread.
static func pieces_of(b_: Dictionary) -> Array:
	return _take(b_, false).view


## Why the kit cannot build this one, "" when it can. Waits for the thread.
static func problem_of(b_: Dictionary, inside_ := false) -> String:
	return _take(b_, inside_).problem


## Waits for the thread if it must.
static func _take(b_: Dictionary, inside_: bool) -> Job:
	request(b_, inside_)
	var j: Job = _jobs[_house_key(b_, inside_)]
	if j.task >= 0:
		WorkerThreadPool.wait_for_task_completion(j.task)
		j.task = -1
		if j.made != null:
			_order.erase(j.made.key)
			_order.append(j.made.key)
	return j


static func _use(m: Made, by: int) -> void:
	m.users = maxi(0, m.users + by)
	_order.erase(m.key)
	_order.append(m.key)
	var many := {true: 0, false: 0}
	_lock.lock()
	for k in _order:
		many[_made[k].inside] += 1
	for k: int in _order.duplicate():
		var old: Made = _made[k]
		if old.users == 0 and many[old.inside] > (KEEP_ROOMS if old.inside else KEEP):
			many[old.inside] -= 1
			_made.erase(k)
			_order.erase(k)
			for j: int in _jobs.keys():
				if _jobs[j].task < 0 and _jobs[j].made == old:
					_jobs.erase(j)
	_lock.unlock()


## Tests: forget every house (the models stay).
static func forget() -> void:
	for j: Job in _jobs.values():
		if j.task >= 0:
			WorkerThreadPool.wait_for_task_completion(j.task)
	_jobs.clear()
	_made.clear()
	_order.clear()
	HouseShapes.forget()


# --- on the other thread -----------------------------------------------------------------------------------------------------------

static func _work(j: Job) -> void:
	_plan_lock.lock()
	_plan(j)
	_plan_lock.unlock()
	if j.problem != "":
		return
	var t0 := Time.get_ticks_usec()
	var none: Array[String] = []
	var dice := _dice(j.full if j.before.is_empty() else j.before, j.corner)
	j.view = DesertShapes.dress(HouseShapes.dress(put_right(j.full, j.b.get("type", ""), j.shops, dice, j.boards, DesertShapes.scenes(j.b)), j.b), j.b)
	j.room = steps(j.room)
	if SetCatalogue.info(String(j.b.get("set", ""))).get("barn_door", false):
		j.view = _barn_doors(j.view)
		j.room = _barn_doors(j.room)
	j.upper = steps(j.upper)
	if open_air(j.b):  # (nothing of a house: a floor, a fence and what stands on it)
		j.view = []
		j.room = []
		j.rim = []
		j.upper = []
	_lacking(j.full, none)
	_lacking(j.view, none)
	_lacking(j.room, none)
	_lacking(j.upper, none)
	if not none.is_empty():
		j.problem = "%d pieces of %s have no model: %s" % [none.size(), j.style, ", ".join(none.slice(0, 5))]
		return
	var kind := []
	if j.inside:
		for f: Dictionary in j.layout.get("floors", []):
			for p: Dictionary in f.furniture:
				kind.append([p.tag, p.cell - j.corner, p.size, p.facing, p.get("shift")])
			for d: Dictionary in f.doors:
				kind.append([d.cell - j.corner, d.to - j.corner])
	var key := hash([dice, j.inside, kind, j.floor_kind, j.b.get("shapes"), [int(j.b.get("sid", 0)), j.b.get("desert")] if DesertShapes.wears(j.b) else null])
	_lock.lock()
	var there: Variant = _made.get(key)
	_lock.unlock()
	if there != null:
		j.made = there
		return
	var m := Made.new()
	m.key = key
	m.inside = j.inside
	var how := HouseShapes.lie(lie(j.full, Vector2(j.corner), dice), j.b)
	var spots := _outside(j, dice, m)
	if m.smoke != Vector3.INF:
		m.smoke.y -= how.dip(m.smoke)
	if j.inside:
		for part: String in spots:
			_add(m, part, spots[part], how, true)
		var rooms := _inside(j, dice, m)
		var worn := Lie.new()  # (floors and walls: light and dark patches, so that no cell looks like the next)
		worn.dice = how.dice
		worn.much = 0.09
		for part: String in rooms:
			_add(m, part, rooms[part], how if part == "stub" else (worn if part.ends_with("floor") or part.ends_with("walls") else null), true)
	else:
		var whole: Array = []
		var life: Array = []  # what stands on the roof in pictures of its own: together, or every block would be drawn once more for it
		for part: String in spots:
			if part in ["front_door", "front_door_open", "front_shop", "front_shop_shut"]:
				_add(m, part, spots[part], how, part.begins_with("front_shop"))  # (a door swings and shows its back)
				if m.parts.has(part):
					m.solids[part] = _shade(spots[part], how, m)
			else:
				for s: Dictionary in spots[part]:
					(life if s.get("life", false) and apart(s) != "" else whole).append(s)
		for block: Array in _blocks(whole, j.b, BLOCK):
			_add(m, block[0], block[1], how, true)
		for block: Array in _blocks(life, j.b, BLOCK_SUN):
			_add(m, String(block[0]) + "_life", block[1], how, true)
		_add(m, RIM, _low_walls(j, dice), how, true)
		for block: Array in _blocks(whole + life, j.b, BLOCK_SUN):
			m.shades.append(_shade(block[1], how, m))
	m.ms = (Time.get_ticks_usec() - t0) / 1000.0
	_lock.lock()
	if _made.has(key):
		m = _made[key]
	else:
		_made[key] = m
	_lock.unlock()
	j.made = m


## The dice of a house come from its pieces alone: the same pieces, the same house.
static func _dice(full: Array, corner: Vector2i) -> int:
	var all := []
	for p: Dictionary in full:
		all.append_array([p.sheet, p.id, roundi((p.u - corner.x) * 100.0), roundi((p.v - corner.y) * 100.0), roundi(p.z)])
	return hash(all)


static func _put(out: Dictionary, part: String, spot: Dictionary) -> void:
	if not out.has(part):
		out[part] = []
	out[part].append(spot)


## The closed house, part by part (GUIDE.md 3.5).
static func _outside(j: Job, dice: int, m: Made) -> Dictionary:
	var out := {}
	var corner := Vector2(j.corner)
	var eaves := INF
	var top := -INF
	for p: Dictionary in j.full:
		if p.role == "roof":
			eaves = minf(eaves, p.z)
			top = maxf(top, p.z)
	var under := {}  # cell -> the foot of the roof over it
	var cover := ""
	var seen := {}
	for p: Dictionary in j.view:
		var s := spot(p, corner, dice, seen)
		HouseShapes.move(s, p)
		if String(p.id).begins_with("wall_door_closed") or String(p.id).begins_with("wall_door_barn_closed"):  # the leaf shut and wide open
			var q := p.duplicate()
			q.id = String(p.id).replace("closed", "open")
			var o := spot(q, corner, dice, {})
			var swings := {} if o.is_empty() or s.is_empty() or q.id.contains("barn") else Door3D.of(s.mesh + " " + o.mesh, _numbers[s.mesh], _numbers[o.mesh])
			if not swings.is_empty():
				swings = HouseShapes.stepped(p, swings, _numbers)
				m.leaf = {"hinge": s.at * swings.hinge, "angle": swings.angle}
				_put(out, "front_wall", s.merged({"mesh": swings.get("name", s.mesh) + " wall", "model": swings.wall}, true))
				_put(out, "front_wall", {"mesh": "floor_boards", "model": _boards(_seen_through(j.b), {}, j.corner, 0.0), "at": Transform3D.IDENTITY, "id": "floor", "roof": false})
				s = s.merged({"mesh": s.mesh + " leaf", "model": swings.leaf}, true)
			elif not o.is_empty():
				_put(out, "front_door_open", o)
			m.street.append([_out_of(s.at, 0.8), 1.6, 4.5, true])
			var torch: Dictionary = RoofLife.book().castlestone.door_torch
			if not s.is_empty() and String(s.mesh).begins_with(torch.mesh):
				var t: Array = torch.east if String(s.mesh).get_slice(" ", 0).ends_with("_r") else torch.south
				m.torches.append(s.at * Vector3(t[0], t[1], t[2]))
				m.street.append([_out_of(s.at * Transform3D(Basis.IDENTITY, Vector3(t[0], 0.0, 0.0)), 0.6), 1.6, 4.5])  # (its own light: the door's is only what comes out of the house)
		elif String(p.id).begins_with("shop_open"):
			var q := p.duplicate()
			q.id = String(p.id).replace("open", "closed")
			var o := spot(q, corner, dice, {})
			if not o.is_empty():
				_put(out, "front_shop_shut", o)
		elif String(p.id).begins_with("wall_window") and m.street.size() < 3:
			m.street.append([_out_of(s.at, 0.7), 0.8, 2.8])
		elif p.has("glow"):  # (a lamp that hangs outside: DesertShapes)
			m.street.append([_out_of(s.at, float(p.glow)), 1.3, 3.6])
		elif p.has("keep"):  # (a bay or a chimney outside: HouseShapes)
			HouseShapes.lights(m, p, s)
		m.flat = m.flat or String(p.id).begins_with("flat_deck")
		if s.is_empty():
			continue
		var part: String = s.part
		if part == "roof":
			part = "roof_%d" % clampi(int((float(p.z) - eaves) / maxf(top - eaves, 1.0) * 5.99), 0, 5)
			if String(p.id).begins_with("chimney") and m.smoke == Vector3.INF:
				_pots(m, s)
			elif String(p.id).left(3) in ["rx_", "ry_", "val", "hip"] and not String(p.id).contains("cap"):
				var c := Vector2i(floori(s.at.origin.x), floori(s.at.origin.z))
				under[c] = minf(under.get(c, INF), s.at.origin.y)
				for end: String in LININGS:
					if end != "" and String(p.sheet).ends_with(end):
						cover = end
		elif String(p.id).begins_with("shop_open") or String(p.id).begins_with("awning"):
			part = "front_shop"
		_put(out, part, s)
	if not under.is_empty():
		var foot: float = under.values().min()
		for c in BuildingShape.cells(BuildingShape.parts_of(j.b)):
			var a := c - j.corner
			_put(out, "roof_0", {"mesh": "lining" + cover, "id": "lining", "roof": true, "at": Transform3D(Basis.IDENTITY, Vector3(a.x + 0.5, under.get(a, foot) - 0.14, a.y + 0.5))})
	return out


## Where the smoke of this chimney comes out: the mouth of its highest pot.
static func _pots(m: Made, s: Dictionary) -> void:
	var v: PackedVector3Array = (s.at as Transform3D) * (_numbers[s.mesh].arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)
	var top := v[0]
	for p in v:
		top = p if p.y > top.y else top
	var box := AABB(top, Vector3.ZERO)
	for p in v:
		if p.y > top.y - 0.05 and Vector2(p.x - top.x, p.z - top.z).length() < 0.13:
			box = box.expand(p)
	m.smoke = Vector3(box.get_center().x, top.y - 0.03, box.get_center().z)
	m.pots = maxf(box.size.x, box.size.z) * 0.5


## The floor that shows through the open street door of a closed house, which has no rooms yet: three cells deep and three wide.
static func _seen_through(b_: Dictionary) -> Dictionary:
	var all := {}
	for c: Vector2i in BuildingShape.cells(BuildingShape.parts_of(b_)):
		all[c] = true
	var out := {}
	var way: Vector2i = b_.door - b_.door_front
	for deep in 3:
		for side in range(-1, 2):
			var c: Vector2i = b_.door + way * deep + Vector2i(way.y, way.x).abs() * side
			if all.has(c):
				out[c] = true
	return out


static func _out_of(t: Transform3D, far: float) -> Vector2:
	var p := t * Vector3(0.0, 0.0, far)
	return Vector2(p.x, p.z)


## One piece of a planned view -> {mesh, at, part, id, roof, cut, slide}, {} when it is there already or drawn by another piece.
static func spot(p: Dictionary, corner: Vector2, dice: int, seen: Dictionary, up := 0.0) -> Dictionary:
	var k := find(p.sheet, p.id)
	if k.is_empty():
		return {}
	var u := float(p.u) - corner.x
	var v := float(p.v) - corner.y
	var key := "%s %.2f %.2f %.1f" % [p.id, u, v, 0.0 if k.get("once", false) else p.z]
	if seen.has(key):
		return {}
	seen[key] = true
	var turn := 0.0
	if k.turn is String:
		turn = 90.0 if k.turn == "wall" and p.get("dir") is Vector2i and p.dir.x != 0 else 0.0
	else:
		turn = float(k.turn)
	turn += float(p.get("turn", 0.0))
	var mesh: String = k.mesh if k.mesh is String else ""
	if k.get("walk", false):  # its models follow each other along the wall
		mesh = k.mesh[(walked(turn, u, v) + (risen(float(p.z)) if k.get("rise", false) else 0)) % (k.mesh as Array).size()]
	elif k.mesh is Array:
		mesh = k.mesh[0 if p.get("calm", false) else posmod(hash([dice, roundi(u * 2.0), roundi(v * 2.0), String(p.id).left(6), roundi(p.z)]), (k.mesh as Array).size())]
	if mesh == "":
		return {}
	var t := Transform3D(Basis(Vector3.UP, deg_to_rad(turn)), Vector3(u + 0.5, float(p.z) / Iso3D.PX_UP + float(k.get("up", 0.0)) + up, v + 0.5))
	if k.has("along"):
		t.origin -= t.basis.x * float(k.along)
	if p.has("size"):
		t.basis = t.basis.scaled(Vector3.ONE * float(p.size))
	return {"mesh": mesh, "at": t, "part": k.part, "id": p.id, "roof": k.part == "roof", "cut": STUB if p.has("clip") else INF, "life": p.role == "life", "tone": p.get("tone", 1.0),
		"slide": Vector2(u, -v) * float(p.get("shift", k.get("shift", 0.0)))}


## Which quarter of its style's picture a cell shows: the models of a row of kit.json with "walk" are made for one each.
static func walked(turn: float, u: float, v: float) -> int:
	return posmod(floori(-v - 0.4) + floori(u + 0.6) * HOP if turn == 90.0 else floori(u + 0.6) + floori(v + 0.6) * HOP, 4)


## How far the stones of a storey are moved on, that none stands over its like (kit.json, "rise").
static func risen(z: float) -> int:
	return [0, 0, 2, 1, 3][clampi(floori(z / 80.0), 0, 4)]


## What the plan does not know of: a little roof over the door of a log house where nothing else hangs or stands, firewood at a wall without a window.
static func lived_in(view: Array, door: Dictionary, hung: Array, dice: int) -> Array:
	var out: Array = []
	if door.is_empty():
		return out
	var f := String(door.id).right(1)
	if not hung.any(func(h: Array) -> bool: return h[0] != _at(door) and h[0].distance_to(_at(door)) < h[1] + 0.6) and not view.any(func(o: Dictionary) -> bool: return String(o.id).begins_with("balcony") and _at(o).distance_to(_at(door)) < 1.6):
		var p := door.duplicate()
		p.merge({"id": "door_hood_" + f, "sheet": "kit4/walls4_log", "role": "addon"}, true)
		out.append(p)
	for o: Dictionary in view:  # a hatch and antlers high in a gable that is large enough
		var id_ := String(o.id)
		if id_.contains("_pk") and String(o.sheet).ends_with("gables_log") and int(id_.right(1)) >= (3 if String(o.sheet).contains("shallow") else 2):
			var p := o.duplicate()
			p.merge({"id": "loft_" + ("R" if id_.begins_with("gx") else "L"), "sheet": "kit4/walls4_log", "dir": Vector2i(1, 0) if id_.begins_with("gx") else Vector2i(0, 1),
				"z": o.z + ((int(id_.right(1)) + 0.5) * (0.92 if String(o.sheet).contains("shallow") else 1.0) - 1.75) * Iso3D.PX_UP}, true)
			out.append(p)
	var free := view.filter(func(o: Dictionary) -> bool: return o.role == "wall" and o.z < 1.0 and String(o.id).begins_with("wall_plain") and not hung.any(func(h: Array) -> bool: return h[0].distance_to(_at(o)) < h[1] + 0.3))
	if not free.is_empty():
		var p: Dictionary = free[posmod(dice, free.size())].duplicate()
		p.merge({"id": "firewood_" + String(p.id).right(1), "sheet": "kit4/walls4_log", "role": "addon"}, true)
		out.append(p)
	return out


## What a log house has of other houses' pieces, in its own wood: boards beside the window of a dormer in straw, and straw on its porch where it has straw itself.
static func of_logs(p: Dictionary, view: Array) -> Dictionary:
	var id_ := String(p.id)
	var to := ""
	if id_.begins_with("dormer") and String(p.sheet).ends_with("_thatch"):
		to = "_log"
	elif (id_.begins_with("porch_roof") or id_.begins_with("porch_long") or id_.begins_with("lean_roof") or id_.begins_with("lean_to")) \
			and view.any(func(o: Dictionary) -> bool: return o.role == "roof" and String(o.sheet).ends_with("_thatch")):
		to = "_straw"
	if to == "":
		return p
	p = p.duplicate()
	p.id = id_.left(-2) + to + id_.right(2)
	return p


## No shutters beside a porch: there is no room for them.
static func beside_porch(p: Dictionary, extra: Array) -> bool:
	return String(p.id).begins_with("wall_window") and extra.any(func(o: Dictionary) -> bool: return String(o.id).begins_with("door_hood") and _at(o).distance_to(_at(p)) < 1.1)


## The corners of a house of logs or dressed stone: only at the one towards the viewer both walls are seen.
static func corner_of(p: Dictionary, view: Array) -> String:
	for way: Array in [[Vector2(0.5, 0.0), "_sw"], [Vector2(0.0, 0.5), "_ne"], [Vector2(-0.5, 0.0), "_se"]]:
		if view.any(func(o: Dictionary) -> bool: return o.role in ["wall", "door"] and absf(o.z - p.z) < 1.0 and _at(o).distance_to(_at(p) + way[0]) < 0.2):
			return way[1]
	return ""


## A corner or a chimney in the shape that the style has of its own (kit.json: "..._sw" and "..._ne", "..._sandstone"), or as it is.
static func of_style(p: Dictionary, view: Array) -> Dictionary:
	var end := corner_of(p, view)
	if p.role == "chimney":
		for o: Dictionary in view:
			if o.role == "wall":
				end = "_" + String(o.sheet).get_slice("walls4_", 1)
				break
	if end == "" or find(p.sheet, String(p.id) + end).is_empty():
		return p
	p = p.duplicate()
	p.id = String(p.id) + end
	return p


static func _at(p: Dictionary) -> Vector2:
	return Vector2(p.u, p.v)


## What the generator's plan leaves out or does not think of, put right in the pieces of a "full" view:
## open shop fronts (GUIDE.md 1, 2026-12-23), a door behind a balcony and no window under it, no dormer at a chimney's foot, no gable inside a roof.
static func put_right(view: Array, type: String, shop_types: Array, dice: int, boards := {}, first := []) -> Array:
	if not view.any(func(o: Dictionary) -> bool: return String(o.sheet).ends_with("walls4_sandstone")):  # (the tiles of "_clay" are sandstone's: adobe and others have the clay roof from before, "roofs_..._adobe_clay" in kit.json)
		view = view.map(func(o: Dictionary) -> Dictionary: return o.merged({"sheet": String(o.sheet).replace("_clay", "_adobe_clay")}, true) if String(o.sheet).ends_with("_clay") else o)
	var door := {}
	var signs := {}
	var balconies: Array = []
	var stacks: Array = []
	var slopes := {}  # way it falls and cell -> how high its slope starts
	var verges := {}  # the peaks of gables that show their verge
	var hung: Array = []  # what hangs on the walls or stands at them: [place, how many cells of the wall it takes]
	for p: Dictionary in view:
		var id_ := String(p.id)
		if p.role == "door":
			door = p
		elif p.role == "sign" or id_.begins_with("lantern"):
			signs[_at(p).snapped(Vector2(0.5, 0.5))] = true
		elif id_.begins_with("balcony"):
			balconies.append(p)
		elif p.role == "chimney":
			stacks.append(_at(p))
		if id_.contains("_pk") and id_.ends_with("_rim"):
			verges[_at(p) - (Vector2(0.5, 0.0) if id_.begins_with("gx") else Vector2(0.0, 0.5))] = true
		if p.role == "roof" and id_.begins_with("r") and not id_.contains("cap"):
			slopes["%s %s" % [id_.left(2), _at(p)]] = p.z
		if p.role in ["door", "sign", "dressing"] or (p.role == "addon" and p.z < 1.0):
			hung.append([_at(p), int(id_) if id_.begins_with("porch_long") or id_.begins_with("lean_to") else 1])
	var stall := {}  # one cell beside the door, the one without the sign
	if shop_types.has(type) and not door.is_empty():
		for p: Dictionary in view:
			if p.role == "wall" and p.z < 1.0 and p.get("dir") == door.get("dir") and absf(_at(p).distance_to(_at(door)) - 1.0) < 0.01:
				var better := not signs.has(_at(p).snapped(Vector2(0.5, 0.5))) and (stall.is_empty() or posmod(dice, 2) == 0)
				if better:
					stall = p
	var board := _board(view, door, stall, String(boards.get(type, "")))
	if not board.is_empty():
		hung.append([_at(board), 1])
	var logs := view.any(func(o: Dictionary) -> bool: return String(o.sheet).ends_with("walls4_log"))
	var out: Array = lived_in(view, door, hung, dice) if logs and stall.is_empty() else []
	var hatches := 0
	if not board.is_empty():
		out.append(board)
	for p: Dictionary in view:
		var id_ := String(p.id)
		var f := id_.right(1)
		if p.role == "sign":
			p = _clear_of_porch(p, view)
		if beside_porch(p, out):
			p = p.duplicate()
			p["calm"] = true
		if p.role == "chimney" and logs:
			p = p.duplicate()
			p.id = id_.replace("chimney", "chimney_rough")
		if id_ == "flat_deck_py_nx":  # (one hatch is enough for a house with a notch)
			hatches += 1
			if hatches > 1 and not find(p.sheet, id_ + "_plain").is_empty():
				p = p.duplicate()
				p.id = id_ + "_plain"
		if id_ in ["post_outer", "post_outer_upper"] or p.role == "chimney" and not logs:
			p = of_style(p, view)
		if id_.begins_with("dormer") and stacks.any(func(s: Vector2) -> bool: return s.distance_to(_at(p)) < 1.6):
			p = _clear_of(p, view, stacks)
			if p.is_empty():
				continue
		if id_ == "val_mid":
			var other := _ridge_in_slope(p, view, slopes)
			if other.is_empty():
				other = _crease_at_gable(p, view)
			if not other.is_empty():
				out.append_array(other)
				continue
		p = eave_beside(p, view)
		if id_.contains("_pk") and slopes.get("%s %s" % (["ry", _at(p) - Vector2(0.5, 0.0)] if id_.begins_with("gx") else ["rx", _at(p) - Vector2(0.0, 0.5)]), -INF) > p.z - 1.0:
			continue  # (a gable inside a slope that goes on: its verge would stick out of the slates)
		if id_ in ["rx_eave", "ry_eave"] and (p.has("turned") or String(p.sheet).ends_with("_clay")) and _under_gable(p, view):
			p = p.duplicate()
			if p.has("turned"):  # (a gable of timber or plaster is thin: the slope's lower edge would show on it as a line)
				p.u -= 0.06 * float(id_ == "ry_eave")
				p.v -= 0.06 * float(id_ == "rx_eave")
				p.z += 0.06 * float(BuildingKit.sheet_top(p.sheet).get("step_px", 39.19))  # (up along the slope, so that it stays one face)
			p.id = id_.replace("eave", "mid")  # (the last of a wing's eaves would hang out through the gable that the main roof has there: the one before it is its end)
		elif id_ in ["rx_eave", "ry_eave"] and p.id == id_ and not p.has("turned") and String(p.sheet).ends_with("_clay"):
			var q := p.duplicate()
			q.u += float(id_ == "rx_eave")
			q.v += float(id_ == "ry_eave")
			if view.any(func(o: Dictionary) -> bool: return o.id == id_ and _at(o).distance_to(_at(q)) < 0.1) and _under_gable(q, view):
				p = p.duplicate()
				p.id += "_end"
		if id_.ends_with("_peak") and verges.has(_at(p) - (Vector2(0.0, 0.25) if id_.begins_with("rx") else Vector2(0.25, 0.0))):
			p = p.duplicate()
			p.id += "_end"  # (the plan leaves the end out where another roof starts lower down)
		if not stall.is_empty() and is_same(p, stall):
			var q := p.duplicate()
			q.id = "shop_open_" + f
			out.append(q)
			var porch := view.any(func(o: Dictionary) -> bool: return String(o.id).begins_with("porch_") and o.id != "porch_steps_" + f and o.get("dir") == p.get("dir") and _at(o).distance_to(_at(p)) < maxf(int(o.id), 1.0) + 0.1)
			if not porch:  # (a porch is roof enough)
				var w := p.duplicate()
				w.sheet = "props"
				w.id = "awning1_%s_%s" % [["red", "green", "ochre"][posmod(dice, 3)], f]
				w.role = "addon"
				out.append(w)
			continue
		if p.role == "sign" and not board.is_empty():
			continue
		if p.role == "wall":
			for b: Dictionary in balconies:
				if b.dir != p.dir:
					continue
				var off := _at(b).distance_to(_at(p))
				var storey: float = p.z / Iso3D.PX_UP
				if off < 0.1 and storey > 1.0 and storey < 3.0:
					p = p.duplicate()
					p.id = "upper_door_" + f
				elif off < 1.1 and storey < 3.0 and id_.contains("window") and not (storey < 1.0 and off > 0.1 and String(p.sheet).ends_with("_sandstone")):  # (there the window beside its brackets stays)
					p = p.duplicate()
					p.id = ("wall_plain_" if storey < 1.0 else "upper_plain_") + f
			if id_.begins_with("wall_plain") and hung.any(func(h: Array) -> bool: return h[0].distance_to(_at(p)) < h[1] + 0.1):
				p = p.duplicate()
				p["calm"] = true  # (no buttress there: the first model of the list)
		out.append(of_logs(p, view) if logs else p)
		if id_.begins_with("porch_long"):
			out.append_array(porch_posts(p, door))
	out.append_array(RoofLife.pieces(view, first))
	return out


## The posts under a long porch, one at every edge of its cells but where one would stand before the door: neither in the way of who walks in nor
## between the door and the camera, which looks along (-1, -1), so that a post hides the wall as far to its left as it stands out from it.
static func porch_posts(p: Dictionary, door: Dictionary) -> Array:
	var out: Array = []
	var f := String(p.id).right(1)
	var way := Vector2(1.0, 0.0) if f == "L" else Vector2(0.0, 1.0)
	var many := int(String(p.id).trim_prefix("porch_long").left(1))
	for k in many + 1:
		var at := _at(p) + way * (k - 0.5)
		if not door.is_empty() and door.get("dir") == p.get("dir") and stands_before(at - _at(door), way, POST_OUT):
			continue
		var q := p.duplicate()
		q.id = "porch_post%s_%s" % ["" if k > 0 and k < many else ("_a" if (k == 0) == (f == "L") else "_b"), f]  # (the model's left is the far end of a wall that looks east)
		q.u = at.x
		q.v = at.y
		out.append(q)
	return out


const POST_OUT := 0.5  # how far the posts of a porch stand out from the wall
const DOOR_HALF := 0.42  # half a door with its frame, and half a post


## Whether a thing `out` steps before the wall, `off` along it from the door, stands before the door: for who walks in or for the camera.
static func stands_before(off: Vector2, way: Vector2, out: float) -> bool:
	var a := off.dot(way)
	return a > -DOOR_HALF and a < out + DOOR_HALF


## A trade's sign that would hang through the roof of a porch, or behind it as the camera sees it (the cell before its first): moved along the wall
## to where it hangs free, a plain wall if there is one.
static func _clear_of_porch(p: Dictionary, view: Array) -> Dictionary:
	var way := Vector2(1.0, 0.0) if String(p.id).ends_with("_L") else Vector2(0.0, 1.0)
	for o: Dictionary in view:
		var id_ := String(o.id)
		if not (id_.begins_with("porch_long") or id_.begins_with("porch_roof")) or o.get("dir") != p.get("dir"):
			continue
		var many := maxi(int(id_.trim_prefix("porch_long").left(1)), 1)
		var far := (_at(p) - _at(o)).dot(way)
		if far < -1.1 or far > many - 0.9 or absf((_at(p) - _at(o)).dot(Vector2(way.y, way.x))) > 0.6:
			continue
		var best := {}
		for to: float in [many, many + 1.0, -2.0, -3.0, -1.0]:
			for w: Dictionary in view:
				if w.role != "wall" or w.z >= 1.0 or w.get("dir") != p.get("dir") or _at(w).distance_to(_at(o) + way * to) > 0.6 or String(w.id).begins_with("wall_door"):
					continue
				var bad := (2.0 if String(w.id).contains("window") else 0.0) + (3.0 if to == -1.0 else 0.0) + absf(to - far) * 0.1
				if best.is_empty() or bad < best.bad:
					best = {"bad": bad, "by": to - far}
		if not best.is_empty() and absf(best.by) > 0.1:
			var q := p.duplicate()
			q.u += way.x * best.by
			q.v += way.y * best.by
			return q
	return p


## A wing with a low ridge that runs into a higher slope: the plan lays a whole valley where only the wing's peak meets it, which leaves a hole.
## -> what lies there instead: the slope, the peak that dies in it and the ridge up to it. []: this valley is right.
static func _ridge_in_slope(p: Dictionary, view: Array, slopes: Dictionary) -> Array:
	for way: String in ["ry", "rx"]:
		var on := Vector2(0.0, 1.0) if way == "ry" else Vector2(1.0, 0.0)  # along the wing, towards the viewer
		var side := Vector2(0.25, 0.0) if way == "ry" else Vector2(0.0, 0.25)
		if absf(slopes.get("%s %s" % [way, _at(p) + on + side], -INF) - p.z) > 0.1:
			continue
		var slope := p.duplicate()
		slope.id = ("rx" if way == "ry" else "ry") + "_mid"
		var peak := p.duplicate()
		peak.id = way + "_peak"
		peak.u += side.x
		peak.v += side.y
		var list: Array = [slope, peak]
		var caps := view.filter(func(o: Dictionary) -> bool: return String(o.id).begins_with(way + "_cap") and absf((_at(o) - _at(p)).cross(on)) < 0.1 and _at(o).distance_to(_at(p)) < 3.6)
		for far: float in [0.0, 1.0]:
			var heights := {}
			for c: Dictionary in caps:
				if heights.has(c.z) or view.any(func(o: Dictionary) -> bool: return String(o.id).begins_with(way + "_cap") and _at(o).distance_to(_at(p) + on * far) < 0.1):
					continue
				heights[c.z] = true
				var q := c.duplicate()
				q.id = way + "_cap"
				q.u = p.u + on.x * far
				q.v = p.v + on.y * far
				list.append(q)
		return list
	return []


## A crease whose main roof ends right there at a gable: both slopes run on through each other, the main one with its verge. []: it doesn't.
## At the foot of the gable one piece holds all of it: there the main slope goes on down to the wing's eave (see also eave_beside).
static func _crease_at_gable(p: Dictionary, view: Array) -> Array:
	for way: String in ["x", "y"]:
		var out := Vector2(0.5, 0.0) if way == "x" else Vector2(0.0, 0.5)
		if view.any(func(o: Dictionary) -> bool: return String(o.id).begins_with("g" + way) and absf(o.z - p.z) < 1.0 and _at(o).distance_to(_at(p) + out) < 0.1):
			var main := p.duplicate()
			if _has(view, "g%s_up0" % way, _at(p) + out, p.z):
				main.id = "val_end_" + way
				var foot: Array = [main]
				for far in range(1, 5):  # (in slate, the lead that lies in this piece goes on up to the ridge)
					var up := view.filter(func(o: Dictionary) -> bool: return o.id == "val_mid" and _at(o).distance_to(_at(p) - Vector2(far, far)) < 0.1 and o.z > p.z)
					if up.is_empty() or find(p.sheet, "val_lead").is_empty():
						break
					foot.append(up[0].duplicate())
					foot[-1].id = "val_lead"
				return foot
			main.id = "r%s_end" % way
			var wing := p.duplicate()
			wing.id = "r%s_mid" % ("y" if way == "x" else "x")
			return [main, wing]
	return []


static func _has(view: Array, id_: String, at: Vector2, z: float) -> bool:
	return view.any(func(o: Dictionary) -> bool: return o.id == id_ and absf(o.z - z) < 1.0 and _at(o).distance_to(at) < 0.1)


## The lowest piece of a roof where another one meets it: the eave of a wing beside such a crease is cut at it too, and the board of a gable, which
## ends over the corner of the house, runs on where another roof's eave goes on there.
static func eave_beside(p: Dictionary, view: Array) -> Dictionary:
	var id_ := String(p.id)
	var to := ""
	if id_ == "rx_eave" and _has(view, "val_mid", _at(p) - Vector2(1.0, 0.0), p.z) and _has(view, "gy_up0", _at(p) + Vector2(-1.0, 0.5), p.z) \
			or id_ == "ry_eave" and _has(view, "val_mid", _at(p) - Vector2(0.0, 1.0), p.z) and _has(view, "gx_up0", _at(p) + Vector2(0.5, -1.0), p.z):
		to = "_val"
	elif id_ == "gx_dn0_rim" and _has(view, "ry_eave", _at(p) - Vector2(0.5, 1.0), p.z) or id_ == "gy_dn0_rim" and _has(view, "rx_eave", _at(p) - Vector2(1.0, 0.5), p.z):
		to = "_on"
	if to == "":
		return p
	p = p.duplicate()
	p.id = id_ + to
	return p

## Does a gable of dressed stone, or any gable of a roof planned anew (TURNED_ROOF), stand on the wall below this eave?
static func _under_gable(p: Dictionary, view: Array) -> bool:
	var on := _at(p) + (Vector2(0.5, 0.0) if String(p.id).begins_with("ry") else Vector2(0.0, 0.5))
	return view.any(func(o: Dictionary) -> bool: return String(o.id).begins_with("gx" if String(p.id).begins_with("ry") else "gy") and (p.has("turned") or String(o.sheet).ends_with("gables_sandstone")) and _at(o).distance_to(on) < 0.1)


## A dormer that would stand at a chimney's foot, moved along its slope to the nearest free cell. {}: there is none.
static func _clear_of(p: Dictionary, view: Array, stacks: Array) -> Dictionary:
	var way := Vector2(1.0, 0.0) if String(p.id).ends_with("_x") else Vector2(0.0, 1.0)
	var at := _at(p)
	for far: float in [1.0, -1.0, 2.0, -2.0, 3.0, -3.0]:
		var to := at + way * far
		var on := func(cell: Vector2, whole: bool) -> bool: return view.any(func(o: Dictionary) -> bool:
			return o.role == "roof" and String(o.id).begins_with("r" + String(p.id).right(1)) and not String(o.id).contains("cap") and not (whole and String(o.id).ends_with("_end")) and _at(o).distance_to(cell) < 0.1)
		if not on.call(to, true) or stacks.any(func(s: Vector2) -> bool: return s.distance_to(to) < 1.6):
			continue
		if view.any(func(o: Dictionary) -> bool: return not is_same(o, p) and String(o.id).begins_with("dormer") and _at(o).distance_to(to) < 1.6):
			continue
		var q := p.duplicate()
		q.u += way.x * far
		q.v += way.y * far
		return q
	return {}


## The shop sign of a trade for which the 2D kit has no board (building_kit.json "signs3d"): where that kit would hang one, beside the door
## and not over the open front; the next cell of the wall when that is taken. {}: no place.
static func _board(view: Array, door: Dictionary, stall: Dictionary, name_: String) -> Dictionary:
	if name_ == "" or door.is_empty():
		return {}
	var best := {}
	for p: Dictionary in view:
		var far := _at(p).distance_to(_at(door))
		if p.role != "wall" or p.z >= 1.0 or p.get("dir") != door.get("dir") or far < 0.9 or far > 2.1 or (not stall.is_empty() and is_same(p, stall)):
			continue
		if best.is_empty() or far < _at(best).distance_to(_at(door)) - 0.01:
			best = p
	if best.is_empty():
		return {}
	best = best.duplicate()
	best.sheet = "signs4"
	best.id = "sign_%s_%s" % [name_, String(best.id).right(1)]
	best.role = "sign"
	return _clear_of_porch(best, view)


## In the opened view ("inside"), a low wall that meets a full one goes up to it in steps.
static func steps(view: Array) -> Array:
	var ends := {}  # where a full wall ends
	for p: Dictionary in view:
		if p.role == "interior":
			var half := Vector2(0.0, 0.5) if int(p.dir[0]) != 0 else Vector2(0.5, 0.0)
			ends[(_at(p) + half).snapped(Vector2(0.5, 0.5))] = true
			ends[(_at(p) - half).snapped(Vector2(0.5, 0.5))] = true
	var out: Array = []
	for p: Dictionary in view:
		if p.role == "stub" and not String(p.id).begins_with("stub_door") and not String(p.sheet).ends_with("_log"):  # (a wall of logs ends at a post: _wall_post)
			var east := int(p.dir[0]) != 0
			var left := Vector2(0.0, 0.5) if east else Vector2(-0.5, 0.0)  # (the model's left end)
			for side: String in ["l", "r"]:
				if ends.has((_at(p) + (left if side == "l" else -left)).snapped(Vector2(0.5, 0.5))):
					p = p.duplicate()
					p.id = "stub_step_%s_%s" % [side, String(p.id).right(1)]
					break
		out.append(p)
	return out


## What stays of a house where it opens round the hero behind it (the owner, 28 December: "a 1/2 tile wall shown around the edges"): the low
## walls of the opened view, on all sides. They stand within the full ones and are drawn only while there is a hole.
static func _low_walls(j: Job, dice: int) -> Array:
	var out: Array = []
	var seen := {}
	for p: Dictionary in j.rim:
		var way: Vector2i = p.get("dir", Vector2i.ZERO)
		var s := {} if p.role == "plinth" else spot(p, Vector2(j.corner), dice, seen)
		if not s.is_empty():
			if p.role != "stub":
				s.cut = STUB
			elif way.x < 0 or way.y < 0:  # (a far wall: its finished side to the camera, its back on the edge)
				s.at.origin -= Vector3(way.x, 0.0, way.y) * BACK
			out.append(s)
	var cells := {}
	for c in BuildingShape.cells(BuildingShape.parts_of(j.b)):
		cells[c] = true
	var laid: String = (kit().floors.get(j.floor_kind, kit().floors["flagstone"]) as Dictionary).mesh[0]
	out.append({"mesh": laid, "model": _laid(laid, cells, {}, j.corner, 0.0), "at": Transform3D.IDENTITY, "id": "floor", "roof": false,
		"tone": 0.42})  # (an open floor in the sun would outshine the street)
	return out


## The same for a finished set, whose own mesh has none. May run on another thread, after rim_ready() here.
static func rim_made(b_: Dictionary) -> Made:
	var j := Job.new()
	j.b = b_
	j.corner = (b_.rect as Rect2i).position
	_plan_lock.lock()
	j.rim = BuildingKit.assemble(b_, {"mode": "occluded"})
	_plan_lock.unlock()
	j.floor_kind = InteriorView.floor_of(b_)
	var m := Made.new()
	var worn := Lie.new()
	worn.dice = 0
	worn.much = 0.09
	_add(m, RIM, _low_walls(j, 0), worn, true)
	return m


static func rim_ready(b_: Dictionary) -> bool:
	if not has_style(style_of(b_)):
		return false
	if _numbers.is_empty() or not _stale.is_empty():
		_book()
		_refresh()
	return true


## Its node, for its place in the world; null where the kit has no such walls.
static func rim_node(b_: Dictionary, m: Made) -> MeshInstance3D:
	if not m.parts.has(RIM):
		return null
	var mi := MeshInstance3D.new()
	mi.name = "Rim"
	mi.mesh = m.parts[RIM][0]
	for i in (m.parts[RIM][1] as Array).size():
		mi.set_surface_override_material(i, _material(m.parts[RIM][1][i], false))
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visible = false
	mi.position = Iso3D.at((b_.rect as Rect2i).position, Iso3D.up_of_px(int(b_.get("level", 0)) * Heights.level_px())) - Vector3(0.5, 0.0, 0.5)
	return mi


## The opened house: far walls, low near walls, floors, furniture and lamps of both storeys.
static func _inside(j: Job, dice: int, m: Made) -> Dictionary:
	var out := {}
	var corner := Vector2(j.corner)
	var shape := BuildingShape.parts_of(j.b)
	var round_hole := {}  # the cells of the stairwell and round it
	var logs: bool = InteriorLayout.furnish_plan(String(j.b.get("type", ""))).get("finish", "") == "log" and style_of(j.b) == "log"
	var above: Array = j.layout.get("floors", [])
	for c: Vector2i in (above[1].openings if above.size() > 1 else []):
		for d: Vector2i in [Vector2i.ZERO, Vector2i(-1, 0), Vector2i(0, -1)]:
			round_hole[c + d] = true
	for storey_ in 2:
		var pre := "" if storey_ == 0 else "up_"
		var seen := {}
		for p: Dictionary in (j.room if storey_ == 0 else j.upper):
			if p.role == "plinth":  # (the near ones stand with the outside, and none stands in a room)
				continue
			if p.role == "post" and not p.has("clip") and _far_corner(Vector2(p.u, p.v), shape):  # (its outer stones or logs would stick through the plaster)
				continue
			if p.role == "post" and not p.has("clip") and String(p.sheet).ends_with("walls4_log"):
				_wall_post(out, pre + "in_walls", Vector2(p.u, p.v), shape, corner, j.up * storey_, seen)
				continue
			var s := spot(p, corner, dice, seen, j.up * storey_)
			if s.is_empty():
				continue
			if p.has("clip"):
				s.cut = STUB + j.up * storey_
			var low: bool = p.role == "stub" or p.has("clip")
			if not low and String(s.mesh).contains("window") and _behind_tall(s.at, j, storey_):  # (nobody sees these walls from outside)
				var plain := String(s.mesh).replace("interior_window", "interior_plain").replace("in_window", "in_wall")
				if _numbers.has(plain):
					s.mesh = plain
			if not low and String(s.mesh).contains("window"):
				s["pane"] = true
				m.panes[storey_].append(s.at)
			_put(out, ("stub" if storey_ == 0 else "up_in_stub") if low else pre + "in_walls", s)
			if not low and logs and String(s.mesh).contains("window"):  # (no panes and no flower boxes in a barn)
				s.mesh = String(s.mesh).replace("interior_window", "interior_plain").replace("in_window", "in_wall")
				if m.panes[storey_].size() > 0 and s.has("pane"):
					m.panes[storey_].pop_back()
				s.erase("pane")
			if not low and logs and not String(s.mesh).ends_with("door") and _in_wall(String(s.mesh)):
				_dress_stone(out, pre + "in_walls", s, posmod(hash([dice, p.u, p.v]), 4), "log_")
			if not low and String(s.mesh).begins_with("castlestone_in_") and not String(s.mesh).ends_with("door"):
				_dress_stone(out, pre + "in_walls", s, posmod(hash([dice, p.u, p.v]), 4))
			if storey_ == 0 and not low and round_hole.has(Vector2i(Vector2(p.u, p.v).floor())):  # (seen from upstairs, down the stairwell)
				_put(out, "up_in_walls", s)
	var plans: Array = j.layout.get("floors", [])
	for i in maxi(1, plans.size()):
		var f: Dictionary = plans[i] if i < plans.size() else {}
		_rooms_of(out, m, j, f, i, shape)
	return out


## The halls of a castle show the stone it is built of: its outside wall and foot once more, before the plaster of an ordinary room.
## A barn or a stable shows its logs ("finish": "log").
static func _dress_stone(out: Dictionary, part: String, s: Dictionary, luck: int, kind := "castlestone_") -> void:
	var sort := "abcd"[luck]
	for name_: String in [kind + ("window_" if String(s.mesh).contains("window") else "wall_"), kind + "plinth_"]:
		if not _numbers.has(name_ + sort):
			sort = "ab"[luck % 2]
		var stone := s.duplicate()
		stone.mesh = name_ + sort
		stone.erase("pane")
		_put(out, part, stone)


static func _in_wall(mesh: String) -> bool:
	return mesh.contains("_in_w") or mesh.begins_with("interior_")


## The logs of the outside cross at a corner and would lie in the room: seen from inside there stands a squared post (the owner, 28 December).
static func _wall_post(out: Dictionary, part: String, at: Vector2, shape: Array[Rect2i], corner: Vector2, y: float, seen: Dictionary) -> void:
	var q := (at + Vector2(0.51, 0.51)).floor()
	if seen.has(q):
		return
	seen[q] = true
	var to := Vector2.ZERO
	var there := 0
	for c: Vector2 in [Vector2(0, 0), Vector2(-1, 0), Vector2(0, -1), Vector2(-1, -1)]:
		if shape.any(func(r: Rect2i) -> bool: return r.has_point(Vector2i(q + c))):
			to += c + Vector2(0.5, 0.5)
			there += 1
	var p := q - corner + to.sign() * (0.04 if there == 3 else 0.09)
	_put(out, part, {"mesh": "wall_post", "id": "room", "roof": false, "at": Transform3D(Basis.IDENTITY, Vector3(p.x, y, p.y))})


## Does something tall stand before this piece of a far wall? In new worlds a window there gives way to plain wall.
static func _behind_tall(at: Transform3D, j: Job, storey_: int) -> bool:
	var plans: Array = j.layout.get("floors", [])
	if BuildingShape.layout_version < InteriorLayout.FURNISH_FROM or storey_ >= plans.size():
		return false
	var p := Vector2(at.origin.x, at.origin.z)
	for f: Dictionary in plans[storey_].furniture:
		if KitLight.TALL.has(f.tag) or f.tag == "seed_drawers":
			var r := Rect2(Vector2(f.cell - j.corner), Vector2(f.size)).grow(0.12)
			if r.has_point(p):
				return true
	return false


## Is this the corner where two far walls meet with the room in front of them?
static func _far_corner(at: Vector2, shape: Array[Rect2i]) -> bool:
	var there := 0
	for c: Vector2i in [Vector2i(0, 0), Vector2i(-1, 0), Vector2i(0, -1), Vector2i(-1, -1)]:
		for r in shape:
			if r.has_point(Vector2i((at + Vector2(0.51, 0.51)).floor()) + c):
				there += 1 if c == Vector2i(0, 0) else 9
				break
	return there == 1


static func _rooms_of(out: Dictionary, m: Made, j: Job, f: Dictionary, level: int, parts: Array[Rect2i]) -> void:
	var corner := j.corner
	var pre := "in_" if level == 0 else "up_in_"
	var y := j.up * level
	var stair: Array = (f.get("stairs", []) as Array) if level == 0 else []
	var hole := {}
	for c: Vector2i in f.get("openings", []):
		hole[c] = true
	# the floor
	var sort: Dictionary = kit().floors.get(j.floor_kind, {})
	if sort.is_empty():
		m.stand_ins["floor " + j.floor_kind] = true
		sort = kit().floors["planks" if j.floor_kind == "planks" else "flagstone"]
	if level == 1:
		sort = kit().floors["planks"]
	var tiles: Array = sort.mesh
	var room_of := {}
	for r: Dictionary in f.get("rooms", []):
		for c: Vector2i in r.cells:
			room_of[c] = r.id
	var rim := {}
	var wood := {}  # floor cells that get boards or tiles one by one
	for r in parts:
		for z in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				var c := Vector2i(x, z)
				var a := c - corner
				if not hole.has(c) and sort.mesh[0] in ["floor_boards", "floor_flags", "floor_tiles", "floor_earth"]:
					wood[c] = true
				elif not hole.has(c):
					var tile := {"mesh": tiles[posmod(a.x * 7 + a.y * 3 + (a.x * a.y) % 3, tiles.size())], "at": Transform3D(Basis.IDENTITY, Vector3(a.x + 0.5, y, a.y + 0.5)),
						"id": "floor", "roof": true, "slide": Vector2(a.x, -a.y) * float(sort.get("shift", 0.0))}
					_put(out, pre + "floor", tile)
				if not room_of.has(c):
					rim[c] = true
	# the walls between the rooms run on through the outer row to the drawn wall
	var whose := room_of.duplicate()
	for c: Vector2i in rim:
		for d: Vector2i in [Vector2i(0, 1), Vector2i(1, 0), Vector2i(0, -1), Vector2i(-1, 0), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
			if room_of.has(c + d):
				whose[c] = room_of[c + d]
				break
	if not wood.is_empty():
		_put(out, pre + "floor", {"mesh": sort.mesh[0], "model": _laid(sort.mesh[0], wood, whose, corner, y), "at": Transform3D.IDENTITY, "id": "floor", "roof": true})
	var gates := {}
	var full: bool = BuildingShape.layout_version >= InteriorLayout.FURNISH_FROM and InteriorLayout.furnish_plan(String(j.b.get("type", ""))).has("shut")
	for d: Dictionary in f.get("doors", []):
		gates[[d.cell, d.to]] = true
		gates[[d.to, d.cell]] = true
	if full:
		_put_walls(out, m, f, whose, room_of, gates, corner, pre + "walls", y, level, style_of(j.b) == "castlestone", (f.get("rooms", []) as Array).filter(func(r: Dictionary) -> bool: return r.type == "dungeon_cells" or r.type == "vault" and String(j.b.get("set", "")) != "").map(func(r: Dictionary) -> int: return r.id), _side_rooms(j.b, f))
	for c: Vector2i in ({} if full else whose):
		for e: Array in [[Vector2i(1, 0), 90.0], [Vector2i(0, 1), 0.0]]:
			var o: Vector2i = c + e[0]
			if whose.has(o) and whose[o] != whose[c]:
				var a := Vector2(c - corner) + Vector2(0.5, 0.5) + Vector2(e[0]) * 0.5
				var dice := posmod(hash([c - corner, e[0]]), 1009)
				_put(out, pre + "walls", {"mesh": "room_door" if gates.has([c, o]) else "room_wall", "id": "room", "roof": false, "slide": Vector2((dice % 97) / 97.0, (dice % 8) / 8.0), "tone": 0.54 + 0.20 * (dice % 101) / 100.0, "at": Transform3D(Basis(Vector3.UP, deg_to_rad(e[1])), Vector3(a.x, y, a.y))})
	# the furniture
	var tops := {}
	var kinds := {}
	for r: Dictionary in f.get("rooms", []):
		kinds[r.id] = "%s/%s" % [j.b.get("type", ""), r.get("type", "")]
	for p: Dictionary in f.get("furniture", []):
		if full and p.tag == "counter":  # (it runs on to the wall at one end, over the row nobody walks)
			p = p.duplicate()
			var on := Vector2i(1, 0) if p.facing in ["S", "N"] else Vector2i(0, 1)
			p["to_wall"] = [[-on, p.cell - on], [on, p.cell + (p.size as Vector2i) * on]].filter(func(e: Array) -> bool: return rim.has(e[1])).map(func(e: Array) -> Vector2i: return e[0])
		_furnish(out, m, p, corner, pre + "furniture", y, tops, level, kinds.get(p.get("room", -1), ""))
	for rug in Furnish.rugs(j.b, f, corner):  # (only the picture has them)
		var wide: Vector2 = rug.big if rug.turn == 0.0 else Vector2(rug.big.y, rug.big.x)
		_put(out, pre + "furniture", {"mesh": Furnish.RUG, "id": "rug", "at": Transform3D(Basis(Vector3.UP, deg_to_rad(rug.turn)) * Basis.from_scale(Vector3(wide.x / Furnish.RUG_SIZE.x, 1.0, wide.y / Furnish.RUG_SIZE.y)), Vector3(rug.at.x, y + FLOOR + 0.012, rug.at.y))})
	m.tops[level].append_array(Furnish.slots(j.b, f, corner, y))
	if not open_air(j.b):
		_hang(out, m, f, kinds, j.b.get("type", ""), whose, [j.b.get("door", corner), j.b.get("inside", corner)], corner, pre + "furniture", y, level)
	for s: Array in j.flight:
		var k := find(s[2], s[1])
		if not k.is_empty():
			var a: Vector2i = s[0] - corner
			_put(out, pre + "furniture", {"mesh": k.mesh, "id": s[1], "at": Transform3D(Basis(Vector3.UP, deg_to_rad(float(k.turn))), Vector3(a.x + 0.5, 0.0, a.y + 0.5))})
	# the lamps
	var from: Vector2i = j.b.get("inside", corner)
	if level == 1 and not (j.layout.floors[0].stairs as Array).is_empty():
		from = j.layout.floors[0].stairs[0].get("landing_in", j.layout.floors[0].stairs[0].landing)
	if f.is_empty():
		f = {"rooms": [{"id": 0, "cells": _all_cells(parts), "public": true}], "furniture": []}
	m.lights[level] = KitLight.plan(f, corner, from, tops, rim)
	if open_air(j.b):
		_fence_round(out, j.b, corner)
		m.lights[level] = []  # (only the open fires)
		for p: Dictionary in f.furniture:
			if p.tag == "brazier":
				var c := Vector2(p.cell - corner) + Vector2(0.5, 0.5)
				var fire_ := {"by": "fire", "group": "A", "at": Vector3(c.x, 0.86, c.y + 0.35), "power": 2.2, "flame": 2.4, "size": 0.85, "tag": p.tag, "turn": 0.0, "piece": p.id, "room": p.room, "main": (m.lights[level] as Array).is_empty(), "focal": true, "reach": 9.0}
				m.lights[level].append(fire_)
	elif not InteriorLayout.furnish_plan(String(j.b.get("type", ""))).is_empty():
		_burn_on_walls(out, m.lights[level], f, corner, y)
	for l: Dictionary in m.lights[level]:
		var burns: Array = m.fires.get([level, l.get("piece", -1)], [])
		if l.by == "fire" and not burns.is_empty():  # (this fireplace burns further in than the kit's hearth)
			l.at = burns[0]
			l.size = burns[1]
			continue
		l.at.y += y
		if l.by == "candles":
			_put(out, pre + "furniture", {"mesh": "candles", "id": "candles", "at": Transform3D(Basis.IDENTITY, l.at)})
		elif l.by == "lantern" and not l.get("hung", false):
			_put(out, pre + "furniture", {"mesh": "lantern", "id": "lantern", "at": Transform3D(Basis(Vector3.UP, deg_to_rad(l.turn)), l.hook + Vector3(0.0, y, 0.0))})


## Is this a place under the open sky (the fighting pit), with a fence round it for walls?
static func open_air(b_: Dictionary) -> bool:
	return bool(SetCatalogue.info(String(b_.get("set", ""))).get("open_air", false))


## The fence of such a place: along its outer edge, a gap with a post on both sides at the door.
static func _fence_round(out: Dictionary, b_: Dictionary, corner: Vector2i) -> void:
	var r: Rect2i = b_.rect
	for y in r.size.y:
		for x in r.size.x:
			var c := Vector2i(x, y)
			for e: Array in [[Vector2i(1, 0), 90.0], [Vector2i(-1, 0), 90.0], [Vector2i(0, 1), 0.0], [Vector2i(0, -1), 0.0]]:
				if r.has_point(r.position + c + e[0]):
					continue
				var way := Vector2(e[0])
				var at := Vector2(c + r.position - corner) + Vector2(0.5, 0.5) + way * 0.42
				var turn := Basis(Vector3.UP, deg_to_rad(e[1]))
				_put(out, "furniture", {"mesh": "home_ring_gate" if r.position + c == b_.door else "home_ring_rail", "id": "room", "roof": false, "at": Transform3D(turn, Vector3(at.x, 0.0, at.y))})
				if r.position + c == b_.door:
					_put(out, "furniture", {"mesh": "home_ring_gate", "id": "room", "roof": false, "at": Transform3D(turn, Vector3(at.x, 0.0, at.y) + turn.x)})


const ROOM_WALLS := {"dungeon_cells": ["home_cell_grille", "home_cell_gate"], "ring": ["home_ring_rail", "home_ring_gate"]}  # [wall, gate] of rooms that have their own


static func _kind_of(f: Dictionary, room: int) -> String:
	for r: Dictionary in f.get("rooms", []):
		if r.id == room:
			return r.type
	return ""


## The street door of a barn is two leaves, three cells wide: the pieces of the wall on both sides of the door go.
static func _barn_doors(view: Array) -> Array:
	var out: Array = []
	var at := Vector2.INF
	var way := Vector2i.ZERO
	for p: Dictionary in view:
		if String(p.id).contains("_door_") and p.role in ["wall", "door", "stub", "interior"] and float(p.z) < 1.0 and p.get("dir") is Vector2i:
			at = _at(p)
			way = p.dir
	for p: Dictionary in view:
		var id_ := String(p.id)
		if id_.begins_with("wall_window_") and String(p.sheet) == "kit4/walls4_log":  # (no curtains and flower boxes on a barn)
			p = p.duplicate()
			p.id = id_.replace("window", "plain")
		if at != Vector2.INF and not p.role in ["plinth", "roof"] and float(p.z) < 1.0 and p.get("dir") == way:
			var d: Vector2 = (_at(p) - at).abs()
			if id_.begins_with("door_hood"):
				continue
			if d.x + d.y < 0.1 and id_.contains("_door_"):
				p = p.duplicate()
				p.merge({"sheet": "kit4/walls4_log", "id": id_.replace("wall_door", "wall_door_barn").replace("stub_door", "stub_barn").replace("interior_door", "interior_barn")}, true)
			elif d.x + d.y < 1.6 and minf(d.x, d.y) < 0.1:
				continue
		out.append(p)
	return out


## The rooms of a drawn plan but the first: id -> true.
static func _side_rooms(b: Dictionary, f: Dictionary) -> Dictionary:
	var out := {}
	if SetCatalogue.from_kit(String(b.get("set", ""))) or b.has("home"):
		for r: Dictionary in (f.get("rooms", []) as Array).slice(1):
			out[r.id] = true
	return out


## The lanterns and torches that hang on the walls burn too, as many as a house may have, those furthest from the other lamps first.
static func _burn_on_walls(out: Dictionary, lights: Array, f: Dictionary, corner: Vector2i, y: float) -> void:
	var all: Array[Dictionary] = []
	for part: String in out:
		for p: Dictionary in out[part]:
			if p.get("id", "") == "on_walls" and String(p.mesh) in ["lantern_wall_m", "torch_wall_m"] and absf((p.at as Transform3D).origin.y - y - 1.25) < 0.5:
				var way: Vector3 = (p.at as Transform3D).basis.z
				var at: Vector3 = (p.at as Transform3D).origin + Vector3(0.0, 0.42, 0.0) + way * 0.28
				var c := corner + Vector2i(floori(at.x + way.x * 0.8), floori(at.z + way.z * 0.8))
				for r: Dictionary in f.get("rooms", []):
					if c in (r.cells as Array):
						all.append({"by": "lantern", "group": "A" if p.mesh == "torch_wall_m" else "B", "at": at - Vector3(0.0, y, 0.0), "power": 1.9, "flame": 2.0, "size": 1.0, "tag": "", "turn": 0.0, "piece": -1,
							"hung": true, "room": r.id, "main": false, "focal": false, "reach": 6.0})
	while lights.size() < KitLight.MOST and not all.is_empty():
		var best := 0
		var most := -1.0
		for i in all.size():
			var near := 99.0
			for l: Dictionary in lights:
				near = minf(near, Vector2(l.at.x, l.at.z).distance_to(Vector2(all[i].at.x, all[i].at.z)))
			if near > most:
				most = near
				best = i
		if most < 3.0:
			return
		lights.append(all.pop_at(best))


## The walls inside a furnished house of a new world: as high as a room round the bedroom in the corner toward the viewer, and none between rooms that are
## open to each other (InteriorLayout._open_rooms). Never a low one (the owner, 27 December). They run on through the outer row to the house's own
## walls, those toward the viewer too: no gap at their ends (the owner, 28 December).
static func _put_walls(out: Dictionary, m: Made, f: Dictionary, whose: Dictionary, room_of: Dictionary, gates: Dictionary, corner: Vector2i, part: String, y: float, level: int, stone := false, cages: Array = [], side_rooms := {}) -> void:
	var shut := {}  # pairs of rooms with a wall between them
	for c: Vector2i in room_of:
		for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
			if room_of.has(c + d) and room_of[c + d] != room_of[c] and not gates.has([c, c + d]):
				shut[[room_of[c], room_of[c + d]]] = true
	var ends := {}  # where a piece of wall ends -> the ways it goes from there
	for c: Vector2i in whose:
		for e: Array in [[Vector2i(1, 0), 90.0], [Vector2i(0, 1), 0.0]]:
			var o: Vector2i = c + e[0]
			if whose.has(o) and shut.has([whose[c], whose[o]]):
				var a := Vector2(c - corner) + Vector2(0.5, 0.5) + Vector2(e[0]) * 0.5
				var own: Array = ROOM_WALLS.get(_kind_of(f, whose[c]), ROOM_WALLS.get(_kind_of(f, whose[o]), [])) if not side_rooms.is_empty() else []
				if not gates.has([c, o]) and room_of.has(o) and own.is_empty():  # (nothing hangs on bars or rails)
					m.inner[[level, o, "W" if (e[0] as Vector2i).x != 0 else "N"]] = true
				if not own.is_empty():  # (the bars of a cell, the fence of a ring)
					var gap: bool = gates.has([c, o])
					_put(out, part, {"mesh": own[int(gap)], "id": "room", "roof": false, "at": Transform3D(Basis(Vector3.UP, deg_to_rad(e[1])), Vector3(a.x, y, a.y))})
				elif (stone or whose[c] in cages or whose[o] in cages) and not gates.has([c, o]):  # (of stone too, both ways: in a castle, and round the cells of a jail: no iron fences indoors, the owner, 29 December)
					for back: float in [0.0, 180.0]:
						var s := {"mesh": "castlestone_in_wall", "id": "room", "roof": false, "at": Transform3D(Basis(Vector3.UP, deg_to_rad(e[1] + back)), Vector3(a.x, y, a.y))}
						_put(out, part, s)
						if back == 0.0:  # (the other side looks away from the camera)
							_dress_stone(out, part, s, posmod(hash([c, back]), 4))
				else:
					# (before a side room at the back an open frame, as in the approved tavern: the room behind stays in sight)
					var kind := "room_frame" if side_rooms.has(whose[c]) and not side_rooms.has(whose[o]) else "room_full"
					_put(out, part, {"mesh": kind + "_door" if gates.has([c, o]) else kind, "id": "room", "roof": false, "at": Transform3D(Basis(Vector3.UP, deg_to_rad(e[1])), Vector3(a.x, y, a.y))})
				if own == ROOM_WALLS.ring:
					continue
				var along := Vector2(e[0].y, e[0].x)
				for s: float in [-1.0, 1.0]:
					var n := a + along * 0.5 * s
					if not ends.has(n):
						ends[n] = []
					ends[n].append(-along * s)
	for n: Vector2 in ends:  # a post where a wall ends, turns or meets another; at the house's own walls it stands clear of them
		var ways: Array = ends[n]
		if ways.size() == 2 and ways[0] == -ways[1]:
			continue
		var p: Vector2 = n + ways[0] * 0.11 if ways.size() == 1 else n
		_put(out, part, {"mesh": "room_post", "id": "room", "roof": false, "at": Transform3D(Basis.IDENTITY, Vector3(p.x, y, p.y))})


## A wooden floor as one model: narrow boards of sculpted oak, along the first room and across the next, over a dark ground that shows in the joints.
## Each has a tone of its own and two nails where it begins, none ends where its neighbour ends. whose: cell -> room.
static func _boards(cells: Dictionary, whose: Dictionary, corner: Vector2i, y: float) -> Dictionary:
	var rooms := {}
	for c: Vector2i in cells:
		var r: int = whose.get(c, -1)
		rooms[r] = (rooms[r] as Rect2i).expand(c) if rooms.has(r) else Rect2i(c, Vector2i.ZERO)
	var main: int = rooms.keys().min()
	var main_x: bool = rooms[main].size.x >= rooms[main].size.y
	var wide := 1.0 / BOARDS
	var span: float = OAK[1]
	var oak: Color = OAK[2]
	var nail := Color(0.07, 0.055, 0.05, OAK[0])
	var q := Quads.new()
	for c: Vector2i in cells:
		var r: int = whose.get(c, -1)
		var x_way := main_x == (posmod(r - main, 2) == 0)
		var on := Vector2i(1, 0) if x_way else Vector2i(0, 1)
		if cells.has(c - on) and whose.get(c - on, -1) == r:
			continue  # (its boards run on from the cell before)
		var many := 1
		while cells.has(c + on * many) and whose.get(c + on * many, -1) == r:
			many += 1
		var a := c - corner
		var row := a.y if x_way else a.x
		var step := float(a.x if x_way else a.y)
		q.lay(Rect2(a, Vector2.ONE + Vector2(on * (many - 1))), y + FLOOR, true, Rect2(0, 0, 0.6, 0.6), Color(oak.r * 0.62, oak.g * 0.58, oak.b * 0.54, OAK[0]))
		for i in BOARDS:
			var from := row + i * wide + GAP * 0.5
			var dice := posmod(hash([r, row, i]), 1009)
			var first := (dice % 7) * 0.25  # (where the boards of this row begin)
			var at := step
			while at < step + many - 0.001:
				var piece := floorf((at - first) / BOARD + 0.001)
				var end := first + (piece + 1.0) * BOARD
				var to := minf(end, step + many)
				var luck := posmod(hash([dice, int(piece)]), 1009)
				var tone := 0.86 + 0.28 * (luck % 101) / 100.0
				var long := (to - GAP if to == end else to) - at
				var part := Rect2(at, from, long, wide - GAP) if x_way else Rect2(from, at, wide - GAP, long)
				q.lay(part, y + FLOOR + 0.006, x_way, Rect2((at - end) / span + (luck % 13) * 0.077, (luck % 29) * 0.034, long / span, (wide - GAP) / span), Color(tone * oak.r, tone * oak.g, tone * oak.b, OAK[0]))
				if at == end - BOARD or at - (end - BOARD) < 0.001:
					for n: float in [0.24, 0.70]:
						var pin := Vector2(at + 0.045, from + wide * n)
						q.dot(pin if x_way else Vector2(pin.y, pin.x), 0.018, y + FLOOR + 0.007, nail)
				at = to
	return q.model()


## A floor of flagstones (three to a cell, every second row moved by half a stone) or of burnt tiles (four), light ones and dark ones, each in a
## tone of its own and cut from another place of the sculpted face.
static func _slabs(cells: Dictionary, corner: Vector2i, y: float, stone: bool) -> Dictionary:
	var look: Array = FLAG if stone else TILE
	var n := 3 if stone else 4
	var q := Quads.new()
	for c: Vector2i in cells:
		var a := c - corner
		var ground: Color = look[3]
		q.lay(Rect2(a, Vector2.ONE), y + FLOOR, true, Rect2(0, 0, 0.5, 0.5), Color(ground.r * 0.68, ground.g * 0.66, ground.b * 0.64, look[0]))
		for i in n:
			var row := a.y * n + i
			var shift := 0.5 if stone and posmod(row, 2) == 1 else 0.0
			var at := float(a.x * n)
			while at < (a.x + 1) * n - 0.001:
				var which := floorf(at + shift + 0.001)
				var end := which + 1.0 - shift
				var to := minf(end, float((a.x + 1) * n))
				var luck := posmod(hash([int(which), row]), 1009)
				var tone := 0.90 + 0.20 * (luck % 101) / 100.0
				var base: Color = look[2] if luck % 7 < (3 if stone else 4) else look[3]
				var lie := Rect2(at / n, row / float(n) + GAP * 0.5, (to - at) / n - (GAP if to == end else 0.0), 1.0 / n - GAP)
				q.lay(lie, y + FLOOR + 0.006, true, Rect2((at - which) / n / look[1] + (luck % 23) * 0.043, (luck % 31) * 0.032, lie.size.x / look[1], lie.size.y / look[1]), Color(base.r * tone, base.g * tone, base.b * tone, look[0]))
				at = to
	return q.model()


## Trodden earth (barns, stables): one picture that runs on from cell to cell, darker and lighter by the way it is used, with straw trodden into it.
static func _earth(cells: Dictionary, corner: Vector2i, y: float) -> Dictionary:
	var q := Quads.new()
	var tone := func(p: Vector2) -> Color:
		var n := 0.82 + 0.10 * sin(p.x * 1.3 + 0.7 * sin(p.y * 0.9)) + 0.08 * sin(p.y * 1.7 + p.x * 0.6)
		return Color(EARTH[2].r * n, EARTH[2].g * n, EARTH[2].b * n, EARTH[0])
	for c: Vector2i in cells:
		var a := Vector2(c - corner)
		q.lay(Rect2(a, Vector2.ONE), y + FLOOR, true, Rect2(a.x / EARTH[1], 1.0 - posmod(c.y - corner.y, 3) / EARTH[1], 1.0 / EARTH[1], 1.0 / EARTH[1]), EARTH[2])
		var k := q.c.size() - 4
		for i in 4:
			q.c[k + i] = tone.call(a + [Vector2.ZERO, Vector2(1, 0), Vector2.ONE, Vector2(0, 1)][i])
		for i in 7:
			var luck := posmod(hash([c - corner, i]), 100003)
			var at := a + Vector2(0.04 + 0.80 * (luck % 97) / 97.0, 0.04 + 0.80 * (luck % 89) / 89.0)
			var long := 0.07 + 0.10 * (luck % 13) / 13.0
			var pale := 0.75 + 0.4 * (luck % 11) / 11.0
			q.lay(Rect2(at, Vector2(long, 0.013) if luck % 2 == 0 else Vector2(0.013, long)), y + FLOOR + 0.004, luck % 2 == 0, Rect2(0.3, 0.3, 0.05, 0.01), Color(0.52 * pale, 0.40 * pale, 0.17 * pale, 19.5 / 64.0))
	return q.model()


static func _laid(mesh: String, cells: Dictionary, whose: Dictionary, corner: Vector2i, y: float) -> Dictionary:
	if mesh == "floor_earth":
		return _earth(cells, corner, y)
	return _boards(cells, whose, corner, y) if mesh == "floor_boards" else _slabs(cells, corner, y, mesh == "floor_flags")


static func _all_cells(parts: Array[Rect2i]) -> Array:
	return BuildingShape.cells(parts)


## What the rows "on_walls" and "over_counter" of kit.json hang up in this type of room: tools on the far walls, where no window, door or tall piece
## is in the way, and a lamp over the counter. None of it stands on the floor, so nobody walks into it.
static func _hang(out: Dictionary, m: Made, f: Dictionary, kinds: Dictionary, type: String, whose: Dictionary, doors: Array, corner: Vector2i, part: String, y: float, level: int) -> void:
	var on_walls: Dictionary = (kit().furniture.on_walls["in"] as Dictionary).merged(Furnish.walls(String(type)), true)
	var over: Dictionary = kit().furniture.over_counter["in"]
	var full := {}
	for p: Dictionary in f.get("furniture", []):
		if KitLight.TALL.has(p.tag):
			for x in p.size.x:
				for z in p.size.y:
					full[p.cell + Vector2i(x, z)] = true
		if p.tag == "counter" and over.has(kinds.get(p.get("room", -1), "")):
			var mid := Vector2(p.cell - corner) + Vector2(p.size) * 0.5
			_put(out, part, {"mesh": over[kinds[p.room]].mesh, "id": "over_counter", "at": Transform3D(Basis.IDENTITY, Vector3(mid.x, y, mid.y))})
	if BuildingShape.layout_version >= InteriorLayout.FURNISH_FROM and Furnish.on_sides(type).size() > 0:
		_hang_sides(out, m, kinds, whose, doors, full, corner, part, y, level, Furnish.on_sides(type, String(f.get("way", ""))))
		return
	var nth := {}
	for c: Vector2i in whose:
		var kind: String = kinds.get(whose[c], "")
		if not on_walls.has(kind) or full.has(c) or doors.has(c):
			continue
		for way: Vector2i in [Vector2i(0, -1), Vector2i(-1, 0)]:
			var along := Vector2i(way.y, way.x)  # (not beside a corner or a wall between two rooms)
			if whose.has(c + way) or whose.get(c + along, -1) != whose[c] or whose.get(c - along, -1) != whose[c]:
				continue
			var a := Vector2(c - corner) + Vector2(0.5, 0.5)
			var at := Vector3(a.x - way.x * BACK, y, a.y - way.y * BACK)
			var edge := a + Vector2(way) * 0.5
			if m.panes[level].any(func(t: Transform3D) -> bool: return Vector2(t.origin.x, t.origin.z).distance_to(edge) < 0.75):
				continue
			var choice: Array = on_walls[kind].mesh
			var n: int = nth.get(kind, 0)
			nth[kind] = n + 1
			if choice[n % choice.size()] == "":
				continue
			_put(out, part, {"mesh": choice[n % choice.size()], "id": "on_walls", "at": Transform3D(Basis(Vector3.UP, 0.0 if way.y != 0 else PI * 0.5), at)})


## The same for houses that say what hangs on which wall: {"house/living_room": {"N": [...], "W": [...], "W_end": [...]}}, in order from the back corner, "_end" from
## the other end. "model@1.2": so high; "": a bare place. What is wider than a cell needs its neighbours free too.
static func _hang_sides(out: Dictionary, m: Made, kinds: Dictionary, whose: Dictionary, doors: Array, full: Dictionary, corner: Vector2i, part: String, y: float, level: int, on: Dictionary) -> void:
	var rows := {}  # [kind, N or W] -> cells in order
	for c: Vector2i in whose:
		var kind: String = kinds.get(whose[c], "")
		if on.has(kind):
			for side: String in ["N", "W"]:
				if m.inner.has([level, c, side]) or not whose.has(c + (Vector2i(0, -1) if side == "N" else Vector2i(-1, 0))):
					(rows.get_or_add([kind, side], []) as Array).append(c)
	for key: Array in rows:
		var cells: Array = rows[key]
		cells.sort()
		var along := Vector2i(1, 0) if key[1] == "N" else Vector2i(0, 1)
		var way := Vector2(0, -1) if key[1] == "N" else Vector2(-1, 0)
		var taken := {}
		for list: String in [key[1], key[1] + "_end"]:
			var from := cells.duplicate()
			if list.ends_with("_end"):
				from.reverse()
			var at := 0
			for name_: String in on[key[0]].get(list, []):
				if name_ == "":
					at += 1
					continue
				var mesh := name_.get_slice("@", 0)
				var wide: float = _numbers[mesh].box.size.x
				var juts: float = maxf(0.0, _numbers[mesh].box.size.z - 0.10) * 0.8  # (a deep shelf hides the window behind it)
				var began := at
				var hung := false
				while at < from.size():
					var c: Vector2i = from[at]
					at += 1
					var a := Vector2(c - corner) + Vector2(0.5, 0.5)
					var need: Array[Vector2i] = [c]
					if wide > 1.05:
						need.append_array([c + along, c - along] as Array[Vector2i])
					if need.any(func(q: Vector2i) -> bool: return full.has(q) or taken.has(q) or doors.has(q) or whose.get(q, -1) != whose[c] or not q in cells) \
							or not whose.has(c + along) or not whose.has(c - along) \
							or m.panes[level].any(func(t: Transform3D) -> bool: return Vector2(t.origin.x, t.origin.z).distance_to(a + way * 0.5) < wide * 0.5 + 0.30 + juts):
						continue
					for q in need:
						taken[q] = true
					var off := 0.07 if m.inner.has([level, c, key[1]]) else BACK
					_put(out, part + ("_m" if mesh.ends_with("_m") else ""), {"mesh": mesh, "id": "on_walls", "at": Transform3D(Basis(Vector3.UP, 0.0 if key[1] == "N" else PI * 0.5),
						Vector3(a.x - way.x * off, y + float(name_.get_slice("@", 1) if name_.contains("@") else "0"), a.y - way.y * off))})
					hung = true
					break
				if not hung:  # (too wide for this wall: the next one may fit where this one did not)
					at = began


## Has this type of house (or this room of it) a model of its own for the piece? Else the row "_all" of kit.json, "new", says what it is.
static func k_is_new(type: String, tag: String) -> bool:
	return (kit().new as Dictionary).keys().any(func(one: String) -> bool: return type.begins_with(one) and (kit().new[one] as Dictionary).has(tag))


const FACES_US := ["target", "mirror", "own_mirror", "dress_form", "armour_stand", "armour_figure", "training_dummy", "suit_plate", "suit_steel", "suit_leather"]


## One piece of the layout: turned, against its wall or in the middle of its cells, a little smaller where it is too big for them.
## The counter's end: it runs on to the corner and turns there toward the wall behind it, made of the counter's own piece twice.
static func _turn_counter(out: Dictionary, f: Dictionary, corner: Vector2i, part: String, y: float, type: String) -> void:
	var k: Dictionary = kit().new._all.get("counter", kit().furniture.counter)
	var mesh: String = k.mesh[0] if k.mesh is Array else k.mesh
	var box: AABB = _numbers[mesh].box
	var way := Vector2(WAYS[f.facing])
	var on := Vector2(absf(way.y), absf(way.x)) * (-1.0 if f.get("flip", false) else 1.0)  # (toward the open end)
	var mid := Vector2(f.cell - corner) + Vector2(0.5, 0.5) - way * (0.5 - BACK - box.size.z * 0.5)
	var half := box.size.z * 0.5
	var own := part + ("_m" if mesh.ends_with("_m") else "")
	for side in 2:
		var look := way if side == 0 else on
		var long := 0.52 + half if side == 0 else 0.5 + (0.5 - BACK - box.size.z * 0.5) * -1.0 + half + 0.02
		var at := mid + on * (half - long * 0.5) if side == 0 else mid + way * (half - long * 0.5)
		var turn := deg_to_rad(TURN[f.facing]) if side == 0 else atan2(look.x, look.y)
		var basis_ := Basis(Vector3.UP, turn) * Basis.from_scale(Vector3(long / box.size.x, 1.0 + 0.004 * side, 1.0))
		_put(out, own, {"hue": k.get("hue", []), "mesh": mesh, "id": "counter", "at": Transform3D(basis_, Vector3(at.x, y, at.y) - basis_ * Vector3(box.get_center().x, 0.0, box.get_center().z))})


static func _furnish(out: Dictionary, m: Made, f: Dictionary, corner: Vector2i, part: String, y: float, tops: Dictionary, level: int, type: String) -> void:
	var tag := String(f.tag)
	if tag == "counter_turn":
		_turn_counter(out, f, corner, part, y, type)
		return
	var k: Dictionary = kit().furniture.get(tag, {})
	for one: String in k.get("in", {}):  # what stands there in this type of house, or in this room of it: "general_store/shop_floor"
		if type.begins_with(one):
			k = k["in"][one]
			break
	if BuildingShape.layout_version >= InteriorLayout.FURNISH_FROM:  # ("new": what furnished houses of new worlds have there instead)
		for one: String in kit().new:
			if type.begins_with(one) and (kit().new[one] as Dictionary).has(tag):
				k = kit().new[one][tag]
				break
		if not k_is_new(type, tag) and (kit().new._all as Dictionary).has(tag) and not InteriorLayout.furnish_plan(type.get_slice("/", 0)).is_empty():
			k = kit().new._all[tag]
	if k.is_empty() and BuildingShape.layout_version >= InteriorLayout.FURNISH_FROM:  # (a drawn plan puts things of one trade into the house of another)
		for one: String in kit().new:
			if (kit().new[one] as Dictionary).has(tag):
				k = kit().new[one][tag]
				break
	if k.is_empty():
		k = MORE.get(tag, {"mesh": "crate"})
		if tag != "bed":
			m.stand_ins[tag] = true
	var choice: Array = k.mesh if k.mesh is Array else [k.mesh]  # several: side by side they take turns
	var dice := 0 if k.get("run", false) else posmod(hash([f.cell - corner, tag]), choice.size())
	if choice[0] == "":
		return
	var way := Vector2(WAYS[f.facing])
	var big := Vector2(f.size)
	var wide := big.x if f.facing in ["S", "N"] else big.y
	var deep := big.y if f.facing in ["S", "N"] else big.x
	var mesh: String = choice[dice] if wide > 1.0 or not k.has("one") else k.one
	var whole := k.has("whole")  # (a counter: one piece for each length, never pieces side by side)
	if whole:
		mesh = String((k.whole as Dictionary).get(str(int(wide)), mesh))
	var box: AABB = _numbers[mesh].box
	var turn: float = float(k.get("turn_add", 0.0))
	var along := box.size.z if posmod(roundi(turn), 180) == 90 else box.size.x
	var across := box.size.x if posmod(roundi(turn), 180) == 90 else box.size.z
	if along > wide + 0.3 and across <= wide + 0.1 and along <= deep + 0.3 and not k.get("run", false) and not whole:  # (fits only turned a quarter: a table the other way round)
		turn += 90.0
		var t := along
		along = across
		across = t
	turn += TURN[f.facing] + (180.0 if f.get("flip", false) else 0.0)
	if tag in FACES_US and f.facing in ["N", "W"]:  # (its back has no picture worth seeing)
		turn += 180.0
	var rule: Dictionary = InteriorLayout.rules().get("pieces", {}).get(tag, {})
	if rule.is_empty():
		rule = InteriorLayout.furnish_plan(type.get_slice("/", 0)).get("pieces", {}).get(tag, {})
	var place: String = "centre" if f.get("loose", false) else rule.get("place", "wall")
	var many := 1
	var s := Vector2.ONE  # along, across
	if whole:
		many = maxi(1, roundi(wide / along))
	elif k.get("run", false):
		many = int(wide)
	elif not AS_IT_IS.has(tag):
		many = maxi(1, int((wide + 0.35) / maxf(along, 0.6))) if place == "wall" else 1
		s = Vector2(clampf(wide / many * 1.04 / along, 0.45, 1.0), clampf(deep * 1.08 / across, 0.6, 1.0))
		if tag in ["bed", "bunk", "straw_bed", "sickbed", "row_bunk", "ward_bed", "mid_bunk"]:
			s = Vector2(minf(1.05 / along, 1.0) * wide, clampf(deep * 0.98 / across, 0.75, 1.45))
	if k.has("scale"):
		s = Vector2.ONE * float((k.scale as Dictionary).get(str(int(wide)), 1.0) if k.scale is Dictionary else k.scale)  # (by its length in cells, or always the same)
		many = 1
	s.y *= float(k.get("deep", 1.0))  # (a cabinet slimmer than its model)
	var tall := clampf((s.x + s.y) * 0.5, 0.82, 1.18 if String(rule.get("role", "")) == "bed" else 1.0) if not k.has("scale") else s.x
	var start := Vector2(f.cell - corner)
	var mid := start + big * 0.5
	var side := Vector2(absf(way.y), absf(way.x))
	if place == "wall" or place == "set":  # its back on the wall behind it
		var back := 0.07 if m.inner.has([level, f.cell, "N" if f.facing == "S" else "W"]) and f.facing in ["S", "E"] else BACK  # (a wall between two rooms is thin, and lies on the edge of the cell)
		mid = start + big * 0.5 - way * (deep * 0.5 - back - across * s.y * 0.5)
	if f.get("on_front", false):
		mid -= way * 0.3
	mid += way * float(PULL.get(tag, 0.0)) + (f.get("shift", Vector2.ZERO) as Vector2)
	var jitter := 0.0
	if tag == "stool" or tag == "round_table":
		jitter = float(posmod(hash([f.cell - corner]), 360))
	elif tag.ends_with("chair") or tag in ["barrel", "crate", "sack"]:
		jitter = float(posmod(hash([f.cell - corner]), 17)) - 8.0
	var turned := posmod(roundi(turn - TURN[f.facing]), 180) == 90
	var scale_ := Vector3(s.y if turned else s.x, tall, s.x if turned else s.y)
	var basis_ := Basis(Vector3.UP, deg_to_rad(turn + jitter)) * Basis.from_scale(scale_)
	var middle := basis_ * Vector3(box.get_center().x, 0.0, box.get_center().z)
	if AS_IT_IS.has(tag):
		middle = Vector3.ZERO
	var own := part + ("_m" if mesh.ends_with("_m") else "")
	for i in many:
		var p := mid + side * ((i + 0.5) * wide / many - wide * 0.5)
		_put(out, own, {"hue": k.get("hue", []), "mesh": mesh if i == 0 or whole else String(choice[(dice + i) % choice.size()]), "id": tag, "at": Transform3D(basis_, Vector3(p.x, y, p.y) - middle)})
	var here: Transform3D = out[own][-1].at
	for on: Vector2i in f.get("to_wall", []):
		var p := mid + Vector2(on) * (wide * 0.5 + 0.44)
		_put(out, own, {"hue": k.get("hue", []), "mesh": choice[0], "id": tag, "at": Transform3D(basis_ * Basis.from_scale(Vector3(0.88, 1.0, 1.0)), Vector3(p.x, y, p.y) - middle)})
	if k.has("fire"):  # [out from its middle, height, size]
		m.fires[[level, f.id]] = [here * Vector3(0.0, k.fire[1], k.fire[0]), k.fire[2]]
	if k.has("steam"):
		m.steam.append([here * Vector3(k.steam[0], k.steam[1], k.steam[2]), k.steam[3], level])
	var climb: Dictionary = kit().furniture.on_shelves["in"].get(type, {}) if tag == "shelf" and many > 1 else {}
	if not climb.is_empty():  # a rail along a long shelf, and in each room one ladder on it: it leans inside the shelf's own cells
		var with_it := -1 if m.laddered.has(f.room) else posmod(hash([f.cell - corner, "ladder"]), many)
		m.laddered[f.room] = true
		for i in many:
			var unit: Transform3D = out[own][out[own].size() - many + i].at
			_put(out, part, {"mesh": climb.mesh if i == with_it else climb.rail, "id": "on_shelves", "at": Transform3D(Basis(Vector3.UP, deg_to_rad(turn)), unit.origin + Vector3(way.x, 0.0, way.y) * 0.05)})
	if tag in FLAT:
		return
	var top: float = float(k.top) * tall if k.has("top") else HANDY.get(tag, box.end.y * tall)
	tops[f.id] = top
	if tag == "long_board":  # (a feast: a roast or a bowl in the middle, plates and cups to its ends)
		var run := Vector2(1, 0) if big.x > big.y else Vector2(0, 1)
		for on: float in [-1.0, 0.0, 1.0]:
			m.tops[level].append({"at": Vector3(mid.x + run.x * on, y + top, mid.y + run.y * on), "slot": "feast" if on == 0.0 else "table_top", "room": 0.3, "turn": run.y > 0.0, "id": f.id, "tag": tag})
	if KitLight.rank(tag) >= 0 and tag != "barrel" and top > 0.0 and not k.get("bare", false):
		var counter: bool = tag.ends_with("counter")
		m.tops[level].append({"at": Vector3(mid.x, y + top, mid.y), "slot": "bar_top" if tag == "bar_counter" else ("shelf" if counter or tag in ["chest", "strongbox"] else "table_top"),
			"room": 0.34 if counter else (0.24 if wide * deep < 2.0 else 0.4), "turn": f.facing in ["E", "W"] and counter, "id": f.id, "tag": tag})


# --- melting -----------------------------------------------------------------------------------------------------------------------

## What the roof of one building does to a point of it: the ridge hangs in the middle, the slopes are uneven. All pieces ask the same
## function, so they still meet.
class Lie:
	var low := 1000.0  # height of the eave line
	var high := 1001.0  # height of the ridge
	var from := 0.0  # the main ridge runs from ... to ..., along x or z
	var to := 1.0
	var along_x := true
	var dice := 0.0
	var soft := 1.0  # a log house has settled more than others
	var much := 0.05  # how far the tints drift

	func dip(p: Vector3) -> float:
		var up := clampf((p.y - low) / maxf(high - low, 0.5), 0.0, 1.0)
		var a := clampf(((p.x if along_x else p.z) - from) / maxf(to - from, 1.0), 0.0, 1.0)
		var wave := sin(p.x * 1.9 + dice) * sin(p.z * 2.3 + dice * 1.7) + 0.6 * sin((p.x + p.z) * 0.8 + dice * 0.6)
		return up * soft * (minf(SAG * (to - from), 0.16) * 4.0 * a * (1.0 - a) + WAVE * wave)

	## Light and dark that drift over the house; under the eaves and at the foot of a wall it is darker.
	func shade(p: Vector3, roof: bool) -> float:
		var n := sin(p.x * 0.83 + p.y * 0.31 + dice) * sin(p.z * 0.71 - p.y * 0.47 + dice * 2.1) + 0.5 * sin(p.x * 1.7 - p.z * 1.3 + dice * 0.7)
		if roof or p.y > low:
			return 1.0 + (much * 1.5 if roof else much) * n
		return (1.0 + much * n) * lerpf(0.62, 1.0, clampf((low - p.y) / 0.75, 0.0, 1.0)) * (1.0 if low > 99.0 else lerpf(0.70, 1.0, smoothstep(0.0, 1.0, p.y)))


static func lie(view: Array, corner: Vector2, dice: int) -> Lie:
	var out := Lie.new()
	out.dice = float(posmod(dice, 1000)) * 0.37
	var x := Vector3(INF, -INF, 0)
	var z := Vector3(INF, -INF, 0)
	var foot := INF
	var top := -INF
	for p: Dictionary in view:
		var id_ := String(p.id)
		if String(p.sheet).ends_with("walls4_log"):
			out.soft = 2.2
		if p.role == "roof":
			foot = minf(foot, p.z)
			top = maxf(top, p.z)
		if id_.begins_with("rx_cap"):
			x = Vector3(minf(x.x, p.u), maxf(x.y, p.u), x.z + 1)
		elif id_.begins_with("ry_cap"):
			z = Vector3(minf(z.x, p.v), maxf(z.y, p.v), z.z + 1)
	out.along_x = x.z >= z.z
	var r := x if out.along_x else z
	if r.z > 0.0:
		out.from = r.x - (corner.x if out.along_x else corner.y)
		out.to = r.y - (corner.x if out.along_x else corner.y) + 1.0
	if foot < INF:
		out.low = foot / Iso3D.PX_UP + EAVES
		out.high = top / Iso3D.PX_UP + EAVES
	return out


## The pieces of a closed house, by the block they stand in: [["whole", pieces], ["whole_1", pieces]...].
static func _blocks(list: Array, b_: Dictionary, long: float) -> Array:
	var size_ := Vector2((b_.rect as Rect2i).size)
	var many := Vector2i(maxi(1, roundi(size_.x / long)), maxi(1, roundi(size_.y / long)))
	var by := {}
	for s: Dictionary in list:
		var at: Vector3 = s.at.origin
		var k := clampi(int(at.x / size_.x * many.x), 0, many.x - 1) + many.x * clampi(int(at.z / size_.y * many.y), 0, many.y - 1)
		if not by.has(k):
			by[k] = []
		by[k].append(s)
	var out: Array = []
	for k: int in by:
		out.append(["whole" if out.is_empty() else "whole_%d" % out.size(), by[k]])
	return out


## The closed house as the sun needs it: each wall one flat piece at its back, each piece of a roof nine points of its slope (six where it runs straight), a little under
## what is seen, or it would lie in its own shadow. Chimneys, posts and jetties are boxes; signs, lanterns and floors throw none;
## what stands on a roof to live on is drawn roughly (_flat_rough); everything else as it is.
static func _shade(list: Array, how: Lie, m: Made) -> ArrayMesh:
	var rest: Array = []
	var v := PackedVector3Array()
	for s: Dictionary in list:
		var id_ := String(s.id)
		if id_ == "floor" or id_.begins_with("lantern") or id_.begins_with("sign") or apart(s) == "leaf":
			continue
		var name_ := String(s.mesh).trim_suffix(" wall")  # (a wall whose door swings is a model of its own)
		var rough := false
		if name_.begins_with("shape_") and not id_.begins_with("wall_"):
			v.append_array(s.at * HouseShapes.sun(name_))
			continue
		var walls := id_.begins_with("wall_") or id_.begins_with("upper_") or id_.begins_with("plinth_")
		var stack := id_.begins_with("chimney") or id_.begins_with("jetty") or id_.begins_with("post_outer")
		if not walls and not stack and not id_.left(3) in ["rx_", "ry_", "hip"] and not id_.begins_with("dormer") and not id_.contains("_rim") or s.get("cut", INF) < INF or not _numbers.has(name_):
			var edge := id_.begins_with("parapet") or id_.begins_with("pier")
			if s.get("cut", INF) < INF or not s.has("model") and not _numbers.has(name_):
				rest.append(s)
			elif not s.has("model") and (s.get("life", false) or edge and RoofLife.book().has(name_.get_slice("_", 0))):
				rough = true  # a battlement or a thing on a roof
			else:
				var few: PackedVector3Array = s.at * _coarse(String(s.mesh), s.model if s.has("model") else _numbers[name_])
				var none := PackedColorArray()
				none.resize(few.size())
				_weather(few, none, how, s)
				v.append_array(few)
			if not rough:
				continue
		_lock.lock()
		if not _flat.has(name_):
			var model: Dictionary = _numbers[name_]
			_flat[name_] = _flat_rough(model, not s.get("life", false)) if rough else _flat_wall(model.box) if walls else (_flat_stack(model.box) if stack else (_flat_edge(name_, model) if id_.contains("_rim") else _flat_slope(model)))
		var flat: PackedVector3Array = _flat[name_]
		_lock.unlock()
		var p: PackedVector3Array = s.at * flat
		var c := PackedColorArray()
		c.resize(p.size())
		_weather(p, c, how, s)
		v.append_array(p)
	var a := melt(rest, how)
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var at: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	for i in v.size():
		idx.append(at.size() + i)
	at.append_array(v)
	if at.is_empty():
		return null
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = at
	out[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, out)
	m.shade_corners[mesh] = ShadowKeeper.outermost(at)  # (never asked of the mesh: a thread would wait for the graphics chip)
	return mesh


const SHADE_OFF := 0.06  # units that a corner of the stand-in for a barrel or a gable may lie beside the real one


## A model with as few triangles as its shadow needs, their corners one after the other.
static func _coarse(name_: String, model: Dictionary) -> PackedVector3Array:
	_lock.lock()
	var kept: Variant = _flat.get(name_ + " coarse")
	_lock.unlock()
	if kept != null:
		return kept
	var from: Array = model.arrays
	var numbers := {}  # corner -> its number: a hard edge has it twice, and there the model would come apart
	var at := PackedVector3Array()
	var idx := PackedInt32Array()
	for i in from[Mesh.ARRAY_INDEX]:
		var p: Vector3 = (from[Mesh.ARRAY_VERTEX][i] as Vector3).snappedf(0.001)
		if not numbers.has(p):
			numbers[p] = at.size()
			at.append(p)
		idx.append(numbers[p])
	var up := PackedVector3Array()
	up.resize(at.size())
	up.fill(Vector3.UP)
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = at
	a[Mesh.ARRAY_NORMAL] = up
	a[Mesh.ARRAY_INDEX] = idx
	var im := ImporterMesh.new()
	im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a)
	im.generate_lods(60.0, 60.0, [])
	for i in im.get_surface_lod_count(0):
		if im.get_surface_lod_size(0, i) <= SHADE_OFF:
			idx = im.get_surface_lod_indices(0, i)
	var out := PackedVector3Array()
	out.resize(idx.size())
	for i in idx.size():
		out[i] = at[idx[i]]
	_lock.lock()
	_flat[name_ + " coarse"] = out
	_lock.unlock()
	return out


static func _flat_wall(box: AABB) -> PackedVector3Array:
	var a := box.position
	var b := box.position + Vector3(box.size.x, 0.0, 0.0)
	var up := Vector3(0.0, box.size.y, 0.0)
	return PackedVector3Array([a, b, b + up, a, b + up, a + up])


## A thing on a roof, or a battlement: its corners drawn together, a foot apart. What lies flat throws the shadow of a lid, small flat things none.
## edge: a battlement, whose corbels and ledge lie in the shadow of its wall anyway.
static func _flat_rough(model: Dictionary, edge: bool) -> PackedVector3Array:
	const STEP := 0.22
	var box: AABB = model.box
	var out := PackedVector3Array()
	if box.size.y < 0.2 or box.size.y < 0.36 and minf(box.size.x, box.size.z) > 0.9:
		if minf(box.size.x, box.size.z) < 0.9:
			return out
		var a := box.position
		var x := Vector3(box.size.x, 0.0, 0.0)
		var z := Vector3(0.0, 0.0, box.size.z)
		return PackedVector3Array([a, a + x, a + x + z, a, a + x + z, a + z])
	var v: PackedVector3Array = model.arrays[Mesh.ARRAY_VERTEX]
	var sum := {}  # place -> [the sum of its corners, how many]
	var where: Array[Vector3i] = []
	for p in v:
		var c := Vector3i(((p - box.position) / STEP).round())
		where.append(c)
		var q: Array = sum.get_or_add(c, [Vector3.ZERO, 0])
		q[0] += p
		q[1] += 1
	var n: PackedInt32Array = model.arrays[Mesh.ARRAY_INDEX]
	var there := {}
	for i in range(0, n.size(), 3):
		var t := [where[n[i]], where[n[i + 1]], where[n[i + 2]]]
		if t[0] == t[1] or t[1] == t[2] or t[0] == t[2] or edge and maxf(v[n[i]].y, maxf(v[n[i + 1]].y, v[n[i + 2]].y)) < 0.02:
			continue
		t.sort()
		if there.has(t):
			continue
		there[t] = true
		for c: Vector3i in t:
			out.append(sum[c][0] / float(sum[c][1]))
	return out


static func _flat_stack(box: AABB) -> PackedVector3Array:
	var a := box.position + Vector3(0.04, 0.0, 0.04)
	var x := Vector3(box.size.x - 0.08, 0.0, 0.0)
	var z := Vector3(0.0, 0.0, box.size.z - 0.08)
	var up := Vector3(0.0, box.size.y - 0.04, 0.0)
	var out := PackedVector3Array()
	for face: Array in [[a, x, up], [a + z, x, up], [a, z, up], [a + x, z, up], [a + up, x, z]]:
		out.append_array([face[0], face[0] + face[1], face[0] + face[1] + face[2], face[0], face[0] + face[1] + face[2], face[0] + face[2]])
	return out


## The edge of a slope that is never seen (a model "..._rim_..._l", which rises to its right, or "_r"): one band from the wall under the roof to the lower
## edge of the board, straight on from cell to cell. The board ends over the corner of the house, but the roof that is meant goes on to its eave there,
## and so does the shadow on the gable.
static func _flat_edge(name_: String, model: Dictionary) -> PackedVector3Array:
	var box: AABB = model.box
	var rise := (1.0 if name_.ends_with("_l") else -1.0) * (0.92 if name_.contains("_shallow_") else 1.0)
	var line := Vector2(INF, -INF)  # how high over a slope through the middle its front lies, the lower and the upper edge
	for p: Vector3 in model.arrays[Mesh.ARRAY_VERTEX]:
		if p.z > box.end.z * 0.5:
			line = Vector2(minf(line.x, p.y - rise * p.x), maxf(line.y, p.y - rise * p.x))
	var from := box.position.x if rise < 0.0 or not name_.contains("_foot_") else -EAVE_OUT
	var to := box.end.x if rise > 0.0 or not name_.contains("_foot_") else EAVE_OUT
	var front := box.end.z - 0.05
	var up := line.y - 0.08
	var low := maxf(line.x + 0.03, up - 0.3)
	return PackedVector3Array([Vector3(from, up + rise * from, 0.0), Vector3(to, up + rise * to, 0.0), Vector3(to, low + rise * to, front),
			Vector3(from, up + rise * from, 0.0), Vector3(to, low + rise * to, front), Vector3(from, low + rise * from, front)])


static func _flat_slope(model: Dictionary) -> PackedVector3Array:
	const N := 3
	var box: AABB = model.box
	var top := PackedFloat32Array()
	var near := PackedFloat32Array()
	top.resize(N * N)
	near.resize(N * N)
	near.fill(INF)
	for p: Vector3 in model.arrays[Mesh.ARRAY_VERTEX]:  # (the height of the corner that lies nearest to each point)
		var u := (p.x - box.position.x) / box.size.x * (N - 1)
		var w := (p.z - box.position.z) / box.size.z * (N - 1)
		var i := roundi(u) + N * roundi(w)
		var far := Vector2(u - roundf(u), w - roundf(w)).length() - (p.y - box.position.y) * 0.02
		if far < near[i]:
			near[i] = far
			top[i] = p.y
	var at := func(x: int, z: int) -> Vector3:
		return Vector3(box.position.x + box.size.x * x / (N - 1), top[x + N * z] - 0.12, box.position.z + box.size.z * z / (N - 1))
	var out := PackedVector3Array()
	var bent := 0.0  # how far its middle lies off the straight line from side to side
	for z in N:
		bent = maxf(bent, absf(top[1 + N * z] - (top[N * z] + top[2 + N * z]) * 0.5))
	if bent < 0.06:
		for z in N - 1:
			out.append_array([at.call(0, z), at.call(2, z), at.call(2, z + 1), at.call(0, z), at.call(2, z + 1), at.call(0, z + 1)])
		return out
	for z in N - 1:
		for x in N - 1:
			out.append_array([at.call(x, z), at.call(x + 1, z), at.call(x + 1, z + 1), at.call(x, z), at.call(x + 1, z + 1), at.call(x, z + 1)])
	return out


static func _add(m: Made, part: String, list: Array, how: Lie, front := false) -> void:
	var own_ := ""
	var hung := {}  # picture array -> what is painted in it: shop signs, the things on a roof
	var plain: Array = []
	var signs: Array = []
	for s: Dictionary in list:
		if String(s.id).begins_with("sign") and not m.inside:
			signs.append(s)
			continue
		var from := apart(s)
		if from == "":
			own_ = String((s.model if s.has("model") else _numbers[s.mesh]).get("own", own_))
			plain.append(s)
		else:
			hung.get_or_add(from, []).append(s)
	if not signs.is_empty():
		_hang_signs(m, part, signs, how, front)
	if hung.has("leaf"):
		_grow(m, part, hung.leaf, front)
		hung.erase("leaf")
	var a := melt(plain, how, front, m.inside)
	var seen: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	if not seen.is_empty():
		m.parts[part] = dressed(a, own_, "models_in" if part.ends_with("_m") else "library")
		m.triangles[part] = (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	for from: String in hung:
		var b := melt(hung[from], how, front, m.inside)
		if not m.parts.has(part):
			m.parts[part] = [ArrayMesh.new(), []]
		(m.parts[part][0] as ArrayMesh).add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b)
		m.parts[part][1].append(from)
		m.triangles["%s %s" % [part, from]] = (b[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		seen.append_array(b[Mesh.ARRAY_VERTEX])
	if front and not seen.is_empty():
		m.frames[part] = _frame(seen)
	if front and m.inside and casts_by_itself(part):
		m.solids[part] = _solid(list)


## The picture array of its own that a piece is drawn from beside the house's, "" for the house's.
static func apart(s: Dictionary) -> String:
	var own_ := "" if s.has("model") else String(_numbers[s.mesh].get("own", ""))
	return own_ if own_ == "leaf" or own_.begins_with("models_") else ""


static func _frame(all: PackedVector3Array) -> Rect2:
	var low := Vector2.INF
	var high := -Vector2.INF
	for p in all:
		var s := ScreenSieve.on_screen(p)
		low = low.min(s)
		high = high.max(s)
	return Rect2(low, high - low)


## Hanging shop signs are separated into their own lifted part so set_lit.gdshader swings them rigidly on their top iron bar in w3_wind.
static func _hang_signs(m: Made, part: String, list: Array, how: Lie, front: bool) -> void:
	var groups := {}
	for s: Dictionary in list:
		var from := apart(s)
		if from == "":
			from = "library"
		groups.get_or_add(from, []).append(s)
	var mesh := ArrayMesh.new()
	var mats: Array = []
	var seen := PackedVector3Array()
	var top_y := -INF
	var built: Array = []
	for from: String in groups:
		var a := melt(groups[from], how, front, m.inside)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		for p in v:
			top_y = maxf(top_y, p.y)
		built.append([from, a])
	if top_y == -INF:
		return
	var tris := 0
	for pair: Array in built:
		var from: String = pair[0]
		var a: Array = pair[1]
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		for i in v.size():
			v[i].y -= top_y
		a[Mesh.ARRAY_VERTEX] = v
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		mats.append(from + "_sign")
		tris += (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		seen.append_array(v)
	var sp := part + "_sign"
	m.parts[sp] = [mesh, mats]
	m.lifted[sp] = top_y
	m.triangles[sp] = tris
	if front and not seen.is_empty():
		m.frames[sp] = _frame(Transform3D(Basis.IDENTITY, Vector3(0.0, top_y, 0.0)) * seen)


## The plants of a roof are a part of their own: another shader, which bends them by their height over the part's own ground.
static func _grow(m: Made, part: String, list: Array, front: bool) -> void:
	var up := INF
	for s: Dictionary in list:
		up = minf(up, (s.at as Transform3D).origin.y)
	var lower: Array = []
	for s: Dictionary in list:
		lower.append(s.merged({"at": (s.at as Transform3D).translated(Vector3(0.0, -up, 0.0))}, true))
	var a := melt(lower, null)
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	part += "_green"
	m.parts[part] = [mesh, ["leaf"]]
	m.lifted[part] = up
	m.triangles[part] = (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	if front:
		m.frames[part] = _frame(Transform3D(Basis.IDENTITY, Vector3(0.0, up, 0.0)) * (a[Mesh.ARRAY_VERTEX] as PackedVector3Array))


## Parts of the opened house that are drawn without their backs, while a plain copy with them throws the shadow. The roof and the near walls do
## without: they are gone when it stands open.
static func casts_by_itself(part: String) -> bool:
	return not part.ends_with("floor") and (part == "base" or part == "stub" or part.contains("in_"))


## The whole shapes of `list` and nothing else.
static func _solid(list: Array) -> ArrayMesh:
	var pos := PackedVector3Array()
	var idx := PackedInt32Array()
	for s: Dictionary in list:
		var a: Array = (s.model if s.has("model") else _numbers[s.mesh]).arrays
		var first := pos.size()
		var v: PackedVector3Array = (s.at as Transform3D) * (a[Mesh.ARRAY_VERTEX] as PackedVector3Array)
		var cut: float = s.get("cut", INF)
		var n: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		for i in range(0, n.size(), 3):
			if cut == INF or minf(v[n[i]].y, minf(v[n[i + 1]].y, v[n[i + 2]].y)) < cut:
				idx.append(first + n[i])
				idx.append(first + n[i + 1])
				idx.append(first + n[i + 2])
		if cut < INF:
			for i in v.size():
				v[i].y = minf(v[i].y, cut)
		pos.append_array(v)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = pos
	arrays[Mesh.ARRAY_INDEX] = idx
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return out


## All of `list` in one set of surface arrays. `how`: the sagging roof and the drifting tints of the outside, null for rooms.
## `front`: without what faces away from the camera; `how_open`: and without what each model hides of itself (in an opened house: a closed one
## opens round the hero behind it, and there one looks into its walls).
static func melt(list: Array, how: Lie, front := false, how_open := false) -> Array:
	var pos := PackedVector3Array()
	var nor := PackedVector3Array()
	var tan_ := PackedFloat32Array()
	var col := PackedColorArray()
	var uvs := PackedVector2Array()
	var uv2 := PackedVector2Array()  # (leaves alone)
	var idx := PackedInt32Array()
	for s: Dictionary in list:
		var model: Dictionary = s.model if s.has("model") else _numbers[s.mesh]
		var t: Transform3D = s.at
		var turn := t.basis.orthonormalized()
		var name_ := String(s.mesh)
		if front and (not s.has("model") or name_.ends_with(" wall")):
			var way := _quarter(turn)
			if way >= 0:
				var bare := how_open and _bends_little(t.basis) and not s.has("model")
				var id_ := name_
				name_ += (" bare%d" if bare else " front%d") % way
				model = _front(name_, _without(id_, model, way) if bare else model, turn)
		var a: Array = model.arrays
		var first := pos.size()
		var v: PackedVector3Array = t * (a[Mesh.ARRAY_VERTEX] as PackedVector3Array)
		var c: PackedColorArray = a[Mesh.ARRAY_COLOR]
		var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
		var n: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		if s.get("pane", false):  # seen from inside: the sky behind the glass (fire C of the walls of a room, see step)
			c = c.duplicate()
			for i in c.size():
				if int(c[i].a * 64.0) == DARK_PANE:
					c[i] = Color(0.12, 0.12, 0.12, (GLOW_C + 0.5) / 64.0)
		var slide: Vector2 = s.get("slide", Vector2.ZERO)
		if slide != Vector2.ZERO:
			uv = Transform2D(0.0, slide) * uv
		var cut: float = s.get("cut", INF)
		if cut < INF:
			var left := PackedInt32Array()
			for i in range(0, n.size(), 3):
				if minf(v[n[i]].y, minf(v[n[i + 1]].y, v[n[i + 2]].y)) < cut:
					left.append_array([n[i], n[i + 1], n[i + 2]])
			n = left
			for i in v.size():
				v[i].y = minf(v[i].y, cut)
		var run: PackedFloat32Array = model.run
		if not run.is_empty():
			var along := t.basis.x.dot(t.origin)
			if model.has("own"):  # (each wall and each row of a roof starts elsewhere in its picture)
				along += floorf(t.basis.z.dot(t.origin) + 0.1) * HOP
			uv = uv.duplicate()  # (packed arrays are shared: never write into the model's own)
			for i in run.size():
				uv[i].x += run[i] * along
		if how != null:
			c = c.duplicate()
			_weather(v, c, how, s)
		pos.append_array(v)
		nor.append_array(Transform3D(turn, Vector3.ZERO) * (a[Mesh.ARRAY_NORMAL] as PackedVector3Array))
		tan_.append_array(_turned_tangents(name_, a, turn))
		col.append_array(c)
		uvs.append_array(uv)
		if a[Mesh.ARRAY_TEX_UV2] != null:
			uv2.append_array(a[Mesh.ARRAY_TEX_UV2])
		var at := idx.size()
		idx.append_array(n)
		for i in range(at, idx.size()):
			idx[i] += first
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = pos
	out[Mesh.ARRAY_NORMAL] = nor
	out[Mesh.ARRAY_TANGENT] = tan_
	out[Mesh.ARRAY_COLOR] = col
	out[Mesh.ARRAY_TEX_UV] = uvs
	if uv2.size() == uvs.size():
		out[Mesh.ARRAY_TEX_UV2] = uv2
	out[Mesh.ARRAY_INDEX] = idx
	return out


## Which quarter turn this is, -1: none.
static func _quarter(turn: Basis) -> int:
	if absf(absf(turn.x.x) + absf(turn.x.z) - 1.0) > 0.001 or turn.y.y < 0.999:
		return -1
	return 0 if turn.x.x > 0.5 else (2 if turn.x.x < -0.5 else (1 if turn.x.z < 0.0 else 3))


## Hardly squeezed one way more than another, so that it hides the same of itself as the model as it was made.
static func _bends_little(b_: Basis) -> bool:
	var s := b_.get_scale()
	return maxf(s.x, maxf(s.y, s.z)) < 1.12 * minf(s.x, minf(s.y, s.z))


static var _unseen := {}  # model -> {md5, way: numbers of its triangles that nobody sees}


## `model` without the triangles that other parts of it hide; as it is when it has changed since they were looked for.
static func _without(mesh: String, model: Dictionary, way: int) -> Dictionary:
	_lock.lock()
	if _unseen.is_empty():
		_unseen = GameData.load_json(UNSEEN) if FileAccess.file_exists(UNSEEN) else {}
		_unseen[""] = {}
	var one: Dictionary = _unseen.get(mesh, {})
	_lock.unlock()
	if one.is_empty() or one.md5 != model.md5 or _fronts.has(mesh + " bare%d" % way):
		return model
	var all: PackedInt32Array = model.arrays[Mesh.ARRAY_INDEX]
	var hidden: Array = one[str(way)]
	var left := PackedInt32Array()
	var from := 0
	for t: float in hidden:
		left.append_array(all.slice(from, int(t) * 3))
		from = int(t) * 3 + 3
	left.append_array(all.slice(from))
	var out := model.duplicate()
	out.arrays = (model.arrays as Array).duplicate()
	out.arrays[Mesh.ARRAY_INDEX] = left
	return out


## A model that stands one of the four ways, without what faces away from the camera. Kept: a town has the same few pieces everywhere.
static func _front(key: String, model: Dictionary, turn: Basis) -> Dictionary:
	_lock.lock()
	var kept: Variant = _fronts.get(key)
	_lock.unlock()
	if kept != null:
		return kept
	var arrays: Array = model.arrays.duplicate()
	var run: PackedFloat32Array = model.run
	if not run.is_empty():  # (goes with the corners through FrontOnly)
		arrays[Mesh.ARRAY_CUSTOM0] = run
	var out := model.duplicate()
	out.arrays = FrontOnly.keep(arrays, turn)
	if not run.is_empty():
		out.run = out.arrays[Mesh.ARRAY_CUSTOM0]
		out.arrays[Mesh.ARRAY_CUSTOM0] = null
	_lock.lock()
	_fronts[key] = out
	_lock.unlock()
	return out


## Bends and tints the corners of one piece (Lie), in place.
static func _weather(v: PackedVector3Array, c: PackedColorArray, how: Lie, s: Dictionary) -> void:
	var roof: bool = s.roof
	var stack := String(s.id).begins_with("chimney")
	var sink := how.dip(s.at.origin) if stack else 0.0
	var low := how.low - 0.02
	var tone: float = s.get("tone", 1.0)
	var hue: Array = s.get("hue", [])  # (a thing painted anew)
	for i in v.size():
		var p := v[i]
		if p.y > low:
			p.y -= sink if stack else how.dip(p)
			v[i] = p
		var k := c[i]
		var q := how.shade(p, roof) * tone
		c[i] = Color(k.r * q, k.g * q, k.b * q, k.a) if hue.is_empty() else Color(k.r * q * hue[0], k.g * q * hue[1], k.b * q * hue[2], k.a)


## Quarter turns are kept: nearly every piece stands in one of four ways.
static func _turned_tangents(mesh: String, a: Array, turn: Basis) -> PackedFloat32Array:
	var g: PackedFloat32Array = a[Mesh.ARRAY_TANGENT]
	var quarter := turn.x.x * 2.0 + turn.x.z
	var plain := absf(absf(turn.x.x) + absf(turn.x.z) - 1.0) < 0.001
	if plain and turn.x.x > 0.99:
		return g
	var key := "%s %d" % [mesh, roundi(quarter)]
	_lock.lock()
	var kept: PackedFloat32Array = _tangents.get(key, PackedFloat32Array())
	_lock.unlock()
	if plain and not kept.is_empty():
		return kept
	g = g.duplicate()
	for i in range(0, g.size(), 4):
		var w := turn * Vector3(g[i], g[i + 1], g[i + 2])
		g[i] = w.x
		g[i + 1] = w.y
		g[i + 2] = w.z
	if plain:
		_lock.lock()
		_tangents[key] = g
		_lock.unlock()
	return g


# --- the node ----------------------------------------------------------------------------------------------------------------------

## Puts the house of `building` (a settlement building's dictionary) up, closed. False: the kit cannot build it, see `problem`.
func setup(building: Dictionary) -> bool:
	b = building
	var rect: Rect2i = b.rect
	cell = rect.position
	size = rect.size
	_seed = int(b.get("sid", 7))
	place()
	var j := _take(b, false)
	var t0 := Time.get_ticks_usec()
	id = "%s %s" % [j.style, b.get("type", "")]
	_storey = j.up
	_storeys = j.storeys
	problem = j.problem
	if problem != "":
		push_error("KitHouse: %s cannot stand: %s" % [id, problem])
		return false
	_skin = j.made
	HouseShapes.stand(b)
	_use(_skin, 1)
	_show(_skin)
	if _skin.smoke != Vector3.INF and posmod(_seed, 3) > 0:
		_effect("chimney_smoke", _skin.smoke, _skin.pots, "", "closed")
	for at in _skin.torches:
		_effect("flame", at, float(RoofLife.book().castlestone.door_torch.size), "B", "closed")
	make_ms = _skin.ms
	main_ms = j.main_ms + (Time.get_ticks_usec() - t0) / 1000.0
	if open_air(b):  # (always open: there is nothing to look behind)
		open("in")
		for n: String in _parts:
			_gone[n] = goal(n, state)
	step(0.0)
	return true


func place() -> void:
	position = Iso3D.at(cell, Iso3D.up_of_px(int(b.get("level", 0)) * Heights.level_px())) - Vector3(0.5, 0.0, 0.5)


## Makes the rooms ready on another thread; open() waits only if they are not.
func prepare() -> void:
	if problem == "" and _rooms == null and not shell:
		request(b, true)


## Can it open at once?
func prepared() -> bool:
	return _rooms != null or problem != "" or ready(b, true)


static func _material(array: String, room: bool, desert := false) -> ShaderMaterial:
	if array == "leaf":
		return Pieces3D.still_material()
	var is_sign := array.ends_with("_sign")
	var base_arr := array.trim_suffix("_sign") if is_sign else array
	var key := array + (" room" if room else "") + (" desert" if desert else "")
	if not _mats.has(key):
		var m := SetLibrary.set_material(base_arr)
		if base_arr == "library":
			SetLibrary.outside(m)
		elif base_arr.begins_with("kit_"):
			var skin := PackedInt32Array(range(64))
			for i in 8:
				skin[OWN + i] = i
			skin[OWN + 5] = 2  # (the roof once more, for a roof whose picture does not run on)
			m.set_shader_parameter("use_skin", true)
			m.set_shader_parameter("skin", skin)
		elif base_arr.begins_with("models_") and (base_arr != "models_in" or not room):
			SetLibrary.painted(m)
		m.set_shader_parameter("stored", false)
		if is_sign:
			m.set_shader_parameter("sign_sway", 1.0)
		if room:
			m.set_shader_parameter("room", EVEN)
		if desert:
			m.set_shader_parameter("stone_hue", DesertCity.hue())
			m.set_shader_parameter("moonlit", float(DesertShapes.book().moonlit) if DesertShapes.wanted() else 0.0)
		_mats[key] = m
	return _mats[key]


func _show(m: Made) -> void:
	var desert := DesertCity.is_house(b)
	for part: String in m.parts:
		if _parts.has(part):
			continue
		var mi := MeshInstance3D.new()
		mi.name = part
		mi.mesh = m.parts[part][0]
		var room := part.contains("in_")
		for i in (m.parts[part][1] as Array).size():
			mi.set_surface_override_material(i, _material(m.parts[part][1][i], room, desert and not room))
		# (the generator plans no back walls and no far slopes: the sun would come in there)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if part.ends_with("floor") or part == RIM else (
			GeometryInstance3D.SHADOW_CASTING_SETTING_ON if room else GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED)
		mi.position.y = float(m.lifted.get(part, 0.0))
		if m.solids.has(part):
			var dark := MeshInstance3D.new()
			dark.name = "Shade"
			dark.mesh = m.solids[part]
			dark.material_override = _plain(room)
			dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mi.add_child(dark)  # (comes and goes with it)
			if shadows != null and m.shade_corners.has(dark.mesh):
				shadows.add(dark, m.shade_corners[dark.mesh])
		add_child(mi)
		_parts[part] = mi
		_sifted = -1
		if part == "whole":
			_cast_for = -1
			for shade: ArrayMesh in m.shades:
				if shade != null and not has_node("Shade%d" % m.shades.find(shade)):  # (it stays when the rooms come)
					var dark := MeshInstance3D.new()
					dark.name = "Shade%d" % m.shades.find(shade)
					dark.mesh = shade
					dark.material_override = _plain()
					dark.layers = FrontLayer.BOTH
					dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
					add_child(dark)
					_dark.append(dark)
					if shadows != null:
						shadows.add(dark, m.shade_corners.get(shade, PackedVector3Array()))
		_gone[part] = goal(part, state)
		_wait[part] = 0.0


## `picture` (ScreenSieve, of the 3D world as it lies now): the blocks of the closed house that are not in it are left out. The engine goes
## by their boxes, whose empty corners reach much further than the house does.
func sift(picture: Rect2) -> void:
	if _skin == null or not _parts.has("whole"):
		_sifted = -1
		return
	picture.position -= ScreenSieve.on_screen(position)
	if not _skin.frames.is_empty() and _skin.bound == Rect2():
		_skin.bound = _skin.frames.values().reduce(func(a: Rect2, f: Rect2) -> Rect2: return a.merge(f))
	var how := (2 if picture.encloses(_skin.bound) else 1 if picture.intersects(_skin.bound) else 0) + (10 if Quality3D.step >= FULL_SHADE else 0)
	if how == _sifted and how != 1:
		return  # (wholly in it or wholly out of it, as it was)
	_sifted = how
	for part: String in _skin.frames:
		if _parts.has(part):
			_parts[part].layers = 1 if picture.intersects(_skin.frames[part]) or Quality3D.step >= FULL_SHADE else 0


## (sift; true as long as nobody has looked)
func in_picture() -> bool:
	return _sifted % 10 != 0


## The stand-in throws the shadow at every quality step; on Ultra the beams that are seen throw theirs too. A house whose rooms are there
## but that is still shut (he walks by its door) keeps the stand-in: its parts throw no shadow until it opens.
func _cast() -> void:
	var shut := state == "closed" and not busy()
	var now := Quality3D.step * 4 + int(shut) * 2 + int(_rooms != null)
	if _dark.is_empty() or _cast_for == now:
		return
	_cast_for = now
	var stand_in := (_parts.has("whole") or shut and Quality3D.step < FULL_SHADE) and not (shell and state != "closed")
	for dark in _dark:
		dark.visible = stand_in
	for part: String in _parts:
		if _rooms != null and _rooms.parts.has(part) and not _skin.parts.has(part):
			var mi: MeshInstance3D = _parts[part]
			if not mi.has_meta("casts"):
				mi.set_meta("casts", mi.cast_shadow)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if stand_in else mi.get_meta("casts")
		if part.begins_with("whole"):
			_parts[part].cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if Quality3D.step < FULL_SHADE else GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED


static func _plain(room := false) -> StandardMaterial3D:
	var key := "shade room" if room else "shade"
	if not _mats.has(key):
		var m := StandardMaterial3D.new()
		m.cull_mode = BaseMaterial3D.CULL_BACK if room else BaseMaterial3D.CULL_DISABLED
		_mats[key] = m
	return _mats[key]


func _drop(part: String) -> void:
	_parts[part].queue_free()
	_parts.erase(part)
	_gone.erase(part)
	_wait.erase(part)


## The rooms come: the one mesh of the closed house makes way for its parts.
func _bring_rooms() -> void:
	if _rooms != null or problem != "":
		return
	var j := _take(b, true)
	var t0 := Time.get_ticks_usec()
	if j.problem != "":
		problem = j.problem
		push_error("KitHouse: %s cannot open: %s" % [id, problem])
		return
	_rooms = j.made
	_use(_rooms, 1)
	_show(_rooms)
	for part: String in _parts.keys():
		if part.begins_with("whole"):
			_drop(part)
	for level in 2:
		for l: Dictionary in _rooms.lights[level]:
			var in_state := "in" if level == 0 else "up_in"
			if l.by == "fire":
				if not l.tag in ["forge", "smelter"]:  # (theirs is a bed of coals that glows by itself: _kindle)
					_effect("flame", l.at - _out(l) * 0.35, l.size, "A", in_state)
					if l.tag != "brazier":
						Fx3D.along(_fx[-1][0], Vector3.UP.cross(_out(l)))
				_effect("embers", l.at - _out(l) * 0.3 + Vector3(0.0, 0.1, 0.0), 1.0, "A", in_state)
			elif not l.by in ["lantern", "stick"]:  # (a lantern's flame is drawn on its glass: set_lit.gdshader)
				for c: Vector3 in [Vector3(-0.05, 0.13, 0.02), Vector3(0.06, 0.10, -0.03), Vector3(0.02, 0.07, 0.08)]:
					_effect("candle", l.at + c, 1.0, "B", in_state)
	for q: Array in _rooms.steam:
		_effect("steam", q[0], q[1], "", "in" if q[2] == 0 else "up_in")
	_effect("dust", Vector3(size.x * 0.5, 1.0, size.y * 0.5), 1.0, "", "in")
	if _grid != null:
		_light_rooms()
	dress(dressing if dressing != "" else Furnish.dressing(b))
	make_ms = _rooms.ms
	main_ms = j.main_ms + (Time.get_ticks_usec() - t0) / 1000.0


func _out(l: Dictionary) -> Vector3:
	for f: Dictionary in HomeRooms.layout_of(b).floors[0].furniture:
		if f.id == l.piece:
			return Vector3(WAYS[f.facing].x, 0.0, WAYS[f.facing].y)
	return Vector3.ZERO


## Closed for a while: one mesh again.
func _send_rooms_away() -> void:
	_use(_rooms, -1)
	for part: String in _rooms.parts:
		if not _skin.parts.has(part):
			_drop(part)
	_rooms = null
	_show(_skin)
	for f: Array in _fx.duplicate():
		if f[2] != "closed":
			f[0].queue_free()
			_fx.erase(f)
	for l: Array in _burning.duplicate():
		if l[3] != "":
			_grid.remove(l[0])
			_burning.erase(l)
	for i in 2:
		if _goods[i] != null:
			_goods[i].queue_free()
			_goods[i] = null


func _effect(kind: String, at: Vector3, big: float, group: String, in_state: String) -> void:
	var node := Fx3D.make(kind, at, big)
	add_child(node)
	_fx.append([node, group, in_state])


func dress(to: String) -> void:
	dressing = to
	if _rooms == null:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([id, _seed, to])
	for level in 2:
		if _goods[level] != null:
			_goods[level].queue_free()
		_goods[level] = Pieces3D.new()
		var lit := {}
		for l: Dictionary in _rooms.lights[level]:
			lit[l.piece] = true
		for t: Dictionary in _rooms.tops[level]:
			if t.slot == "shelf" and lit.has(t.id):
				continue  # (no room beside its candles)
			_goods[level].fill(t.slot, t.at, t.room, to, rng, 90.0 if t.turn else 0.0)
		add_child(_goods[level])
		_goods[level].build()
	_goods_tones.clear()


func storey() -> float:
	return _storey


## Where the walls end and the roof begins.
func eave() -> float:
	return EAVES + (_storeys - 1) * _storey


## A flat roof hides nothing over its parapet, whatever stands on it.
func flat() -> bool:
	return _skin != null and _skin.flat


## How much higher than the ground outside its floors lie.
func raised() -> float:
	return 0.0


func door() -> Vector2i:
	return b.door


func inside() -> Vector2i:
	return b.get("inside", b.door * 2 - b.door_front)


func outside() -> Vector2i:
	return b.door_front


## See SetNode.floors.
func floors() -> Array:
	var out: Array = []
	var lay := HomeRooms.layout_of(b)
	for f: Dictionary in lay.get("floors", []):
		var one := {"solid": [], "furniture": [], "stairs": []}
		var free := {}
		for r: Dictionary in f.rooms:
			for c: Vector2i in r.cells:
				free[c] = true
		for d: Dictionary in f.doors:
			free[d.cell] = true
		for s: Dictionary in f.stairs:
			for k: String in ["foot", "landing"]:
				free[s[k]] = true
			one.stairs.append({"cells": s.cells, "foot": s.foot, "landing": s.landing})
		for c in BuildingShape.cells(BuildingShape.parts_of(b)):
			if not free.has(c):
				one.solid.append(c)
		for p: Dictionary in f.furniture:
			one.furniture.append({"tag": p.tag, "cell": p.cell, "size": p.size, "way": WAYS[p.facing]})
			if PULL.has(p.tag) or p.get("shift", Vector2.ZERO) != Vector2.ZERO:
				one.furniture[-1]["at"] = Vector2(p.cell) + (Vector2(p.size) - Vector2.ONE) * 0.5 + Vector2(WAYS[p.facing]) * float(PULL.get(p.tag, 0.0)) + p.get("shift", Vector2.ZERO)
		out.append(one)
	return out


## The lamps of a floor (KitLight.plan), and what was made: for check_house and tests.
func lights(level := 0) -> Array:
	return _rooms.lights[level] if _rooms != null else []


func triangles() -> Dictionary:
	return {"closed": _sum(_skin), "open": maxi(_sum(_rooms, "in"), _sum(_rooms, "up_in")), "stand_ins": _rooms.stand_ins.keys() if _rooms != null else []}


## The faces of a made house; with a state only those drawn once it has come to rest in it (an opened house has no roof).
func _sum(m: Made, in_state := "") -> int:
	var n := 0
	for part: String in (m.triangles if m != null else {}):
		if part != RIM and (in_state == "" or goal(part.get_slice(" ", 0), in_state) < 1.0):
			n += int(m.triangles[part])
	return n


static func goal(part: String, in_state: String) -> float:
	return SetNode.goal(part, in_state)


func _goal(part: String) -> float:
	return 1.0 if shell and state != "closed" and part != DesertShapes.YARD else goal(part, state)


func open(to: String) -> void:
	if to == state or problem != "" or state == "in" and open_air(b):
		return
	if to != "closed" and not shell:
		_bring_rooms()
	state = to
	_shut_for = 0.0
	if _grid != null and not shell:
		_grid.set_walls(self, walls())  # (the walls between the rooms of this floor)
	for n: String in _parts:
		_wait[n] = SetNode.ROW_AFTER * int(n.substr(5, 1)) if n.begins_with("roof_") else 0.0


func busy() -> bool:
	for n: String in _parts:
		if not is_equal_approx(_gone[n], _goal(n)):
			return true
	return false


func gone(part: String) -> float:
	return _gone.get(part, goal(part, state))


## Turns the leaf of the street door on its hinge: 0 = shut, 1 = wide open.
func swing(share: float) -> void:
	if share == _swung:
		return
	var let := _swung > Door3D.LETS_LIGHT
	_swung = share
	_open_door = share >= 0.5 and _skin != null and _skin.leaf.is_empty()
	if _grid != null and state != "closed" and let != (share > Door3D.LETS_LIGHT):
		_grid.set_walls(self, walls())
	if _parts.has("front_door") and _skin != null and not _skin.leaf.is_empty():
		var hinge: Vector3 = _skin.leaf.hinge
		(_parts.front_door as MeshInstance3D).transform = Transform3D(Basis.IDENTITY, hinge) * Transform3D(Basis(Vector3.UP, float(_skin.leaf.angle) * share), Vector3.ZERO) * Transform3D(Basis.IDENTITY, -hinge)


## Is the shop's counter open now? By day, or all night where the sign says so.
func trades() -> bool:
	return lamps < 0.5 or bool(b.get("open_at_night", false))


func _process(delta: float) -> void:
	if by_itself:
		step(delta)


## How strong the fires of one group burn now, about 1 (FireLight).
func burning(group: String) -> float:
	return FireLight.at(_clock, float(posmod(_seed, 997)) * 1.7 + float({"A": 0.0, "B": 31.0, "C": 57.0}[group]), group == "A")


static func _mean_one(c: Color) -> Vector3:
	var l := c.srgb_to_linear()
	return Vector3(l.r, l.g, l.b) * 3.0 / (l.r + l.g + l.b)


func _has_fire() -> bool:
	return _rooms != null and _rooms.lights[1 if state == "up_in" else 0].any(func(l: Dictionary) -> bool: return l.group == "A")


func step(delta: float) -> void:
	if problem != "":
		return
	_clock += delta
	fire.A = _mean_one(KitLight.WARM) * (maxf(lamps, SetNode.BY_DAY) * float(strength.A) * burning("A")) if _has_fire() else Vector3.ZERO
	fire.B = _mean_one(KitLight.CANDLE) * lamps * float(strength.B) * burning("B")
	var day := _day()
	var hidden := {"front_door": _open_door, "front_door_open": not _open_door, "front_shop": not trades(), "front_shop_shut": trades(), RIM: hole < 0.01 or state != "closed"}
	for n: String in _parts:
		var to := _goal(n)
		if _gone[n] != to:
			_wait[n] = maxf(0.0, _wait[n] - delta)
			if _wait[n] <= 0.0:
				_gone[n] = move_toward(_gone[n], to, delta / SetNode.OPENS_IN)
		var mi: MeshInstance3D = _parts[n]
		mi.visible = _gone[n] < 0.999 and not hidden.get(n, false)
		if mi.visible:
			mi.set_instance_shader_parameter("dissolve", maxf(_gone[n], maxf(veil, hole if n.ends_with("_green") else 0.0)))  # (leaves know no hole: they go)
			if n.ends_with("_green"):
				continue
			mi.set_instance_shader_parameter("hole", 0.0 if n == RIM else hole)
			mi.set_instance_shader_parameter("fire_a", fire.A)
			mi.set_instance_shader_parameter("fire_b", fire.B * (1.0 - veil / SetNode.VEILED))
			mi.set_instance_shader_parameter("awake", Vector3(awake.x, awake.y, _storey))
			if n.ends_with("in_walls"):
				mi.set_instance_shader_parameter("fire_c", day * PANE)
	_cast()
	for f: Array in _fx:
		var power: float = 1.0 if f[1] == "" else (fire[f[1]] as Vector3).length() / _mean_one(KitLight.WARM if f[1] == "A" else KitLight.CANDLE).length()
		Fx3D.shine(f[0], power * (1.0 - veil / SetNode.VEILED) * (SetNode.beside_hole((f[0] as Node3D).global_position, hole, hero) if f[2] == "closed" and hole > 0.0 and is_inside_tree() else 1.0) if state == f[2] else 0.0)
	if _rooms != null:
		_light_goods()
		_shut_for = 0.0 if state != "closed" or busy() else _shut_for + delta
		if _shut_for > DROP_AFTER:
			_send_rooms_away()
	if _grid != null:
		var open_ := {"": gone("whole") if _parts.has("whole") else gone("front_wall"), "in": gone("in_floor"), "up_in": gone("up_in_floor")}
		for l: Array in _burning:
			if l[2] == "D":
				_grid.tint(l[0], Color(day.x, day.y, day.z) * (DAY_IN * (1.0 - open_[l[3]])))
				continue
			var power: float = lamps if l[2] == "B" else maxf(lamps, SetNode.BY_DAY)
			if l.size() > 4 and l[4]:
				power *= lerpf(Door3D.SHUT, 1.0, _swung)
			if l[2] == "B" and String(l[3]) == "":
				power *= maxf(awake.x, awake.y * 0.3)  # (what falls on the street comes from downstairs)
			_grid.tint(l[0], (l[1] as Color) * (power * (1.0 - open_[l[3]]) * float(strength[l[2]]) * burning(l[2])))
			_grid.burn(l[0], clampf(burning(l[2]), 1.0 - FireLight.REACH, 1.0 + FireLight.REACH))


## What comes in at a window now: the sky, and a little of the sun on what lies outside.
func _day() -> Vector3:
	if clock == null or clock.now.is_empty():
		return Vector3(0.7, 0.75, 0.8) * (1.0 - lamps)
	return ((clock.now.sky as Vector3) + (clock.now.sun as Vector3) * 0.1) * (1.0 - 0.9 * float(clock.now.lamps))  # (moonlight is made strong outdoors; in here the lamps win)


func _light_goods() -> void:
	var any := false
	for i in 2:
		if _goods[i] != null:
			_goods[i].show_like(gone("in_floor" if i == 0 else "up_in_floor"), fire)
			any = any or _goods[i].visible
	if not any or clock == null or clock.now.is_empty():
		return
	var now: Array[Vector3] = [fire.A, _mean_one(KitLight.CANDLE) * lamps, Vector3.ZERO, clock.now.sky, clock.now.sun, Vector3.ZERO if clock.live_sun else clock.now.sun]
	if _has_fire():
		now[0] = _mean_one(KitLight.WARM) * maxf(lamps, SetNode.BY_DAY)
	var same := _goods_tones.size() == 6
	for i in _goods_tones.size():
		same = same and now[i].distance_to(_goods_tones[i]) <= 0.03 * maxf(_goods_tones[i].length(), 0.05)
	if not same:
		_goods_tones = now
		for g: Pieces3D in _goods:
			g.light(func(p: Vector3) -> Array[Vector3]: return air(position + p, now))


## The light in the air: the even glow and a third of the sky. What the lamps throw comes from the light grid, in the shader.
func air(_p: Vector3, tones: Array[Vector3]) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for way: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]:
		out.append(tones[3] * (0.62 + 0.38 * way.y) * 0.33 + (tones[0] * EVEN.x + tones[1] * EVEN.y) * (0.8 + 0.2 * way.y) + tones[4] * 0.16)
	return out


## The walls that stop live light, in units: the outline with a gap at the door, and the walls between the rooms of the floor that is open.
func walls() -> Array[Rect2]:
	var out: Array[Rect2] = []
	var parts := BuildingShape.parts_of(b)
	var edges := BuildingKit.near_edges(parts)
	edges.append_array(BuildingKit.far_edges(parts))
	var way: Vector2i = b.door_front - b.door
	var runs := {}  # one rectangle for a straight wall, not one for each cell
	for e: Dictionary in edges:
		if e.cell == b.door and e.dir == way and (state == "closed" or _swung > Door3D.LETS_LIGHT):
			continue
		_run(runs, e.cell, e.dir, 0.15)
	if state != "closed":
		var plans: Array = HomeRooms.layout_of(b).get("floors", [])
		var level := 1 if state == "up_in" else 0
		if level < plans.size():
			var room_of := {}
			var gates := {}
			for r: Dictionary in plans[level].rooms:
				for c: Vector2i in r.cells:
					room_of[c] = r.id
			for d: Dictionary in plans[level].doors:
				gates[[d.cell, d.to]] = true
				gates[[d.to, d.cell]] = true
			for c: Vector2i in room_of:
				for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
					if room_of.has(c + d) and room_of[c + d] != room_of[c] and not gates.has([c, c + d]):
						_run(runs, c, d, 0.0)
	var o := Vector2(position.x, position.z)
	for k: Array in runs:
		var lines: Array = runs[k]
		lines.sort()
		var from: int = lines[0]
		for i in lines.size():
			if i + 1 == lines.size() or lines[i + 1] > lines[i] + 1:
				var r := Rect2(k[1] - 0.15, from, 0.3, lines[i] + 1 - from) if k[0] else Rect2(from, k[1] - 0.15, lines[i] + 1 - from, 0.3)
				out.append(Rect2(r.position + o, r.size))
				if i + 1 < lines.size():
					from = lines[i + 1]
	return out


func _run(runs: Dictionary, c: Vector2i, d: Vector2i, inward: float) -> void:
	var a := c - cell
	var upright := d.x != 0
	var line := (a.x + 0.5 + d.x * (0.5 - inward)) if upright else (a.y + 0.5 + d.y * (0.5 - inward))
	var k := [upright, line]
	if not runs.has(k):
		runs[k] = []
	runs[k].append(a.y if upright else a.x)


## All its lamps live in the grid: nothing is stored here.
func join(grid: LightGrid) -> void:
	_grid = grid
	if problem != "":
		return
	if not shell:
		grid.set_walls(self, walls())
	var o := Vector2(position.x, position.z)
	for s: Array in _skin.street:
		var c := KitLight.CANDLE.srgb_to_linear() * float(s[1])
		_burning.append([grid.add(o + s[0], c, s[2], 1.0), c, "B", "", s.size() > 3])
	if _rooms != null:
		_light_rooms()


func _light_rooms() -> void:
	for level in 2:
		for l: Dictionary in _rooms.lights[level]:
			var c := KitLight.colour(l)
			if level == 1:  # (the shader lets the grid's light fade with the height over the ground)
				c *= exp(storey() - 0.85)
			_burning.append([_grid.add(Vector2(position.x + l.at.x, position.z + l.at.z), c, l.reach, l.flame), c, l.group, "in" if level == 0 else "up_in"])
		var panes: Array = _rooms.panes[level]
		for i in mini(panes.size(), DAY_LAMPS):  # daylight under some of the windows, spread over all of them
			var p: Vector3 = (panes[i * panes.size() / mini(panes.size(), DAY_LAMPS)] as Transform3D) * Vector3(0.0, 0.0, -0.9)
			_burning.append([_grid.add(Vector2(position.x + p.x, position.z + p.z), Color.BLACK, 4.2, 1.6), Color.BLACK, "D", "in" if level == 0 else "up_in"])


func _exit_tree() -> void:
	if not is_queued_for_deletion():
		return
	if _grid != null:
		_grid.clear_walls(self)
		for l: Array in _burning:
			_grid.remove(l[0])
	for m: Made in [_skin, _rooms]:
		if m != null:
			_use(m, -1)


# --- made-up buildings -------------------------------------------------------------------------------------------------------------

## A building of this type, style and side on an empty lot, as a settlement would have it: for the lab, the checks and the tests. The style is
## found by trying numbers of the building, as the generator's dice give it.
static func sample(type: String, side := "S", at := Vector2i.ZERO, sid := 1, style := "", big := Vector2i(7, 6), stories := 1) -> Dictionary:
	var way: Vector2i = WAYS[side]
	var r := Rect2i(at, Vector2i(big.y, big.x) if side in ["E", "W"] else big)
	var door_ := Vector2i(r.position.x + r.size.x / 2, r.end.y - 1 if side == "S" else r.position.y)
	if side in ["E", "W"]:
		door_ = Vector2i(r.end.x - 1 if side == "E" else r.position.x, r.position.y + r.size.y / 2)
	var out := {"id": sid, "sid": sid, "type": type, "name": type, "rect": r, "door": door_, "door_front": door_ + way, "inside": door_ - way,
		"door_side": {"S": "+y", "N": "-y", "E": "+x", "W": "-x"}[side], "interior": r.grow(-1), "stories": stories, "box_stories": stories, "district": "residential",
		"level": 0, "placeholder": true, "vseed": 0}
	return in_style(out, style)


## The same building with other dice, so that it comes out in this style; unchanged where it has it already.
static func in_style(building: Dictionary, style: String) -> Dictionary:
	var out := building.duplicate()
	for i in 400:
		if style == "" or style_of(out) == style:
			break
		out["vseed"] = int(building.get("vseed", 0)) + i + 1
	return out
