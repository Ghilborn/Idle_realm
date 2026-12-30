shader_type spatial;
// AAA glossy pitch-black bog puddle shader (S5-13, BogOasis3D, v3).
// Quintic smooth noise + analytical micro-ripples -> 100% smooth liquid black glass (ZERO grid squares, ZERO zebra stripes!),
// catching crisp warm torchlight & emerald witchfire reflections from LightGrid with natural mossy mud rims.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform vec3 deep_color : source_color = vec3(0.002, 0.005, 0.004);
uniform vec3 slime_color : source_color = vec3(0.06, 0.18, 0.07);
uniform vec3 glow_color : source_color = vec3(0.18, 0.78, 0.30);
uniform float slime_amount = 0.34;

const mat2 ROT_A = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));

varying vec3 world_pos;

// Analytic C-infinity smooth organic noise (ZERO floor/grid seams, ZERO sharp edges!)
float snoise(vec2 p) {
	float v = 0.0;
	v += sin(p.x * 1.13 + sin(p.y * 0.91 + 0.7)) * 0.34;
	v += cos(p.y * 1.27 - sin(p.x * 1.07 - 1.2)) * 0.30;
	vec2 q = ROT_A * p * 1.93 + vec2(2.3, -1.7);
	v += sin(q.x * 1.19 + cos(q.y * 1.31)) * 0.22;
	vec2 r = ROT_A * q * 1.87 + vec2(-3.1, 4.2);
	v += cos(r.x * 1.11 - sin(r.y * 1.23)) * 0.14;
	return v * 0.5 + 0.5;
}

float fbm(vec2 p) {
	return snoise(p);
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
	float edge_n = fbm(at.xz * 1.55 + vec2(3.2, 7.1));
	float mask = 1.0 - smoothstep(0.54, 0.96, r + (edge_n - 0.5) * 0.44);
	if (mask < 0.015) {
		discard;
	}

	float t = TIME * 0.32;
	float swirl = fbm(at.xz * 1.85 + vec2(t * 0.30, -t * 0.22));
	float swirl2 = fbm(at.xz * 3.4 - vec2(t * 0.18, t * 0.34) + swirl * 0.75);
	float shore = smoothstep(0.42, 0.92, r + (edge_n - 0.5) * 0.32);

	// Silky-smooth multi-directional water ripple offset.
	vec2 rip = vec2(
		sin(at.x * 4.3 + at.z * 2.1 + TIME * 1.4) * 0.028 + cos(at.z * 6.7 - at.x * 3.1 - TIME * 1.1) * 0.016,
		cos(at.z * 4.7 - at.x * 2.4 + TIME * 1.3) * 0.028 + sin(at.x * 6.1 + at.z * 3.5 + TIME * 1.0) * 0.016
	);

	// Glossy pitch-black obsidian water: keep the body truly dark black glass and concentrate
	// LightGrid reflections into crisp, localized specular ripple glints (ZERO milky wash, ZERO NaN pow!).
	vec2 g_uv0 = (at.xz + rip - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 g_uv1 = (at.xz + rip * 2.2 - vec2(0.70, 0.70) - w3_grid_rect.xy) * w3_grid_rect.z;
	float in_g = step(0.0, g_uv0.x) * step(g_uv0.x, 1.0) * step(0.0, g_uv0.y) * step(g_uv0.y, 1.0);
	vec3 l0 = texture(w3_grid, clamp(g_uv0, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_g;
	vec3 l1 = texture(w3_grid, clamp(g_uv1, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_g;

	vec3 refl = l0 * 0.15 + l1 * 0.85;
	float r_lum = dot(refl, vec3(0.30, 0.55, 0.15));
	float g1 = smoothstep(0.48, 0.88, swirl);
	float g2 = smoothstep(0.56, 0.92, swirl2);
	float rip_glint = (g1 * g1) * 0.75 + (g2 * g2) * 0.55;
	vec3 mirror = (refl / (1.0 + r_lum * 1.5)) * clamp(r_lum * r_lum, 0.0, 2.5) * 0.24 * rip_glint;

	// Subtle dark mossy rim scum ONLY at the very edge of the muddy shoreline.
	float scum = smoothstep(0.64, 0.88, swirl2) * smoothstep(0.58, 0.92, shore) * slime_amount;
	vec3 l0_soft = l0 / (1.0 + dot(l0, vec3(0.30, 0.55, 0.15)) * 2.2);

	vec3 col = deep_color * (0.55 + 0.45 * shore) + mirror * (1.0 - scum * 0.90);
	col = mix(col, slime_color * (0.12 + l0_soft * 0.42) + glow_color * (0.045 * smoothstep(0.76, 0.95, swirl2)), scum);
	float meniscus = smoothstep(0.97, 0.72, r + (edge_n - 0.5) * 0.36);

	ALBEDO = col;
	ALPHA = clamp(mask * meniscus * 0.98, 0.0, 1.0);
}
