class_name OasisLayer
extends WorldLayer3D
## The oases of the desert and what grows about them (S5-05), all of it where the game has planned it already (DesertOases, TerrainArt.desert_scatter): the owner's palms
## and Joshua trees (PieceLayer draws them: they fade before the hero), cacti, reeds, cattails and ferns at the water, dry grass and sandstone further out. At each oasis
## travellers have pitched a tent: a rug, tea, their packs, a fire; at dusk they light brass lanterns in the palms.
## Only in the 3D world; --oasis3d=0 switches it off. The tent, the packs and the fire are BUILDING to the game (stands_on).

const CELLS := 128
const PICTURES: Array[String] = ["models_caravan", "models_strand", "models_ruins", "models_desert2"]
const TREES := {"palm_tall_a": ["tr_palm_a", 1.04], "palm_tall_b": ["tr_palm_b", 1.16], "palm_med": ["tr_palm_a", 0.82], "palm_short": ["tr_palm_b", 0.80], "joshua_a": ["de_joshua", 0.9], "joshua_b": ["de_joshua_b", 1.1]}
const CACTI := {"saguaro_a": ["de_cactus_tall", 0.95], "prickly_pear_a": ["de_prickly_pear", 0.95], "prickly_pear_b": ["de_prickly_pear", 0.75], "prickly_pear_c": ["de_agave", 0.75], "barrel_pink": ["de_cactus_barrel", 0.85],
	"barrel_orange": ["de_cactus_barrel", 0.7], "barrel_blue": ["de_cactus_barrel", 0.6], "barrel_red": ["de_cactus_barrel", 0.95], "shrub_sage": ["de_agave", 0.5]}
const LOW: Array[String] = ["de_cactus_barrel", "de_agave", "de_prickly_pear"]  # they hide nobody, so they do not fade before the hero either: this layer draws them itself
const ROCKS := {"rock_cluster_tan": 0.42, "rock_cluster_red": 0.5, "rock_cluster_ochre": 0.4, "rock_blocks_gold": 0.45, "rock_rubble_mound": 0.38, "rock_eroded": 0.5, "rock_fin_tilt": 0.55, "rock_spire_red": 0.75}
const RUINS := {"ruin_arch_gate": "de_ruin_gate", "ruin_tower": "de_ruin_tower", "ruin_pyramid": "de_ruin_pyramid", "ruin_colonnade": "de_ruin_colonnade", "ruin_fallen_shrine": "de_ruin_fallen_shrine"}
const PALMS: Array[String] = ["palm_tall_a", "palm_tall_b", "palm_med", "palm_tall_a", "palm_tall_b", "palm_short"]
const GREEN := 17.0  # cells from the pool that the green reaches: a screen and more
const REACH := GREEN + 6.0  # from the outer rim that DesertOases knows: nothing of an oasis is further off
const APART := 3.1  # cells between two palms
const HANG := 2.55  # units over the ground: the lantern's foot
const MOST := 0.17  # desert.json: no chance of the scatter is higher

static var on := -1
static var _lies := {}
static var _fern: ShaderMaterial

var _jobs := {}  # chunk -> {next, sets}
var _drawn := InPicture.new()
var _camps := {}  # chunk -> [[node, lights, flames]]
var _held := false
var _flame: QuadMesh
var _time := 0.0


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--oasis3d=0" in OS.get_cmdline_user_args())
	return on == 1


## What stands on a cell of the open desert and fades before the hero (PieceLayer): [piece, size], or nothing.
static func plant(gen: WorldGenerator, c: Vector2i) -> Array:
	if gen.biome_at(c) != WorldGenerator.Biome.DESERT or gen.desert_oases == null or absi(c.x) > 45000 or TerrainArt.town_at(gen, c) != null:
		return []
	if gen.tile_at(c) == WorldGenerator.Tile.TREE:
		var more := palm_at(gen, c)
		if more != "":
			return TREES[more]
		var known: Array = TREES.get(TerrainArt.desert_tree_name(gen, c), [])
		return ["tr_palm_b", 0.9] if not known.is_empty() and String(known[0]).begins_with("de_joshua") and is_green(gen, c) else known
	if is_green(gen, c):  # what grows under the palms
		if gen.desert_oases.is_oasis_reed(c) or in_camp(gen, c) or not gen.is_walkable(c):
			return []
		var dice := gen.cell_random(c, 221)
		for g: Array in UNDER:
			dice -= float(g[0])
			if dice < 0.0:
				return [g[1], g[2]]
		return []
	var own: Array = CACTI.get(lies(gen, c), [])
	return [] if not own.is_empty() and own[0] in LOW else own


## Broad leaves under the palms: how often, the piece, its size. The young ones of the owner's own broad-leaved palm, and the town's bushes.
const UNDER := [[0.004, "de_palm_a", 0.46], [0.005, "de_palm_b", 0.38], [0.062, "tr_bush_green", 1.0], [0.044, "tr_bush_bloom", 0.90], [0.036, "tr_bush_group", 1.0]]


## Is a cell in the green about an oasis? Its rim runs in and out; the camp has a floor of trodden sand in it.
static func is_green(gen: WorldGenerator, c: Vector2i) -> bool:
	var oases := gen.desert_oases
	if oases == null:
		return false
	var o := oases.oasis_near(c, REACH)
	if o.is_empty():
		return false
	var far := oases._shore_dist(o, Vector2(c))
	if far <= 0.0 or far > GREEN + 4.0:
		return false
	var rim := GREEN + oases._moisture_warp.get_noise_2d(c.x * 0.45, c.y * 0.45) * 4.0 + oases._patch_noise.get_noise_2d(c.x, c.y) * 1.6
	return far < rim and clearing(gen, o, c) > 1.0


## How far a place is from the middle of the camp: 1 is the rim of its sand.
static func clearing(gen: WorldGenerator, o: Dictionary, c: Vector2i) -> float:
	var d := own_way(Vector2(c) - camp_of(gen, o)) - Vector2(0.2, 1.5)
	return (d / Vector2(4.9, 4.3)).length() + gen.desert_oases._patch_noise.get_noise_2d(c.x * 0.7, c.y * 0.7) * 0.22


## A way over the ground as the tent sees it: x to its right hand, y out of its front.
static func own_way(d: Vector2) -> Vector2:
	return d.rotated(deg_to_rad(FACES))


static var _groves := {}


## The palms that stand in the green beside those that DesertOases knows: "" or its name.
static func palm_at(gen: WorldGenerator, c: Vector2i) -> String:
	if _choosing or gen.desert_oases == null or absi(c.x) > 45000 or gen.biome_at(c) != WorldGenerator.Biome.DESERT:
		return ""
	var o := gen.desert_oases.oasis_near(c, REACH)
	if o.is_empty():
		return ""
	var key := [gen.world_seed, o.center]
	if not _groves.has(key):
		_groves[key] = _grove(gen, o)
	return _groves[key].get(c, "")


static func _grove(gen: WorldGenerator, o: Dictionary) -> Dictionary:
	var oases := gen.desert_oases
	camp_of(gen, o)
	var may: Array[Vector2i] = []
	var r := ceili(float(o.pool_r) * 1.25 + GREEN) + 1
	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			var c: Vector2i = (o.center as Vector2i) + Vector2i(x, y)
			var far := oases._shore_dist(o, Vector2(c))
			if far > 1.6 and far < GREEN and is_green(gen, c) and not oases.is_oasis_reed(c) and not oases.is_oasis_palm(c) and clearing(gen, o, c) > 1.25:
				var d := (Vector2(c) - camp_of(gen, o)).rotated(-PI * 0.25)  # x: towards the camera
				if d.x > 0.0 and d.x < 12.5 and absf(d.y) < 3.8:
					continue  # (no crown between the camera and the camp)
				may.append(c)
	var lot := func(c: Vector2i) -> float: return oases._rand(c, 7181) + oases._shore_dist(o, Vector2(c)) * 0.030 - oases._patch_noise.get_noise_2d(c.x * 0.5, c.y * 0.5) * 0.35  # in stands
	may.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return lot.call(a) < lot.call(b))
	var out := {}
	var most := int(may.size() / 34.0)
	for c in may:
		if out.size() >= most:
			break
		var free := true
		for q: Vector2i in out:
			if Vector2(q - c).length_squared() < APART * APART:
				free = false
				break
		if free:
			for q: Vector2i in o.palms:
				if Vector2(q - c).length_squared() < APART * APART:
					free = false
					break
		if free:
			out[c] = PALMS[int(oases._rand(c, 7182) * PALMS.size()) % PALMS.size()]
	return out


## What the game has scattered on a cell of the open desert, "" = nothing. Three layers ask for each cell, and few cells have any.
static func lies(gen: WorldGenerator, c: Vector2i) -> String:
	if gen.cell_random(c, 7410) > MOST:
		return ""
	if not _lies.has(c):
		if _lies.size() > 20000:
			_lies.clear()
		_lies[c] = "" if in_camp(gen, c) else String(TerrainArt.desert_scatter(gen, c).get("name", ""))
	return _lies[c]


func setup(the_view: World3DView) -> void:
	super(the_view)
	add_child(_drawn)
	if wanted():
		SetLibrary.ask(PICTURES)
		_flame = QuadMesh.new()
		_flame.size = Fx3D.CANDLE * 1.5


## Where the tent of an oasis stands: up the picture from the pool or beside it, on level sand clear of its palms. In cells, or INF.
static var _tents := {}
static var _choosing := false
const FACES := 27.0  # degrees that the tent is turned: a little to the left of the camera
const UNDER_EDGE := 2  # lanterns under the tent's edge
const FIRE := Vector2(0.35, 3.75)
## What stands in the camp, as the tent sees it (x to its right hand, y out of its front): piece, x, y, turn beyond the tent's, size, how wide its shadow is, how wide it stands in the way.
const CAMP := [["ca_cook_fire", 0.35, 3.75, 15.0, 1.0, 0.0, 0.0], ["st_campfire_out", 0.35, 3.75, 30.0, 0.95, 0.0, 0.75], ["ca_seats", 0.55, 5.05, 180.0, 1.0, 1.3, 0.6], ["ca_seats", -1.35, 3.55, 70.0, 1.0, 1.3, 0.6],
	["ca_packs", 3.15, 0.75, -20.0, 1.1, 1.8, 0.8], ["ca_packs", -3.20, 0.55, 40.0, 1.0, 1.7, 0.7], ["st_tent", -4.15, 3.55, 62.0, 0.95, 2.6, 1.15], ["st_crates", 3.75, 2.05, -28.0, 0.72, 1.4, 0.6], ["st_sacks", 3.35, 3.05, 40.0, 0.80, 1.1, 0.5], ["st_barrel", 2.95, 1.75, 0.0, 0.85, 0.8, 0.35]]


static func camp_of(gen: WorldGenerator, o: Dictionary) -> Vector2:
	var key := [gen.world_seed, o.center]
	if not _tents.has(key):
		var best := Vector2.INF
		var least := INF
		_choosing = true  # (the tiles that it looks at must not ask for the camp in turn)
		for i in 24:
			var way := Vector2.from_angle(i * TAU / 24.0)
			var at := Vector2(o.center as Vector2i)
			for far in range(4, 18):
				at = Vector2(o.center as Vector2i) + way * far
				if gen.desert_oases.oasis_shore_dist_at(Vector2i(at.round()), 12.0) > 5.2:
					break
			var worse := absf(way.angle_to(Vector2(-0.35, -1.0))) * 0.9  # (behind the water, a little to the right in the picture)
			var c := Vector2i(at.round())
			var level := gen.land_level(at)
			for y in range(-4, 6):
				for x in range(-4, 6):
					var q := c + Vector2i(x, y)
					var t := gen.tile_at(q)
					if t == WorldGenerator.Tile.TREE or t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.BUILDING:
						worse += 1.2 if absi(x) < 3 and absi(y) < 3 else 0.25
					worse += absf(gen.land_level(Vector2(q)) - level) * 0.08
			for k in range(2, 9):  # (no crown between the camera and the tent)
				for side in range(-2, 3):
					if gen.tile_at(c + Vector2i(k + side, k - side)) == WorldGenerator.Tile.TREE or gen.tile_at(c + Vector2i(k + side + 1, k - side)) == WorldGenerator.Tile.TREE:
						worse += 0.9
			if worse < least:
				least = worse
				best = at
		_choosing = false
		_tents[key] = best
		var wide := ceili(float(o.pool_r) * 1.25 + GREEN) + 9
		for y in range(-wide, wide + 1):
			for x in range(-wide, wide + 1):
				gen.forget_tile((o.center as Vector2i) + Vector2i(x, y))
	return _tents[key]


## Is a cell under the tent, or do the packs or the fire stand on it?
static func stands_on(gen: WorldGenerator, c: Vector2i) -> bool:
	if _choosing or gen.desert_oases == null or absi(c.x) > 45000 or gen.biome_at(c) != WorldGenerator.Biome.DESERT:
		return false
	var o := gen.desert_oases.oasis_near(c, REACH)
	if o.is_empty():
		return false
	var d := Vector2(c) - camp_of(gen, o)
	if absf(d.x) > 7.0 or absf(d.y) > 7.0:
		return false
	var by := own_way(d)
	return absf(by.x) < 2.55 and absf(by.y) < 1.75 or CAMP.any(func(t: Array) -> bool: return (by - Vector2(t[1], t[2])).length() < float(t[6]))


static func in_camp(gen: WorldGenerator, c: Vector2i) -> bool:
	var o := gen.desert_oases.oasis_near(c, REACH)
	return not o.is_empty() and clearing(gen, o, c) < 1.0


func load_chunk(chunk: Vector2i) -> bool:
	if not wanted():
		return true
	var n := world.chunk_size
	var from := chunk * n
	if not _jobs.has(chunk):
		free_chunk(chunk)
		if absi(from.x) > 45000 or world.generator.desert_oases == null:
			return true
		if not _held:
			SetLibrary.hold(PICTURES)
			_held = true
		_jobs[chunk] = {"next": 0, "sets": {}}
	var job: Dictionary = _jobs[chunk]
	for i in range(job.next, mini(job.next + CELLS, n * n)):
		_cell(from + Vector2i(i % n, i / n), from, chunk, job.sets)
	job.next += CELLS
	if job.next < n * n:
		return false
	_jobs.erase(chunk)
	for what: Array in job.sets:
		var id: String = what[0]
		if id.begins_with("mk_"):
			var more := PackedFloat32Array()
			for t: Transform3D in job.sets[what]:
				more.append_array([1.0, 1.0, 1.0, 1.0, t.origin.y, posmod(hash(t.origin), 100) / 100.0, 1.0, 16.0])
			_drawn.add(chunk, from, id, Mountains3D.mesh_of(id), Mountains3D.stuff(), true, job.sets[what], more)
		elif id in LOW:
			_drawn.add(chunk, from, id, Pieces3D.mesh_of(id), PieceLayer.skin("models_desert2"), false, job.sets[what])
		elif id == "cattails":
			_drawn.add(chunk, from, id, Pieces3D.mesh_of("co_cattails"), StrandLayer.stuff(true), true, job.sets[what])
		elif id == "dry" or id == "drift":
			_drawn.add(chunk, from, id, ScatterLayer.beach(id, what[1]), ScatterLayer.stuff(), true, job.sets[what])
		else:
			_drawn.add(chunk, from, id, SwampKit.growth(id, what[1]) if id in ["reeds", "lily"] else SwampKit.model(id), _green() if id == "fern" else SwampKit.glowing(id, Vector3.ZERO, Vector3.ZERO, 0.0, 0.0, 0.0 if id == "lily" else 0.8), false, job.sets[what])
	return true


## Ferns in the full light of the desert: the swamp's are too dark for it.
static func _green() -> Material:
	if _fern == null:
		_fern = SwampKit.glowing("fern", Vector3.ZERO, Vector3.ZERO, 0.0, 0.0, 0.8).duplicate()
		for k: Array in [["cap", -1.0], ["paint", Vector3(1.5, 2.5, 0.62)], ["repaint", 0.85]]:
			_fern.set_shader_parameter(k[0], k[1])
	return _fern


func _cell(c: Vector2i, from: Vector2i, chunk: Vector2i, sets: Dictionary) -> void:
	var gen := world.generator
	if gen.biome_at(c) != WorldGenerator.Biome.DESERT or TerrainArt.town_at(gen, c) != null:
		return
	var oases := gen.desert_oases
	var o := oases.oasis_near(c, REACH)
	if not o.is_empty() and Vector2i(camp_of(gen, o).round()) == c:
		_camp(chunk, o)
	var ruin := oases.ruin_anchor_at(c)
	if RUINS.has(ruin.get("type", "")):
		_ruin(chunk, ruin)
	var size := gen.cell_random(c, 211)
	var turn := gen.cell_random(c, 212) * TAU
	var off := Vector2(gen.cell_random(c, 213), gen.cell_random(c, 214)) - Vector2(0.5, 0.5)
	if oases.is_oasis_reed(c):
		if gen.cell_random(c, 215) < 0.42:
			_put(sets, ["cattails", 0], c, off * 0.6, from, turn, lerpf(0.75, 1.0, size), true)
		else:
			_put(sets, ["reeds", int(size * 99.0) % 3], c, off * 0.6, from, turn, lerpf(1.1, 1.8, size), true)
		return
	if not o.is_empty() and oases._shore_dist(o, Vector2(c)) <= 0.0:
		var land := oases._shore_dist(o, Vector2(c))
		if land > -2.6 and gen.cell_random(c, 219) < 0.34:
			_put(sets, ["lily", int(size * 99.0) % 3], c, off * 0.6, from, turn, lerpf(0.75, 1.25, size), false, INF)
		return
	if is_green(gen, c):
		_lush(c, off, size, turn, from, sets)
		return
	if oases.is_oasis_palm(c) or oases.is_oasis_fern(c):
		if not in_camp(gen, c):
			_put(sets, ["fern", 0], c, off * 0.7 + (Vector2(0.3, 0.3) if oases.is_oasis_palm(c) else Vector2.ZERO), from, turn, lerpf(0.55, 1.05, size))
		return
	var name := lies(gen, c)
	if name == "":
		return
	if ROCKS.has(name):
		for i in 1 + int(size * 2.6):
			var s := float(ROCKS[name]) * (lerpf(0.8, 1.25, size) if i == 0 else lerpf(0.25, 0.5, gen.cell_random(c, 216 + i)))
			_put(sets, [["mk_boulder_a", "mk_boulder_b", "mk_boulder_c", "mk_boulder_d"][(i + int(size * 99.0)) % 4], 0], c, off * 0.4 + Vector2.from_angle(size * 40.0 + i * 2.1) * (0.0 if i == 0 else 0.62), from, PI * 0.25 + off.x * 0.7, s, false, -0.12 * s)
	elif CACTI.has(name) and CACTI[name][0] in LOW:
		_put(sets, [CACTI[name][0], 0], c, off * 0.5, from, turn, float(CACTI[name][1]) * lerpf(0.88, 1.12, size), false, -0.02)
	elif name in ["shrub_olive", "shrub_straw", "shrub_twig", "dry_grass_tuft"]:
		_put(sets, ["dry", int(size * 99.0) % 3], c, off * 0.7, from, turn, lerpf(0.45, 0.85, size), false, -0.03)


## Ferns in drifts, reeds in the wet, aloes and mossy stones: the floor of the green.
func _lush(c: Vector2i, off: Vector2, size: float, turn: float, from: Vector2i, sets: Dictionary) -> void:
	var gen := world.generator
	var dice := gen.cell_random(c, 217)
	var stand := gen.desert_oases._patch_noise.get_noise_2d(c.x * 0.55 + 400.0, c.y * 0.55)  # where they are thick
	var ferns := clampf(0.105 + stand * 0.50, 0.0, 0.42)
	if not plant(gen, c).is_empty():
		ferns *= 0.5
	if dice < ferns:
		_put(sets, ["fern", 0], c, off * 0.8, from, turn, lerpf(0.90, 1.60, size))
	elif dice < ferns + 0.05:
		_put(sets, ["reeds", int(size * 99.0) % 3], c, off * 0.7, from, turn, lerpf(0.9, 1.5, size))
	elif dice < ferns + 0.062:
		_put(sets, ["de_agave", 0], c, off * 0.5, from, turn, lerpf(0.45, 0.72, size), false, -0.02)
	elif dice < ferns + 0.080:
		_put(sets, [["mk_boulder_a", "mk_boulder_b", "mk_boulder_c", "mk_boulder_d"][int(size * 99.0) % 4], 0], c, off * 0.5, from, PI * 0.25 + off.x, lerpf(0.22, 0.46, size), false, -0.05)


func _put(sets: Dictionary, what: Array, c: Vector2i, off: Vector2, from: Vector2i, turn: float, size: float, wet := false, up := 0.0) -> void:
	var place := Vector2(c) + off
	var y := view.ground.height_at(place + Vector2(0.5, 0.5))
	if up == INF:  # on the water
		y = Pier3D.water() + 0.012
		up = 0.0
	if wet:
		for i in 4:
			y = minf(y, view.ground.height_at(place + Vector2(0.5, 0.5) + Vector2.from_angle(i * TAU / 4.0) * 0.4 * size))
	if not sets.has(what):
		sets[what] = []
	sets[what].append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * size), Vector3(place.x - from.x, y + up, place.y - from.y)))


## A ruin on its cells, settled into the lowest sand under it (the drift about its feet hides the rest).
func _ruin(chunk: Vector2i, ruin: Dictionary) -> void:
	var r: Rect2i = ruin.rect
	var mid := Vector2(r.position) + (Vector2(r.size) - Vector2.ONE) * 0.5
	var y := INF
	for i in 9:
		y = minf(y, view.ground.height_at(mid + Vector2(0.5, 0.5) + Vector2(i % 3 - 1, i / 3 - 1) * Vector2(r.size) * 0.5))
	var node := Node3D.new()
	node.position = Vector3(mid.x + 0.5 - Iso3D.origin.x, y - 0.02, mid.y + 0.5 - Iso3D.origin.y)
	node.add_child(PieceLayer.piece(RUINS[ruin.type], Vector3.ZERO, 0.0, 1.0))
	add_child(node)
	if not _camps.has(chunk):
		_camps[chunk] = []
	_camps[chunk].append([node, [], [] as Array[Node3D]])


func _camp(chunk: Vector2i, o: Dictionary) -> void:
	var gen := world.generator
	var at := camp_of(gen, o)
	var node := Node3D.new()
	node.position = Vector3(at.x + 0.5 - Iso3D.origin.x, 0.0, at.y + 0.5 - Iso3D.origin.y)
	var lights: Array = []  # [number, by night only, how it beats]
	var flames: Array[Node3D] = []
	var stand := func(id: String, x: float, z: float, turn: float, size: float) -> MeshInstance3D:
		var it := PieceLayer.piece(id, Vector3(x, view.ground.height_at(at + Vector2(0.5 + x, 0.5 + z)), z), turn, size)
		node.add_child(it)
		return it
	var dark := func(x: float, z: float, wide: float, deep: float) -> void:
		var d := MeshInstance3D.new()
		d.mesh = PieceLayer.flat()
		d.material_override = PieceLayer.spot()
		d.scale = Vector3(wide, 1.0, deep)
		d.rotation.y = PI * 0.25
		d.position = Vector3(x, view.ground.height_at(at + Vector2(0.5 + x, 0.5 + z)) + PieceLayer.LIFT, z)
		d.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(d)
	var there := func(x: float, y: float) -> Vector2: return Vector2(x, y).rotated(-deg_to_rad(FACES))
	stand.call("ca_nomad_tent", 0.0, 0.0, FACES, 1.0)
	dark.call(-0.2, -0.3, 6.4, 4.6)
	for r: Array in [[0.0, 0.05, FACES, 1.45], [0.35, 2.12, FACES + 4.0, 0.85]]:
		var p: Vector2 = there.call(r[0], r[1])
		var rug: MeshInstance3D = stand.call("ca_tea_rug", p.x, p.y, r[2], r[3])
		_lay(rug, at + p + Vector2(0.5, 0.5), Vector2(1.08, 0.70) * float(r[3]), float(r[2]))
	for t: Array in CAMP:
		var p: Vector2 = there.call(t[1], t[2])
		stand.call(t[0], p.x, p.y, FACES + float(t[3]), t[4])
		if float(t[5]) > 0.0:
			dark.call(p.x - 0.05, p.y - 0.08, float(t[5]), float(t[5]) * 0.75)
	var f: Vector2 = there.call(FIRE.x, FIRE.y)
	var fire := Fx3D.make("flame", Vector3(f.x, view.ground.height_at(at + f + Vector2(0.5, 0.5)) + 0.08, f.y), 0.50)
	node.add_child(fire)
	lights.append([view.grid.add(Vector2(node.position.x + f.x, node.position.z + f.y), Color(1.0, 0.42, 0.12) * 2.6, 8.0, 1.1), false, 1.0])
	var hung := [there.call(-0.80, 1.72), there.call(0.80, 1.72)]  # two under the tent's edge; the others in the palms nearest to the camp
	var trees: Array = (o.palms as Dictionary).keys() + (_groves.get([gen.world_seed, o.center], {}) as Dictionary).keys()
	trees.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return Vector2(a).distance_squared_to(at) < Vector2(b).distance_squared_to(at))
	for p: Vector2i in trees.slice(0, 6):
		hung.append(Vector2(p) - at + Vector2(0.34, 0.34))
	for i in hung.size():
		var q: Vector2 = hung[i]
		var up := view.ground.height_at(at + q + Vector2(0.5, 0.5)) + (1.02 if i < UNDER_EDGE else HANG + 0.35 * sin(i * 2.3))
		var it := PieceLayer.piece("ca_palm_lantern", Vector3(q.x, up, q.y), i * 40.0, 0.62 if i < UNDER_EDGE else 1.0)
		it.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(it)
		var flame := MeshInstance3D.new()
		flame.mesh = _flame
		flame.material_override = Fx3D.candle()
		flame.position = Vector3(q.x + 0.11, up + (0.10 if i < UNDER_EDGE else 0.19), q.y + 0.11)
		flame.scale = Vector3.ONE * 1.35
		flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(flame)
		if i >= UNDER_EDGE:
			flame.set_meta("lantern", it)
		flames.append(flame)
		lights.append([view.grid.add(Vector2(node.position.x + q.x + 0.35, node.position.z + q.y + 0.35), Color(1.0, 0.55, 0.20) * (1.1 if i < UNDER_EDGE else 1.25), 5.0 if i < UNDER_EDGE else 5.5, 0.8, 1.4 if i < UNDER_EDGE else 2.6), true, 0.35])
	add_child(node)
	if not _camps.has(chunk):
		_camps[chunk] = []
	_camps[chunk].append([node, lights, flames])


## Something flat follows the slope of the ground and lies over its ripples. `half`: half its size.
func _lay(it: MeshInstance3D, mid: Vector2, half: Vector2, turn: float) -> void:
	var under := func(q: Vector2) -> float: return view.ground.height_at(mid + q)
	var tilt := Vector3(under.call(Vector2(-0.8, 0.0)) - under.call(Vector2(0.8, 0.0)), 1.6, under.call(Vector2(0.0, -0.8)) - under.call(Vector2(0.0, 0.8))).normalized()
	var big := it.basis.get_scale().x
	it.basis = (Basis(Quaternion(Vector3.UP, tilt)) * it.basis.orthonormalized()).scaled(Vector3.ONE * big)
	var up_by := -INF
	for i in 45:
		var q := Vector2((i % 9 - 4) / 4.0 * half.x, (i / 9 - 2) / 2.0 * half.y).rotated(-deg_to_rad(turn))
		up_by = maxf(up_by, under.call(q) + (q.x * tilt.x + q.y * tilt.z) / tilt.y)
	it.position.y = up_by + 0.008


func refresh(chunk: Vector2i, _rect: Rect2i) -> void:
	_jobs.erase(chunk)
	load_chunk(chunk)
	while _jobs.has(chunk):
		load_chunk(chunk)


func free_chunk(chunk: Vector2i) -> void:
	_jobs.erase(chunk)
	_drawn.drop(chunk)
	for c: Array in _camps.get(chunk, []):
		(c[0] as Node3D).queue_free()
		for l: Array in c[1]:
			view.grid.remove(l[0])
	_camps.erase(chunk)


func shift(by: Vector3) -> void:
	super(by)
	_drawn.again()


func step(delta: float) -> void:
	if not wanted():
		return
	_time += delta
	if view.rig != null and view.rig.camera.is_inside_tree():
		var picture := view.rig.camera.get_viewport().get_visible_rect().size
		_drawn.look(view.rig.camera, picture.x / maxf(picture.y, 1.0))
	if _camps.is_empty():
		return
	var night := LampKeeper.at_night(float(view.clock.now.get("lamps", 1.0)))
	for list: Array in _camps.values():
		for c: Array in list:
			for l: Array in c[1]:
				var beat := 1.0 + float(l[2]) * (0.07 * sin(_time * 7.9 + l[0]) + 0.05 * sin(_time * 13.3 + l[0] * 2.0))
				view.grid.burn(l[0], beat * (night if l[1] else 1.0))
			for f: Node3D in c[2]:
				var hangs := not f.has_meta("lantern") or not _before(f.global_position)
				f.visible = night > 0.05 and hangs
				if f.has_meta("lantern"):
					(f.get_meta("lantern") as Node3D).visible = hangs


## Does the crown that a lantern hangs in fade before the hero now (see_through.gdshaderinc)?
func _before(at: Vector3) -> bool:
	var d := at - view.place_of(hero) - Vector3(0.0, 0.9, 0.0)
	return d.x + d.z > 0.4 and Vector2((d.x - d.z) * 0.7071, d.y * 0.866 - (d.x + d.z) * 0.3536).length() < World3DView.CROWNS * 1.02


func is_ready(chunk: Vector2i) -> bool:
	return not _jobs.has(chunk)
