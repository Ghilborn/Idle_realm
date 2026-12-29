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
##   * 3D dry cemetery grass tufts (`SwampKit.growth("reeds")`), pathway-lining pole lanterns (`st_street_light`),
##     stone rubble (`cr_rubble`, `st_rock_pile_a/b`), live perched crows, real GPU directional sun shadows,
##     existing Ground3D ground tiles, drifting low ground mist, and full `--voxel=0.0625` parity!

const PIECE_DIR := "res://assets/world3d/pieces/"
const KIT_DIR := "res://assets/world3d/kit/"
const GY_PBR_SHADER := preload("res://shaders/world3d/graveyard_pbr.gdshader")
const ROCK_KIT_SHADER := preload("res://shaders/world3d/rock_kit.gdshader")

const CR_FURNISH_PIECES := [
	"cr_sarcophagus", "cr_candle_cluster",
]
const CR_STUB_PIECES := [
	"cr_rubble", "cr_bones",
]
const GY_CRYPT_PIECES := [
	"gy_crypt_entrance", "gy_cathedral_terrace",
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

## Reuses Idle Realm's EXACT existing `Ground3D` `lawn` grass tiles (`tiles_shape.png` + `tiles_albedo.png` layer 1,
## span 4.8m, exact GRASS tint `[0.315, 0.345, 0.74]`) atop the raised stone-retained burial terraces, with subtle
## coping-curb contact AO baked in vertex color, directional GPU shadows, `LightGrid` & `--voxel=0.0625` parity!
const TERRACE_LAWN_SHADER := """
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

varying vec3 wp;
varying float rim_ao;
varying float pale;

const vec3 NIGHT = vec3(0.92, 1.0, 1.16);

float night_of(vec3 sun) {
	return 1.0 - smoothstep(0.15, 0.7, dot(sun, vec3(0.333)));
}

vec3 night_grey(vec3 light, float dim) {
	return mix(light, NIGHT * dot(light, vec3(0.30, 0.45, 0.25)), 0.85 * dim);
}

vec3 moon_grey(vec3 alb, vec3 lit, vec3 lamp, float dim) {
	const vec3 GREY = vec3(0.30, 0.55, 0.15);
	float grey = 0.55 * dim * dot(lit, GREY) / (dot(lit, GREY) + 2.0 * dot(lamp, GREY) + 0.02);
	return mix(alb, dot(alb, GREY) * vec3(0.86, 1.06, 1.0), grey);
}

vec3 lamp_on_grass(vec3 lamp) {
	float all = dot(lamp, vec3(0.3, 0.6, 0.1));
	return mix(lamp, vec3(all), 0.34) * vec3(0.93, 1.0, 0.95) * (1.55 / (1.0 + 0.30 * all));
}

float h21(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1130));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x),
	           mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	rim_ao = COLOR.r;
}

void fragment() {
	bool blocky = w3_voxel > 0.0;
	vec2 c = blocky ? (floor(wp.xz / w3_voxel) + 0.5) * w3_voxel : wp.xz;
	float scale = 1.0 / 4.8;
	vec2 dx = blocky ? vec2(0.004, 0.0) : dFdx(wp.xz) * scale * 0.75;
	vec2 dy = blocky ? vec2(0.0, 0.004) : dFdy(wp.xz) * scale * 0.75;

	vec3 uv = vec3(c * scale, 1.0);
	vec3 uv2 = uv + vec3(0.37, 0.53, 0.0);
	vec4 sh = textureGrad(tiles, uv, dx, dy);
	vec4 sh2 = textureGrad(tiles, uv2, dx, dy);
	float slow = (vnoise(c * 0.14) - 0.5) * 1.1;
	float t = smoothstep(-0.12, 0.12, slow * 14.0 + (sh2.b - sh.b) * 1.5);
	vec3 alb = mix(textureGrad(tiles_albedo, uv, dx, dy).rgb, textureGrad(tiles_albedo, uv2, dx, dy).rgb, t) * vec3(0.315, 0.345, 0.74);
	sh = mix(sh, sh2, t);

	// Subtle damp shade right beside the stone retaining-wall coping edge
	alb *= mix(0.80, 1.0, clamp(rim_ao, 0.0, 1.0));

	vec2 way = sh.rg * 2.0 - 1.0;
	vec2 lean = way / max(sqrt(max(1.0 - dot(way, way), 0.0)), 0.3);
	vec3 wn = normalize(vec3(-lean.x * 0.55, 1.0, -lean.y * 0.55));
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);

	// Exact Ground3D day/night & moonlight formula (`ground.gdshader` + `ground_lies.gdshaderinc`)!
	float dim = night_of(w3_sun);
	vec3 sky = night_grey(w3_sky, dim) * (1.0 + 0.6 * dim);
	vec3 lit = (sky * (0.62 + 0.38 * wn.y) + w3_sun * (0.16 + (1.0 - w3_live_sun) * max(dot(wn, -w3_sun_dir), 0.0))) * sh.a;

	vec2 g = (wp.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
	vec3 lamp = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * ge.x * ge.y * mix(1.0, sh.a, 0.7);
	lamp = lamp_on_grass(lamp);
	alb = moon_grey(alb, lit, lamp, dim);
	pale = dim;

	ALBEDO = alb;
	ROUGHNESS = 0.80;
	SPECULAR = 0.14;
	EMISSION = alb * (lit + lamp);
}

void light() {
	vec3 colour = night_grey(LIGHT_COLOR, pale);
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * colour / PI;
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
static var _mouth_mats: Dictionary = {}
static var _mk_mouth_mats: Dictionary = {}
static var _black_void_mat: StandardMaterial3D
static var _kit_stone_mat: ShaderMaterial
static var _yard_mat: ShaderMaterial
static var _terrace_lawn_mat: ShaderMaterial
static var _portal_door_mat: ShaderMaterial
static var _portal_mist_mat: ShaderMaterial
static var _mist_mat: ShaderMaterial
static var _shaft_mat: ShaderMaterial
static var _grass_mat: ShaderMaterial
static var _piece_meshes: Dictionary = {}
static var _piece_tris: Dictionary = {}

var _entries: Dictionary = {}
const BLOCK := 16.0  # units
const BLOCK_FROM := 6000  # triangles

var _wide_in := 0.0  # seconds to the next look
var _fires := PlaceFires.new()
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
		var m: Mesh = Pieces3D.mesh_of(id, int(Pieces3D.lighter()))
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


static func terrace_lawn_material() -> ShaderMaterial:
	if _terrace_lawn_mat != null:
		return _terrace_lawn_mat
	var sh := Shader.new()
	sh.code = TERRACE_LAWN_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	var gm := Ground3D.make_material()
	for k: String in ["tiles", "tiles_albedo"]:
		m.set_shader_parameter(k, gm.get_shader_parameter(k))
	_terrace_lawn_mat = m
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


static var _mouth_shadow_mat: ShaderMaterial = null
static var _mouth_back_mat: ShaderMaterial = null

const MOUTH_BACK_VOID_SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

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
	// Natural angled geological rock-fault silhouette matching owner's sketch:
	// - Lower on the left, sloping steeply UPWARD from left to right (`/`) to a high pointed right apex
	//   hugging the near-vertical right cliff wall (`|`), with crisp jagged fracture micro-detail!
	float jag = (n2(vec2(uv0.x * 11.0, uv0.y * 8.0)) - 0.5) * 0.09
	          + (n2(vec2(uv0.x * 23.0 + 3.1, uv0.y * 17.0)) - 0.5) * 0.04;
	// Diagonal roof line rising smoothly from left (uv.x=0.22 -> y=0.44) up to high right peak (uv.x=0.72 -> y=0.92)!
	float roof_y = mix(0.36, 0.95, clamp((uv0.x - 0.16) / 0.58, 0.0, 1.0));
	// Steep drop on the far right past the peak so the top forms a crisp natural pointed rock-fault apex
	float right_taper = mix(1.0, 0.45, smoothstep(0.74, 0.96, uv0.x));
	float cap_y = roof_y * right_taper;
	float top_mask = 1.0 - smoothstep(cap_y - 0.05, cap_y + 0.06, uv0.y + jag);
	float side_fade = smoothstep(0.0, 0.12, uv0.x) * smoothstep(1.0, 0.88, uv0.x);
	float a = clamp(top_mask * side_fade, 0.0, 1.0);
	if (a < 0.01) {
		discard;
	}
	ALBEDO = vec3(0.0, 0.0, 0.0);
	ALPHA = a;
}
"""


static func mouth_back_void_material() -> ShaderMaterial:
	if _mouth_back_mat == null:
		var sh := Shader.new()
		sh.code = MOUTH_BACK_VOID_SHADER
		_mouth_back_mat = ShaderMaterial.new()
		_mouth_back_mat.shader = sh
	return _mouth_back_mat

const MOUTH_SHADOW_FLOOR_SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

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
	float jitter = (n2(uv0 * vec2(7.0, 5.0)) - 0.5) * 0.16;
	float depth_in = smoothstep(0.02, 0.44, uv0.y + jitter * (1.0 - uv0.y));
	float side_soft = smoothstep(0.0, 0.16, uv0.x) * smoothstep(1.0, 0.84, uv0.x);
	float alpha = clamp(depth_in * side_soft, 0.0, 1.0);
	if (alpha < 0.01) {
		discard;
	}
	ALBEDO = vec3(0.0, 0.0, 0.0);
	ALPHA = alpha;
}
"""


static func mouth_shadow_floor_material() -> ShaderMaterial:
	if _mouth_shadow_mat == null:
		var sh := Shader.new()
		sh.code = MOUTH_SHADOW_FLOOR_SHADER
		_mouth_shadow_mat = ShaderMaterial.new()
		_mouth_shadow_mat.shader = sh
	return _mouth_shadow_mat


static func mountain_rock_material(biome: int = WorldGenerator.Biome.MEADOW) -> ShaderMaterial:
	if _mk_mouth_mats.has(biome):
		return _mk_mouth_mats[biome] as ShaderMaterial
	var m := Ground3D.make_material().duplicate()
	m.shader = ROCK_KIT_SHADER
	m.set_shader_parameter("rock_n", load("res://assets/world3d/pieces/mk_rock_n.png"))
	m.set_shader_parameter("rock_c", load("res://assets/world3d/pieces/mk_rock_c.png"))
	m.set_shader_parameter("grain", load("res://assets/world3d/pieces/mk_grain.png"))
	m.set_shader_parameter("grey", 0.0)
	m.set_shader_parameter("inward", 0.0)
	m.set_shader_parameter("stone_hue", DesertCity.hue())
	_mk_mouth_mats[biome] = m
	return m


static func black_void_material() -> StandardMaterial3D:
	if _black_void_mat == null:
		_black_void_mat = StandardMaterial3D.new()
		_black_void_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_black_void_mat.albedo_color = Color(0.0, 0.0, 0.0, 1.0)
		_black_void_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return _black_void_mat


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
	if ptype != "cemetery" and ptype != "cave" and ptype != "cavern" and ptype != "mine" and ptype != "swamp_grotto" and ptype != "corrupted_oasis":
		return null
	var origin_cell: Vector2i = data.get("center", item.get("cell", Vector2i.ZERO))
	var elev_fn := func(c: Vector2) -> float:
		if view != null and view.ground != null:
			return view.ground.height_at(c)
		return 0.0
	var built: Dictionary = {}
	if ptype == "cemetery":
		var road_fn := func(c: Vector2i) -> bool:
			if world == null:
				return false
			var t := world.view_tile(c)
			return t == WorldGenerator.Tile.ROAD or t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.MARSH
		var path_fn := func(c: Vector2i) -> bool:
			if world == null:
				return false
			return world.view_tile(c) == WorldGenerator.Tile.ROAD
		built = build_cemetery_node(data, origin_cell, elev_fn, road_fn, path_fn)
	elif ptype == "corrupted_oasis":
		built = Maw3D.build(data, origin_cell, elev_fn)
	else:
		var biome := WorldGenerator.Biome.MEADOW
		if world != null and world.generator != null:
			biome = world.generator.biome_at(origin_cell)
		var facing := String(data.get("facing", "")).to_upper()
		if facing == "SE":
			facing = "E"
		if facing != "E" and facing != "S":
			facing = "S"
			if world != null:
				var rock_n := world.view_tile(origin_cell + Vector2i(0, -1)) == WorldGenerator.Tile.ROCK
				var rock_w := world.view_tile(origin_cell + Vector2i(-1, 0)) == WorldGenerator.Tile.ROCK
				if rock_w and not rock_n:
					facing = "E"
		if ptype != "mine":
			built = build_cave_mouth_node(data, origin_cell, elev_fn, biome, facing)
			if ptype == "swamp_grotto":
				Grotto3D.light(built, origin_cell, facing)
				Water3D.foul[origin_cell] = Grotto3D.BLACK
		else:
			built = build_mine_entrance_node(data, origin_cell, elev_fn, biome, facing)
	if built.is_empty() or built.node == null:
		return null
	var root: Node3D = built.node
	root.name = "%sPOI_%d_%d" % [ptype.capitalize(), origin_cell.x, origin_cell.y]
	root.position = Iso3D.at(origin_cell, 0.0)
	add_child(root)
	for l: Array in built.get("loose", []):
		view.front.add(l[0], l[1])

	var key := hash([origin_cell, ptype])
	var lamp_ids: Array[int] = []
	if view != null and view.grid != null:
		lamp_ids = _fires.add(key, view, root, built.lamps, built.get("instances", {}), origin_cell, func(id: String) -> Mesh: return ensure_piece_meshes().get(id) if ensure_piece_meshes().has(id) else Pieces3D.mesh_of(id, int(Pieces3D.lighter())))
	_entries[key] = {"node": root, "lamps": lamp_ids, "crows": built.get("crows", [])}
	if ptype == "corrupted_oasis" and view != null and view.ground != null:
		_entries[key].wide = {"item": item, "land": _land_there(origin_cell)}
	return key


func drop_item(_item: Dictionary, made: Variant) -> void:
	if made == null or not _entries.has(made):
		return
	var e: Dictionary = _entries[made]
	if is_instance_valid(e.node):
		(e.node as Node3D).queue_free()
	_fires.drop(made, view)
	_entries.erase(made)


## How much of the land round a wide place is there to be stood on: a bit for each of 24 spots.
func _land_there(middle: Vector2i) -> int:
	var out := 0
	for i in 24:
		if view.ground.kind_drawn(middle + Vector2i(Vector2.from_angle(TAU * (i % 12) / 12.0) * (13.0 if i < 12 else 25.0))) != Ground3D.NOTHING:
			out |= 1 << i
	return out


## The Maw is wider than what is loaded when it is first made: what stood where no land was yet is set again once the land is there.
func _settle_wide() -> void:
	for key: Variant in _entries.keys():
		if not _entries[key].has("wide"):
			continue
		var wide: Dictionary = _entries[key].wide
		var data: Dictionary = wide.item.get("data", {})
		if _land_there(data.center) & ~int(wide.land) != 0:
			drop_item(wide.item, key)
			add_item(wide.item)


func step(delta: float) -> void:
	if _entries.is_empty():
		return
	_wide_in -= delta
	if _wide_in <= 0.0:
		_wide_in = 0.5
		_settle_wide()
	_anim_t += delta
	if view != null and view.grid != null:
		_fires.step(view, hero)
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

static func build_cemetery_node(poi: Dictionary, origin_cell: Vector2i, elev_fn: Callable = Callable(), road_fn: Callable = Callable(), path_fn: Callable = Callable()) -> Dictionary:
	var kit: Dictionary = poi.get("cemetery_kit", {})
	if kit.is_empty():
		return {"node": null, "tris": 0, "draw_calls": 0, "lamps": [], "crows": [], "crypt_pit": Rect2()}

	var root := Node3D.new()
	var instances: Dictionary = {}
	var grass_xfs: Array[Array] = [[], [], []]          # 3 SwampKit.growth("reeds") variants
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

	# 2. Ground tiles & Fast Precomputed Pathway Lookups (evaluates road_fn/path_fn ONCE per cell -> ~35x faster!)
	#    Idle Realm's real Ground3D + Grass3D renders authentic lawn/soil/path/town tiles at y = 0.0 beneath the cemetery,
	#    while true elevated stone-retained burial terraces rise cleanly to +0.52m..+1.12m with real embedded stone stairs!
	var poi_cells: Dictionary = poi.get("cells", {})
	var road_cache := {}
	var path_cache := {}
	for k_v: Variant in poi_cells:
		var tv := int(poi_cells[k_v])
		if tv == WorldGenerator.Tile.ROAD:
			road_cache[k_v as Vector2i] = true
			path_cache[k_v as Vector2i] = true
		elif tv == WorldGenerator.Tile.WATER or tv == WorldGenerator.Tile.MARSH:
			road_cache[k_v as Vector2i] = true
	for pc_v: Variant in kit.get("paved_cells", []):
		road_cache[pc_v as Vector2i] = true
		path_cache[pc_v as Vector2i] = true
	if road_fn.is_valid() or path_fn.is_valid():
		for cz_c in range(origin_cell.y - 25, origin_cell.y + 26):
			for cx_c in range(origin_cell.x - 25, origin_cell.x + 26):
				var wc := Vector2i(cx_c, cz_c)
				if not road_cache.has(wc) and road_fn.is_valid() and bool(road_fn.call(wc)):
					road_cache[wc] = true
				if not path_cache.has(wc):
					if path_fn.is_valid():
						if bool(path_fn.call(wc)):
							path_cache[wc] = true
					elif road_cache.has(wc):
						path_cache[wc] = true

	var _cell_is_road := func(wc: Vector2i) -> bool:
		return road_cache.has(wc)

	var _cell_is_pathway := func(wc: Vector2i) -> bool:
		return path_cache.has(wc)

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
				if road_cache.has(Vector2i(cx, cz)):
					var dx := clampf(wx, float(cx), float(cx + 1)) - wx
					var dz := clampf(wz, float(cz), float(cz + 1)) - wz
					if dx * dx + dz * dz <= margin * margin:
						return true
		return false

	# 3. CONNECTED 3-TIER HILLSIDE PLATEAUS (Tier 0 = 0.00m, Tier 1 = +0.64m, Tier 2 = +1.28m) — ZERO FLAT-GROUND STAIRS!
	#    Models the reference art's continuous sweeping terraced hillside: one broad connected Middle Plateau (+0.64m)
	#    wrapping around the Cathedral & East/West flanks, and one broad connected Upper Ridge (+1.28m) spanning the
	#    entire rear hillside, with long continuous 3D fieldstone retaining walls & wide embedded staircases connecting tiers!
	const TIER_H := 0.64
	var stair_rects: Array[Rect2] = [
		Rect2(hero_mu - 3.1, hero_mv + 4.9, 6.2, 3.0),   # Grand South Cathedral staircase + landing apron
		Rect2(hero_mu + 4.4, hero_mv + 0.6, 2.8, 3.2),   # East Cathedral side staircase + landing
		Rect2(hero_mu - 7.2, hero_mv - 2.8, 2.8, 2.8),   # West Cathedral side staircase + landing
	]
	var crow_spots: Array[Dictionary] = []
	var wall_rects: Array[Rect2] = []

	var grid_r: int = outer_r
	var gw: int = grid_r * 2 + 1
	var tier_grid := PackedByteArray()
	tier_grid.resize(gw * gw)
	tier_grid.fill(0)

	var _tg_idx := func(ix: int, iz: int) -> int:
		return (iz + grid_r) * gw + (ix + grid_r)

	var _tg_get := func(ix: int, iz: int) -> int:
		if ix < -grid_r or ix > grid_r or iz < -grid_r or iz > grid_r:
			return 0
		return int(tier_grid[(iz + grid_r) * gw + (ix + grid_r)])

	# Reserved lower-level footprint around the Cathedral Terrace + its 3 stair landing aprons (`y = 0.00m` base)
	# Aligns East boundary cleanly at `hero_mu + 8.0` (`ix = 8`) for a generous 2.1m Cathedral East stair landing & zero corner notches!
	var cath_apron := Rect2(hero_mu - 6.8, hero_mv - 5.2, 14.8, 13.0)

	# 3a. Initial sweeping connected hillside contour rising from South-West (+Z, -X) toward North-East (-Z, +X)!
	for iz in range(-grid_r, grid_r + 1):
		for ix in range(-grid_r, grid_r + 1):
			var pt := Vector2(hero_mu + float(ix) + 0.5, hero_mv + float(iz) + 0.5)
			if bool(_near_road.call(pt, 1.35)):
				continue  # All dirt pathways & verges stay seamlessly at Tier 0 (0.00m)!
			if has_crypt_pit and cath_apron.has_point(pt):
				continue  # Keep Cathedral Terrace base + all 3 Cathedral stair landings cleanly at Tier 0!
			# Lower South-West entrance yard stays at Tier 0 so the player approaches the Cathedral & staircases naturally!
			if iz >= 6 and ix <= 7:
				continue
			# Connected Upper Ridge Plateau (Tier 2 = +1.28m) spanning the entire rear North & North-East hillside!
			var t_val := 1
			if iz <= -7 or (ix >= 8 and iz <= -3):
				t_val = 2
			tier_grid[int(_tg_idx.call(ix, iz))] = t_val

	# 3b. Morphological cleanup (2 passes): eliminate 1-cell spikes/notches so retaining walls form long architectural runs!
	for _pass in 2:
		var next_g := tier_grid.duplicate()
		for iz in range(-grid_r + 1, grid_r):
			for ix in range(-grid_r + 1, grid_r):
				var cur: int = int(_tg_get.call(ix, iz))
				var pt := Vector2(hero_mu + float(ix) + 0.5, hero_mv + float(iz) + 0.5)
				var locked_zero: bool = bool(_near_road.call(pt, 1.25)) or (has_crypt_pit and cath_apron.has_point(pt)) or (iz >= 6 and ix <= 7)
				var n_hi := 0
				var n_lo := 0
				for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					var nt: int = int(_tg_get.call(ix + d.x, iz + d.y))
					if nt > cur:
						n_hi += 1
					elif nt < cur:
						n_lo += 1
				if n_lo >= 3 and cur > 0:
					next_g[int(_tg_idx.call(ix, iz))] = cur - 1
				elif n_hi >= 3 and not locked_zero and cur < 2:
					next_g[int(_tg_idx.call(ix, iz))] = cur + 1
		tier_grid = next_g

	# 3c. Drop any tiny disconnected plateau islands (< 18 cells) so EVERY plateau is broad, sweeping & connected!
	for min_t in [2, 1]:
		var seen := PackedByteArray()
		seen.resize(gw * gw)
		seen.fill(0)
		for iz in range(-grid_r, grid_r + 1):
			for ix in range(-grid_r, grid_r + 1):
				var idx0: int = int(_tg_idx.call(ix, iz))
				if seen[idx0] != 0 or int(tier_grid[idx0]) < min_t:
					continue
				var comp: Array[Vector2i] = []
				var q: Array[Vector2i] = [Vector2i(ix, iz)]
				seen[idx0] = 1
				var qi := 0
				while qi < q.size():
					var c: Vector2i = q[qi]
					qi += 1
					comp.append(c)
					for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
						var nx := c.x + d.x
						var nz := c.y + d.y
						if nx < -grid_r or nx > grid_r or nz < -grid_r or nz > grid_r:
							continue
						var nidx: int = int(_tg_idx.call(nx, nz))
						if seen[nidx] == 0 and int(tier_grid[nidx]) >= min_t:
							seen[nidx] = 1
							q.append(Vector2i(nx, nz))
				if comp.size() < 18:
					for c: Vector2i in comp:
						var ci: int = int(_tg_idx.call(c.x, c.y))
						if int(tier_grid[ci]) >= min_t:
							tier_grid[ci] = min_t - 1

	# Unified surface elevation helper: returns natural terrain height + connected plateau height (`0.00 / +0.64 / +1.28m`)!
	var _terrace_offset := func(pt: Vector2) -> float:
		var ix := int(floorf(pt.x - hero_mu))
		var iz := int(floorf(pt.y - hero_mv))
		return float(int(_tg_get.call(ix, iz))) * TIER_H

	var _ground_y := func(pt: Vector2) -> float:
		return _elev(elev_fn, float(origin_cell.x) + pt.x, float(origin_cell.y) + pt.y) + float(_terrace_offset.call(pt))

	# Build pooled continuous 3D fieldstone retaining walls, wide embedded staircases & seamless Ground3D-lawn plateaus (2 draw calls!)
	var built_terr := _build_connected_plateaus(tier_grid, grid_r, hero_mu, hero_mv, TIER_H, origin_cell, elev_fn, seed_val, cath_apron, instances, crow_spots, wall_rects, stair_rects, grass_xfs)
	if built_terr.wall_mesh != null:
		var tw_mi := MeshInstance3D.new()
		tw_mi.name = "RaisedTerraceWalls"
		tw_mi.mesh = built_terr.wall_mesh
		tw_mi.material_override = crypt_cathedral_material()
		tw_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(tw_mi)
		total_tris += int(built_terr.wall_tris)
		draw_calls += 1
	if built_terr.lawn_mesh != null:
		var tl_mi := MeshInstance3D.new()
		tl_mi.name = "RaisedTerraceLawns"
		tl_mi.mesh = built_terr.lawn_mesh
		tl_mi.material_override = terrace_lawn_material()
		tl_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(tl_mi)
		total_tris += int(built_terr.lawn_tris)
		draw_calls += 1

	# 4. Distant Outer Necropolis Perimeter Wrought-Iron Fence (`±outer_r`, opening pier-flanked archways at roads!)
	var _lay_wall_run := func(a: Vector2, b: Vector2, with_iron: bool, open_gate_mid: bool = false) -> void:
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
			if bool(_near_road.call(wp, 0.45)):
				continue
			var wy: float = float(_ground_y.call(wp))
			if open_gate_mid and absf(t - 0.5) < (1.45 / maxf(dist, 3.0)):
				if s == steps / 2:
					_add_inst(instances, "st_fence_iron_open", Vector3(wp.x, wy, wp.y), yaw, Vector3(0.84, 0.88, 0.88))
				continue
			var prev_open: bool = s > 0 and bool(_near_road.call(a.lerp(b, float(s - 1) / float(steps)), 0.45))
			var next_open: bool = s < steps and bool(_near_road.call(a.lerp(b, float(s + 1) / float(steps)), 0.45))
			if s == 0 or s == steps or prev_open or next_open or (steps >= 8 and s % 6 == 0):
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
		if not bool(_can_place_maus.call(Vector2(fu, fv))):
			continue
		var fy: float = float(_ground_y.call(Vector2(fu, fv)))
		var fkind := String(fm.get("kind", "mausoleum_small_L"))
		var yaw := PI * 0.5 if fkind.ends_with("_R") else 0.0
		_add_inst(instances, "st_mausoleum", Vector3(fu, fy, fv), yaw, Vector3(0.58, 0.58, 0.58))
		family_maus_rects.append(Rect2(fu - 2.6, fv - 2.6, 5.2, 5.6))

	var outer_vaults := [
		[Vector2(12.2, -9.8), 0.0, 0.60],         # North-East Upper Ridge (+1.28m) hero family vault!
		[Vector2(12.2, 2.2), -PI * 0.5, 0.60],    # East Connected Mid Plateau (+0.64m) family vault!
		[Vector2(-0.6, -11.4), 0.0, 0.58],        # North Upper Ridge (+1.28m) family vault behind cathedral!
		[Vector2(12.2, 10.6), -PI * 0.5, 0.58],   # South-East Mid Plateau (+0.64m) vault!
		[Vector2(-12.2, -5.8), PI * 0.5, 0.60],   # Far-West mid tier
		[Vector2(-13.2, 4.6), 0.0, 0.62],         # South-West lower tier
		[Vector2(-9.6, -12.8), 0.0, 0.56],        # Far North-West hillside vault
	]
	for ov: Array in outer_vaults:
		var ooff: Vector2 = ov[0]
		var placed_ov := false
		for nudge_ov: Vector2 in [Vector2(0, 0), Vector2(0, -1.8), Vector2(0, 1.8), Vector2(1.8, 0), Vector2(-1.8, 0)]:
			var ou := hero_mu + ooff.x + nudge_ov.x
			var ov_z := hero_mv + ooff.y + nudge_ov.y
			if not bool(_can_place_maus.call(Vector2(ou, ov_z))):
				continue
			var oy: float = float(_ground_y.call(Vector2(ou, ov_z)))
			var osc := float(ov[2])
			_add_inst(instances, "st_mausoleum", Vector3(ou, oy, ov_z), float(ov[1]), Vector3(osc, osc, osc))
			family_maus_rects.append(Rect2(ou - 2.7, ov_z - 2.7, 5.4, 5.8))
			placed_ov = true
			break
		if not placed_ov:
			pass

	# 6. Pathway-Only Pole Lanterns (`st_street_light`, exact flame offset from things.json!)
	#    Placed STRICTLY on the clean grass verge hugging actual continuous dirt pathways (`Tile.ROAD`),
	#    with every lantern arm curving directly out over the pathway edge!
	const POLE_LAMP_OFFSET := Vector3(-0.01, 1.95, 0.36)
	var lantern_pts: Array[Vector2] = []

	var _pathway_verge_info := func(pt: Vector2) -> Dictionary:
		var wx := float(origin_cell.x) + pt.x
		var wz := float(origin_cell.y) + pt.y
		var wcx := int(floorf(wx))
		var wcz := int(floorf(wz))
		var best_d2 := 999.0
		var best_diff := Vector2.ZERO
		var best_cell := Vector2i.ZERO
		for dz in range(-2, 3):
			for dx in range(-2, 3):
				var cell := Vector2i(wcx + dx, wcz + dz)
				if bool(_cell_is_pathway.call(cell)):
					var cx0 := float(cell.x)
					var cz0 := float(cell.y)
					var near_x := clampf(wx, cx0, cx0 + 1.0)
					var near_z := clampf(wz, cz0, cz0 + 1.0)
					var diff := Vector2(near_x - wx, near_z - wz)
					var d2 := diff.length_squared()
					if d2 < best_d2:
						best_d2 = d2
						best_diff = diff
						best_cell = cell
		if best_d2 >= 900.0:
			return {"ok": false, "dist": 999.0, "dir": Vector2.ZERO}
		# Require a genuine continuous pathway (at least 2 adjacent road tiles around the nearest road cell!)
		var nb_road := 0
		for ndz in range(-1, 2):
			for ndx in range(-1, 2):
				if ndx == 0 and ndz == 0:
					continue
				if bool(_cell_is_pathway.call(best_cell + Vector2i(ndx, ndz))):
					nb_road += 1
		var dist := sqrt(best_d2)
		var rdir := best_diff.normalized() if best_d2 > 0.0001 else Vector2.ZERO
		return {"ok": nb_road >= 2 and dist >= 0.45 and dist <= 0.92, "dist": dist, "dir": rdir}

	var _try_place_lantern := func(pt: Vector2, yaw: float, reach: float, power: float, min_sep: float = 6.8) -> bool:
		if bool(_near_road.call(pt, 0.42)):
			return false
		if has_crypt_pit and terrace_clear.grow(0.45).has_point(pt):
			return false
		for sr: Rect2 in stair_rects:
			if sr.grow(1.10).has_point(pt):
				return false
		for mr: Rect2 in family_maus_rects:
			if mr.grow(0.35).has_point(pt):
				return false
		for wr: Rect2 in wall_rects:
			if wr.grow(0.35).has_point(pt):
				return false
		for lp_prev: Vector2 in lantern_pts:
			if lp_prev.distance_to(pt) < min_sep:
				return false
		var ly := _elev(elev_fn, float(origin_cell.x) + pt.x, float(origin_cell.y) + pt.y)
		_add_inst(instances, "st_street_light", Vector3(pt.x, ly, pt.y), yaw, Vector3.ONE)
		flames.append({"kind": "flame", "pos": Vector3(pt.x, ly, pt.y) + Basis(Vector3.UP, yaw) * POLE_LAMP_OFFSET, "power": power, "night": true, "glass": true})
		lamps.append({"at": Vector2(float(origin_cell.x) + pt.x, float(origin_cell.y) + pt.y), "color": Color(2.7, 1.30, 0.34), "reach": reach, "flame": 1.02, "night": true})
		lantern_pts.append(pt)
		return true

	# Collect all valid pathway-verge points across the cemetery, prioritized outward from the cathedral approach!
	# Uses precomputed `path_cache` on a clean 0.75m stride so build_cemetery_node runs in <0.4s!
	var verge_cands: Array[Dictionary] = []
	var anchor := Vector2(hero_mu, hero_mv + 6.8)
	for gy_i in range(-28, 29):
		for gx_i in range(-28, 29):
			var lp_cand := Vector2(hero_mu + float(gx_i) * 0.75, hero_mv + float(gy_i) * 0.75)
			var d_center := lp_cand.distance_to(Vector2(hero_mu, hero_mv))
			if d_center < 5.0 or d_center > 21.5:
				continue
			if float(_terrace_offset.call(lp_cand)) > 0.01:
				continue
			var vinfo: Dictionary = _pathway_verge_info.call(lp_cand)
			if not bool(vinfo["ok"]):
				continue
			verge_cands.append({
				"pt": lp_cand,
				"dir": vinfo["dir"] as Vector2,
				"score": lp_cand.distance_to(anchor) + absf(float(vinfo["dist"]) - 0.58) * 4.0,
			})
	verge_cands.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["score"]) < float(b["score"]))

	for vc: Dictionary in verge_cands:
		if lantern_pts.size() >= 7:
			break
		var vpt: Vector2 = vc["pt"]
		var vdir: Vector2 = vc["dir"]
		var lyaw := atan2(vdir.x, vdir.y)
		_try_place_lantern.call(vpt, lyaw, 4.3, 0.13, 6.8)

	# Master clearance check for ALL tombstones, statues, sarcophagi, braziers, rocks & clutter!
	# Guarantees ZERO assets on any dirt pathway (`Tile.ROAD`), ZERO overlap with lanterns, mausoleums, stairs or walls!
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
		for lp_p: Vector2 in lantern_pts:
			if lp_p.distance_to(pt) < 2.15 + pad_r:
				return true
		var rel := pt - Vector2(hero_mu, hero_mv)
		if rel.y > 4.2 and absf(rel.x) < 2.45 + pad_r:
			return true  # Keep grand front cathedral staircase approach wide open!
		return false

	# 7. Original Gameplay Graves + Sprawling 4x Necropolis Grave Plots (strictly OFF pathways & clear of lanterns!)
	var grave_pts: Array[Vector2] = []
	for g: Dictionary in kit.get("graves", []):
		var gc: Vector2i = g["cell"]
		var gu := float(gc.x - origin_cell.x) + 0.5
		var gv := float(gc.y - origin_cell.y) + 0.5
		if _blocked_for_prop.call(Vector2(gu, gv), 0.15):
			continue
		grave_pts.append(Vector2(gu, gv))
		var gy: float = float(_ground_y.call(Vector2(gu, gv)))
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
			var sy: float = float(_ground_y.call(sp))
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

	# Mossy rocky hillside outcrops framing the far corners (strictly off roads & clear of mausoleums!)
	for rock_off: Vector2 in [Vector2(-15.5, -14.8), Vector2(-12.2, -16.2), Vector2(14.8, -15.0), Vector2(16.5, -10.8), Vector2(-16.2, 13.5)]:
		var ru := hero_mu + rock_off.x
		var rv := hero_mv + rock_off.y
		if _blocked_for_prop.call(Vector2(ru, rv), 0.7):
			continue
		var ry: float = float(_ground_y.call(Vector2(ru, rv)))
		var rid := "st_rock_pile_a" if int(absf(rock_off.x)) % 2 == 0 else "st_rock_pile_b"
		_add_inst(instances, rid, Vector3(ru, ry, rv), rock_off.x * 0.3, Vector3(1.15, 1.15, 1.15))

	for st_i in (kit.get("standing_stones", []) as Array).size():
		var st: Dictionary = (kit.get("standing_stones", []) as Array)[st_i]
		var sc_c: Vector2i = st["cell"]
		var su := float(sc_c.x - origin_cell.x) + 0.5
		var sv := float(sc_c.y - origin_cell.y) + 0.5
		if _blocked_for_prop.call(Vector2(su, sv), 0.35):
			continue
		var sy: float = float(_ground_y.call(Vector2(su, sv)))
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
		var sy: float = float(_ground_y.call(Vector2(su, sv)))
		_add_inst(instances, "cr_sarcophagus", Vector3(su, sy, sv), 0.0, Vector3(0.84, 0.84, 0.84))
		_add_inst(instances, "st_fence_iron", Vector3(su, sy, sv - 0.68), 0.0, Vector3(0.62, 0.40, 0.48))
		_add_inst(instances, "st_fence_iron", Vector3(su, sy, sv + 0.68), 0.0, Vector3(0.62, 0.40, 0.48))
		_add_inst(instances, "st_fence_iron", Vector3(su - 0.62, sy, sv), PI * 0.5, Vector3(0.68, 0.40, 0.48))
		_add_inst(instances, "st_fence_iron", Vector3(su + 0.62, sy, sv), PI * 0.5, Vector3(0.68, 0.40, 0.48))
		grave_pts.append(Vector2(su, sv))

	# Owner's weathered iron gibbet cage tucked in a quiet outer yard corner (strictly off roads!)
	var cage_u := hero_mu - float(outer_r) + 4.0
	var cage_v := hero_mv + float(outer_r) - 4.0
	if not bool(_blocked_for_prop.call(Vector2(cage_u, cage_v), 0.5)):
		_add_inst(instances, "st_cage", Vector3(cage_u, float(_ground_y.call(Vector2(cage_u, cage_v))), cage_v), 0.35, Vector3(0.74, 0.74, 0.74))

	# 8. Subtle Outer Path Braziers (strictly off dirt roads & clear of terrace & lanterns!)
	for br: Dictionary in kit.get("braziers", []):
		var bc: Vector2i = br["cell"]
		var bu := float(bc.x - origin_cell.x) + 0.5
		var bv := float(bc.y - origin_cell.y) + 0.5
		if bool(_blocked_for_prop.call(Vector2(bu, bv), 0.35)):
			continue
		var by: float = float(_ground_y.call(Vector2(bu, bv)))
		_add_inst(instances, "st_brazier", Vector3(bu, by, bv), 0.0, Vector3(0.84, 0.84, 0.84))
		flames.append({"kind": "fire", "pos": Vector3(bu, by + 0.78 * 0.84, bv), "power": 0.84, "night": true})
		flames.append({"kind": "sparks", "pos": Vector3(bu, by + 0.82, bv), "power": 0.62, "night": true})
		lamps.append({"at": Vector2(bc) + Vector2(0.5, 0.5), "color": Color(2.4, 1.05, 0.24), "reach": 3.6, "flame": 1.05, "night": true})

	for cl: Dictionary in kit.get("clutter", []):
		var cc: Vector2i = cl["cell"]
		var cu := float(cc.x - origin_cell.x) + 0.5
		var cv := float(cc.y - origin_cell.y) + 0.5
		if bool(_blocked_for_prop.call(Vector2(cu, cv), 0.10)):
			continue
		var ckind := String(cl["kind"])
		var pid := "cr_bones" if ckind.begins_with("bones") else "cr_rubble"
		var cy: float = float(_ground_y.call(Vector2(cu, cv)))
		_add_inst(instances, pid, Vector3(cu, cy + 0.01, cv), float(posmod(hash([cc]), 12)) * 0.5, Vector3(0.84, 0.84, 0.84))

	# 10. Instantiate Pooled MultiMeshes WITH REAL GPU DIRECTIONAL SUN SHADOWS (`SHADOW_CASTING_SETTING_ON`)!
	var meshes := ensure_piece_meshes()
	for part: Array in _in_blocks(instances):  # (only the blocks on the picture are drawn)
		var pid: String = part[0]
		var xfs: Array = part[1]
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

	# (Pole lanterns are rendered via pooled `MM_st_street_light` above!)

	# 10. Repo 3D Dry Cemetery Grass Tufts (`SwampKit.growth("reeds")` hugging tombstones & walls!)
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
		for what: String in ["night", "glass"]:
			if fl.has(what):
				fn.set_meta(what, true)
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
		"instances": instances,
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


## Builds pooled 3D beveled fieldstone retaining walls, overhanging coping, corner/stair piers,
## real embedded bullnose staircases (always connecting genuinely different elevations!), wrought-iron drop railings,
## and seamless connected Ground3D-lawn plateaus for the 3-tier cemetery hillside (only 2 draw calls total!).
static func _build_connected_plateaus(
	tier_grid: PackedByteArray, grid_r: int, hero_mu: float, hero_mv: float, tier_h: float,
	origin_cell: Vector2i, elev_fn: Callable, seed_val: int, cath_apron: Rect2,
	instances: Dictionary, crow_spots: Array[Dictionary], wall_rects: Array[Rect2],
	stair_rects: Array[Rect2], grass_xfs: Array[Array]
) -> Dictionary:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var tangs := PackedFloat32Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()

	var l_verts := PackedVector3Array()
	var l_norms := PackedVector3Array()
	var l_colors := PackedColorArray()
	var l_indices := PackedInt32Array()

	const SPAN := 1.45
	var col_mortar := Color(0.14, 0.14, 0.135, LAYER_FIELDSTONE)

	var _base_y := func(lx: float, lz: float) -> float:
		return _elev(elev_fn, float(origin_cell.x) + lx, float(origin_cell.y) + lz)

	var _stone_col := func(key: int, y_rel: float, is_trim: bool = false) -> Color:
		var h1 := float(posmod(hash([seed_val, key, 101]), 1000)) / 1000.0
		var h2 := float(posmod(hash([seed_val, key, 211]), 1000)) / 1000.0
		var base := Vector3(0.39, 0.37, 0.34) if is_trim else Vector3(0.32, 0.31, 0.28)
		var c := base * lerpf(0.78, 1.20, h1)
		if h2 < 0.18:
			c *= 0.74
		elif h2 < 0.32:
			c.x *= 1.08; c.z *= 0.90
		if y_rel < 0.30:
			var damp := clampf(1.0 - y_rel / 0.30, 0.0, 1.0)
			c *= Vector3(1.0 - 0.22 * damp, 1.0 - 0.14 * damp, 1.0 - 0.24 * damp)
			if h2 > 0.62:
				c = c.lerp(Vector3(0.14, 0.21, 0.09), 0.42 * damp)
		return Color(c.x, c.y, c.z, LAYER_CASTLE if is_trim else LAYER_FIELDSTONE)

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

	var _brick := func(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, col: Color, seed_k: int) -> void:
		if x1 <= x0 + 0.01 or y1 <= y0 + 0.01 or z1 <= z0 + 0.01:
			return
		var uo := float(posmod(hash([seed_k, 37]), 97)) * 0.011
		var vo := float(posmod(hash([seed_k, 59]), 89)) * 0.012
		var side_c := Color(col.r * 0.84, col.g * 0.84, col.b * 0.86, col.a)
		var top_c := Color(col.r * 1.06, col.g * 1.06, col.b * 1.04, col.a)
		var b := minf(0.016, minf((x1 - x0) * 0.20, minf((y1 - y0) * 0.24, (z1 - z0) * 0.20)))
		var bx0 := x0 + b; var bx1 := x1 - b; var bz0 := z0 + b; var bz1 := z1 - b; var by_t := y1 - b
		_quad.call(Vector3(x0, y0, z1), Vector3(x1, y0, z1), Vector3(x1, by_t, z1), Vector3(x0, by_t, z1), Vector3(0, 0, 1), side_c,
			Vector2(x0 / SPAN + uo, y0 / SPAN + vo), Vector2(x1 / SPAN + uo, y0 / SPAN + vo), Vector2(x1 / SPAN + uo, by_t / SPAN + vo), Vector2(x0 / SPAN + uo, by_t / SPAN + vo))
		_quad.call(Vector3(x1, y0, z0), Vector3(x0, y0, z0), Vector3(x0, by_t, z0), Vector3(x1, by_t, z0), Vector3(0, 0, -1), side_c,
			Vector2(x1 / SPAN + uo, y0 / SPAN + vo), Vector2(x0 / SPAN + uo, y0 / SPAN + vo), Vector2(x0 / SPAN + uo, by_t / SPAN + vo), Vector2(x1 / SPAN + uo, by_t / SPAN + vo))
		_quad.call(Vector3(x1, y0, z1), Vector3(x1, y0, z0), Vector3(x1, by_t, z0), Vector3(x1, by_t, z1), Vector3(1, 0, 0), side_c,
			Vector2(z1 / SPAN + uo, y0 / SPAN + vo), Vector2(z0 / SPAN + uo, y0 / SPAN + vo), Vector2(z0 / SPAN + uo, by_t / SPAN + vo), Vector2(z1 / SPAN + uo, by_t / SPAN + vo))
		_quad.call(Vector3(x0, y0, z0), Vector3(x0, y0, z1), Vector3(x0, by_t, z1), Vector3(x0, by_t, z0), Vector3(-1, 0, 0), side_c,
			Vector2(z0 / SPAN + uo, y0 / SPAN + vo), Vector2(z1 / SPAN + uo, y0 / SPAN + vo), Vector2(z1 / SPAN + uo, by_t / SPAN + vo), Vector2(z0 / SPAN + uo, by_t / SPAN + vo))
		_quad.call(Vector3(bx0, y1, bz0), Vector3(bx1, y1, bz0), Vector3(bx1, y1, bz1), Vector3(bx0, y1, bz1), Vector3(0, 1, 0), top_c,
			Vector2(bx0 / SPAN + uo, bz0 / SPAN + vo), Vector2(bx1 / SPAN + uo, bz0 / SPAN + vo), Vector2(bx1 / SPAN + uo, bz1 / SPAN + vo), Vector2(bx0 / SPAN + uo, bz1 / SPAN + vo))
		_quad.call(Vector3(x0, by_t, z1), Vector3(x1, by_t, z1), Vector3(bx1, y1, bz1), Vector3(bx0, y1, bz1), Vector3(0, 0.707, 0.707), col,
			Vector2(x0 / SPAN + uo, 0), Vector2(x1 / SPAN + uo, 0), Vector2(bx1 / SPAN + uo, 0.03), Vector2(bx0 / SPAN + uo, 0.03))
		_quad.call(Vector3(x1, by_t, z0), Vector3(x0, by_t, z0), Vector3(bx0, y1, bz0), Vector3(bx1, y1, bz0), Vector3(0, 0.707, -0.707), col,
			Vector2(x1 / SPAN + uo, 0), Vector2(x0 / SPAN + uo, 0), Vector2(bx0 / SPAN + uo, 0.03), Vector2(bx1 / SPAN + uo, 0.03))
		_quad.call(Vector3(x1, by_t, z1), Vector3(x1, by_t, z0), Vector3(bx1, y1, bz0), Vector3(bx1, y1, bz1), Vector3(0.707, 0.707, 0), col,
			Vector2(z1 / SPAN + uo, 0), Vector2(z0 / SPAN + uo, 0), Vector2(bz0 / SPAN + uo, 0.03), Vector2(bz1 / SPAN + uo, 0.03))
		_quad.call(Vector3(x0, by_t, z0), Vector3(x0, by_t, z1), Vector3(bx0, y1, bz1), Vector3(bx0, y1, bz0), Vector3(-0.707, 0.707, 0), col,
			Vector2(z0 / SPAN + uo, 0), Vector2(z1 / SPAN + uo, 0), Vector2(bz1 / SPAN + uo, 0.03), Vector2(bz0 / SPAN + uo, 0.03))

	var _core := func(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> void:
		if x1 <= x0 + 0.005 or y1 <= y0 + 0.005 or z1 <= z0 + 0.005:
			return
		_quad.call(Vector3(x0, y0, z1), Vector3(x1, y0, z1), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 0, 1), col_mortar, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
		_quad.call(Vector3(x1, y0, z0), Vector3(x0, y0, z0), Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(0, 0, -1), col_mortar, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
		_quad.call(Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 1, 0), col_mortar, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
		_quad.call(Vector3(x1, y0, z1), Vector3(x1, y0, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(1, 0, 0), col_mortar, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
		_quad.call(Vector3(x0, y0, z0), Vector3(x0, y0, z1), Vector3(x0, y1, z1), Vector3(x0, y1, z0), Vector3(-1, 0, 0), col_mortar, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))

	var _pier := func(cx: float, cz: float, y_bot: float, y_top: float, hw: float, sk: int) -> void:
		var n_rows := maxi(2, int(roundf((y_top - y_bot - 0.10) / 0.21)))
		var rh := (y_top - y_bot - 0.10) / float(n_rows)
		for ri in n_rows:
			var by0 := y_bot + float(ri) * rh + 0.006
			var by1 := y_bot + float(ri + 1) * rh - 0.006
			var k := sk + ri * 17
			_brick.call(cx - hw, by0, cz - hw, cx + hw, by1, cz + hw, _stone_col.call(k, float(ri) * rh, ri % 2 == 1), k)
		_brick.call(cx - hw - 0.045, y_top - 0.10, cz - hw - 0.045, cx + hw + 0.045, y_top, cz + hw + 0.045, _stone_col.call(sk + 99, 0.8, true), sk + 99)

	# Build a coursed 3D beveled fieldstone retaining-wall run along X (`along_x = true`) or Z (`along_x = false`)!
	var _wall_seg := func(along_x: bool, fixed_c: float, c0: float, c1: float, out_dir: float, from_h: float, top_h: float, with_iron: bool, sk: int) -> void:
		if c1 - c0 < 0.35:
			return
		var mid := (c0 + c1) * 0.5
		var by_mid: float = float(_base_y.call(mid if along_x else fixed_c, fixed_c if along_x else mid))
		var wall_bot := by_mid + from_h - 0.36
		var wall_top := by_mid + top_h
		var face_bot := by_mid + from_h - 0.12
		var face_top := wall_top - 0.06
		var n_rows := maxi(2, int(roundf((face_top - face_bot) / 0.20)))
		var rh := (face_top - face_bot) / float(n_rows)

		if along_x:
			wall_rects.append(Rect2(c0 - 0.35, fixed_c - 0.72, (c1 - c0) + 0.70, 1.44))
			_core.call(c0, wall_bot, fixed_c - 0.14, c1, face_top + 0.01, fixed_c + 0.14)
			for ri in n_rows:
				var by0 := face_bot + float(ri) * rh + 0.007
				var by1 := face_bot + float(ri + 1) * rh - 0.007
				var xc := c0 + (0.22 if ri % 2 == 1 else 0.0)
				var bi := 0
				if xc > c0 + 0.08:
					var k0 := sk + ri * 89
					var out := 0.032 + float(posmod(hash([k0]), 16)) * 0.0014
					var bz0 := fixed_c + 0.12 if out_dir > 0.0 else fixed_c - 0.14 - out
					var bz1 := fixed_c + 0.14 + out if out_dir > 0.0 else fixed_c - 0.12
					_brick.call(c0 + 0.008, by0, bz0, xc - 0.008, by1, bz1, _stone_col.call(k0, by0 - face_bot, false), k0)
				while xc < c1 - 0.05:
					var k := sk + ri * 89 + bi * 13 + 7
					var bw := 0.40 + float(posmod(hash([k, 5]), 22)) * 0.01
					if c1 - (xc + bw) < 0.18:
						bw = c1 - xc
					var out := 0.032 + float(posmod(hash([k, 11]), 18)) * 0.0014
					var bz0 := fixed_c + 0.12 if out_dir > 0.0 else fixed_c - 0.14 - out
					var bz1 := fixed_c + 0.14 + out if out_dir > 0.0 else fixed_c - 0.12
					_brick.call(xc + 0.008, by0, bz0, minf(c1, xc + bw) - 0.008, by1, bz1, _stone_col.call(k, by0 - face_bot, false), k)
					xc += bw
					bi += 1
			var n_cop := maxi(1, int(roundf((c1 - c0) / 0.58)))
			for ci in n_cop:
				var x_a := lerpf(c0, c1, float(ci) / float(n_cop)) + 0.008
				var x_b := lerpf(c0, c1, float(ci + 1) / float(n_cop)) - 0.008
				var cy_s: float = float(_base_y.call((x_a + x_b) * 0.5, fixed_c)) + top_h
				_brick.call(x_a, cy_s - 0.065, fixed_c - 0.18, x_b, cy_s + 0.05, fixed_c + 0.18, _stone_col.call(sk + 500 + ci * 19, 0.7, true), sk + 500 + ci * 19)
			if with_iron and (c1 - c0) >= 1.35:
				var n_fe := maxi(1, int(floorf((c1 - c0 - 0.45) / 1.85)))
				for fi in n_fe:
					var fx := lerpf(c0 + 0.55, c1 - 0.55, (float(fi) + 0.5) / float(n_fe))
					var fy: float = float(_base_y.call(fx, fixed_c)) + top_h + 0.04
					_add_inst(instances, "st_fence_iron", Vector3(fx, fy, fixed_c), 0.0, Vector3(0.88, 0.58, 0.72))
		else:
			wall_rects.append(Rect2(fixed_c - 0.72, c0 - 0.35, 1.44, (c1 - c0) + 0.70))
			_core.call(fixed_c - 0.14, wall_bot, c0, fixed_c + 0.14, face_top + 0.01, c1)
			for ri in n_rows:
				var by0 := face_bot + float(ri) * rh + 0.007
				var by1 := face_bot + float(ri + 1) * rh - 0.007
				var zc := c0 + (0.22 if ri % 2 == 1 else 0.0)
				var bi := 0
				if zc > c0 + 0.08:
					var k0 := sk + ri * 89
					var out := 0.032 + float(posmod(hash([k0]), 16)) * 0.0014
					var bx0 := fixed_c + 0.12 if out_dir > 0.0 else fixed_c - 0.14 - out
					var bx1 := fixed_c + 0.14 + out if out_dir > 0.0 else fixed_c - 0.12
					_brick.call(bx0, by0, c0 + 0.008, bx1, by1, zc - 0.008, _stone_col.call(k0, by0 - face_bot, false), k0)
				while zc < c1 - 0.05:
					var k := sk + ri * 89 + bi * 13 + 7
					var bw := 0.40 + float(posmod(hash([k, 5]), 22)) * 0.01
					if c1 - (zc + bw) < 0.18:
						bw = c1 - zc
					var out := 0.032 + float(posmod(hash([k, 11]), 18)) * 0.0014
					var bx0 := fixed_c + 0.12 if out_dir > 0.0 else fixed_c - 0.14 - out
					var bx1 := fixed_c + 0.14 + out if out_dir > 0.0 else fixed_c - 0.12
					_brick.call(bx0, by0, zc + 0.008, bx1, by1, minf(c1, zc + bw) - 0.008, _stone_col.call(k, by0 - face_bot, false), k)
					zc += bw
					bi += 1
			var n_cop := maxi(1, int(roundf((c1 - c0) / 0.58)))
			for ci in n_cop:
				var z_a := lerpf(c0, c1, float(ci) / float(n_cop)) + 0.008
				var z_b := lerpf(c0, c1, float(ci + 1) / float(n_cop)) - 0.008
				var cy_s: float = float(_base_y.call(fixed_c, (z_a + z_b) * 0.5)) + top_h
				_brick.call(fixed_c - 0.18, cy_s - 0.065, z_a, fixed_c + 0.18, cy_s + 0.05, z_b, _stone_col.call(sk + 500 + ci * 19, 0.7, true), sk + 500 + ci * 19)
			if with_iron and (c1 - c0) >= 1.35:
				var n_fe := maxi(1, int(floorf((c1 - c0 - 0.45) / 1.85)))
				for fi in n_fe:
					var fz := lerpf(c0 + 0.55, c1 - 0.55, (float(fi) + 0.5) / float(n_fe))
					var fy: float = float(_base_y.call(fixed_c, fz)) + top_h + 0.04
					_add_inst(instances, "st_fence_iron", Vector3(fixed_c, fy, fz), PI * 0.5, Vector3(0.88, 0.58, 0.72))

	# Build a real 4-step bullnose fieldstone staircase descending OUTWARD from a terrace edge (`to_h` -> `from_h`)!
	var _stair_flight := func(side: String, wall_coord: float, center_pos: float, width: float, from_h: float, to_h: float, sk: int) -> void:
		var n_steps := 4
		var step_d := 0.28
		var dh := (to_h - from_h) / float(n_steps)
		var hw := width * 0.5
		if side == "S" or side == "N":
			var z_dir := 1.0 if side == "S" else -1.0
			var by_st: float = float(_base_y.call(center_pos, wall_coord + z_dir * 0.5))
			# Reserve full stair flight + both top and bottom landings!
			var z_min := minf(wall_coord - z_dir * 1.35, wall_coord + z_dir * (float(n_steps) * step_d + 1.45))
			var z_max := maxf(wall_coord - z_dir * 1.35, wall_coord + z_dir * (float(n_steps) * step_d + 1.45))
			stair_rects.append(Rect2(center_pos - hw - 0.55, z_min, width + 1.10, z_max - z_min))
			for s in n_steps:
				var sy1 := by_st + to_h - float(s) * dh
				var sy0 := maxf(by_st + from_h - 0.14, sy1 - dh - 0.04)
				var z_a := wall_coord + z_dir * (0.04 + float(s) * step_d)
				var z_b := z_a + z_dir * (step_d + 0.025)
				var sz0 := minf(z_a, z_b); var sz1 := maxf(z_a, z_b)
				_core.call(center_pos - hw, by_st + from_h - 0.22, sz0, center_pos + hw, sy1 - 0.055, sz1)
				for bi in 4:
					var bx0 := lerpf(center_pos - hw, center_pos + hw, float(bi) / 4.0) + 0.008
					var bx1 := lerpf(center_pos - hw, center_pos + hw, float(bi + 1) / 4.0) - 0.008
					_brick.call(bx0, maxf(sy0, sy1 - 0.085), sz0, bx1, sy1, sz1, _stone_col.call(sk + s * 31 + bi * 7, 0.7, bi % 2 == 0), sk + s * 31 + bi * 7)
			# Stepped coursed fieldstone cheek walls + flanking stair newel piers!
			for sgn: float in [-1.0, 1.0]:
				var cx_w := center_pos + sgn * (hw + 0.13)
				var z_end := wall_coord + z_dir * (float(n_steps) * step_d + 0.06)
				var cz0 := minf(wall_coord, z_end); var cz1 := maxf(wall_coord, z_end)
				_core.call(cx_w - 0.11, by_st + from_h - 0.22, cz0, cx_w + 0.11, by_st + to_h - 0.04, cz1)
				_brick.call(cx_w - 0.14, by_st + to_h - 0.06, cz0, cx_w + 0.14, by_st + to_h + 0.06, cz1, _stone_col.call(sk + 200 + int(sgn + 2.0) * 19, 0.7, true), sk + 200 + int(sgn + 2.0) * 19)
				_pier.call(cx_w, wall_coord, by_st + from_h - 0.12, by_st + to_h + 0.58, 0.20, sk + 300 + int(sgn + 2.0) * 41)
		else:
			var x_dir := 1.0 if side == "E" else -1.0
			var by_st: float = float(_base_y.call(wall_coord + x_dir * 0.5, center_pos))
			var x_min := minf(wall_coord - x_dir * 1.35, wall_coord + x_dir * (float(n_steps) * step_d + 1.45))
			var x_max := maxf(wall_coord - x_dir * 1.35, wall_coord + x_dir * (float(n_steps) * step_d + 1.45))
			stair_rects.append(Rect2(x_min, center_pos - hw - 0.55, x_max - x_min, width + 1.10))
			for s in n_steps:
				var sy1 := by_st + to_h - float(s) * dh
				var sy0 := maxf(by_st + from_h - 0.14, sy1 - dh - 0.04)
				var x_a := wall_coord + x_dir * (0.04 + float(s) * step_d)
				var x_b := x_a + x_dir * (step_d + 0.025)
				var sx0 := minf(x_a, x_b); var sx1 := maxf(x_a, x_b)
				_core.call(sx0, by_st + from_h - 0.22, center_pos - hw, sx1, sy1 - 0.055, center_pos + hw)
				for bi in 4:
					var bz0 := lerpf(center_pos - hw, center_pos + hw, float(bi) / 4.0) + 0.008
					var bz1 := lerpf(center_pos - hw, center_pos + hw, float(bi + 1) / 4.0) - 0.008
					_brick.call(sx0, maxf(sy0, sy1 - 0.085), bz0, sx1, sy1, bz1, _stone_col.call(sk + s * 31 + bi * 7, 0.7, bi % 2 == 0), sk + s * 31 + bi * 7)
			for sgn: float in [-1.0, 1.0]:
				var cz_w := center_pos + sgn * (hw + 0.13)
				var x_end := wall_coord + x_dir * (float(n_steps) * step_d + 0.06)
				var cx0 := minf(wall_coord, x_end); var cx1 := maxf(wall_coord, x_end)
				_core.call(cx0, by_st + from_h - 0.22, cz_w - 0.11, cx1, by_st + to_h - 0.04, cz_w + 0.11)
				_brick.call(cx0, by_st + to_h - 0.06, cz_w - 0.14, cx1, by_st + to_h + 0.06, cz_w + 0.14, _stone_col.call(sk + 200 + int(sgn + 2.0) * 19, 0.7, true), sk + 200 + int(sgn + 2.0) * 19)
				_pier.call(wall_coord, cz_w, by_st + from_h - 0.12, by_st + to_h + 0.58, 0.20, sk + 300 + int(sgn + 2.0) * 41)

	var gw: int = grid_r * 2 + 1
	var _tg := func(ix: int, iz: int) -> int:
		if ix < -grid_r or ix > grid_r or iz < -grid_r or iz > grid_r:
			return 0
		return int(tier_grid[(iz + grid_r) * gw + (ix + grid_r)])

	# A. Seamless Continuous Ground3D-Lawn Surface across ALL cells with tier >= 1 (1 single draw call!)
	for iz in range(-grid_r, grid_r + 1):
		for ix in range(-grid_r, grid_r + 1):
			var t: int = int(_tg.call(ix, iz))
			if t <= 0:
				continue
			var x0 := hero_mu + float(ix)
			var x1 := x0 + 1.0
			var z0 := hero_mv + float(iz)
			var z1 := z0 + 1.0
			var h_off := float(t) * tier_h
			var bi := l_verts.size()
			var corners_c := [
				[x0, z0, ix - 1, iz - 1],
				[x1, z0, ix + 1, iz - 1],
				[x1, z1, ix + 1, iz + 1],
				[x0, z1, ix - 1, iz + 1],
			]
			for ci in 4:
				var cc: Array = corners_c[ci]
				var vx: float = float(cc[0])
				var vz: float = float(cc[1])
				var vy: float = float(_base_y.call(vx, vz)) + h_off
				# Vertex rim AO: darken slightly where a corner touches a lower tier retaining wall!
				var nx_i: int = int(cc[2])
				var nz_i: int = int(cc[3])
				var near_drop: bool = int(_tg.call(nx_i, iz)) < t or int(_tg.call(ix, nz_i)) < t or int(_tg.call(nx_i, nz_i)) < t
				var rao := 0.25 if near_drop else 1.0
				l_verts.append(Vector3(vx, vy, vz))
				l_norms.append(Vector3.UP)
				l_colors.append(Color(rao, rao, rao, 1.0))
			l_indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])
			if posmod(hash([seed_val, ix, iz, 31]), 11) == 0:
				var gy_t: float = float(_base_y.call(x0 + 0.5, z0 + 0.5)) + h_off
				grass_xfs[posmod(ix + iz, 3)].append(Transform3D(Basis(Vector3.UP, float(ix * 7 + iz) * 0.6).scaled(Vector3(0.56, 0.46, 0.56)), Vector3(x0 + 0.5, gy_t, z0 + 0.5)))

	# B. Extract & Merge Step-Boundary Retaining Wall Runs across the entire connected heightfield!
	var runs: Array[Dictionary] = []

	# Horizontal step boundaries (along X at fixed Z = hero_mv + iz, between cell (ix, iz-1) and (ix, iz))
	for iz in range(-grid_r, grid_r + 2):
		var z_fixed := hero_mv + float(iz)
		var is_outer := (iz == -grid_r or iz == grid_r + 1)
		var ix := -grid_r
		while ix <= grid_r:
			var t_n: int = int(_tg.call(ix, iz - 1))
			var t_s: int = int(_tg.call(ix, iz))
			if t_n == t_s:
				ix += 1
				continue
			var t_hi := maxi(t_n, t_s)
			var t_lo := mini(t_n, t_s)
			var side := "S" if t_n > t_s else "N"
			var out_d := 1.0 if t_n > t_s else -1.0
			var ix0 := ix
			while ix <= grid_r and int(_tg.call(ix, iz - 1)) == t_n and int(_tg.call(ix, iz)) == t_s:
				ix += 1
			runs.append({
				"side": side, "along_x": true, "fixed": z_fixed,
				"c0": hero_mu + float(ix0), "c1": hero_mu + float(ix),
				"out": out_d, "t_lo": t_lo, "t_hi": t_hi, "outer": is_outer,
				"iz_hi": iz - 1 if t_n > t_s else iz, "iz_lo": iz if t_n > t_s else iz - 1,
				"i0": ix0, "i1": ix, "stairs": [],
			})

	# Vertical step boundaries (along Z at fixed X = hero_mu + ix, between cell (ix-1, iz) and (ix, iz))
	for ix in range(-grid_r, grid_r + 2):
		var x_fixed := hero_mu + float(ix)
		var is_outer := (ix == -grid_r or ix == grid_r + 1)
		var iz := -grid_r
		while iz <= grid_r:
			var t_w: int = int(_tg.call(ix - 1, iz))
			var t_e: int = int(_tg.call(ix, iz))
			if t_w == t_e:
				iz += 1
				continue
			var t_hi := maxi(t_w, t_e)
			var t_lo := mini(t_w, t_e)
			var side := "E" if t_w > t_e else "W"
			var out_d := 1.0 if t_w > t_e else -1.0
			var iz0 := iz
			while iz <= grid_r and int(_tg.call(ix - 1, iz)) == t_w and int(_tg.call(ix, iz)) == t_e:
				iz += 1
			runs.append({
				"side": side, "along_x": false, "fixed": x_fixed,
				"c0": hero_mv + float(iz0), "c1": hero_mv + float(iz),
				"out": out_d, "t_lo": t_lo, "t_hi": t_hi, "outer": is_outer,
				"ix_hi": ix - 1 if t_w > t_e else ix, "ix_lo": ix if t_w > t_e else ix - 1,
				"i0": iz0, "i1": iz, "stairs": [],
			})

	# C. Embed Wide 4-Step Stone Staircases into Long Camera-Facing Retaining Walls (3 for 0->1, 2 for 1->2)!
	var placed_stairs: Array[Vector2] = []
	var cath_body := Rect2(hero_mu - 5.4, hero_mv - 4.9, 10.8, 10.8)
	for step_pair: Array in [[0, 1, 3, 7.8], [1, 2, 2, 8.2]]:
		var want_lo: int = int(step_pair[0])
		var want_hi: int = int(step_pair[1])
		var max_st: int = int(step_pair[2])
		var min_sep: float = float(step_pair[3])
		var cands: Array[Dictionary] = []
		for ri in runs.size():
			var rn: Dictionary = runs[ri]
			if bool(rn["outer"]) or int(rn["t_lo"]) != want_lo or int(rn["t_hi"]) != want_hi:
				continue
			var sname := String(rn["side"])
			if sname == "N":
				continue  # Prefer camera-facing South, West & East staircases!
			var rlen := float(rn["c1"]) - float(rn["c0"])
			if rlen < 5.5:
				continue
			# Test candidate stair centers along this run (`inset >= 2.3m` from ends so retaining walls flank symmetrically!)
			var n_try := maxi(1, int(floorf((rlen - 2.4) / 3.0)))
			for ti_s in n_try:
				var pos := lerpf(float(rn["c0"]) + 2.4, float(rn["c1"]) - 2.4, (float(ti_s) + 0.5) / float(n_try)) if n_try > 1 else (float(rn["c0"]) + float(rn["c1"])) * 0.5
				var along_x: bool = bool(rn["along_x"])
				var fixed_c: float = float(rn["fixed"])
				var out_d: float = float(rn["out"])
				var foot_pt := Vector2(pos, fixed_c + out_d * 1.45) if along_x else Vector2(fixed_c + out_d * 1.45, pos)
				var top_pt := Vector2(pos, fixed_c - out_d * 1.10) if along_x else Vector2(fixed_c - out_d * 1.10, pos)
				if cath_body.grow(1.4).has_point(foot_pt):
					continue
				# Verify clean 3-wide landing cells on BOTH lower foot and upper top (zero tight corner pockets!)
				var landings_ok := true
				for lat_off: float in [-1.2, 0.0, 1.2]:
					var fp := foot_pt + (Vector2(lat_off, 0.0) if along_x else Vector2(0.0, lat_off))
					var tp := top_pt + (Vector2(lat_off, 0.0) if along_x else Vector2(0.0, lat_off))
					if int(_tg.call(int(floorf(fp.x - hero_mu)), int(floorf(fp.y - hero_mv)))) != want_lo:
						landings_ok = false
						break
					if int(_tg.call(int(floorf(tp.x - hero_mu)), int(floorf(tp.y - hero_mv)))) != want_hi:
						landings_ok = false
						break
				if not landings_ok:
					continue
				var center_w := Vector2(pos, fixed_c) if along_x else Vector2(fixed_c, pos)
				var d_cath := center_w.distance_to(Vector2(hero_mu, hero_mv + 2.0))
				var side_bonus := 0.0 if sname == "S" else (1.5 if sname == "W" else 4.5)
				cands.append({"ri": ri, "pos": pos, "pt": center_w, "score": d_cath + side_bonus})
		cands.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["score"]) < float(b["score"]))
		var added_st := 0
		for cd: Dictionary in cands:
			if added_st >= max_st:
				break
			var cpt: Vector2 = cd["pt"]
			var too_near := false
			for ps: Vector2 in placed_stairs:
				if ps.distance_to(cpt) < min_sep:
					too_near = true
					break
			if too_near:
				continue
			var rn: Dictionary = runs[int(cd["ri"])]
			(rn["stairs"] as Array).append(float(cd["pos"]))
			placed_stairs.append(cpt)
			added_st += 1

	# D. Emit Continuous Retaining Walls, Embedded Staircases, Deduplicated Corner Piers & Wrought-Iron Railings!
	var pier_map := {}  # Vector2i(round(x*2), round(z*2)) -> {x, z, from_h, to_h}
	var _reg_pier := func(px: float, pz: float, f_h: float, t_h: float) -> void:
		var pk := Vector2i(int(roundf(px * 2.0)), int(roundf(pz * 2.0)))
		if not pier_map.has(pk):
			pier_map[pk] = {"x": px, "z": pz, "from_h": f_h, "to_h": t_h}
		else:
			var cur: Dictionary = pier_map[pk]
			cur["from_h"] = minf(float(cur["from_h"]), f_h)
			cur["to_h"] = maxf(float(cur["to_h"]), t_h)

	for ri in runs.size():
		var rn: Dictionary = runs[ri]
		var along_x: bool = bool(rn["along_x"])
		var fixed_c: float = float(rn["fixed"])
		var c0: float = float(rn["c0"])
		var c1: float = float(rn["c1"])
		var out_d: float = float(rn["out"])
		var from_h: float = float(int(rn["t_lo"])) * tier_h
		var top_h: float = float(int(rn["t_hi"])) * tier_h
		var is_outer: bool = bool(rn["outer"])
		var with_iron: bool = not is_outer
		var sname := String(rn["side"])
		var r_stairs: Array = rn["stairs"]
		r_stairs.sort()
		var sk_r := 10000 + ri * 400

		var cur_c := c0
		for si in r_stairs.size():
			var st_pos := float(r_stairs[si])
			var st_w := 2.4
			var gap0 := st_pos - st_w * 0.5 - 0.22
			var gap1 := st_pos + st_w * 0.5 + 0.22
			_wall_seg.call(along_x, fixed_c, cur_c, gap0, out_d, from_h, top_h, with_iron, sk_r + si * 120)
			_stair_flight.call(sname, fixed_c, st_pos, st_w, from_h, top_h, sk_r + 240 + si * 80)
			cur_c = gap1
		_wall_seg.call(along_x, fixed_c, cur_c, c1, out_d, from_h, top_h, with_iron, sk_r + 320)

		if not is_outer:
			if along_x:
				_reg_pier.call(c0, fixed_c, from_h, top_h)
				_reg_pier.call(c1, fixed_c, from_h, top_h)
			else:
				_reg_pier.call(fixed_c, c0, from_h, top_h)
				_reg_pier.call(fixed_c, c1, from_h, top_h)

	var p_idx := 0
	for pk: Vector2i in pier_map:
		var pd: Dictionary = pier_map[pk]
		var px: float = float(pd["x"])
		var pz: float = float(pd["z"])
		var by_p: float = float(_base_y.call(px, pz))
		var fh: float = float(pd["from_h"])
		var th: float = float(pd["to_h"])
		_pier.call(px, pz, by_p + fh - 0.14, by_p + th + 0.62, 0.22, 40000 + p_idx * 53)
		if p_idx % 5 == 0 and absf(px - hero_mu) < 15.0 and absf(pz - hero_mv) < 15.0:
			crow_spots.append({"pos": Vector3(px, by_p + th + 0.63, pz), "yaw": float(p_idx) * 0.9})
		p_idx += 1

	var wall_mesh: ArrayMesh = null
	if not verts.is_empty():
		var wa := []
		wa.resize(Mesh.ARRAY_MAX)
		wa[Mesh.ARRAY_VERTEX] = verts
		wa[Mesh.ARRAY_NORMAL] = norms
		wa[Mesh.ARRAY_TANGENT] = tangs
		wa[Mesh.ARRAY_COLOR] = colors
		wa[Mesh.ARRAY_TEX_UV] = uvs
		wa[Mesh.ARRAY_INDEX] = indices
		wall_mesh = ArrayMesh.new()
		wall_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, wa)

	var lawn_mesh: ArrayMesh = null
	if not l_verts.is_empty():
		var la := []
		la.resize(Mesh.ARRAY_MAX)
		la[Mesh.ARRAY_VERTEX] = l_verts
		la[Mesh.ARRAY_NORMAL] = l_norms
		la[Mesh.ARRAY_COLOR] = l_colors
		la[Mesh.ARRAY_INDEX] = l_indices
		lawn_mesh = ArrayMesh.new()
		lawn_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, la)

	return {
		"wall_mesh": wall_mesh,
		"wall_tris": indices.size() / 3,
		"lawn_mesh": lawn_mesh,
		"lawn_tris": l_indices.size() / 3,
	}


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


## [piece, its places] of each block of BLOCK units; what is light all together stays in one.
static func _in_blocks(instances: Dictionary) -> Array:
	var out := []
	for pid: String in instances:
		var all: Array = instances[pid]
		if all.size() * int(_piece_tris.get(pid, 0)) < BLOCK_FROM:
			out.append([pid, all])
			continue
		var blocks := {}
		for xf: Transform3D in all:
			var key := Vector2i(floori(xf.origin.x / BLOCK), floori(xf.origin.z / BLOCK))
			if not blocks.has(key):
				blocks[key] = []
			blocks[key].append(xf)
		for key: Vector2i in blocks:
			out.append([pid, blocks[key]])
	return out


static func _add_inst(instances: Dictionary, pid: String, pos: Vector3, yaw: float, scale_v: Vector3) -> void:
	if not instances.has(pid):
		instances[pid] = []
	var b := Basis(Vector3.UP, yaw).scaled(scale_v)
	(instances[pid] as Array).append(Transform3D(b, pos))


# --- Flush Mountain Cave Crack & Traditional Timbered Mine Entrance Builders -------------------------------------------

static func _add_mk_rock(parent: Node3D, id: String, pos: Vector3, yaw_deg: float, sc: Vector3, foot_y: float, dice: float, mirrored: bool, biome: int = WorldGenerator.Biome.MEADOW, casts_shadow: bool = true) -> int:
	var key := id + (Mountains3D.MIRROR if mirrored else "")
	var m := Mountains3D.mesh_of(key, false)
	if m == null:
		return 0
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = m
	mm.instance_count = 1
	var b := Basis(Vector3.UP, deg_to_rad(yaw_deg)).scaled(sc)
	mm.set_instance_transform(0, Transform3D(b, pos))
	var tall := maxf(0.5, m.get_aabb().size.y * sc.y)
	mm.set_instance_custom_data(0, Color(foot_y, dice, tall, float(mirrored) + (16.0 if biome == WorldGenerator.Biome.DESERT else 0.0)))  # (in the desert sandstone, as Mountains3D has it)
	var mmi := MultiMeshInstance3D.new()
	mmi.name = "MK_" + id
	mmi.multimesh = mm
	mmi.material_override = mountain_rock_material(biome)
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if casts_shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mmi)
	return _count_tris(m)


## Builds ONE recessed pure-black backing quad strictly BEHIND the flanking Mountains v6 cliff cheeks / timber frame,
## so ZERO flat box edges can EVER poke out in front of the rocks — supports both `facing == "S"` (+Z, screen SW)
## and `facing == "E"` (+X, screen SE)!
static func _build_recessed_void_back(cx: float, foot_y: float, half_w: float, top_h: float, depth_back: float, facing: String = "S") -> ArrayMesh:
	var y0 := foot_y - 0.16
	var y1 := foot_y + top_h
	var verts: PackedVector3Array
	if facing == "E":
		var z0 := cx - half_w
		var z1 := cx + half_w
		verts = PackedVector3Array([
			Vector3(depth_back, y0, z0), Vector3(depth_back, y0, z1),
			Vector3(depth_back, y1, z1), Vector3(depth_back, y1, z0),
		])
	else:
		var x0 := cx - half_w
		var x1 := cx + half_w
		verts = PackedVector3Array([
			Vector3(x0, y0, depth_back), Vector3(x1, y0, depth_back),
			Vector3(x1, y1, depth_back), Vector3(x0, y1, depth_back),
		])
	var indices := PackedInt32Array([0, 1, 2, 0, 2, 3])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = verts
	arr[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return mesh


## Builds a soft alpha-fading ground-shadow strip receding from the walkable threshold straight into pitch blackness
## (supports both `facing == "S"` (+Z, screen SW) and `facing == "E"` (+X, screen SE)!).
static func _build_threshold_shadow_floor(cx: float, foot_y: float, half_w: float, d_front: float, d_back: float, y_lift: float = 0.018, facing: String = "S") -> ArrayMesh:
	var y := foot_y + y_lift
	var verts: PackedVector3Array
	if facing == "E":
		var z0 := cx - half_w
		var z1 := cx + half_w
		verts = PackedVector3Array([
			Vector3(d_front, y, z0), Vector3(d_front, y, z1),
			Vector3(d_back,  y, z1), Vector3(d_back,  y, z0),
		])
	else:
		var x0 := cx - half_w
		var x1 := cx + half_w
		verts = PackedVector3Array([
			Vector3(x0, y, d_front), Vector3(x1, y, d_front),
			Vector3(x1, y, d_back),  Vector3(x0, y, d_back),
		])
	var uvs := PackedVector2Array([
		Vector2(0.0, 0.0), Vector2(1.0, 0.0),
		Vector2(1.0, 1.0), Vector2(0.0, 1.0),
	])
	var indices := PackedInt32Array([0, 1, 2, 0, 2, 3])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = verts
	arr[Mesh.ARRAY_TEX_UV] = uvs
	arr[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return mesh


static func _load_kit_mesh(kid: String) -> Mesh:
	if _piece_meshes.has(kid):
		return _piece_meshes[kid] as Mesh
	var kpath := KIT_DIR + kid + ".glb"
	if not ResourceLoader.exists(kpath):
		return null
	var res := load(kpath)
	if res is PackedScene:
		var r := (res as PackedScene).instantiate()
		var ms := r.find_children("*", "MeshInstance3D", true, false)
		var km: Mesh = null
		if not ms.is_empty():
			km = (ms[0] as MeshInstance3D).mesh
			_piece_meshes[kid] = km
			_piece_tris[kid] = _count_tris(km)
		r.free()
		return km
	return null


## Places the interlocking Mountains v6 (`mk_*`) rock cliff surround strictly ON the mountainside (`z <= -0.24`
## for `facing == "S"` / `x <= -0.24` for `facing == "E"` — screen South-East!).
## For `facing == "E"`, reflects across the isometric camera diagonal `x = z` (`(lx, lz) -> (lz, lx)`,
## `yaw -> 90 - yaw`, `mirrored -> not mirrored`) so EVERY `mk_*` rock keeps facing the camera with ZERO open backs!
static func _build_mountain_cliff_surround(
	root: Node3D, origin_cell: Vector2i, elev_fn: Callable, foot_y: float,
	seed_val: int, is_mine: bool, biome: int, facing: String = "S"
) -> Dictionary:
	var total_tris := 0
	var draw_calls := 0
	var d0 := float(posmod(seed_val, 97)) * 0.01

	# All mk_* pieces face camera (`45° ± 14°`, per rock_section.json — ZERO open backs!) and sit BACK on Tile.ROCK!
	var rocks: Array = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	if is_mine:
		var brow_back := -0.62 if facing == "E" else 0.0
		var brow_up := 0.24 if facing == "E" else 0.0
		var mbase := [
			# Massive rear mountain wall anchoring the grand +50% mine cut seamlessly into the mountainside
			["mk_buttress_a", -5.20, -3.95, -0.35, 52.0, Vector3(0.92, 0.96, 0.84), false, true,  true],
			["mk_buttress_b",  5.35, -4.05, -0.35, 38.0, Vector3(0.92, 0.96, 0.84), true,  true,  true],
			["mk_buttress_a",  0.05, -5.25 + brow_back, -0.55, 45.0, Vector3(1.06, 1.02, 0.86), true,  true,  true],
			# Main left & right granite cliff walls framing OUTSIDE the full 3.64m-wide timber cap beam (ZERO cut-off!)
			["mk_outcrop_a",  -3.52, -1.92, -0.18, 52.0, Vector3(0.84, 1.05, 0.72), false, true,  false],
			["mk_outcrop_a",   3.62, -1.92, -0.18, 38.0, Vector3(0.84, 1.05, 0.72), true,  true,  false],
			["mk_boulder_b",  -2.52, -1.08, -0.18, 52.0, Vector3(0.86, 1.04, 0.74), false, true,  false],
			["mk_boulder_a",   2.58, -1.08, -0.18, 38.0, Vector3(0.86, 1.04, 0.74), false, true,  false],
			# Heavy granite mountain brow seated CLEANLY ABOVE & BEHIND the 2.98m lagging roof (full cap beam unobstructed!)
			["mk_outcrop_a",   0.05, -2.85 + brow_back,  2.96 + brow_up, 46.0, Vector3(1.08, 0.78, 0.72), false, true,  false],
			["mk_boulder_b",  -1.82, -2.38 + brow_back,  3.10 + brow_up, 50.0, Vector3(1.08, 0.78, 0.76), false, true,  false],
			["mk_boulder_a",   1.88, -2.38 + brow_back,  3.08 + brow_up, 40.0, Vector3(1.08, 0.78, 0.76), true,  true,  false],
			# Outer mountainside shoulders tapering smoothly into slope (strictly z <= -0.25)
			["mk_boulder_c",  -4.95, -1.02, -0.15, 56.0, Vector3(1.10, 0.98, 0.92), false, false, true],
			["mk_boulder_c",   5.05, -1.02, -0.15, 34.0, Vector3(1.10, 0.98, 0.92), true,  false, true],
			["mk_rubble_a",   -2.55, -0.30, -0.06, 54.0, Vector3(0.68, 0.50, 0.56), false, false, true],
			["mk_rubble_a",    2.60, -0.30, -0.06, 36.0, Vector3(0.68, 0.50, 0.56), true,  false, true],
		]
		for br: Array in mbase:
			var vary_more := bool(br[8])
			var jx := rng.randf_range(-0.22, 0.22) if vary_more else rng.randf_range(-0.06, 0.06)
			var jz := rng.randf_range(-0.14, 0.08) if vary_more else rng.randf_range(-0.05, 0.03)
			var jy := rng.randf_range(-4.5, 4.5)
			var sc_m := Vector3(rng.randf_range(0.93, 1.07), rng.randf_range(0.93, 1.08), rng.randf_range(0.94, 1.06))
			var sc := (br[5] as Vector3) * sc_m
			var mir := bool(br[6])
			if vary_more and rng.randf() < 0.45:
				mir = not mir
			rocks.append([br[0], float(br[1]) + jx, minf(-0.26, float(br[2]) + jz), float(br[3]), float(br[4]) + jy, sc, mir, br[7]])
	else:
		# ZERO elevated/floating rocks! Every single Mountains v6 rock is rooted solidly in the ground (`dy <= 0`),
		# parted into a dramatic diagonal-fault natural cave cleft (`/` angled rock slope left -> sheer `|` right wall),
		# with clean per-instance geological variation so no two caves are identical clones!
		const S := 1.45
		var left_cheek := "mk_boulder_b" if (posmod(seed_val, 2) == 0) else "mk_boulder_a"
		var outer_l := "mk_boulder_c" if (posmod(seed_val / 3, 2) == 0) else "mk_boulder_b"
		var outer_r := "mk_boulder_c" if (posmod(seed_val / 5, 2) == 0) else "mk_boulder_a"
		var cave_rocks := [
			# Massive ground-rooted rear mountain walls strictly BEHIND the void plane (zero forward poke-through!)
			["mk_buttress_a", -3.72, -3.55, -0.45, 52.0, Vector3(0.96, 1.06, 0.85), false, true,  true],
			["mk_buttress_b",  5.35, -3.75, -0.45, 38.0, Vector3(0.96, 1.06, 0.85), true,  true,  true],
			["mk_buttress_a", -0.25, -7.85, -0.60, 45.0, Vector3(1.22, 1.24, 0.90), true,  true,  true],
			# Tall continuous ground-to-summit cliff walls: clean steep right buttress framing the wide diagonal cleft!
			["mk_outcrop_a",  -2.68, -1.68, -0.26, 54.0, Vector3(0.84, 1.04, 0.72), false, true,  false],
			["mk_buttress_b",  4.25, -2.05, -0.32, 38.0, Vector3(0.76, 1.00, 0.66), false, true,  false],
			# Ground-rooted left cheek crag framing the wide walkable mouth cleanly into bottomless darkness
			[left_cheek,      -1.70, -0.92, -0.18, 54.0, Vector3(0.80, 1.12, 0.70), false, true,  false],
			# Outer mountainside flanks & minimal scree at foot (strictly z <= -0.26, ZERO meadow protrusion!)
			[outer_l,         -4.15, -0.96, -0.16, 56.0, Vector3(1.04, 0.92, 0.88), false, false, true],
			[outer_r,          5.25, -1.04, -0.16, 34.0, Vector3(1.04, 0.92, 0.88), true,  false, true],
			["mk_rubble_a",   -1.80, -0.28, -0.06, 54.0, Vector3(0.60, 0.46, 0.52), false, false, true],
			["mk_rubble_a",    2.65, -0.32, -0.06, 36.0, Vector3(0.60, 0.46, 0.52), true,  false, true],
		]
		# Optional extra grounded cliff-toe scree chip on alternating caves for natural variety
		if posmod(seed_val / 7, 2) == 1:
			cave_rocks.append(["mk_rubble_a", -2.95, -0.36, -0.05, 48.0, Vector3(0.55, 0.42, 0.48), true, false, true])
		if posmod(seed_val / 11, 2) == 1:
			cave_rocks.append(["mk_rubble_a", 3.55, -0.40, -0.05, 40.0, Vector3(0.58, 0.44, 0.50), false, false, true])
		for br: Array in cave_rocks:
			var vary_more := bool(br[8])
			var jx := rng.randf_range(-0.24, 0.24) if vary_more else rng.randf_range(-0.09, 0.09)
			var jz := rng.randf_range(-0.16, 0.08) if vary_more else rng.randf_range(-0.06, 0.04)
			var jy := rng.randf_range(-5.0, 5.0) if vary_more else rng.randf_range(-3.0, 3.0)
			var dx := (float(br[1]) + jx) * S
			var lz := minf(-0.26, -0.26 + (float(br[2]) + jz + 0.26) * 1.38)
			var dy := float(br[3]) * 1.15
			var sc_m := Vector3(rng.randf_range(0.92, 1.09), rng.randf_range(0.91, 1.11), rng.randf_range(0.93, 1.07))
			var sc := (br[5] as Vector3) * S * sc_m
			var mir := bool(br[6])
			if vary_more and rng.randf() < 0.40:
				mir = not mir
			rocks.append([br[0], dx, lz, dy, float(br[4]) + jy, sc, mir, br[7]])

	var is_east := (facing == "E")
	for ri in rocks.size():
		var r: Array = rocks[ri]
		var lx_s := 0.5 + float(r[1])
		var lz_s := float(r[2])
		var lx := lz_s if is_east else lx_s
		var lz := lx_s if is_east else lz_s
		var yaw_d := (90.0 - float(r[4])) if is_east else float(r[4])
		var mir := (not bool(r[6])) if is_east else bool(r[6])
		var y_base := minf(foot_y, _elev(elev_fn, float(origin_cell.x) + lx, float(origin_cell.y) + lz))
		var py := foot_y + float(r[3])
		var dice := fposmod(d0 + float(ri) * 0.173, 1.0)
		total_tris += _add_mk_rock(root, String(r[0]), Vector3(lx, py, lz), yaw_d, r[5] as Vector3, y_base, dice, mir, biome, bool(r[7]))
		draw_calls += 1
	return {"tris": total_tris, "draw_calls": draw_calls}


## Builds a flush +50% larger natural mountain crack/fissure cave entrance using current Mountains v6 cliff rock
## parting cleanly into a pure pitch-black recessed interior.
## Supports `facing == "S"` (+Z, screen SW) and `facing == "E"` (+X, screen SE — backed into West mountain!).
static func build_cave_mouth_node(_poi: Dictionary, origin_cell: Vector2i, elev_fn: Callable = Callable(), biome: int = WorldGenerator.Biome.MEADOW, facing: String = "S") -> Dictionary:
	var dir := facing.to_upper()
	if dir == "SE":
		dir = "E"
	var is_east := (dir == "E")
	var root := Node3D.new()
	var seed_val := hash([origin_cell.x, origin_cell.y, "cave_mouth_v5", dir])
	var foot_y := _elev(elev_fn, float(origin_cell.x) + (0.45 if is_east else 0.5), float(origin_cell.y) + (0.5 if is_east else 0.45))

	# 1. Interlocking Mountains v6 rock cliff surround parting into a grand natural vertical fissure (+50% larger!)
	var cliff := _build_mountain_cliff_surround(root, origin_cell, elev_fn, foot_y, seed_val, false, biome, dir)
	var total_tris: int = int(cliff.tris)
	var draw_calls: int = int(cliff.draw_calls)

	# 2. Recessed pure-black diagonal-fault fissure backing strictly BEHIND the front cliff cheeks!
	var vmi := MeshInstance3D.new()
	vmi.name = "CaveBlackBack"
	var vy0 := foot_y - 0.16
	var vy1 := foot_y + 4.35
	var f_verts: PackedVector3Array
	if is_east:
		var z0 := 0.5 - 2.30
		var z1 := 0.5 + 3.10
		var vx := -2.06
		f_verts = PackedVector3Array([
			Vector3(vx, vy0, z0), Vector3(vx, vy0, z1),
			Vector3(vx, vy1, z1), Vector3(vx, vy1, z0),
		])
	else:
		var vx0 := 0.5 - 2.30
		var vx1 := 0.5 + 3.10
		var vz := -2.06
		f_verts = PackedVector3Array([
			Vector3(vx0, vy0, vz), Vector3(vx1, vy0, vz),
			Vector3(vx1, vy1, vz), Vector3(vx0, vy1, vz),
		])
	var f_uvs := PackedVector2Array([
		Vector2(0.0, 0.0), Vector2(1.0, 0.0),
		Vector2(1.0, 1.0), Vector2(0.0, 1.0),
	])
	var f_idx := PackedInt32Array([0, 1, 2, 0, 2, 3])
	var f_arr := []
	f_arr.resize(Mesh.ARRAY_MAX)
	f_arr[Mesh.ARRAY_VERTEX] = f_verts
	f_arr[Mesh.ARRAY_TEX_UV] = f_uvs
	f_arr[Mesh.ARRAY_INDEX] = f_idx
	var f_mesh := ArrayMesh.new()
	f_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, f_arr)
	vmi.mesh = f_mesh
	vmi.material_override = mouth_back_void_material()
	vmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(vmi)
	total_tris += 2
	draw_calls += 1

	# 3. Soft alpha-fading dark shadow threshold melting the walkable dirt cleanly into pure pitch blackness!
	var fmi := MeshInstance3D.new()
	fmi.name = "CaveShadowFloor"
	fmi.mesh = _build_threshold_shadow_floor(0.5 + 0.25, foot_y, 2.65, -0.26, -3.22, 0.022, dir)
	fmi.material_override = mouth_shadow_floor_material()
	fmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(fmi)
	total_tris += 2
	draw_calls += 1

	return {
		"node": root,
		"tris": total_tris,
		"draw_calls": draw_calls,
		"lamps": [],
		"crows": [],
	}


## Maps a South-facing local mine coordinate `(lx_s, lz_s)` (where `lx_s = 0.5 + u`, `lz_s = v`, `v < 0` into mountain)
## to East/South-East-facing (`+X` out of West `-X` mountain!) via exact +90° CCW rotation around `+Y`!
static func _mine_xy(lx_s: float, lz_s: float, is_east: bool) -> Vector2:
	if not is_east:
		return Vector2(lx_s, lz_s)
	var u := lx_s - 0.5
	return Vector2(lz_s, 0.5 - u)


## Builds a flush +50% larger traditional timbered mountain mine entrance using current Mountains v6 rock cliffs,
## full unobstructed 3.64m-wide perpendicular Cycles PBR oak portal (`mi_adit_frame.glb`), 2 blazing flanking braziers
## (`st_brazier`), owner's 3D smelter (`sn_smelter_m`), seamless curved steel rails, parked loaded ore cart,
## and authentic mining yard equipment!
## Supports both `facing == "S"` (+Z, screen SW) and `facing == "E"` (+X, screen SE — backed into West mountain!).
static func build_mine_entrance_node(_poi: Dictionary, origin_cell: Vector2i, elev_fn: Callable = Callable(), biome: int = WorldGenerator.Biome.MEADOW, facing: String = "S") -> Dictionary:
	var dir := facing.to_upper()
	if dir == "SE":
		dir = "E"
	var is_east := (dir == "E")
	var yaw_add := 90.0 if is_east else 0.0
	var root := Node3D.new()
	var seed_val := hash([origin_cell.x, origin_cell.y, "mine_entrance_v5", dir])
	var foot_y := _elev(elev_fn, float(origin_cell.x) + (0.45 if is_east else 0.5), float(origin_cell.y) + (0.5 if is_east else 0.45))
	var lamps: Array[Dictionary] = []
	var instances := {}  # (what throws a shadow: PlaceFires)

	# 1. Interlocking Mountains v6 granite cliff surround framing the full wide timber beam cleanly!
	var cliff := _build_mountain_cliff_surround(root, origin_cell, elev_fn, foot_y, seed_val, true, biome, dir)
	var total_tris: int = int(cliff.tris)
	var draw_calls: int = int(cliff.draw_calls)

	# 2. Recessed pure-black backing strictly BEHIND the 3rd inner timber bent -> ZERO protruding edges!
	var vmi := MeshInstance3D.new()
	vmi.name = "MineBlackBack"
	vmi.mesh = _build_recessed_void_back(0.5, foot_y, 1.52, 2.92, -2.08, dir)
	vmi.material_override = black_void_material()
	vmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(vmi)
	total_tris += 2
	draw_calls += 1

	# 3. Soft alpha-fading dark floor shadow inside the wide timbered drift (beneath the gleaming steel rails!)
	var fmi := MeshInstance3D.new()
	fmi.name = "MineShadowFloor"
	fmi.mesh = _build_threshold_shadow_floor(0.5, foot_y, 1.46, -0.22 if is_east else -0.44, -2.14, 0.015, dir)
	fmi.material_override = mouth_shadow_floor_material()
	fmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(fmi)
	total_tris += 2
	draw_calls += 1

	# 4. Recessed Traditional Heavy Dark-Oak Mine Portal Frame (`mi_adit_frame.glb` + 1024px Cycles PBR wood grain & iron!)
	var frame_m := Pieces3D.mesh_of("mi_adit_frame")
	if frame_m != null:
		var fr_mi := MeshInstance3D.new()
		fr_mi.name = "MineAditFrame"
		fr_mi.mesh = frame_m
		fr_mi.material_override = _pbr_atlas_material("mi_adit_frame", 1.15, false)
		var fp := _mine_xy(0.5, -0.58, is_east)
		fr_mi.position = Vector3(fp.x, foot_y - 0.04, fp.y)
		fr_mi.rotation.y = deg_to_rad(yaw_add)
		fr_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(fr_mi)
		total_tris += _count_tris(frame_m)
		draw_calls += 1

	# 5. Two Blazing Owner Wrought-Iron Braziers (`st_brazier`, `models_fine` + `own_fire`) flanking the mine entrance!
	for bspec: Array in [
		[-1.08, 0.24,  18.0],
		[ 2.08, 0.24, -18.0],
	]:
		var bp := _mine_xy(float(bspec[0]), float(bspec[1]), is_east)
		var bx := bp.x
		var bz := bp.y
		var by := _elev(elev_fn, float(origin_cell.x) + bx, float(origin_cell.y) + bz)
		var bnode := PieceLayer.piece("st_brazier", Vector3(bx, by, bz), float(bspec[2]) + yaw_add, 0.94)
		bnode.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(bnode)
		if bnode.mesh != null:
			total_tris += _count_tris(bnode.mesh)
		draw_calls += 1

		var fl_pos := Vector3(bx, by + 0.88, bz)
		var fn := Fx3D.make("fire", Vector3(bx, by + 0.78 * 0.94, bz), 0.94)
		Fx3D.shine(fn, 1.15)
		root.add_child(fn)
		var sp := Fx3D.make("sparks", fl_pos + Vector3(0.0, 0.10, 0.0), 0.42)
		root.add_child(sp)
		lamps.append({"at": Vector2(origin_cell) + Vector2(bx, bz), "color": Color(2.3, 1.36, 0.62), "reach": 6.4, "flame": 1.30})

	# 6. Deterministic per-mine yard layout variant (`0..3`) so every mine site feels unique & handcrafted
	#    while keeping the approved timber portal, 2 blazing front braziers, glowing smelter & seamless rails!
	var variant := posmod(seed_val, 4)
	var smelter_pos := Vector2(-2.35, 1.05)
	var smelter_yaw := 28.0
	var straights: Array = []
	var turn_spec: Array = []  # [x, z, yaw_deg]
	var yard_props: Array = []

	if variant == 0:
		# Classic East Rail Spur + West Smelter Pad (exact approved v7 layout!)
		smelter_pos = Vector2(-2.35, 1.05)
		smelter_yaw = 28.0
		straights = [[0.5, -1.05, 0.0], [0.5, -0.05, 0.0], [0.5, 0.95, 0.0], [1.5, 1.95, 90.0], [2.5, 1.95, 90.0]]
		turn_spec = [0.5, 1.95, 0.0]  # N <-> E
		yard_props = [
			["st_mine_cart",    2.25,  1.95,  90.0, 0.86],
			["st_ore_heap",     3.15,  0.85,  20.0, 0.98],
			["st_dirt_pile",    4.10,  1.45, -15.0, 0.94],
			["st_barrow",       3.78,  2.90, -52.0, 0.92],
			["st_bucket",       1.65,  0.98,  12.0, 0.88],
			["st_ladder",       3.18,  0.18, -26.0, 0.92],
			["st_log_stack",   -2.45,  2.65,  16.0, 0.92],
			["st_rock_pile_b", -2.65, -0.35,  28.0, 0.88],
			["st_barrel",      -1.15,  2.55,   0.0, 0.90],
			["st_crate",       -1.95,  3.42,  18.0, 0.88],
			["st_rope_bundle", -0.58,  2.15,  35.0, 0.92],
			["st_sack",        -1.35,  3.25, -22.0, 0.90],
		]
	elif variant == 1:
		# West-Curving Rail Spur + East Smelter Foundry (positioned cleanly clear of BOTH front braziers!)
		smelter_pos = Vector2(4.05, 1.95)
		smelter_yaw = -34.0
		straights = [[0.5, -1.05, 0.0], [0.5, -0.05, 0.0], [0.5, 0.95, 0.0], [-0.5, 1.95, 90.0], [-1.5, 1.95, 90.0]]
		turn_spec = [0.5, 1.95, 90.0]  # N <-> W
		yard_props = [
			["st_mine_cart",   -1.25,  1.95,  90.0, 0.86],
			["st_ore_heap",    -2.25,  0.95, -24.0, 0.98],
			["st_dirt_pile",   -3.25,  1.60,  18.0, 0.94],
			["st_barrow",      -2.65,  2.95,  48.0, 0.92],
			["st_bucket",      -0.65,  0.98, -14.0, 0.88],
			["st_ladder",      -2.22,  0.18,  24.0, 0.92],
			["st_log_stack",    2.55,  2.72, -16.0, 0.92],
			["st_rock_pile_b",  3.75,  0.35, -32.0, 0.88],
			["st_barrel",       1.62,  2.32,  15.0, 0.90],
			["st_crate",        2.32,  3.52, -18.0, 0.88],
			["st_rope_bundle",  1.15,  1.88, -30.0, 0.92],
			["st_sack",         3.12,  3.35,  22.0, 0.90],
		]
	elif variant == 2:
		# Extended Long East Spur + Wide West Foundry & Supply Camp!
		smelter_pos = Vector2(-2.55, 1.25)
		smelter_yaw = 36.0
		straights = [[0.5, -1.05, 0.0], [0.5, -0.05, 0.0], [0.5, 0.95, 0.0], [0.5, 1.95, 0.0], [1.5, 2.95, 90.0], [2.5, 2.95, 90.0]]
		turn_spec = [0.5, 2.95, 0.0]  # N <-> E
		yard_props = [
			["st_mine_cart",    2.28,  2.95,  90.0, 0.86],
			["st_ore_heap",     2.65,  1.35,  32.0, 0.98],
			["st_rock_pile_b",  3.65,  0.55, -18.0, 0.90],
			["st_dirt_pile",    3.95,  1.90,  12.0, 0.94],
			["st_barrow",       0.88,  4.08,  28.0, 0.92],
			["st_bucket",      -0.95,  1.50,  18.0, 0.88],
			["st_ladder",       3.22,  0.18, -24.0, 0.92],
			["st_log_stack",   -1.65,  2.75, -12.0, 0.92],
			["st_barrel",      -2.78,  2.85,  10.0, 0.90],
			["st_crate",       -2.35,  3.62,  24.0, 0.88],
			["st_rope_bundle", -0.92,  2.42,  42.0, 0.92],
			["st_sack",        -1.72,  3.48, -16.0, 0.90],
		]
	else:
		# Long West Spur + East-South Smelter (cleanly clear of BOTH front braziers!) & Twin Sorting Heaps!
		smelter_pos = Vector2(4.08, 2.15)
		smelter_yaw = -38.0
		straights = [[0.5, -1.05, 0.0], [0.5, -0.05, 0.0], [0.5, 0.95, 0.0], [-0.5, 1.95, 90.0], [-1.5, 1.95, 90.0], [-2.5, 1.95, 90.0]]
		turn_spec = [0.5, 1.95, 90.0]  # N <-> W
		yard_props = [
			["st_mine_cart",   -2.18,  1.95,  90.0, 0.86],
			["st_ore_heap",    -1.95,  0.75,  16.0, 0.98],
			["st_dirt_pile",   -3.45,  1.05, -22.0, 0.94],
			["st_barrow",      -1.25,  3.35, -36.0, 0.92],
			["st_bucket",       2.05,  1.52,  24.0, 0.88],
			["st_ladder",       3.16,  0.18, -26.0, 0.92],
			["st_log_stack",    2.58,  3.05,  12.0, 0.92],
			["st_rock_pile_b",  3.82,  0.35, -26.0, 0.88],
			["st_barrel",       1.72,  2.65, -12.0, 0.90],
			["st_crate",        3.45,  3.52,  20.0, 0.88],
			["st_rope_bundle",  1.28,  2.15,  32.0, 0.92],
			["st_sack",         2.75,  3.75, -18.0, 0.90],
		]

	var smelter_m := _load_kit_mesh("sn_smelter_m")
	if smelter_m != null:
		var sm_p := _mine_xy(smelter_pos.x, smelter_pos.y, is_east)
		# On South-East facing mines, nudge South-side smelter slightly forward-South so BOTH front braziers stay 100% clear!
		if is_east and smelter_pos.x < 0.0:
			sm_p += Vector2(0.85, 0.65)
		var sx := sm_p.x
		var sz := sm_p.y
		var sy := _elev(elev_fn, float(origin_cell.x) + sx, float(origin_cell.y) + sz)
		var sm_yaw := smelter_yaw + yaw_add
		var sm_mi := MeshInstance3D.new()
		sm_mi.name = "MineSmelter"
		sm_mi.mesh = smelter_m
		sm_mi.material_override = PieceLayer.coals()
		sm_mi.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(sm_yaw)).scaled(Vector3.ONE * 1.05), Vector3(sx, sy, sz))
		sm_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(sm_mi)
		root.add_child(PieceLayer.shade([Transform3D(Basis.from_scale(Vector3(3.0, 1.0, 3.0)), Vector3(sx, sy + 0.025, sz))] as Array[Transform3D]))
		total_tris += _count_tris(smelter_m)
		draw_calls += 1

		var sm_sp := Fx3D.make("sparks", Vector3(sx - 0.04, sy + 1.65, sz - 0.04), 0.58)
		root.add_child(sm_sp)
		var lp_off := Vector2(0.25 * signf(smelter_yaw), 0.50).rotated(deg_to_rad(-yaw_add))
		lamps.append({"at": Vector2(origin_cell) + Vector2(sx + lp_off.x, sz + lp_off.y), "color": Color(1.5, 0.80, 0.34), "reach": 4.6, "flame": 1.10})

	# 7. Continuous Reworked Steel Mine Rails (`mi_rail_straight` & `mi_rail_turn`)
	var rail_s := Pieces3D.mesh_of("mi_rail_straight")
	var rail_t := Pieces3D.mesh_of("mi_rail_turn")
	var rail_mat := _pbr_atlas_material("mi_rail_straight", 1.05, false)
	if rail_s != null:
		for rspec: Array in straights:
			var rp := _mine_xy(float(rspec[0]), float(rspec[1]), is_east)
			var rx := rp.x
			var rz := rp.y
			var ry := _elev(elev_fn, float(origin_cell.x) + rx, float(origin_cell.y) + rz)
			var rmi := MeshInstance3D.new()
			rmi.mesh = rail_s
			rmi.material_override = rail_mat
			rmi.position = Vector3(rx, ry + 0.025, rz)
			rmi.rotation.y = deg_to_rad(float(rspec[2]) + yaw_add)
			rmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(rmi)
			total_tris += _count_tris(rail_s)
			draw_calls += 1
	if rail_t != null and turn_spec.size() == 3:
		var tp := _mine_xy(float(turn_spec[0]), float(turn_spec[1]), is_east)
		var tx := tp.x
		var tz := tp.y
		var ty := _elev(elev_fn, float(origin_cell.x) + tx, float(origin_cell.y) + tz)
		var tmi_r := MeshInstance3D.new()
		tmi_r.mesh = rail_t
		tmi_r.material_override = _pbr_atlas_material("mi_rail_turn", 1.05, false)
		tmi_r.position = Vector3(tx, ty + 0.025, tz)
		tmi_r.rotation.y = deg_to_rad(float(turn_spec[2]) + yaw_add)
		tmi_r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(tmi_r)
		total_tris += _count_tris(rail_t)
		draw_calls += 1

	# 8. Authentic Mining Equipment & Yard Assets (all owner `st_*` models, clean spacing around smelter & rails!)
	for yp: Array in yard_props:
		var pid := String(yp[0])
		if not ResourceLoader.exists(PIECE_DIR + pid + ".glb"):
			continue
		var pp := _mine_xy(float(yp[1]), float(yp[2]), is_east)
		var px := pp.x
		var pz := pp.y
		var py := _elev(elev_fn, float(origin_cell.x) + px, float(origin_cell.y) + pz)
		var pnode := PieceLayer.piece(pid, Vector3(px, py, pz), float(yp[3]) + yaw_add, float(yp[4]))
		if pid == "st_mine_cart":
			pnode.position.y += 0.055  # Lock cart wheels cleanly atop steel rail heads!
		pnode.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(pnode)
		if not instances.has(pid):
			instances[pid] = []
		instances[pid].append(pnode.transform)
		if pnode.mesh != null:
			total_tris += _count_tris(pnode.mesh)
		draw_calls += 1

	return {
		"node": root,
		"tris": total_tris,
		"draw_calls": draw_calls,
		"lamps": lamps,
		"crows": [],
		"instances": instances,
	}
