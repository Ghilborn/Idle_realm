shader_type spatial;
// Coloured magical brazier/cauldron witchfire shader for Swamp Cave (green) & Corrupted Oasis (crimson/violet).
// Works directly on Fx3D.make("fire", ...) nodes and responds to Fx3D.shine() (`power` instance uniform).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(0.88, 1.0, 0.80);
uniform vec3 mid_color : source_color = vec3(0.22, 0.98, 0.36);
uniform vec3 edge_color : source_color = vec3(0.05, 0.45, 0.16);

instance uniform float power = 1.0;
instance uniform float phase = 0.0;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float n2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x),
		mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

float fbm(vec2 p) {
	return n2(p) * 0.56 + n2(p * 2.15 + vec2(4.7, 9.1)) * 0.29 + n2(p * 4.35 + vec2(11.3, 3.7)) * 0.15;
}

void fragment() {
	vec2 uv = UV;
	float y = 1.0 - uv.y;  // 0 at base, 1 at top tip
	float x = uv.x * 2.0 - 1.0;
	float t = TIME * 4.6 + phase * 13.7;

	float sway = sin(y * 5.5 - t * 1.4) * 0.22 * y * y;
	float n = fbm(vec2((x + sway) * 2.8, y * 4.2 - t * 1.1));
	float n2v = fbm(vec2((x - sway) * 5.2 + 3.1, y * 7.5 - t * 1.7));

	// Tapered flame silhouette with licking turbulent tongues tearing off the top.
	float half_w = mix(0.62, 0.08, pow(y, 0.85)) * (0.78 + 0.44 * n);
	float body = smoothstep(half_w + 0.14, half_w * 0.22, abs(x + sway) + (n2v - 0.5) * 0.26);
	float base_cut = smoothstep(0.0, 0.14, y) * smoothstep(1.0, 0.32, y + (n - 0.5) * 0.38);
	float a = clamp(body * base_cut * (0.75 + 0.35 * n2v), 0.0, 0.96);

	float heat = clamp((1.0 - y * 1.05) * 0.85 + n * 0.45 - abs(x + sway) * 0.55, 0.0, 1.0);
	vec3 col = mix(edge_color * 1.45, mid_color * 2.25, smoothstep(0.18, 0.56, heat));
	col = mix(col, core_color * 3.15, smoothstep(0.64, 0.92, heat));

	float pwr = clamp(power, 0.0, 2.2);
	ALBEDO = col * a * pwr;
	ALPHA = a * min(pwr, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
