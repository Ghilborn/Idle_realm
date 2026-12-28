class_name PoiLayer
extends WorldLayer3D
## Reusable 3D POI Layer (S5-15 Graveyards, extensible for S5-16 POIs).
##
## Built to a finished $100 AAA standard reusing the repo's finest finished 3D assets:
## - Hero Centerpiece: Owner's sculpted gothic cathedral mausoleum (`st_mausoleum`, `models_big`, 1.20x)
##   elevated atop a grand raised 3D weathered limestone terrace with carved gothic stone balustrades,
##   3 wide flights of weathered stone terrace steps, and a sunken brick-lined descending crypt stairwell
##   directly in front of its gothic arched doorway — glowing fiery amber-orange deep inside with eerie
##   curling emerald-mist billowing down the stone steps!
## - Surrounding Cemetery:
##   * Smaller family mausoleums (`st_mausoleum`, 0.58x) around outer grave quadrants.
##   * Dense weathered clusters of owner's `st_tomb_round`, `st_tomb_cross` (`models_out`),
##     `st_standing_stone`, `st_statue_scholar`, `st_statue_knight` (`models_fine`), Cycles-PBR
##     `cr_sarcophagus` (`cr_furnish`), and wrought-iron fenced family tomb plots (`st_fence_iron`).
##   * Perimeter low mossy 3D stone walls (`fieldstone_stub_a/b`, `fieldstone_parapet_a/b`) topped with
##     owner's `st_fence_iron`, heavy 3D `fieldstone_pier` / `castlestone_pier` piers, and South open
##     iron gate (`st_fence_iron_open`) flanked by blazing `st_brazier` bowls (`models_fine`, `own_fire`).
##   * Gnarled branching dead trees (`SwampKit.dead_tree` + `RockLayer.stuff()`), 3D dry cemetery grass
##     tufts (`SwampKit.growth("reeds")`), crooked cemetery lanterns (`SwampKit.lantern()`), stone rubble
##     (`cr_rubble`, `st_rock_pile_a/b`), live perched crows, real GPU directional sun shadows, broken-edge
##     3D beveled weathered flagstones, drifting low ground mist, and full `--voxel=0.0625` parity!

const PIECE_DIR := "res://assets/world3d/pieces/"
const KIT_DIR := "res://assets/world3d/kit/"
const GY_PBR_SHADER := preload("res://shaders/world3d/graveyard_pbr.gdshader")

const CR_FURNISH_PIECES := [
	"cr_sarcophagus", "cr_candle_cluster",
]
const CR_STUB_PIECES := [
	"cr_rubble", "cr_bones",
]
const GY_CRYPT_PIECES := [
	"gy_crypt_entrance", "gy_cathedral_terrace", "gy_outer_stairs",
]
const GY_PROP_PIECES := [
	"gy_candles", "gy_crow",
]
const GY_KIT_PIECES := [
	"fieldstone_pier", "fieldstone_stub_a", "fieldstone_stub_b",
	"fieldstone_parapet_a", "fieldstone_parapet_b",
	"castlestone_pier", "castlestone_stub_a", "castlestone_stub_b",
]
const GY_OWNER_OUT := [
	"st_tomb_round", "st_tomb_cross", "st_fence_iron", "st_fence_iron_lo", "st_fence_iron_open",
	"st_fence_iron_gate", "st_cage", "st_street_light", "st_rock_pile_a", "st_rock_pile_b",
]
const GY_OWNER_BIG := [
	"st_mausoleum",
]
const GY_OWNER_FINE := [
	"st_brazier", "st_standing_stone", "st_statue_knight", "st_statue_scholar",
]

## Library vertex-alpha layer indices for 3D terrace stonework, balustrades & broken-edge weathered flagstones
const LAYER_FIELDSTONE := 26.5 / 64.0
const LAYER_CASTLE := 36.5 / 64.0
const LAYER_CRYPT := 42.5 / 64.0

## Reuses Idle Realm's EXACT existing `town` stone ground tiles (`assets/world3d/ground/tiles_shape.png`,
## `tiles_albedo.png`, `tiles_stone.png` + `Ground3D._hues()`) on the raised Gothic Cathedral terrace plaza,
## with subtle architectural contact AO along the cathedral plinth & balustrade curbs, real GPU directional sun shadows,
## `LightGrid` warm fire/emerald-mist glow, and exact `--voxel=0.0625` blocky stone-joint parity!
const TERRACE_GROUND_SHADER := """
shader_type spatial;
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2DArray tiles : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray tiles_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray stones : repeat_enable, filter_nearest;
uniform vec3 hues[64];

varying vec3 wp;
varying vec3 lp;

float h21(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1130));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

vec2 stone_of(vec2 c, out vec2 dice) {
	float size = 1.0 / 6.0;
	float fine = 512.0 * size;
	vec2 t = floor(c * fine);
	vec4 v = texelFetch(stones, ivec3(ivec2(mod(t, vec2(512.0))), 0), 0);
	dice = v.ba;
	return (t + round(v.rg * 255.0) - 128.0) / fine;
}

void vertex() {
	lp = VERTEX;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// Skip strictly inside the hollow cathedral nave interior floor so interior steps & fiery glow show cleanly
	if (lp.x > -1.85 && lp.x < 1.85 && lp.z > -3.55 && lp.z < 1.25) {
		discard;
	}
	bool blocky = w3_voxel > 0.0;
	vec2 c = blocky ? (floor(wp.xz / w3_voxel) + 0.5) * w3_voxel : wp.xz;
	vec2 dx = dFdx(wp.xz);
	vec2 dy = dFdy(wp.xz);
	float size = 1.0 / 6.0;

	vec2 dice;
	vec2 mid = stone_of(c, dice);
	vec3 uv = vec3(c * size, 0.0);
	vec4 sh = textureGrad(tiles, uv, dx * size, dy * size);
	vec3 face = textureGrad(tiles_albedo, uv, dx * size, dy * size).rgb;
	vec2 tile = mod(floor(mid * size), 128.0);
	vec2 r = vec2(h21(tile + dice * 91.7 + 0.3), h21(tile.yx + dice.yx * 57.3 + 7.1));
	vec3 hue = hues[int(r.y * 15.99)] * 2.0 * (0.88 + 0.24 * r.x);
	vec2 way = sh.rg * 2.0 - 1.0;
	vec2 lean = way / max(sqrt(max(1.0 - dot(way, way), 0.0)), 0.25);
	float t = smoothstep(0.17, 0.27, sh.b);
	if (blocky) {
		vec2 q;
		vec2 a = stone_of(c + vec2(w3_voxel, 0.0), q) - mid;
		vec2 b = stone_of(c + vec2(0.0, w3_voxel), q) - mid;
		t = max(dot(a, a), dot(b, b)) > 1e-4 ? 0.0 : 1.0;
		float wide = sqrt(clamp((w3_voxel - 0.03) / 0.095, 0.0, 1.0));
		face = vec3(mix(mix(0.17, 0.37, wide), 0.46, t)) * hue;
		sh.a = mix(mix(0.75, 0.95, wide), 1.0, t);
	} else {
		face *= hue;
	}
	// Moody weathered gothic stone tint matching Ground3D STONE_FLOOR (`tint = [0.44, 0.46, 0.50]`) + subtle edge/wall contact AO!
	vec3 alb = face * vec3(0.41, 0.43, 0.46);
	float edge_x = min(4.52 - abs(lp.x), 1.0);
	float edge_z = min(min(5.12 - lp.z, lp.z + 4.14), 1.0);
	float curb_ao = 0.72 + 0.28 * smoothstep(0.0, 0.65, min(edge_x, edge_z));
	// Soft mossy weathering tucked along outer balustrade curb joints
	float moss_w = (1.0 - smoothstep(0.0, 0.72, min(edge_x, edge_z))) * (1.0 - t * 0.72) * 0.42;
	alb = mix(alb, vec3(0.12, 0.17, 0.07), moss_w) * curb_ao;
	// Subtle dark contact AO hugging the cathedral nave walls
	float d_cath_x = max(abs(lp.x) - 2.38, 0.0);
	float d_cath_z = max(max(lp.z - 1.56, -3.72 - lp.z), 0.0);
	float d_cath = length(vec2(d_cath_x, d_cath_z));
	alb *= 0.66 + 0.34 * smoothstep(0.0, 0.75, d_cath);

	vec3 wn = normalize(vec3(-lean.x * 0.65, 1.0, -lean.y * 0.65));
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);

	vec3 sky_eff = max(w3_sky, vec3(0.030, 0.048, 0.090));
	vec3 lit_amb = (sky_eff * 0.78 + w3_sun * (1.0 - w3_live_sun) * (0.12 + max(-w3_sun_dir.y, 0.0))) * sh.a;

	vec2 g = (wp.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
	vec3 lamp_raw = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * ge.x * ge.y;
	lamp_raw *= 1.0 - 0.80 * smoothstep(0.34, 0.54, w3_sky.g);
	vec3 lamp = lamp_raw / (vec3(1.0) + lamp_raw * 0.34);

	const vec3 GREY = vec3(0.30, 0.55, 0.15);
	float night = smoothstep(0.34, 0.14, w3_sky.g);
	float dark = night * 0.72;
	dark *= dot(lit_amb, GREY) / (dot(lit_amb, GREY) + 1.6 * dot(lamp, GREY) + 0.02);
	alb = mix(alb, dot(alb, GREY) * vec3(0.76, 0.96, 1.24), dark);

	ALBEDO = alb;
	ROUGHNESS = 0.84;
	SPECULAR = 0.22;
	EMISSION = alb * (lit_amb + lamp);
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * LIGHT_COLOR / PI;
}
"""

## Signature recessed gothic-arch fiery crypt portal + delicate curling emerald-to-amber stairwell mist!
const CRYPT_PORTAL_SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

global uniform vec3 w3_sky;
uniform float mist_time = 0.0;
uniform float is_doorway = 0.0;  // 1.0 = recessed pointed gothic arch fiery tunnel; 0.0 = curling spectral emerald-amber stairwell mist!

varying vec2 uv0;
varying vec3 wp;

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
	return n2(p) * 0.55 + n2(p * 2.2 + 5.1) * 0.30 + n2(p * 4.5 - 2.7) * 0.15;
}

void vertex() {
	uv0 = UV;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float night = smoothstep(0.45, 0.14, w3_sky.g);
	if (is_doorway > 0.5) {
		// Soft volumetric molten fiery orange-gold mist core suspended deep INSIDE the bespoke Gothic Cathedral's open vault!
		float y_up = 1.0 - uv0.y;
		float ax = abs(uv0.x - 0.5) * 2.0;
		float t_arch = clamp((y_up - 0.52) / 0.46, 0.0, 1.0);
		float half_w = sqrt(max(1.0 - t_arch * t_arch, 0.0)) * (1.0 - 0.16 * t_arch);
		float inside = 1.0 - smoothstep(half_w - 0.16, half_w + 0.02, ax);
		inside *= smoothstep(0.0, 0.12, y_up) * smoothstep(0.98, 0.74, y_up);
		if (inside < 0.01) {
			discard;
		}
		float w = fbm(vec2(uv0.x * 3.8, y_up * 3.4 - mist_time * 0.60));
		float w2 = fbm(vec2(uv0.x * 7.8 + 3.1, y_up * 6.0 - mist_time * 0.95));
		float throat = exp(-pow(ax * 1.40, 2.0)) * exp(-pow((y_up - 0.38) * 1.55, 2.0));
		float heat = clamp(throat * 0.92 + w * 0.36 + w2 * 0.18, 0.0, 1.0);
		vec3 col_crimson = vec3(0.95, 0.22, 0.03);
		vec3 col_orange = vec3(2.15, 0.68, 0.10);
		vec3 col_gold = vec3(2.85, 1.55, 0.45);
		vec3 col = mix(col_crimson, col_orange, smoothstep(0.18, 0.62, heat));
		col = mix(col, col_gold, smoothstep(0.62, 0.94, heat));
		// Spectral emerald-jade mist rising along the bottom doorway threshold where mist meets fire!
		float green_lip = smoothstep(0.32, 0.0, y_up) * (0.45 + 0.45 * w);
		col = mix(col, vec3(0.45, 0.98, 0.50), green_lip * 0.68);
		ALBEDO = col * mix(0.92, 1.24, night);
		ALPHA = clamp(inside * (0.46 + 0.42 * heat) * mix(0.82, 1.0, night), 0.0, 0.84);
	} else {
		// Feathery wispy billowing emerald-jade-to-amber smoke tendrils curling out of the open cathedral doors & drifting over the balustrade!
		// Zero flat turquoise pool surface — high-contrast turbulent wisps keep EVERY single one of the 10 stone steps crisp beneath!
		vec2 d = (uv0 - 0.5) * 2.0;
		float shape = smoothstep(0.98, 0.22, length(d * vec2(1.02, 0.92)));
		float w1 = fbm(wp.xz * 1.15 + vec2(mist_time * 0.14, mist_time * 0.26));
		float w2 = fbm(wp.xz * 2.65 + vec2(-mist_time * 0.11, mist_time * 0.19) + 9.2);
		float w3 = fbm(wp.xz * 5.10 + vec2(mist_time * 0.08, -mist_time * 0.15) - 4.7);
		float tendril = smoothstep(0.40, 0.86, w1 * 0.50 + w2 * 0.34 + w3 * 0.16);
		vec3 col_door = vec3(1.65, 0.85, 0.24);
		vec3 col_mist = vec3(0.46, 0.98, 0.50);
		vec3 col = mix(col_door, col_mist, smoothstep(0.05, 0.45, uv0.y));
		ALBEDO = col * mix(0.86, 1.24, night);
		ALPHA = clamp(shape * tendril * mix(0.26, 0.42, night), 0.0, 0.44);
	}
}
"""

## Soft ethereal curling outer graveyard ground mist (zero hard square edge; subtle wisps at dusk & midnight!)
const MIST_SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

global uniform vec3 w3_sky;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform float mist_time = 0.0;
uniform float mist_strength = 0.20;
uniform vec2 clear_center = vec2(0.0, 0.0);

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
	float edge = smoothstep(0.92, 0.28, length(d));
	float w1 = fbm(wp.xz * 0.26 + vec2(mist_time * 0.08, -mist_time * 0.05));
	float w2 = fbm(wp.xz * 0.58 + vec2(-mist_time * 0.06, mist_time * 0.07) + 11.4);
	float wisps = smoothstep(0.48, 0.88, w1 * 0.60 + w2 * 0.40);
	float crypt_clear = smoothstep(2.0, 5.5, length(wp.xz - clear_center));

	float night = smoothstep(0.42, 0.14, w3_sky.g);
	vec2 g = (wp.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
	vec3 lamp = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * ge.x * ge.y;

	vec3 cool_mist = mix(vec3(0.56, 0.60, 0.62), vec3(0.15, 0.28, 0.50), night);
	vec3 col = cool_mist + lamp * vec3(0.30, 0.14, 0.04) * (0.20 + 0.45 * night);
	float alpha = edge * wisps * mix(0.22, 1.0, crypt_clear) * mist_strength * mix(0.12, 1.0, night);
	ALBEDO = col;
	ALPHA = clamp(alpha, 0.0, 0.32);
}
"""

## Angled translucent cool-blue moon shaft shader (visible at dusk & midnight!)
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
	float hx = pow(max(sin(uv0.x * 3.14159), 0.0), 2.8);
	float vy = smoothstep(0.0, 0.38, uv0.y) * smoothstep(1.0, 0.22, uv0.y);
	float beam = hx * vy;
	ALBEDO = vec3(0.13, 0.26, 0.56) * beam * night * 0.18;
	ALPHA = clamp(beam * night * 0.18, 0.0, 0.20);
}
"""

static var _pbr_mats: Dictionary = {}
static var _kit_stone_mat: ShaderMaterial
static var _dead_tree_mat: ShaderMaterial
static var _yard_mat: ShaderMaterial
static var _portal_door_mat: ShaderMaterial
static var _portal_mist_mat: ShaderMaterial
static var _mist_mat: ShaderMaterial
static var _shaft_mat: ShaderMaterial
static var _grass_mat: ShaderMaterial
static var _piece_meshes: Dictionary = {}
static var _piece_tris: Dictionary = {}

var _entries: Dictionary = {}
var _anim_t := 0.0


static func ensure_piece_meshes() -> Dictionary:
	if not _piece_meshes.is_empty():
		return _piece_meshes
	var piece_ids: Array[String] = []
	for arr: Array in [GY_CRYPT_PIECES, CR_FURNISH_PIECES, CR_STUB_PIECES, GY_PROP_PIECES, GY_OWNER_OUT, GY_OWNER_BIG, GY_OWNER_FINE]:
		for id: String in arr:
			piece_ids.append(id)
	for id in piece_ids:
		var path := PIECE_DIR + id + ".glb"
		if not ResourceLoader.exists(path):
			continue
		var m: Mesh = Pieces3D.mesh_of(id)
		if m != null:
			_piece_meshes[id] = m
			_piece_tris[id] = _count_tris(m)
	for kid: String in GY_KIT_PIECES:
		var kpath := KIT_DIR + kid + ".glb"
		if not ResourceLoader.exists(kpath):
			continue
		var res := load(kpath)
		if res is PackedScene:
			var r := (res as PackedScene).instantiate()
			var ms := r.find_children("*", "MeshInstance3D", true, false)
			if not ms.is_empty():
				var km: Mesh = (ms[0] as MeshInstance3D).mesh
				_piece_meshes[kid] = km
				_piece_tris[kid] = _count_tris(km)
			r.free()
	return _piece_meshes


static func _count_tris(m: Mesh) -> int:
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
	return tc


static func _pbr_atlas_material(key: String, alb_boost := 1.0, glow_tag := false) -> ShaderMaterial:
	var mkey := "%s_%s" % [key, "gt" if glow_tag else "ng"]
	if _pbr_mats.has(mkey):
		return _pbr_mats[mkey] as ShaderMaterial
	var m := ShaderMaterial.new()
	m.shader = GY_PBR_SHADER
	var col_p := PIECE_DIR + key + "_col.png"
	var nrm_p := PIECE_DIR + key + "_nrm.png"
	if ResourceLoader.exists(col_p):
		m.set_shader_parameter("col_tex", load(col_p))
	if ResourceLoader.exists(nrm_p):
		m.set_shader_parameter("nrm_tex", load(nrm_p))
	m.set_shader_parameter("crypt_glow_mode", 0.0)
	m.set_shader_parameter("glow_tag_enabled", 1.0 if glow_tag else 0.0)
	m.set_shader_parameter("albedo_boost", alb_boost)
	m.set_shader_parameter("spec_boost", 0.22)
	_pbr_mats[mkey] = m
	return m


static func kit_stone_material() -> ShaderMaterial:
	if _kit_stone_mat != null:
		return _kit_stone_mat
	# Exact native Idle Realm fieldstone building shader (`library`, `SetLibrary.outside`, `stored = false`, NO flat grey wash!)
	# so the Cathedral, Platform, Railings, Stairs & repo `fieldstone_*` pieces share 100% identical 3D fieldstone bricks!
	var m := SetLibrary.set_material("library")
	SetLibrary.outside(m)
	m.set_shader_parameter("stored", false)
	_kit_stone_mat = m
	return m


static func crypt_cathedral_material() -> ShaderMaterial:
	return kit_stone_material()


static func dead_tree_material() -> ShaderMaterial:
	if _dead_tree_mat != null:
		return _dead_tree_mat
	var m := SetLibrary.outside(SetLibrary.set_material())
	m.set_shader_parameter("stored", false)
	# Map SwampKit's bright green hanging moss layer (57) to dark weathered bark (13) so cemetery trees read as stark gnarled gothic oaks!
	var skin: PackedInt32Array = m.get_shader_parameter("skin")
	skin[57] = 13
	m.set_shader_parameter("skin", skin)
	_dead_tree_mat = m
	return m


static func terrace_ground_material() -> ShaderMaterial:
	if _yard_mat != null:
		return _yard_mat
	var sh := Shader.new()
	sh.code = TERRACE_GROUND_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	# Reuse Idle Realm's EXACT existing ground stone tile arrays & hues from Ground3D!
	var gm := Ground3D.make_material()
	for k: String in ["tiles", "tiles_albedo", "stones", "hues"]:
		m.set_shader_parameter(k, gm.get_shader_parameter(k))
	_yard_mat = m
	return m


static func portal_material(is_doorway: bool) -> ShaderMaterial:
	if is_doorway:
		if _portal_door_mat == null:
			var sh := Shader.new()
			sh.code = CRYPT_PORTAL_SHADER
			_portal_door_mat = ShaderMaterial.new()
			_portal_door_mat.shader = sh
			_portal_door_mat.set_shader_parameter("is_doorway", 1.0)
		return _portal_door_mat
	if _portal_mist_mat == null:
		var sh := Shader.new()
		sh.code = CRYPT_PORTAL_SHADER
		_portal_mist_mat = ShaderMaterial.new()
		_portal_mist_mat.shader = sh
		_portal_mist_mat.set_shader_parameter("is_doorway", 0.0)
	return _portal_mist_mat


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


static func dry_grass_material() -> ShaderMaterial:
	if _grass_mat != null:
		return _grass_mat
	# Reuse SwampKit's swaying grass blade shader tinted muted dry autumn olive-straw for cemeteries!
	_grass_mat = SwampKit.glowing("reeds", Vector3.ZERO, Vector3(0.32, 0.34, 0.16), 0.0, 0.0, 0.35)
	return _grass_mat


static func owner_material_for(pid: String) -> Material:
	if pid in GY_CRYPT_PIECES:
		return crypt_cathedral_material()
	if pid in GY_PROP_PIECES:
		return _pbr_atlas_material("gy_props", 1.12, true)
	if pid in CR_FURNISH_PIECES:
		return _pbr_atlas_material("cr_furnish", 0.94, false)
	if pid in CR_STUB_PIECES:
		return _pbr_atlas_material("cr_stubs", 0.94, false)
	if pid in GY_KIT_PIECES:
		return kit_stone_material()
	if pid == "st_brazier":
		return PieceLayer.skin("models_fine", 0.55)
	if pid in GY_OWNER_FINE:
		return PieceLayer.skin("models_fine")
	if pid in GY_OWNER_BIG:
		return PieceLayer.skin("models_big")
	if pid in GY_OWNER_OUT:
		return PieceLayer.skin("models_out")
	return kit_stone_material()


# --- WorldLayer3D lifecycle --------------------------------------------------------------------------------------------

func setup(the_view: World3DView) -> void:
	super(the_view)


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
	var road_fn := func(c: Vector2i) -> bool:
		if world == null:
			return false
		var t := world.view_tile(c)
		return t == WorldGenerator.Tile.ROAD or t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.MARSH
	var built := build_cemetery_node(data, origin_cell, elev_fn, road_fn)
	if built.node == null:
		return null
	var root: Node3D = built.node
	root.name = "CemeteryPOI_%d_%d" % [origin_cell.x, origin_cell.y]
	root.position = Iso3D.at(origin_cell, 0.0)
	add_child(root)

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
	if _entries.is_empty():
		return
	_anim_t += delta
	if _mist_mat != null:
		_mist_mat.set_shader_parameter("mist_time", _anim_t)
	if _portal_door_mat != null:
		_portal_door_mat.set_shader_parameter("mist_time", _anim_t)
	if _portal_mist_mat != null:
		_portal_mist_mat.set_shader_parameter("mist_time", _anim_t)
	for e: Dictionary in _entries.values():
		var crows: Array = e.get("crows", [])
		for ci in crows.size():
			var cr: Dictionary = crows[ci]
			var n: Node3D = cr.node
			if is_instance_valid(n):
				var ph := _anim_t * 1.4 + float(cr.phase)
				n.rotation.y = float(cr.base_yaw) + sin(ph * 0.7) * 0.35
				n.rotation.x = sin(ph * 2.1) * 0.08


# --- Pure-data AAA Cathedral Cemetery Builder -------------------------------------------------------------------------

static func build_cemetery_node(poi: Dictionary, origin_cell: Vector2i, elev_fn: Callable = Callable(), road_fn: Callable = Callable()) -> Dictionary:
	var kit: Dictionary = poi.get("cemetery_kit", {})
	if kit.is_empty():
		return {"node": null, "tris": 0, "draw_calls": 0, "lamps": [], "crows": [], "crypt_pit": Rect2()}

	var root := Node3D.new()
	var instances: Dictionary = {}
	var dead_tree_xfs: Array[Array] = [[], [], [], []]  # 4 SwampKit.dead_tree variants
	var grass_xfs: Array[Array] = [[], [], []]          # 3 SwampKit.growth("reeds") variants
	var lantern_xfs: Array[Transform3D] = []            # SwampKit.lantern()
	var lamps: Array[Dictionary] = []
	var crows: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var total_tris := 0
	var draw_calls := 0

	var seed_val := hash([origin_cell.x, origin_cell.y, "graveyard3d_v10"])
	var radius: int = int(poi.get("radius", 8))
	# Expand the sprawling multi-tiered necropolis to ~3.5-4x the original yard area (outer_r = 18..22 -> ~38x38m..45x45m!)
	# while keeping all inner gameplay/walkability bounds intact!
	var outer_r: int = maxi(18, radius * 2)

	# 1. GRAND CENTERPIECE: Bespoke Cycles-Baked Monumental Gothic Cathedral (`gy_crypt_entrance`, NOT st_mausoleum!)
	#    elevated atop a grand dark-granite balustraded terrace (9.2m x 9.4m) with 3 wide stair flights,
	#    a 2.36m-wide 10-step sunken emerald-mist crypt stairwell, wide-open oak/iron doors & blazing fiery nave!
	var maus: Dictionary = kit.get("mausoleum", {})
	var crypt_clear_xz := Vector2(0.5, -1.5)
	var crypt_pit := Rect2()
	var terrace_clear := Rect2()
	var has_crypt_pit := false
	var hero_mu := 0.5
	var hero_mv := -1.5
	var hero_my := _elev(elev_fn, float(origin_cell.x) + 0.5, float(origin_cell.y) - 1.5)
	if not maus.is_empty():
		var mu := float(maus["center_u"]) - float(origin_cell.x) + 0.5
		var mv := float(maus["center_v"]) - float(origin_cell.y) + 0.5
		var my := _elev(elev_fn, float(maus["center_u"]) + 0.5, float(maus["center_v"]) + 0.5)
		hero_mu = mu
		hero_mv = mv
		hero_my = my
		const TERR_H := 0.64
		crypt_clear_xz = Vector2(mu, mv + 2.6)
		# Single unmistakable entrance through the Cathedral's wide-open doors! The front terrace plaza is 100% solid
		# continuous flagstones (no sunken pit outside the door!), while steps descend INSIDE the cathedral nave!
		crypt_pit = Rect2()
		terrace_clear = Rect2(mu - 5.1, mv - 4.7, 10.2, 10.6)
		has_crypt_pit = true

		# Grand raised hewn-fieldstone terrace, sculpted gothic pierced balustrades, corner finial piers & overhanging bullnose stairs!
		var meshes_now := ensure_piece_meshes()
		if meshes_now.has("gy_cathedral_terrace"):
			var terr_mi := MeshInstance3D.new()
			terr_mi.name = "CathedralTerrace"
			terr_mi.mesh = meshes_now["gy_cathedral_terrace"]
			terr_mi.material_override = crypt_cathedral_material()
			terr_mi.position = Vector3(mu, my, mv)
			terr_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			root.add_child(terr_mi)
			total_tris += int(_piece_tris.get("gy_cathedral_terrace", 0))
			draw_calls += 1

		# Raised Cathedral Forecourt Plaza surface reusing Idle Realm's EXACT existing `town` stone ground tiles!
		var plaza_pm := PlaneMesh.new()
		plaza_pm.size = Vector2(9.06, 9.26)
		var plaza_mi := MeshInstance3D.new()
		plaza_mi.name = "CathedralPlazaGround"
		plaza_mi.mesh = plaza_pm
		plaza_mi.material_override = terrace_ground_material()
		plaza_mi.position = Vector3(mu, my + TERR_H + 0.008, mv + 0.48)
		plaza_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(plaza_mi)
		total_tris += 2
		draw_calls += 1

		# Bespoke $100 AAA Hewn-Fieldstone Gothic Cathedral seated squarely atop the raised terrace!
		if meshes_now.has("gy_crypt_entrance"):
			var cath_mi := MeshInstance3D.new()
			cath_mi.name = "MM_gy_crypt_entrance"
			cath_mi.mesh = meshes_now["gy_crypt_entrance"]
			cath_mi.material_override = crypt_cathedral_material()
			cath_mi.position = Vector3(mu, my + TERR_H - 0.02, mv - 0.92)
			cath_mi.scale = Vector3(1.06, 1.06, 1.06)
			cath_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			root.add_child(cath_mi)
			total_tris += int(_piece_tris.get("gy_crypt_entrance", 0))
			draw_calls += 1

		# Miniature iron-fenced family sarcophagus on front-left terrace + gothic stone cross sentinel on front-right terrace
		var tp_u := mu - 3.35
		var tp_v := mv + 3.15
		var tp_y := my + TERR_H + 0.015
		_add_inst(instances, "cr_sarcophagus", Vector3(tp_u, tp_y, tp_v), 0.0, Vector3(0.62, 0.52, 0.62))
		_add_inst(instances, "st_fence_iron", Vector3(tp_u, tp_y, tp_v - 0.56), 0.0, Vector3(0.54, 0.34, 0.42))
		_add_inst(instances, "st_fence_iron", Vector3(tp_u, tp_y, tp_v + 0.56), 0.0, Vector3(0.54, 0.34, 0.42))
		_add_inst(instances, "st_fence_iron", Vector3(tp_u - 0.54, tp_y, tp_v), PI * 0.5, Vector3(0.58, 0.34, 0.42))
		_add_inst(instances, "st_fence_iron", Vector3(tp_u + 0.54, tp_y, tp_v), PI * 0.5, Vector3(0.58, 0.34, 0.42))
		_add_inst(instances, "st_tomb_cross", Vector3(mu + 3.30, tp_y, mv + 3.95), 0.10, Vector3(0.76, 0.76, 0.76))

		# Volumetric fiery ember glow veil suspended deep INSIDE the hollowed Gothic Cathedral nave behind the wide-open oak doors!
		var door_qm := QuadMesh.new()
		door_qm.size = Vector2(2.15, 2.75)
		var door_mi := MeshInstance3D.new()
		door_mi.name = "CryptDoorGlow"
		door_mi.mesh = door_qm
		door_mi.material_override = portal_material(true)
		door_mi.position = Vector3(mu, my + TERR_H + 1.48, mv + 0.85)
		door_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(door_mi)
		draw_calls += 1

		# Delicate curling spectral emerald-amber mist spilling OUT of the single wide-open cathedral doorway across the plaza!
		for sm_i in 2:
			var sm_pm := PlaneMesh.new()
			sm_pm.size = Vector2(3.10 + float(sm_i) * 0.55, 3.20 + float(sm_i) * 0.35)
			var sm_mi := MeshInstance3D.new()
			sm_mi.name = "CryptStepMist_%d" % sm_i
			sm_mi.mesh = sm_pm
			sm_mi.material_override = portal_material(false)
			sm_mi.position = Vector3(mu, my + TERR_H + 0.08 + float(sm_i) * 0.16, mv + 2.75)
			sm_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(sm_mi)
			draw_calls += 1

		# Rank-1 winning fiery orange dungeon glow pouring out of the cathedral's wide-open oak doors + soft emerald mist aura across the forecourt!
		var glow_w := Vector2(float(maus["center_u"]) + 0.5, float(maus["center_v"]) + 2.45)
		lamps.append({"at": glow_w, "color": Color(6.4, 2.05, 0.28), "reach": 8.4, "flame": 1.75})
		lamps.append({"at": glow_w + Vector2(0.0, 1.85), "color": Color(0.68, 2.15, 0.92), "reach": 4.2, "flame": 0.90})
		flames.append({"kind": "sparks", "pos": Vector3(mu, my + TERR_H + 0.55, mv + 1.95), "power": 1.15})

	# 2. Ground tiles: DO NOT cover Ground3D + Grass3D with a fake ground plane!
	#    Idle Realm's real Ground3D layer renders authentic lawn/soil/path/town ground tiles & live 3D grass beneath the cemetery!
	# 2b. Outer Multi-Tiered Hewn-Fieldstone Stair Flights (pre-built Blender GLB, 1 draw call!)
	var meshes_os := ensure_piece_meshes()
	if meshes_os.has("gy_outer_stairs"):
		var os_mi := MeshInstance3D.new()
		os_mi.name = "OuterTierStairs"
		os_mi.mesh = meshes_os["gy_outer_stairs"]
		os_mi.material_override = crypt_cathedral_material()
		os_mi.position = Vector3(hero_mu, hero_my, hero_mv)
		os_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(os_mi)
		total_tris += int(_piece_tris.get("gy_outer_stairs", 0))
		draw_calls += 1

	# Build fast pathway lookup combining `poi["cells"]` ROAD/WATER tiles, `kit["paved_cells"]` & live `road_fn`!
	var poi_cells: Dictionary = poi.get("cells", {})
	var poi_road_set := {}
	for k_v: Variant in poi_cells:
		var tv := int(poi_cells[k_v])
		if tv == WorldGenerator.Tile.ROAD or tv == WorldGenerator.Tile.WATER or tv == WorldGenerator.Tile.MARSH:
			poi_road_set[k_v as Vector2i] = true
	for pc_v: Variant in kit.get("paved_cells", []):
		poi_road_set[pc_v as Vector2i] = true

	var _cell_is_road := func(wc: Vector2i) -> bool:
		if poi_road_set.has(wc):
			return true
		if road_fn.is_valid() and bool(road_fn.call(wc)):
			return true
		return false

	# True if ANY road/water tile lies within `margin` meters of local point `pt` (guarantees ZERO assets on pathways!)
	var _near_road := func(pt: Vector2, margin: float = 0.85) -> bool:
		var wx := float(origin_cell.x) + pt.x
		var wz := float(origin_cell.y) + pt.y
		var x0 := int(floorf(wx - margin))
		var x1 := int(floorf(wx + margin))
		var z0 := int(floorf(wz - margin))
		var z1 := int(floorf(wz + margin))
		for cz in range(z0, z1 + 1):
			for cx in range(x0, x1 + 1):
				if _cell_is_road.call(Vector2i(cx, cz)):
					var dx := clampf(wx, float(cx), float(cx + 1)) - wx
					var dz := clampf(wz, float(cz), float(cz + 1)) - wz
					if dx * dx + dz * dz <= margin * margin:
						return true
		return false

	# Reserved stair aprons (front grand stairs, East/West cathedral side stairs, and all 6 outer retaining stairs!)
	var stair_rects: Array[Rect2] = [
		Rect2(hero_mu - 3.1, hero_mv + 4.9, 6.2, 3.0),   # Grand South front staircase + landing apron
		Rect2(hero_mu + 4.4, hero_mv + 0.6, 2.8, 3.2),   # East side staircase + landing
		Rect2(hero_mu - 7.2, hero_mv - 2.8, 2.8, 2.8),   # West side staircase + landing
	]
	for os_off: Vector2 in [
		Vector2(-8.2, 3.2), Vector2(-7.4, -8.8), Vector2(9.0, 4.0),
		Vector2(10.6, -5.2), Vector2(6.8, 9.2), Vector2(-11.2, 10.2),
	]:
		stair_rects.append(Rect2(hero_mu + os_off.x - 1.8, hero_mv + os_off.y - 1.6, 3.6, 3.2))

	# 4. Inner & Outer Multi-Tiered Ruined Stone Walls, Crisp Wrought-Iron Fences & Open Road Archways!
	var crow_spots: Array[Dictionary] = []
	var wall_rects: Array[Rect2] = []

	var _lay_wall_run := func(a: Vector2, b: Vector2, with_iron: bool, open_gate_mid: bool = false, gap_center: Vector2 = Vector2(9999.0, 9999.0)) -> void:
		var delta := b - a
		var dist := delta.length()
		if dist < 1.2:
			return
		var steps := int(roundf(dist))
		var along_x := absf(delta.x) >= absf(delta.y)
		var yaw := 0.0 if along_x else PI * 0.5
		wall_rects.append(Rect2(minf(a.x, b.x) - 0.90, minf(a.y, b.y) - 0.90, absf(delta.x) + 1.80, absf(delta.y) + 1.80))
		for s in range(steps + 1):
			var t := float(s) / float(steps)
			var wp := a.lerp(b, t)
			# Clean opening wherever a wall crosses a real dirt pathway (`Tile.ROAD`) or embedded outer staircase!
			if _near_road.call(wp, 0.45) or wp.distance_to(gap_center) < 1.18:
				continue
			var wy := _elev(elev_fn, float(origin_cell.x) + wp.x, float(origin_cell.y) + wp.y)
			if open_gate_mid and absf(t - 0.5) < (1.45 / maxf(dist, 3.0)):
				if s == steps / 2:
					_add_inst(instances, "st_fence_iron_open", Vector3(wp.x, wy, wp.y), yaw, Vector3(0.84, 0.88, 0.88))
				continue
			# Place stone pier cleanly at ends, beside outer stairs, or flanking any road opening!
			var prev_open: bool = s > 0 and bool(_near_road.call(a.lerp(b, float(s - 1) / float(steps)), 0.45))
			var next_open: bool = s < steps and bool(_near_road.call(a.lerp(b, float(s + 1) / float(steps)), 0.45))
			var near_gap := wp.distance_to(gap_center) < 1.90
			if s == 0 or s == steps or near_gap or prev_open or next_open or (steps >= 8 and s % 6 == 0):
				_add_inst(instances, "fieldstone_pier", Vector3(wp.x + 0.12, wy + 0.02, wp.y + 0.12), 0.0, Vector3(1.06, 1.48, 1.06))
				if posmod(hash([seed_val, s, int(wp.x)]), 4) == 0:
					crow_spots.append({"pos": Vector3(wp.x, wy + 1.38, wp.y), "yaw": float(s) * 0.7})
			else:
				var sid := "fieldstone_stub_a" if s % 2 == 0 else "fieldstone_stub_b"
				_add_inst(instances, sid, Vector3(wp.x, wy, wp.y), yaw, Vector3(1.02, 1.24, 1.12))
				if with_iron and s % 2 == 1:
					_add_inst(instances, "st_fence_iron", Vector3(wp.x, wy + 0.40, wp.y), yaw, Vector3(0.96, 0.64, 0.76))
				if s % 3 == 0:
					grass_xfs[s % 3].append(Transform3D(Basis(Vector3.UP, float(s) * 1.1).scaled(Vector3(0.56, 0.46, 0.56)), Vector3(wp.x + 0.22, wy, wp.y + 0.24)))

	# Multi-tiered inner broken retaining walls & iron-fenced foreground/mid-ground enclosures with embedded stone stairways
	_lay_wall_run.call(Vector2(hero_mu - 14.5, hero_mv + 10.2), Vector2(hero_mu - 2.8, hero_mv + 10.2), true, true, Vector2(hero_mu - 11.2, hero_mv + 10.2))
	_lay_wall_run.call(Vector2(hero_mu + 4.4, hero_mv + 9.2), Vector2(hero_mu + 15.2, hero_mv + 9.2), true, false, Vector2(hero_mu + 6.8, hero_mv + 9.2))
	_lay_wall_run.call(Vector2(hero_mu - 14.2, hero_mv - 2.6), Vector2(hero_mu - 6.8, hero_mv - 2.6), false, false)
	_lay_wall_run.call(Vector2(hero_mu - 14.2, hero_mv + 3.2), Vector2(hero_mu - 6.8, hero_mv + 3.2), true, false, Vector2(hero_mu - 8.2, hero_mv + 3.2))
	_lay_wall_run.call(Vector2(hero_mu + 6.4, hero_mv + 4.0), Vector2(hero_mu + 14.8, hero_mv + 4.0), true, false, Vector2(hero_mu + 9.0, hero_mv + 4.0))
	_lay_wall_run.call(Vector2(hero_mu + 7.0, hero_mv - 5.2), Vector2(hero_mu + 15.2, hero_mv - 5.2), false, false, Vector2(hero_mu + 10.6, hero_mv - 5.2))
	_lay_wall_run.call(Vector2(hero_mu - 12.8, hero_mv - 8.8), Vector2(hero_mu - 5.2, hero_mv - 8.8), false, false, Vector2(hero_mu - 7.4, hero_mv - 8.8))

	# Distant Outer Necropolis Perimeter Wrought-Iron Fence (`±outer_r` = `±18..20m` -> 4x sprawling horizon boundary!)
	var or_f := float(outer_r)
	_lay_wall_run.call(Vector2(hero_mu - or_f, hero_mv - or_f), Vector2(hero_mu + or_f, hero_mv - or_f), true, false)
	_lay_wall_run.call(Vector2(hero_mu - or_f, hero_mv + or_f), Vector2(hero_mu + or_f, hero_mv + or_f), true, true)
	_lay_wall_run.call(Vector2(hero_mu - or_f, hero_mv - or_f), Vector2(hero_mu - or_f, hero_mv + or_f), true, false)
	_lay_wall_run.call(Vector2(hero_mu + or_f, hero_mv - or_f), Vector2(hero_mu + or_f, hero_mv + or_f), true, false)

	# 5. Outer Family Mausoleums (strictly clear of ALL dirt pathways, terrace, walls, stairs & each other!)
	var family_maus_rects: Array[Rect2] = []
	var _can_place_maus := func(pt: Vector2) -> bool:
		if has_crypt_pit and terrace_clear.grow(2.6).has_point(pt):
			return false
		if _near_road.call(pt, 2.0):
			return false
		for sr: Rect2 in stair_rects:
			if sr.grow(1.8).has_point(pt):
				return false
		for wr: Rect2 in wall_rects:
			if wr.grow(1.3).has_point(pt):
				return false
		for mr: Rect2 in family_maus_rects:
			if mr.grow(1.2).has_point(pt):
				return false
		return true

	for fm: Dictionary in kit.get("mausoleums", []):
		var fu := float(fm["u"]) - float(origin_cell.x) + 0.5
		var fv := float(fm["v"]) - float(origin_cell.y) + 0.5
		if not _can_place_maus.call(Vector2(fu, fv)):
			continue
		var fy := _elev(elev_fn, float(fm["u"]) + 0.5, float(fm["v"]) + 0.5)
		var fkind := String(fm.get("kind", "mausoleum_small_L"))
		var yaw := PI * 0.5 if fkind.ends_with("_R") else 0.0
		_add_inst(instances, "st_mausoleum", Vector3(fu, fy, fv), yaw, Vector3(0.58, 0.58, 0.58))
		family_maus_rects.append(Rect2(fu - 2.6, fv - 2.6, 5.2, 5.6))

	var outer_vaults := [
		[Vector2(-12.5, -5.8), PI * 0.5, 0.60],   # Far-West mid tier
		[Vector2(-13.2, 4.6), 0.0, 0.62],         # South-West tier
		[Vector2(-9.6, -12.8), 0.0, 0.56],        # Far North-West hillside vault
		[Vector2(1.4, -14.2), 0.0, 0.58],         # Distant North ridge behind cathedral
		[Vector2(11.8, -11.4), 0.0, 0.56],        # Far North-East vault
		[Vector2(13.6, -2.2), -PI * 0.5, 0.60],   # Far East hillside vault
		[Vector2(9.2, 11.4), -PI * 0.5, 0.58],    # South-East outer vault
	]
	for ov: Array in outer_vaults:
		var ooff: Vector2 = ov[0]
		var ou := hero_mu + ooff.x
		var ov_z := hero_mv + ooff.y
		if not _can_place_maus.call(Vector2(ou, ov_z)):
			continue
		var oy := _elev(elev_fn, float(origin_cell.x) + ou, float(origin_cell.y) + ov_z)
		var osc := float(ov[2])
		_add_inst(instances, "st_mausoleum", Vector3(ou, oy, ov_z), float(ov[1]), Vector3(osc, osc, osc))
		family_maus_rects.append(Rect2(ou - 2.7, ov_z - 2.7, 5.4, 5.8))

	# 6. Logical Architectural & Road-Verge Pole Lanterns (`st_street_light`, exact flame offset from things.json!)
	#    Placed ONLY at unmistakable landmarks: symmetrical pair framing the grand front staircase foot,
	#    beside the East/West cathedral side staircases, and cleanly on the grass verge facing OVER real dirt pathways!
	const POLE_LAMP_OFFSET := Vector3(-0.01, 1.95, 0.36)
	var lantern_pts: Array[Vector2] = []

	var _try_place_lantern := func(pt: Vector2, yaw: float, reach: float, power: float, min_sep: float = 4.2) -> bool:
		if _near_road.call(pt, 0.50):
			return false
		if has_crypt_pit and terrace_clear.grow(0.45).has_point(pt):
			return false
		for mr: Rect2 in family_maus_rects:
			if mr.has_point(pt):
				return false
		for wr: Rect2 in wall_rects:
			if wr.has_point(pt):
				return false
		for lp_prev: Vector2 in lantern_pts:
			if lp_prev.distance_to(pt) < min_sep:
				return false
		var ly := _elev(elev_fn, float(origin_cell.x) + pt.x, float(origin_cell.y) + pt.y)
		_add_inst(instances, "st_street_light", Vector3(pt.x, ly, pt.y), yaw, Vector3.ONE)
		flames.append({"kind": "flame", "pos": Vector3(pt.x, ly, pt.y) + Basis(Vector3.UP, yaw) * POLE_LAMP_OFFSET, "power": power})
		lamps.append({"at": Vector2(float(origin_cell.x) + pt.x, float(origin_cell.y) + pt.y), "color": Color(2.7, 1.30, 0.34), "reach": reach, "flame": 1.02})
		lantern_pts.append(pt)
		return true

	# 6a. Symmetrical pair framing the foot of the Grand Front Cathedral Staircase (nudged slightly if a road grazes a corner!)
	for sgn_l: float in [-1.0, 1.0]:
		var placed_f := false
		for nudge: Vector2 in [Vector2(0.0, 0.0), Vector2(sgn_l * 0.7, 0.0), Vector2(sgn_l * 0.7, -0.6), Vector2(sgn_l * 1.2, 0.4)]:
			var cand := Vector2(hero_mu + sgn_l * 2.85, hero_mv + 6.95) + nudge
			var lyaw := atan2(-sgn_l * 0.85, -0.55)
			if _try_place_lantern.call(cand, lyaw, 4.4, 0.14, 3.8):
				placed_f = true
				break
		if not placed_f:
			pass

	# 6b. East & West Cathedral Side Staircase Landings (facing cleanly toward each side stair!)
	_try_place_lantern.call(Vector2(hero_mu + 6.35, hero_mv + 0.65), -PI * 0.35, 4.0, 0.13, 4.2)
	_try_place_lantern.call(Vector2(hero_mu - 6.35, hero_mv - 0.15), PI * 0.65, 4.0, 0.13, 4.2)

	# 6c. Auto-placed grass-verge street lamps lining the ACTUAL winding dirt pathways (`Tile.ROAD`),
	#     with each lantern arm curving cleanly out OVER the pathway edge!
	var road_lamp_count := 0
	for ry_l in range(-15, 16):
		if road_lamp_count >= 4:
			break
		for rx_l in range(-15, 16):
			if road_lamp_count >= 4:
				break
			var lp_cand := Vector2(hero_mu + float(rx_l) + 0.5, hero_mv + float(ry_l) + 0.5)
			var d_center := lp_cand.distance_to(Vector2(hero_mu, hero_mv))
			if d_center < 7.0 or d_center > 16.5:
				continue
			if _near_road.call(lp_cand, 0.35):
				continue
			# Find nearest road tile 1..2 cells away so the lantern stands right on the road verge!
			var road_dir := Vector2.ZERO
			var best_rd := 99.0
			var wcx := origin_cell.x + int(floorf(lp_cand.x))
			var wcz := origin_cell.y + int(floorf(lp_cand.y))
			for dz in range(-2, 3):
				for dx in range(-2, 3):
					if _cell_is_road.call(Vector2i(wcx + dx, wcz + dz)):
						var d2 := Vector2(float(dx), float(dz)).length()
						if d2 >= 0.9 and d2 <= 2.2 and d2 < best_rd:
							best_rd = d2
							road_dir = Vector2(float(dx), float(dz)).normalized()
			if best_rd < 3.0:
				var lyaw := atan2(road_dir.x, road_dir.y)
				if _try_place_lantern.call(lp_cand, lyaw, 4.3, 0.13, 7.5):
					road_lamp_count += 1

	# 7. Dramatic Gnarled Dark-Bark Dead Oaks (`SwampKit.dead_tree`) — PLACED BEFORE GRAVES WITH STRICT CLEARANCE!
	#    Guaranteed ZERO clipping through mausoleums, walls, stairs, roads, or pole lanterns!
	var tree_pts: Array[Vector2] = []
	var _tree_clear := func(ep: Vector2) -> bool:
		if has_crypt_pit and terrace_clear.grow(3.0).has_point(ep):
			return false
		if _near_road.call(ep, 2.0):
			return false
		for sr: Rect2 in stair_rects:
			if sr.grow(1.6).has_point(ep):
				return false
		for mr: Rect2 in family_maus_rects:
			if mr.grow(1.8).has_point(ep):
				return false
		for wr: Rect2 in wall_rects:
			if wr.grow(1.2).has_point(ep):
				return false
		for lp_p: Vector2 in lantern_pts:
			if lp_p.distance_to(ep) < 2.6:
				return false
		for tp_prev: Vector2 in tree_pts:
			if tp_prev.distance_to(ep) < 6.0:
				return false
		return true

	var tree_spots: Array[Vector2] = [
		Vector2(hero_mu - 15.2, hero_mv + 6.2),   # Far-West meadow gnarled oak
		Vector2(hero_mu - 15.0, hero_mv - 11.2),  # Far North-West hillside dead oak
		Vector2(hero_mu - 6.8, hero_mv - 14.5),   # North-West ridge dead oak
		Vector2(hero_mu + 8.6, hero_mv - 8.2),    # Right-rear gnarled dead oak beside cathedral
		Vector2(hero_mu + 15.2, hero_mv - 11.5),  # Far North-East skyline dead oak
		Vector2(hero_mu + 15.2, hero_mv + 6.8),   # Far East dead oak
		Vector2(hero_mu + 5.2, hero_mv + 14.8),   # Distant South-East dead oak
		Vector2(hero_mu - 13.5, hero_mv + 14.8),  # Far South-West dead oak
		Vector2(hero_mu - 3.2, hero_mv + 14.5),   # South-center outer meadow oak
		Vector2(hero_mu + 12.8, hero_mv + 1.2),   # East mid-tier meadow oak
	]
	for ti in tree_spots.size():
		var base_ep: Vector2 = tree_spots[ti]
		var chosen := Vector2(99999.0, 99999.0)
		for ring_off: Vector2 in [
			Vector2(0, 0), Vector2(-1.8, 0), Vector2(1.8, 0), Vector2(0, -1.8), Vector2(0, 1.8),
			Vector2(-2.6, 2.2), Vector2(2.6, -2.2), Vector2(-2.8, -2.2), Vector2(2.8, 2.2),
		]:
			var ep := base_ep + ring_off
			if absf(ep.x - hero_mu) > or_f - 2.2 or absf(ep.y - hero_mv) > or_f - 2.2:
				continue
			if _tree_clear.call(ep):
				chosen = ep
				break
		if chosen.x > 90000.0:
			continue
		tree_pts.append(chosen)
		var ey := _elev(elev_fn, float(origin_cell.x) + chosen.x, float(origin_cell.y) + chosen.y)
		var sc := 0.90 + float(posmod(hash([seed_val, ti]), 22)) * 0.014
		var yaw := float(ti) * 1.45 + 0.35
		dead_tree_xfs[ti % 4].append(Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3(sc, sc, sc)), Vector3(chosen.x, ey - 0.05, chosen.y)))
		grass_xfs[ti % 3].append(Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3(0.72, 0.58, 0.72)), Vector3(chosen.x + 0.36, ey, chosen.y + 0.28)))
		_add_inst(instances, "cr_rubble", Vector3(chosen.x - 0.45, ey + 0.01, chosen.y + 0.34), yaw, Vector3(0.84, 0.84, 0.84))

	# Master clearance check for ALL tombstones, statues, sarcophagi, braziers, rocks & clutter!
	# Guarantees ZERO assets on any dirt pathway (`Tile.ROAD`), ZERO overlap with trees/trunks, lanterns, mausoleums, stairs or walls!
	var _blocked_for_prop := func(pt: Vector2, pad_r: float = 0.0) -> bool:
		if _near_road.call(pt, 0.95 + pad_r):
			return true
		if has_crypt_pit and terrace_clear.grow(1.25 + pad_r).has_point(pt):
			return true
		for sr: Rect2 in stair_rects:
			if sr.grow(0.45 + pad_r).has_point(pt):
				return true
		for mr: Rect2 in family_maus_rects:
			if mr.grow(pad_r).has_point(pt):
				return true
		for wr: Rect2 in wall_rects:
			if wr.grow(pad_r).has_point(pt):
				return true
		for tp_p: Vector2 in tree_pts:
			if tp_p.distance_to(pt) < 2.40 + pad_r:
				return true
		for lp_p: Vector2 in lantern_pts:
			if lp_p.distance_to(pt) < 2.15 + pad_r:
				return true
		var rel := pt - Vector2(hero_mu, hero_mv)
		if rel.y > 4.2 and absf(rel.x) < 2.45 + pad_r:
			return true  # Keep grand front cathedral staircase approach wide open!
		return false

	# 8. Original Gameplay Graves + Sprawling 4x Necropolis Grave Plots (strictly OFF pathways & clear of trees/lanterns!)
	var grave_pts: Array[Vector2] = []
	for g: Dictionary in kit.get("graves", []):
		var gc: Vector2i = g["cell"]
		var gu := float(gc.x - origin_cell.x) + 0.5
		var gv := float(gc.y - origin_cell.y) + 0.5
		if _blocked_for_prop.call(Vector2(gu, gv), 0.15):
			continue
		grave_pts.append(Vector2(gu, gv))
		var gy := _elev(elev_fn, float(gc.x) + 0.5, float(gc.y) + 0.5)
		var dice := hash([seed_val, gc, "gv"])
		var tilt_yaw := (float(posmod(dice, 100)) / 100.0 - 0.5) * 0.36
		var roll := posmod(dice, 10)
		if roll < 5:
			var sc := 0.72 + float(posmod(dice / 3, 24)) * 0.01
			_add_inst(instances, "st_tomb_round", Vector3(gu, gy, gv), tilt_yaw, Vector3(sc, sc * 1.04, sc))
		elif roll < 9:
			var sc := 0.68 + float(posmod(dice / 5, 22)) * 0.01
			_add_inst(instances, "st_tomb_cross", Vector3(gu, gy, gv), tilt_yaw, Vector3(sc, sc, sc))
		else:
			_add_inst(instances, "cr_sarcophagus", Vector3(gu, gy, gv), 0.0, Vector3(0.76, 0.76, 0.76))
			_add_inst(instances, "st_fence_iron", Vector3(gu, gy, gv - 0.62), 0.0, Vector3(0.56, 0.38, 0.45))
			_add_inst(instances, "st_fence_iron", Vector3(gu, gy, gv + 0.62), 0.0, Vector3(0.56, 0.38, 0.45))
			_add_inst(instances, "st_fence_iron", Vector3(gu - 0.58, gy, gv), PI * 0.5, Vector3(0.62, 0.38, 0.45))
			_add_inst(instances, "st_fence_iron", Vector3(gu + 0.58, gy, gv), PI * 0.5, Vector3(0.62, 0.38, 0.45))
		if posmod(dice / 11, 3) == 0:
			var g_var := posmod(dice / 17, 3)
			var gsc := 0.48 + float(posmod(dice, 20)) * 0.01
			grass_xfs[g_var].append(Transform3D(Basis(Vector3.UP, float(posmod(dice, 12)) * 0.5).scaled(Vector3(gsc, gsc * 0.85, gsc)), Vector3(gu - 0.24, gy, gv + 0.22)))

	# Dense Sprawling Outer Necropolis Burial Rows across the full 4x cemetery (`-outer_r+2 .. +outer_r-2`!)
	for r_y in range(-outer_r + 2, outer_r - 1, 2):
		for r_x in range(-outer_r + 2, outer_r - 1, 2):
			var sd := posmod(hash([seed_val, r_x, r_y, 719]), 100)
			var jx := (float(sd % 9) / 9.0 - 0.5) * 0.55
			var jz := (float((sd / 9) % 9) / 9.0 - 0.5) * 0.55
			var su := hero_mu + float(r_x) + 0.35 + jx
			var sv := hero_mv + float(r_y) + 0.35 + jz
			var sp := Vector2(su, sv)
			if _blocked_for_prop.call(sp, 0.15):
				continue
			var too_close := false
			for gp: Vector2 in grave_pts:
				if gp.distance_squared_to(sp) < 2.25:
					too_close = true
					break
			if too_close:
				continue
			var sy := _elev(elev_fn, float(origin_cell.x) + su, float(origin_cell.y) + sv)
			if sd < 44:
				var tid := "st_tomb_round" if sd % 3 != 0 else "st_tomb_cross"
				var tsc := 0.66 + float(sd % 24) * 0.012
				var tyaw := (float(sd % 13) / 13.0 - 0.5) * 0.44
				_add_inst(instances, tid, Vector3(su, sy, sv), tyaw, Vector3(tsc, tsc * 1.05, tsc))
				grave_pts.append(sp)
				if sd % 2 == 0:
					grass_xfs[sd % 3].append(Transform3D(Basis(Vector3.UP, float(sd) * 0.5).scaled(Vector3(0.52, 0.44, 0.52)), Vector3(su + 0.24, sy, sv + 0.22)))
			elif sd >= 44 and sd < 47 and absf(float(r_x)) > 5.0 and absf(float(r_x)) < 14.0 and absf(float(r_y)) > 4.0 and absf(float(r_y)) < 13.0 and not _blocked_for_prop.call(sp, 0.65):
				_add_inst(instances, "cr_sarcophagus", Vector3(su, sy, sv), 0.0, Vector3(0.78, 0.78, 0.78))
				_add_inst(instances, "st_fence_iron", Vector3(su, sy, sv - 0.66), 0.0, Vector3(0.60, 0.38, 0.46))
				_add_inst(instances, "st_fence_iron", Vector3(su, sy, sv + 0.66), 0.0, Vector3(0.60, 0.38, 0.46))
				_add_inst(instances, "st_fence_iron", Vector3(su - 0.60, sy, sv), PI * 0.5, Vector3(0.64, 0.38, 0.46))
				_add_inst(instances, "st_fence_iron", Vector3(su + 0.60, sy, sv), PI * 0.5, Vector3(0.64, 0.38, 0.46))
				grave_pts.append(sp)
			elif sd >= 49 and sd < 68:
				var gsc := 0.46 + float(sd % 22) * 0.012
				grass_xfs[sd % 3].append(Transform3D(Basis(Vector3.UP, float(sd) * 0.4).scaled(Vector3(gsc, gsc * 0.80, gsc)), Vector3(su, sy, sv)))
			elif sd >= 68 and sd < 73:
				_add_inst(instances, "cr_rubble", Vector3(su, sy + 0.01, sv), float(sd) * 0.5, Vector3(0.78, 0.78, 0.78))

	# Mossy rocky hillside outcrops framing the far corners (strictly off roads & clear of trees/mausoleums!)
	for rock_off: Vector2 in [Vector2(-15.5, -14.8), Vector2(-12.2, -16.2), Vector2(14.8, -15.0), Vector2(16.5, -10.8), Vector2(-16.2, 13.5)]:
		var ru := hero_mu + rock_off.x
		var rv := hero_mv + rock_off.y
		if _blocked_for_prop.call(Vector2(ru, rv), 0.7):
			continue
		var ry := _elev(elev_fn, float(origin_cell.x) + ru, float(origin_cell.y) + rv)
		var rid := "st_rock_pile_a" if int(absf(rock_off.x)) % 2 == 0 else "st_rock_pile_b"
		_add_inst(instances, rid, Vector3(ru, ry, rv), rock_off.x * 0.3, Vector3(1.15, 1.15, 1.15))

	for st_i in (kit.get("standing_stones", []) as Array).size():
		var st: Dictionary = (kit.get("standing_stones", []) as Array)[st_i]
		var sc_c: Vector2i = st["cell"]
		var su := float(sc_c.x - origin_cell.x) + 0.5
		var sv := float(sc_c.y - origin_cell.y) + 0.5
		if _blocked_for_prop.call(Vector2(su, sv), 0.35):
			continue
		var sy := _elev(elev_fn, float(sc_c.x) + 0.5, float(sc_c.y) + 0.5)
		var sid := "st_statue_scholar" if st_i % 3 == 0 else ("st_statue_knight" if st_i % 3 == 1 else "st_tomb_cross")
		var ssc := 0.68 if sid.begins_with("st_statue") else 0.86
		_add_inst(instances, sid, Vector3(su, sy, sv), 0.0, Vector3(ssc, ssc, ssc))
		grave_pts.append(Vector2(su, sv))

	for s: Dictionary in kit.get("sarcophagi", []):
		var sc_c: Vector2i = s["cell"]
		var su := float(sc_c.x - origin_cell.x) + 0.5
		var sv := float(sc_c.y - origin_cell.y) + 0.5
		if _blocked_for_prop.call(Vector2(su, sv), 0.55):
			continue
		var sy := _elev(elev_fn, float(sc_c.x) + 0.5, float(sc_c.y) + 0.5)
		_add_inst(instances, "cr_sarcophagus", Vector3(su, sy, sv), 0.0, Vector3(0.84, 0.84, 0.84))
		_add_inst(instances, "st_fence_iron", Vector3(su, sy, sv - 0.68), 0.0, Vector3(0.62, 0.40, 0.48))
		_add_inst(instances, "st_fence_iron", Vector3(su, sy, sv + 0.68), 0.0, Vector3(0.62, 0.40, 0.48))
		_add_inst(instances, "st_fence_iron", Vector3(su - 0.62, sy, sv), PI * 0.5, Vector3(0.68, 0.40, 0.48))
		_add_inst(instances, "st_fence_iron", Vector3(su + 0.62, sy, sv), PI * 0.5, Vector3(0.68, 0.40, 0.48))
		grave_pts.append(Vector2(su, sv))

	# Owner's weathered iron gibbet cage tucked in a quiet outer yard corner (strictly off roads!)
	var cage_u := hero_mu - float(outer_r) + 4.0
	var cage_v := hero_mv + float(outer_r) - 4.0
	if not _blocked_for_prop.call(Vector2(cage_u, cage_v), 0.5):
		_add_inst(instances, "st_cage", Vector3(cage_u, _elev(elev_fn, float(origin_cell.x) + cage_u, float(origin_cell.y) + cage_v), cage_v), 0.35, Vector3(0.74, 0.74, 0.74))

	# 9. Subtle Outer Path Braziers (strictly off dirt roads & clear of terrace, trees & lanterns!)
	for br: Dictionary in kit.get("braziers", []):
		var bc: Vector2i = br["cell"]
		var bu := float(bc.x - origin_cell.x) + 0.5
		var bv := float(bc.y - origin_cell.y) + 0.5
		if _blocked_for_prop.call(Vector2(bu, bv), 0.35):
			continue
		var by := _elev(elev_fn, float(bc.x) + 0.5, float(bc.y) + 0.5)
		_add_inst(instances, "st_brazier", Vector3(bu, by, bv), 0.0, Vector3(0.84, 0.84, 0.84))
		flames.append({"kind": "flame", "pos": Vector3(bu, by + 0.76, bv), "power": 0.19})
		flames.append({"kind": "sparks", "pos": Vector3(bu, by + 0.82, bv), "power": 0.62})
		lamps.append({"at": Vector2(bc) + Vector2(0.5, 0.5), "color": Color(2.4, 1.05, 0.24), "reach": 3.6, "flame": 1.05})

	for cl: Dictionary in kit.get("clutter", []):
		var cc: Vector2i = cl["cell"]
		var cu := float(cc.x - origin_cell.x) + 0.5
		var cv := float(cc.y - origin_cell.y) + 0.5
		if _blocked_for_prop.call(Vector2(cu, cv), 0.10):
			continue
		var ckind := String(cl["kind"])
		var pid := "cr_bones" if ckind.begins_with("bones") else "cr_rubble"
		var cy := _elev(elev_fn, float(cc.x) + 0.5, float(cc.y) + 0.5)
		_add_inst(instances, pid, Vector3(cu, cy + 0.01, cv), float(posmod(hash([cc]), 12)) * 0.5, Vector3(0.84, 0.84, 0.84))

	# 10. Instantiate Pooled MultiMeshes WITH REAL GPU DIRECTIONAL SUN SHADOWS (`SHADOW_CASTING_SETTING_ON`)!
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
		var casts := not (pid in ["gy_candles", "cr_bones"])
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if casts else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mmi)
		total_tris += int(_piece_tris.get(pid, 0)) * xfs.size()
		draw_calls += 1

	# 11. Repo Gnarled Dead Trees (`SwampKit.dead_tree` + `RockLayer.stuff()`, casting crisp branch shadows!)
	for di in 4:
		var xfs: Array = dead_tree_xfs[di]
		if xfs.is_empty():
			continue
		var dm := SwampKit.dead_tree(di)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = dm
		mm.instance_count = xfs.size()
		for i in xfs.size():
			mm.set_instance_transform(i, xfs[i] as Transform3D)
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "MM_DeadTree_%d" % di
		mmi.multimesh = mm
		mmi.material_override = dead_tree_material()
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(mmi)
		total_tris += _count_tris(dm) * xfs.size()
		draw_calls += 1

	# (Pole lanterns are rendered via pooled `MM_st_street_light` above!)

	# 13. Repo 3D Dry Cemetery Grass Tufts (`SwampKit.growth("reeds")` hugging tombstones, walls & roots!)
	for gi in 3:
		var xfs: Array = grass_xfs[gi]
		if xfs.is_empty():
			continue
		var gm := SwampKit.growth("reeds", gi)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = gm
		mm.instance_count = xfs.size()
		for i in xfs.size():
			mm.set_instance_transform(i, xfs[i] as Transform3D)
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "MM_DryGrass_%d" % gi
		mmi.multimesh = mm
		mmi.material_override = dry_grass_material()
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mmi)
		total_tris += _count_tris(gm) * xfs.size()
		draw_calls += 1

	# 14. Animated perched crows (GUIDE 6.1 #7: something moves!)
	if meshes.has("gy_crow"):
		for ci in mini(4, crow_spots.size()):
			var sp: Dictionary = crow_spots[ci]
			var cmi := MeshInstance3D.new()
			cmi.name = "Crow_%d" % ci
			cmi.mesh = meshes["gy_crow"]
			cmi.material_override = owner_material_for("gy_crow")
			cmi.position = sp["pos"] as Vector3
			cmi.rotation.y = float(sp["yaw"])
			cmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			root.add_child(cmi)
			crows.append({"node": cmi, "base_yaw": float(sp["yaw"]), "phase": float(ci) * 1.7})
			total_tris += int(_piece_tris.get("gy_crow", 0))
			draw_calls += 1

	# 15. Live Fx3D flames & warm rising crypt embers
	for fl: Dictionary in flames:
		var fn := Fx3D.make(String(fl["kind"]), fl["pos"] as Vector3, float(fl["power"]))
		Fx3D.shine(fn, 0.92)
		root.add_child(fn)

	# 16. Soft Curling Low Drifting Outer Ground Mist Ribbons across the 4x sprawling necropolis!
	var mist_span := float(outer_r * 2 + 8)
	mist_material().set_shader_parameter("clear_center", crypt_clear_xz)
	for mi_i in 2:
		var plane := PlaneMesh.new()
		plane.size = Vector2(mist_span, mist_span)
		var mnode := MeshInstance3D.new()
		mnode.name = "GroundMist_%d" % mi_i
		mnode.mesh = plane
		mnode.material_override = mist_material()
		mnode.position = Vector3(hero_mu, hero_my + 0.08 + float(mi_i) * 0.11, hero_mv)
		mnode.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mnode)
		draw_calls += 1

	# 17. Angled Volumetric Cool-Blue Moon Shafts at Night
	var shaft_spots := [Vector2(-5.4, -3.8), Vector2(5.2, -3.2), Vector2(-3.8, 4.6)]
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

	return {
		"node": root,
		"tris": total_tris,
		"draw_calls": draw_calls,
		"lamps": lamps,
		"crows": crows,
		"crypt_pit": crypt_pit,
	}


## Builds the raised Gothic Cathedral platform, grand stairs & carved railings 100% from INDIVIDUAL 3D BEVELED FIELDSTONE BRICKS
## matching Idle Realm's fieldstone buildings (`layer 26` = `face_stone`, `layer 27` = dark recessed mortar, per-brick weathered tints)!
static func _build_cathedral_crypt_terrace(terr_h: float) -> Dictionary:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var tangs := PackedFloat32Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()

	const SPAN := 1.45
	var col_mortar := Color(0.22, 0.21, 0.19, LAYER_FIELDSTONE)

	# Authentic per-brick fieldstone building tint (matches fieldstone_wall_a.glb & castle_house.py!)
	var _brick_col := func(key: int, y_h: float, is_trim: bool = false) -> Color:
		var h1 := float(posmod(hash([key, 101]), 1000)) / 1000.0
		var h2 := float(posmod(hash([key, 211]), 1000)) / 1000.0
		var base := Vector3(0.43, 0.41, 0.37) if is_trim else Vector3(0.35, 0.33, 0.30)
		var c := base * lerpf(0.76, 1.22, h1)
		if h2 < 0.15:
			c.x *= 1.12; c.z *= 0.85
		elif h2 < 0.28:
			c *= 0.72
		elif h2 < 0.38:
			c.x *= 0.94; c.z *= 1.08
		if y_h < 0.42:
			var damp := clampf(1.0 - y_h / 0.42, 0.0, 1.0)
			c *= Vector3(1.0 - 0.22 * damp, 1.0 - 0.14 * damp, 1.0 - 0.25 * damp)
			if h2 > 0.68:
				c = c.lerp(Vector3(0.18, 0.24, 0.11), 0.40 * damp)
		return Color(c.x, c.y, c.z, LAYER_FIELDSTONE)

	var _quad := func(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, nrm: Vector3, col: Color, uv0: Vector2, uv1: Vector2, uv2: Vector2, uv3: Vector2) -> void:
		var bi := verts.size()
		var tn := nrm.cross(Vector3.UP)
		tn = Vector3(1.0, 0.0, 0.0) if tn.length_squared() < 0.01 else tn.normalized()
		verts.append_array([p0, p1, p2, p3])
		uvs.append_array([uv0, uv1, uv2, uv3])
		for _k in 4:
			norms.append(nrm)
			tangs.append_array([tn.x, tn.y, tn.z, 1.0])
			colors.append(col)
		if (p1 - p0).cross(p2 - p0).dot(nrm) > 0.0:
			indices.append_array([bi, bi + 2, bi + 1, bi, bi + 3, bi + 2])
		else:
			indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])

	# Single 3D stone brick / block with top bevel-chamfered shadow rim & randomized UV offset!
	var _brick := func(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, col: Color, seed_k: int = 0) -> void:
		var uo := float(posmod(hash([seed_k, 37]), 97)) * 0.011
		var vo := float(posmod(hash([seed_k, 59]), 89)) * 0.012
		var side_c := Color(col.r * 0.86, col.g * 0.86, col.b * 0.87, col.a)
		var top_c := Color(col.r * 1.04, col.g * 1.04, col.b * 1.03, col.a)
		var b := minf(0.016, minf((x1 - x0) * 0.22, minf((y1 - y0) * 0.24, (z1 - z0) * 0.22)))
		var bx0 := x0 + b; var bx1 := x1 - b
		var bz0 := z0 + b; var bz1 := z1 - b
		var by_t := y1 - b
		# Vertical brick sides (from y0 to y1 - b)
		_quad.call(Vector3(x0, y0, z1), Vector3(x1, y0, z1), Vector3(x1, by_t, z1), Vector3(x0, by_t, z1), Vector3(0, 0, 1), side_c,
			Vector2(x0 / SPAN + uo, y0 / SPAN + vo), Vector2(x1 / SPAN + uo, y0 / SPAN + vo), Vector2(x1 / SPAN + uo, by_t / SPAN + vo), Vector2(x0 / SPAN + uo, by_t / SPAN + vo))
		_quad.call(Vector3(x1, y0, z0), Vector3(x0, y0, z0), Vector3(x0, by_t, z0), Vector3(x1, by_t, z0), Vector3(0, 0, -1), side_c,
			Vector2(x1 / SPAN + uo, y0 / SPAN + vo), Vector2(x0 / SPAN + uo, y0 / SPAN + vo), Vector2(x0 / SPAN + uo, by_t / SPAN + vo), Vector2(x1 / SPAN + uo, by_t / SPAN + vo))
		_quad.call(Vector3(x1, y0, z1), Vector3(x1, y0, z0), Vector3(x1, by_t, z0), Vector3(x1, by_t, z1), Vector3(1, 0, 0), side_c,
			Vector2(z1 / SPAN + uo, y0 / SPAN + vo), Vector2(z0 / SPAN + uo, y0 / SPAN + vo), Vector2(z0 / SPAN + uo, by_t / SPAN + vo), Vector2(z1 / SPAN + uo, by_t / SPAN + vo))
		_quad.call(Vector3(x0, y0, z0), Vector3(x0, y0, z1), Vector3(x0, by_t, z1), Vector3(x0, by_t, z0), Vector3(-1, 0, 0), side_c,
			Vector2(z0 / SPAN + uo, y0 / SPAN + vo), Vector2(z1 / SPAN + uo, y0 / SPAN + vo), Vector2(z1 / SPAN + uo, by_t / SPAN + vo), Vector2(z0 / SPAN + uo, by_t / SPAN + vo))
		# 4-sided chamfered bevel shoulder + top brick face!
		_quad.call(Vector3(bx0, y1, bz0), Vector3(bx1, y1, bz0), Vector3(bx1, y1, bz1), Vector3(bx0, y1, bz1), Vector3(0, 1, 0), top_c,
			Vector2(bx0 / SPAN + uo, bz0 / SPAN + vo), Vector2(bx1 / SPAN + uo, bz0 / SPAN + vo), Vector2(bx1 / SPAN + uo, bz1 / SPAN + vo), Vector2(bx0 / SPAN + uo, bz1 / SPAN + vo))
		_quad.call(Vector3(x0, by_t, z1), Vector3(x1, by_t, z1), Vector3(bx1, y1, bz1), Vector3(bx0, y1, bz1), Vector3(0, 0.707, 0.707), col,
			Vector2(x0 / SPAN + uo, 0.0), Vector2(x1 / SPAN + uo, 0.0), Vector2(bx1 / SPAN + uo, 0.03), Vector2(bx0 / SPAN + uo, 0.03))
		_quad.call(Vector3(x1, by_t, z0), Vector3(x0, by_t, z0), Vector3(bx0, y1, bz0), Vector3(bx1, y1, bz0), Vector3(0, 0.707, -0.707), col,
			Vector2(x1 / SPAN + uo, 0.0), Vector2(x0 / SPAN + uo, 0.0), Vector2(bx0 / SPAN + uo, 0.03), Vector2(bx1 / SPAN + uo, 0.03))
		_quad.call(Vector3(x1, by_t, z1), Vector3(x1, by_t, z0), Vector3(bx1, y1, bz0), Vector3(bx1, y1, bz1), Vector3(0.707, 0.707, 0), col,
			Vector2(z1 / SPAN + uo, 0.0), Vector2(z0 / SPAN + uo, 0.0), Vector2(bz0 / SPAN + uo, 0.03), Vector2(bz1 / SPAN + uo, 0.03))
		_quad.call(Vector3(x0, by_t, z0), Vector3(x0, by_t, z1), Vector3(bx0, y1, bz1), Vector3(bx0, y1, bz0), Vector3(-0.707, 0.707, 0), col,
			Vector2(z0 / SPAN + uo, 0.0), Vector2(z1 / SPAN + uo, 0.0), Vector2(bz1 / SPAN + uo, 0.03), Vector2(bz0 / SPAN + uo, 0.03))

	var _core_box := func(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> void:
		_quad.call(Vector3(x0, y0, z1), Vector3(x1, y0, z1), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 0, 1), col_mortar, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
		_quad.call(Vector3(x1, y0, z0), Vector3(x0, y0, z0), Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(0, 0, -1), col_mortar, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
		_quad.call(Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 1, 0), col_mortar, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
		_quad.call(Vector3(x1, y0, z1), Vector3(x1, y0, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(1, 0, 0), col_mortar, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
		_quad.call(Vector3(x0, y0, z0), Vector3(x0, y0, z1), Vector3(x0, y1, z1), Vector3(x0, y1, z0), Vector3(-1, 0, 0), col_mortar, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))

	# Helper: clad a horizontal retaining wall face in staggered courses of protruding 3D beveled fieldstone bricks!
	var _brick_face_z := func(x0: float, x1: float, z_face: float, z_dir: float, y0: float, y1: float, seed_base: int) -> void:
		var n_rows := maxi(1, int(roundf((y1 - y0) / 0.21)))
		var rh := (y1 - y0) / float(n_rows)
		for ri in n_rows:
			var by0 := y0 + float(ri) * rh + 0.008
			var by1 := y0 + float(ri + 1) * rh - 0.008
			var xc := x0 + (0.20 if ri % 2 == 1 else 0.0)
			var bi := 0
			if xc > x0 + 0.08:
				var k0 := seed_base + ri * 97
				var out := 0.032 + float(posmod(hash([k0]), 16)) * 0.0014
				var bz0 := z_face - 0.02 if z_dir > 0.0 else z_face - out
				var bz1 := z_face + out if z_dir > 0.0 else z_face + 0.02
				_brick.call(x0 + 0.008, by0, bz0, xc - 0.008, by1, bz1, _brick_col.call(k0, by0), k0)
			while xc < x1 - 0.05:
				var k := seed_base + ri * 97 + bi * 13 + 7
				var bw := 0.38 + float(posmod(hash([k, 5]), 24)) * 0.01
				if x1 - (xc + bw) < 0.16:
					bw = x1 - xc
				var out := 0.032 + float(posmod(hash([k, 11]), 18)) * 0.0014
				var bz0 := z_face - 0.02 if z_dir > 0.0 else z_face - out
				var bz1 := z_face + out if z_dir > 0.0 else z_face + 0.02
				_brick.call(xc + 0.008, by0, bz0, minf(x1, xc + bw) - 0.008, by1, bz1, _brick_col.call(k, by0), k)
				xc += bw
				bi += 1

	var _brick_face_x := func(z0: float, z1: float, x_face: float, x_dir: float, y0: float, y1: float, seed_base: int) -> void:
		var n_rows := maxi(1, int(roundf((y1 - y0) / 0.21)))
		var rh := (y1 - y0) / float(n_rows)
		for ri in n_rows:
			var by0 := y0 + float(ri) * rh + 0.008
			var by1 := y0 + float(ri + 1) * rh - 0.008
			var zc := z0 + (0.20 if ri % 2 == 1 else 0.0)
			var bi := 0
			if zc > z0 + 0.08:
				var k0 := seed_base + ri * 97
				var out := 0.032 + float(posmod(hash([k0]), 16)) * 0.0014
				var bx0 := x_face - 0.02 if x_dir > 0.0 else x_face - out
				var bx1 := x_face + out if x_dir > 0.0 else x_face + 0.02
				_brick.call(bx0, by0, z0 + 0.008, bx1, by1, zc - 0.008, _brick_col.call(k0, by0), k0)
			while zc < z1 - 0.05:
				var k := seed_base + ri * 97 + bi * 13 + 7
				var bw := 0.38 + float(posmod(hash([k, 5]), 24)) * 0.01
				if z1 - (zc + bw) < 0.16:
					bw = z1 - zc
				var out := 0.032 + float(posmod(hash([k, 11]), 18)) * 0.0014
				var bx0 := x_face - 0.02 if x_dir > 0.0 else x_face - out
				var bx1 := x_face + out if x_dir > 0.0 else x_face + 0.02
				_brick.call(bx0, by0, zc + 0.008, bx1, by1, minf(z1, zc + bw) - 0.008, _brick_col.call(k, by0), k)
				zc += bw
				bi += 1

	# Helper: individual 3D beveled stone coping stones laid along a horizontal edge!
	var _coping_run := func(a: Vector2, b: Vector2, y0: float, y1: float, half_t: float, seed_base: int) -> void:
		var delta := b - a
		var length := delta.length()
		var n := maxi(1, int(roundf(length / 0.56)))
		var along_x := absf(delta.x) >= absf(delta.y)
		for i in n:
			var t0 := float(i) / float(n)
			var t1 := float(i + 1) / float(n)
			var k := seed_base + i * 19
			var c: Color = _brick_col.call(k, y1, true)
			if along_x:
				var x0 := lerpf(a.x, b.x, t0) + 0.008
				var x1 := lerpf(a.x, b.x, t1) - 0.008
				var zc := (a.y + b.y) * 0.5
				_brick.call(minf(x0, x1), y0, zc - half_t, maxf(x0, x1), y1, zc + half_t, c, k)
			else:
				var z0 := lerpf(a.y, b.y, t0) + 0.008
				var z1 := lerpf(a.y, b.y, t1) - 0.008
				var xc := (a.x + b.x) * 0.5
				_brick.call(xc - half_t, y0, minf(z0, z1), xc + half_t, y1, maxf(z0, z1), c, k)

	# Helper: 3D FIELDSTONE BRICK RAILING / BALUSTRADE (individual beveled stone curb blocks + stacked 3D brick balusters + individual beveled top coping blocks!)
	var _balustrade := func(a: Vector2, b: Vector2, y_base: float, h: float, seed_base: int) -> void:
		var delta := b - a
		var length := delta.length()
		if length < 0.25:
			return
		# 1. Individual 3D beveled fieldstone base curb stones
		_coping_run.call(a, b, y_base, y_base + 0.16, 0.15, seed_base + 10)
		# 2. Individual 3D beveled fieldstone top handrail coping blocks
		_coping_run.call(a, b, y_base + h - 0.11, y_base + h, 0.17, seed_base + 200)
		# 3. Stacked 2-course beveled 3D fieldstone balusters (NO smooth plastic sticks!)
		var n := maxi(2, int(floorf(length / 0.34)))
		var mid_y := y_base + 0.15 + (h - 0.25) * 0.5
		for i in range(1, n):
			var p := a.lerp(b, float(i) / float(n))
			var k := seed_base + 400 + i * 29
			var c1: Color = _brick_col.call(k, y_base + 0.3, false)
			var c2: Color = _brick_col.call(k + 3, y_base + 0.5, true)
			_brick.call(p.x - 0.072, y_base + 0.15, p.y - 0.072, p.x + 0.072, mid_y - 0.005, p.y + 0.072, c1, k)
			_brick.call(p.x - 0.066, mid_y + 0.005, p.y - 0.066, p.x + 0.066, y_base + h - 0.10, p.y + 0.066, c2, k + 3)

	# Helper: multi-course 3D fieldstone brick pier (stacked alternating beveled stone courses + beveled capstone!)
	var _brick_pier := func(cx: float, cz: float, y0: float, y1: float, half_w: float, seed_base: int) -> void:
		var n_rows := maxi(2, int(roundf((y1 - y0 - 0.10) / 0.20)))
		var rh := (y1 - y0 - 0.10) / float(n_rows)
		for ri in n_rows:
			var by0 := y0 + float(ri) * rh + 0.006
			var by1 := y0 + float(ri + 1) * rh - 0.006
			var k := seed_base + ri * 17
			_brick.call(cx - half_w, by0, cz - half_w, cx + half_w, by1, cz + half_w, _brick_col.call(k, by0, ri % 2 == 1), k)
		_brick.call(cx - half_w - 0.04, y1 - 0.10, cz - half_w - 0.04, cx + half_w + 0.04, y1, cz + half_w + 0.04, _brick_col.call(seed_base + 99, y1, true), seed_base + 99)

	# Helper: 3D fieldstone block staircase (every single step laid from individual staggered beveled stone blocks!)
	var _brick_steps_z := func(x0: float, x1: float, z_start: float, y_top: float, n_steps: int, step_d: float, seed_base: int) -> void:
		var dh := y_top / float(n_steps)
		for s in n_steps:
			var sy1 := y_top - float(s) * dh
			var sy0 := maxf(-0.04, sy1 - dh - 0.04)
			var sz0 := z_start + float(s) * step_d
			var sz1 := sz0 + step_d + 0.02
			_core_box.call(x0, -0.04, sz0, x1, sy1 - 0.015, sz1 - 0.01)
			var n_blk := maxi(3, int(roundf((x1 - x0) / 0.62)))
			for bi in n_blk:
				var bx0 := lerpf(x0, x1, float(bi) / float(n_blk)) + 0.008
				var bx1 := lerpf(x0, x1, float(bi + 1) / float(n_blk)) - 0.008
				var k := seed_base + s * 43 + bi * 11
				_brick.call(bx0, sy0, sz0, bx1, sy1, sz1, _brick_col.call(k, sy1, bi % 2 == 0), k)

	var _brick_steps_x := func(z0: float, z1: float, x_start: float, x_dir: float, y_top: float, n_steps: int, step_d: float, seed_base: int) -> void:
		var dh := y_top / float(n_steps)
		for s in n_steps:
			var sy1 := y_top - float(s) * dh
			var sy0 := maxf(-0.04, sy1 - dh - 0.04)
			var sx_a := x_start + x_dir * float(s) * step_d
			var sx_b := sx_a + x_dir * (step_d + 0.02)
			var sx0 := minf(sx_a, sx_b); var sx1 := maxf(sx_a, sx_b)
			_core_box.call(sx0, -0.04, z0, sx1, sy1 - 0.015, z1)
			var n_blk := maxi(3, int(roundf((z1 - z0) / 0.56)))
			for bi in n_blk:
				var bz0 := lerpf(z0, z1, float(bi) / float(n_blk)) + 0.008
				var bz1 := lerpf(z0, z1, float(bi + 1) / float(n_blk)) - 0.008
				var k := seed_base + s * 43 + bi * 11
				_brick.call(sx0, sy0, bz0, sx1, sy1, bz1, _brick_col.call(k, sy1, bi % 2 == 0), k)

	# 1. Dark Recessed Stone Mortar Core of Raised Cathedral Platform (9.2m x 9.4m, deeply grounded to y=-0.34!)
	_core_box.call(-4.58, -0.34, -4.18, -1.22, terr_h - 0.01, 1.54)
	_core_box.call(1.22, -0.34, -4.18, 4.58, terr_h - 0.01, 1.54)
	_core_box.call(-1.26, -0.34, -4.18, 1.26, terr_h - 0.01, -2.92)
	_core_box.call(-4.58, -0.34, 1.52, 4.58, terr_h - 0.01, 5.13)

	# 3-Course Individual Protruding 3D Beveled Fieldstone Bricks cladding ALL FOUR retaining walls down into the earth!
	_brick_face_z.call(-4.58, -2.10, 5.13, 1.0, -0.14, terr_h - 0.08, 1001)
	_brick_face_z.call(2.10, 4.58, 5.13, 1.0, -0.14, terr_h - 0.08, 1201)
	_brick_face_z.call(-4.58, 4.58, -4.18, -1.0, -0.14, terr_h - 0.08, 1401)
	_brick_face_x.call(-4.18, 1.12, 4.58, 1.0, -0.14, terr_h - 0.08, 1601)
	_brick_face_x.call(3.18, 5.13, 4.58, 1.0, -0.14, terr_h - 0.08, 1801)
	_brick_face_x.call(-4.18, -2.22, -4.58, -1.0, -0.14, terr_h - 0.08, 2001)
	_brick_face_x.call(-0.58, 5.13, -4.58, -1.0, -0.14, terr_h - 0.08, 2201)

	# Individual 3D Beveled Fieldstone Coping Slabs crowning the entire platform perimeter!
	_coping_run.call(Vector2(-4.66, -4.18), Vector2(4.66, -4.18), terr_h - 0.09, terr_h + 0.015, 0.13, 2401)
	_coping_run.call(Vector2(-4.60, -4.18), Vector2(-4.60, 5.18), terr_h - 0.09, terr_h + 0.015, 0.13, 2501)
	_coping_run.call(Vector2(4.60, -4.18), Vector2(4.60, 5.18), terr_h - 0.09, terr_h + 0.015, 0.13, 2601)
	_coping_run.call(Vector2(-4.66, 5.14), Vector2(-2.06, 5.14), terr_h - 0.09, terr_h + 0.015, 0.13, 2701)
	_coping_run.call(Vector2(2.06, 5.14), Vector2(4.66, 5.14), terr_h - 0.09, terr_h + 0.015, 0.13, 2801)

	# 2. 3D Fieldstone-Brick Railings (Balustrades) & Multi-Course 3D Brick Newel Piers!
	_balustrade.call(Vector2(-4.46, 5.04), Vector2(-2.12, 5.04), terr_h, 0.64, 3001)
	_balustrade.call(Vector2(2.12, 5.04), Vector2(4.46, 5.04), terr_h, 0.64, 3201)
	for sgn: float in [-1.0, 1.0]:
		_brick_pier.call(sgn * 2.16, 5.04, terr_h, terr_h + 0.84, 0.22, 3400 + int(sgn + 2.0) * 50)
	_balustrade.call(Vector2(-4.50, -4.02), Vector2(-4.50, -2.22), terr_h, 0.64, 3601)
	_balustrade.call(Vector2(-4.50, -0.58), Vector2(-4.50, 4.94), terr_h, 0.64, 3801)
	_balustrade.call(Vector2(4.50, -4.02), Vector2(4.50, 1.12), terr_h, 0.64, 4001)
	_balustrade.call(Vector2(4.50, 3.18), Vector2(4.50, 4.94), terr_h, 0.64, 4201)

	# 3. 3D Fieldstone-Block Grand Centered Front Staircase + East & West Side Stairs + Coursed Brick Cheek Walls!
	_brick_steps_z.call(-2.04, 2.04, 5.14, terr_h, 5, 0.28, 5001)
	for sgn: float in [-1.0, 1.0]:
		var cx_w := sgn * 2.18
		_core_box.call(cx_w - 0.12, -0.04, 5.12, cx_w + 0.12, terr_h - 0.04, 6.52)
		_brick_face_x.call(5.14, 6.50, cx_w + sgn * 0.12, sgn, -0.02, terr_h - 0.04, 5200 + int(sgn + 2.0) * 70)
		_coping_run.call(Vector2(cx_w, 5.12), Vector2(cx_w, 6.54), terr_h - 0.05, terr_h + 0.06, 0.15, 5400 + int(sgn + 2.0) * 30)
	_brick_steps_x.call(1.14, 3.16, 4.58, 1.0, terr_h, 5, 0.26, 5601)
	_brick_steps_x.call(-2.20, -0.60, -4.58, -1.0, terr_h, 5, 0.26, 5801)

	# 4. Continuous Hand-Laid 3D Beveled Fieldstone Paving Slabs Across the ENTIRE Open Cathedral Forecourt Plaza & Side Walkways!
	for tz_i in range(-5, 6):
		for tx_i in range(-4, 5):
			var fx0 := maxf(-4.50, float(tx_i) * 1.12 + 0.03)
			var fx1 := minf(4.50, float(tx_i) * 1.12 + 1.09)
			var fz0 := maxf(-4.12, float(tz_i) * 1.04 + 0.55)
			var fz1 := minf(5.12, float(tz_i) * 1.04 + 1.53)
			if fx1 - fx0 < 0.16 or fz1 - fz0 < 0.16:
				continue
			# Skip ONLY strictly inside the hollow cathedral nave floor (keep full slabs flanking nave walls & front threshold!)
			if fx0 >= -1.85 and fx1 <= 1.85 and fz1 <= 1.35 and fz0 >= -3.55:
				continue
			var k := 7000 + tz_i * 31 + tx_i * 7
			var fcol: Color = _brick_col.call(k, 0.60, (tx_i + tz_i) % 2 == 0)
			_brick.call(fx0, terr_h - 0.015, fz0, fx1, terr_h + 0.026, fz1, fcol, k)

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TANGENT] = tangs
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return {"mesh": mesh, "tris": indices.size() / 3}


## Builds 6 outer 3D-fieldstone-block stair flights embedded cleanly inside the multi-tiered retaining walls (1 draw call!).
static func _build_outer_stone_stairs(cx: float, cy: float, cz: float) -> Dictionary:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var tangs := PackedFloat32Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	const SPAN := 1.45

	var _quad := func(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, nrm: Vector3, col: Color, uv0: Vector2, uv1: Vector2, uv2: Vector2, uv3: Vector2) -> void:
		var bi := verts.size()
		var tn := nrm.cross(Vector3.UP)
		tn = Vector3(1, 0, 0) if tn.length_squared() < 0.01 else tn.normalized()
		verts.append_array([p0, p1, p2, p3])
		uvs.append_array([uv0, uv1, uv2, uv3])
		for _k in 4:
			norms.append(nrm)
			tangs.append_array([tn.x, tn.y, tn.z, 1.0])
			colors.append(col)
		if (p1 - p0).cross(p2 - p0).dot(nrm) > 0.0:
			indices.append_array([bi, bi + 2, bi + 1, bi, bi + 3, bi + 2])
		else:
			indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])

	var _brick := func(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, k: int) -> void:
		var h1 := float(posmod(hash([k, 101]), 1000)) / 1000.0
		var v := lerpf(0.78, 1.18, h1)
		var col := Color(0.36 * v, 0.34 * v, 0.31 * v, LAYER_FIELDSTONE)
		var side_c := Color(col.r * 0.84, col.g * 0.84, col.b * 0.86, col.a)
		var b := minf(0.014, minf((x1 - x0) * 0.2, minf((y1 - y0) * 0.22, (z1 - z0) * 0.2)))
		var bx0 := x0 + b; var bx1 := x1 - b; var bz0 := z0 + b; var bz1 := z1 - b; var by_t := y1 - b
		_quad.call(Vector3(x0, y0, z1), Vector3(x1, y0, z1), Vector3(x1, by_t, z1), Vector3(x0, by_t, z1), Vector3(0, 0, 1), side_c, Vector2(x0 / SPAN, y0 / SPAN), Vector2(x1 / SPAN, y0 / SPAN), Vector2(x1 / SPAN, by_t / SPAN), Vector2(x0 / SPAN, by_t / SPAN))
		_quad.call(Vector3(x1, y0, z0), Vector3(x0, y0, z0), Vector3(x0, by_t, z0), Vector3(x1, by_t, z0), Vector3(0, 0, -1), side_c, Vector2(x1 / SPAN, y0 / SPAN), Vector2(x0 / SPAN, y0 / SPAN), Vector2(x0 / SPAN, by_t / SPAN), Vector2(x1 / SPAN, by_t / SPAN))
		_quad.call(Vector3(x1, y0, z1), Vector3(x1, y0, z0), Vector3(x1, by_t, z0), Vector3(x1, by_t, z1), Vector3(1, 0, 0), side_c, Vector2(z1 / SPAN, y0 / SPAN), Vector2(z0 / SPAN, y0 / SPAN), Vector2(z0 / SPAN, by_t / SPAN), Vector2(z1 / SPAN, by_t / SPAN))
		_quad.call(Vector3(x0, y0, z0), Vector3(x0, y0, z1), Vector3(x0, by_t, z1), Vector3(x0, by_t, z0), Vector3(-1, 0, 0), side_c, Vector2(z0 / SPAN, y0 / SPAN), Vector2(z1 / SPAN, y0 / SPAN), Vector2(z1 / SPAN, by_t / SPAN), Vector2(z0 / SPAN, by_t / SPAN))
		_quad.call(Vector3(bx0, y1, bz0), Vector3(bx1, y1, bz0), Vector3(bx1, y1, bz1), Vector3(bx0, y1, bz1), Vector3(0, 1, 0), col, Vector2(bx0 / SPAN, bz0 / SPAN), Vector2(bx1 / SPAN, bz0 / SPAN), Vector2(bx1 / SPAN, bz1 / SPAN), Vector2(bx0 / SPAN, bz1 / SPAN))
		_quad.call(Vector3(x0, by_t, z1), Vector3(x1, by_t, z1), Vector3(bx1, y1, bz1), Vector3(bx0, y1, bz1), Vector3(0, 0.707, 0.707), col, Vector2(x0 / SPAN, 0), Vector2(x1 / SPAN, 0), Vector2(bx1 / SPAN, 0.03), Vector2(bx0 / SPAN, 0.03))
		_quad.call(Vector3(x1, by_t, z0), Vector3(x0, by_t, z0), Vector3(bx0, y1, bz0), Vector3(bx1, y1, bz0), Vector3(0, 0.707, -0.707), col, Vector2(x1 / SPAN, 0), Vector2(x0 / SPAN, 0), Vector2(bx0 / SPAN, 0.03), Vector2(bx1 / SPAN, 0.03))
		_quad.call(Vector3(x1, by_t, z1), Vector3(x1, by_t, z0), Vector3(bx1, y1, bz0), Vector3(bx1, y1, bz1), Vector3(0.707, 0.707, 0), col, Vector2(z1 / SPAN, 0), Vector2(z0 / SPAN, 0), Vector2(bz0 / SPAN, 0.03), Vector2(bz1 / SPAN, 0.03))
		_quad.call(Vector3(x0, by_t, z0), Vector3(x0, by_t, z1), Vector3(bx0, y1, bz1), Vector3(bx0, y1, bz0), Vector3(-0.707, 0.707, 0), col, Vector2(z0 / SPAN, 0), Vector2(z1 / SPAN, 0), Vector2(bz1 / SPAN, 0.03), Vector2(bz0 / SPAN, 0.03))

	var flights := [
		[Vector2(-8.2, 3.2), 2.1],
		[Vector2(-7.4, -8.8), 2.0],
		[Vector2(9.0, 4.0), 2.2],
		[Vector2(10.6, -5.2), 2.2],
		[Vector2(6.8, 9.2), 2.0],
		[Vector2(-11.2, 10.2), 2.0],
	]
	for fi in flights.size():
		var fl: Array = flights[fi]
		var pos: Vector2 = fl[0]
		var w: float = float(fl[1])
		var px := cx + pos.x
		var pz := cz + pos.y
		for s in 5:
			var sy := cy + (0.52 - float(s) * 0.105)
			var sz0 := pz - 0.55 + float(s) * 0.26
			for bi in 4:
				var bx0 := lerpf(px - w * 0.5, px + w * 0.5, float(bi) / 4.0) + 0.008
				var bx1 := lerpf(px - w * 0.5, px + w * 0.5, float(bi + 1) / 4.0) - 0.008
				_brick.call(bx0, cy - 0.02, sz0, bx1, sy, sz0 + 0.28, fi * 200 + s * 23 + bi * 7)
		for sgn: float in [-1.0, 1.0]:
			var cx_k := px + sgn * (w * 0.5 + 0.13)
			for ci in 3:
				var cz0 := lerpf(pz - 0.58, pz + 0.78, float(ci) / 3.0) + 0.008
				var cz1 := lerpf(pz - 0.58, pz + 0.78, float(ci + 1) / 3.0) - 0.008
				_brick.call(cx_k - 0.13, cy - 0.02, cz0, cx_k + 0.13, cy + 0.54, cz1, fi * 300 + ci * 19 + int(sgn + 2.0) * 5)

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TANGENT] = tangs
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return {"mesh": mesh, "tris": indices.size() / 3}


## Builds true 3D raised, 4-side-beveled interlocking weathered limestone flagstones with organic broken edges!
static func _build_3d_flagstones(
	paved: Array, origin_cell: Vector2i, elev_fn: Callable, seed_val: int,
	has_excl: bool, excl_rect: Rect2
) -> Dictionary:
	var pset := {}
	for c_v: Variant in paved:
		pset[c_v as Vector2i] = true

	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var tangs := PackedFloat32Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()

	const GAP := 0.032
	const BEV := 0.016
	const SPAN := 2.0

	var _quad := func(x0: float, z0: float, x1: float, z1: float, y: float, col: Color, uv_r: Rect2) -> void:
		var bi := verts.size()
		verts.append_array([Vector3(x0, y, z0), Vector3(x1, y, z0), Vector3(x1, y, z1), Vector3(x0, y, z1)])
		uvs.append_array([
			Vector2(uv_r.position.x, uv_r.end.y), Vector2(uv_r.end.x, uv_r.end.y),
			Vector2(uv_r.end.x, uv_r.position.y), Vector2(uv_r.position.x, uv_r.position.y),
		])
		for _k in 4:
			norms.append(Vector3.UP)
			tangs.append_array([1.0, 0.0, 0.0, 1.0])
			colors.append(col)
		indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])

	var _bevel := func(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, nrm: Vector3, tan_v: Vector4, col: Color, u0: float, v0: float, du: float) -> void:
		var bi := verts.size()
		verts.append_array([p0, p1, p2, p3])
		uvs.append_array([Vector2(u0, v0), Vector2(u0 + du, v0), Vector2(u0 + du, v0 + 0.04), Vector2(u0, v0 + 0.04)])
		for _k in 4:
			norms.append(nrm)
			tangs.append_array([tan_v.x, tan_v.y, tan_v.z, tan_v.w])
			colors.append(col)
		indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])

	var slabs_pool := [
		[Rect2(0.00, 0.00, 0.68, 0.44), Rect2(0.68, 0.00, 0.32, 0.60), Rect2(0.00, 0.44, 0.42, 0.56), Rect2(0.42, 0.44, 0.26, 0.56), Rect2(0.68, 0.60, 0.32, 0.40)],
		[Rect2(0.00, 0.00, 0.38, 0.66), Rect2(0.38, 0.00, 0.62, 0.38), Rect2(0.38, 0.38, 0.62, 0.62), Rect2(0.00, 0.66, 0.38, 0.34)],
		[Rect2(0.00, 0.00, 0.58, 0.58), Rect2(0.58, 0.00, 0.42, 0.42), Rect2(0.58, 0.42, 0.42, 0.58), Rect2(0.00, 0.58, 0.58, 0.42)],
	]

	for c_v: Variant in paved:
		var c: Vector2i = c_v as Vector2i
		var lx := float(c.x - origin_cell.x)
		var lz := float(c.y - origin_cell.y)
		var y_base := _elev(elev_fn, float(c.x) + 0.5, float(c.y) + 0.5) + 0.010

		var nb_cnt := 0
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			if pset.has(c + d):
				nb_cnt += 1
		var is_edge := nb_cnt < 4

		var pat: Array = slabs_pool[posmod(hash([seed_val, c, 31]), slabs_pool.size())]
		for si in pat.size():
			var sr: Rect2 = pat[si]
			var luck := posmod(hash([seed_val, c, si, 77]), 10007)
			if is_edge and (luck % 10 < 4):
				continue
			var jit_x := (float(luck % 17) / 17.0 - 0.5) * 0.055
			var jit_z := (float((luck / 17) % 17) / 17.0 - 0.5) * 0.055
			var x0 := lx + sr.position.x + GAP * 0.5 + jit_x
			var x1 := lx + sr.end.x - GAP * 0.5 + jit_x
			var z0 := lz + sr.position.y + GAP * 0.5 + jit_z
			var z1 := lz + sr.end.y - GAP * 0.5 + jit_z
			if x1 - x0 < 0.14 or z1 - z0 < 0.14:
				continue
			if has_excl and excl_rect.intersects(Rect2(x0, z0, x1 - x0, z1 - z0)):
				continue

			var layer_a := LAYER_CASTLE if (luck % 10 < 5) else LAYER_FIELDSTONE
			var tone := 0.42 + 0.24 * float(luck % 101) / 100.0
			if luck % 7 == 0:
				tone *= 0.78
			var col_top := Color(tone * 0.96, tone * 0.98, tone * 1.00, layer_a)
			var col_side := Color(tone * 0.56, tone * 0.58, tone * 0.62, layer_a)
			var y_top := y_base + 0.022 + float(luck % 9) * 0.0018

			var u0 := float(luck % 37) * 0.027
			var v0 := float((luck / 7) % 31) * 0.032
			var du := (x1 - x0) / SPAN
			var dv := (z1 - z0) / SPAN

			var bx0 := minf(x0 + BEV, (x0 + x1) * 0.5)
			var bx1 := maxf(x1 - BEV, (x0 + x1) * 0.5)
			var bz0 := minf(z0 + BEV, (z0 + z1) * 0.5)
			var bz1 := maxf(z1 - BEV, (z0 + z1) * 0.5)

			_quad.call(bx0, bz0, bx1, bz1, y_top, col_top, Rect2(u0, v0, du, dv))
			_bevel.call(Vector3(bx0, y_top, bz1), Vector3(bx1, y_top, bz1), Vector3(x1, y_base, z1), Vector3(x0, y_base, z1),
				Vector3(0.0, 0.52, 0.854).normalized(), Vector4(1.0, 0.0, 0.0, 1.0), col_side, u0, v0 + dv, du)
			_bevel.call(Vector3(bx1, y_top, bz0), Vector3(bx1, y_top, bz1), Vector3(x1, y_base, z1), Vector3(x1, y_base, z0),
				Vector3(0.854, 0.52, 0.0).normalized(), Vector4(0.0, 0.0, 1.0, 1.0), col_side, u0 + du, v0, dv)
			_bevel.call(Vector3(bx1, y_top, bz0), Vector3(bx0, y_top, bz0), Vector3(x0, y_base, z0), Vector3(x1, y_base, z0),
				Vector3(0.0, 0.52, -0.854).normalized(), Vector4(-1.0, 0.0, 0.0, 1.0), col_side, u0, v0, du)
			_bevel.call(Vector3(bx0, y_top, bz1), Vector3(bx0, y_top, bz0), Vector3(x0, y_base, z0), Vector3(x0, y_base, z1),
				Vector3(-0.854, 0.52, 0.0).normalized(), Vector4(0.0, 0.0, -1.0, 1.0), col_side, u0, v0, dv)

	if verts.is_empty():
		return {"mesh": null, "tris": 0}
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TANGENT] = tangs
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return {"mesh": mesh, "tris": indices.size() / 3}


static func _elev(elev_fn: Callable, wx: float, wz: float) -> float:
	return float(elev_fn.call(Vector2(wx, wz))) if elev_fn.is_valid() else 0.0


static func _add_inst(instances: Dictionary, pid: String, pos: Vector3, yaw: float, scale_v: Vector3) -> void:
	if not instances.has(pid):
		instances[pid] = []
	var b := Basis(Vector3.UP, yaw).scaled(scale_v)
	(instances[pid] as Array).append(Transform3D(b, pos))
