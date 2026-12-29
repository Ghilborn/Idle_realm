shader_type spatial;
// Airborne 3D pyroclastic blast shockwave & tattered flame-whip ring (CombatFx, S5-22, v6).
// Sits at mid-air impact height (NOT on the ground!) and expands violently outward with
// sharp turbulent fire arcs & white-hot leading pressure edge before dissipating cleanly.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform float w3_voxel;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.84);
uniform vec3 mid_color : source_color = vec3(1.0, 0.52, 0.08);
uniform vec3 edge_color : source_color = vec3(0.84, 0.14, 0.02);

instance uniform float power = 1.0;
instance uniform float burst_u = 0.0;   // 0..1 shockwave lifetime (~0.36s)
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

uint stir(uint n) {
	n = (n ^ 61u) ^ (n >> 16u);
	n *= 9u;
	n = n ^ (n >> 4u);
	n *= 668265261u;
	return n ^ (n >> 15u);
}

float cell(vec2 p) {
	return float(stir(uint(int(floor(p.x)) + 100000) + stir(uint(int(floor(p.y)) + 100000))) & 65535u) / 65535.0;
}

float noise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(cell(i), cell(i + vec2(1.0, 0.0)), f.x),
		mix(cell(i + vec2(0.0, 1.0)), cell(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

float fbm(vec2 p) {
	float v = noise2(p) * 0.56;
	v += noise2(p * 2.15 + vec2(4.7, 9.2)) * 0.29;
	v += noise2(p * 4.41 + vec2(13.1, 2.8)) * 0.15;
	return v;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	if (w3_voxel > 0.0) {
		float step_uv = clamp(w3_voxel * 1.5, 0.03, 0.10);
		p = floor(p / step_uv) * step_uv + step_uv * 0.5;
	}
	float r = length(p);
	if (r > 1.0) {
		discard;
	}
	float u = clamp(burst_u, 0.0, 1.0);
	float ang = atan(p.y, p.x);

	// Seamless angular turbulence for jagged supersonic flame-whip leading edge.
	vec2 polar = vec2(cos(ang) * 3.1 + phase * 6.7, sin(ang) * 3.1 + r * 3.4 - age * 6.2);
	float n = fbm(polar);
	float streaks = fbm(vec2(cos(ang) * 7.5 - sin(ang) * 2.2, sin(ang) * 7.5 + r * 6.5 - age * 9.5 + phase * 4.1));

	// Fast expanding razor-sharp shockwave front (r_front 0.16 -> 0.94), thinning rapidly as it snaps outward.
	float r_front = mix(0.16, 0.94, pow(u, 0.50));
	float thickness = mix(0.15, 0.055, u);
	float jitter = (n - 0.5) * 0.10 + (streaks - 0.5) * 0.05;
	float d = r - (r_front + jitter);

	float outer_cut = 1.0 - smoothstep(0.0, thickness * 0.36, d);
	float inner_tail = smoothstep(-thickness * 1.45, -thickness * 0.06, d);
	float ring_band = outer_cut * inner_tail;

	float rays = pow(max(streaks, 0.0), 2.1) * smoothstep(0.88, 0.12, r) * (1.0 - smoothstep(0.0, 0.50, u));
	float edge_hot = exp(-pow(d / max(thickness * 0.28, 0.012), 2.0));
	float fade = (1.0 - smoothstep(0.15, 1.0, u)) * smoothstep(1.0, 0.86, r);

	vec3 col = mix(edge_color * 1.55, mid_color * 2.10, smoothstep(0.12, 0.68, ring_band * (0.65 + 0.55 * n)));
	col = mix(col, core_color * 2.75, clamp(edge_hot * (1.0 - u * 0.65) + rays * 0.38, 0.0, 1.0));

	float intensity = (ring_band * (0.62 + 0.52 * streaks) + edge_hot * 0.72 + rays * 0.42) * fade * power;
	ALBEDO = col * intensity;
}
