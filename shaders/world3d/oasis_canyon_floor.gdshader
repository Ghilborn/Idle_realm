shader_type spatial;
// Corrupted Oasis Sun-Drenched Desert Canyon Floor Shader (S5-14, v22 pass 2).
// Warm golden-apricot wind-swept desert sand, natural rocky wall skirts, and intricate spidery dark wine-burgundy
// dried corruption webs broken up by drifting tongues of desert sand (ZERO smooth marinara-red oval puddles!).
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D sand_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D grain_tex : repeat_enable, filter_linear_mipmap_anisotropic;

uniform vec3 shadow_ambient = vec3(0.20, 0.118, 0.078);
uniform float sun_boost = 1.08;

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
	float b = abs(fbm4(ROT_A * p * 2.25 + vec2(3.1, -1.8)) * 2.0 - 1.0);
	return clamp(1.0 - min(a, b * 1.12) * 4.5, 0.0, 1.0);
}

float canyon_height(vec2 p, float bank, float slab, float crust, out float scree_m) {
	vec2 w = vec2(fbm4(p * 0.44 + vec2(1.7, -2.3)), fbm4(p * 0.44 + vec2(-3.1, 2.8))) - 0.5;
	float rc = (p.x * 3.4 - p.y * 2.8) + w.x * 4.8 + w.y * 3.2;
	float ripple_mask = smoothstep(0.24, 0.78, fbm4(p * 0.52 - w * 1.4));
	float ripple = (0.5 + 0.5 * sin(rc + 0.35 * sin(rc))) * ripple_mask * (1.0 - bank * 0.65) * (1.0 - slab * 0.68);
	float grit = fbm4(p * 11.8 + vec2(-2.3, 4.1));
	float slab_cracks = (1.0 - abs(gnoise(p * 3.8 + w.x * 1.8) * 2.0 - 1.0)) * slab;
	float scree = smoothstep(0.54, 0.80, fbm4(p * 5.8 + w * 2.2));
	scree_m = scree * (0.38 + 0.62 * bank);
	float crust_bump = fbm4(p * 7.5) * crust * 0.62;
	return ripple * 0.36 + grit * 0.20 + slab_cracks * 0.26 + scree_m * 0.34 + crust_bump;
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
	float contact_ao = clamp(v_col.a, 0.22, 1.0);

	vec3 s_a = texture(sand_tex, at.xz * 0.26).rgb;
	vec3 s_b = texture(sand_tex, (ROT_A * at.xz) * 0.44 + vec2(3.1, -1.7)).rgb;
	float s_mix = fbm4(at.xz * 0.55 + vec2(1.2, -2.4));
	vec3 real_sand = mix(s_a, s_b, s_mix);

	vec3 gr_a = texture(grain_tex, at.xz * 0.62).xyz;
	vec3 gr_b = texture(grain_tex, (ROT_A * at.xz) * 1.55 + vec2(-2.4, 4.1)).xyz;
	vec3 gr = gr_a * 0.58 + gr_b * 0.42;

	float macro_n = fbm4(at.xz * 0.45 + vec2(2.1, -1.7));
	float micro_n = fbm4(at.xz * 2.35 + vec2(-3.2, 1.9));
	float fine_n = fbm4(at.xz * 9.00 + vec2(1.1, 4.3));

	float slab = smoothstep(0.56, 0.78, fbm4(at.xz * 0.72 + vec2(-3.1, 2.4)) + bank * 0.22);

	// Intricate, organic dried-wine & obsidian-crimson corruption web spreading under the dead tree & crystal alcoves!
	// Broad enough to match Top-Left & Top-Right reference art, with sharp lacy sand-drifted edges (ZERO smooth round blobs!).
	vec2 w1 = vec2(fbm4(at.xz * 0.90 + vec2(4.2, -1.9)), fbm4(at.xz * 0.90 + vec2(-2.7, 3.6))) - 0.5;
	vec2 w2 = vec2(fbm4(at.xz * 2.30 + w1 * 2.3), fbm4(at.xz * 2.30 - w1 * 2.3 + vec2(1.7, -3.4))) - 0.5;
	float breakup = fbm4(at.xz * 1.70 + w1 * 2.6 + w2 * 1.00);
	float veins = ridge_veins(at.xz * 2.45 + w1 * 1.9 + w2 * 0.72);
	float fine_veins = ridge_veins(at.xz * 5.90 - w2 * 1.55);
	float blotch = fbm4(at.xz * 2.90 + w1 * 1.85);

	float core_zone = smoothstep(0.30, 0.76, corrupt_base + (breakup - 0.50) * 0.68);
	float web_reach = smoothstep(0.08, 0.44, corrupt_base + (breakup - 0.46) * 0.48) * smoothstep(0.26, 0.70, veins * 0.65 + fine_veins * 0.62);
	float sand_drift = smoothstep(0.46, 0.84, fbm4(at.xz * 1.40 - w1 * 1.5) * 0.62 + micro_n * 0.38) * 0.34;
	float crust_mask = clamp(max(core_zone * (0.68 + 0.32 * blotch), web_reach * 0.95) - sand_drift * (1.0 - corrupt_base * 0.82), 0.0, 1.0);

	float eps_h = 0.018;
	float scree_m = 0.0;
	float tmp = 0.0;
	float h0 = canyon_height(at.xz, bank, slab, crust_mask, scree_m);
	float hx = canyon_height(at.xz + vec2(eps_h, 0.0), bank, slab, crust_mask, tmp);
	float hz = canyon_height(at.xz + vec2(0.0, eps_h), bank, slab, crust_mask, tmp);
	vec2 proc_slope = vec2(h0 - hx, h0 - hz) * 26.0;

	// Warm golden-apricot sun-baked desert canyon sand (matches reference art!)
	float sand_lum = dot(real_sand, LUMA);
	vec3 sand_deep = vec3(0.46, 0.270, 0.160) * (0.80 + 0.40 * sand_lum);
	vec3 sand_warm = vec3(0.75, 0.490, 0.295) * (0.84 + 0.32 * sand_lum);
	vec3 bedrock_col = vec3(0.44, 0.265, 0.168) * (0.76 + 0.46 * gr.z);
	vec3 dusty_scree = mix(vec3(0.32, 0.195, 0.125), vec3(0.48, 0.298, 0.188), micro_n) * (0.76 + 0.48 * gr.z);

	vec3 alb = mix(sand_deep, sand_warm, smoothstep(0.18, 0.84, macro_n * 0.44 + gr.z * 0.24 + h0 * 0.38));
	alb = mix(alb, bedrock_col, slab * 0.46 * (1.0 - bank * 0.30));
	alb = mix(alb, dusty_scree, smoothstep(0.16, 0.82, bank + (micro_n - 0.5) * 0.30));
	alb = mix(alb, vec3(0.35, 0.212, 0.136) * (0.74 + 0.52 * fine_n), scree_m * 0.56);
	alb *= mix(0.82, 1.14, smoothstep(0.16, 0.84, h0)) * (0.88 + 0.24 * fine_n);

	// Rich deep wine-crimson & charred dark-burgundy corruption soil (unmistakably dark & bloody like Top-Left ref!)
	vec3 dry_wine = mix(vec3(0.095, 0.012, 0.018), vec3(0.22, 0.024, 0.030), smoothstep(0.18, 0.84, blotch * 0.48 + fine_veins * 0.52));
	vec3 obsidian_rot = vec3(0.038, 0.005, 0.010);
	vec3 corr_col = mix(dry_wine, obsidian_rot, smoothstep(0.34, 0.82, veins * 0.65 + (1.0 - gr.z) * 0.35));
	alb = mix(alb, corr_col, crust_mask * 0.94);

	alb *= mix(0.56, 1.0, contact_ao);

	vec2 dn = (gr.xy * 2.0 - 1.0) * (0.26 + 0.24 * bank + 0.32 * crust_mask) + proc_slope;
	vec3 bn = normalize(wn + vec3(dn.x, 0.0, dn.y) * 0.52);

	vec2 g_uv = (at.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.07), g_uv) * smoothstep(vec2(0.99), vec2(0.93), g_uv);
	float in_g = ge.x * ge.y;
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 grid_lit = (l0 * (0.45 + 0.55 * max(bn.y, 0.0))) / (1.0 + dot(l0, LUMA) * 0.82);

	float bank_ao = mix(1.0, 0.76, smoothstep(0.25, 0.95, bank));
	vec3 amb = shadow_ambient * bank_ao * mix(0.60, 1.0, contact_ao) * (0.76 + 0.34 * max(bn.y, 0.0));

	float far_sy = ((at.x - 13.0) + (at.z - 13.0)) * 0.70710678;
	float dust_haze = 1.0 - smoothstep(-16.5, -8.5, far_sy);
	vec3 haze_col = vec3(0.46, 0.28, 0.175);

	ALBEDO = alb * (1.0 - dust_haze * 0.24);
	ROUGHNESS = 0.90;
	SPECULAR = 0.05;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = mix(alb * (amb + grid_lit * 0.18), haze_col, dust_haze * 0.24);
}

void light() {
	float ndl = max(dot(NORMAL, LIGHT), 0.0);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * sun_boost / PI;
}
