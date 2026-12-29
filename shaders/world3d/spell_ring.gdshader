shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Fiery Radial Blast-Streak Corona + Screen-Space Heat Refraction (S5-22, v10).
// Blasts crisp asymmetrical fiery lance streaks & refracted air-pressure shockwave outward over 0.20s
// right on detonation, selling visceral kinetic punch without ever reading as a flat cartoon hoop!
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.82);
uniform vec3 mid_color : source_color = vec3(1.0, 0.46, 0.05);
uniform vec3 edge_color : source_color = vec3(0.80, 0.10, 0.015);

instance uniform float power = 1.0;
instance uniform float burst_u = 0.0;   // 0..1 fast blast-wave lifetime (~0.20s)
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

void vertex() {
	vec4 view_pos = VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0);
	float sc = length(MODEL_MATRIX[0].xyz);
	view_pos.xy += VERTEX.xy * sc;
	POSITION = PROJECTION_MATRIX * view_pos;
	VERTEX = view_pos.xyz;
}

float snoise(vec2 p) {
	float v = sin(p.x * 1.13 + sin(p.y * 0.91 + 0.6)) * 0.42;
	v += cos(p.y * 1.27 - sin(p.x * 1.07 - 1.1)) * 0.36;
	v += sin((p.x + p.y) * 1.85 - cos(p.x - p.y) * 1.4) * 0.22;
	return v * 0.5 + 0.5;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r > 1.0) {
		discard;
	}
	float u = clamp(burst_u, 0.0, 1.0);
	float ang = atan(p.y, p.x);

	// 1. Expanding physical air-pressure refraction shell warping the cobblestones behind the blast!
	float n = snoise(vec2(cos(ang) * 3.4 + phase * 6.3, sin(ang) * 3.4 + r * 2.4 - u * 4.5));
	float r_front = mix(0.16, 0.90, pow(max(u, 0.0001), 0.48));
	float dr = r - (r_front + (n - 0.5) * 0.09);
	float wave = exp(-dr * dr * 75.0) * smoothstep(0.06, 0.28, r) * (1.0 - smoothstep(0.42, 1.0, u));

	// 2. Crisp Diablo 4 fiery radial blast spikes whipping outward from the detonation heart!
	float s1 = snoise(vec2(cos(ang) * 7.5 + phase * 5.2, sin(ang) * 7.5 - u * 6.0));
	float s2 = snoise(vec2(cos(ang) * 14.0 - phase * 3.7, sin(ang) * 14.0 + r * 3.2 - u * 9.0));
	float spikes = pow(max(s1 * 0.55 + s2 * 0.45, 0.0001), 2.8);
	float reach = mix(0.32, 0.92, pow(max(u, 0.0001), 0.45));
	float spike_env = smoothstep(reach, reach * 0.12, r) * smoothstep(0.02, 0.22, r) * exp(-u * 5.2);
	float lances = spikes * spike_env * 2.4;

	// 3. Split-second kinetic ignition flash at core (dies within 0.06s!).
	float flash_core = exp(-r * r * mix(16.0, 7.0, u)) * exp(-u * 12.0);
	float fire_e = (flash_core * 1.15 + lances * 0.95) * power;

	float mask = clamp(max(wave * 0.92, fire_e * 0.95), 0.0, 1.0) * smoothstep(1.0, 0.82, r);
	if (mask < 0.015) {
		discard;
	}

	vec2 rdir = r > 0.001 ? (p / r) : vec2(0.0, 1.0);
	vec2 warp_uv = clamp(SCREEN_UV + rdir * (-dr * 5.0) * wave * 0.026, vec2(0.002), vec2(0.998));
	vec3 bg = texture(screen_tex, warp_uv).rgb;

	// Pure physical cobblestone heat-refraction + razor fiery blast streaks (ZERO glowing circular hoop!).
	vec3 shimmer = mix(edge_color, mid_color, 0.6) * wave * (0.04 + 0.06 * n) * (1.0 - u) * power;
	vec3 fire_rgb = mix(edge_color * 1.6, mid_color * 2.2, smoothstep(0.15, 0.65, fire_e));
	fire_rgb = mix(fire_rgb, core_color * 2.7, smoothstep(0.62, 1.15, flash_core + lances * 0.45));

	ALBEDO = bg + shimmer + fire_rgb * fire_e;
	ALPHA = clamp(mask, 0.0, 0.98);
}
