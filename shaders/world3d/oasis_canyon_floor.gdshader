shader_type spatial;
// AAA Sun-Slashed Terracotta Sandstone Canyon Floor & Dried-Blood Crimson Corruption Shader (S5-14, v10).
// True C2 Quintic 2D Gradient Perlin Noise (100% ZERO grid dashes!), silky windswept desert sand ripples,
// natural gravel scree, and deep wine-maroon dried-blood corruption crusts & sprawling capillary root-veins!
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D grain_tex : repeat_enable, filter_linear_mipmap_anisotropic;

uniform vec3 shadow_ambient = vec3(0.155, 0.078, 0.052);
uniform float sun_boost = 0.96;

const vec3 LUMA = vec3(0.30, 0.59, 0.11);
const mat2 ROT_A = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));

varying vec3 world_pos;
varying vec3 world_nrm;
varying vec4 v_col;

vec2 grad2(vec2 p) {
	p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)));
	float a = fract(sin(p.x + p.y) * 43758.5453) * 6.2831853;
	return vec2(cos(a), sin(a));
}

// True C2 Quintic 2D Gradient Noise (ZERO grid dashes or axis-aligned artifacts!)
float gnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	float a = dot(grad2(i + vec2(0.0, 0.0)), f - vec2(0.0, 0.0));
	float b = dot(grad2(i + vec2(1.0, 0.0)), f - vec2(1.0, 0.0));
	float c = dot(grad2(i + vec2(0.0, 1.0)), f - vec2(0.0, 1.0));
	float d = dot(grad2(i + vec2(1.0, 1.0)), f - vec2(1.0, 1.0));
	return mix(mix(a, b, u.x), mix(c, d, u.x), u.y) * 0.5 + 0.5;
}

float fbm4(vec2 p) {
	float s = 0.0;
	float a = 0.50;
	for (int i = 0; i < 4; i++) {
		s += a * gnoise(p);
		p = ROT_A * p * 2.04 + vec2(2.7, -1.5);
		a *= 0.50;
	}
	return s;
}

float ridge_veins(vec2 p) {
	float a = abs(fbm4(p) * 2.0 - 1.0);
	float b = abs(fbm4(ROT_A * p * 2.08 + vec2(3.1, -1.8)) * 2.0 - 1.0);
	return clamp(1.0 - min(a, b * 1.15) * 3.5, 0.0, 1.0);
}

float sand_height(vec2 p, float bank, float crust) {
	// Silky continuous wind-swept desert sand ripples + smooth C2 mineral grit + rounded gravel + crusty corruption!
	float warp = fbm4(p * 0.72) * 2.4;
	float rc = p.x * 5.2 - p.y * 3.6 + warp;
	float ripple = (0.5 + 0.5 * sin(rc + 0.42 * sin(rc))) * (1.0 - bank * 0.62);
	float grit = fbm4(p * 11.2 + vec2(-2.3, 4.1));
	float pebbles = smoothstep(0.68, 0.87, gnoise(p * 7.2 + vec2(3.1, -1.4))) * (0.28 + 0.72 * bank);
	float crust_bump = fbm4(p * 6.5) * crust * 0.50;
	return ripple * 0.38 + grit * 0.18 + pebbles * 0.26 + crust_bump;
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_col = COLOR;
}

void fragment() {
	vec3 at = world_pos;
	vec3 wn = normalize(world_nrm);
	if (wn.y < 0.0) {
		wn = -wn;
	}

	float bank = clamp(v_col.r, 0.0, 1.0);
	float corrupt = clamp(v_col.g, 0.0, 1.0);

	vec3 gr_a = texture(grain_tex, at.xz * 0.75).xyz;
	vec3 gr_b = texture(grain_tex, (ROT_A * at.xz) * 1.65 + vec2(-2.4, 4.1)).xyz;
	vec3 gr = gr_a * 0.60 + gr_b * 0.40;

	float macro_n = fbm4(at.xz * 0.62 + vec2(2.1, -1.7));
	float micro_n = fbm4(at.xz * 2.85 + vec2(-3.2, 1.9));
	float fine_n = fbm4(at.xz * 9.00 + vec2(1.1, 4.3));

	// Razor-sharp deep wine-maroon dried-blood corruption crusts & sprawling spidery capillary veins!
	vec2 c_warp = vec2(fbm4(at.xz * 1.55 + vec2(4.2, -1.9)), fbm4(at.xz * 1.55 + vec2(-2.7, 3.6))) - 0.5;
	float veins = ridge_veins(at.xz * 2.40 + c_warp * 1.55);
	float fine_veins = ridge_veins(at.xz * 5.25 - c_warp * 1.30);
	float blotch = fbm4(at.xz * 2.15 + c_warp * 1.35);

	float stain_core = smoothstep(0.26, 0.68, corrupt + (blotch - 0.5) * 0.34);
	float vein_reach = smoothstep(0.08, 0.40, corrupt) * smoothstep(0.30, 0.70, veins * 0.72 + fine_veins * 0.54);
	float crust_mask = clamp(max(stain_core * (0.74 + 0.26 * blotch), vein_reach * 0.96), 0.0, 1.0);

	float eps_h = 0.018;
	float h0 = sand_height(at.xz, bank, crust_mask);
	float hx = sand_height(at.xz + vec2(eps_h, 0.0), bank, crust_mask);
	float hz = sand_height(at.xz + vec2(0.0, eps_h), bank, crust_mask);
	vec2 proc_slope = vec2(h0 - hx, h0 - hz) * 18.0;

	vec3 sand_deep = vec3(0.44, 0.235, 0.130);
	vec3 sand_warm = vec3(0.63, 0.365, 0.195);
	vec3 dusty_scree = mix(vec3(0.28, 0.145, 0.086), vec3(0.40, 0.215, 0.120), micro_n) * (0.76 + 0.48 * gr.z);
	vec3 alb = mix(sand_deep, sand_warm, smoothstep(0.20, 0.80, macro_n * 0.48 + gr.z * 0.26 + h0 * 0.32));
	alb = mix(alb, dusty_scree, smoothstep(0.16, 0.80, bank + (micro_n - 0.5) * 0.24));

	float pebble = smoothstep(0.71, 0.87, gnoise(at.xz * 7.2 + vec2(3.1, -1.4)));
	alb = mix(alb, vec3(0.28, 0.155, 0.095) * (0.74 + 0.52 * fine_n), pebble * (0.40 + 0.42 * bank));
	alb *= mix(0.78, 1.14, smoothstep(0.20, 0.82, h0)) * (0.88 + 0.24 * fine_n);

	// Rich DEEP wine-maroon dried-blood stain (stays dark dried-blood even in full golden sunlight — NEVER bright orange!).
	vec3 dried_blood = mix(vec3(0.11, 0.010, 0.016), vec3(0.25, 0.022, 0.032), smoothstep(0.22, 0.84, blotch * 0.55 + fine_veins * 0.45));
	vec3 dark_clot = vec3(0.045, 0.005, 0.010);
	vec3 corr_col = mix(dried_blood, dark_clot, smoothstep(0.44, 0.86, veins * 0.62 + (1.0 - gr.z) * 0.45));
	alb = mix(alb, corr_col, crust_mask * 0.95);

	vec2 dn = (gr.xy * 2.0 - 1.0) * (0.34 + 0.28 * bank + 0.30 * crust_mask) + proc_slope;
	vec3 bn = normalize(wn + vec3(dn.x, 0.0, dn.y) * 0.54);

	vec2 g_uv = (at.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.07), g_uv) * smoothstep(vec2(0.99), vec2(0.93), g_uv);
	float in_g = ge.x * ge.y;
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 grid_lit = (l0 * (0.45 + 0.55 * max(bn.y, 0.0))) / (1.0 + dot(l0, LUMA) * 0.85);

	float heart_pulse = 0.74 + 0.26 * sin(TIME * 1.65 + at.x * 0.7 + at.z * 0.5);
	vec3 vein_glow = vec3(0.32, 0.014, 0.024) * smoothstep(0.64, 0.96, corrupt) * smoothstep(0.52, 0.88, veins) * heart_pulse * 0.40;

	float bank_ao = mix(1.0, 0.64, smoothstep(0.25, 0.95, bank));
	vec3 amb = shadow_ambient * bank_ao * (0.68 + 0.42 * max(bn.y, 0.0));

	ALBEDO = alb;
	ROUGHNESS = mix(0.88, 0.50, crust_mask * 0.52);
	SPECULAR = mix(0.06, 0.24, crust_mask * 0.50);
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = alb * (amb + grid_lit * 0.20) + vein_glow;
}

void light() {
	float ndl = max(dot(NORMAL, LIGHT), 0.0);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * sun_boost / PI;
}
