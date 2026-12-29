shader_type spatial;
// Ground-Up Corrupted Oasis Wide Open Desert Canyon Floor Shader (S5-14, v21).
// Matched directly to the Corrupted Oasis reference art:
// - Wide, flat, sun-baked dusty apricot-terracotta desert sand & packed canyon dirt
// - Subtle directional wind-blown sand ripples, embedded rocky grit & soft baked contact-AO
// - Matte, dusty deep wine-burgundy corruption stains dusted with golden desert sand (ZERO glossy red slime!)
// - Warm luminous desert bounce light in shadows + soft golden atmospheric dust veil at upper canyon pass!
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D grain_tex : repeat_enable, filter_linear_mipmap_anisotropic;

uniform vec3 shadow_ambient = vec3(0.22, 0.138, 0.098);
uniform float sun_boost = 0.98;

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
	float b = abs(fbm4(ROT_A * p * 2.18 + vec2(3.1, -1.8)) * 2.0 - 1.0);
	return clamp(1.0 - min(a, b * 1.15) * 3.8, 0.0, 1.0);
}

float canyon_height(vec2 p, float bank, float slab, float crust, out float scree_m) {
	// Heavily domain-warped organic desert wind-ripples & multi-scale rocky gravel (ZERO repetitive straight stripes!)
	vec2 w = vec2(fbm4(p * 0.42 + vec2(1.7, -2.3)), fbm4(p * 0.42 + vec2(-3.1, 2.8))) - 0.5;
	float rc = (p.x * 3.8 - p.y * 2.9) + w.x * 5.2 + w.y * 3.6;
	float ripple_mask = smoothstep(0.28, 0.78, fbm4(p * 0.58 - w * 1.4));
	float ripple = (0.5 + 0.5 * sin(rc + 0.40 * sin(rc))) * ripple_mask * (1.0 - bank * 0.65) * (1.0 - slab * 0.68);
	float grit = fbm4(p * 12.2 + vec2(-2.3, 4.1));
	float slab_cracks = (1.0 - abs(gnoise(p * 4.2 + w.x * 1.8) * 2.0 - 1.0)) * slab;
	float scree = smoothstep(0.56, 0.82, fbm4(p * 6.2 + w * 2.4));
	scree_m = scree * (0.36 + 0.64 * bank);
	float crust_bump = fbm4(p * 6.8) * crust * 0.46;
	return ripple * 0.30 + grit * 0.22 + slab_cracks * 0.24 + scree_m * 0.32 + crust_bump;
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

	vec3 gr_a = texture(grain_tex, at.xz * 0.68).xyz;
	vec3 gr_b = texture(grain_tex, (ROT_A * at.xz) * 1.60 + vec2(-2.4, 4.1)).xyz;
	vec3 gr = gr_a * 0.58 + gr_b * 0.42;

	float macro_n = fbm4(at.xz * 0.48 + vec2(2.1, -1.7));
	float micro_n = fbm4(at.xz * 2.40 + vec2(-3.2, 1.9));
	float fine_n = fbm4(at.xz * 9.20 + vec2(1.1, 4.3));

	float slab = smoothstep(0.54, 0.76, fbm4(at.xz * 0.78 + vec2(-3.1, 2.4)) + bank * 0.20);

	// Heavily domain-warped dusty dry-blood stain & spidery desiccated soil veins (MATTE, dusty, sand-blown!)
	vec2 w1 = vec2(fbm4(at.xz * 0.78 + vec2(4.2, -1.9)), fbm4(at.xz * 0.78 + vec2(-2.7, 3.6))) - 0.5;
	vec2 w2 = vec2(fbm4(at.xz * 1.95 + w1 * 2.0), fbm4(at.xz * 1.95 - w1 * 2.0 + vec2(1.7, -3.4))) - 0.5;
	float corrupt = clamp(corrupt_base + (fbm4(at.xz * 0.95 + w1 * 2.3) - 0.52) * 0.58, 0.0, 1.0);
	float veins = ridge_veins(at.xz * 2.15 + w1 * 1.75 + w2 * 0.60);
	float fine_veins = ridge_veins(at.xz * 5.20 - w2 * 1.35);
	float blotch = fbm4(at.xz * 2.10 + w1 * 1.55);

	float stain_core = smoothstep(0.36, 0.78, corrupt + (blotch - 0.5) * 0.38);
	float vein_reach = smoothstep(0.08, 0.44, corrupt_base + (blotch - 0.48) * 0.36) * smoothstep(0.30, 0.74, veins * 0.70 + fine_veins * 0.55);
	// Drifting golden desert sand partially veils the outer edges of the dry corruption!
	float sand_dust_over = smoothstep(0.45, 0.85, macro_n * 0.6 + micro_n * 0.4) * 0.28;
	float crust_mask = clamp(max(stain_core * (0.68 + 0.32 * blotch), vein_reach * 0.90) - sand_dust_over * (1.0 - corrupt_base), 0.0, 1.0);

	float eps_h = 0.018;
	float scree_m = 0.0;
	float tmp = 0.0;
	float h0 = canyon_height(at.xz, bank, slab, crust_mask, scree_m);
	float hx = canyon_height(at.xz + vec2(eps_h, 0.0), bank, slab, crust_mask, tmp);
	float hz = canyon_height(at.xz + vec2(0.0, eps_h), bank, slab, crust_mask, tmp);
	vec2 proc_slope = vec2(h0 - hx, h0 - hz) * 28.0;

	// Exact Corrupted Oasis reference palette: sculpted golden-peach terracotta desert sand & dusty rocky troughs!
	vec3 sand_deep = vec3(0.38, 0.220, 0.134);
	vec3 sand_warm = vec3(0.62, 0.390, 0.235);
	vec3 bedrock_col = vec3(0.34, 0.205, 0.130) * (0.78 + 0.44 * gr.z);
	vec3 dusty_scree = mix(vec3(0.26, 0.158, 0.104), vec3(0.40, 0.245, 0.155), micro_n) * (0.76 + 0.48 * gr.z);

	vec3 alb = mix(sand_deep, sand_warm, smoothstep(0.18, 0.82, macro_n * 0.46 + gr.z * 0.24 + h0 * 0.36));
	alb = mix(alb, bedrock_col, slab * 0.48 * (1.0 - bank * 0.32));
	alb = mix(alb, dusty_scree, smoothstep(0.18, 0.82, bank + (micro_n - 0.5) * 0.28));
	alb = mix(alb, vec3(0.29, 0.175, 0.114) * (0.74 + 0.52 * fine_n), scree_m * 0.58);
	alb *= mix(0.80, 1.15, smoothstep(0.16, 0.84, h0)) * (0.86 + 0.28 * fine_n);

	// Deep rich matte dried-blood wine-burgundy corruption (stays deep crimson-maroon even in direct sun — ZERO pastel pink!)
	vec3 dry_wine = mix(vec3(0.085, 0.012, 0.018), vec3(0.19, 0.022, 0.028), smoothstep(0.20, 0.85, blotch * 0.55 + fine_veins * 0.45));
	vec3 dark_rot = vec3(0.045, 0.006, 0.011);
	vec3 corr_col = mix(dry_wine, dark_rot, smoothstep(0.40, 0.86, veins * 0.65 + (1.0 - gr.z) * 0.35));
	alb = mix(alb, corr_col, crust_mask * 0.92);

	alb *= mix(0.56, 1.0, contact_ao);

	vec2 dn = (gr.xy * 2.0 - 1.0) * (0.28 + 0.26 * bank + 0.28 * crust_mask) + proc_slope;
	vec3 bn = normalize(wn + vec3(dn.x, 0.0, dn.y) * 0.52);

	// Very restrained local crystal light bounce (keeps the desert floor warm terracotta instead of neon red!)
	vec2 g_uv = (at.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.07), g_uv) * smoothstep(vec2(0.99), vec2(0.93), g_uv);
	float in_g = ge.x * ge.y;
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 grid_lit = (l0 * (0.45 + 0.55 * max(bn.y, 0.0))) / (1.0 + dot(l0, LUMA) * 0.90);

	float bank_ao = mix(1.0, 0.78, smoothstep(0.25, 0.95, bank));
	vec3 amb = shadow_ambient * bank_ao * mix(0.62, 1.0, contact_ao) * (0.74 + 0.34 * max(bn.y, 0.0));

	// Subtle golden-dust sunlit haze strictly in the far upper canyon pass (keeps arena crisp & warm!).
	float far_sy = ((at.x - 13.0) + (at.z - 13.0)) * 0.70710678;
	float dust_haze = 1.0 - smoothstep(-15.5, -8.2, far_sy);
	vec3 haze_col = vec3(0.36, 0.22, 0.140);

	ALBEDO = alb * (1.0 - dust_haze * 0.24);
	ROUGHNESS = 0.90;
	SPECULAR = 0.05;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = mix(alb * (amb + grid_lit * 0.10), haze_col, dust_haze * 0.24);
}

void light() {
	float ndl = max(dot(NORMAL, LIGHT), 0.0);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * sun_boost / PI;
}
