shader_type spatial;
// AAA Sun-Slashed Terracotta Sandstone Canyon Floor & Organic Dried-Blood Corruption Shader (S5-14, R3/v9).
// ZERO polka-dot bubbles! Silky C2 directional wind-rippled golden-terracotta desert sand, exposed cracked sandstone
// bedrock slabs, jagged rocky scree aprons, spidery heavily-warped dried-blood corruption webs & baked contact-AO!
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D grain_tex : repeat_enable, filter_linear_mipmap_anisotropic;

uniform vec3 shadow_ambient = vec3(0.145, 0.086, 0.060);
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
	float b = abs(fbm4(ROT_A * p * 2.12 + vec2(3.1, -1.8)) * 2.0 - 1.0);
	return clamp(1.0 - min(a, b * 1.15) * 3.7, 0.0, 1.0);
}

// Pure silky desert wind-ripples + cracked sandstone bedrock + irregular rocky scree (ZERO round bubbles!)
float sand_height(vec2 p, float bank, float slab, float crust, out float scree_m) {
	float warp = fbm4(p * 0.72) * 2.4;
	float rc = p.x * 5.8 - p.y * 3.9 + warp;
	float ripple = (0.5 + 0.5 * sin(rc + 0.45 * sin(rc))) * (1.0 - bank * 0.58) * (1.0 - slab * 0.70);
	float grit = fbm4(p * 12.8 + vec2(-2.3, 4.1));
	float slab_cracks = (1.0 - abs(gnoise(p * 4.4 + warp * 0.4) * 2.0 - 1.0)) * slab;
	float scree = smoothstep(0.64, 0.86, fbm4(p * 6.4 + vec2(warp * 0.55)));
	scree_m = scree * (0.30 + 0.70 * bank);
	float crust_bump = fbm4(p * 7.2) * crust * 0.54;
	return ripple * 0.38 + grit * 0.18 + slab_cracks * 0.24 + scree_m * 0.28 + crust_bump;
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
	float corrupt_base = clamp(v_col.g, 0.0, 1.0);
	float contact_ao = clamp(v_col.a, 0.18, 1.0);

	vec3 gr_a = texture(grain_tex, at.xz * 0.80).xyz;
	vec3 gr_b = texture(grain_tex, (ROT_A * at.xz) * 1.75 + vec2(-2.4, 4.1)).xyz;
	vec3 gr = gr_a * 0.58 + gr_b * 0.42;

	float macro_n = fbm4(at.xz * 0.65 + vec2(2.1, -1.7));
	float micro_n = fbm4(at.xz * 2.95 + vec2(-3.2, 1.9));
	float fine_n = fbm4(at.xz * 9.80 + vec2(1.1, 4.3));

	float slab = smoothstep(0.56, 0.78, fbm4(at.xz * 0.92 + vec2(-3.1, 2.4)) + bank * 0.22);

	vec2 w1 = vec2(fbm4(at.xz * 0.95 + vec2(4.2, -1.9)), fbm4(at.xz * 0.95 + vec2(-2.7, 3.6))) - 0.5;
	vec2 w2 = vec2(fbm4(at.xz * 2.25 + w1 * 2.1), fbm4(at.xz * 2.25 - w1 * 2.1 + vec2(1.7, -3.4))) - 0.5;
	float corrupt = clamp(corrupt_base + (fbm4(at.xz * 1.15 + w1 * 2.4) - 0.52) * 0.62, 0.0, 1.0);
	float veins = ridge_veins(at.xz * 2.45 + w1 * 1.85 + w2 * 0.65);
	float fine_veins = ridge_veins(at.xz * 5.60 - w2 * 1.45);
	float blotch = fbm4(at.xz * 2.35 + w1 * 1.65);

	float stain_core = smoothstep(0.38, 0.78, corrupt + (blotch - 0.5) * 0.36);
	float vein_reach = smoothstep(0.10, 0.46, corrupt_base + (blotch - 0.48) * 0.35) * smoothstep(0.28, 0.72, veins * 0.72 + fine_veins * 0.56);
	float crust_mask = clamp(max(stain_core * (0.72 + 0.28 * blotch), vein_reach * 0.96), 0.0, 1.0);

	// Pure crisp wind-rippled golden-ochre terracotta desert sand + cracked sandstone bedrock + rocky scree!
	float eps_h = 0.016;
	float scree_m = 0.0;
	float tmp = 0.0;
	float h0 = sand_height(at.xz, bank, slab, crust_mask, scree_m);
	float hx = sand_height(at.xz + vec2(eps_h, 0.0), bank, slab, crust_mask, tmp);
	float hz = sand_height(at.xz + vec2(0.0, eps_h), bank, slab, crust_mask, tmp);
	vec2 proc_slope = vec2(h0 - hx, h0 - hz) * 26.5;

	// Richer warm golden-ochre terracotta sand (matches Corrupted Oasis reference — ZERO pale chalky cream!).
	vec3 sand_deep = vec3(0.35, 0.195, 0.112);
	vec3 sand_warm = vec3(0.55, 0.320, 0.180);
	vec3 bedrock_col = vec3(0.32, 0.175, 0.104) * (0.76 + 0.48 * gr.z);
	vec3 dusty_scree = mix(vec3(0.22, 0.125, 0.080), vec3(0.35, 0.198, 0.116), micro_n) * (0.74 + 0.52 * gr.z);

	vec3 alb = mix(sand_deep, sand_warm, smoothstep(0.18, 0.82, macro_n * 0.44 + gr.z * 0.24 + h0 * 0.38));
	alb = mix(alb, bedrock_col, slab * 0.52 * (1.0 - bank * 0.35));
	alb = mix(alb, dusty_scree, smoothstep(0.14, 0.78, bank + (micro_n - 0.5) * 0.26));
	alb = mix(alb, vec3(0.25, 0.142, 0.088) * (0.72 + 0.56 * fine_n), scree_m * 0.62);
	alb *= mix(0.74, 1.16, smoothstep(0.16, 0.84, h0)) * (0.86 + 0.28 * fine_n);

	// Rich deep wine-maroon dried-blood corruption crust & gnarled dark-scab root veins!
	vec3 dried_blood = mix(vec3(0.10, 0.010, 0.016), vec3(0.24, 0.020, 0.028), smoothstep(0.22, 0.84, blotch * 0.55 + fine_veins * 0.45));
	vec3 dark_clot = vec3(0.040, 0.005, 0.010);
	vec3 corr_col = mix(dried_blood, dark_clot, smoothstep(0.42, 0.86, veins * 0.64 + (1.0 - gr.z) * 0.42));
	alb = mix(alb, corr_col, crust_mask * 0.94);

	alb *= mix(0.44, 1.0, contact_ao);

	vec2 dn = (gr.xy * 2.0 - 1.0) * (0.34 + 0.30 * bank + 0.34 * crust_mask) + proc_slope;
	vec3 bn = normalize(wn + vec3(dn.x, 0.0, dn.y) * 0.58);

	vec2 g_uv = (at.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.07), g_uv) * smoothstep(vec2(0.99), vec2(0.93), g_uv);
	float in_g = ge.x * ge.y;
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 grid_lit = (l0 * (0.45 + 0.55 * max(bn.y, 0.0))) / (1.0 + dot(l0, LUMA) * 0.85);

	float heart_pulse = 0.74 + 0.26 * sin(TIME * 1.65 + at.x * 0.7 + at.z * 0.5);
	vec3 vein_glow = vec3(0.32, 0.014, 0.022) * smoothstep(0.64, 0.96, corrupt_base) * smoothstep(0.50, 0.88, veins) * heart_pulse * 0.40;

	float bank_ao = mix(1.0, 0.64, smoothstep(0.25, 0.95, bank));
	vec3 amb = shadow_ambient * bank_ao * contact_ao * (0.68 + 0.42 * max(bn.y, 0.0));

	ALBEDO = alb;
	ROUGHNESS = mix(0.88, 0.34, crust_mask * 0.64);
	SPECULAR = mix(0.06, 0.34, crust_mask * 0.62);
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = alb * (amb + grid_lit * 0.20) + vein_glow;
}

void light() {
	float ndl = max(dot(NORMAL, LIGHT), 0.0);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * sun_boost / PI;
}
