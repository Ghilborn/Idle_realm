shader_type spatial;
// Glossy black bog pool & oily green slime water shader (S5-13, BogOasis3D).
// Nearly pitch-black mirror-still water with sharp emerald LightGrid reflection streaks,
// oily iridescent slime rims, subtle drifting duckweed/slime patches, and slow rising gas bubbles.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform vec3 deep_color : source_color = vec3(0.008, 0.016, 0.012);
uniform vec3 slime_color : source_color = vec3(0.14, 0.42, 0.14);
uniform vec3 glow_color : source_color = vec3(0.24, 0.96, 0.36);
uniform float slime_amount = 0.42;

varying vec3 world_pos;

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
	float v = n2(p) * 0.56;
	v += n2(p * 2.13 + vec2(7.1, 4.3)) * 0.29;
	v += n2(p * 4.37 + vec2(15.2, 9.8)) * 0.15;
	return v;
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	vec3 at = world_pos;
	if (w3_voxel > 0.0) {
		at.xz = floor(at.xz / w3_voxel) * w3_voxel + w3_voxel * 0.5;
	}
	float r = length(p);
	float edge_n = fbm(at.xz * 1.15 + vec2(3.2, 7.1));
	float mask = 1.0 - smoothstep(0.68, 0.98, r + (edge_n - 0.5) * 0.34);
	if (mask < 0.015) {
		discard;
	}

	// Slow creeping slime swirls & oily sheen.
	float t = TIME * 0.35;
	float swirl = fbm(at.xz * 1.6 + vec2(t * 0.45, -t * 0.32));
	float swirl2 = fbm(at.xz * 3.4 - vec2(t * 0.28, t * 0.52) + swirl * 1.2);
	float shore = smoothstep(0.45, 0.92, r + (edge_n - 0.5) * 0.26);

	// Slow rising swamp gas bubble rings popping across the dark mirror (organic jitter, zero grid!).
	vec2 bq = at.xz * 0.92 + vec2(swirl * 0.45, -swirl2 * 0.45);
	vec2 bc = floor(bq);
	vec2 bf = fract(bq) - 0.5;
	float bseed = h21(bc);
	float b_age = fract(TIME * (0.24 + 0.16 * bseed) + bseed * 7.3);
	float b_on = step(0.62, bseed);
	float bd = length(bf - (vec2(h21(bc + 3.1), h21(bc + 9.7)) - 0.5) * 0.36);
	float b_ring = smoothstep(0.032, 0.0, abs(bd - (0.03 + b_age * 0.24))) * (1.0 - b_age) * b_on;
	float b_pop = exp(-bd * bd * 520.0) * smoothstep(0.16, 0.0, b_age) * b_on;

	// Pitch-black glossy bog water with narrow liquid-emerald reflection streaks (NEVER pale milky green!).
	vec2 rip = vec2(sin(at.x * 5.2 + TIME * 1.8) * 0.04, cos(at.z * 5.8 - TIME * 1.5) * 0.04);
	vec2 g_uv = (at.xz + rip - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 g_uv_far = (at.xz + rip * 2.0 - vec2(0.50, 0.50) - w3_grid_rect.xy) * w3_grid_rect.z;
	float in_g = step(0.0, g_uv.x) * step(g_uv.x, 1.0) * step(0.0, g_uv.y) * step(g_uv.y, 1.0);
	vec3 lamp0 = texture(w3_grid, clamp(g_uv, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_g;
	vec3 lamp1 = texture(w3_grid, clamp(g_uv_far, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_g;
	vec3 refl = lamp0 * 0.30 + lamp1 * 0.70;
	float r_lum = dot(refl, vec3(0.30, 0.55, 0.15));
	// Concentrate specular streaks sharply along fine dark water ripples so 75%+ of the pool stays obsidian-black!
	float ripple_glint = pow(0.5 + 0.5 * sin(at.x * 13.0 - at.z * 11.0 + TIME * 2.2 + swirl * 6.5), 3.2);
	float pool_dark = smoothstep(0.18, 0.85, r_lum);
	vec3 mirror_streak = (refl / (1.0 + r_lum * 2.4)) * (0.045 + 0.30 * ripple_glint * pool_dark);

	// Sparse slimy green scum clinging ONLY to outer pool margins.
	float scum = smoothstep(0.64, 0.86, swirl2 * (0.45 + 0.75 * shore)) * slime_amount * smoothstep(0.25, 0.82, shore);
	vec3 oil = vec3(0.005, 0.022, 0.015) * smoothstep(0.52, 0.82, swirl) * shore;

	vec3 col = vec3(0.002, 0.005, 0.004) + oil;
	col += mirror_streak * (1.0 - scum * 0.88);
	vec3 lamp_soft = lamp0 / (1.0 + dot(lamp0, vec3(0.30, 0.55, 0.15)) * 2.2);
	col = mix(col, slime_color * (0.16 + lamp_soft * 0.35) + glow_color * (0.06 * smoothstep(0.74, 0.94, swirl2)), scum);
	col += (glow_color * 0.24 + lamp_soft * 0.35) * (b_ring * 0.45 + b_pop * 0.75);

	ALBEDO = col;
	ALPHA = clamp(mask * 0.97, 0.0, 1.0);
}
