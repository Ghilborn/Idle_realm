class_name Cave3D
extends WorldLayer3D
## AAA Sculpted Underground Cavern & Mine Geometry (S5-10: docs/plans/world_rebuild/stages/stage_5.md, mine_redesign.md).
##
## Built per 16x16 chunk on a worker thread from a plain-data snapshot:
## - Watertight undulating 3D cavern floor with real finite-difference normals + recessed dark backing core & pitch-black
##   void cap stitched bit-for-bit across chunk borders.
## - Blender-sculpted, Cycles-AO-baked modular rock kit instanced via pooled MultiMeshInstance3D:
##     * mi_rock_cliff_a/b/c: interlocking sharp-cleaved ~1.5-cell fractured back-wall cliff columns + 45-deg inside corners.
##     * mi_rock_rim_a/b/c: jagged broken ~0.4-cell low foreground front rims (zero smooth ribbons!).
##     * mi_rock_boulder_a/b/c: heavy 60/30/10 angular wall-foot boulder & rubble piles burying every wall-floor seam.
##     * mi_rock_scree_a/b: scattered 3D angular floor scree/pebbles along wall margins & natural open pockets.
##     * mi_rock_stalag_a/b: multi-tiered fluted limestone stalagmite spires tucked into recesses & corners.
## - Owner's existing TRELLIS rock piles (st_rock_pile_a.glb, st_rock_pile_b.glb) integrated into deep wide alcoves.
## - Strictly keeps every walkable cell's inner 60% ([0.2, 0.8]) unobstructed across all generated cave and mine layouts.

const CONFIG_PATH := "res://data/world3d/dungeons3d.json"
const SHADER := preload("res://shaders/world3d/cave.gdshader")
const ROCK_KIT_SHADER := preload("res://shaders/world3d/cave_rock_kit.gdshader")
const COLAB_SHADER := preload("res://shaders/world3d/mine_colab.gdshader")
const PIECE_DIR := "res://assets/world3d/pieces/"
const CHUNK := 16
const PERIOD := 768

const ROCK_PIECES := [
	"mi_rock_cliff_a", "mi_rock_cliff_b", "mi_rock_cliff_c",
	"mi_rock_rim_a", "mi_rock_rim_b", "mi_rock_rim_c",
	"mi_rock_boulder_a", "mi_rock_boulder_b", "mi_rock_boulder_c",
	"mi_rock_scree_a", "mi_rock_scree_b",
	"mi_rock_stalag_a", "mi_rock_stalag_b",
]
## Owner-approved Mountains v6 rock kit (mk_*) used for underground Mine rock walls, front rims, and wall-foot talus!
const MK_ROCK_PIECES := [
	"mk_outcrop_a", "mk_buttress_a", "mk_buttress_b",
	"mk_boulder_a", "mk_boulder_b", "mk_boulder_c", "mk_boulder_d",
	"mk_rubble_a",
]
## Untouched latest origin/world3d owner models (reused directly via Pieces3D.mesh_of with ZERO edits!)
const OWNER_WORLD3D_OUT := [
	"st_mine_beam", "st_rock_pile_a", "st_rock_pile_b",
]
const OWNER_WORLD3D_FINE := [
	"st_mine_cart", "st_dirt_pile",
]
## Reworked 1024px PBR mine assets (mi_torch_wall, mi_rail_straight, mi_rail_turn, mi_adit_frame)
const MINE_COLAB_PIECES := [
	"mi_torch_wall", "mi_rail_straight", "mi_rail_turn", "mi_adit_frame",
]
## On-demand mining crack overlays (mounted ONLY via set_mine_crack() gameplay hook; never idle clutter)
const MINE_CRACK_PIECES := [
	"mi_crack_1", "mi_crack_2", "mi_crack_3",
]

## Recessed interior exit / level-transition tunnel portal backdrop & floor light-spill shader.
## mode 0 = deep pitch-black descending mine drift (subtle distant amber torch warmth on down)
## mode 1 = bright sunlit overworld daylight pouring through mine timber exit (Level 1 up)
## mode 2 = jagged sunlit overworld daylight fissure pouring into cave exit (Level 1 up)
## mode 3 = soft feathered sunlit daylight beam spilling out across the exit floor & steel rails
## mode 4 = deep jagged subterranean cave tunnel mouth descending into next level (subtle cool draft mist)
## mode 5 = soft dark descending floor shadow melting sloping rails/dirt smoothly into pitch blackness
const PORTAL_FX_SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

uniform int mode = 0;
uniform float is_down = 0.0;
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

void vertex() {
	uv0 = UV;
}

void fragment() {
	// QuadMesh UV.y = 0 at TOP, 1 at BOTTOM -> y_up = 0 at floor, 1 at top!
	float y_up = clamp(1.0 - uv0.y, 0.0, 1.0);
	if (mode == 0) {
		// Recessed deep pitch-black mine drift interior (very faint warm distant lantern hint deep in shaft on decline)
		vec3 col = vec3(0.0, 0.0, 0.0);
		if (is_down > 0.5) {
			float d = length((vec2(uv0.x, y_up) - vec2(0.5, 0.30)) * vec2(1.9, 2.2));
			float core = exp(-d * d * 5.2);
			col += vec3(0.28, 0.12, 0.025) * core * 0.42;
		}
		ALBEDO = col;
		ALPHA = 1.0;
	} else if (mode == 1) {
		// Mine L1 Up: natural sunlit overworld meadow & warm sky glimpse recessed inside the oak timber portal
		// (replaces harsh blown-out white card with realistic warm daylight horizon + soft grass/dirt ground!)
		float dx = abs(uv0.x - 0.5) * 2.0;
		float vig = smoothstep(1.0, 0.58, dx) * smoothstep(1.0, 0.70, y_up);
		float n_g = n2(vec2(uv0.x * 14.0, y_up * 10.0));
		vec3 dirt_sun = vec3(0.86, 0.72, 0.48) * (0.88 + 0.24 * n_g);
		vec3 grass_sun = vec3(0.56, 0.72, 0.30) * (0.86 + 0.28 * n_g);
		vec3 meadow = mix(dirt_sun, grass_sun, smoothstep(0.08, 0.36, y_up + (n_g - 0.5) * 0.12));
		vec3 horizon = vec3(1.55, 1.48, 1.22);
		vec3 sky_top = vec3(0.82, 1.18, 1.55);
		vec3 col = mix(meadow, horizon, smoothstep(0.32, 0.54, y_up));
		col = mix(col, sky_top, smoothstep(0.58, 0.96, y_up));
		ALBEDO = col * (0.62 + 0.38 * vig);
		ALPHA = 1.0;
	} else if (mode == 10) {
		// Cave L1 Up: REAL SUNLIT OUTDOOR GROUND extending through the rocky mountain cleft into natural sunlight!
		// Blends seamlessly from transparent cave dirt (uv0.y=1) -> sun-warmed dirt & pebbles -> lush sunlit grass outside -> soft dark cutaway fade (uv0.y=0)!
		// ZERO vertical white sticker, ZERO straight edges!
		float t_out = 1.0 - uv0.y; // 0 inside cave -> 1 far outside mouth
		float n_big = n2(uv0 * vec2(7.0, 9.0));
		float n_fine = n2(uv0 * vec2(26.0, 32.0));
		float n_blade = n2(uv0 * vec2(58.0, 62.0));
		// Soft organic feathered oval mask on all 4 sides (ZERO straight polygon edges!)
		float side_w = mix(0.36, 0.47, smoothstep(0.10, 0.65, t_out));
		float dx = abs(uv0.x - 0.5) / max(side_w, 0.01);
		float side_m = 1.0 - smoothstep(0.55, 1.0, dx + (n_big - 0.5) * 0.22);
		float in_m = smoothstep(0.02, 0.34, t_out + (n_big - 0.5) * 0.14);
		float far_fade = 1.0 - smoothstep(0.72, 0.99, t_out + (n_big - 0.5) * 0.12);
		float a = clamp(side_m * in_m * far_fade, 0.0, 1.0);
		if (a < 0.015) {
			discard;
		}
		// Warm sunlit dirt path in center + lush sunlit mossy grass creeping in along the sunny exterior margins!
		vec3 sun_dirt = vec3(0.92, 0.76, 0.52) * (0.80 + 0.32 * n_fine + 0.14 * n_blade);
		vec3 sun_grass = vec3(0.46, 0.68, 0.22) * (0.76 + 0.34 * n_fine + 0.20 * n_blade);
		float grass_zone = smoothstep(0.34, 0.72, t_out + (dx * 0.35) + (n_big - 0.5) * 0.28);
		vec3 ground = mix(sun_dirt, sun_grass, grass_zone * 0.78);
		// Natural golden afternoon sunlight falloff (brightest right outside the rocky mouth, fading into the black void beyond)
		float sun_lit = (0.75 + 0.78 * smoothstep(0.12, 0.55, t_out)) * (0.86 + 0.14 * n_fine);
		vec3 col = ground * vec3(1.18, 1.12, 0.94) * sun_lit * smoothstep(1.0, 0.68, t_out);
		ALBEDO = col;
		ALPHA = a;
	} else {
		// mode 5: Soft dark floor shadow strip melting sloping dirt/rails smoothly into the pitch-black shaft
		float jitter = (n2(uv0 * vec2(7.0, 5.0)) - 0.5) * 0.14;
		float depth_in = smoothstep(0.05, 0.65, uv0.y + jitter * (1.0 - uv0.y));
		float side_soft = smoothstep(0.0, 0.18, uv0.x) * smoothstep(1.0, 0.82, uv0.x);
		float a = clamp(depth_in * side_soft, 0.0, 1.0);
		if (a < 0.01) {
			discard;
		}
		ALBEDO = vec3(0.0, 0.0, 0.0);
		ALPHA = a;
	}
}
"""

## Additive volumetric sunbeam / subtle dust-shaft shader:
## mode 8  = subtle warm under-rail dust glow for Mine L1 Up (strictly BELOW steel rails & ties)
## mode 11 = delicate volumetric diagonal golden sunbeams slanting naturally from outside sky into Cave/Mine L1 exit!
## mode 12 = subtle soft warm upper-cavern volumetric air shaft for Cave L2+ ascent!
const PORTAL_SUNBEAM_SHADER := """
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled;

uniform int mode = 11;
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

void vertex() {
	uv0 = UV;
}

void fragment() {
	if (mode == 8) {
		float spread = mix(0.32, 0.48, uv0.y);
		float dx = abs(uv0.x - 0.5) / max(spread, 0.01);
		float edge_x = 1.0 - smoothstep(0.20, 1.0, dx);
		float fade_in = smoothstep(0.0, 0.14, uv0.y);
		float fade_out = 1.0 - smoothstep(0.24, 0.98, uv0.y);
		float dapple = 0.84 + 0.16 * n2(uv0 * vec2(5.0, 6.0));
		float intensity = edge_x * edge_x * fade_in * fade_out * dapple * 0.14;
		if (intensity < 0.004) {
			discard;
		}
		ALBEDO = mix(vec3(1.28, 1.08, 0.72), vec3(0.64, 0.66, 0.72), uv0.y) * intensity;
		ALPHA = 1.0;
	} else {
		// Volumetric angled sunbeam shaft (QuadMesh UV.y = 0 at top sky -> 1 at cavern floor!)
		// Soft tapered beam streaks that vanish completely at all 4 edges -> ZERO visible card outline!
		float t_down = clamp(uv0.y, 0.0, 1.0);
		float half_w = mix(0.30, 0.48, t_down);
		float dx = abs(uv0.x - 0.5) / max(half_w, 0.01);
		float edge_x = pow(max(1.0 - smoothstep(0.08, 1.0, dx), 0.0), 2.2);
		// Extra-silky fade: dissolves invisibly into black ceiling void (0.0 -> 0.56) and softly onto sunlit floor (0.42 -> 0.99)!
		float fade_top = smoothstep(0.0, 0.56, t_down);
		float fade_bot = 1.0 - smoothstep(0.42, 0.99, t_down);
		// Fine natural sun-ray streaks slanting along the shaft
		float ray_x = uv0.x * 11.0 - t_down * 1.4;
		float streaks = 0.54 + 0.46 * (0.6 * n2(vec2(ray_x, t_down * 2.0)) + 0.4 * n2(vec2(ray_x * 2.3 + 4.1, t_down * 3.2)));
		float k = (mode == 12) ? 0.11 : 0.20;
		float intensity = edge_x * fade_top * fade_bot * streaks * k;
		if (intensity < 0.004) {
			discard;
		}
		vec3 col = (mode == 12)
			? mix(vec3(1.18, 0.84, 0.46), vec3(0.58, 0.42, 0.22), t_down)
			: mix(vec3(1.60, 1.48, 1.16), vec3(1.12, 1.02, 0.78), t_down);
		ALBEDO = col * intensity;
		ALPHA = 1.0;
	}
}
"""

static var _portal_fx_mats: Dictionary = {}


static func _portal_fx_material(mode: int, is_down: bool = false) -> ShaderMaterial:
	var key := "%d_%d" % [mode, 1 if is_down else 0]
	if _portal_fx_mats.has(key):
		return _portal_fx_mats[key] as ShaderMaterial
	var sh := Shader.new()
	var is_add := (mode == 8 or mode == 11 or mode == 12)
	sh.code = PORTAL_SUNBEAM_SHADER if is_add else PORTAL_FX_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("mode", mode)
	if not is_add:
		m.set_shader_parameter("is_down", 1.0 if is_down else 0.0)
	_portal_fx_mats[key] = m
	return m

enum { F = 0, L = 1, T = 2 }

static var _cfg: Dictionary = {}
static var _materials: Dictionary = {}        # style_key -> ShaderMaterial (rock + floor)
static var _mk_materials: Dictionary = {}     # style_key -> ShaderMaterial (underground Mountains v6 rock_kit)
static var _prop_materials: Dictionary = {}   # style_key -> ShaderMaterial (prop_mode = true)
static var _colab_materials: Dictionary = {}  # piece_id -> ShaderMaterial (1024px PBR Colab shader)
static var _owner_rock_mat: ShaderMaterial    # models_out underground (st_mine_beam, st_rock_pile_a/b)
static var _owner_fine_mat: ShaderMaterial    # models_fine underground (st_mine_cart, st_dirt_pile)
static var _piece_meshes: Dictionary = {}     # piece_id -> Mesh (loaded lazily on main thread)
static var _piece_tris: Dictionary = {}       # piece_id -> int

var _jobs: Dictionary = {}   # chunk -> {task_id: int, out: Array, style_key: String, lamps: Array}
const CART := Vector2(0.36, 0.8)  # half its width and its height, for its shadow

var _fires := PlaceFires.new()
var _nodes: Dictionary = {}  # chunk -> {node: Node3D, lamps: Array[int], style_key: String, movers: Array}
var _cracks: Dictionary = {} # Vector2i cell -> Node3D crack overlay
var _anim_t := 0.0
var _origin := Vector2i(1 << 30, 0)


static func config() -> Dictionary:
	if _cfg.is_empty():
		var f := FileAccess.open(CONFIG_PATH, FileAccess.READ)
		if f != null:
			var parsed: Variant = JSON.parse_string(f.get_as_text())
			if parsed is Dictionary:
				_cfg = parsed
	return _cfg


static func ensure_piece_meshes() -> Dictionary:
	if not _piece_meshes.is_empty():
		return _piece_meshes
	var all_ids: Array[String] = []
	for arr: Array in [ROCK_PIECES, OWNER_WORLD3D_OUT, OWNER_WORLD3D_FINE, MINE_COLAB_PIECES, MINE_CRACK_PIECES]:
		for id: String in arr:
			all_ids.append(id)
	for id in all_ids:
		var path := PIECE_DIR + id + ".glb"
		if not ResourceLoader.exists(path):
			continue
		var m: Mesh = Pieces3D.mesh_of(id)
		if m != null:
			_register_piece_mesh(id, m)
	# Register Mountains v6 (mk_*) rock kit meshes + their left-to-right mirrored (~) variants!
	for mk_id: String in MK_ROCK_PIECES:
		var mk_path := PIECE_DIR + mk_id + ".glb"
		if not ResourceLoader.exists(mk_path):
			continue
		var m_norm: Mesh = Mountains3D.mesh_of(mk_id, Pieces3D.lighter())
		if m_norm != null:
			_register_piece_mesh(mk_id, m_norm)
		var mk_mir: String = mk_id + Mountains3D.MIRROR
		var m_mir: Mesh = Mountains3D.mesh_of(mk_mir, Pieces3D.lighter())
		if m_mir != null:
			_register_piece_mesh(mk_mir, m_mir)
	return _piece_meshes


static func _register_piece_mesh(id: String, m: Mesh) -> void:
	_piece_meshes[id] = m
	var tc := 0
	for s in m.get_surface_count():
		var arr := m.surface_get_arrays(s)
		var idx: Variant = arr[Mesh.ARRAY_INDEX]
		if idx is PackedInt32Array and not (idx as PackedInt32Array).is_empty():
			tc += (idx as PackedInt32Array).size() / 3
		else:
			var vs: Variant = arr[Mesh.ARRAY_VERTEX]
			if vs is PackedVector3Array:
				tc += (vs as PackedVector3Array).size() / 3
	_piece_tris[id] = tc


static func piece_tri_count(id: String) -> int:
	ensure_piece_meshes()
	return int(_piece_tris.get(id, 0))


static func style_key_for(lay: Dictionary) -> String:
	var s := String(lay.get("style", "cave"))
	var t := String(lay.get("type", s))
	if t == "mine":
		var lvl := clampi(int(lay.get("level", 1)), 1, 3)
		return "mine_%d" % lvl
	if s == "swamp_cave" or s == "corrupted_oasis":
		return s
	return "cave"


static func material_for(style_key: String) -> ShaderMaterial:
	if _materials.has(style_key):
		return _materials[style_key]
	var cfg := config()
	var styles: Dictionary = cfg.get("styles", {})
	var st: Dictionary = styles.get(style_key, styles.get("cave", {}))
	var m := ShaderMaterial.new()
	m.shader = SHADER
	for pair: Array in [
		["rock_albedo", PIECE_DIR + "mi_cave_rock_albedo.png"],
		["rock_nrm", PIECE_DIR + "mi_cave_rock_nrm.png"],
		["floor_albedo", PIECE_DIR + "mi_cave_floor_albedo.png"],
		["floor_nrm", PIECE_DIR + "mi_cave_floor_nrm.png"],
	]:
		if ResourceLoader.exists(pair[1]):
			m.set_shader_parameter(pair[0], load(pair[1]))
	m.set_shader_parameter("rock_tint", _v3(st.get("rock_tint", [0.42, 0.41, 0.40])))
	m.set_shader_parameter("floor_tint", _v3(st.get("floor_tint", [0.40, 0.34, 0.29])))
	m.set_shader_parameter("gravel_tint", _v3(st.get("gravel_tint", [0.38, 0.38, 0.39])))
	m.set_shader_parameter("ambient_col", _v3(st.get("ambient_col", [0.068, 0.112, 0.215])))
	m.set_shader_parameter("wetness", float(st.get("wetness", 0.45)))
	m.set_shader_parameter("puddle_level", float(st.get("puddle_level", 0.24)))
	m.set_shader_parameter("ore_col", _v3(st.get("ore_col", [0.96, 0.58, 0.24])))
	m.set_shader_parameter("ore_amount", float(st.get("ore_amount", 0.24)))
	m.set_shader_parameter("crystal_col", _v3(st.get("crystal_col", [0.24, 0.80, 0.96])))
	m.set_shader_parameter("crystal_amount", float(st.get("crystal_amount", 0.08)))
	m.set_shader_parameter("lava_glow", float(st.get("lava_glow", 0.0)))
	_materials[style_key] = m
	return m


static func prop_material_for(style_key: String) -> ShaderMaterial:
	if _prop_materials.has(style_key):
		return _prop_materials[style_key]
	var m := material_for(style_key).duplicate() as ShaderMaterial
	m.set_shader_parameter("prop_mode", true)
	_prop_materials[style_key] = m
	return m


static func owner_rock_material() -> ShaderMaterial:
	if _owner_rock_mat != null:
		return _owner_rock_mat
	var m := SetLibrary.set_material("models_out")
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 0.0)
	# Non-zero room.x disables set_lit.gdshader's outdoor `street` moonlight lift so rock piles & beams stay grounded in dark caves!
	m.set_shader_parameter("room", Vector2(0.001, 0.0))
	_owner_rock_mat = m
	return m


static func owner_fine_material() -> ShaderMaterial:
	if _owner_fine_mat != null:
		return _owner_fine_mat
	var m := SetLibrary.set_material("models_fine")
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 0.0)
	m.set_shader_parameter("room", Vector2(0.001, 0.0))
	_owner_fine_mat = m
	return m


static func colab_material_for(pid: String, style_key: String) -> ShaderMaterial:
	var key := pid + "::" + style_key
	if _colab_materials.has(key):
		return _colab_materials[key]
	var cfg := config()
	var styles: Dictionary = cfg.get("styles", {})
	var st: Dictionary = styles.get(style_key, styles.get("mine_1", {}))
	var m := ShaderMaterial.new()
	m.shader = COLAB_SHADER
	var col_p := PIECE_DIR + pid + "_col.png"
	var nrm_p := PIECE_DIR + pid + "_nrm.png"
	if ResourceLoader.exists(col_p):
		m.set_shader_parameter("col_tex", load(col_p))
	if ResourceLoader.exists(nrm_p):
		m.set_shader_parameter("nrm_tex", load(nrm_p))
	m.set_shader_parameter("ambient_col", _v3(st.get("ambient_col", [0.068, 0.108, 0.202])))
	m.set_shader_parameter("detail", 1.0)
	m.set_shader_parameter("spec_boost", 0.65 if pid == "mi_torch_wall" else 0.50)
	m.set_shader_parameter("ember_glow", 1.0 if pid == "mi_torch_wall" else 0.0)
	_colab_materials[key] = m
	return m


static func mk_rock_material_for(style_key: String) -> ShaderMaterial:
	if _mk_materials.has(style_key):
		return _mk_materials[style_key]
	var cfg := config()
	var styles: Dictionary = cfg.get("styles", {})
	var st: Dictionary = styles.get(style_key, styles.get("mine_1", {}))
	var m := ShaderMaterial.new()
	m.shader = ROCK_KIT_SHADER
	for pair: Array in [
		["rock_n", PIECE_DIR + "mk_rock_n.png"],
		["rock_c", PIECE_DIR + "mk_rock_c.png"],
		["grain", PIECE_DIR + "mk_grain.png"],
	]:
		if ResourceLoader.exists(pair[1]):
			m.set_shader_parameter(pair[0], load(pair[1]))
	m.set_shader_parameter("rock_tint", _v3(st.get("rock_tint", [0.40, 0.40, 0.41])))
	m.set_shader_parameter("ambient_col", _v3(st.get("ambient_col", [0.068, 0.108, 0.202])))
	m.set_shader_parameter("ore_col", _v3(st.get("ore_col", [0.96, 0.58, 0.24])))
	m.set_shader_parameter("ore_amount", float(st.get("ore_amount", 0.26)))
	m.set_shader_parameter("lava_glow", float(st.get("lava_glow", 0.0)))
	_mk_materials[style_key] = m
	return m


static func material_for_piece(pid: String, rock_mat: Material, style_key: String) -> Material:
	if pid.begins_with("mk_"):
		return mk_rock_material_for(style_key)
	if pid in MINE_COLAB_PIECES:
		return colab_material_for(pid, style_key)
	if pid in OWNER_WORLD3D_OUT:
		return owner_rock_material()
	if pid in OWNER_WORLD3D_FINE:
		return owner_fine_material()
	if pid in MINE_CRACK_PIECES:
		return prop_material_for(style_key)
	return rock_mat


static func _v3(a: Variant) -> Vector3:
	if a is Array and (a as Array).size() >= 3:
		return Vector3(float(a[0]), float(a[1]), float(a[2]))
	return Vector3.ONE


# --- WorldLayer3D lifecycle --------------------------------------------------------------------------------------------

func setup(the_view: World3DView) -> void:
	super(the_view)
	config()
	_sync_origin()


func load_chunk(chunk: Vector2i) -> bool:
	free_chunk(chunk)
	var corner := chunk * world.chunk_size
	if not Dungeons.is_dungeon(corner):
		return true
	var lay := _cave_layout_for(chunk)
	if lay.is_empty() or SwampCaveLayer.is_here(lay):
		return true
	var style_key := style_key_for(lay)
	var snap := snapshot_chunk(lay, chunk, world.chunk_size)
	var lamps := _plan_chunk_lamps(lay, chunk, world.chunk_size)
	var out: Array = []
	var task_id := WorkerThreadPool.add_task(func() -> void:
		out.append(build_chunk_data(snap)), false, "Cave3D chunk")
	_jobs[chunk] = {"task_id": task_id, "out": out, "style_key": style_key, "lamps": lamps}
	return true


func free_chunk(chunk: Vector2i) -> void:
	if _jobs.has(chunk):
		var j: Dictionary = _jobs[chunk]
		WorkerThreadPool.wait_for_task_completion(int(j.task_id))
		_jobs.erase(chunk)
	if _nodes.has(chunk):
		var entry: Dictionary = _nodes[chunk]
		if is_instance_valid(entry.node):
			(entry.node as Node).queue_free()
		_fires.drop(chunk, view)
		_nodes.erase(chunk)


func refresh(chunk: Vector2i, _rect: Rect2i) -> void:
	if _nodes.has(chunk) or _jobs.has(chunk):
		load_chunk(chunk)


func is_ready(chunk: Vector2i) -> bool:
	if not _jobs.has(chunk):
		return true
	var j: Dictionary = _jobs[chunk]
	if not WorkerThreadPool.is_task_completed(int(j.task_id)):
		return false
	_finish_job(chunk)
	return true


func step(delta: float) -> void:
	if _origin != Iso3D.origin:
		_sync_origin()
	for chunk: Vector2i in _jobs.keys():
		var j: Dictionary = _jobs[chunk]
		if WorkerThreadPool.is_task_completed(int(j.task_id)):
			_finish_job(chunk)
	_anim_t += delta
	if view != null and view.grid != null:
		_fires.step(view, hero)
		view.grid.rolling.clear()
	for chunk: Vector2i in _nodes:
		var movers: Array = _nodes[chunk].get("movers", [])
		for mv: Dictionary in movers:
			var n: Node3D = mv.get("node")
			if not is_instance_valid(n):
				continue
			if String(mv.kind) == "cart":
				var pts: PackedVector3Array = mv.pts
				if pts.size() >= 2:
					var u := 0.5 - 0.5 * cos(_anim_t * 0.36 + float(mv.phase))
					var fidx := u * float(pts.size() - 1)
					var i0 := clampi(int(floor(fidx)), 0, pts.size() - 2)
					var frac := fidx - float(i0)
					var p := pts[i0].lerp(pts[i0 + 1], frac)
					var tan_v := pts[i0 + 1] - pts[i0]
					n.position = p
					if tan_v.length_squared() > 1e-6:
						# st_mine_cart length runs along local +X -> yaw = atan2(-tan.z, tan.x) aligns wheels dead on rails!
						n.rotation.y = atan2(-tan_v.z, tan_v.x)
					if view != null and view.grid != null:
						var stands: Vector3 = (_nodes[chunk].node as Node3D).position + n.position
						view.grid.rolling.append(Vector4(stands.x, stands.z, CART.x, CART.y))


## S5-11 mining feedback hook: mounts 3-stage fractured crack overlay (mi_crack_1/2/3) + sparks on a rock face.
func set_mine_crack(cell: Vector2i, stage: int, face: Vector2i = Vector2i(0, 1)) -> void:
	if _cracks.has(cell):
		var old: Node = _cracks[cell]
		if is_instance_valid(old):
			old.queue_free()
		_cracks.erase(cell)
	if stage <= 0:
		return
	ensure_piece_meshes()
	var pid := "mi_crack_%d" % clampi(stage, 1, 3)
	if not _piece_meshes.has(pid):
		return
	var holder := Node3D.new()
	holder.name = "Crack_%d_%d" % [cell.x, cell.y]
	var p := Iso3D.at(cell, 0.78) + Vector3(face.x * 0.48, 0.0, face.y * 0.48)
	holder.position = p
	holder.rotation.y = atan2(float(face.x), float(face.y))
	var mi := MeshInstance3D.new()
	mi.mesh = _piece_meshes[pid]
	mi.material_override = prop_material_for("mine_1")
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(mi)
	var sparks := Fx3D.make("embers", Vector3.ZERO, 0.35 + 0.15 * float(stage))
	Fx3D.shine(sparks, 1.1)
	holder.add_child(sparks)
	add_child(holder)
	_cracks[cell] = holder


func shift(_by: Vector3) -> void:
	_sync_origin()


func finish() -> void:
	for chunk: Vector2i in _jobs.keys():
		WorkerThreadPool.wait_for_task_completion(int(_jobs[chunk].task_id))
	_jobs.clear()
	_materials.clear()
	_mk_materials.clear()
	_prop_materials.clear()
	_colab_materials.clear()
	for c: Vector2i in _cracks:
		if is_instance_valid(_cracks[c]):
			(_cracks[c] as Node).queue_free()
	_cracks.clear()


func _sync_origin() -> void:
	_origin = Iso3D.origin
	var org := Vector2(posmod(_origin.x, PERIOD), posmod(_origin.y, PERIOD))
	for m: ShaderMaterial in _materials.values():
		m.set_shader_parameter("origin", org)
	for m: ShaderMaterial in _prop_materials.values():
		m.set_shader_parameter("origin", org)
	for chunk: Vector2i in _nodes:
		var p := chunk * world.chunk_size - _origin
		(_nodes[chunk].node as Node3D).position = Vector3(p.x, 0.0, p.y)


func _finish_job(chunk: Vector2i) -> void:
	var j: Dictionary = _jobs[chunk]
	WorkerThreadPool.wait_for_task_completion(int(j.task_id))
	_jobs.erase(chunk)
	var out: Array = j.out
	if out.is_empty():
		return
	var data: Dictionary = out[0]
	var sk := String(j.style_key)
	var mat := material_for(sk)
	var org := Vector2(posmod(Iso3D.origin.x, PERIOD), posmod(Iso3D.origin.y, PERIOD))
	mat.set_shader_parameter("origin", org)
	prop_material_for(sk).set_shader_parameter("origin", org)
	var built := build_chunk_node(data, mat, sk)
	if built.node == null:
		return
	var root_node: Node3D = built.node
	root_node.name = "Cave_%d_%d" % [chunk.x, chunk.y]
	var p := chunk * world.chunk_size - Iso3D.origin
	root_node.position = Vector3(p.x, 0.0, p.y)
	add_child(root_node)
	var lamp_ids := _fires.add(chunk, view, root_node, j.lamps, data.get("instances", {}), chunk * world.chunk_size, func(id: String) -> Mesh: return ensure_piece_meshes().get(id))
	_nodes[chunk] = {"node": root_node, "lamps": lamp_ids, "style_key": sk, "movers": built.get("movers", [])}


## Builds a chunk Node3D containing the watertight floor/core MeshInstance3D, continuous curved 3D iron rails/sleepers,
## pooled MultiMeshInstance3Ds for sculpted rocks & owner TRELLIS mine props, live torch/smelter flames, and animated carts/bats.
## Returns {node: Node3D, tris: int, draw_calls: int, movers: Array}.
static func build_chunk_node(data: Dictionary, mat: Material, style_key: String = "mine_1") -> Dictionary:
	var mesh := build_mesh_from_data(data)
	if mesh.get_surface_count() == 0:
		return {"node": null, "tris": 0, "draw_calls": 0, "movers": []}
	var root_node := Node3D.new()
	var mi := MeshInstance3D.new()
	mi.name = "Core"
	mi.mesh = mesh
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root_node.add_child(mi)

	var total_tris := (data.indices as PackedInt32Array).size() / 3
	var draw_calls := 1

	var meshes := ensure_piece_meshes()
	var instances: Dictionary = data.get("instances", {})
	var custom_data: Dictionary = data.get("instance_custom", {})
	for pid: String in instances:
		var xforms: Array = instances[pid]
		if xforms.is_empty() or not meshes.has(pid):
			continue
		var customs: Array = custom_data.get(pid, [])
		var use_cd := customs.size() == xforms.size()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		if use_cd:
			mm.use_custom_data = true
		mm.mesh = meshes[pid]
		mm.instance_count = xforms.size()
		for i in xforms.size():
			mm.set_instance_transform(i, xforms[i] as Transform3D)
			if use_cd:
				mm.set_instance_custom_data(i, customs[i] as Color)
		var mmi := MultiMeshInstance3D.new()
		mmi.name = pid.replace(Mountains3D.MIRROR, "_m")
		mmi.multimesh = mm
		mmi.material_override = material_for_piece(pid, mat, style_key)
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root_node.add_child(mmi)
		total_tris += xforms.size() * piece_tri_count(pid)
		draw_calls += 1

	# Compact realistic torch flames seated deeply inside the charred brazier cup + tight hot rising sparks
	# (matches actor_3d.gd & city Fx3D sizing — NO oversized opaque orange triangle floating above the cup!)
	for fx_spec: Dictionary in data.get("fx_flames", []):
		var fpos: Vector3 = fx_spec.pos
		var pwr: float = float(fx_spec.power)
		var fsize := 0.125 * clampf(pwr, 0.75, 1.15)
		var fl := Fx3D.make("flame", fpos - Vector3(0.0, fsize * 0.28, 0.0), fsize)
		Fx3D.shine(fl, clampf(pwr * 0.76, 0.65, 0.92))
		root_node.add_child(fl)
		var spk := Fx3D.make("sparks", fpos + Vector3(0.0, 0.04, 0.0), 0.55 * pwr)
		Fx3D.shine(spk, clampf(pwr * 0.85, 0.6, 1.0))
		root_node.add_child(spk)

	# Animated rolling mine cart(s) + fluttering overhead cavern bats
	var movers: Array = []
	for mv_spec: Dictionary in data.get("mover_specs", []):
		var mpid: String = String(mv_spec.pid)
		if not meshes.has(mpid):
			continue
		var mnode := Node3D.new()
		mnode.name = "Mover_" + mpid
		var mmi2 := MeshInstance3D.new()
		mmi2.mesh = meshes[mpid]
		mmi2.material_override = material_for_piece(mpid, mat, style_key)
		mmi2.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var sc: Vector3 = mv_spec.get("scale", Vector3.ONE)
		mmi2.scale = sc
		mnode.add_child(mmi2)
		mnode.position = mv_spec.get("base_pos", Vector3.ZERO)
		mnode.rotation.y = float(mv_spec.get("yaw", 0.0))
		if String(mv_spec.get("kind", "")) == "cart":
			var under: Array[Transform3D] = [Transform3D(Basis.from_scale(Vector3(1.75, 1.0, 1.15)), Vector3(0.0, 0.03, 0.0))]
			mnode.add_child(PieceLayer.shade(under))
		root_node.add_child(mnode)
		var rec := mv_spec.duplicate()
		rec["node"] = mnode
		movers.append(rec)
		total_tris += piece_tri_count(mpid)
		draw_calls += 1

	# Interior exit & level-transition doorway lighting/void visuals:
	# - Mines: recessed backplane inside timber portal (sunlit meadow/sky on L1 up, pitch-black drift on down/L2+ up)
	#   + subtle under-rail dust glow / dark fade + delicate golden sunbeam shafts on L1 up!
	# - Caves: ZERO flat glowing white semicircle cards!!
	#   * Cave L1 Up: real sunlit outdoor dirt & mossy grass extending smoothly through the rocky gap (mode 10)
	#     + 3 delicate angled volumetric golden sunbeams slanting down from the sky outside (mode 11)!
	#   * Cave L2+ Up: rising rocky trail fading naturally into upper depth (mode 5) + 2 subtle warm volumetric shafts (mode 12)!
	#   * Cave Down: downward-sloping rocky trail melting smoothly into pure pitch-black subterranean abyss (mode 5)!
	for pspec: Dictionary in data.get("portal_visuals", []):
		var pc: Vector3 = pspec.pos
		var out_f: Vector2i = pspec.out_face
		var is_mine_p: bool = bool(pspec.is_mine)
		var is_surf: bool = bool(pspec.is_surface)
		var is_dn: bool = bool(pspec.is_down)
		var yaw_p := PI * 0.5 if out_f == Vector2i(1, 0) else 0.0
		var basis_p := Basis(Vector3.UP, yaw_p)

		# 1. Mine recessed portal backplane (timber doorway encloses it cleanly on all 4 sides!)
		if is_mine_p:
			var back_mode := 1 if is_surf else 0
			var bw := 1.54 if is_surf else 1.44
			var bh := 1.72
			var bd := -0.86 if is_surf else -1.16
			var back_q := QuadMesh.new()
			back_q.size = Vector2(bw, bh)
			var bmi := MeshInstance3D.new()
			bmi.name = "PortalBack_" + ("up" if not is_dn else "down")
			bmi.mesh = back_q
			bmi.material_override = _portal_fx_material(back_mode, is_dn)
			bmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			bmi.transform = Transform3D(basis_p, pc + basis_p * Vector3(0.0, bh * 0.5 - 0.08, bd))
			root_node.add_child(bmi)
			total_tris += 2
			draw_calls += 1

		# 2. Contoured ground transition strip:
		#    - Mine L1 Up: subtle warm dust glow strictly BELOW steel rails (mode 8)
		#    - All other portals (including Cave L1 Up!): keep the REAL 1024px textured rocky dirt floor 100% uncovered,
		#      with ONLY a soft dark far-edge shadow fade (mode 5) melting the far rear smoothly into the black cutaway void!
		var floor_mode := (8 if is_surf else 5) if is_mine_p else 5
		var is_sun_ground := (floor_mode == 8)
		var f_w := 1.56 if is_mine_p else 2.25
		var segs := 8
		var f_z_back := (-0.98 if is_mine_p else -2.15)
		var f_z_front := (2.25 if (is_mine_p and is_surf) else (0.08 if is_mine_p else (-0.85 if is_surf else -0.35)))
		var y_off := 0.005 if is_mine_p else 0.022
		var f_prof: PackedFloat32Array = pspec.get("floor_profile", PackedFloat32Array())
		var fl_verts := PackedVector3Array()
		var fl_uvs := PackedVector2Array()
		var fl_idx := PackedInt32Array()
		for si in segs + 1:
			var frac := float(si) / float(segs)
			var lz := lerpf(f_z_back, f_z_front, frac)
			var ly := y_off
			if f_prof.size() == segs + 1:
				ly = f_prof[si] + y_off
			else:
				var along_o := lz - 0.44
				if along_o < -0.15:
					var t_in := clampf((-0.15 - along_o) / 1.75, 0.0, 1.0)
					if is_dn:
						ly += (-0.28 if is_mine_p else -0.48) * t_in
					elif is_surf:
						ly += (0.09 if is_mine_p else 0.16) * t_in
					elif not is_mine_p:
						ly += 0.40 * t_in
			var v_uv := frac if is_sun_ground else (1.0 - frac)
			fl_verts.append(Vector3(-f_w * 0.5, ly, lz))
			fl_verts.append(Vector3( f_w * 0.5, ly, lz))
			fl_uvs.append(Vector2(0.0, v_uv))
			fl_uvs.append(Vector2(1.0, v_uv))
			if si < segs:
				var b0 := si * 2
				fl_idx.append_array([b0, b0 + 1, b0 + 3, b0, b0 + 3, b0 + 2])
		var fl_arr := []
		fl_arr.resize(Mesh.ARRAY_MAX)
		fl_arr[Mesh.ARRAY_VERTEX] = fl_verts
		fl_arr[Mesh.ARRAY_TEX_UV] = fl_uvs
		fl_arr[Mesh.ARRAY_INDEX] = fl_idx
		var fl_mesh := ArrayMesh.new()
		fl_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, fl_arr)
		var fmi := MeshInstance3D.new()
		fmi.name = "PortalFloor_" + ("up" if not is_dn else "down")
		fmi.mesh = fl_mesh
		fmi.material_override = _portal_fx_material(floor_mode, is_dn)
		fmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		fmi.transform = Transform3D(basis_p, pc)
		root_node.add_child(fmi)
		total_tris += segs * 2
		draw_calls += 1

		# 3. Delicate angled volumetric sunbeams slanting naturally from above through the open cleft/portal!
		#    - Cave L1 Up & Mine L1 Up: soft golden outdoor sunlight shafts (mode 11)
		#    - Cave L2+ Up: quiet warm upper-cavern air shafts (mode 12)
		if is_surf or (not is_mine_p and not is_dn):
			var ray_mode := 11 if is_surf else 12
			var ray_mat := _portal_fx_material(ray_mode, false)
			var ray_specs: Array = (
				[
					[Vector3(-0.28, 0.72, -0.05), Vector2(1.55, 3.05), -0.88, -0.18],
					[Vector3( 0.22, 0.78, -0.22), Vector2(1.65, 3.15), -0.94,  0.16],
					[Vector3(-0.04, 0.64,  0.32), Vector2(1.75, 2.75), -1.04,  0.04],
				] if (not is_mine_p and is_surf) else (
					[
						[Vector3(-0.16, 0.68,  0.04), Vector2(1.35, 2.55), -0.88, -0.14],
						[Vector3( 0.14, 0.72, -0.16), Vector2(1.42, 2.65), -0.94,  0.14],
					] if not is_mine_p else [
						[Vector3( 0.00, 0.68,  0.22), Vector2(1.30, 2.40), -0.96,  0.06],
					]
				)
			)
			for ri in ray_specs.size():
				var rs: Array = ray_specs[ri]
				var rq := QuadMesh.new()
				rq.size = rs[1] as Vector2
				var rmi := MeshInstance3D.new()
				rmi.name = "PortalSunbeam_%d" % ri
				rmi.mesh = rq
				rmi.material_override = ray_mat
				rmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				var rb := basis_p * Basis(Vector3.UP, float(rs[3])) * Basis(Vector3.RIGHT, float(rs[2]))
				rmi.transform = Transform3D(rb, pc + basis_p * (rs[0] as Vector3))
				root_node.add_child(rmi)
				total_tris += 2
				draw_calls += 1

	return {"node": root_node, "tris": total_tris, "draw_calls": draw_calls, "movers": movers}


func _cave_layout_for(chunk: Vector2i) -> Dictionary:
	var n := world.chunk_size
	var rect := Rect2i(chunk * n, Vector2i(n, n))
	for sample: Vector2i in [
		rect.position,
		Vector2i(rect.end.x - 1, rect.position.y),
		Vector2i(rect.position.x, rect.end.y - 1),
		rect.end - Vector2i.ONE,
		rect.position + Vector2i(n / 2, n / 2),
	]:
		if not Dungeons.is_dungeon(sample):
			continue
		var at := Dungeons.locate(sample)
		var lay := world.generator.dungeons.level(at["region"], at["level"])
		if not lay.is_empty() and Dungeons.is_cave_style(lay):
			return lay
	return {}


static func _plan_chunk_lamps(lay: Dictionary, chunk: Vector2i, chunk_size: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var rect := Rect2i(chunk * chunk_size, Vector2i(chunk_size, chunk_size))
	var cfg := config()
	var lcfg: Dictionary = cfg.get("lights", {})
	var is_mine := String(lay.get("type", "")) == "mine"
	var fc: Dictionary = lay.get("floor_cells", {})
	var caverns: Array = lay.get("caverns", [])

	if is_mine:
		var fcol := _v3(lcfg.get("focal_color", [1.0, 0.48, 0.14])) * float(lcfg.get("focal_power", 5.2))
		var freach := float(lcfg.get("focal_reach", 5.8))
		var fflame := float(lcfg.get("focal_flame", 1.75))
		var scol2 := _v3(lcfg.get("secondary_color", [1.0, 0.50, 0.16])) * float(lcfg.get("secondary_power", 1.35))
		var sreach2 := float(lcfg.get("secondary_reach", 3.8))
		var sflame2 := float(lcfg.get("secondary_flame", 1.05))
		# Wall torches ARE the mine's light sources! Nearest wall torch to each main hall wins (Rank-1 warm pool),
		# secondary wall torches along corridors stay softer so one warm torch wins per view with cool darkness round it.
		var hall_centers: Array[Vector2] = []
		for cv: Dictionary in caverns:
			if bool(cv.get("hall", false)):
				hall_centers.append(Vector2(cv.get("center", Vector2i.ZERO) as Vector2i) + Vector2(0.5, 0.5))
		var torch_spots: Array[Vector2i] = []
		for tr: Dictionary in lay.get("torches", []):
			var wc: Vector2i = tr["cell"]
			var face: Vector2i = tr["face"]
			if not (face == Vector2i(0, 1) or face == Vector2i(1, 0)):
				continue
			var spot := wc + face
			torch_spots.append(spot)
			if not rect.has_point(spot):
				continue
			var pos_w := Vector2(wc) + Vector2(0.5, 0.5) + Vector2(face) * 0.92
			var near_hall := false
			for hc in hall_centers:
				if pos_w.distance_to(hc) <= 6.5:
					near_hall = true
					break
			out.append({
				"at": pos_w,
				"cell": wc,
				"color": fcol * 0.92 if near_hall else scol2 * 2.8,
				"reach": freach * 1.25 if near_hall else sreach2 * 1.6,
				"flame": fflame if near_hall else sflame2,
			})
		# Ensure every main hall has one warm focal wall torch if the layout didn't place one nearby
		for cv: Dictionary in caverns:
			var center: Vector2i = cv.get("center", Vector2i.ZERO)
			var anchor := _nearest_back_wall_floor(fc, center, 6)
			var covered := false
			for ts in torch_spots:
				if (ts - anchor).length_squared() <= 16:
					covered = true
					break
			if not covered and rect.has_point(anchor):
				out.append({
					"at": Vector2(anchor) + Vector2(0.5, 0.5),
					"color": fcol if bool(cv.get("hall", false)) else scol2 * 1.15,
					"reach": freach if bool(cv.get("hall", false)) else sreach2 * 1.15,
					"flame": fflame if bool(cv.get("hall", false)) else sflame2,
				})
	else:
		var scol := _v3(lcfg.get("cave_seep_color", [0.18, 0.48, 0.85])) * float(lcfg.get("cave_seep_power", 0.26))
		var sreach := float(lcfg.get("cave_seep_reach", 4.2))
		var sflame := float(lcfg.get("cave_seep_flame", 1.00))
		for cv: Dictionary in caverns:
			var center: Vector2i = cv.get("center", Vector2i.ZERO)
			var spot := _nearest_back_wall_floor(fc, center, 7)
			if rect.has_point(spot):
				out.append({
					"at": Vector2(spot) + Vector2(0.5, 0.5),
					"color": scol,
					"reach": sreach,
					"flame": sflame,
				})

	# Guaranteed portal doorway lighting:
	# - Level 1 `up` (surface exit): soft sunlit daylight bounce pouring through the exit mouth!
	# - Mine `up`/`down`: warm flanking torch pool framing the timbered doorway & emerging rails!
	# - Cave `down` / L2+ `up`: subtle cool subterranean draft rim highlight so players never miss the passage!
	var lvl_n := int(lay.get("level", 1))
	if lay.has("up"):
		var uc: Vector2i = lay["up"] as Vector2i
		if rect.has_point(uc):
			var upos := Vector2(uc) + Vector2(0.5, 0.5)
			var ed_v: Vector2i = lay.get("entry_dir", Vector2i(1, 0)) as Vector2i
			var of_u := ed_v if (ed_v == Vector2i(0, 1) or ed_v == Vector2i(1, 0)) else Vector2i(0, 1)
			if lvl_n == 1:
				# Crisp, unmistakable real PBR natural outdoor sunlight spilling cleanly into the Level 1 exit!
				var sun_c := Vector3(4.8, 4.3, 3.2) if is_mine else Vector3(6.8, 6.2, 4.8)
				out.append({"at": upos - Vector2(of_u) * 0.25, "color": sun_c, "reach": 6.8, "flame": 2.40})
				out.append({"at": upos + Vector2(of_u) * 1.40, "color": sun_c * 0.46, "reach": 5.4, "flame": 1.75})
			elif is_mine:
				out.append({"at": upos, "color": Vector3(5.2, 2.20, 0.48), "reach": 6.2, "flame": 1.80})
			else:
				# Cave L2+ Up: clear warm-amber upper-cavern light spilling down the 3D vaulted arch & rising bedrock ramp!
				out.append({"at": upos - Vector2(of_u) * 0.12, "color": Vector3(3.4, 2.65, 1.75), "reach": 6.0, "flame": 1.90})
				out.append({"at": upos + Vector2(of_u) * 1.10, "color": Vector3(1.55, 1.22, 0.82), "reach": 4.8, "flame": 1.35})
	if lay.has("down"):
		var dc: Vector2i = lay["down"] as Vector2i
		if rect.has_point(dc):
			var dpos := Vector2(dc) + Vector2(0.5, 0.5)
			var dd_v: Vector2i = lay.get("decline_dir", Vector2i(0, -1)) as Vector2i
			var of_d := (-dd_v) if (-dd_v == Vector2i(0, 1) or -dd_v == Vector2i(1, 0)) else Vector2i(0, 1)
			if is_mine:
				out.append({"at": dpos, "color": Vector3(5.4, 2.15, 0.44), "reach": 6.2, "flame": 1.80})
			else:
				# Cave Down: crisp cool subterranean rim light flooding the 3D vaulted arch & descending gully against pitch black!
				out.append({"at": dpos + Vector2(of_d) * 0.15, "color": Vector3(2.2, 3.15, 4.65), "reach": 6.0, "flame": 1.95})
	return out


static func _nearest_back_wall_floor(fc: Dictionary, center: Vector2i, radius: int) -> Vector2i:
	var best := center
	var best_d := 9999
	for dy in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			var c := center + Vector2i(dx, dy)
			if not fc.has(c):
				continue
			if not fc.has(c + Vector2i(0, -1)) or not fc.has(c + Vector2i(-1, 0)):
				var d := dx * dx + dy * dy
				if d < best_d:
					best_d = d
					best = c
	return best


# --- Plain-data snapshot (main thread, thread-safe handoff to worker) --------------------------------------------------

static func snapshot_chunk(lay: Dictionary, chunk: Vector2i, chunk_size: int = CHUNK) -> Dictionary:
	var cfg := config()
	var pad := int(cfg.get("pad_cells", 3))
	var gw := chunk_size + pad * 2
	var base := chunk * chunk_size - Vector2i(pad, pad)
	var fc: Dictionary = lay.get("floor_cells", {})
	var hide_raw: Array = cfg.get("hide_offsets", [[-1, 0], [0, -1], [-1, -1], [-2, -1], [-1, -2], [-2, -2]])
	var hide_offs: Array[Vector2i] = []
	for h: Array in hide_raw:
		hide_offs.append(Vector2i(int(h[0]), int(h[1])))

	var states := PackedByteArray()
	states.resize(gw * gw)
	var any_floor := false
	for gy in gw:
		for gx in gw:
			var c := base + Vector2i(gx, gy)
			if fc.has(c):
				states[gy * gw + gx] = F
				any_floor = true
			else:
				var low := false
				for o in hide_offs:
					if fc.has(c + o):
						low = true
						break
				states[gy * gw + gx] = L if low else T

	var portals: Array[Vector2i] = []
	if lay.has("up"):
		portals.append(lay["up"] as Vector2i)
	if lay.has("down"):
		portals.append(lay["down"] as Vector2i)

	var decline_slopes := {}
	var flat_cells := {}
	var slope_step := float(cfg.get("slope_per_cell", 0.05))
	var dcells: Array = lay.get("decline_cells", [])
	for i in dcells.size():
		var dc: Vector2i = dcells[i]
		decline_slopes[dc] = -float(i) * slope_step
		flat_cells[dc] = true
	for key: String in ["track", "entry_cells"]:
		for c: Vector2i in lay.get(key, []):
			flat_cells[c] = true

	var blocked := PackedByteArray()
	blocked.resize(gw * gw)
	var clear := int(cfg.get("buttress_clear", 2))
	var clear_list: Array[Vector2i] = []
	clear_list.append_array(portals)
	for key: String in ["entry_cells", "decline_cells", "track"]:
		for c: Vector2i in lay.get(key, []):
			clear_list.append(c)
	if lay.has("smelter"):
		clear_list.append(lay["smelter"] as Vector2i)
	for c in clear_list:
		for dy in range(-clear, clear + 1):
			for dx in range(-clear, clear + 1):
				var p := c + Vector2i(dx, dy) - base
				if p.x >= 0 and p.y >= 0 and p.x < gw and p.y < gw:
					blocked[p.y * gw + p.x] = 1
	for key: String in ["timbers", "torches"]:
		for t: Dictionary in lay.get(key, []):
			var tc: Vector2i = t["cell"]
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					var p := tc + Vector2i(dx, dy) - base
					if p.x >= 0 and p.y >= 0 and p.x < gw and p.y < gw:
						blocked[p.y * gw + p.x] = 1

	var seed_val := hash([lay.get("region", Vector2i.ZERO), int(lay.get("level", 1)), String(lay.get("type", "cave"))])
	var is_mine := String(lay.get("type", "")) == "mine"
	var level_n := clampi(int(lay.get("level", 1)), 1, 3)
	var track_cells: Array[Vector2i] = []
	if is_mine:
		track_cells = _straighten_track_cells(lay.get("track", []), fc)
	for tc: Vector2i in track_cells:
		flat_cells[tc] = true
	var track_plan := MineProps.plan_track(track_cells) if is_mine else {}
	var chests_a: Array[Vector2i] = []
	for ch_v: Variant in lay.get("chests", []):
		if ch_v is Vector2i:
			chests_a.append(ch_v as Vector2i)
		elif ch_v is Dictionary and (ch_v as Dictionary).has("cell"):
			chests_a.append((ch_v as Dictionary)["cell"] as Vector2i)
	var cav_centers: Array[Vector2i] = []
	for cv: Dictionary in lay.get("caverns", []):
		cav_centers.append(cv.get("center", Vector2i.ZERO) as Vector2i)
	return {
		"chunk": chunk,
		"chunk_size": chunk_size,
		"pad": pad,
		"gw": gw,
		"base": base,
		"states": states,
		"blocked": blocked,
		"any_floor": any_floor,
		"portals": portals,
		"decline_slopes": decline_slopes,
		"flat_cells": flat_cells,
		"seed": seed_val,
		"cfg": cfg,
		"is_mine": is_mine,
		"level": level_n,
		"track_plan": track_plan,
		"track_cells": track_cells,
		"timbers": lay.get("timbers", []).duplicate(true),
		"torches": lay.get("torches", []).duplicate(true),
		"has_up": lay.has("up"),
		"up": lay.get("up", Vector2i.ZERO),
		"entry_dir": lay.get("entry_dir", Vector2i(1, 0)),
		"has_down": lay.has("down"),
		"down": lay.get("down", Vector2i.ZERO),
		"decline_dir": lay.get("decline_dir", Vector2i(1, 0)),
		"has_smelter": lay.has("smelter"),
		"smelter": lay.get("smelter", Vector2i.ZERO),
		"chests": chests_a,
		"cav_centers": cav_centers,
	}


# --- Pure-math Worker Mesh + Modular Rock Placement Generator ----------------------------------------------------------

## Resolves interior Up (exit/entry) and Down (next-level decline) doorway specs for a chunk snapshot.
## Each portal ALWAYS opens out of a camera-facing back wall (`out_face == (0,1)` South or `(1,0)` East!).
static func _collect_portal_specs(snap: Dictionary, states: PackedByteArray, gw: int, base: Vector2i) -> Array[Dictionary]:
	var specs: Array[Dictionary] = []
	var level_n: int = int(snap.get("level", 1))
	var is_mine: bool = bool(snap.get("is_mine", false))
	var _pick_face := func(fc_c: Vector2i, pref: Vector2i) -> Vector2i:
		if pref == Vector2i(0, 1) or pref == Vector2i(1, 0):
			var wc := fc_c - pref - base
			if wc.x >= 0 and wc.y >= 0 and wc.x < gw and wc.y < gw and states[wc.y * gw + wc.x] != F:
				return pref
		for cand: Vector2i in [Vector2i(0, 1), Vector2i(1, 0)]:
			var wc := fc_c - cand - base
			if wc.x >= 0 and wc.y >= 0 and wc.x < gw and wc.y < gw and states[wc.y * gw + wc.x] != F:
				return cand
		return Vector2i(0, 1)
	if bool(snap.get("has_up", false)):
		var uc: Vector2i = snap.get("up", Vector2i.ZERO)
		var ed: Vector2i = snap.get("entry_dir", Vector2i(1, 0))
		var of: Vector2i = _pick_face.call(uc, ed)
		specs.append({
			"kind": "up",
			"floor_cell": uc,
			"wall_cell": uc - of,
			"out_face": of,
			"is_surface": level_n == 1,
			"is_down": false,
			"is_mine": is_mine,
		})
	if bool(snap.get("has_down", false)):
		var dc: Vector2i = snap.get("down", Vector2i.ZERO)
		var dd: Vector2i = snap.get("decline_dir", Vector2i(0, -1))
		var of: Vector2i = _pick_face.call(dc, -dd)
		specs.append({
			"kind": "down",
			"floor_cell": dc,
			"wall_cell": dc - of,
			"out_face": of,
			"is_surface": false,
			"is_down": true,
			"is_mine": is_mine,
		})
	return specs


static func build_chunk_data(snap: Dictionary) -> Dictionary:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	var instances: Dictionary = {}
	var instance_custom: Dictionary = {}

	var chunk_size: int = snap.chunk_size
	var pad: int = snap.pad
	var gw: int = snap.gw
	var base: Vector2i = snap.base
	var states: PackedByteArray = snap.states
	var blocked: PackedByteArray = snap.blocked
	var portals: Array = snap.portals
	var decline_slopes: Dictionary = snap.decline_slopes
	var flat_cells: Dictionary = snap.flat_cells
	var seed_val: int = snap.seed
	var cfg: Dictionary = snap.cfg
	var is_mine := bool(snap.get("is_mine", false))

	var sub := int(cfg.get("subdivisions", 4))
	var wall_h := float(cfg.get("wall_height", 1.56))
	var wall_h_var := float(cfg.get("wall_height_var", 0.26))
	var mouth_rise := float(cfg.get("mouth_rise", 0.36))
	var rim_h := float(cfg.get("rim_height", 0.40))
	var rim_h_var := float(cfg.get("rim_height_var", 0.16))
	var foot_sink := float(cfg.get("foot_sink", -0.08))
	var floor_lift := float(cfg.get("floor_lift", 0.012))
	var floor_relief := float(cfg.get("floor_relief", 0.024))
	var fade_start := 0.04
	var fade_width := 0.28
	var deep_sdf := float(cfg.get("deep_rock_sdf", 1.35))
	var max_encroach := float(cfg.get("max_encroach", 0.16))

	var n_sub := chunk_size * sub
	var n_grid := n_sub + 1
	var step_u := 1.0 / float(sub)
	var chunk_origin_w := Vector2(base + Vector2i(pad, pad))

	if not bool(snap.any_floor):
		for cy in chunk_size:
			for cx in chunk_size:
				var h00 := _eval_top_height(states, gw, base, portals, chunk_origin_w.x + float(cx), chunk_origin_w.y + float(cy), wall_h, wall_h_var, rim_h, rim_h_var, mouth_rise, seed_val)
				var h10 := _eval_top_height(states, gw, base, portals, chunk_origin_w.x + float(cx + 1), chunk_origin_w.y + float(cy), wall_h, wall_h_var, rim_h, rim_h_var, mouth_rise, seed_val)
				var h11 := _eval_top_height(states, gw, base, portals, chunk_origin_w.x + float(cx + 1), chunk_origin_w.y + float(cy + 1), wall_h, wall_h_var, rim_h, rim_h_var, mouth_rise, seed_val)
				var h01 := _eval_top_height(states, gw, base, portals, chunk_origin_w.x + float(cx), chunk_origin_w.y + float(cy + 1), wall_h, wall_h_var, rim_h, rim_h_var, mouth_rise, seed_val)
				_emit_black_quad_heights(verts, norms, colors, uvs, indices, float(cx), float(cy), float(cx + 1), float(cy + 1), h00, h10, h11, h01)
		return {"verts": verts, "norms": norms, "colors": colors, "uvs": uvs, "indices": indices, "instances": instances, "wall_count": 0}

	var portal_specs := _collect_portal_specs(snap, states, gw, base)
	var portal_clear := {}
	for ps: Dictionary in portal_specs:
		var wc: Vector2i = ps.wall_cell
		var of: Vector2i = ps.out_face
		var pp := Vector2i(-of.y, of.x)
		# Precompute exact floor height at floor_cell so carved doorway throat blends seamlessly (ZERO step jump on decline_slopes!)
		var fc_c0: Vector2i = ps.floor_cell
		ps["base_fy"] = _eval_floor_y(float(fc_c0.x) + 0.5, float(fc_c0.y) + 0.5, -1.5, floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
		# Clear the doorway throat AND immediate flanking wall cells so broad 2.7m outcrops NEVER poke into the portal!
		# Tailor-made collision-free cheek rocks are placed explicitly outside the frame below.
		for d_in: int in [0, 1, 2]:
			var row_c := wc - of * d_in
			portal_clear[row_c] = true
			if d_in <= 1:
				portal_clear[row_c + pp] = true
				portal_clear[row_c - pp] = true

	var csdf := PackedFloat32Array()
	var top_h := PackedFloat32Array()
	var floor_y := PackedFloat32Array()
	var floor_n := PackedVector3Array()
	csdf.resize(n_grid * n_grid)
	top_h.resize(n_grid * n_grid)
	floor_y.resize(n_grid * n_grid)
	floor_n.resize(n_grid * n_grid)

	for iz in n_grid:
		var wz := chunk_origin_w.y + float(iz) * step_u
		for ix in n_grid:
			var wx := chunk_origin_w.x + float(ix) * step_u
			var idx := iz * n_grid + ix

			var sd := _cell_box_sdf(states, gw, base, wx, wz)
			var n1 := _fbm2(wx * 0.44 + 13.7, wz * 0.44 - 9.3, seed_val)
			var n2 := _fbm2(wx * 1.25 - 5.1, wz * 1.25 + 21.4, seed_val + 77)
			var org := n1 * 0.68 + n2 * 0.32
			# Recess the watertight backing core inside solid rock so 100% of visible wall faces are sculpted Mountains v6 rock!
			var shift := lerpf(0.48, 0.64, org)
			var c_val := sd - shift

			# Carve a clean recessed doorway tunnel pocket into the back rock wall at every Up/Down portal!
			var portal_floor_override := false
			var portal_fy_val := 0.0
			for ps: Dictionary in portal_specs:
				var fc_c: Vector2i = ps.floor_cell
				var of: Vector2i = ps.out_face
				var px := float(fc_c.x) + 0.5
				var pz := float(fc_c.y) + 0.5
				# Coordinate along_out: 0 at floor_cell center, negative heading INTO the back rock wall!
				var along_out := (wx - px) * float(of.x) + (wz - pz) * float(of.y)
				var across := absf((wx - px) * float(-of.y) + (wz - pz) * float(of.x))
				var half_w := 0.92 if is_mine else 1.32
				var pocket_back := -1.88 if is_mine else -2.35
				if along_out <= 0.35 and along_out >= pocket_back - 0.15 and across <= half_w + 0.55:
					var d_in := maxf(across - half_w, maxf(along_out - 0.15, pocket_back - along_out))
					c_val = minf(c_val, d_in)
					if along_out < -0.15 and across <= half_w + 0.30:
						var t_in := clampf((-0.15 - along_out) / (1.50 if is_mine else 1.85), 0.0, 1.0)
						var bfy := float(ps.get("base_fy", floor_lift))
						var dy_p := 0.0
						if bool(ps.is_down):
							dy_p = (-0.28 if is_mine else -0.48) * t_in
						elif bool(ps.is_surface):
							dy_p = (0.09 if is_mine else 0.16) * t_in
						elif not is_mine:
							# Cave L2+ Up visibly rises upward into the upper cavern tunnel!
							dy_p = 0.40 * t_in
						portal_floor_override = true
						portal_fy_val = bfy + dy_p

			csdf[idx] = c_val
			top_h[idx] = _eval_top_height(states, gw, base, portals, wx, wz, wall_h, wall_h_var, rim_h, rim_h_var, mouth_rise, seed_val)
			floor_y[idx] = portal_fy_val if portal_floor_override else _eval_floor_y(wx, wz, csdf[idx], floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)

	# Exact world-space central-difference floor normals (bit-for-bit identical across chunk borders -> ZERO floor seams!)
	for iz in n_grid:
		var wz := chunk_origin_w.y + float(iz) * step_u
		for ix in n_grid:
			var wx := chunk_origin_w.x + float(ix) * step_u
			var idx := iz * n_grid + ix
			var fy_px := floor_y[iz * n_grid + (ix + 1)] if ix + 1 < n_grid else _eval_floor_y(wx + step_u, wz, csdf[idx], floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
			var fy_nx := floor_y[iz * n_grid + (ix - 1)] if ix > 0 else _eval_floor_y(wx - step_u, wz, csdf[idx], floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
			var fy_pz := floor_y[(iz + 1) * n_grid + ix] if iz + 1 < n_grid else _eval_floor_y(wx, wz + step_u, csdf[idx], floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
			var fy_nz := floor_y[(iz - 1) * n_grid + ix] if iz > 0 else _eval_floor_y(wx, wz - step_u, csdf[idx], floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
			var dydx := (fy_px - fy_nx) / (2.0 * step_u)
			var dydz := (fy_pz - fy_nz) / (2.0 * step_u)
			floor_n[idx] = Vector3(-dydx * 1.35, 1.0, -dydz * 1.35).normalized()

	var wall_vert_count := 0
	for cy in chunk_size:
		for cx in chunk_size:
			var gx := cx + pad
			var gz := cy + pad
			var on_chunk_edge := (cx == 0 or cy == 0 or cx == chunk_size - 1 or cy == chunk_size - 1)
			var all_deep := not on_chunk_edge and states[gz * gw + gx] != F
			if all_deep:
				for sz in sub + 1:
					var row := (cy * sub + sz) * n_grid + cx * sub
					for sx in sub + 1:
						if csdf[row + sx] < deep_sdf:
							all_deep = false
							break
					if not all_deep:
						break
			if all_deep:
				var i00 := (cy * sub) * n_grid + (cx * sub)
				var i10 := (cy * sub) * n_grid + ((cx + 1) * sub)
				var i11 := ((cy + 1) * sub) * n_grid + ((cx + 1) * sub)
				var i01 := ((cy + 1) * sub) * n_grid + (cx * sub)
				_emit_black_quad_heights(
					verts, norms, colors, uvs, indices,
					float(cx), float(cy), float(cx + 1), float(cy + 1),
					top_h[i00], top_h[i10], top_h[i11], top_h[i01]
				)
				continue

			for sz in sub:
				var iz := cy * sub + sz
				var z0 := float(iz) * step_u
				var z1 := float(iz + 1) * step_u
				for sx in sub:
					var ix := cx * sub + sx
					var x0 := float(ix) * step_u
					var x1 := float(ix + 1) * step_u

					var k00 := iz * n_grid + ix
					var k10 := iz * n_grid + (ix + 1)
					var k11 := (iz + 1) * n_grid + (ix + 1)
					var k01 := (iz + 1) * n_grid + ix

					var v00 := csdf[k00]
					var v10 := csdf[k10]
					var v11 := csdf[k11]
					var v01 := csdf[k01]

					var mask := (1 if v00 >= 0.0 else 0) | (2 if v10 >= 0.0 else 0) | (4 if v11 >= 0.0 else 0) | (8 if v01 >= 0.0 else 0)

					if mask == 0:
						var p00 := Vector3(x0, floor_y[k00], z0)
						var p10 := Vector3(x1, floor_y[k10], z0)
						var p11 := Vector3(x1, floor_y[k11], z1)
						var p01 := Vector3(x0, floor_y[k01], z1)
						_emit_floor_poly(
							verts, norms, colors, uvs, indices,
							[p00, p10, p11, p01],
							[floor_n[k00], floor_n[k10], floor_n[k11], floor_n[k01]],
							[-v00, -v10, -v11, -v01]
						)
					elif mask == 15:
						var p00 := Vector3(x0, top_h[k00], z0)
						var p10 := Vector3(x1, top_h[k10], z0)
						var p11 := Vector3(x1, top_h[k11], z1)
						var p01 := Vector3(x0, top_h[k01], z1)
						_emit_cap_poly(verts, norms, colors, uvs, indices, [p00, p10, p11, p01], [v00, v10, v11, v01], fade_start, fade_width, chunk_origin_w, seed_val, true)
					else:
						var corners_xz: Array[Vector2] = [Vector2(x0, z0), Vector2(x1, z0), Vector2(x1, z1), Vector2(x0, z1)]
						var vals: Array[float] = [v00, v10, v11, v01]
						var hs: Array[float] = [top_h[k00], top_h[k10], top_h[k11], top_h[k01]]
						var fys: Array[float] = [floor_y[k00], floor_y[k10], floor_y[k11], floor_y[k01]]
						var fns: Array[Vector3] = [floor_n[k00], floor_n[k10], floor_n[k11], floor_n[k01]]
						wall_vert_count += _emit_mixed_subcell(
							verts, norms, colors, uvs, indices,
							corners_xz, vals, hs, fys, fns, mask,
							chunk_origin_w, states, gw, base,
							foot_sink, fade_start, fade_width, max_encroach, seed_val, true
						)

	# S5-10 / S5-11 Modular rock walls & rubble:
	# BOTH Caves and Mines use the owner-approved Mountains v6 (mk_*) rock kit (buttresses, outcrops, boulders, rubble)
	# with underground rock_kit shading for dramatic faceted granite walls & jagged broken foreground rims!
	var torch_walls := {}
	var track_set := {}
	if is_mine:
		for tr: Dictionary in snap.get("torches", []):
			torch_walls[tr["cell"] as Vector2i] = true
		for tc: Vector2i in snap.get("track_cells", []):
			track_set[tc] = true
	_plan_mine_mountain_rocks(
		instances, instance_custom, states, blocked, portals, gw, base, chunk_size, pad,
		chunk_origin_w, wall_h, rim_h, mouth_rise, seed_val, cfg, torch_walls, track_set, portal_clear
	)

	# S5-11 The Mine: reworked 1024px PBR Google Colab rails (straight + seamless 90-deg turns) & wall torches,
	# plus untouched latest origin/world3d supports (st_mine_beam), carts (st_mine_cart), and rock/dirt piles!
	var fx_flames: Array[Dictionary] = []
	var mover_specs: Array[Dictionary] = []
	if is_mine:
		_plan_mine_props(
			snap, instances, fx_flames, mover_specs,
			states, blocked, gw, base, chunk_size, pad, chunk_origin_w,
			floor_lift, floor_relief, decline_slopes, flat_cells, seed_val, portal_clear
		)

	# Interior Up/Down Doorways:
	# - Mines: mount our approved 90-deg perpendicular PBR oak portal (`mi_adit_frame.glb`), extend steel rails straight
	#   through the doorway, and add a flanking warm wall torch beside the portal!
	# - Caves: frame the carved natural rock doorway cleanly with grounded v20 rock cheeks (zero floating rocks)!
	# - Both: emit recessed daylight opening + sunlit floor spill at L1 `up`, or pitch-black descending drift at `down` / L2+ `up`!
	var rect := Rect2i((snap.chunk as Vector2i) * chunk_size, Vector2i(chunk_size, chunk_size))
	var portal_visuals: Array[Dictionary] = []
	for ps: Dictionary in portal_specs:
		var fc_c: Vector2i = ps.floor_cell
		if not rect.has_point(fc_c):
			continue
		var of: Vector2i = ps.out_face
		var wc: Vector2i = ps.wall_cell
		var perp := Vector2i(-of.y, of.x)
		var yaw_p := PI * 0.5 if of == Vector2i(1, 0) else 0.0
		var lp_fc := Vector2(fc_c - rect.position) + Vector2(0.5, 0.5)
		var lp_mouth := lp_fc - Vector2(of) * 0.44
		var fy := _eval_floor_y(float(fc_c.x) + 0.5, float(fc_c.y) + 0.5, -1.5, floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
		# Sample true world terrain height profile (relative to fy) along the 8 floor-beam segments so the beam/mist
		# hugs decline_slopes & undulating cave terrain cleanly with ZERO stepped-dirt intersection seams!
		var is_surf_p := bool(ps.is_surface)
		var is_dn_p := bool(ps.is_down)
		var pz_back := -0.98 if is_mine else -2.15
		var pz_front := 2.25 if (is_mine and is_surf_p) else (0.08 if is_mine else (-0.85 if is_surf_p else -0.35))
		var f_prof := PackedFloat32Array()
		f_prof.resize(9)
		var mouth_w := Vector2(float(fc_c.x) + 0.5, float(fc_c.y) + 0.5) - Vector2(of) * 0.44
		for si in 9:
			var lz := lerpf(pz_back, pz_front, float(si) / 8.0)
			var along_o := lz - 0.44
			if along_o < -0.15:
				var t_in := clampf((-0.15 - along_o) / (1.50 if is_mine else 1.85), 0.0, 1.0)
				if is_dn_p:
					f_prof[si] = (-0.28 if is_mine else -0.48) * t_in
				elif is_surf_p:
					f_prof[si] = (0.09 if is_mine else 0.16) * t_in
				elif not is_mine:
					f_prof[si] = 0.40 * t_in
				else:
					f_prof[si] = 0.0
			else:
				var max_rel := -10.0
				for lat: float in [-0.65, 0.0, 0.65]:
					var sw := mouth_w + Vector2(of) * lz + Vector2(perp) * lat
					var sy := _eval_floor_y(sw.x, sw.y, -1.5, floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
					max_rel = maxf(max_rel, sy - fy)
				f_prof[si] = max_rel
		# Smooth terrain profile (2-pass max-preserving blend) so mist/sunbeams never crease on discrete decline_slopes steps!
		for _sm in 2:
			var sm_p := f_prof.duplicate()
			for si in range(1, 8):
				sm_p[si] = maxf(f_prof[si], 0.25 * f_prof[si - 1] + 0.50 * f_prof[si] + 0.25 * f_prof[si + 1])
			f_prof = sm_p
		portal_visuals.append({
			"pos": Vector3(lp_mouth.x, fy, lp_mouth.y),
			"out_face": of,
			"is_mine": is_mine,
			"is_surface": is_surf_p,
			"is_down": is_dn_p,
			"floor_profile": f_prof,
		})
		if is_mine:
			# Mount our approved 90-degree perpendicular Cycles PBR oak timber portal FLUSH in the carved rock opening!
			_add_inst(instances, "mi_adit_frame", Vector3(lp_mouth.x, fy - 0.04, lp_mouth.y), yaw_p, Vector3(0.62, 0.64, 0.62))
			# Tailor-made compact Mountains v6 cheek shoulders tightly hugging OUTSIDE the timber frame (ZERO rock inside doorway!)
			for sgn: int in [-1, 1]:
				var cpos := lp_mouth + Vector2(perp * sgn) * 1.58 - Vector2(of) * 0.24
				var cyaw := (deg_to_rad(28.0) if of == Vector2i(0, 1) else deg_to_rad(62.0)) + float(sgn) * 0.16
				var bpid := "mk_boulder_a" if sgn < 0 else "mk_boulder_b"
				_add_mk(instances, instance_custom, bpid, sgn > 0, Vector3(cpos.x, fy - 0.08, cpos.y), cyaw, Vector3(0.64, 1.24, 0.64), 0.0, 0.35 + float(sgn) * 0.2, 1.50, false)
				var foot_p := lp_mouth + Vector2(perp * sgn) * 1.24 + Vector2(of) * 0.24
				_add_mk(instances, instance_custom, "mk_boulder_c", sgn < 0, Vector3(foot_p.x, fy - 0.06, foot_p.y), PI * 0.25, Vector3(0.48, 0.52, 0.46), 0.0, 0.65, 0.48, true)
			# Extend continuous steel rails straight through the timber doorway, pitched cleanly along the exact carved slope!
			var rail_yaw := 0.0 if of.y != 0 else PI * 0.5
			if not track_set.has(fc_c):
				_add_inst(instances, "mi_rail_straight", Vector3(lp_fc.x, fy + 0.006, lp_fc.y), rail_yaw, Vector3.ONE)
			var lp_in := lp_fc - Vector2(of) * 1.0
			var fy_in := fy + (-0.15 if bool(ps.is_down) else (0.048 if bool(ps.is_surface) else 0.0)) + 0.010
			var pitch_r := (-0.19 if bool(ps.is_down) else (0.06 if bool(ps.is_surface) else 0.0))
			if not instances.has("mi_rail_straight"):
				instances["mi_rail_straight"] = []
			var rb := Basis(Vector3.UP, yaw_p) * Basis(Vector3.RIGHT, pitch_r)
			(instances["mi_rail_straight"] as Array).append(Transform3D(rb, Vector3(lp_in.x, fy_in, lp_in.y)))
			# Mount a warm flickering wall torch on the 100% camera-visible outer timber post!
			# For South-facing (0,+1), +perp is (-1,0) upper-left post; for East-facing (+1,0), -perp is (0,-1) upper-right post!
			var torch_side := 1.0 if of == Vector2i(0, 1) else -1.0
			var tsc := 0.74
			var tp := lp_mouth + Vector2(perp) * (0.86 * torch_side) + Vector2(of) * 0.22
			var tpos := Vector3(tp.x, fy + 1.12, tp.y)
			_add_inst(instances, "mi_torch_wall", tpos, yaw_p, Vector3(tsc, tsc, tsc))
			var cup_w := tpos + Basis(Vector3.UP, yaw_p) * (Vector3(0.0, 0.3082, 0.2419) * tsc)
			fx_flames.append({"pos": cup_w, "power": 1.22, "coal": false})
		else:
			# Caves: 100% Mountains v6 (mk_*) natural granite fault-cleft portal matching the surrounding cave walls
			# and owner-approved exterior cave mouths!
			# Uses exact diagonal camera symmetry (x <-> z, yaw -> 90 - yaw, mirror flip) between South (0,+1) and East (+1,0)
			# so ZERO open -Z backs are ever visible and ZERO floating rocks exist (100% ground-rooted)!
			var is_east_f := (of == Vector2i(1, 0))
			var _place_cave_mk := func(pid: String, lx: float, lz: float, dy: float, yaw_deg: float, sc3: Vector3, mir: bool, nat_h: float, is_rim_f: bool) -> void:
				var p_x := lz if is_east_f else lx
				var p_z := lx if is_east_f else lz
				var y_rad := deg_to_rad(90.0 - yaw_deg if is_east_f else yaw_deg)
				var m_flag := (not mir) if is_east_f else mir
				_add_mk(instances, instance_custom, pid, m_flag, Vector3(lp_mouth.x + p_x, fy + dy, lp_mouth.y + p_z), y_rad, sc3, 0.0, 0.42, nat_h * sc3.y + dy, is_rim_f)

			# 1. Left & Right tall ground-rooted Mountains v6 granite portal jaws framing a wider ~1.95m opening!
			#    Left jaw = terraced mk_outcrop_a, Right jaw = sheer vertical mk_buttress_b!
			_place_cave_mk.call("mk_outcrop_a", -1.68, -0.22, -0.14, 34.0, Vector3(0.38, 0.46, 0.36), false, 4.31, false)
			_place_cave_mk.call("mk_buttress_b", 1.44, -0.34, -0.36, 46.0, Vector3(0.20, 0.185, 0.19), false, 12.01, false)

			# 2. Recessed inner tunnel granite cheeks deepening the wide 3D opening into the mountain!
			_place_cave_mk.call("mk_boulder_a", -1.36, -0.96, -0.14, 40.0, Vector3(0.68, 1.36, 0.66), false, 1.22, false)
			_place_cave_mk.call("mk_boulder_b",  1.34, -0.98, -0.14, 52.0, Vector3(0.66, 1.32, 0.66), true,  1.28, false)

			# 3. Outer shoulder outcrops bonding seamlessly into the adjacent Mountains v6 cave walls!
			_place_cave_mk.call("mk_boulder_b", -2.02,  0.10, -0.10, 32.0, Vector3(0.72, 1.22, 0.68), true,  1.28, false)
			_place_cave_mk.call("mk_boulder_a",  1.92,  0.04, -0.10, 56.0, Vector3(0.72, 1.20, 0.68), false, 1.22, false)

			# 4. Ground-rooted wall-foot granite curb stones & scree funneling the open earthen path cleanly into the opening!
			#    (ZERO stairs, wide central trail stays 100% open and walkable!)
			var curb_dy := -0.10 if is_dn_p else (0.04 if not is_surf_p else -0.04)
			_place_cave_mk.call("mk_boulder_c", -1.24,  0.34, -0.06, 42.0, Vector3(0.56, 0.56, 0.52), false, 0.84, true)
			_place_cave_mk.call("mk_boulder_c",  1.22,  0.36, -0.06, 48.0, Vector3(0.54, 0.54, 0.50), true,  0.84, true)
			_place_cave_mk.call("mk_boulder_d", -1.10,  0.96, -0.05, 38.0, Vector3(0.68, 0.62, 0.62), true,  0.56, true)
			_place_cave_mk.call("mk_boulder_d",  1.10,  0.94, -0.05, 52.0, Vector3(0.66, 0.60, 0.60), false, 0.56, true)
			_place_cave_mk.call("mk_rubble_a",  -0.98,  0.08, curb_dy, 45.0, Vector3(0.58, 0.54, 0.58), false, 0.28, true)
			_place_cave_mk.call("mk_rubble_a",   0.98,  0.10, curb_dy, 45.0, Vector3(0.58, 0.54, 0.58), true,  0.28, true)

	return {
		"verts": verts,
		"norms": norms,
		"colors": colors,
		"uvs": uvs,
		"indices": indices,
		"instances": instances,
		"instance_custom": instance_custom,
		"fx_flames": fx_flames,
		"mover_specs": mover_specs,
		"portal_visuals": portal_visuals,
		"wall_count": wall_vert_count,
	}


static func build_mesh_from_data(data: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	var verts: PackedVector3Array = data.verts
	if verts.is_empty():
		return mesh
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = data.norms
	arrays[Mesh.ARRAY_COLOR] = data.colors
	arrays[Mesh.ARRAY_TEX_UV] = data.uvs
	arrays[Mesh.ARRAY_INDEX] = data.indices
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


# --- Blender-Sculpted Modular Rock Placement (100% deterministic, worker-thread pure math) -----------------------------

static func _add_inst(instances: Dictionary, pid: String, pos: Vector3, yaw: float, scale3: Vector3) -> void:
	if not instances.has(pid):
		instances[pid] = []
	var b := Basis(Vector3.UP, yaw).scaled(scale3)
	(instances[pid] as Array).append(Transform3D(b, pos))


static func _add_mk(
	instances: Dictionary, custom_data: Dictionary,
	pid: String, mirrored: bool, pos: Vector3, yaw: float, scale3: Vector3,
	foot_y: float, dice: float, tall_y: float, is_rim: bool
) -> void:
	var key := pid + (Mountains3D.MIRROR if mirrored else "")
	if not instances.has(key):
		instances[key] = []
		custom_data[key] = []
	var b := Basis(Vector3.UP, yaw) * Basis.from_scale(scale3)
	(instances[key] as Array).append(Transform3D(b, pos))
	var flags := (1.0 if mirrored else 0.0) + (2.0 if is_rim else 0.0)
	(custom_data[key] as Array).append(Color(foot_y, dice, maxf(tall_y, 0.25), flags))


## Underground Mine Walls Built From the Owner-Approved Mountains v6 Rock Kit (mk_*).
## Geometry rules from tools/world3d/pieces/rock_kit.py:
## - Local +Z faces the viewer (256-deg wrap at base, 360-deg closed crest, open back at -Z).
## - Tall back walls (st==T) place interlocking staggered mk_outcrop_a / mk_buttress_a / mk_buttress_b masses
##   angled toward camera +45 deg (within +-35 deg so ZERO open backs are ever seen!), bonded at floor foot
##   with mk_boulder_a..d & mk_rubble_a (strictly clearing rails and wall-torch brackets).
## - Low broken cutaway front rims (st==L) place camera-facing mk_boulder_a..d (yaw ~ 45 deg +- 22 deg)
##   + floor-side mk_rubble_a scree so foreground cutaways show jagged faceted mountain granite with ZERO open backs!
static func _plan_mine_mountain_rocks(
	instances: Dictionary, custom_data: Dictionary,
	states: PackedByteArray, blocked: PackedByteArray, portals: Array,
	gw: int, base: Vector2i, chunk_size: int, pad: int,
	chunk_origin_w: Vector2, wall_h: float, rim_h: float, mouth_rise: float,
	seed_val: int, _cfg: Dictionary, torch_walls: Dictionary, track_set: Dictionary,
	portal_clear: Dictionary = {}
) -> void:
	var boulders := ["mk_boulder_a", "mk_boulder_b", "mk_boulder_c"]
	var small_boulders := ["mk_boulder_c", "mk_boulder_d"]
	# Track wall cells already dominated by an inside-corner hero buttress so straight walls don't double-stack
	var corner_covered := {}

	# Pass 1: Inside 90-degree rock corners (floor cell has tall rock on BOTH -X and -Z) -> broad camera-facing mountain mass!
	for cy in chunk_size:
		for cx in chunk_size:
			var gx := cx + pad
			var gz := cy + pad
			if states[gz * gw + gx] != F:
				continue
			var rock_nx := gx > 0 and states[gz * gw + (gx - 1)] == T
			var rock_nz := gz > 0 and states[(gz - 1) * gw + gx] == T
			if not (rock_nx and rock_nz):
				continue
			var world_c := base + Vector2i(gx, gz)
			if portal_clear.has(world_c + Vector2i(-1, 0)) or portal_clear.has(world_c + Vector2i(0, -1)) or portal_clear.has(world_c + Vector2i(-1, -1)):
				continue
			var cdice := hash([seed_val, world_c, 901])
			var crng := RandomNumberGenerator.new()
			crng.seed = cdice
			var mir := crng.randf() < 0.5
			var cyaw := PI * 0.25 + crng.randf_range(-0.16, 0.16)
			# Always use crisp, deeply-ribbed mk_outcrop_a for inside corners (eliminates smooth rounded buttress flank!)
			var sc := crng.randf_range(0.45, 0.53)
			var h_sc := sc * crng.randf_range(0.86, 0.98)
			var sink := -0.14
			var cpos := Vector3(float(cx) - 0.66, sink, float(cy) - 0.66)
			_add_mk(instances, custom_data, "mk_outcrop_a", mir, cpos, cyaw, Vector3(sc, h_sc, sc), 0.0, crng.randf(), 4.31 * h_sc + sink, false)
			corner_covered[world_c + Vector2i(-1, 0)] = true
			corner_covered[world_c + Vector2i(0, -1)] = true

	# Pass 2: Tall back walls (st==T) & Jagged low foreground rims (st==L)
	for cy in chunk_size:
		for cx in chunk_size:
			var gx := cx + pad
			var gz := cy + pad
			var st := states[gz * gw + gx]
			var world_c := base + Vector2i(gx, gz)
			var cell_mid := Vector2(float(cx) + 0.5, float(cy) + 0.5)

			if st == T:
				if portal_clear.has(world_c):
					continue
				var floor_dirs: Array[Vector2i] = []
				for d: Vector2i in [Vector2i(0, 1), Vector2i(1, 0), Vector2i(0, -1), Vector2i(-1, 0)]:
					var fx := gx + d.x
					var fz := gz + d.y
					if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
						floor_dirs.append(d)

				# Outer convex diagonal rock spur touching floor at (+1, +1) etc.
				if floor_dirs.is_empty():
					for diag: Vector2i in [Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
						var fx := gx + diag.x
						var fz := gz + diag.y
						if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
							var ddice := hash([seed_val, world_c, diag, 929])
							var drng := RandomNumberGenerator.new()
							drng.seed = ddice
							var mir := drng.randf() < 0.5
							var out_v := Vector2(diag).normalized()
							var cyaw := PI * 0.25 + drng.randf_range(-0.32, 0.32)
							var sc := drng.randf_range(0.40, 0.48)
							var h_sc := (wall_h / 4.31) * drng.randf_range(0.94, 1.12)
							var pos2 := cell_mid - out_v * 0.34
							_add_mk(instances, custom_data, "mk_outcrop_a", mir, Vector3(pos2.x, -0.12, pos2.y), cyaw, Vector3(sc, h_sc, sc), 0.0, drng.randf(), 4.31 * h_sc - 0.12, false)
							break
					continue

				# Portal mouth rise near mine entrance/descent
				var extra_h := 0.0
				var wx_c := chunk_origin_w.x + cell_mid.x
				var wz_c := chunk_origin_w.y + cell_mid.y
				for pt: Vector2i in portals:
					var dp := Vector2(wx_c - (float(pt.x) + 0.5), wz_c - (float(pt.y) + 0.5)).length()
					if dp < 3.2:
						extra_h = maxf(extra_h, mouth_rise * smoothstep(3.2, 0.8, dp))

				var has_torch := torch_walls.has(world_c)
				for d: Vector2i in floor_dirs:
					var out_v := Vector2(d)
					var along := Vector2(-out_v.y, out_v.x)
					var dice := hash([seed_val, world_c, d, 911])
					var rng := RandomNumberGenerator.new()
					rng.seed = dice
					var mir := rng.randf() < 0.5
					var adj_floor := world_c + d
					var has_rail_adj := track_set.has(adj_floor)

					# Only South (0,+1) and East (+1,0) walls face the camera; North/West pockets use compact camera-facing boulders!
					if not (d == Vector2i(0, 1) or d == Vector2i(1, 0)):
						var byaw := PI * 0.25 + rng.randf_range(-0.28, 0.28)
						var bsc := rng.randf_range(0.76, 0.96)
						var bh := bsc * rng.randf_range(0.95, 1.15)
						var bpos := cell_mid + out_v * 0.06
						var bpid: String = "mk_boulder_a" if posmod(dice, 2) == 0 else "mk_boulder_b"
						_add_mk(instances, custom_data, bpid, mir, Vector3(bpos.x, -0.08, bpos.y), byaw, Vector3(bsc, bh, bsc), 0.0, rng.randf(), 1.25 * bh - 0.08, false)
						continue

					# Camera-friendly yaw bias strictly within +-20 deg of camera +45 deg (South -> +26 deg, East -> +64 deg)
					# matching rock_section.json so ZERO grazing stretched side flanks are ever seen!
					var base_yaw := deg_to_rad(26.0) if d == Vector2i(0, 1) else deg_to_rad(64.0)

					if has_torch:
						# Torch mount wall: crisp high-res mk_outcrop_a positioned so its steepest granite shoulder
						# at y=1.02 bolts DEAD FLUSH behind the iron torch backplate on BOTH South and East walls!
						var tyaw := deg_to_rad(14.0) if d == Vector2i(0, 1) else deg_to_rad(76.0)
						var t_mir := false
						var sc_w := 0.45
						var sc_h := ((wall_h + extra_h) / 4.31) * 1.24
						var sc_d := 0.41
						var tpos := cell_mid - out_v * 0.22
						_add_mk(instances, custom_data, "mk_outcrop_a", t_mir, Vector3(tpos.x, -0.10, tpos.y), tyaw, Vector3(sc_w, sc_h, sc_d), 0.0, rng.randf(), 4.31 * sc_h - 0.10, false)
					else:
						# Interlocking broad high-res Mountains v6 cliff wall (~1.65-1.95m tall):
						# Strictly cycles across 3 distinct high-res pieces (mk_outcrop_a, mk_buttress_a, deep-sunk mk_buttress_b)
						# so adjacent wall cells NEVER form a mirrored butterfly/Rorschach seam AND stay ~30% leaner on triangles!
						var stride_cell := (posmod(world_c.x + world_c.y, 2) == 0)
						var pgx := gx - int(along.x); var pgz := gz - int(along.y)
						var ngx := gx + int(along.x); var ngz := gz + int(along.y)
						var prev_t := pgx >= 0 and pgz >= 0 and pgx < gw and pgz < gw and states[pgz * gw + pgx] == T
						var next_t := ngx >= 0 and ngz >= 0 and ngx < gw and ngz < gw and states[ngz * gw + ngx] == T
						var prev_torch := torch_walls.has(world_c - Vector2i(int(along.x), int(along.y)))
						var next_torch := torch_walls.has(world_c + Vector2i(int(along.x), int(along.y)))
						var place_major := (not corner_covered.has(world_c)) and (stride_cell or not prev_t or not next_t)
						# Adjacent to a torch's wide mk_outcrop_a: always use a DIFFERENT piece (buttress) instead of a mirrored twin!
						var adj_torch := prev_torch or next_torch

						if place_major or adj_torch:
							var cyaw := base_yaw + rng.randf_range(-0.14, 0.14)
							# Deterministic 3-piece cycle along wall eliminates side-by-side identical/mirrored twins!
							var cycle := posmod(world_c.x * 2 + world_c.y * 3, 3)
							if adj_torch and cycle == 0:
								cycle = 1 + posmod(dice, 2)
							if cycle == 0:
								# Broad terraced mountain outcrop (mk_outcrop_a: width 5.68, height 4.31, front_z 2.54)
								var sc := rng.randf_range(0.45, 0.53)
								var h_sc := ((wall_h + extra_h) / 4.31) * rng.randf_range(1.06, 1.22)
								var d_sc := sc * rng.randf_range(0.84, 0.94)
								var push := 2.54 * d_sc - 0.54
								var pos2 := cell_mid - out_v * push + along * rng.randf_range(-0.16, 0.16)
								_add_mk(instances, custom_data, "mk_outcrop_a", mir, Vector3(pos2.x, -0.12, pos2.y), cyaw, Vector3(sc, h_sc, d_sc), 0.0, rng.randf(), 4.31 * h_sc - 0.12, false)
							elif cycle == 1:
								# Broad deep-sunk mountain buttress A — yaw locked close to camera (+45 deg +- 12 deg)
								# so ONLY crisp sculpted front ribs show (zero smooth grazing side flank!)
								var a_yaw := PI * 0.25 + rng.randf_range(-0.18, 0.18)
								var sc := rng.randf_range(0.24, 0.28)
								var h_sc := ((wall_h + extra_h + 0.36) / 9.87) * rng.randf_range(0.98, 1.10)
								var d_sc := sc * rng.randf_range(0.82, 0.92)
								var push := 4.25 * d_sc - 0.54
								var pos2 := cell_mid - out_v * push + along * rng.randf_range(-0.14, 0.14)
								_add_mk(instances, custom_data, "mk_buttress_a", mir, Vector3(pos2.x, -0.34, pos2.y), a_yaw, Vector3(sc, h_sc, d_sc), 0.0, rng.randf(), 9.87 * h_sc - 0.34, false)
							else:
								# Deep-sunk broad lower cliff face of buttress B — yaw tightly biased toward camera (+45 deg +- 14 deg)
								# so ONLY crisp front-facing granite ribs show (zero smooth grazing side flank)!
								var b_yaw := PI * 0.25 + rng.randf_range(-0.22, 0.22)
								var sc := rng.randf_range(0.22, 0.25)
								var h_sc := ((wall_h + extra_h + 0.36) / 12.01) * rng.randf_range(0.92, 1.02)
								var d_sc := sc * rng.randf_range(0.84, 0.94)
								var push := 3.67 * d_sc - 0.54
								var pos2 := cell_mid - out_v * push + along * rng.randf_range(-0.14, 0.14)
								_add_mk(instances, custom_data, "mk_buttress_b", mir, Vector3(pos2.x, -0.38, pos2.y), b_yaw, Vector3(sc, h_sc, d_sc), 0.0, rng.randf(), 12.01 * h_sc - 0.38, false)
						else:
							# Neighbors along both sides are already broad 2.4-2.8m overlapping outcrops/buttresses;
							# place a natural-scale shoulder stone at base to bond the saddle seam cleanly (~80% fewer tris!).
							var fyaw := PI * 0.25 + rng.randf_range(-0.28, 0.28)
							var fsc := rng.randf_range(0.62, 0.78)
							var fpos := cell_mid + out_v * 0.12 + along * rng.randf_range(-0.16, 0.16)
							var fpid: String = "mk_boulder_a" if posmod(dice + 3, 2) == 0 else "mk_boulder_b"
							_add_mk(instances, custom_data, fpid, mir, Vector3(fpos.x, -0.06, fpos.y), fyaw, Vector3(fsc, fsc * rng.randf_range(0.88, 1.05), fsc * 0.85), 0.0, rng.randf(), 1.24 * fsc, true)

					# Wall-foot bonding talus boulders (strictly skip directly under torches AND adjacent to rail tracks!)
					if not has_torch and not has_rail_adj and rng.randf() < 0.72:
						var bp := cell_mid + out_v * rng.randf_range(0.32, 0.44) + along * rng.randf_range(-0.30, 0.30)
						var bpid: String = boulders[posmod(dice + 7, 3)]
						var b_nat_h := 1.22 if bpid == "mk_boulder_a" else (1.28 if bpid == "mk_boulder_b" else 0.84)
						var bsc := rng.randf_range(0.36, 0.52) if bpid != "mk_boulder_c" else rng.randf_range(0.50, 0.72)
						var byaw := PI * 0.25 + rng.randf_range(-0.34, 0.34)
						_add_mk(instances, custom_data, bpid, rng.randf() < 0.5, Vector3(bp.x, -0.06, bp.y), byaw, Vector3(bsc, bsc * rng.randf_range(0.75, 0.98), bsc * 0.86), 0.0, rng.randf(), b_nat_h * bsc, true)

					# Wall-foot mountain scree/rubble apron (strictly skip rail cells so steel tracks stay 100% crisp!)
					if not has_rail_adj and rng.randf() < 0.68:
						var rp := cell_mid + out_v * rng.randf_range(0.50, 0.66) + along * rng.randf_range(-0.28, 0.28)
						var rsc := rng.randf_range(0.48, 0.72)
						var ryaw := PI * 0.25 + rng.randf_range(-0.32, 0.32)
						_add_mk(instances, custom_data, "mk_rubble_a", rng.randf() < 0.5, Vector3(rp.x, -0.02, rp.y), ryaw, Vector3(rsc, rsc * rng.randf_range(0.78, 1.05), rsc), 0.0, rng.randf(), 0.28 * rsc, true)

			elif st == L:
				# Jagged broken low foreground cutaway rim (~0.42-0.68m tall) using broad overlapping camera-facing Mountains v6 boulders!
				# CRITICAL: Every rim boulder faces camera (+45 deg +- 22 deg) so ZERO open -Z backs are ever visible!
				# When tucked just behind a tall wall (thin divider between corridors), keep height compact so it
				# still frames the north corridor cleanly without peeking over the tall wall's black void cap!
				var behind_tall := (gz + 1 < gw and states[(gz + 1) * gw + gx] == T) or (gx + 1 < gw and states[gz * gw + (gx + 1)] == T)
				var rim_cap := 0.72 if behind_tall else 1.0
				var floor_dirs: Array[Vector2i] = []
				for d: Vector2i in [Vector2i(0, -1), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(1, 0)]:
					var fx := gx + d.x
					var fz := gz + d.y
					if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
						floor_dirs.append(d)

				if floor_dirs.is_empty():
					# Outer diagonal rim corner touching floor diagonally
					for diag: Vector2i in [Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(1, 1)]:
						var fx := gx + diag.x
						var fz := gz + diag.y
						if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
							var ddice := hash([seed_val, world_c, diag, 961])
							var drng := RandomNumberGenerator.new()
							drng.seed = ddice
							var out_v := Vector2(diag).normalized()
							var rpos := cell_mid + out_v * 0.14
							var ryaw := PI * 0.25 + drng.randf_range(-0.34, 0.34)
							var bpid: String = boulders[posmod(ddice, 3)]
							var nat_h := 1.22 if bpid == "mk_boulder_a" else (1.28 if bpid == "mk_boulder_b" else 0.84)
							var sc := (rim_h / nat_h) * drng.randf_range(1.12, 1.58) * rim_cap
							_add_mk(instances, custom_data, bpid, drng.randf() < 0.5, Vector3(rpos.x, -0.07, rpos.y), ryaw, Vector3(sc * drng.randf_range(1.12, 1.38), sc, sc * drng.randf_range(0.95, 1.18)), 0.0, drng.randf(), nat_h * sc, true)
							break
					continue

				for d: Vector2i in floor_dirs:
					var out_v := Vector2(d)
					var along := Vector2(-out_v.y, out_v.x)
					var dice := hash([seed_val, world_c, d, 953])
					var rng := RandomNumberGenerator.new()
					rng.seed = dice
					var adj_floor := world_c + d
					var has_rail_adj := track_set.has(adj_floor)

					# Primary faceted mountain rim boulder facing camera (+45 deg +- 22 deg), wide enough to overlap neighbors!
					var rpos := cell_mid + out_v * rng.randf_range(0.08, 0.18) + along * rng.randf_range(-0.14, 0.14)
					var ryaw := PI * 0.25 + rng.randf_range(-0.34, 0.34)
					var bpid: String = boulders[posmod(dice, 3)]
					var nat_h := 1.22 if bpid == "mk_boulder_a" else (1.28 if bpid == "mk_boulder_b" else 0.84)
					var sc := (rim_h / nat_h) * rng.randf_range(1.10, 1.56) * rim_cap
					_add_mk(instances, custom_data, bpid, rng.randf() < 0.5, Vector3(rpos.x, -0.07, rpos.y), ryaw, Vector3(sc * rng.randf_range(1.14, 1.40), sc, sc * rng.randf_range(0.95, 1.18)), 0.0, rng.randf(), nat_h * sc, true)

					# Secondary lower stepped stone creating authentic broken mountain-ledge silhouette
					if rng.randf() < 0.72:
						var sp := cell_mid + out_v * rng.randf_range(0.22, 0.34) + along * rng.randf_range(-0.34, 0.34)
						var spid: String = small_boulders[posmod(dice + 5, 2)]
						var s_nat_h := 0.84 if spid == "mk_boulder_c" else 0.56
						var ssc := rng.randf_range(0.48, 0.74) if spid == "mk_boulder_c" else rng.randf_range(0.58, 0.88)
						var syaw := PI * 0.25 + rng.randf_range(-0.34, 0.34)
						_add_mk(instances, custom_data, spid, rng.randf() < 0.5, Vector3(sp.x, -0.05, sp.y), syaw, Vector3(ssc, ssc * rng.randf_range(0.80, 1.08), ssc), 0.0, rng.randf(), s_nat_h * ssc, true)

					# Inner floor-edge rubble apron (skip rail cells!)
					if not has_rail_adj and rng.randf() < 0.55:
						var rp := cell_mid + out_v * rng.randf_range(0.42, 0.56) + along * rng.randf_range(-0.24, 0.24)
						var rsc := rng.randf_range(0.44, 0.66)
						_add_mk(instances, custom_data, "mk_rubble_a", rng.randf() < 0.5, Vector3(rp.x, -0.02, rp.y), PI * 0.25 + rng.randf_range(-0.28, 0.28), Vector3(rsc, rsc * 0.85, rsc), 0.0, rng.randf(), 0.28 * rsc, true)


# --- S5-11 The Mine: Reworked Colab Rails & Wall Torches + Untouched world3d Supports, Carts & Rock/Dirt Piles --------

## Exact yaw (around Godot +Y) for mi_rail_turn connecting unordered cardinal neighbor pair {a, b}.
## At yaw=0, mi_rail_turn connects North (0,-1) <-> East (+1,0).
static func _rail_turn_yaw(a: Vector2i, b: Vector2i) -> float:
	var has_n := (a == Vector2i(0, -1) or b == Vector2i(0, -1))
	var has_s := (a == Vector2i(0, 1) or b == Vector2i(0, 1))
	var has_e := (a == Vector2i(1, 0) or b == Vector2i(1, 0))
	if has_n and has_e:
		return 0.0
	if has_n and not has_e:
		return PI * 0.5
	if has_s and not has_e:
		return PI
	return -PI * 0.5


## Exact piecewise-smooth rail centerline (straight segments + R=0.500 quarter-circle arcs matching mi_rail_turn!).
static func _exact_rail_polyline(track_cells: Array) -> Array[Vector2]:
	var pts: Array[Vector2] = []
	var n := track_cells.size()
	if n < 2:
		return pts
	for i in n:
		var tc: Vector2i = track_cells[i]
		var center := Vector2(tc) + Vector2(0.5, 0.5)
		var prev_d: Vector2i = (track_cells[i - 1] as Vector2i) - tc if i > 0 else tc - (track_cells[i + 1] as Vector2i)
		var next_d: Vector2i = (track_cells[i + 1] as Vector2i) - tc if i + 1 < n else tc - (track_cells[i - 1] as Vector2i)
		var p_in := center + Vector2(prev_d) * 0.5
		var p_out := center + Vector2(next_d) * 0.5
		if prev_d == -next_d or prev_d == next_d:
			if pts.is_empty():
				pts.append(p_in)
			pts.append(center)
			pts.append(p_out)
		else:
			# Quarter-circle arc centered at cell corner (center + 0.5*(prev_d + next_d)), radius 0.500!
			var corner := center + Vector2(prev_d + next_d) * 0.5
			var a0 := atan2(p_in.y - corner.y, p_in.x - corner.x)
			var a1 := atan2(p_out.y - corner.y, p_out.x - corner.x)
			var da := wrapf(a1 - a0, -PI, PI)
			var steps := 8
			for s in range(0 if pts.is_empty() else 1, steps + 1):
				var ang := a0 + da * (float(s) / float(steps))
				pts.append(corner + Vector2(cos(ang), sin(ang)) * 0.5)
	return pts


## Collapses redundant diagonal stair-step zig-zags (E->S->E->S) and open-room wiggles into clean straight runs + purposeful 90-deg turns!
## Uses full level floor_cells `fc` in snapshot_chunk so every chunk gets bit-for-bit identical track geometry!
static func _straighten_track_cells(raw_cells: Array, fc: Dictionary) -> Array[Vector2i]:
	var pts: Array[Vector2i] = []
	for tc: Vector2i in raw_cells:
		pts.append(tc)
	if pts.size() < 4:
		return pts
	# Pass 1: iterative L-shortcut replacement across any window [i..j] (up to 10 cells) that has >= 2 bends!
	for _outer in 6:
		var any_imp := false
		var i := 0
		while i + 3 < pts.size():
			var best_j := -1
			var best_path: Array[Vector2i] = []
			var max_j := mini(pts.size() - 1, i + 10)
			for j in range(max_j, i + 2, -1):
				var a := pts[i]
				var b := pts[j]
				var dx := b.x - a.x
				var dy := b.y - a.y
				if absi(dx) + absi(dy) > j - i:
					continue
				# Try both clean single-bend L-paths (horizontal-first and vertical-first)
				var sx := signi(dx)
				var sy := signi(dy)
				for horiz_first: bool in [true, false]:
					var cand: Array[Vector2i] = []
					var cur := a
					var ok := true
					if horiz_first:
						for _k in absi(dx):
							cur.x += sx
							if not fc.has(cur):
								ok = false; break
							cand.append(cur)
						if ok:
							for _k in absi(dy):
								cur.y += sy
								if not fc.has(cur):
									ok = false; break
								cand.append(cur)
					else:
						for _k in absi(dy):
							cur.y += sy
							if not fc.has(cur):
								ok = false; break
							cand.append(cur)
						if ok:
							for _k in absi(dx):
								cur.x += sx
								if not fc.has(cur):
									ok = false; break
								cand.append(cur)
					if not ok or cand.is_empty():
						continue
					# Ensure no self-intersection with remaining track outside (i..j]
					var hit_other := false
					for idx_k in pts.size():
						if idx_k > i and idx_k <= j:
							continue
						if cand.has(pts[idx_k]):
							hit_other = true; break
					if hit_other:
						continue
					# Count bends in original slice vs candidate slice (only accept if strictly fewer bends or shorter!)
					var old_bends := 0
					for k in range(i + 1, j):
						if (pts[k] - pts[k - 1]) != (pts[k + 1] - pts[k]):
							old_bends += 1
					var new_bends := 1 if (dx != 0 and dy != 0) else 0
					if cand.size() < (j - i) or new_bends < old_bends:
						best_j = j
						best_path = cand
						break
				if best_j >= 0:
					break
			if best_j >= 0:
				var rebuilt: Array[Vector2i] = []
				for k in range(0, i + 1):
					rebuilt.append(pts[k])
				rebuilt.append_array(best_path)
				for k in range(best_j + 1, pts.size()):
					rebuilt.append(pts[k])
				pts = rebuilt
				any_imp = true
			i += 1
		if not any_imp:
			break
	return pts


static func _plan_mine_props(
	snap: Dictionary, instances: Dictionary, fx_flames: Array[Dictionary], mover_specs: Array[Dictionary],
	states: PackedByteArray, blocked: PackedByteArray, gw: int, base: Vector2i, chunk_size: int, pad: int,
	chunk_origin_w: Vector2, floor_lift: float, floor_relief: float,
	decline_slopes: Dictionary, flat_cells: Dictionary, seed_val: int,
	portal_clear: Dictionary = {}
) -> void:
	var chunk: Vector2i = snap.chunk
	var rect := Rect2i((snap.chunk as Vector2i) * chunk_size, Vector2i(chunk_size, chunk_size))
	var track_cells: Array = snap.get("track_cells", [])
	var track_set := {}
	var track_straight_dir := {} # Vector2i cell -> Vector2i along direction (ONLY for straight cells!)
	var n_tr := track_cells.size()

	# 1. Reworked 1024px PBR Google Colab Cart Rails (mi_rail_straight + seamless 90-deg mi_rail_turn!)
	for i in n_tr:
		var tc: Vector2i = track_cells[i]
		track_set[tc] = true
		var prev_d: Vector2i = track_cells[i - 1] - tc if i > 0 else (tc - track_cells[i + 1] if n_tr > 1 else Vector2i(1, 0))
		var next_d: Vector2i = track_cells[i + 1] - tc if i + 1 < n_tr else (tc - track_cells[i - 1] if n_tr > 1 else Vector2i(-1, 0))
		var is_straight := (prev_d == -next_d or prev_d == next_d)
		if is_straight:
			track_straight_dir[tc] = next_d if next_d != Vector2i.ZERO else Vector2i(1, 0)
		if not rect.has_point(tc):
			continue
		var lp := Vector2(tc - rect.position) + Vector2(0.5, 0.5)
		var fy := _eval_floor_y(chunk_origin_w.x + lp.x, chunk_origin_w.y + lp.y, -1.5, floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
		if is_straight:
			var yaw := 0.0 if prev_d.y != 0 else PI * 0.5
			_add_inst(instances, "mi_rail_straight", Vector3(lp.x, fy + 0.002, lp.y), yaw, Vector3.ONE)
		else:
			var yaw := _rail_turn_yaw(prev_d, next_d)
			_add_inst(instances, "mi_rail_turn", Vector3(lp.x, fy + 0.002, lp.y), yaw, Vector3.ONE)

	# 2. Reworked 1024px PBR Google Colab Wall Torches (mi_torch_wall) bolted cleanly onto recessed tall back walls!
	#    Because _plan_modular_rocks recesses every torch wall cell back by -0.14u, offset 0.54 guarantees ZERO buried torches!
	var torch_placed := {}
	var mount_torch := func(wc: Vector2i, face: Vector2i, pwr: float) -> void:
		if not (face == Vector2i(0, 1) or face == Vector2i(1, 0)):
			return
		var wgx := wc.x - base.x
		var wgz := wc.y - base.y
		if wgx < 0 or wgz < 0 or wgx >= gw or wgz >= gw or states[wgz * gw + wgx] != T:
			return
		var fc_adj := wc + face
		if not rect.has_point(fc_adj) or torch_placed.has(wc):
			return
		torch_placed[wc] = true
		var tp := Vector2(wc - rect.position) + Vector2(0.5, 0.5) + Vector2(face) * 0.54
		var yaw := PI * 0.5 if face == Vector2i(1, 0) else 0.0
		var tsc := 0.78
		var tpos := Vector3(tp.x, 1.02, tp.y)
		_add_inst(instances, "mi_torch_wall", tpos, yaw, Vector3(tsc, tsc, tsc))
		# Exact flame cup anchor for +20-deg outward tilted sconce (from mine_colab.py)
		var cup_world := tpos + Basis(Vector3.UP, yaw) * (Vector3(0.0, 0.3082, 0.2419) * tsc)
		fx_flames.append({"pos": cup_world, "power": pwr, "coal": false})

	for tr: Dictionary in snap.get("torches", []):
		mount_torch.call(tr["cell"] as Vector2i, tr["face"] as Vector2i, 1.18)

	# 3. Untouched latest origin/world3d Timber Support Beams (st_mine_beam) STRICTLY flush against solid rock walls!
	#    ZERO freestanding beams on open floor, ZERO air gap between vertical timber posts and rock walls!
	#    Case A: 1-cell rock-walled tunnel (rock on BOTH left & right -> posts embed directly into both rock walls).
	#    Case B: 2-cell rock-walled tunnel (rock on outer left & outer right -> wider arch embeds into both rock walls).
	#    Case C: Wall-hugging rock-face shoring frame bolted directly against a straight tall rock wall (zero gap behind posts!).
	var used_arch_cells := {}
	var _state_at := func(wc: Vector2i) -> int:
		var gx0 := wc.x - base.x
		var gz0 := wc.y - base.y
		if gx0 < 0 or gz0 < 0 or gx0 >= gw or gz0 >= gw:
			return F
		return int(states[gz0 * gw + gx0])

	var portals_list: Array = snap.get("portals", [])
	var _too_close_torch_or_beam := func(ac: Vector2i) -> bool:
		for pt: Vector2i in portals_list:
			if (pt - ac).length_squared() <= 5:
				return true
		for twc: Vector2i in torch_placed:
			if (twc - ac).length_squared() <= 3:
				return true
		for uc: Vector2i in used_arch_cells:
			if (uc - ac).length_squared() <= 9:
				return true
		return false

	# Pass 3A: Tunnel-spanning arches ONLY where BOTH posts embed flush into solid rock walls (1-cell or 2-cell throat!)
	for i in range(1, n_tr - 1):
		var ac: Vector2i = track_cells[i]
		if not rect.has_point(ac) or not track_straight_dir.has(ac) or _too_close_torch_or_beam.call(ac):
			continue
		var along: Vector2i = track_straight_dir[ac]
		var perp := Vector2i(-along.y, along.x)
		if not track_straight_dir.has(ac - along) or not track_straight_dir.has(ac + along):
			continue
		var yaw := 0.0 if along.y != 0 else PI * 0.5
		var lp := Vector2(ac - rect.position) + Vector2(0.5, 0.5)
		var fy := _eval_floor_y(chunk_origin_w.x + lp.x, chunk_origin_w.y + lp.y, -1.5, floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
		var st_neg: int = _state_at.call(ac - perp)
		var st_pos: int = _state_at.call(ac + perp)
		if st_neg != F and st_pos != F:
			# 1-cell rock throat: posts at +-0.74m embed cleanly into both opposing rock walls!
			used_arch_cells[ac] = true
			_add_inst(instances, "st_mine_beam", Vector3(lp.x, fy - 0.02, lp.y), yaw, Vector3(0.58, 0.68, 0.72))
		else:
			# 2-cell rock throat: check if flanking floor cell + outer rock wall encloses a 2-cell rock-to-rock passage
			for s_d: int in [-1, 1]:
				var wall_near := ac - perp * s_d
				var floor_side := ac + perp * s_d
				var wall_far := ac + perp * (2 * s_d)
				if _state_at.call(wall_near) != F and _state_at.call(floor_side) == F and _state_at.call(wall_far) != F and not track_set.has(floor_side):
					used_arch_cells[ac] = true
					var mid2 := lp + Vector2(perp * s_d) * 0.5
					_add_inst(instances, "st_mine_beam", Vector3(mid2.x, fy - 0.02, mid2.y), yaw, Vector3(0.96, 0.74, 0.74))
					break

	# Pass 3B: Wall-hugging timber shoring frames pressed FLUSH against tall back rock walls (3-cell straight rock face)
	for cy in chunk_size:
		for cx in chunk_size:
			var wc := rect.position + Vector2i(cx, cy)
			if _state_at.call(wc) != T or _too_close_torch_or_beam.call(wc) or portal_clear.has(wc):
				continue
			for face: Vector2i in [Vector2i(0, 1), Vector2i(1, 0)]:
				var along := Vector2i(-face.y, face.x)
				# Require at least 2 contiguous tall rock wall cells (with solid rock behind too) + open floor in front (zero air gap behind posts!)
				var has_prev: bool = (_state_at.call(wc - along) == T and _state_at.call(wc - along + face) == F)
				var has_next: bool = (_state_at.call(wc + along) == T and _state_at.call(wc + along + face) == F)
				if not (has_prev or has_next) or _state_at.call(wc - face) != T:
					continue
				if _state_at.call(wc + face) != F:
					continue
				if track_set.has(wc + face):
					continue
				# Keep clear of any wall torch on this cell or immediate neighbor
				if torch_placed.has(wc) or torch_placed.has(wc - along) or torch_placed.has(wc + along):
					continue
				# Require nearby torch light so wall shoring reads clearly in warm firelight
				var near_l := false
				for twc: Vector2i in torch_placed:
					if (twc - wc).length_squared() <= 30:
						near_l = true; break
				if not near_l:
					continue
				used_arch_cells[wc] = true
				var wp := Vector2(cx, cy) + Vector2(0.5, 0.5) + Vector2(face) * 0.34
				var fy := _eval_floor_y(chunk_origin_w.x + wp.x, chunk_origin_w.y + wp.y, -0.5, floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
				var wyaw := 0.0 if face.y != 0 else PI * 0.5
				_add_inst(instances, "st_mine_beam", Vector3(wp.x, fy - 0.06, wp.y), wyaw, Vector3(0.64, 0.52, 0.52))
				break

	# 4. Untouched latest origin/world3d Mine Carts (st_mine_cart, scale 0.78 -> exact +-0.198m rail wheel contact!)
	#    Strictly placed & rolled on straight runs (>= 3 consecutive straight cells) so all 4 iron wheels stay locked on rails!
	var cart_placed := 0
	var rolling_added := false
	var used_cart_cells := {}
	var run_start := 0
	while run_start < n_tr:
		var c0: Vector2i = track_cells[run_start]
		if not track_straight_dir.has(c0):
			run_start += 1
			continue
		var d0: Vector2i = track_straight_dir[c0]
		var run_end := run_start
		while run_end + 1 < n_tr:
			var cn: Vector2i = track_cells[run_end + 1]
			if track_straight_dir.has(cn) and (track_straight_dir[cn] as Vector2i) == d0:
				run_end += 1
			else:
				break
		var run_len := run_end - run_start + 1
		if run_len >= 3 and cart_placed < 3:
			# Pick the interior straight cell farthest from any torch glare hotspot (avoiding bleached highlights!)
			var mid_i := run_start + run_len / 2
			var best_d2 := -1
			for ki in range(run_start + 1, run_end):
				var ck: Vector2i = track_cells[ki]
				if not rect.has_point(ck):
					continue
				var min_td2 := 999
				for twc: Vector2i in torch_placed:
					min_td2 = mini(min_td2, (twc - ck).length_squared())
				if min_td2 > best_d2 and min_td2 <= 36:
					best_d2 = min_td2
					mid_i = ki
			var tc: Vector2i = track_cells[mid_i]
			if rect.has_point(tc) and not used_cart_cells.has(tc):
				used_cart_cells[tc] = true
				var yaw := PI * 0.5 if d0.y != 0 else 0.0
				if not rolling_added and run_len >= 4 and rect.has_point(track_cells[run_start + 1] as Vector2i) and rect.has_point(track_cells[run_end - 1] as Vector2i):
					var rpts := PackedVector3Array()
					for k in range(run_start + 1, run_end):
						var ck: Vector2i = track_cells[k]
						var pl := Vector2(ck - rect.position) + Vector2(0.5, 0.5)
						var py := _eval_floor_y(float(ck.x) + 0.5, float(ck.y) + 0.5, -1.5, floor_lift, floor_relief, decline_slopes, flat_cells, seed_val) + 0.086
						rpts.append(Vector3(pl.x, py, pl.y))
					var t0 := rpts[1] - rpts[0]
					var y0 := atan2(-t0.z, t0.x) if t0.length_squared() > 1e-6 else yaw
					mover_specs.append({
						"kind": "cart",
						"pid": "st_mine_cart",
						"base_pos": rpts[0],
						"yaw": y0,
						"scale": Vector3(0.78, 0.78, 0.78),
						"pts": rpts,
						"phase": float(posmod(hash([seed_val, tc]), 100)) * 0.06,
					})
					rolling_added = true
					cart_placed += 1
				else:
					var lp := Vector2(tc - rect.position) + Vector2(0.5, 0.5)
					var fy := _eval_floor_y(chunk_origin_w.x + lp.x, chunk_origin_w.y + lp.y, -1.5, floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
					_add_inst(instances, "st_mine_cart", Vector3(lp.x, fy + 0.086, lp.y), yaw, Vector3(0.78, 0.78, 0.78))
					cart_placed += 1
		run_start = run_end + 1

	# 5. Untouched latest origin/world3d Rock Piles & Dirt Piles (st_rock_pile_a, st_rock_pile_b, st_dirt_pile)
	#    Nestled cleanly into outer shadowed wall margins (clear of direct torch glare & rails — zero changes to source assets!)
	var pile_ids := ["st_rock_pile_a", "st_rock_pile_b", "st_dirt_pile"]
	for cy in chunk_size:
		for cx in chunk_size:
			var gx := cx + pad
			var gz := cy + pad
			if states[gz * gw + gx] != T:
				continue
			var world_c := base + Vector2i(gx, gz)
			var cell_mid := Vector2(float(cx) + 0.5, float(cy) + 0.5)
			for d: Vector2i in [Vector2i(0, 1), Vector2i(1, 0)]:
				var fx := gx + d.x
				var fz := gz + d.y
				if fx < 0 or fz < 0 or fx >= gw or fz >= gw or states[fz * gw + fx] != F:
					continue
				var adj_w := world_c + d
				if track_set.has(adj_w) or torch_placed.has(world_c):
					continue
				# Keep untouched rock/dirt piles naturally nestled along wall margins (clear of direct torch cell)
				var near_torch := false
				for twc: Vector2i in torch_placed:
					if (twc - world_c).length_squared() <= 4:
						near_torch = true
						break
				if near_torch:
					continue
				var dice := hash([seed_val, world_c, d, 505])
				var rng := RandomNumberGenerator.new()
				rng.seed = dice
				if rng.randf() < 0.34:
					var out_v := Vector2(d)
					var pp := cell_mid + out_v * 0.56
					var fy := _eval_floor_y(chunk_origin_w.x + pp.x, chunk_origin_w.y + pp.y, -0.5, floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
					var pid: String = pile_ids[posmod(dice / 7, 3)]
					var sc := rng.randf_range(0.58, 0.74) if pid == "st_dirt_pile" else rng.randf_range(0.50, 0.66)
					_add_inst(instances, pid, Vector3(pp.x, fy - 0.03, pp.y), rng.randf_range(0.0, TAU), Vector3(sc, sc, sc))


static func _plan_modular_rocks(
	instances: Dictionary,
	states: PackedByteArray, blocked: PackedByteArray, portals: Array,
	gw: int, base: Vector2i, chunk_size: int, pad: int,
	chunk_origin_w: Vector2, wall_h: float, rim_h: float, mouth_rise: float,
	seed_val: int, cfg: Dictionary, torch_walls: Dictionary = {},
	portal_clear: Dictionary = {}
) -> void:
	var cliffs := ["mi_rock_cliff_a", "mi_rock_cliff_b", "mi_rock_cliff_c"]
	var rims := ["mi_rock_rim_a", "mi_rock_rim_b", "mi_rock_rim_c"]
	var boulders := ["mi_rock_boulder_a", "mi_rock_boulder_b", "mi_rock_boulder_c"]
	var screes := ["mi_rock_scree_a", "mi_rock_scree_b"]
	var stalags := ["mi_rock_stalag_a", "mi_rock_stalag_b"]
	var owner_piles := ["st_rock_pile_a", "st_rock_pile_b"]

	var talus_chance := float(cfg.get("talus_chance", 0.90))
	var stal_chance := float(cfg.get("stalagmite_chance", 0.30))

	for cy in chunk_size:
		for cx in chunk_size:
			var gx := cx + pad
			var gz := cy + pad
			var st := states[gz * gw + gx]
			var world_c := base + Vector2i(gx, gz)
			var cell_mid := Vector2(float(cx) + 0.5, float(cy) + 0.5)

			if st == F:
				# 1. Inside 90-degree rock corners (rock on BOTH -X and -Z of floor cell):
				#    Tuck an angled cliff column behind the corner + optional stalagmite spire or owner rock pile!
				var rock_nx := gx > 0 and states[gz * gw + (gx - 1)] == T
				var rock_nz := gz > 0 and states[(gz - 1) * gw + gx] == T
				var is_blk := blocked[gz * gw + gx] != 0
				if rock_nx and rock_nz and not portal_clear.has(world_c + Vector2i(-1, 0)) and not portal_clear.has(world_c + Vector2i(0, -1)) and not portal_clear.has(world_c + Vector2i(-1, -1)):
					var cdice := hash([seed_val, world_c, 401])
					var crng := RandomNumberGenerator.new()
					crng.seed = cdice
					# Diagonal corner cliff column sits inside (-1,-1) rock cell, facing (+1,+1) to erase 90-deg crease
					var cpos := Vector2(float(cx) - 0.36, float(cy) - 0.36)
					var cyaw := atan2(1.0, 1.0) + crng.randf_range(-0.18, 0.18)
					var ch_scale := (wall_h / 1.62) * crng.randf_range(0.94, 1.12)
					_add_inst(
						instances, cliffs[posmod(cdice, 3)],
						Vector3(cpos.x, -0.04, cpos.y), cyaw,
						Vector3(crng.randf_range(0.92, 1.12), ch_scale, crng.randf_range(0.88, 1.04))
					)
					if not is_blk:
						if crng.randf() < 0.55:
							# Multi-tiered stalagmite spire nestled snugly in dark corner
							var sp := Vector2(float(cx) + 0.04, float(cy) + 0.04)
							var ss := crng.randf_range(0.68, 0.96)
							_add_inst(
								instances, stalags[posmod(cdice + 5, 2)],
								Vector3(sp.x, -0.02, sp.y), crng.randf_range(0.0, TAU),
								Vector3(ss, crng.randf_range(0.65, 1.05), ss)
							)
						elif crng.randf() < 0.70:
							# Owner's finished TRELLIS rock pile nestled in dark cave corner
							var rp := Vector2(float(cx) + 0.06, float(cy) + 0.06)
							var rs := crng.randf_range(0.42, 0.56)
							_add_inst(
								instances, owner_piles[posmod(cdice + 11, 2)],
								Vector3(rp.x, -0.03, rp.y), crng.randf_range(0.0, TAU),
								Vector3(rs, rs * crng.randf_range(0.85, 1.05), rs)
							)

				# 2. Natural rubble clustering: sparse angular scree ONLY in natural pockets near wall margins
				#    (ZERO flat cardboard cutout slabs, ZERO uniform pepper-flake floor scatter!)
				if not is_blk:
					var near_wall := false
					for d2: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, -1)]:
						var nx2 := gx + d2.x
						var nz2 := gz + d2.y
						if nx2 >= 0 and nz2 >= 0 and nx2 < gw and nz2 < gw and states[nz2 * gw + nx2] != F:
							near_wall = true
							break
					var sdice := hash([seed_val, world_c, 709])
					var srng := RandomNumberGenerator.new()
					srng.seed = sdice
					var cluster_n := _fbm2(float(world_c.x) * 0.42 + 9.1, float(world_c.y) * 0.42 - 6.3, seed_val + 173)
					var chance := 0.62 if near_wall else (0.36 if cluster_n > 0.60 else 0.08)
					if srng.randf() < chance:
						var sp := cell_mid + Vector2(srng.randf_range(-0.34, 0.34), srng.randf_range(-0.34, 0.34))
						var sw := srng.randf_range(0.70, 1.15) if near_wall else srng.randf_range(0.50, 0.85)
						var sh := srng.randf_range(0.45, 0.78) if near_wall else srng.randf_range(0.30, 0.52)
						_add_inst(
							instances, screes[posmod(sdice, 2)],
							Vector3(sp.x, -0.002, sp.y), srng.randf_range(0.0, TAU),
							Vector3(sw, sh, sw)
						)
				continue

			if st == T:
				if portal_clear.has(world_c):
					continue
				# Monumental fractured back-wall cliff columns facing adjacent floor cells!
				# Local GLB front is +Z (max front skirt at +0.46), back fade is -Z.
				# Placing center at cell_mid + out_v * 0.08 keeps front skirt strictly <= +0.08u into floor cell!
				var floor_dirs: Array[Vector2i] = []
				for d: Vector2i in [Vector2i(0, 1), Vector2i(1, 0), Vector2i(0, -1), Vector2i(-1, 0)]:
					var fx := gx + d.x
					var fz := gz + d.y
					if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
						floor_dirs.append(d)

				# Also catch outer diagonal rock corner touching floor diagonally (e.g., (+1, +1) is floor)
				if floor_dirs.is_empty():
					for diag: Vector2i in [Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
						var fx := gx + diag.x
						var fz := gz + diag.y
						if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
							var out_v := Vector2(diag).normalized()
							var ddice := hash([seed_val, world_c, diag, 29])
							var drng := RandomNumberGenerator.new()
							drng.seed = ddice
							var pos2 := cell_mid + out_v * 0.14
							var yaw := atan2(out_v.x, out_v.y) + drng.randf_range(-0.22, 0.22)
							var h_sc := (wall_h / 1.62) * drng.randf_range(0.88, 1.12)
							_add_inst(
								instances, cliffs[posmod(ddice, 3)],
								Vector3(pos2.x, -0.05, pos2.y), yaw,
								Vector3(drng.randf_range(0.84, 1.04), h_sc, drng.randf_range(0.82, 0.98))
							)
							break
					continue

				# Compute portal mouth rise near mine/cave entrance
				var extra_h := 0.0
				var wx_c := chunk_origin_w.x + cell_mid.x
				var wz_c := chunk_origin_w.y + cell_mid.y
				for pt: Vector2i in portals:
					var dp := Vector2(wx_c - (float(pt.x) + 0.5), wz_c - (float(pt.y) + 0.5)).length()
					if dp < 3.2:
						extra_h = maxf(extra_h, mouth_rise * smoothstep(3.2, 0.8, dp))

				for d: Vector2i in floor_dirs:
					var fx := gx + d.x
					var fz := gz + d.y
					var out_v := Vector2(d)
					var along := Vector2(-out_v.y, out_v.x)
					var dice := hash([seed_val, world_c, d, 11])
					var rng := RandomNumberGenerator.new()
					rng.seed = dice
					var is_blk := blocked[gz * gw + gx] != 0 or blocked[fz * gw + fx] != 0

					# Primary sculpted cliff column — slightly recessed on torch wall cells so iron backplate mounts flush & 0% buried!
					var has_torch := torch_walls.has(world_c)
					var push_amt := -0.05 if has_torch else rng.randf_range(0.04, 0.10)
					var pos2 := cell_mid + out_v * push_amt + along * (0.0 if has_torch else rng.randf_range(-0.08, 0.08))
					var yaw := atan2(out_v.x, out_v.y) + (0.0 if has_torch else rng.randf_range(-0.14, 0.14))
					var h_sc := ((wall_h + extra_h) / 1.65) * rng.randf_range(0.94, 1.12)
					var w_sc := rng.randf_range(0.92, 1.12)
					var d_sc := 0.78 if has_torch else rng.randf_range(0.86, 1.00)
					_add_inst(
						instances, cliffs[posmod(dice, 3)],
						Vector3(pos2.x, -0.06, pos2.y), yaw,
						Vector3(w_sc, h_sc, d_sc)
					)

					# Continuous banked 60/30/10 angular talus boulders sealing EVERY straight back-wall run (skip center boulder directly under wall torches!)
					for b_idx in 3:
						if has_torch and b_idx == 1:
							continue
						var side_off := (-0.34 + float(b_idx) * 0.34) + rng.randf_range(-0.10, 0.10)
						var bp := cell_mid + out_v * rng.randf_range(0.28, 0.44) + along * side_off
						var bs := rng.randf_range(0.76, 1.06) if b_idx != 1 else rng.randf_range(0.62, 0.90)
						_add_inst(
							instances, boulders[posmod(dice + 7 + b_idx * 5, 3)],
							Vector3(bp.x, -0.04, bp.y), yaw + rng.randf_range(-0.65, 0.65),
							Vector3(bs * rng.randf_range(0.92, 1.24), bs * rng.randf_range(0.76, 1.12), bs * rng.randf_range(0.78, 0.96))
						)

					# Dense mid-scale embedded cobble & scree fan spilling from EVERY wall foot onto outer margin of floor
					for s_idx in 2:
						var sp := cell_mid + out_v * rng.randf_range(0.50, 0.80) + along * ((-0.26 if s_idx == 0 else 0.26) + rng.randf_range(-0.16, 0.16))
						var sw := rng.randf_range(0.88, 1.28)
						_add_inst(
							instances, screes[posmod(dice + 13 + s_idx * 3, 2)],
							Vector3(sp.x, -0.002, sp.y), rng.randf_range(0.0, TAU),
							Vector3(sw, rng.randf_range(0.72, 1.08), sw)
						)

					# Occasional stalagmite spire or owner TRELLIS rock pile tucked against wall recess
					if not is_blk and d in [Vector2i(0, 1), Vector2i(1, 0)]:
						var r_extra := _cell_hash01(world_c, d + Vector2i(59, 43), seed_val)
						if r_extra < stal_chance * 0.55:
							var stp := cell_mid + out_v * rng.randf_range(0.34, 0.44) + along * rng.randf_range(-0.26, 0.26)
							var sts := rng.randf_range(0.60, 0.88)
							_add_inst(
								instances, stalags[posmod(dice + 19, 2)],
								Vector3(stp.x, -0.03, stp.y), rng.randf_range(0.0, TAU),
								Vector3(sts, rng.randf_range(0.55, 0.88), sts)
							)
						elif r_extra > 0.86:
							# Owner's finished TRELLIS rock pile tucked tightly along back wall foot!
							var op := cell_mid + out_v * 0.38 + along * rng.randf_range(-0.22, 0.22)
							var os := rng.randf_range(0.36, 0.48)
							_add_inst(
								instances, owner_piles[posmod(dice + 23, 2)],
								Vector3(op.x, -0.03, op.y), yaw + rng.randf_range(-0.4, 0.4),
								Vector3(os, os * rng.randf_range(0.85, 1.08), os * 0.82)
							)

			elif st == L:
				# Jagged broken low foreground rim (~0.35-0.60u tall, matching Image 2!)
				var floor_dirs: Array[Vector2i] = []
				for d: Vector2i in [Vector2i(0, -1), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(1, 0)]:
					var fx := gx + d.x
					var fz := gz + d.y
					if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
						floor_dirs.append(d)

				if floor_dirs.is_empty():
					# Outer diagonal rim corner touching floor diagonally (fills corner cleanly with jagged rock!)
					for diag: Vector2i in [Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(1, 1)]:
						var fx := gx + diag.x
						var fz := gz + diag.y
						if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
							var out_v := Vector2(diag).normalized()
							var ddice := hash([seed_val, world_c, diag, 61])
							var drng := RandomNumberGenerator.new()
							drng.seed = ddice
							var pos2 := cell_mid + out_v * 0.16
							var yaw := atan2(out_v.x, out_v.y) + drng.randf_range(-0.24, 0.24)
							var h_sc := (rim_h / 0.48) * drng.randf_range(0.78, 1.25)
							_add_inst(
								instances, rims[posmod(ddice, 3)],
								Vector3(pos2.x, -0.04, pos2.y), yaw,
								Vector3(drng.randf_range(0.82, 1.06), h_sc, drng.randf_range(0.82, 1.02))
							)
							break
					continue

				for d: Vector2i in floor_dirs:
					var out_v := Vector2(d)
					var along := Vector2(-out_v.y, out_v.x)
					var dice := hash([seed_val, world_c, d, 53])
					var rng := RandomNumberGenerator.new()
					rng.seed = dice
					var rpos := cell_mid + out_v * rng.randf_range(0.12, 0.22) + along * rng.randf_range(-0.12, 0.12)
					var yaw := atan2(out_v.x, out_v.y) + rng.randf_range(-0.22, 0.22)
					var h_sc := (rim_h / 0.48) * rng.randf_range(0.72, 1.30)
					_add_inst(
						instances, rims[posmod(dice, 3)],
						Vector3(rpos.x, -0.04, rpos.y), yaw,
						Vector3(rng.randf_range(0.86, 1.12), h_sc, rng.randf_range(0.80, 1.00))
					)
					# Ground rim inner edge with low angular boulders & scree pebbles
					if rng.randf() < 0.72:
						var bp := cell_mid + out_v * rng.randf_range(0.36, 0.46) + along * rng.randf_range(-0.30, 0.30)
						var bs := rng.randf_range(0.58, 0.84)
						_add_inst(
							instances, boulders[posmod(dice + 5, 3)],
							Vector3(bp.x, -0.02, bp.y), rng.randf_range(0.0, TAU),
							Vector3(bs, bs * rng.randf_range(0.65, 0.95), bs * 0.85)
						)


# --- Height, Topography & SDF Helpers ----------------------------------------------------------------------------------

static func _eval_floor_y(wx: float, wz: float, c_val: float, floor_lift: float, relief: float, decline_slopes: Dictionary, flat_cells: Dictionary, seed_val: int) -> float:
	var fy := floor_lift
	var cell_k := Vector2i(floori(wx), floori(wz))
	if decline_slopes.has(cell_k):
		return fy + float(decline_slopes[cell_k])
	if flat_cells.has(cell_k):
		return fy
	var rx := wx * 0.80 - wz * 0.60
	var rz := wx * 0.60 + wz * 0.80
	var rx2 := wx * 0.54 + wz * 0.84
	var rz2 := -wx * 0.84 + wz * 0.54
	var d := maxf(-c_val, 0.0)
	var roll := (_fbm2(rx * 0.42 + 7.1, rz * 0.42 - 13.4, seed_val + 29) - 0.5) * 0.72 * relief
	var micro := (_fbm2(rx2 * 0.95 - 3.2, rz2 * 0.95 + 11.7, seed_val + 83) - 0.5) * 0.28 * relief
	var wall_skirt := (1.0 - smoothstep(0.0, 0.95, d)) * 0.022
	return fy + roll + micro + wall_skirt


static func _eval_top_height(states: PackedByteArray, gw: int, base: Vector2i, portals: Array, wx: float, wz: float, wall_h: float, wall_h_var: float, rim_h: float, rim_h_var: float, mouth_rise: float, seed_val: int) -> float:
	var tall_w := _tall_weight(states, gw, base, wx, wz)
	var rx := wx * 0.80 - wz * 0.60
	var rz := wx * 0.60 + wz * 0.80
	var crest_n := _fbm2(rx * 0.65 + 31.2, rz * 0.65 + 17.8, seed_val + 19)
	var crag := _ridge2(rx * 1.55 - 4.0, rz * 1.55 + 8.0, seed_val + 53)
	var h_tall := wall_h - 0.06 + (crest_n - 0.45) * 1.6 * wall_h_var + (crag - 0.5) * 0.16
	var h_rim := rim_h * 0.65 + (crest_n - 0.45) * rim_h_var
	var h := lerpf(h_rim, h_tall, tall_w)

	for pt: Vector2i in portals:
		var dp := Vector2(wx - (float(pt.x) + 0.5), wz - (float(pt.y) + 0.5)).length()
		if dp < 3.2:
			h += mouth_rise * smoothstep(3.2, 0.8, dp) * tall_w

	var gx := clampi(floori(wx) - base.x, 0, gw - 1)
	var gz := clampi(floori(wz) - base.y, 0, gw - 1)
	if states[gz * gw + gx] == L:
		h = minf(h, rim_h + 0.06)
	return h


static func _cell_box_sdf(states: PackedByteArray, gw: int, base: Vector2i, wx: float, wz: float) -> float:
	var cx := floori(wx)
	var cz := floori(wz)
	var gx := clampi(cx - base.x, 0, gw - 1)
	var gz := clampi(cz - base.y, 0, gw - 1)
	var is_floor := states[gz * gw + gx] == F

	var best_sq := 4.0
	for dz in range(-2, 3):
		var ngz := gz + dz
		if ngz < 0 or ngz >= gw:
			continue
		var cell_z0 := float(base.y + ngz)
		var cell_z1 := cell_z0 + 1.0
		var qz := clampf(wz, cell_z0, cell_z1) - wz
		for dx in range(-2, 3):
			var ngx := gx + dx
			if ngx < 0 or ngx >= gw:
				continue
			var other_floor := states[ngz * gw + ngx] == F
			if other_floor == is_floor:
				continue
			var cell_x0 := float(base.x + ngx)
			var cell_x1 := cell_x0 + 1.0
			var qx := clampf(wx, cell_x0, cell_x1) - wx
			var d2 := qx * qx + qz * qz
			if d2 < best_sq:
				best_sq = d2
	var d := sqrt(best_sq)
	return -d if is_floor else d


static func _tall_weight(states: PackedByteArray, gw: int, base: Vector2i, wx: float, wz: float) -> float:
	var sum_w := 0.0
	var sum_t := 0.0
	var cx := floori(wx)
	var cz := floori(wz)
	for dz in range(-1, 2):
		var gz := cz + dz - base.y
		if gz < 0 or gz >= gw:
			continue
		var dy := (float(cz + dz) + 0.5) - wz
		for dx in range(-1, 2):
			var gx := cx + dx - base.x
			if gx < 0 or gx >= gw:
				continue
			var st := states[gz * gw + gx]
			if st == F:
				continue
			var dx_f := (float(cx + dx) + 0.5) - wx
			var w := exp(-(dx_f * dx_f + dy * dy) * 3.0)
			sum_w += w
			if st == T:
				sum_t += w
	return sum_t / sum_w if sum_w > 1e-5 else 0.0


static func _emit_black_quad_heights(verts: PackedVector3Array, norms: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array, x0: float, z0: float, x1: float, z1: float, h00: float, h10: float, h11: float, h01: float) -> void:
	var base_i := verts.size()
	verts.append(Vector3(x0, h00, z0))
	verts.append(Vector3(x1, h10, z0))
	verts.append(Vector3(x1, h11, z1))
	verts.append(Vector3(x0, h01, z1))
	var c := Color(0.0, 1.0, 0.0, 0.5)
	for _k in 4:
		norms.append(Vector3.UP)
		colors.append(c)
		uvs.append(Vector2(1.0, 0.0))
	indices.append_array([base_i, base_i + 1, base_i + 2, base_i, base_i + 2, base_i + 3])


static func _emit_floor_poly(verts: PackedVector3Array, norms: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array, pts: Array[Vector3], nrms: Array[Vector3], dists: Array[float]) -> void:
	var n := pts.size()
	if n < 3:
		return
	var base_i := verts.size()
	for i in n:
		var d := maxf(dists[i], 0.0)
		var open_v := clampf(0.06 + 0.94 * smoothstep(0.18, 1.28, d), 0.06, 1.0)
		var wall_u := clampf((d - 0.16) / 1.8, 0.0, 1.0)
		var apron := 1.0 - smoothstep(0.12, 1.22, d)
		verts.append(pts[i])
		norms.append(nrms[i])
		colors.append(Color(open_v, 0.0, 1.0, 0.5))
		uvs.append(Vector2(wall_u, apron))
	for i in range(1, n - 1):
		_append_tri_oriented(verts, indices, base_i, base_i + i, base_i + i + 1, Vector3.UP)


static func _emit_cap_poly(verts: PackedVector3Array, norms: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array, pts: Array[Vector3], sdfs: Array[float], fade_start: float, fade_width: float, chunk_origin_w: Vector2, seed_val: int, pure_black: bool = false) -> void:
	var n := pts.size()
	if n < 3:
		return
	var base_i := verts.size()
	for i in n:
		var d := maxf(sdfs[i], 0.0)
		var bf := 1.0 if pure_black else smoothstep(fade_start, fade_start + fade_width, d)
		var wx := chunk_origin_w.x + pts[i].x
		var wz := chunk_origin_w.y + pts[i].z
		var rv := _fbm2(wx * 0.65, wz * 0.65, seed_val + 101)
		verts.append(pts[i])
		norms.append(Vector3.UP)
		colors.append(Color(0.0, 1.0, 0.0, rv) if pure_black else Color(0.22 * (1.0 - bf), bf, 0.0, rv))
		uvs.append(Vector2(1.0, 0.0))
	for i in range(1, n - 1):
		_append_tri_oriented(verts, indices, base_i, base_i + i, base_i + i + 1, Vector3.UP)


static func _emit_mixed_subcell(
	verts: PackedVector3Array, norms: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array,
	corners: Array[Vector2], vals: Array[float], hs: Array[float], fys: Array[float], fns: Array[Vector3], mask: int,
	chunk_origin_w: Vector2, states: PackedByteArray, gw: int, base: Vector2i,
	foot_sink: float, fade_start: float, fade_width: float, max_encroach: float, seed_val: int, dark_void_back: bool = false
) -> int:
	var cross_xz: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]
	var cross_h: Array[float] = [0.0, 0.0, 0.0, 0.0]
	var cross_fy: Array[float] = [0.0, 0.0, 0.0, 0.0]
	var cross_fn: Array[Vector3] = [Vector3.UP, Vector3.UP, Vector3.UP, Vector3.UP]
	var has_cross: Array[bool] = [false, false, false, false]
	for e in 4:
		var e2 := (e + 1) & 3
		var r1 := vals[e] >= 0.0
		var r2 := vals[e2] >= 0.0
		if r1 != r2:
			var denom := vals[e2] - vals[e]
			var t := clampf(-vals[e] / denom, 0.02, 0.98) if absf(denom) > 1e-6 else 0.5
			cross_xz[e] = corners[e].lerp(corners[e2], t)
			cross_h[e] = lerpf(hs[e], hs[e2], t)
			cross_fy[e] = lerpf(fys[e], fys[e2], t)
			cross_fn[e] = fns[e].lerp(fns[e2], t).normalized()
			has_cross[e] = true

	var wall_added := 0

	if mask == 5 or mask == 10:
		var vc := 0.25 * (vals[0] + vals[1] + vals[2] + vals[3])
		var rock_joins := vc >= 0.0
		var rock_pair := [0, 2] if mask == 5 else [1, 3]
		var floor_pair := [1, 3] if mask == 5 else [0, 2]
		if rock_joins:
			for fi: int in floor_pair:
				var prev_e := (fi + 3) & 3
				var next_e := fi
				var fp: Array[Vector3] = [
					Vector3(corners[fi].x, fys[fi], corners[fi].y),
					Vector3(cross_xz[next_e].x, cross_fy[next_e], cross_xz[next_e].y),
					Vector3(cross_xz[prev_e].x, cross_fy[prev_e], cross_xz[prev_e].y),
				]
				_emit_floor_poly(verts, norms, colors, uvs, indices, fp, [fns[fi], cross_fn[next_e], cross_fn[prev_e]], [-vals[fi], 0.0, 0.0])
				wall_added += _emit_backing_wall(
					verts, norms, colors, uvs, indices,
					cross_xz[next_e], cross_h[next_e], cross_fy[next_e],
					cross_xz[prev_e], cross_h[prev_e], cross_fy[prev_e],
					chunk_origin_w, states, gw, base, foot_sink, seed_val, dark_void_back
				)
			var rp: Array[Vector3] = []
			var rs: Array[float] = []
			for i in 4:
				if vals[i] >= 0.0:
					rp.append(Vector3(corners[i].x, hs[i], corners[i].y))
					rs.append(vals[i])
				if has_cross[i]:
					rp.append(Vector3(cross_xz[i].x, cross_h[i], cross_xz[i].y))
					rs.append(0.0)
			_emit_cap_poly(verts, norms, colors, uvs, indices, rp, rs, fade_start, fade_width, chunk_origin_w, seed_val, dark_void_back)
		else:
			for ri: int in rock_pair:
				var prev_e := (ri + 3) & 3
				var next_e := ri
				var rp: Array[Vector3] = [
					Vector3(corners[ri].x, hs[ri], corners[ri].y),
					Vector3(cross_xz[next_e].x, cross_h[next_e], cross_xz[next_e].y),
					Vector3(cross_xz[prev_e].x, cross_h[prev_e], cross_xz[prev_e].y),
				]
				_emit_cap_poly(verts, norms, colors, uvs, indices, rp, [vals[ri], 0.0, 0.0], fade_start, fade_width, chunk_origin_w, seed_val, dark_void_back)
				wall_added += _emit_backing_wall(
					verts, norms, colors, uvs, indices,
					cross_xz[prev_e], cross_h[prev_e], cross_fy[prev_e],
					cross_xz[next_e], cross_h[next_e], cross_fy[next_e],
					chunk_origin_w, states, gw, base, foot_sink, seed_val, dark_void_back
				)
			var fp: Array[Vector3] = []
			var fn_arr: Array[Vector3] = []
			var fd: Array[float] = []
			for i in 4:
				if vals[i] < 0.0:
					fp.append(Vector3(corners[i].x, fys[i], corners[i].y))
					fn_arr.append(fns[i])
					fd.append(-vals[i])
				if has_cross[i]:
					fp.append(Vector3(cross_xz[i].x, cross_fy[i], cross_xz[i].y))
					fn_arr.append(cross_fn[i])
					fd.append(0.0)
			_emit_floor_poly(verts, norms, colors, uvs, indices, fp, fn_arr, fd)
		return wall_added

	var rock_pts: Array[Vector3] = []
	var rock_sdfs: Array[float] = []
	var floor_pts: Array[Vector3] = []
	var floor_nrms: Array[Vector3] = []
	var floor_ds: Array[float] = []
	var e_f2r := -1
	var e_r2f := -1

	for i in 4:
		var is_r := vals[i] >= 0.0
		if is_r:
			rock_pts.append(Vector3(corners[i].x, hs[i], corners[i].y))
			rock_sdfs.append(vals[i])
		else:
			floor_pts.append(Vector3(corners[i].x, fys[i], corners[i].y))
			floor_nrms.append(fns[i])
			floor_ds.append(-vals[i])
		if has_cross[i]:
			rock_pts.append(Vector3(cross_xz[i].x, cross_h[i], cross_xz[i].y))
			rock_sdfs.append(0.0)
			floor_pts.append(Vector3(cross_xz[i].x, cross_fy[i], cross_xz[i].y))
			floor_nrms.append(cross_fn[i])
			floor_ds.append(0.0)
			if is_r:
				e_r2f = i
			else:
				e_f2r = i

	_emit_floor_poly(verts, norms, colors, uvs, indices, floor_pts, floor_nrms, floor_ds)
	_emit_cap_poly(verts, norms, colors, uvs, indices, rock_pts, rock_sdfs, fade_start, fade_width, chunk_origin_w, seed_val, dark_void_back)

	if e_f2r >= 0 and e_r2f >= 0:
		wall_added += _emit_backing_wall(
			verts, norms, colors, uvs, indices,
			cross_xz[e_f2r], cross_h[e_f2r], cross_fy[e_f2r],
			cross_xz[e_r2f], cross_h[e_r2f], cross_fy[e_r2f],
			chunk_origin_w, states, gw, base, foot_sink, seed_val, dark_void_back
		)
	return wall_added


## Watertight deep-recessed dark backing wall sealing the floor to the black void cap behind the Blender rock cliffs.
static func _emit_backing_wall(
	verts: PackedVector3Array, norms: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array,
	a_xz: Vector2, a_h: float, a_fy: float,
	b_xz: Vector2, b_h: float, b_fy: float,
	chunk_origin_w: Vector2, states: PackedByteArray, gw: int, base: Vector2i,
	foot_sink: float, seed_val: int, dark_void_back: bool = false
) -> int:
	var seg := b_xz - a_xz
	if seg.length_squared() < 1e-8:
		return 0
	var out_seg := Vector2(-seg.y, seg.x).normalized()
	var wa := chunk_origin_w + a_xz
	var wb := chunk_origin_w + b_xz
	var na := _sdf_outward_normal(states, gw, base, wa.x, wa.y, out_seg)
	var nb := _sdf_outward_normal(states, gw, base, wb.x, wb.y, out_seg)
	var out_3d := Vector3(out_seg.x, 0.0, out_seg.y)
	var mid_w := (wa + wb) * 0.5
	var rv := _fbm2(mid_w.x * 0.65, mid_w.y * 0.65, seed_val + 101)

	var v0 := Vector3(a_xz.x, a_fy + foot_sink, a_xz.y)
	var v1 := Vector3(b_xz.x, b_fy + foot_sink, b_xz.y)
	var v2 := Vector3(b_xz.x, b_h, b_xz.y)
	var v3 := Vector3(a_xz.x, a_h, a_xz.y)
	var n_a := Vector3(na.x, 0.08, na.y).normalized()
	var n_b := Vector3(nb.x, 0.08, nb.y).normalized()

	var bi := verts.size()
	verts.append_array([v0, v1, v2, v3])
	norms.append_array([n_a, n_b, n_b, n_a])
	if dark_void_back:
		# Pure pitch-black subterranean void seal behind Mountains v6 (mk_*) rock walls -> ZERO flat muddy curtain!
		var blk := Color(0.0, 1.0, 0.0, rv)
		colors.append_array([blk, blk, blk, blk])
	else:
		# Deeply occluded recessed crevice backing (openness 0.14..0.28) so cracks between cave cliff modules stay dark & solid!
		colors.append_array([
			Color(0.14, 0.0, 0.0, rv), Color(0.14, 0.0, 0.0, rv),
			Color(0.24, 0.16, 0.0, rv), Color(0.24, 0.16, 0.0, rv),
		])
	uvs.append_array([Vector2(0.0, 0.0), Vector2(0.0, 0.0), Vector2(1.0, 1.0), Vector2(1.0, 1.0)])
	_append_tri_oriented(verts, indices, bi, bi + 2, bi + 1, out_3d)
	_append_tri_oriented(verts, indices, bi, bi + 3, bi + 2, out_3d)
	return 4


static func _sdf_outward_normal(states: PackedByteArray, gw: int, base: Vector2i, wx: float, wz: float, fallback: Vector2) -> Vector2:
	const E := 0.18
	var gx := _cell_box_sdf(states, gw, base, wx + E, wz) - _cell_box_sdf(states, gw, base, wx - E, wz)
	var gz := _cell_box_sdf(states, gw, base, wx, wz + E) - _cell_box_sdf(states, gw, base, wx, wz - E)
	var g := Vector2(-gx, -gz)
	return g.normalized() if g.length_squared() > 1e-6 else fallback


static func _append_tri_oriented(verts: PackedVector3Array, indices: PackedInt32Array, a: int, b: int, c: int, desired: Vector3) -> void:
	var n := (verts[c] - verts[a]).cross(verts[b] - verts[a])
	if n.dot(desired) >= 0.0:
		indices.append_array([a, b, c])
	else:
		indices.append_array([a, c, b])


# --- Deterministic pure-math noise -------------------------------------------------------------------------------------

static func _hash2(ix: float, iz: float, seed_val: int) -> float:
	var n := sin(ix * 127.1 + iz * 311.7 + float(seed_val & 0xFFFF) * 0.137) * 43758.5453123
	return n - floorf(n)


static func _vnoise2(x: float, z: float, seed_val: int) -> float:
	var ix := floorf(x)
	var iz := floorf(z)
	var fx := x - ix
	var fz := z - iz
	var ux := fx * fx * (3.0 - 2.0 * fx)
	var uz := fz * fz * (3.0 - 2.0 * fz)
	var a := _hash2(ix, iz, seed_val)
	var b := _hash2(ix + 1.0, iz, seed_val)
	var c := _hash2(ix, iz + 1.0, seed_val)
	var d := _hash2(ix + 1.0, iz + 1.0, seed_val)
	return lerpf(lerpf(a, b, ux), lerpf(c, d, ux), uz)


static func _fbm2(x: float, z: float, seed_val: int) -> float:
	var v := 0.55 * _vnoise2(x, z, seed_val)
	v += 0.30 * _vnoise2(x * 2.07 + 19.3, z * 2.07 - 11.7, seed_val + 17)
	v += 0.15 * _vnoise2(x * 4.19 - 7.1, z * 4.19 + 29.5, seed_val + 37)
	return v


static func _ridge2(x: float, z: float, seed_val: int) -> float:
	return 1.0 - absf(_vnoise2(x, z, seed_val) * 2.0 - 1.0)


static func _cell_hash01(c: Vector2i, d: Vector2i, seed_val: int) -> float:
	return float(posmod(hash([seed_val, c.x, c.y, d.x, d.y]), 10000)) / 10000.0
