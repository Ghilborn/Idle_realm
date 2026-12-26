class_name PoiLayer
extends WorldLayer3D
## Reusable 3D POI Layer (S5-15 Graveyards, extensible for S5-16 POIs).
##
## Listens to WorldMap / PoiManager `place` items (`wants("place")`) and builds rich outdoor 3D landmarks:
## - S5-15 Graveyards (`type == "cemetery"`):
##   * Hero sunken bevelled-stone arched crypt entrance (`gy_crypt_entrance`) pouring warm orange dungeon glow
##     up weathered steps + rank-1 warm orange LightGrid pool + rising embers!
##   * Owner's finished TRELLIS models first (`st_mausoleum`, `st_tomb_round`, `st_tomb_cross`, `st_fence_iron`,
##     `st_fence_iron_gate`, `st_cage`, `st_brazier`, `st_standing_stone`, `st_statue_knight`, `st_statue_scholar`).
##   * Sculpted Cycles-AO-baked graveyard pieces (`gy_open_grave`, `gy_dead_tree_a/b`, `gy_wood_cross_a/b`,
##     `gy_stone_pier`, `gy_lantern_post`, `gy_candles`, `gy_crow` with live head-bob animation!).
##   * Always-present drifting low ground mist layer + angled blue moon shafts at night!
##   * Full smooth + `--voxel=0.0625` support across day, dusk, and midnight (`w3_sky`, `w3_sun`, `w3_grid`).

const PIECE_DIR := "res://assets/world3d/pieces/"

const GY_SCULPT_PIECES := [
	"gy_crypt_entrance", "gy_open_grave", "gy_dead_tree_a", "gy_dead_tree_b",
	"gy_wood_cross_a", "gy_wood_cross_b", "gy_stone_pier", "gy_lantern_post",
	"gy_candles", "gy_crow", "cr_sarcophagus", "cr_rubble", "cr_bones",
]
const GY_OWNER_OUT := [
	"st_tomb_round", "st_tomb_cross", "st_fence_iron", "st_fence_iron_gate", "st_cage", "st_street_light",
]
const GY_OWNER_BIG := [
	"st_mausoleum",
]
const GY_OWNER_LIB := [
	"st_brazier", "st_standing_stone", "st_statue_knight", "st_statue_scholar",
]

## Outdoor-lit shader for sculpted S5-15 pieces (matches SkyClock day/dusk/night + moonlight desat + LightGrid + --voxel!)
const OUTDOOR_PROP_SHADER := """
shader_type spatial;
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D stone_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D stone_nrm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float orange_boost = 1.95;
uniform float tex_scale = 1.35;
uniform float is_paving = 0.0;

varying vec3 world_pos;
varying vec3 world_nrm;
varying vec4 v_col;

float hash31(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_col = COLOR;
}

void fragment() {
	vec3 at = world_pos;
	vec3 wn = normalize(world_nrm);
	float block = 1.0;
	if (w3_voxel > 0.0) {
		vec3 cell = floor((world_pos - wn * w3_voxel * 0.35) / w3_voxel);
		vec3 d = (cell + 0.5) * w3_voxel - world_pos;
		d -= wn * dot(d, wn);
		at += d;
		block = 0.88 + 0.24 * hash31(cell);
	}
	vec3 w = pow(abs(wn), vec3(4.0));
	w /= max(w.x + w.y + w.z, 1e-4);
	vec3 sa = texture(stone_alb, at.zy * tex_scale).rgb * w.x
		+ texture(stone_alb, at.xz * tex_scale).rgb * w.y
		+ texture(stone_alb, at.xy * tex_scale).rgb * w.z;
	vec4 sn = texture(stone_nrm, at.zy * tex_scale) * w.x
		+ texture(stone_nrm, at.xz * tex_scale) * w.y
		+ texture(stone_nrm, at.xy * tex_scale) * w.z;
	float grain = mix(0.78, 1.24, dot(sa, vec3(0.333)));
	vec3 alb = mix(v_col.rgb * grain, sa * 0.72, is_paving) * block;
	float tag = v_col.a;

	vec3 sky_eff = max(w3_sky, vec3(0.035, 0.055, 0.095));
	vec3 lit = sky_eff * (0.62 + 0.36 * wn.y)
		+ w3_sun * (0.12 + (1.0 - w3_live_sun) * max(dot(wn, -w3_sun_dir), 0.0));
	lit *= mix(0.68, 1.0, sn.a);

	vec2 g = (at.xz + wn.xz * 0.35 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
	vec3 lamp_raw = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * ge.x * ge.y;
	lamp_raw *= 1.0 - 0.80 * smoothstep(0.32, 0.52, w3_sky.g);
	// Soft filmic compression prevents blown-out white glare on flagstone courtyard!
	vec3 lamp = lamp_raw / (vec3(1.0) + lamp_raw * 0.34);

	const vec3 GREY = vec3(0.30, 0.55, 0.15);
	float dark = smoothstep(0.34, 0.16, w3_sky.g) * 0.72;
	dark *= dot(lit, GREY) / (dot(lit, GREY) + 1.6 * dot(lamp, GREY) + 0.02);
	alb = mix(alb, dot(alb, GREY) * vec3(0.66, 0.90, 1.32), dark);
	lit += lamp;

	vec3 self_glow = vec3(0.0);
	float rough = 0.88;
	if (tag >= 0.75) {
		float night_boost = mix(0.68, 1.05, smoothstep(0.45, 0.12, w3_sky.g));
		self_glow = v_col.rgb * orange_boost * night_boost;
		rough = 0.25;
	} else if (tag >= 0.35) {
		rough = 0.50;
	}

	ALBEDO = alb;
	ROUGHNESS = rough;
	SPECULAR = 0.22;
	EMISSION = alb * lit + self_glow;
}

void light() {
	vec3 c = ATTENUATION * LIGHT_COLOR / PI;
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * c;
}
"""

## Weathered graveyard earth/mud/fallen-leaf & mossy stone turf dressing inside perimeter fence (feathered edge!)
const YARD_GROUND_SHADER := """
shader_type spatial;
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_back;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D soil_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil_nrm : filter_linear_mipmap_anisotropic, repeat_enable;

varying vec3 wp;
varying vec2 uv0;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}
float n2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x),
	           mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}
float fbm(vec2 p) {
	return n2(p) * 0.55 + n2(p * 2.15 + 7.1) * 0.30 + n2(p * 4.4 - 3.3) * 0.15;
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	uv0 = UV;
}

void fragment() {
	vec3 at = wp;
	float blk = 1.0;
	if (w3_voxel > 0.0) {
		vec2 c = floor(wp.xz / w3_voxel);
		at.xz = (c + 0.5) * w3_voxel;
		blk = 0.88 + 0.24 * h21(c);
	}
	vec2 d = (uv0 - 0.5) * 2.0;
	float rim = smoothstep(1.0, 0.72, max(abs(d.x), abs(d.y)));
	vec3 sa = texture(soil_alb, at.xz * 0.62).rgb;
	vec3 sa2 = texture(soil_alb, at.xz * 1.45 + vec2(3.7, 1.9)).rgb;
	vec4 sn = texture(soil_nrm, at.xz * 0.62);
	float m = fbm(at.xz * 0.42);
	float leaf_m = smoothstep(0.62, 0.82, fbm(at.xz * 1.95 + 11.4));
	float pebble = smoothstep(0.64, 0.88, sa2.r);

	vec3 moss_c = vec3(0.15, 0.20, 0.13) * (0.75 + 0.55 * sa.g);
	vec3 mud_c = vec3(0.20, 0.15, 0.11) * (0.75 + 0.85 * sa);
	vec3 leaf_c = vec3(0.32, 0.20, 0.10) * (0.8 + 0.4 * sa2.r);
	vec3 alb = mix(moss_c, mud_c, smoothstep(0.28, 0.72, m));
	alb = mix(alb, leaf_c, leaf_m * 0.52);
	alb = mix(alb, vec3(0.32, 0.33, 0.35), pebble * 0.22);
	alb *= blk;

	vec3 sky_eff = max(w3_sky, vec3(0.035, 0.055, 0.095));
	vec3 lit = sky_eff * 0.92 + w3_sun * (0.14 + (1.0 - w3_live_sun) * max(-w3_sun_dir.y, 0.0));
	lit *= mix(0.68, 1.0, sn.a);

	vec2 g = (at.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
	vec3 lamp_raw = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * ge.x * ge.y;
	lamp_raw *= 1.0 - 0.80 * smoothstep(0.32, 0.52, w3_sky.g);
	vec3 lamp = lamp_raw / (vec3(1.0) + lamp_raw * 0.34);

	const vec3 GREY = vec3(0.30, 0.55, 0.15);
	float dark = smoothstep(0.34, 0.16, w3_sky.g) * 0.72;
	dark *= dot(lit, GREY) / (dot(lit, GREY) + 1.6 * dot(lamp, GREY) + 0.02);
	alb = mix(alb, dot(alb, GREY) * vec3(0.62, 0.88, 1.36), dark);
	lit += lamp;

	ALBEDO = alb;
	ROUGHNESS = 0.90;
	SPECULAR = 0.14;
	EMISSION = alb * lit;
	ALPHA = clamp(rim * 0.94, 0.0, 1.0);
}
"""

## Drifting low graveyard ground mist shader (organic low curling tendrils hugging turf; parts around warm crypt glow!)
const MIST_SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

global uniform vec3 w3_sky;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform float mist_time = 0.0;
uniform float mist_strength = 0.28;
uniform vec2 clear_center = vec2(0.0, -3.0);

varying vec3 wp;
varying vec2 uv0;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}
float n2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x),
	           mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}
float fbm(vec2 p) {
	return n2(p) * 0.55 + n2(p * 2.1 + 7.3) * 0.30 + n2(p * 4.3 - 3.1) * 0.15;
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	uv0 = UV;
}

void fragment() {
	vec2 d = (uv0 - 0.5) * 2.0;
	float edge = smoothstep(1.0, 0.38, length(d));
	float w1 = fbm(wp.xz * 0.32 + vec2(mist_time * 0.10, -mist_time * 0.06));
	float w2 = fbm(wp.xz * 0.68 + vec2(-mist_time * 0.07, mist_time * 0.08) + 11.4);
	float wisps = smoothstep(0.46, 0.86, w1 * 0.62 + w2 * 0.38);
	// Warmth of the crypt entrance parts the cold mist right over the flagstone steps!
	float crypt_clear = smoothstep(1.4, 4.2, length(wp.xz - clear_center));

	float night = smoothstep(0.42, 0.14, w3_sky.g);
	vec2 g = (wp.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
	vec3 lamp = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * ge.x * ge.y;

	vec3 cool_mist = mix(vec3(0.56, 0.62, 0.68), vec3(0.18, 0.32, 0.54), night);
	vec3 col = cool_mist + lamp * vec3(0.28, 0.15, 0.05) * (0.25 + 0.55 * night);
	float alpha = edge * wisps * mix(0.32, 1.0, crypt_clear) * mist_strength * mix(0.22, 1.0, night);
	ALBEDO = col;
	ALPHA = clamp(alpha, 0.0, 0.44);
}
"""

## Angled translucent cool-blue moon shaft shader (soft feathered edges, visible dusk through midnight!)
const MOON_SHAFT_SHADER := """
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled;

global uniform vec3 w3_sky;

varying vec2 uv0;

void vertex() {
	uv0 = UV;
}

void fragment() {
	float night = smoothstep(0.32, 0.10, w3_sky.g);
	float hx = pow(max(sin(uv0.x * 3.14159), 0.0), 2.6);
	float vy = smoothstep(0.0, 0.38, uv0.y) * smoothstep(1.0, 0.22, uv0.y);
	float beam = hx * vy;
	ALBEDO = vec3(0.14, 0.28, 0.58) * beam * night * 0.24;
	ALPHA = clamp(beam * night * 0.24, 0.0, 0.26);
}
"""

static var _prop_mat: ShaderMaterial
static var _paving_mat: ShaderMaterial
static var _yard_mat: ShaderMaterial
static var _mist_mat: ShaderMaterial
static var _shaft_mat: ShaderMaterial
static var _owner_out_mat: ShaderMaterial
static var _owner_big_mat: ShaderMaterial
static var _owner_lib_mat: ShaderMaterial
static var _piece_meshes: Dictionary = {}
static var _piece_tris: Dictionary = {}

var _entries: Dictionary = {}  # item_id -> {node, lamps, crows}
var _anim_t := 0.0


static func ensure_piece_meshes() -> Dictionary:
	if not _piece_meshes.is_empty():
		return _piece_meshes
	var all_ids: Array[String] = []
	for arr: Array in [GY_SCULPT_PIECES, GY_OWNER_OUT, GY_OWNER_BIG, GY_OWNER_LIB]:
		for id: String in arr:
			all_ids.append(id)
	for id in all_ids:
		var path := PIECE_DIR + id + ".glb"
		if not ResourceLoader.exists(path):
			continue
		var res := load(path)
		if res is PackedScene:
			var r := (res as PackedScene).instantiate()
			var ms := r.find_children("*", "MeshInstance3D", true, false)
			if not ms.is_empty():
				var m: Mesh = (ms[0] as MeshInstance3D).mesh
				if m != null:
					_piece_meshes[id] = m
					var tc := 0
					for s in m.get_surface_count():
						var a := m.surface_get_arrays(s)
						var idx: Variant = a[Mesh.ARRAY_INDEX]
						if idx is PackedInt32Array and not (idx as PackedInt32Array).is_empty():
							tc += (idx as PackedInt32Array).size() / 3
						else:
							var vs: Variant = a[Mesh.ARRAY_VERTEX]
							if vs is PackedVector3Array:
								tc += (vs as PackedVector3Array).size() / 3
					_piece_tris[id] = tc
			r.free()
	return _piece_meshes


static func prop_material() -> ShaderMaterial:
	if _prop_mat != null:
		return _prop_mat
	var sh := Shader.new()
	sh.code = OUTDOOR_PROP_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	if ResourceLoader.exists(PIECE_DIR + "cr_stone_albedo.png"):
		m.set_shader_parameter("stone_alb", load(PIECE_DIR + "cr_stone_albedo.png"))
	if ResourceLoader.exists(PIECE_DIR + "cr_stone_nrm.png"):
		m.set_shader_parameter("stone_nrm", load(PIECE_DIR + "cr_stone_nrm.png"))
	_prop_mat = m
	return m


static func paving_material() -> ShaderMaterial:
	if _paving_mat != null:
		return _paving_mat
	var m := prop_material().duplicate() as ShaderMaterial
	if ResourceLoader.exists(PIECE_DIR + "cr_floor_albedo.png"):
		m.set_shader_parameter("stone_alb", load(PIECE_DIR + "cr_floor_albedo.png"))
	if ResourceLoader.exists(PIECE_DIR + "cr_floor_nrm.png"):
		m.set_shader_parameter("stone_nrm", load(PIECE_DIR + "cr_floor_nrm.png"))
	m.set_shader_parameter("tex_scale", 0.55)
	m.set_shader_parameter("is_paving", 1.0)
	_paving_mat = m
	return m


static func yard_material() -> ShaderMaterial:
	if _yard_mat != null:
		return _yard_mat
	var sh := Shader.new()
	sh.code = YARD_GROUND_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	if ResourceLoader.exists(PIECE_DIR + "mi_cave_floor_albedo.png"):
		m.set_shader_parameter("soil_alb", load(PIECE_DIR + "mi_cave_floor_albedo.png"))
	if ResourceLoader.exists(PIECE_DIR + "mi_cave_floor_nrm.png"):
		m.set_shader_parameter("soil_nrm", load(PIECE_DIR + "mi_cave_floor_nrm.png"))
	_yard_mat = m
	return m


static func mist_material() -> ShaderMaterial:
	if _mist_mat != null:
		return _mist_mat
	var sh := Shader.new()
	sh.code = MIST_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	_mist_mat = m
	return m


static func shaft_material() -> ShaderMaterial:
	if _shaft_mat != null:
		return _shaft_mat
	var sh := Shader.new()
	sh.code = MOON_SHAFT_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	_shaft_mat = m
	return m


static func owner_material_for(pid: String) -> Material:
	if pid in GY_OWNER_BIG:
		if _owner_big_mat == null:
			_owner_big_mat = SetLibrary.set_material("models_big")
			_owner_big_mat.set_shader_parameter("stored", false)
			_owner_big_mat.set_shader_parameter("painted", 1.0)
		return _owner_big_mat
	if pid in GY_OWNER_OUT:
		if _owner_out_mat == null:
			_owner_out_mat = SetLibrary.set_material("models_out")
			_owner_out_mat.set_shader_parameter("stored", false)
			_owner_out_mat.set_shader_parameter("painted", 1.0)
		return _owner_out_mat
	if pid in GY_OWNER_LIB:
		if _owner_lib_mat == null:
			_owner_lib_mat = SetLibrary.set_material("library")
			_owner_lib_mat.set_shader_parameter("stored", false)
			_owner_lib_mat.set_shader_parameter("painted", 1.0)
		return _owner_lib_mat
	return prop_material()


# --- WorldLayer3D lifecycle --------------------------------------------------------------------------------------------

func setup(the_view: World3DView) -> void:
	super(the_view)
	ensure_piece_meshes()


func wants(kind: String) -> bool:
	return kind == "place"


func add_item(item: Dictionary) -> Variant:
	var data: Dictionary = item.get("data", {})
	var ptype := String(data.get("type", ""))
	if ptype != "cemetery":
		return null
	var origin_cell: Vector2i = data.get("center", item.get("cell", Vector2i.ZERO))
	var elev_fn := func(c: Vector2) -> float:
		if view != null and view.ground != null:
			return view.ground.height_at(c)
		return 0.0
	var built := build_cemetery_node(data, origin_cell, elev_fn)
	if built.node == null:
		return null
	var root: Node3D = built.node
	root.name = "CemeteryPOI_%d_%d" % [origin_cell.x, origin_cell.y]
	root.position = Iso3D.at(origin_cell, 0.0)
	add_child(root)

	# Register warm orange crypt entrance glow + gravedigger's lantern + braziers into LightGrid!
	var lamp_ids: Array[int] = []
	if view != null and view.grid != null:
		for l: Dictionary in built.lamps:
			var id := view.grid.add(l["at"] as Vector2, l["color"] as Color, float(l["reach"]), float(l["flame"]))
			lamp_ids.append(id)

	var key := hash([origin_cell, ptype])
	_entries[key] = {"node": root, "lamps": lamp_ids, "crows": built.crows}
	return key


func drop_item(_item: Dictionary, made: Variant) -> void:
	if made == null or not _entries.has(made):
		return
	var e: Dictionary = _entries[made]
	if is_instance_valid(e.node):
		(e.node as Node3D).queue_free()
	if view != null and view.grid != null:
		for lid: int in e.lamps:
			view.grid.remove(lid)
	_entries.erase(made)


func step(delta: float) -> void:
	_anim_t += delta
	mist_material().set_shader_parameter("mist_time", _anim_t)
	for e: Dictionary in _entries.values():
		var crows: Array = e.get("crows", [])
		for ci in crows.size():
			var cr: Dictionary = crows[ci]
			var n: Node3D = cr.node
			if is_instance_valid(n):
				var ph := _anim_t * 1.4 + float(cr.phase)
				n.rotation.y = float(cr.base_yaw) + sin(ph * 0.7) * 0.35
				n.rotation.x = sin(ph * 2.1) * 0.08


# --- Pure-data Cemetery Builder (reusable by PoiLayer in-game & sample/test scripts!) ----------------------------------

static func build_cemetery_node(poi: Dictionary, origin_cell: Vector2i, elev_fn: Callable = Callable()) -> Dictionary:
	var kit: Dictionary = poi.get("cemetery_kit", {})
	if kit.is_empty():
		return {"node": null, "tris": 0, "draw_calls": 0, "lamps": [], "crows": []}

	var root := Node3D.new()
	var instances: Dictionary = {}
	var lamps: Array[Dictionary] = []
	var crows: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var total_tris := 0
	var draw_calls := 0

	var get_y := func(wx: float, wz: float) -> float:
		return float(elev_fn.call(Vector2(wx, wz))) if elev_fn.is_valid() else 0.0

	var seed_val := hash([origin_cell.x, origin_cell.y, "graveyard3d"])
	var radius: int = int(poi.get("radius", 8))

	# 0. Weathered dark earth, muddy ruts, mossy turf & fallen autumn leaves inside the cemetery yard
	var yard_span := float(radius * 2 + 2)
	var yard_plane := PlaneMesh.new()
	yard_plane.size = Vector2(yard_span, yard_span)
	var yard_mi := MeshInstance3D.new()
	yard_mi.name = "GraveyardGround"
	yard_mi.mesh = yard_plane
	yard_mi.material_override = yard_material()
	yard_mi.position = Vector3(0.5, _elev(elev_fn, float(origin_cell.x), float(origin_cell.y)) + 0.012, 0.5)
	yard_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(yard_mi)
	total_tris += 2
	draw_calls += 1

	# 1. Weathered mossy flagstone courtyard & avenue mesh (`paved_cells`)
	var paved: Array = kit.get("paved_cells", [])
	if not paved.is_empty():
		var verts := PackedVector3Array()
		var norms := PackedVector3Array()
		var colors := PackedColorArray()
		var uvs := PackedVector2Array()
		var indices := PackedInt32Array()
		for c_v: Variant in paved:
			var c: Vector2i = c_v as Vector2i
			var lx := float(c.x - origin_cell.x)
			var lz := float(c.y - origin_cell.y)
			var y0: float = _elev(elev_fn, float(c.x) + 0.5, float(c.y) + 0.5) + 0.025
			var bi := verts.size()
			verts.append_array([
				Vector3(lx, y0, lz), Vector3(lx + 1.0, y0, lz),
				Vector3(lx + 1.0, y0, lz + 1.0), Vector3(lx, y0, lz + 1.0),
			])
			var dice := posmod(hash([seed_val, c]), 100)
			var tone := 0.30 + float(dice) * 0.0012
			var col := Color(tone, tone * 1.02, tone * 1.06, 0.18)
			for _k in 4:
				norms.append(Vector3.UP)
				colors.append(col)
			uvs.append_array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
			indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = verts
		arrays[Mesh.ARRAY_NORMAL] = norms
		arrays[Mesh.ARRAY_COLOR] = colors
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_INDEX] = indices
		var pm := ArrayMesh.new()
		pm.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var pmi := MeshInstance3D.new()
		pmi.name = "FlagstoneAvenue"
		pmi.mesh = pm
		pmi.material_override = paving_material()
		pmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(pmi)
		total_tris += indices.size() / 3
		draw_calls += 1

	# 2. HERO SHOWSTOPPER: Sunken stone-arched crypt entrance pouring rich WARM ORANGE DUNGEON GLOW up steps!
	var maus: Dictionary = kit.get("mausoleum", {})
	var crypt_clear_xz := Vector2(0.5, -2.5)
	if not maus.is_empty():
		var mu := float(maus["center_u"]) - float(origin_cell.x) + 0.5
		var mv := float(maus["center_v"]) - float(origin_cell.y) + 0.5
		var my := _elev(elev_fn, float(maus["center_u"]) + 0.5, float(maus["center_v"]) + 0.5)
		crypt_clear_xz = Vector2(mu, mv + 1.0)
		_add_inst(instances, "gy_crypt_entrance", Vector3(mu, my, mv), 0.0, Vector3(1.10, 1.10, 1.10))
		# Rank-1 winning warm orange dungeon glow pouring straight up the sunken crypt mouth onto the weathered steps!
		var glow_w := Vector2(float(maus["center_u"]) + 0.5, float(maus["center_v"]) + 1.15)
		lamps.append({"at": glow_w, "color": Color(4.8, 1.55, 0.20), "reach": 5.6, "flame": 1.65})
		# Warm embers drifting out of the glowing dungeon stairwell!
		flames.append({"kind": "embers", "pos": Vector3(mu, my + 0.42, mv + 0.55), "power": 0.92})

	# 3. Family Mausoleums (Owner's finished TRELLIS st_mausoleum!)
	for fm: Dictionary in kit.get("mausoleums", []):
		var fu := float(fm["u"]) - float(origin_cell.x) + 0.5
		var fv := float(fm["v"]) - float(origin_cell.y) + 0.5
		var fy := _elev(elev_fn, float(fm["u"]) + 0.5, float(fm["v"]) + 0.5)
		var fkind := String(fm.get("kind", "mausoleum_small_L"))
		var yaw := PI * 0.5 if fkind.ends_with("_R") else 0.0
		_add_inst(instances, "st_mausoleum", Vector3(fu, fy, fv), yaw, Vector3(0.68, 0.68, 0.68))

	# 4. South Wrought-Iron Archway Gate (Owner's TRELLIS st_fence_iron_gate + flanking stone piers!)
	var gate: Dictionary = kit.get("gate", {})
	if not gate.is_empty():
		var gc: Vector2i = gate["cell"]
		var gu := float(gc.x - origin_cell.x) + 0.5
		var gv := float(gc.y - origin_cell.y) + 0.5
		var gy := _elev(elev_fn, float(gc.x) + 0.5, float(gc.y) + 0.5)
		_add_inst(instances, "st_fence_iron_gate", Vector3(gu, gy, gv), 0.0, Vector3(1.12, 1.05, 1.05))
		_add_inst(instances, "gy_stone_pier", Vector3(gu - 1.55, gy, gv), 0.0, Vector3(1.05, 1.08, 1.05))
		_add_inst(instances, "gy_stone_pier", Vector3(gu + 1.55, gy, gv), 0.0, Vector3(1.05, 1.08, 1.05))

	# 5. Perimeter Wrought-Iron Fences (Owner's TRELLIS st_fence_iron) & Chunky Bevelled Stone Piers (`gy_stone_pier`)
	var crow_spots: Array[Dictionary] = []
	for f: Dictionary in kit.get("fences", []):
		var fc: Vector2i = f["cell"]
		var fkind := String(f["kind"])
		var fu := float(fc.x - origin_cell.x) + 0.5
		var fv := float(fc.y - origin_cell.y) + 0.5
		var fy := _elev(elev_fn, float(fc.x) + 0.5, float(fc.y) + 0.5)
		if fkind == "iron_fence_post":
			_add_inst(instances, "gy_stone_pier", Vector3(fu, fy, fv), 0.0, Vector3(0.92, 0.96, 0.92))
			if posmod(hash([seed_val, fc]), 4) == 0:
				crow_spots.append({"pos": Vector3(fu, fy + 1.66, fv), "yaw": float(posmod(hash([fc]), 12)) * 0.52})
		elif fkind == "iron_fence_L":
			_add_inst(instances, "st_fence_iron", Vector3(fu, fy, fv), 0.0, Vector3(0.52, 0.80, 0.85))
		elif fkind == "iron_fence_R":
			_add_inst(instances, "st_fence_iron", Vector3(fu, fy, fv), PI * 0.5, Vector3(0.52, 0.80, 0.85))

	# 6. Varied Gothic Graves: owner TRELLIS st_tomb_round & st_tomb_cross + crooked gy_wood_cross_a/b + gy_open_grave!
	var open_graves_placed := 0
	for g: Dictionary in kit.get("graves", []):
		var gc: Vector2i = g["cell"]
		var gu := float(gc.x - origin_cell.x) + 0.5
		var gv := float(gc.y - origin_cell.y) + 0.5
		var gy := _elev(elev_fn, float(gc.x) + 0.5, float(gc.y) + 0.5)
		var dice := hash([seed_val, gc, "gv"])
		var v := int(g.get("variant", 1))
		var tilt_yaw := (float(posmod(dice, 100)) / 100.0 - 0.5) * 0.28
		if open_graves_placed < 2 and posmod(dice / 7, 11) == 0:
			_add_inst(instances, "gy_open_grave", Vector3(gu, gy, gv), tilt_yaw * 0.4, Vector3(0.76, 0.78, 0.76))
			open_graves_placed += 1
		elif v == 1:
			_add_inst(instances, "st_tomb_round", Vector3(gu, gy, gv), tilt_yaw, Vector3(0.76, 0.78, 0.76))
		elif v == 2:
			_add_inst(instances, "st_tomb_cross", Vector3(gu, gy, gv), tilt_yaw, Vector3(0.74, 0.74, 0.74))
		elif v == 3:
			_add_inst(instances, "gy_wood_cross_a" if posmod(dice, 2) == 0 else "gy_wood_cross_b",
				Vector3(gu, gy, gv), tilt_yaw, Vector3(0.86, 0.86, 0.86))
		else:
			_add_inst(instances, "st_tomb_round" if posmod(dice, 2) == 0 else "st_tomb_cross",
				Vector3(gu, gy, gv), tilt_yaw, Vector3(0.68, 0.72, 0.68))
		if posmod(dice / 13, 6) == 0:
			_add_inst(instances, "gy_candles", Vector3(gu + 0.24, gy + 0.01, gv + 0.30), float(posmod(dice, 6)), Vector3.ONE)

	# 7. Gnarled Leafless Dead Trees (`gy_dead_tree_a/b`), Standing Stones, Sarcophagi, Iron Cage & Guardian Statue
	for t: Dictionary in kit.get("trees", []):
		var tc: Vector2i = t["cell"]
		var tu := float(tc.x - origin_cell.x) + 0.5
		var tv := float(tc.y - origin_cell.y) + 0.5
		var ty := _elev(elev_fn, float(tc.x) + 0.5, float(tc.y) + 0.5)
		var pid := "gy_dead_tree_a" if String(t.get("kind", "")).ends_with("1") else "gy_dead_tree_b"
		var sc := 0.92 + float(posmod(hash([seed_val, tc]), 30)) * 0.01
		_add_inst(instances, pid, Vector3(tu, ty, tv), float(posmod(hash([tc]), 12)) * 0.52, Vector3(sc, sc, sc))
	for st: Dictionary in kit.get("standing_stones", []):
		var sc_c: Vector2i = st["cell"]
		var sy := _elev(elev_fn, float(sc_c.x) + 0.5, float(sc_c.y) + 0.5)
		_add_inst(instances, "st_standing_stone", Vector3(float(sc_c.x - origin_cell.x) + 0.5, sy, float(sc_c.y - origin_cell.y) + 0.5), 0.15, Vector3(0.82, 0.82, 0.82))
	for s: Dictionary in kit.get("sarcophagi", []):
		var sc_c: Vector2i = s["cell"]
		var sy := _elev(elev_fn, float(sc_c.x) + 0.5, float(sc_c.y) + 0.5)
		_add_inst(instances, "cr_sarcophagus", Vector3(float(sc_c.x - origin_cell.x) + 0.5, sy, float(sc_c.y - origin_cell.y) + 0.5), 0.0, Vector3(0.82, 0.82, 0.82))

	# Owner's weathered iron gibbet cage tucked in a quiet outer yard corner
	var cage_u := float(-radius + 2) + 0.5
	var cage_v := float(radius - 2) + 0.5
	_add_inst(instances, "st_cage", Vector3(cage_u, _elev(elev_fn, float(origin_cell.x) + cage_u, float(origin_cell.y) + cage_v), cage_v), 0.35, Vector3(0.74, 0.74, 0.74))

	# 8. Yard Braziers & Gravedigger's Warm Iron Lantern Posts (secondary soft pools so crypt entrance wins!)
	for br: Dictionary in kit.get("braziers", []):
		var bc: Vector2i = br["cell"]
		var bu := float(bc.x - origin_cell.x) + 0.5
		var bv := float(bc.y - origin_cell.y) + 0.5
		var by := _elev(elev_fn, float(bc.x) + 0.5, float(bc.y) + 0.5)
		_add_inst(instances, "st_brazier", Vector3(bu, by, bv), 0.0, Vector3(0.88, 0.88, 0.88))
		flames.append({"kind": "flame", "pos": Vector3(bu, by + 0.74, bv), "power": 0.44})
		lamps.append({"at": Vector2(bc) + Vector2(0.5, 0.5), "color": Color(2.4, 1.05, 0.25), "reach": 3.8, "flame": 1.15})

	for lp: Dictionary in kit.get("lanterns", []):
		var lc: Vector2i = lp["cell"]
		var lu := float(lc.x - origin_cell.x) + 0.5
		var lv := float(lc.y - origin_cell.y) + 0.5
		var ly := _elev(elev_fn, float(lc.x) + 0.5, float(lc.y) + 0.5)
		_add_inst(instances, "gy_lantern_post", Vector3(lu, ly, lv), 0.25, Vector3(0.95, 0.95, 0.95))
		lamps.append({"at": Vector2(lc) + Vector2(0.5, 0.5), "color": Color(3.2, 1.55, 0.42), "reach": 4.4, "flame": 1.10})

	for cl: Dictionary in kit.get("clutter", []):
		var cc: Vector2i = cl["cell"]
		var ckind := String(cl["kind"])
		var pid := "cr_bones" if ckind.begins_with("bones") else "cr_rubble"
		var cy := _elev(elev_fn, float(cc.x) + 0.5, float(cc.y) + 0.5)
		_add_inst(instances, pid, Vector3(float(cc.x - origin_cell.x) + 0.5, cy + 0.01, float(cc.y - origin_cell.y) + 0.5), float(posmod(hash([cc]), 12)) * 0.5, Vector3(0.82, 0.82, 0.82))

	# 9. Instantiate pooled MultiMeshes
	var meshes := ensure_piece_meshes()
	for pid: String in instances:
		var xfs: Array = instances[pid]
		if xfs.is_empty() or not meshes.has(pid):
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = meshes[pid]
		mm.instance_count = xfs.size()
		for i in xfs.size():
			mm.set_instance_transform(i, xfs[i] as Transform3D)
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "MM_" + pid
		mmi.multimesh = mm
		mmi.material_override = owner_material_for(pid)
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mmi)
		total_tris += int(_piece_tris.get(pid, 0)) * xfs.size()
		draw_calls += 1

	# 10. Animated perched crows (GUIDE 6.1 #7: something moves!)
	if meshes.has("gy_crow"):
		for ci in mini(4, crow_spots.size()):
			var sp: Dictionary = crow_spots[ci]
			var cmi := MeshInstance3D.new()
			cmi.name = "Crow_%d" % ci
			cmi.mesh = meshes["gy_crow"]
			cmi.material_override = prop_material()
			cmi.position = sp["pos"] as Vector3
			cmi.rotation.y = float(sp["yaw"])
			cmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(cmi)
			crows.append({"node": cmi, "base_yaw": float(sp["yaw"]), "phase": float(ci) * 1.7})
			total_tris += int(_piece_tris.get("gy_crow", 0))
			draw_calls += 1

	# 11. Live Fx3D flames & warm rising crypt embers
	for fl: Dictionary in flames:
		var fn := Fx3D.make(String(fl["kind"]), fl["pos"] as Vector3, float(fl["power"]))
		Fx3D.shine(fn, 1.0)
		root.add_child(fn)

	# 12. Always-on Low Drifting Ground Mist Ribbons (curls around outer graves & trees; parts over warm crypt steps!)
	var mist_span := float(radius * 2 + 4)
	mist_material().set_shader_parameter("clear_center", crypt_clear_xz)
	for mi_i in 2:
		var plane := PlaneMesh.new()
		plane.size = Vector2(mist_span, mist_span)
		var mnode := MeshInstance3D.new()
		mnode.name = "GroundMist_%d" % mi_i
		mnode.mesh = plane
		mnode.material_override = mist_material()
		mnode.position = Vector3(0.5, _elev(elev_fn, float(origin_cell.x), float(origin_cell.y)) + 0.07 + float(mi_i) * 0.09, 0.5)
		mnode.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mnode)
		draw_calls += 1

	# 13. Angled Volumetric Cool-Blue Moon Shafts at Night (stage_5.md step 2 — positioned over outer yard & trees!)
	var shaft_spots := [
		Vector2(-5.2, -3.8),
		Vector2(4.8, -3.2),
		Vector2(-3.6, 4.4),
	]
	for sh_i in shaft_spots.size():
		var qm := QuadMesh.new()
		qm.size = Vector2(3.8, 8.8)
		var sn := MeshInstance3D.new()
		sn.name = "MoonShaft_%d" % sh_i
		sn.mesh = qm
		sn.material_override = shaft_material()
		var sp: Vector2 = shaft_spots[sh_i]
		sn.position = Vector3(sp.x, _elev(elev_fn, float(origin_cell.x) + sp.x, float(origin_cell.y) + sp.y) + 2.9, sp.y)
		sn.rotation = Vector3(-0.34, PI * 0.25, -0.38)
		sn.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(sn)
		draw_calls += 1

	return {"node": root, "tris": total_tris, "draw_calls": draw_calls, "lamps": lamps, "crows": crows}


static func _elev(elev_fn: Callable, wx: float, wz: float) -> float:
	return float(elev_fn.call(Vector2(wx, wz))) if elev_fn.is_valid() else 0.0


static func _add_inst(instances: Dictionary, pid: String, pos: Vector3, yaw: float, scale_v: Vector3) -> void:
	if not instances.has(pid):
		instances[pid] = []
	var b := Basis(Vector3.UP, yaw).scaled(scale_v)
	(instances[pid] as Array).append(Transform3D(b, pos))
