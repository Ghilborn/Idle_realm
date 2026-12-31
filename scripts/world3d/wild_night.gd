class_name WildNight
extends WorldLayer3D
## The night in the open country (S4-10): away from towns the moon is stronger, so that one sees the land and the way, and fireflies roam the
## meadows, thick by woods and ponds and few in the open, no two alike; here and there one with a faint pool of light. Towns keep their own darkness. Numbers in data/world3d/ambient.json, "wild_night".
## Only in the 3D world; --wildnight=0 switches it off.

const LOOK := 0.6  # seconds from one look round to the next
const DARK := 0.16  # how much green light of the sky is left when the fireflies come
const TURN := 0.35  # how fast the light changes when one leaves a town, a second

static var on := -1

var here := 0.0  # 0: in or by a town, 1: out in the country
var _goal := 0.0
var _wait := 0.0
var _flies: MultiMeshInstance3D
var _lamps := {}  # cell of a fly that throws light -> its number in the light map
var _time := 0.0
var _dark := false


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--wildnight=0" in OS.get_cmdline_user_args())
	return on == 1


static func cfg() -> Dictionary:
	return AmbientLife.cfg().wild_night


func setup(the_view: World3DView) -> void:
	super(the_view)
	if not wanted():
		return
	var n := int(cfg().most)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = AmbientLife._quad()
	mm.instance_count = n
	mm.visible_instance_count = 0
	_flies = MultiMeshInstance3D.new()
	_flies.name = "Fireflies"
	_flies.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/world3d/fx_points.gdshader")
	for p: Array in [["way", 4], ["room", Vector3(0.9, 1.9, 0.9)], ["dot_size", 0.105], ["tone", Color(0.80, 1.0, 0.30)]]:
		m.set_shader_parameter(p[0], p[1])
	_flies.material_override = m
	_flies.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_flies.visible = false
	add_child(_flies)


## The light of an hour (SkyClock.at) as it is out in the country, `wild` from 0 to 1.
static func dim(d: Dictionary, wild: float) -> Dictionary:
	var night := smoothstep(0.22, 0.06, (d.sky as Vector3).y) * wild
	if night > 0.0:
		var c := cfg()
		d.sky = (d.sky as Vector3).lerp(Vector3(c.sky[0], c.sky[1], c.sky[2]), night)
		d.sun = (d.sun as Vector3).lerp(Vector3(c.moon[0], c.moon[1], c.moon[2]), night)
	return d


## How far out in the country a cell is: 0 among the houses of a town, 1 outside its land or on the open part of it (a city's land goes on for fifty cells
## beyond its gates). A road through that open part or the sea at a harbour does not count for either.
static func country(gen: WorldGenerator, c: Vector2i) -> float:
	var town := TerrainArt.town_at(gen, c)
	if town == null:
		return 1.0
	var built := 0.0
	var n := 0
	for i in 16:
		var q := c + Vector2i((Vector2.from_angle(i * TAU / 8.0 + (0.4 if i > 7 else 0.0)) * (6.0 if i < 8 else 12.0)).round())
		var kind := town.kind_at(q)
		if kind != SettlementTown.Kind.WATER and kind != SettlementTown.Kind.ROAD:
			built += town.feather(q)
			n += 1
	return 1.0 if n == 0 else 1.0 - smoothstep(0.15, 0.6, built / n)


## How many fireflies are at home on a cell, 0 to 2. They like the edges of woods and still water, and drift out from there in loose clouds with
## holes in them; a few fly over the open meadow.
static func flies_at(gen: WorldGenerator, c: Vector2i) -> int:
	var r := gen.cell_random(c, 151)
	if r > 0.60 or gen.biome_at(c) != WorldGenerator.Biome.MEADOW:
		return 0
	var tile := gen.tile_at(c)
	if tile == WorldGenerator.Tile.ROAD or tile == WorldGenerator.Tile.BUILDING or tile == WorldGenerator.Tile.WALL or tile == WorldGenerator.Tile.ROCK:
		return 0
	var likes := 0.30
	for i in 5:  # (looked for at places of its own, so that no ring shows round a wood)
		var t := gen.tile_at(c + Vector2i((Vector2.from_angle((i + r * 3.0) * TAU / 5.0) * (1.5 + 5.0 * gen.cell_random(c, 152 + i))).round()))
		if t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.TREE:
			likes += 0.28
	var cloud := smoothstep(0.34, 0.66, gen.region_value(c * 7, 157)) * lerpf(0.35, 1.0, smoothstep(0.3, 0.6, gen.region_value(c * 2, 158)))
	var chance := 0.60 * minf(likes, 1.0) * lerpf(0.08, 1.0, cloud)
	return 0 if r > chance else (2 if r < chance * 0.22 else 1)


func step(delta: float) -> void:
	if not wanted():
		return
	_time += delta
	here = move_toward(here, _goal, delta * TURN)
	_wait -= delta
	var dark := float(view.clock.now.get("sky", Vector3.ONE).y) < DARK
	if _wait <= 0.0 or dark != _dark:
		_dark = dark
		_wait = LOOK
		_look_round()
	for c: Vector2i in _lamps:  # (the light swells and sinks)
		view.grid.burn(_lamps[c], 0.85 + 0.15 * sin(_time * 0.9 + LampKeeper.dice_of(c) * TAU))


func _look_round() -> void:
	var gen := world.generator
	var outside := not hero.in_dungeon() and view.house_at(hero.cell) == null
	_goal = country(gen, hero.cell) if outside else 0.0
	if _time < 1.0:
		here = _goal
	var near: Array = []
	if outside and _dark and Quality3D.step > 0:
		var far := int(cfg().reach)
		for y in range(-far, far + 1):
			for x in range(-far, far + 1):
				var c := hero.cell + Vector2i(x, y)
				var many := flies_at(gen, c)
				if many > 0 and TerrainArt.town_at(gen, c) == null:
					near.append([Vector2(x, y).length_squared(), c, many])
		near.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var kept := {}
	var mm := _flies.multimesh
	var n := 0
	for s: Array in near:
		var c: Vector2i = s[1]
		for i in int(s[2]):
			if n >= mm.instance_count:
				break
			var off := Vector2(gen.cell_random(c, 161 + i * 8), gen.cell_random(c, 162 + i * 8))
			var at := Iso3D.place(c, 0.0) + Vector3(off.x - 0.5, 0.0, off.y - 0.5)
			at.y = view.foot_at(Vector2(c) + off)
			mm.set_instance_transform(n, Transform3D(Basis.IDENTITY, at))
			mm.set_instance_custom_data(n, Color(gen.cell_random(c, 163 + i * 8), gen.cell_random(c, 164 + i * 8), gen.cell_random(c, 165 + i * 8), gen.cell_random(c, 166 + i * 8)))
			n += 1
			if i > 0 or kept.size() >= int(cfg().lights) or gen.cell_random(c, 159) > 0.14:
				continue
			if _lamps.has(c):
				kept[c] = _lamps[c]
				view.grid.move(_lamps[c], Vector2(at.x, at.z))
			else:
				kept[c] = view.grid.add(Vector2(at.x, at.z), Color(cfg().glow[0], cfg().glow[1], cfg().glow[2]) * lerpf(0.5, 1.1, off.x), float(cfg().wide) * lerpf(0.6, 1.2, off.y), 0.9, 1.2)
	for c: Vector2i in _lamps:
		if not kept.has(c):
			view.grid.remove(_lamps[c])
	_lamps = kept
	mm.visible_instance_count = n
	_flies.visible = n > 0
	_flies.custom_aabb = AABB(view.place_of(hero) - Vector3(40.0, 10.0, 40.0), Vector3(80.0, 30.0, 80.0))


func shift(_by: Vector3) -> void:
	_wait = 0.0  # (all places are set anew)
