shader_type spatial;
// Delicate pavement & puddle raindrop splash rings + crisp impact flecks (Weather3D, S4-09, v2).
// Masks via Ground3D `map` so splashes ONLY appear on paved stone, dirt roads, planks, or water —
// never floating on grass blades or flower bushes!
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D heights : filter_nearest, repeat_enable;
uniform sampler2D map : filter_nearest, repeat_enable;
uniform bool has_heights = false;
uniform bool has_map = false;
uniform vec2 origin = vec2(0.0);
uniform float level_high = 0.8165;
uniform vec3 focus = vec3(0.0);
uniform float area_size = 14.0;
uniform float intensity = 0.0;
uniform float base_y = 0.0;

varying float v_age;
varying vec3 v_col;
varying float v_alpha;

float ground_at(vec2 c) {
	if (!has_heights) {
		return base_y;
	}
	vec2 q = c * 2.0;
	ivec2 p = ivec2(floor(q));
	vec2 f = q - floor(q);
	float a = texelFetch(heights, p & ivec2(511), 0).r;
	float b = texelFetch(heights, (p + ivec2(1, 0)) & ivec2(511), 0).r;
	float d = texelFetch(heights, (p + ivec2(0, 1)) & ivec2(511), 0).r;
	float e = texelFetch(heights, (p + ivec2(1, 1)) & ivec2(511), 0).r;
	return mix(mix(a, b, f.x), mix(d, e, f.x), f.y) * level_high;
}

bool is_hard_or_water(int k) {
	// 0 WATER, 1 COBBLE, 2 ROAD, 3 DIRT, 4 PEBBLE, 5 BANK, 11 SWAMP_WATER, 13 PAVED,
	// 17 MAIN_STREET, 18 SIDE_STREET, 20 MARKET, 21 STONE_FLOOR, 22 PLANKS, 25..28 DESERT streets.
	return k == 0 || k == 1 || k == 2 || k == 3 || k == 4 || k == 5 || k == 11 || k == 13
		|| k == 17 || k == 18 || k == 20 || k == 21 || k == 22 || (k >= 25 && k <= 28);
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	if (intensity <= 0.005) {
		POSITION = vec4(2.0, 2.0, 2.0, 1.0);
		v_age = 1.0;
		v_col = vec3(0.0);
		v_alpha = 0.0;
	} else {
		float cycle = 0.28 + 0.20 * r.w;
		float step_id = floor(TIME / cycle + r.y);
		v_age = fract(TIME / cycle + r.y);

		vec2 jit = vec2(
			fract(sin(step_id * 127.1 + r.x * 311.7) * 43758.5453),
			fract(sin(step_id * 269.5 + r.z * 183.3) * 43758.5453)
		);
		vec2 cell_p = (vec2(r.x, r.z) + (jit - 0.5) * 0.24) * area_size;
		vec2 rel = mod(cell_p - focus.xz + area_size * 0.5, area_size) - area_size * 0.5;
		vec2 wxz = focus.xz + rel;

		float surface_ok = 1.0;
		if (has_map) {
			ivec2 mc = ivec2(floor(wxz + origin)) & ivec2(255);
			vec4 mp = texelFetch(map, mc, 0);
			int kind = int(mp.r * 255.0 + 0.5);
			// Require open sky (mp.g > 0.35 -> not inside a roofed building!) and hard/water surface.
			surface_ok = (is_hard_or_water(kind) && mp.g > 0.35) ? 1.0 : 0.0;
		}
		if (surface_ok < 0.5) {
			POSITION = vec4(2.0, 2.0, 2.0, 1.0);
			v_age = 1.0;
			v_col = vec3(0.0);
			v_alpha = 0.0;
		} else {
			float wy = ground_at(wxz + origin) + 0.028;
			float edge_d = max(abs(rel.x), abs(rel.y)) / (area_size * 0.5);
			float edge_fade = 1.0 - smoothstep(0.70, 1.0, edge_d);

			vec2 g_uv = (wxz - w3_grid_rect.xy) * w3_grid_rect.z;
			float in_grid = step(0.0, g_uv.x) * step(g_uv.x, 1.0) * step(0.0, g_uv.y) * step(g_uv.y, 1.0);
			vec3 lamp = texture(w3_grid, clamp(g_uv, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_grid;

			vec3 sky_tint = (w3_sky * 1.6 + w3_sun * 0.25 + vec3(0.025, 0.040, 0.062)) * vec3(0.78, 0.90, 1.08);
			v_col = sky_tint * 0.55 + lamp * 1.45;
			v_alpha = intensity * edge_fade * (1.0 - v_age) * (0.42 + 0.38 * r.w);

			// Delicate realistic puddle-splash radius (5.5 to 12.5 cm).
			float rad = (0.055 + 0.075 * r.w) * (0.25 + 0.75 * pow(v_age, 0.65));
			vec3 world_v = vec3(wxz.x + VERTEX.x * rad, wy, wxz.y + VERTEX.z * rad);
			POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world_v, 1.0);
			VERTEX = (VIEW_MATRIX * vec4(world_v, 1.0)).xyz;
		}
	}
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r > 1.0) {
		discard;
	}
	float ring1 = smoothstep(0.10, 0.0, abs(r - (0.16 + 0.76 * v_age)));
	float bead = exp(-r * r * 36.0) * smoothstep(0.26, 0.0, v_age) * 1.45;
	float shape = ring1 * 0.85 + bead;
	ALBEDO = v_col * shape * v_alpha;
}
