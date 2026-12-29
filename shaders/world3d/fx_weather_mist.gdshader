shader_type spatial;
// AAA Terrain-Hugging Layered Atmospheric Weather Mist & Damp Rain Haze (Weather3D, task S4-09, v3).
// Samples Ground3D `heights` in vertex() so every drifting fog bank hugs hills, plazas and alleys
// smoothly above the cobblestones with ZERO flat-plane ground slicing!
// Parts gently around the Hero (`w3_hero`), glows silver-gold in daylight and wraps street lanterns
// (`w3_grid`) in lush volumetric amber halos at dusk and night!
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_hero;
global uniform vec4 w3_wind;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D noise : filter_linear, repeat_enable;
uniform bool has_noise = false;
uniform sampler2D heights : filter_nearest, repeat_enable;
uniform bool has_heights = false;
uniform float level_high = 0.8165;
uniform float lift_y = 0.36;
uniform vec2 origin = vec2(0.0);
uniform float thick = 0.0;
uniform float far = 0.0;
uniform float rain_haze = 0.0;

varying vec3 v_world;

float ground_at(vec2 c) {
	vec2 q = c * 2.0;
	ivec2 p = ivec2(floor(q));
	vec2 f = q - floor(q);
	float a = texelFetch(heights, p & ivec2(511), 0).r;
	float b = texelFetch(heights, (p + ivec2(1, 0)) & ivec2(511), 0).r;
	float d = texelFetch(heights, (p + ivec2(0, 1)) & ivec2(511), 0).r;
	float e = texelFetch(heights, (p + ivec2(1, 1)) & ivec2(511), 0).r;
	return mix(mix(a, b, f.x), mix(d, e, f.x), f.y) * level_high;
}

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
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (has_heights) {
		float gy = ground_at(w.xz + origin);
		float wave = sin(w.x * 0.25 + TIME * 0.45 + far * 6.0) * 0.06;
		float target_y = gy + lift_y + wave;
		VERTEX.y += target_y - w.y;
		w.y = target_y;
	}
	v_world = w;
}

void fragment() {
	if (thick <= 0.004) {
		discard;
	}
	// Multi-octave swirling fog banks drifting organically with `w3_wind`!
	vec2 c = (v_world.xz + origin) * 0.032 + vec2(far, far * 1.37);
	vec2 drift = w3_wind.xy * (0.012 + 0.022 * w3_wind.z) * TIME;
	vec2 warp = vec2(
		sample_n(c * 0.9 + drift * 0.65) - 0.5,
		sample_n(c.yx * 1.1 - drift * 0.55 + vec2(0.37, 0.61)) - 0.5
	) * 0.14;
	float n1 = sample_n(c + drift + warp);
	float n2 = sample_n(c.yx * 2.1 - drift * 1.35 + warp * 1.4 + vec2(0.23, 0.71));
	float n3 = sample_n(c * 4.4 + drift * 2.1 + vec2(0.51, 0.19));
	float n = n1 * 0.54 + n2 * 0.30 + n3 * 0.16;
	float wisp = smoothstep(0.28, 0.78, n);

	// Softly thin slightly over the hero without leaving a dark cutout; roll organically across alleys & gardens!
	float dist_hero = length(v_world.xz - w3_hero.xz);
	float hero_part = 0.74 + 0.26 * smoothstep(1.5, 7.5, dist_hero);
	float clear_ground = has_heights ? smoothstep(0.02, 0.32, v_world.y - ground_at(v_world.xz + origin)) : 1.0;

	vec2 g_uv = (v_world.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	float in_grid = step(0.0, g_uv.x) * step(g_uv.x, 1.0) * step(0.0, g_uv.y) * step(g_uv.y, 1.0);
	vec3 lamp = texture(w3_grid, clamp(g_uv, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_grid;
	float lamp_lum = clamp(length(lamp), 0.0, 1.4);

	float sun_lum = clamp(dot(w3_sun, vec3(0.30, 0.55, 0.15)), 0.0, 1.8);
	vec3 day_mist = mix(vec3(0.68, 0.74, 0.80), vec3(0.92, 0.88, 0.80), clamp(sun_lum * 0.55, 0.0, 1.0)) * (w3_sky * 1.10 + w3_sun * 0.38);
	vec3 night_mist = vec3(0.34, 0.46, 0.66) * (w3_sky * 1.12 + vec3(0.012, 0.020, 0.036));
	vec3 base_mist = mix(night_mist, day_mist, smoothstep(0.06, 0.45, sun_lum));

	vec3 col = base_mist + lamp * vec3(1.12, 0.96, 0.74) * (0.48 + 0.22 * rain_haze);
	float alpha = clamp(wisp * thick * hero_part * clear_ground * (0.52 + 0.44 * lamp_lum + 0.18 * sun_lum), 0.0, 0.44);
	ALBEDO = col;
	ALPHA = alpha;
}
