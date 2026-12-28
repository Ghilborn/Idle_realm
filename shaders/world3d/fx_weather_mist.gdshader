shader_type spatial;
// Low atmospheric weather mist & damp night rain haze (Weather3D, task S4-09).
// Catches warm golden volumetric bloom around street lanterns (w3_grid), stays cool slate-blue
// in dark corners, and parts smoothly around the hero (w3_hero) so foreground clarity stays crisp.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform vec4 w3_hero;
global uniform vec4 w3_wind;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D noise : filter_linear, repeat_enable;
uniform bool has_noise = false;
uniform vec2 origin = vec2(0.0);
uniform float thick = 0.0;
uniform float far = 0.0;
uniform float rain_haze = 0.0;

varying vec3 v_world;

float hash2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash2(i), hash2(i + vec2(1.0, 0.0)), f.x),
		mix(hash2(i + vec2(0.0, 1.0)), hash2(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

float sample_n(vec2 p) {
	if (has_noise) {
		return texture(noise, p).r;
	}
	return vnoise(p * 18.0);
}

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (thick <= 0.004) {
		discard;
	}
	vec2 c = (v_world.xz + origin) * 0.028 + far;
	vec2 drift = w3_wind.xy * (0.008 + 0.014 * w3_wind.z) * TIME;
	float n = sample_n(c + drift) * 0.58 + sample_n(c.yx * 2.2 - drift * 1.4) * 0.28 + sample_n(c * 4.7 + drift * 2.3) * 0.14;
	float wisp = smoothstep(0.32, 0.78, n);

	// Part gently around the hero's immediate foreground, thicker toward outer edges for atmospheric depth.
	float dist_hero = length(v_world.xz - w3_hero.xz);
	float hero_part = 0.22 + 0.78 * smoothstep(1.6, 8.5, dist_hero);

	vec2 g_uv = (v_world.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	float in_grid = step(0.0, g_uv.x) * step(g_uv.x, 1.0) * step(0.0, g_uv.y) * step(g_uv.y, 1.0);
	vec3 lamp = texture(w3_grid, clamp(g_uv, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_grid;

	vec3 base_mist = vec3(0.38, 0.50, 0.70) * (w3_sky * 1.05 + vec3(0.010, 0.018, 0.034));
	// Warm golden lantern air-scatter in rain/mist, kept subtle in shadow so dark edges stay crisp!
	float lamp_lum = clamp(length(lamp), 0.0, 1.2);
	vec3 col = base_mist + lamp * (0.30 + 0.18 * rain_haze);
	float alpha = clamp(wisp * thick * hero_part * (0.20 + 0.32 * lamp_lum), 0.0, 0.42);
	ALBEDO = col;
	ALPHA = alpha;
}
