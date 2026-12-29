shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 screen-space heat-refraction shockwave & split-second kinetic flash (S5-22, v9).
// Physically warps the real cobblestones, walls & torchlight behind the expanding air-pressure shockwave
// via hint_screen_texture over 0.19s + razor-brief asymmetric ignition star-flash at frame 0 (ZERO cartoon ring!).
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.84);
uniform vec3 mid_color : source_color = vec3(1.0, 0.48, 0.06);
uniform vec3 edge_color : source_color = vec3(0.82, 0.12, 0.02);

instance uniform float power = 1.0;
instance uniform float burst_u = 0.0;   // 0..1 fast shockwave lifetime (~0.19s)
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

void vertex() {
	vec4 view_pos = VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0);
	float sc = length(MODEL_MATRIX[0].xyz);
	view_pos.xy += VERTEX.xy * sc;
	POSITION = PROJECTION_MATRIX * view_pos;
	VERTEX = view_pos.xyz;
}

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float n2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), u.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), u.x), u.y);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r > 1.0) {
		discard;
	}
	float u = clamp(burst_u, 0.0, 1.0);
	float ang = atan(p.y, p.x);

	// 1. Expanding physical air-pressure refraction shell (warps cobblestones behind the blast wave!).
	float n = n2(vec2(cos(ang) * 4.5 + phase * 7.3, sin(ang) * 4.5 + r * 3.0 - u * 5.0));
	float r_front = mix(0.14, 0.86, pow(max(u, 0.0001), 0.52));
	float dr = r - (r_front + (n - 0.5) * 0.075);
	float wave = exp(-dr * dr * 85.0) * smoothstep(0.05, 0.25, r) * (1.0 - smoothstep(0.45, 1.0, u));

	// 2. Split-second kinetic ignition star-flash right at frame 0..2 (dies within 0.07s!).
	float spikes = n2(vec2(cos(ang) * 11.0 + phase * 5.1, sin(ang) * 11.0 + r * 2.4));
	float flash_core = exp(-r * r * mix(14.0, 6.0, u)) * exp(-u * 11.0);
	float rays = pow(max(spikes, 0.0001), 3.2) * exp(-r * 3.8) * exp(-u * 8.5);
	float flash = (flash_core * 1.05 + rays * 0.55) * power;

	float mask = clamp(max(wave * 0.92, flash * 0.95), 0.0, 1.0) * smoothstep(1.0, 0.84, r);
	if (mask < 0.015) {
		discard;
	}

	// Screen-space radial lens warp along the expanding shockwave front!
	vec2 rdir = r > 0.001 ? (p / r) : vec2(0.0, 1.0);
	vec2 warp_uv = clamp(SCREEN_UV + rdir * (-dr * 4.5) * wave * 0.024, vec2(0.002), vec2(0.998));
	vec3 bg = texture(screen_tex, warp_uv).rgb;

	// Subtle warm atmospheric heat-shimmer sheen on the refracted shockwave crest + blazing kinetic flash!
	vec3 shimmer = mix(edge_color, mid_color, 0.65) * wave * (0.28 + 0.35 * n) * (1.0 - u) * power;
	vec3 flash_rgb = mix(mid_color * 1.8, core_color * 2.8, clamp(flash_core * 1.4, 0.0, 1.0)) * flash;

	ALBEDO = bg + shimmer + flash_rgb;
	ALPHA = clamp(mask, 0.0, 0.98);
}
