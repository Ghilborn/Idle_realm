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

## 100% seamless procedural weathered cemetery ground: dusty rutted dirt tracks, dark olive-brown dry grass,
## mossy pockets, analytic micro-pebble/cobble bump normals, real GPU directional sun shadow reception (`light()` + `ATTENUATION`),
## and clean `crypt_pit_rect` cutout — ZERO tile seams at any zoom!
const YARD_GROUND_SHADER := """
shader_type spatial;
render_mode ambient_light_disabled, blend_mix, depth_draw_opaque, cull_back;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform vec4 crypt_pit_rect = vec4(999.0, 999.0, -999.0, -999.0);
uniform vec2 terrace_center = vec2(0.5, -2.5);

varying vec3 wp;
varying vec3 lp;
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
	const mat2 R = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));
	float v = n2(p) * 0.50;
	p = R * p * 2.13 + vec2(7.1, 3.4);
	v += n2(p) * 0.28;
	p = R * p * 2.11 + vec2(-3.3, 5.7);
	v += n2(p) * 0.14;
	p = R * p * 2.07 + vec2(1.9, -4.1);
	v += n2(p) * 0.08;
	return v;
}
float ground_h(vec2 p) {
	const mat2 R = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));
	float h = n2(p * 3.4) * 0.44;
	p = R * p;
	h += n2(p * 8.6 + 4.2) * 0.36;
	p = R * p;
	h += n2(p * 19.5 - 2.1) * 0.20;
	return h;
}

void vertex() {
	lp = VERTEX;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	uv0 = UV;
}

void fragment() {
	// Clean rectangular cutout underneath the sunken cathedral crypt stairwell so steps sink deep into earth!
	if (lp.x > crypt_pit_rect.x && lp.x < crypt_pit_rect.z && lp.z > crypt_pit_rect.y && lp.z < crypt_pit_rect.w) {
		discard;
	}

	vec3 at = wp;
	float blk = 1.0;
	if (w3_voxel > 0.0) {
		vec2 c = floor(wp.xz / w3_voxel);
		at.xz = (c + 0.5) * w3_voxel;
		blk = 0.88 + 0.24 * h21(c);
	}
	vec2 d = (uv0 - 0.5) * 2.0;
	float rim = smoothstep(1.0, 0.82, max(abs(d.x), abs(d.y)));

	// Organic winding worn dirt track looping around the cathedral terrace + leading South to the gate!
	vec2 rel = lp.xz - terrace_center;
	float ring_d = abs(length(rel * vec2(0.88, 0.82)) - 5.15 + (fbm(at.xz * 0.35) - 0.5) * 1.4);
	float south_path = abs(rel.x + (fbm(at.xz * 0.42 + 3.1) - 0.5) * 1.35) * (rel.y > 2.0 ? 1.0 : 4.0);
	float on_track = max(smoothstep(1.65, 0.25, ring_d), smoothstep(1.45, 0.20, south_path));

	float m_macro = fbm(at.xz * 0.32 + 2.4);
	float m_tuft = fbm(at.xz * 1.85 + 5.2);
	float m_rut = fbm(at.xz * vec2(1.4, 0.55) + 4.3);
	float grit = ground_h(at.xz);
	float pebble = smoothstep(0.66, 0.84, grit);
	float moss_patch = smoothstep(0.56, 0.78, fbm(at.xz * 0.72 - 7.4));

	// Analytic micro-bump normal so live sun rakes across every pebble, rut & dirt clod!
	float eps = 0.045;
	float gx = ground_h(at.xz + vec2(eps, 0.0)) - ground_h(at.xz - vec2(eps, 0.0));
	float gz = ground_h(at.xz + vec2(0.0, eps)) - ground_h(at.xz - vec2(0.0, eps));
	vec3 wn = normalize(vec3(-gx * 1.85, 1.0, -gz * 1.85));
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);

	// Reference-matched rich dark cemetery palette: weathered olive-brown turf + rocky dusty dirt path + dark mud ruts + pale cobbles!
	vec3 grass_dark = vec3(0.095, 0.125, 0.058) * (0.65 + 0.75 * m_tuft);
	vec3 grass_dry = vec3(0.165, 0.165, 0.088) * (0.70 + 0.65 * m_tuft);
	vec3 grass_c = mix(grass_dark, grass_dry, smoothstep(0.32, 0.72, m_tuft));
	vec3 dirt_path = vec3(0.215, 0.175, 0.132) * (0.62 + 0.76 * grit);
	vec3 mud_rut = vec3(0.090, 0.072, 0.056) * (0.75 + 0.50 * grit);
	vec3 gravel_c = vec3(0.31, 0.30, 0.27);

	float dirt_w = clamp(smoothstep(0.38, 0.72, m_macro) * 0.62 + on_track * 0.82, 0.0, 1.0);
	vec3 alb = mix(grass_c, dirt_path, dirt_w);
	alb = mix(alb, vec3(0.085, 0.135, 0.055), moss_patch * (1.0 - on_track * 0.7) * 0.42);
	alb = mix(alb, mud_rut, smoothstep(0.52, 0.78, m_rut) * (0.38 + on_track * 0.38));
	alb = mix(alb, gravel_c, pebble * (0.28 + on_track * 0.35));
	alb *= (0.78 + 0.42 * grit) * blk;

	vec3 sky_eff = max(w3_sky, vec3(0.030, 0.048, 0.090));
	vec3 lit_amb = sky_eff * 0.78 + w3_sun * (1.0 - w3_live_sun) * (0.12 + max(-w3_sun_dir.y, 0.0));

	vec2 g = (at.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
	vec3 lamp_raw = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * ge.x * ge.y;
	lamp_raw *= 1.0 - 0.80 * smoothstep(0.34, 0.54, w3_sky.g);
	vec3 lamp = lamp_raw / (vec3(1.0) + lamp_raw * 0.34);

	const vec3 GREY = vec3(0.30, 0.55, 0.15);
	float night = smoothstep(0.34, 0.14, w3_sky.g);
	float dark = night * 0.74;
	dark *= dot(lit_amb, GREY) / (dot(lit_amb, GREY) + 1.6 * dot(lamp, GREY) + 0.02);
	alb = mix(alb, dot(alb, GREY) * vec3(0.60, 0.86, 1.38), dark);

	ALBEDO = alb;
	ROUGHNESS = 0.90;
	SPECULAR = 0.16;
	EMISSION = alb * (lit_amb + lamp);
	ALPHA = clamp(rim, 0.0, 1.0);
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
		// True pointed gothic arch shape (zero flat rectangular cutoff!) fitting cleanly inside st_mausoleum's stone arch!
		// uv0.y: 0 = top of quad, 1 = bottom threshold on QuadMesh
		float y_up = 1.0 - uv0.y;  // 0 at bottom step, 1 at arch apex
		float ax = abs(uv0.x - 0.5) * 2.0;  // 0 at center, 1 at side jambs
		// Pointed gothic arch half-width tapers smoothly above springline y_up = 0.54
		float t_arch = clamp((y_up - 0.54) / 0.44, 0.0, 1.0);
		float half_w = sqrt(max(1.0 - t_arch * t_arch, 0.0)) * (1.0 - 0.18 * t_arch);
		float inside = 1.0 - smoothstep(half_w - 0.08, half_w + 0.02, ax);
		inside *= smoothstep(0.0, 0.06, y_up) * smoothstep(0.99, 0.92, y_up);
		if (inside < 0.02) {
			discard;
		}
		// Deep shadowed cavernous rim -> molten crimson-orange inner fire -> golden-amber fiery throat near bottom center!
		float rim_depth = clamp((half_w - ax) / max(half_w, 0.01), 0.0, 1.0);
		float w = fbm(vec2(uv0.x * 4.5, y_up * 3.8 - mist_time * 0.65));
		float w2 = fbm(vec2(uv0.x * 9.0 + 3.1, y_up * 6.5 - mist_time * 1.05));
		float throat = exp(-pow(ax * 1.45, 2.0)) * exp(-pow((y_up - 0.32) * 1.75, 2.0));
		float heat = clamp(throat * 0.95 + rim_depth * (0.25 + 0.55 * w) * (1.0 - y_up * 0.55) + w2 * 0.18, 0.0, 1.0);

		vec3 col_cavern = vec3(0.06, 0.025, 0.018);
		vec3 col_crimson = vec3(0.78, 0.16, 0.02);
		vec3 col_orange = vec3(1.85, 0.58, 0.08);
		vec3 col_gold = vec3(2.55, 1.45, 0.42);
		vec3 col = mix(col_cavern, col_crimson, smoothstep(0.08, 0.36, heat));
		col = mix(col, col_orange, smoothstep(0.32, 0.68, heat));
		col = mix(col, col_gold, smoothstep(0.66, 0.96, heat));
		// Subtle eerie spectral green haze curling right at the bottom threshold (meeting the emerald stair mist!)
		float green_lip = smoothstep(0.24, 0.0, y_up) * (0.38 + 0.45 * w);
		col = mix(col, vec3(0.45, 0.92, 0.46), green_lip * 0.45);
		// Crisp silhouetted dark wrought-iron gothic fanlight bars across the upper arch (y_up > 0.60)
		float bar_x = smoothstep(0.055, 0.022, abs(fract(uv0.x * 5.0 + 0.5) - 0.5));
		float bar_y = smoothstep(0.032, 0.012, abs(y_up - 0.62));
		float iron_mask = max(bar_x * smoothstep(0.58, 0.63, y_up), bar_y);
		col = mix(col, vec3(0.04, 0.03, 0.025), iron_mask * 0.88);

		ALBEDO = col * mix(0.88, 1.18, night);
		ALPHA = clamp(inside * 0.96, 0.0, 0.98);
	} else {
		// Delicate wispy spectral emerald-jade mist spilling out of the fiery doorway and curling over the steps!
		// Low-to-medium alpha keeps EVERY chiseled stone step crisp and readable underneath!
		vec2 d = (uv0 - 0.5) * 2.0;
		float shape = smoothstep(1.0, 0.20, length(d * vec2(1.02, 0.92)));
		float w1 = fbm(wp.xz * 1.35 + vec2(mist_time * 0.14, mist_time * 0.24));
		float w2 = fbm(wp.xz * 2.85 + vec2(-mist_time * 0.10, mist_time * 0.18) + 9.2);
		float cloud = smoothstep(0.38, 0.84, w1 * 0.58 + w2 * 0.42);
		// Warm fiery amber right at the doorway threshold (uv0.y near 0), shifting to eerie emerald-jade down the sunken steps (uv0.y near 1)!
		vec3 col_door = vec3(1.55, 0.72, 0.18);
		vec3 col_mist = vec3(0.38, 0.94, 0.52);
		vec3 col = mix(col_door, col_mist, smoothstep(0.08, 0.58, uv0.y));
		ALBEDO = col * mix(0.76, 1.15, night);
		ALPHA = clamp(shape * cloud * mix(0.30, 0.48, night), 0.0, 0.50);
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
	for arr: Array in [CR_FURNISH_PIECES, CR_STUB_PIECES, GY_PROP_PIECES, GY_OWNER_OUT, GY_OWNER_BIG, GY_OWNER_FINE]:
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
	var m := SetLibrary.set_material("library")
	SetLibrary.outside(m)
	var skin: PackedInt32Array = m.get_shader_parameter("skin")
	skin[2] = 64
	skin[3] = 79
	skin[24] = 64
	skin[27] = 64
	m.set_shader_parameter("skin", skin)
	m.set_shader_parameter("stored", false)
	# Activate stone_hue on ALL stone layers (`all_stone = true`) so terrace, balustrades, steps, flagstones & walls match brooding dark weathered gothic granite!
	m.set_shader_parameter("all_stone", true)
	m.set_shader_parameter("stone_hue", Vector4(0.40, 0.42, 0.39, 0.84))
	_kit_stone_mat = m
	return m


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


static func yard_material() -> ShaderMaterial:
	if _yard_mat != null:
		return _yard_mat
	var sh := Shader.new()
	sh.code = YARD_GROUND_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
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
	var built := build_cemetery_node(data, origin_cell, elev_fn)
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

static func build_cemetery_node(poi: Dictionary, origin_cell: Vector2i, elev_fn: Callable = Callable()) -> Dictionary:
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

	var seed_val := hash([origin_cell.x, origin_cell.y, "graveyard3d_v6"])
	var radius: int = int(poi.get("radius", 8))

	# 1. GRAND CENTERPIECE: Owner's Sculpted Cathedral Mausoleum (`st_mausoleum` 1.20x) on a Raised Balustraded
	#    Weathered Stone Terrace + 3 Wide Flights of Stone Steps + Sunken Fiery-Orange/Spectral-Mist Crypt Stairwell!
	var maus: Dictionary = kit.get("mausoleum", {})
	var crypt_clear_xz := Vector2(0.5, -1.5)
	var crypt_pit := Rect2()
	var terrace_clear := Rect2()
	var has_crypt_pit := false
	if not maus.is_empty():
		var mu := float(maus["center_u"]) - float(origin_cell.x) + 0.5
		var mv := float(maus["center_v"]) - float(origin_cell.y) + 0.5
		var my := _elev(elev_fn, float(maus["center_u"]) + 0.5, float(maus["center_v"]) + 0.5)
		const TERR_H := 0.54
		crypt_clear_xz = Vector2(mu, mv + 2.8)
		# Sunken crypt stairwell cut cleanly in front of the cathedral mausoleum's arched +Z doorway!
		crypt_pit = Rect2(mu - 0.94, mv + 1.48, 1.88, 2.38)
		terrace_clear = Rect2(mu - 3.9, mv - 3.6, 7.8, 8.2)
		has_crypt_pit = true

		# Hero raised cathedral terrace, carved gothic balustrades, 3 wide stair flights & sunken descending crypt stairwell!
		var terr_built := _build_cathedral_crypt_terrace(TERR_H)
		var terr_mi := MeshInstance3D.new()
		terr_mi.name = "MM_gy_crypt_entrance"
		terr_mi.mesh = terr_built.mesh
		terr_mi.material_override = kit_stone_material()
		terr_mi.position = Vector3(mu, my, mv)
		terr_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(terr_mi)
		total_tris += int(terr_built.tris)
		draw_calls += 1

		# Owner's finished sculpted gothic cathedral mausoleum seated squarely atop the raised stone terrace!
		_add_inst(instances, "st_mausoleum", Vector3(mu, my + TERR_H - 0.03, mv - 0.85), 0.0, Vector3(1.18, 1.18, 1.18))
		# Carved gothic stone piers framing the 4 terrace corners + sunken stairwell front piers!
		for c_off: Vector2 in [Vector2(-3.25, -3.15), Vector2(3.25, -3.15), Vector2(-3.25, 3.85), Vector2(3.25, 3.85)]:
			_add_inst(instances, "fieldstone_pier", Vector3(mu + c_off.x + 0.14, my + TERR_H, mv + c_off.y + 0.14), 0.0, Vector3(0.95, 1.02, 0.95))
		for s_off: Vector2 in [Vector2(-1.08, 3.92), Vector2(1.08, 3.92)]:
			_add_inst(instances, "castlestone_pier", Vector3(mu + s_off.x, my + TERR_H + 0.28, mv + s_off.y), 0.0, Vector3(0.72, 0.82, 0.72))

		# Recessed pointed-gothic-arch fiery crypt portal tucked cleanly INSIDE st_mausoleum's carved stone arch jambs (mv + 1.08 vs outer stone arch mv + 1.27, cleanly clearing inner wood at mv + 1.00!)
		var door_qm := QuadMesh.new()
		door_qm.size = Vector2(1.38, 2.46)
		var door_mi := MeshInstance3D.new()
		door_mi.name = "CryptDoorGlow"
		door_mi.mesh = door_qm
		door_mi.material_override = portal_material(true)
		door_mi.position = Vector3(mu, my + TERR_H + 1.32, mv + 1.08)
		door_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(door_mi)
		draw_calls += 1

		# Delicate curling spectral emerald-amber mist spilling from the fiery doorway over the crisp chiseled stone steps!
		for sm_i in 2:
			var sm_pm := PlaneMesh.new()
			sm_pm.size = Vector2(2.15, 2.55)
			var sm_mi := MeshInstance3D.new()
			sm_mi.name = "CryptStepMist_%d" % sm_i
			sm_mi.mesh = sm_pm
			sm_mi.material_override = portal_material(false)
			sm_mi.position = Vector3(mu, my + 0.08 + float(sm_i) * 0.22, mv + 2.74)
			sm_mi.rotation.x = 0.34
			sm_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(sm_mi)
			draw_calls += 1

		# Rank-1 winning fiery orange dungeon glow radiating out of the mausoleum doorway + eerie pale-green stairwell accent!
		var glow_w := Vector2(float(maus["center_u"]) + 0.5, float(maus["center_v"]) + 2.55)
		lamps.append({"at": glow_w, "color": Color(5.6, 1.85, 0.26), "reach": 6.6, "flame": 1.65})
		lamps.append({"at": glow_w + Vector2(0.0, 1.25), "color": Color(0.85, 2.35, 1.05), "reach": 3.4, "flame": 0.90})
		flames.append({"kind": "sparks", "pos": Vector3(mu, my + TERR_H + 0.45, mv + 1.85), "power": 1.05})

	# 2. Weathered Cemetery Ground (dusty dirt tracks, dry olive grass, cobbles, real GPU shadows & pit cutout!)
	var yard_span := float(radius * 2 + 2)
	var yard_plane := PlaneMesh.new()
	yard_plane.size = Vector2(yard_span, yard_span)
	var yard_mi := MeshInstance3D.new()
	yard_mi.name = "GraveyardGround"
	yard_mi.mesh = yard_plane
	var ym := yard_material().duplicate() as ShaderMaterial
	if has_crypt_pit:
		ym.set_shader_parameter("crypt_pit_rect", Vector4(
			crypt_pit.position.x - 0.5, crypt_pit.position.y - 0.5,
			crypt_pit.end.x - 0.5, crypt_pit.end.y - 0.5
		))
		ym.set_shader_parameter("terrace_center", Vector2(terrace_clear.get_center().x - 0.5, terrace_clear.get_center().y - 0.5))
	yard_mi.material_override = ym
	yard_mi.position = Vector3(0.5, _elev(elev_fn, float(origin_cell.x), float(origin_cell.y)) + 0.012, 0.5)
	yard_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(yard_mi)
	total_tris += 2
	draw_calls += 1

	# 3. Broken-Edge 3D Beveled Interlocking Weathered Limestone Flagstones (`paved_cells`, excluding cathedral terrace!)
	var paved: Array = kit.get("paved_cells", [])
	if not paved.is_empty():
		var built_paving := _build_3d_flagstones(paved, origin_cell, elev_fn, seed_val, has_crypt_pit, terrace_clear)
		if built_paving.mesh != null:
			var pmi := MeshInstance3D.new()
			pmi.name = "FlagstoneAvenue"
			pmi.mesh = built_paving.mesh
			pmi.material_override = kit_stone_material()
			pmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(pmi)
			total_tris += int(built_paving.tris)
			draw_calls += 1

	# 4. Outer Family Mausoleums (Owner's finished TRELLIS `st_mausoleum` at smaller 0.58x scale — clear of main terrace!)
	for fm: Dictionary in kit.get("mausoleums", []):
		var fu := float(fm["u"]) - float(origin_cell.x) + 0.5
		var fv := float(fm["v"]) - float(origin_cell.y) + 0.5
		if has_crypt_pit and terrace_clear.grow(1.4).has_point(Vector2(fu, fv)):
			continue
		var fy := _elev(elev_fn, float(fm["u"]) + 0.5, float(fm["v"]) + 0.5)
		var fkind := String(fm.get("kind", "mausoleum_small_L"))
		var yaw := PI * 0.5 if fkind.ends_with("_R") else 0.0
		_add_inst(instances, "st_mausoleum", Vector3(fu, fy, fv), yaw, Vector3(0.58, 0.58, 0.58))

	# 5. South Open Wrought-Iron Gate (Owner's `st_fence_iron_open` from Fences3D!) + Tall `castlestone_pier` Gate Pillars!
	var gate: Dictionary = kit.get("gate", {})
	if not gate.is_empty():
		var gc: Vector2i = gate["cell"]
		var gu := float(gc.x - origin_cell.x) + 0.5
		var gv := float(gc.y - origin_cell.y) + 0.5
		var gy := _elev(elev_fn, float(gc.x) + 0.5, float(gc.y) + 0.5)
		_add_inst(instances, "st_fence_iron_open", Vector3(gu, gy, gv), 0.0, Vector3(0.82, 0.88, 0.88))
		_add_inst(instances, "castlestone_pier", Vector3(gu - 1.92, gy + 0.52, gv), 0.0, Vector3(1.12, 1.42, 1.12))
		_add_inst(instances, "castlestone_pier", Vector3(gu + 1.92, gy + 0.52, gv), 0.0, Vector3(1.12, 1.42, 1.12))

	# 6. Perimeter Ruined Mossy Stone Walls (`fieldstone_stub`) + Owner's Crisp High-Detail `st_fence_iron` + Heavy `fieldstone_pier`s!
	var crow_spots: Array[Dictionary] = []
	for f: Dictionary in kit.get("fences", []):
		var fc: Vector2i = f["cell"]
		var fkind := String(f["kind"])
		var fu := float(fc.x - origin_cell.x) + 0.5
		var fv := float(fc.y - origin_cell.y) + 0.5
		if has_crypt_pit and terrace_clear.grow(-0.15).has_point(Vector2(fu, fv)):
			continue
		var fy := _elev(elev_fn, float(fc.x) + 0.5, float(fc.y) + 0.5)
		var fdice := posmod(hash([seed_val, fc]), 4)
		var stub_id := "fieldstone_stub_a" if fdice % 2 == 0 else "fieldstone_stub_b"
		if fkind == "iron_fence_post":
			_add_inst(instances, "fieldstone_pier", Vector3(fu + 0.16, fy + 0.04, fv + 0.16), 0.0, Vector3(1.18, 1.62, 1.18))
			if posmod(hash([seed_val, fc]), 4) == 0:
				crow_spots.append({"pos": Vector3(fu, fy + 1.50, fv), "yaw": float(posmod(hash([fc]), 12)) * 0.52})
		elif fkind == "iron_fence_L":
			_add_inst(instances, stub_id, Vector3(fu, fy, fv), 0.0, Vector3(1.02, 1.32, 1.15))
			# High-detail crisp wrought-iron spear fence (zero LOD webbing!), placed at natural full span!
			if posmod(fc.x, 2) == 0:
				_add_inst(instances, "st_fence_iron", Vector3(fu + 0.5, fy + 0.42, fv), 0.0, Vector3(0.98, 0.66, 0.78))
		elif fkind == "iron_fence_R":
			_add_inst(instances, stub_id, Vector3(fu, fy, fv), PI * 0.5, Vector3(1.02, 1.32, 1.15))
			if posmod(fc.y, 2) == 0:
				_add_inst(instances, "st_fence_iron", Vector3(fu, fy + 0.42, fv + 0.5), PI * 0.5, Vector3(0.98, 0.66, 0.78))
		# Dry cemetery grass tufts & mossy rubble hugging the perimeter stone wall foot!
		if fdice <= 1:
			var g_var := posmod(hash([fc, 9]), 3)
			var gsc := 0.52 + float(posmod(hash([fc, 3]), 20)) * 0.01
			grass_xfs[g_var].append(Transform3D(Basis(Vector3.UP, float(fdice) * 1.1).scaled(Vector3(gsc, gsc * 0.80, gsc)), Vector3(fu + 0.16, fy, fv + 0.24)))
		if posmod(hash([fc, 23]), 7) == 0:
			_add_inst(instances, "cr_rubble", Vector3(fu - 0.18, fy + 0.01, fv + 0.28), float(fdice) * 0.9, Vector3(0.68, 0.68, 0.68))

	# 7. Dense Sculpted Stone Tombstone Clusters (100% Owner's `st_tomb_round`, `st_tomb_cross`, `cr_sarcophagus` — ZERO ugly wood slabs!)
	for g: Dictionary in kit.get("graves", []):
		var gc: Vector2i = g["cell"]
		var gu := float(gc.x - origin_cell.x) + 0.5
		var gv := float(gc.y - origin_cell.y) + 0.5
		if has_crypt_pit and terrace_clear.grow(0.35).has_point(Vector2(gu, gv)):
			continue
		var gy := _elev(elev_fn, float(gc.x) + 0.5, float(gc.y) + 0.5)
		var dice := hash([seed_val, gc, "gv"])
		var tilt_yaw := (float(posmod(dice, 100)) / 100.0 - 0.5) * 0.34
		var roll := posmod(dice, 10)
		if roll < 5:
			var sc := 0.72 + float(posmod(dice / 3, 24)) * 0.01
			_add_inst(instances, "st_tomb_round", Vector3(gu, gy, gv), tilt_yaw, Vector3(sc, sc * 1.04, sc))
		elif roll < 9:
			var sc := 0.68 + float(posmod(dice / 5, 22)) * 0.01
			_add_inst(instances, "st_tomb_cross", Vector3(gu, gy, gv), tilt_yaw, Vector3(sc, sc, sc))
		else:
			# Occasional noble stone sarcophagus wrapped in a miniature wrought-iron family plot fence (crisp high-detail spear bars!)
			_add_inst(instances, "cr_sarcophagus", Vector3(gu, gy, gv), 0.0, Vector3(0.76, 0.76, 0.76))
			_add_inst(instances, "st_fence_iron", Vector3(gu, gy, gv - 0.62), 0.0, Vector3(0.56, 0.38, 0.45))
			_add_inst(instances, "st_fence_iron", Vector3(gu, gy, gv + 0.62), 0.0, Vector3(0.56, 0.38, 0.45))
			_add_inst(instances, "st_fence_iron", Vector3(gu - 0.58, gy, gv), PI * 0.5, Vector3(0.62, 0.38, 0.45))
			_add_inst(instances, "st_fence_iron", Vector3(gu + 0.58, gy, gv), PI * 0.5, Vector3(0.62, 0.38, 0.45))
		# Organic secondary smaller headstone or dry grass tussock tucked beside weathered graves!
		if posmod(dice / 11, 3) == 0:
			var g_var := posmod(dice / 17, 3)
			var gsc := 0.46 + float(posmod(dice, 20)) * 0.01
			grass_xfs[g_var].append(Transform3D(Basis(Vector3.UP, float(posmod(dice, 12)) * 0.5).scaled(Vector3(gsc, gsc * 0.85, gsc)), Vector3(gu - 0.24, gy, gv + 0.22)))
		if posmod(dice / 13, 8) == 0:
			_add_inst(instances, "gy_candles", Vector3(gu + 0.26, gy + 0.01, gv + 0.28), float(posmod(dice, 6)), Vector3.ONE)
			flames.append({"kind": "flame", "pos": Vector3(gu + 0.26, gy + 0.26, gv + 0.28), "power": 0.055})

	# 8. Gnarled Multi-Branch Dead Trees (REUSING Repo's `SwampKit.dead_tree` + `RockLayer.stuff()`!), Standing Stones & Sarcophagi!
	for t: Dictionary in kit.get("trees", []):
		var tc: Vector2i = t["cell"]
		var tu := float(tc.x - origin_cell.x) + 0.5
		var tv := float(tc.y - origin_cell.y) + 0.5
		if has_crypt_pit and terrace_clear.grow(1.95).has_point(Vector2(tu, tv)):
			continue
		var ty := _elev(elev_fn, float(tc.x) + 0.5, float(tc.y) + 0.5)
		var tdice := posmod(hash([seed_val, tc]), 1000)
		var variant := tdice % 4
		var sc := 0.85 + float(tdice % 28) * 0.012
		var yaw := float(tdice % 16) * 0.39
		dead_tree_xfs[variant].append(Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3(sc, sc, sc)), Vector3(tu, ty - 0.05, tv)))
		# Dry grass tufts & mossy rocks clutching the tree roots
		grass_xfs[variant % 3].append(Transform3D(Basis(Vector3.UP, yaw + 0.8).scaled(Vector3(0.68, 0.55, 0.68)), Vector3(tu + 0.35, ty, tv + 0.28)))
		_add_inst(instances, "cr_rubble", Vector3(tu - 0.42, ty + 0.01, tv + 0.32), yaw, Vector3(0.74, 0.74, 0.74))

	# Additional framing gnarled dead oaks in outer yard corners (clear of terrace!) for iconic cemetery silhouettes & long branch shadows!
	var extra_trees := [Vector2(-float(radius) + 2.4, -float(radius) + 3.2), Vector2(float(radius) - 2.3, float(radius) - 3.6), Vector2(-float(radius) + 2.8, float(radius) - 3.2)]
	for eti in extra_trees.size():
		var ep: Vector2 = extra_trees[eti]
		if has_crypt_pit and terrace_clear.grow(2.1).has_point(ep):
			continue
		var ey := _elev(elev_fn, float(origin_cell.x) + ep.x, float(origin_cell.y) + ep.y)
		var sc := 0.88 + float(eti) * 0.09
		dead_tree_xfs[eti % 4].append(Transform3D(Basis(Vector3.UP, float(eti) * 1.9 + 0.4).scaled(Vector3(sc, sc, sc)), Vector3(ep.x, ey - 0.05, ep.y)))
		grass_xfs[eti % 3].append(Transform3D(Basis(Vector3.UP, float(eti)).scaled(Vector3(0.66, 0.54, 0.66)), Vector3(ep.x + 0.32, ey, ep.y + 0.25)))

	# Additional organic cemetery grass tufts, weathered stone clusters & dense sentinel tombstones across open yard quadrants!
	for r_y in range(-radius + 2, radius - 1, 2):
		for r_x in range(-radius + 2, radius - 1, 2):
			var su := float(r_x) + 0.5
			var sv := float(r_y) + 0.5
			if has_crypt_pit and terrace_clear.grow(0.95).has_point(Vector2(su, sv)):
				continue
			var sd := posmod(hash([seed_val, r_x, r_y, 313]), 100)
			var sy := _elev(elev_fn, float(origin_cell.x) + su, float(origin_cell.y) + sv)
			if sd < 34:
				var gsc := 0.44 + float(sd % 24) * 0.012
				var jx := (float(sd % 7) / 7.0 - 0.5) * 0.65
				var jz := (float((sd / 7) % 7) / 7.0 - 0.5) * 0.65
				grass_xfs[sd % 3].append(Transform3D(Basis(Vector3.UP, float(sd) * 0.4).scaled(Vector3(gsc, gsc * 0.82, gsc)), Vector3(su + jx, sy, sv + jz)))
			elif sd >= 34 and sd < 52 and absf(su) > 1.8:
				var tid := "st_tomb_round" if sd % 2 == 0 else "st_tomb_cross"
				var tsc := 0.62 + float(sd % 18) * 0.012
				var jx2 := (float(sd % 5) / 5.0 - 0.5) * 0.45
				var jz2 := (float((sd / 5) % 5) / 5.0 - 0.5) * 0.45
				_add_inst(instances, tid, Vector3(su + jx2, sy, sv + jz2), (float(sd % 11) / 11.0 - 0.5) * 0.42, Vector3(tsc, tsc, tsc))
			elif sd >= 52 and sd < 58:
				_add_inst(instances, "cr_rubble", Vector3(su, sy + 0.01, sv), float(sd) * 0.5, Vector3(0.70, 0.70, 0.70))

	for st_i in (kit.get("standing_stones", []) as Array).size():
		var st: Dictionary = (kit.get("standing_stones", []) as Array)[st_i]
		var sc_c: Vector2i = st["cell"]
		var su := float(sc_c.x - origin_cell.x) + 0.5
		var sv := float(sc_c.y - origin_cell.y) + 0.5
		if has_crypt_pit and terrace_clear.grow(0.55).has_point(Vector2(su, sv)):
			continue
		var sy := _elev(elev_fn, float(sc_c.x) + 0.5, float(sc_c.y) + 0.5)
		# Use owner's carved gothic statues & tall stone crosses instead of smooth pale monoliths!
		var sid := "st_statue_scholar" if st_i % 3 == 0 else ("st_statue_knight" if st_i % 3 == 1 else "st_tomb_cross")
		var ssc := 0.68 if sid.begins_with("st_statue") else 0.86
		_add_inst(instances, sid, Vector3(su, sy, sv), 0.0, Vector3(ssc, ssc, ssc))

	for s: Dictionary in kit.get("sarcophagi", []):
		var sc_c: Vector2i = s["cell"]
		var su := float(sc_c.x - origin_cell.x) + 0.5
		var sv := float(sc_c.y - origin_cell.y) + 0.5
		if has_crypt_pit and terrace_clear.grow(0.4).has_point(Vector2(su, sv)):
			continue
		var sy := _elev(elev_fn, float(sc_c.x) + 0.5, float(sc_c.y) + 0.5)
		_add_inst(instances, "cr_sarcophagus", Vector3(su, sy, sv), 0.0, Vector3(0.84, 0.84, 0.84))
		# Miniature iron grave plot enclosure around noble sarcophagi (crisp high-detail spear bars!)
		_add_inst(instances, "st_fence_iron", Vector3(su, sy, sv - 0.68), 0.0, Vector3(0.62, 0.40, 0.48))
		_add_inst(instances, "st_fence_iron", Vector3(su, sy, sv + 0.68), 0.0, Vector3(0.62, 0.40, 0.48))
		_add_inst(instances, "st_fence_iron", Vector3(su - 0.62, sy, sv), PI * 0.5, Vector3(0.68, 0.40, 0.48))
		_add_inst(instances, "st_fence_iron", Vector3(su + 0.62, sy, sv), PI * 0.5, Vector3(0.68, 0.40, 0.48))

	# Owner's weathered iron gibbet cage tucked in a quiet outer yard corner
	var cage_u := float(-radius + 2) + 0.5
	var cage_v := float(radius - 2) + 0.5
	_add_inst(instances, "st_cage", Vector3(cage_u, _elev(elev_fn, float(origin_cell.x) + cage_u, float(origin_cell.y) + cage_v), cage_v), 0.35, Vector3(0.74, 0.74, 0.74))

	# 9. Blazing Dark Wrought-Iron Braziers (`models_fine`, `own_fire`!) & Repo Crooked Cemetery Lantern Posts (`SwampKit.lantern()`)!
	for br: Dictionary in kit.get("braziers", []):
		var bc: Vector2i = br["cell"]
		var bu := float(bc.x - origin_cell.x) + 0.5
		var bv := float(bc.y - origin_cell.y) + 0.5
		if has_crypt_pit and terrace_clear.has_point(Vector2(bu, bv)):
			# Seat terrace braziers cleanly ON the raised terrace beside the cathedral steps!
			var by_t := _elev(elev_fn, float(bc.x) + 0.5, float(bc.y) + 0.5) + 0.54
			_add_inst(instances, "st_brazier", Vector3(bu, by_t, bv), 0.0, Vector3(0.86, 0.86, 0.86))
			flames.append({"kind": "flame", "pos": Vector3(bu, by_t + 0.76, bv), "power": 0.21})
			flames.append({"kind": "sparks", "pos": Vector3(bu, by_t + 0.84, bv), "power": 0.72})
			lamps.append({"at": Vector2(bc) + Vector2(0.5, 0.5), "color": Color(2.8, 1.15, 0.26), "reach": 3.8, "flame": 1.15})
			continue
		var by := _elev(elev_fn, float(bc.x) + 0.5, float(bc.y) + 0.5)
		_add_inst(instances, "st_brazier", Vector3(bu, by, bv), 0.0, Vector3(0.88, 0.88, 0.88))
		flames.append({"kind": "flame", "pos": Vector3(bu, by + 0.78, bv), "power": 0.21})
		flames.append({"kind": "sparks", "pos": Vector3(bu, by + 0.85, bv), "power": 0.72})
		lamps.append({"at": Vector2(bc) + Vector2(0.5, 0.5), "color": Color(2.8, 1.15, 0.26), "reach": 3.8, "flame": 1.15})

	for lp: Dictionary in kit.get("lanterns", []):
		var lc: Vector2i = lp["cell"]
		var lu := float(lc.x - origin_cell.x) + 0.5
		var lv := float(lc.y - origin_cell.y) + 0.5
		if has_crypt_pit and terrace_clear.has_point(Vector2(lu, lv)):
			continue
		var ly := _elev(elev_fn, float(lc.x) + 0.5, float(lc.y) + 0.5)
		lantern_xfs.append(Transform3D(Basis(Vector3.UP, 0.25), Vector3(lu, ly, lv)))
		flames.append({"kind": "flame", "pos": Vector3(lu, ly, lv) + Basis(Vector3.UP, 0.25) * SwampKit.LAMP, "power": 0.14})
		lamps.append({"at": Vector2(lc) + Vector2(0.5, 0.5), "color": Color(3.0, 1.45, 0.38), "reach": 4.2, "flame": 1.05})

	for cl: Dictionary in kit.get("clutter", []):
		var cc: Vector2i = cl["cell"]
		var cu := float(cc.x - origin_cell.x) + 0.5
		var cv := float(cc.y - origin_cell.y) + 0.5
		if has_crypt_pit and terrace_clear.has_point(Vector2(cu, cv)):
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

	# 12. Repo Crooked Cemetery Lantern Posts (`SwampKit.lantern()` + `RockLayer.stuff()`)
	if not lantern_xfs.is_empty():
		var lm := SwampKit.lantern()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = lm
		mm.instance_count = lantern_xfs.size()
		for i in lantern_xfs.size():
			mm.set_instance_transform(i, lantern_xfs[i])
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "MM_CemeteryLantern"
		mmi.multimesh = mm
		mmi.material_override = RockLayer.stuff()
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(mmi)
		total_tris += _count_tris(lm) * lantern_xfs.size()
		draw_calls += 1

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

	# 16. Soft Curling Low Drifting Outer Ground Mist Ribbons (visible at dusk & midnight!)
	var mist_span := float(radius * 2 + 4)
	mist_material().set_shader_parameter("clear_center", crypt_clear_xz)
	for mi_i in 2:
		var plane := PlaneMesh.new()
		plane.size = Vector2(mist_span, mist_span)
		var mnode := MeshInstance3D.new()
		mnode.name = "GroundMist_%d" % mi_i
		mnode.mesh = plane
		mnode.material_override = mist_material()
		mnode.position = Vector3(0.5, _elev(elev_fn, float(origin_cell.x), float(origin_cell.y)) + 0.08 + float(mi_i) * 0.11, 0.5)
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


## Builds the raised gothic cathedral mausoleum terrace matching graveyard_ref_cathedral_crypt.jpg:
## - Raised coursed stone retaining terrace (y = 0..terr_h, x = [-3.35..+3.35], z = [-3.25..+3.95]) with 3D beveled stone coping
## - Carved stone gothic balustrades (bottom curb, individual square-chamfered stone balusters, overhanging stone rail!)
## - 3 wide flights of chiseled weathered stone terrace steps (South-West front, East side, West side!)
## - Deep brick-lined sunken crypt stairwell cut right in front of st_mausoleum's +Z gothic doorway (x=[-0.92..+0.92], z=[+1.52..+3.84])
##   with 9 wide weathered stone steps descending deep into the crypt & low flanking stone balustrades!
static func _build_cathedral_crypt_terrace(terr_h: float) -> Dictionary:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var tangs := PackedFloat32Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()

	const SPAN := 1.35
	var col_wall := Color(0.52, 0.54, 0.56, LAYER_CRYPT)
	var col_deck := Color(0.56, 0.58, 0.60, LAYER_CASTLE)
	var col_cope := Color(0.64, 0.66, 0.68, LAYER_CASTLE)
	var col_bal := Color(0.60, 0.62, 0.64, LAYER_CASTLE)
	var col_step := Color(0.68, 0.70, 0.72, LAYER_CASTLE)
	var col_riser := Color(0.40, 0.42, 0.45, LAYER_CRYPT)
	var col_pit_hi := Color(0.58, 0.59, 0.60, LAYER_CRYPT)
	var col_pit_lo := Color(0.20, 0.24, 0.22, LAYER_CRYPT)

	var _quad := func(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, nrm: Vector3, c0: Color, c1: Color, c2: Color, c3: Color, uv0: Vector2, uv1: Vector2, uv2: Vector2, uv3: Vector2) -> void:
		var bi := verts.size()
		var tn := nrm.cross(Vector3.UP)
		if tn.length_squared() < 0.01:
			tn = Vector3(1.0, 0.0, 0.0)
		else:
			tn = tn.normalized()
		verts.append_array([p0, p1, p2, p3])
		uvs.append_array([uv0, uv1, uv2, uv3])
		colors.append_array([c0, c1, c2, c3])
		for _k in 4:
			norms.append(nrm)
			tangs.append_array([tn.x, tn.y, tn.z, 1.0])
		if (p1 - p0).cross(p2 - p0).dot(nrm) > 0.0:
			indices.append_array([bi, bi + 2, bi + 1, bi, bi + 3, bi + 2])
		else:
			indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])

	var _box := func(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, col: Color, top_c: Color = Color(-1, 0, 0)) -> void:
		var tc := col if top_c.r < 0.0 else top_c
		_quad.call(Vector3(x0, y0, z1), Vector3(x1, y0, z1), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 0, 1), col, col, col, col,
			Vector2(x0 / SPAN, y0 / SPAN), Vector2(x1 / SPAN, y0 / SPAN), Vector2(x1 / SPAN, y1 / SPAN), Vector2(x0 / SPAN, y1 / SPAN))
		_quad.call(Vector3(x1, y0, z0), Vector3(x0, y0, z0), Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(0, 0, -1), col, col, col, col,
			Vector2(x1 / SPAN, y0 / SPAN), Vector2(x0 / SPAN, y0 / SPAN), Vector2(x0 / SPAN, y1 / SPAN), Vector2(x1 / SPAN, y1 / SPAN))
		_quad.call(Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 1, 0), tc, tc, tc, tc,
			Vector2(x0 / SPAN, z0 / SPAN), Vector2(x1 / SPAN, z0 / SPAN), Vector2(x1 / SPAN, z1 / SPAN), Vector2(x0 / SPAN, z1 / SPAN))
		_quad.call(Vector3(x1, y0, z1), Vector3(x1, y0, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(1, 0, 0), col, col, col, col,
			Vector2(z1 / SPAN, y0 / SPAN), Vector2(z0 / SPAN, y0 / SPAN), Vector2(z0 / SPAN, y1 / SPAN), Vector2(z1 / SPAN, y1 / SPAN))
		_quad.call(Vector3(x0, y0, z0), Vector3(x0, y0, z1), Vector3(x0, y1, z1), Vector3(x0, y1, z0), Vector3(-1, 0, 0), col, col, col, col,
			Vector2(z0 / SPAN, y0 / SPAN), Vector2(z1 / SPAN, y0 / SPAN), Vector2(z1 / SPAN, y1 / SPAN), Vector2(z0 / SPAN, y1 / SPAN))

	# Helper: carved gothic stone balustrade run (plinth curb + repeating stone balusters + overhanging handrail!)
	var _balustrade := func(a: Vector2, b: Vector2, y_base: float, h: float) -> void:
		var delta := b - a
		var length := delta.length()
		if length < 0.25:
			return
		var along_x := absf(delta.x) >= absf(delta.y)
		var x0 := minf(a.x, b.x)
		var x1 := maxf(a.x, b.x)
		var z0 := minf(a.y, b.y)
		var z1 := maxf(a.y, b.y)
		if along_x:
			var zc := (a.y + b.y) * 0.5
			_box.call(x0, y_base, zc - 0.14, x1, y_base + 0.14, zc + 0.14, col_wall, col_cope)
			_box.call(x0 - 0.02, y_base + h - 0.10, zc - 0.16, x1 + 0.02, y_base + h, zc + 0.16, col_bal, col_cope)
			var n := maxi(2, int(floorf(length / 0.30)))
			for i in range(1, n):
				var bx := lerpf(x0, x1, float(i) / float(n))
				_box.call(bx - 0.055, y_base + 0.13, zc - 0.055, bx + 0.055, y_base + h - 0.09, zc + 0.055, col_bal)
		else:
			var xc := (a.x + b.x) * 0.5
			_box.call(xc - 0.14, y_base, z0, xc + 0.14, y_base + 0.14, z1, col_wall, col_cope)
			_box.call(xc - 0.16, y_base + h - 0.10, z0 - 0.02, xc + 0.16, y_base + h, z1 + 0.02, col_bal, col_cope)
			var n := maxi(2, int(floorf(length / 0.30)))
			for i in range(1, n):
				var bz := lerpf(z0, z1, float(i) / float(n))
				_box.call(xc - 0.055, y_base + 0.13, bz - 0.055, xc + 0.055, y_base + h - 0.09, bz + 0.055, col_bal)

	# 1. Raised Stone Terrace Retaining Blocks surrounding the sunken crypt stairwell pit ([-0.94..+0.94, +1.50..+3.86])!
	# North main platform supporting st_mausoleum (z = -3.25..+1.52)
	_box.call(-3.35, -0.05, -3.25, 3.35, terr_h, 1.52, col_wall, col_deck)
	# West front terrace wing beside the sunken stairwell (x = -3.35..-0.92, z = +1.50..+3.95)
	_box.call(-3.35, -0.05, 1.50, -0.92, terr_h, 3.95, col_wall, col_deck)
	# East front terrace wing beside the sunken stairwell (x = +0.92..+3.35, z = +1.50..+3.95)
	_box.call(0.92, -0.05, 1.50, 3.35, terr_h, 3.95, col_wall, col_deck)
	# South narrow lip framing the front mouth of the sunken stairwell (z = +3.84..+4.10)
	_box.call(-1.15, -0.05, 3.84, 1.15, terr_h, 4.08, col_wall, col_cope)
	# Crisp overhanging cornice coping band running around the top perimeter of the terrace retaining wall!
	_box.call(-3.42, terr_h - 0.08, -3.32, 3.42, terr_h + 0.01, -3.16, col_cope, col_cope)
	_box.call(-3.42, terr_h - 0.08, -3.25, -3.26, terr_h + 0.01, 4.02, col_cope, col_cope)
	_box.call(3.26, terr_h - 0.08, -3.25, 3.42, terr_h + 0.01, 4.02, col_cope, col_cope)
	_box.call(-3.42, terr_h - 0.08, 3.86, 3.42, terr_h + 0.01, 4.04, col_cope, col_cope)

	# 2. Carved Gothic Stone Balustrades framing the raised terrace & sunken crypt stairwell!
	# Left & Right balustrades tightly hugging the sunken descending crypt stairwell (matching reference image!)
	_balustrade.call(Vector2(-1.08, 1.56), Vector2(-1.08, 3.86), terr_h, 0.56)
	_balustrade.call(Vector2(1.08, 1.56), Vector2(1.08, 3.86), terr_h, 0.56)
	# Front South terrace balustrades (leaving a wide grand stair opening on South-West & South-East!)
	_balustrade.call(Vector2(-3.20, 3.84), Vector2(-2.65, 3.84), terr_h, 0.62)
	_balustrade.call(Vector2(1.22, 3.84), Vector2(3.20, 3.84), terr_h, 0.62)
	# West & East terrace balustrades (leaving wide side stair opening on East!)
	_balustrade.call(Vector2(-3.24, -3.05), Vector2(-3.24, 3.74), terr_h, 0.62)
	_balustrade.call(Vector2(3.24, -3.05), Vector2(3.24, 0.70), terr_h, 0.62)
	_balustrade.call(Vector2(3.24, 2.35), Vector2(3.24, 3.74), terr_h, 0.62)

	# 3. Wide Grand Flights of Weathered Stone Terrace Steps (South-West front + East side -> matching reference!)
	# South-West front flight (x = [-2.68..-1.16], descending South from z=+3.96 to z=+4.92)
	for s in 4:
		var sy := terr_h - float(s + 1) * (terr_h / 4.0)
		var sz0 := 3.94 + float(s) * 0.25
		var sz1 := sz0 + 0.28
		_box.call(-2.68, -0.02, sz0, -1.16, sy + (terr_h / 4.0), sz1, col_riser, col_step)
	# East side grand flight (z = [+0.72..+2.32], descending East from x=+3.34 to x=+4.30)
	for s in 4:
		var sy := terr_h - float(s + 1) * (terr_h / 4.0)
		var sx0 := 3.32 + float(s) * 0.25
		var sx1 := sx0 + 0.28
		_box.call(sx0, -0.02, 0.72, sx1, sy + (terr_h / 4.0), 2.32, col_riser, col_step)

	# 1b. Hand-laid weathered 3D stone paving slabs across the visible terrace deck (kills flat smooth deck look!)
	for tz_i in range(-3, 4):
		for tx_i in range(-3, 3):
			var fx0 := float(tx_i) * 1.08 + 0.04
			var fx1 := fx0 + 1.00
			var fz0 := float(tz_i) * 0.98 + 0.54
			var fz1 := fz0 + 0.90
			if fz1 > 3.82 or fz0 < -3.15 or fx0 < -3.25 or fx1 > 3.25:
				continue
			# Skip slabs inside the sunken stairwell pit [-0.96..+0.96, +1.50..+3.88] or buried under st_mausoleum
			if fx1 > -0.96 and fx0 < 0.96 and fz1 > 1.50:
				continue
			if fx1 > -1.75 and fx0 < 1.75 and fz1 < 1.35 and fz0 > -3.10:
				continue
			var shade := 0.58 + float(posmod(hash([tx_i, tz_i, 19]), 28)) * 0.01
			var fcol := Color(shade, shade * 1.02, shade * 1.05, LAYER_CASTLE if (tx_i + tz_i) % 2 == 0 else LAYER_FIELDSTONE)
			_box.call(fx0, terr_h - 0.01, fz0, fx1, terr_h + 0.022, fz1, col_riser, fcol)

	# 4. Sunken Brick-Lined Crypt Stairwell Directly in Front of `st_mausoleum`'s Gothic Archway!
	#    Matches graveyard_ref_cathedral_crypt.jpg 1:1: starts DEEP SUNKEN at the front (+Z=+3.78, y=-0.46m, filled with
	#    eerie curling emerald mist!) and CLIMBS UP NORTH (-Z) across 9 wide weathered stone steps right into the fiery
	#    arched cathedral mausoleum doorway (z=+1.60, y=+0.54m) — EVERY SINGLE STEP 100% VISIBLE FROM SE CAMERA!!
	_quad.call(Vector3(-0.92, -0.65, 1.52), Vector3(-0.92, -0.65, 3.84), Vector3(-0.92, terr_h, 3.84), Vector3(-0.92, terr_h, 1.52),
		Vector3(1, 0, 0), col_pit_lo, col_pit_lo, col_pit_hi, col_pit_hi,
		Vector2(1.52 / SPAN, -0.65 / SPAN), Vector2(3.84 / SPAN, -0.65 / SPAN), Vector2(3.84 / SPAN, terr_h / SPAN), Vector2(1.52 / SPAN, terr_h / SPAN))
	_quad.call(Vector3(0.92, -0.65, 3.84), Vector3(0.92, -0.65, 1.52), Vector3(0.92, terr_h, 1.52), Vector3(0.92, terr_h, 3.84),
		Vector3(-1, 0, 0), col_pit_lo, col_pit_lo, col_pit_hi, col_pit_hi,
		Vector2(3.84 / SPAN, -0.65 / SPAN), Vector2(1.52 / SPAN, -0.65 / SPAN), Vector2(1.52 / SPAN, terr_h / SPAN), Vector2(3.84 / SPAN, terr_h / SPAN))
	# Sunken misty bottom landing floor at the front of the stairwell (y = -0.34m)
	_quad.call(Vector3(-0.92, -0.34, 1.52), Vector3(0.92, -0.34, 1.52), Vector3(0.92, -0.34, 3.84), Vector3(-0.92, -0.34, 3.84),
		Vector3(0, 1, 0), col_pit_lo, col_pit_lo, col_pit_lo, col_pit_lo, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
	# 9 crisp high-contrast chiseled weathered stone steps RISING from the sunken misty pit (z=+3.52, y=-0.24m) UP INTO the fiery cathedral doorway (z=+1.56, y=+0.52m)!
	for s in 9:
		var sy_top := -0.24 + float(s) * 0.095
		var sz_f := 3.52 - float(s) * 0.220
		var sz_b := sz_f - 0.245
		var fade := 1.0 - float(s) / 9.0
		var st_c := Color(0.78, 0.79, 0.81, LAYER_CASTLE).lerp(col_pit_lo, fade * 0.30)
		var rs_c := Color(0.28, 0.30, 0.33, LAYER_CRYPT).lerp(col_pit_lo, fade * 0.35)
		_box.call(-0.91, -0.36, sz_b, 0.91, sy_top, sz_f, rs_c, st_c)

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
