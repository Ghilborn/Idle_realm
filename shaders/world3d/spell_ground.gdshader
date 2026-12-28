shader_type spatial;
// Ground mark for spells: rushing molten under-glow during flight, and charred soot scorch
// with cooling incandescent ember cracks on impact (CombatFx, S5-22).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform float w3_voxel;

uniform vec3 core_color : source_color = vec3(1.0, 0.92, 0.65);
uniform vec3 mid_color : source_color = vec3(1.0, 0.45, 0.06);
uniform vec3 edge_color : source_color = vec3(0.68, 0.10, 0.02);

instance uniform float power = 1.0;
instance uniform float mode = 0.0;        // 0 = flight under-glow, 1 = impact scorch & glowing cracks
instance uniform float age = 0.0;         // seconds since impact (for cooling embers)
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
	return noise2(p) * 0.58 + noise2(p * 2.2 + vec2(4.7, 9.2)) * 0.28 + noise2(p * 4.5 + vec2(11.3, 3.8)) * 0.14;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	if (w3_voxel > 0.0) {
		float s = clamp(w3_voxel * 1.6, 0.04, 0.14);
		p = floor(p / s) * s + s * 0.5;
	}
	float r = length(p);
	if (r >= 1.0) {
		discard;
	}
	float ang = atan(p.y, p.x);

	if (mode < 0.5) {
		// Flight ground shadow-burn / warm specular rush directly beneath the airborne bolt.
		// Elongated slightly along local Z (flight direction) with shimmering heat veins.
		vec2 q = vec2(p.x * 1.25, p.y * 0.88);
		float rq = length(q);
		float n = fbm(p * 3.8 + vec2(0.0, -age * 4.5) + phase * 5.0);
		float radial = exp(-rq * rq * 3.8) * (1.0 - smoothstep(0.65, 1.0, rq));
		float veins = smoothstep(0.35, 0.78, n);
		// Premultiplied additive glow (alpha = 0 so it brightens cobblestones without obscuring stone relief!).
		vec3 glow = mix(edge_color, mid_color * 1.55, radial) * radial * (0.28 + 0.34 * veins) * power;
		ALBEDO = glow;
		ALPHA = 0.0;
		PREMUL_ALPHA_FACTOR = 1.0;
	} else {
		// Impact mark: radial charred soot crater + cooling glowing magma cracks + expanding shock ring.
		float n1 = fbm(p * 4.2 + phase * 11.7);
		float n2 = fbm(p * 9.5 + vec2(3.1, 7.4) + phase * 5.3);
		float ragged_r = r + (n1 - 0.5) * 0.26;

		// Charred soot patch (darkens ground cleanly, fades out slowly at end of life).
		float soot = smoothstep(0.86, 0.18, ragged_r) * (0.55 + 0.45 * n1);
		float a_soot = clamp(soot * 0.74 * power, 0.0, 0.80);
		vec3 soot_col = vec3(0.025, 0.018, 0.016);

		// Radial crack network that burns hot right after impact and cools into smoldering embers.
		float crack_angle = abs(sin(ang * 5.0 + (n1 - 0.5) * 3.2 + phase * 6.283));
		float crack_web = smoothstep(0.18, 0.02, crack_angle) * smoothstep(0.82, 0.10, ragged_r);
		float cinder_pits = smoothstep(0.62, 0.80, n2) * smoothstep(0.65, 0.08, ragged_r);
		float cool = clamp(1.0 - age * 0.68, 0.0, 1.0);
		float heat = clamp((crack_web * 0.85 + cinder_pits * 0.65 + exp(-r * r * 7.5) * 0.75) * cool, 0.0, 1.0);
		vec3 ember_col = mix(edge_color * 1.6, mid_color * 2.1, smoothstep(0.15, 0.55, heat));
		ember_col = mix(ember_col, core_color * 2.5, smoothstep(0.62, 0.95, heat));

		// Fast expanding heat shockwave ring in the first 0.28s of impact.
		float ring_r = clamp(age * 3.2, 0.0, 1.1);
		float ring = smoothstep(0.12, 0.0, abs(r - ring_r)) * (1.0 - smoothstep(0.0, 0.34, age));
		vec3 ring_col = mix(mid_color, core_color, 0.55) * ring * 1.45;

		ALBEDO = soot_col * a_soot + (ember_col * heat * 1.35 + ring_col) * power;
		ALPHA = a_soot;
		PREMUL_ALPHA_FACTOR = 1.0;
	}
}
