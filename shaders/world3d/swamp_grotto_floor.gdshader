shader_type spatial;
// AAA Swamp Grotto Sculpted Corridor Floor Shader (S5-13, BogOasis3D, R3/v9 — ZERO polka-dot bubbles!).
// Deep dark gritty wet cavern mud, creeping velvety olive-moss patches, organic mud clods & cracked wet earth,
// dark glossy mud puddles, baked vertex contact-AO (COLOR.a), and deep emerald-black mirror bog cove!
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D grain_tex : repeat_enable, filter_linear_mipmap_anisotropic;
uniform float use_tunnel_fade = 1.0;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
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
		p = ROT_A * p * 2.07 + vec2(3.1, -1.9);
		a *= 0.50;
	}
	return s;
}

// Pure organic clumped mud, gnarled root ridges, rocky scree & fine gravel (ZERO uniform round bubbles!)
float mud_height(vec2 p, float bank, out float scree_m) {
	vec2 w = vec2(fbm4(p * 1.35), fbm4(p * 1.35 + vec2(5.2, -3.7))) - 0.5;
	float clods = fbm4(p * 3.4 + w * 1.05);
	float grit = fbm4(p * 13.5 + vec2(4.2, -3.1));
	float ridge = 1.0 - abs(gnoise(p * 5.8 + w * 1.8) * 2.0 - 1.0);
	float rocky = smoothstep(0.62, 0.84, fbm4(p * 5.4 + w * 1.25));
	scree_m = rocky * (0.45 + 0.55 * bank);
	return clods * 0.46 + grit * 0.24 + ridge * ridge * 0.16 + scree_m * 0.28;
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
	float water_d = clamp(v_col.g, 0.0, 1.0);
	float damp = clamp(v_col.b, 0.0, 1.0);
	float contact_ao = clamp(v_col.a, 0.15, 1.0);

	vec3 gr_a = texture(grain_tex, at.xz * 0.72).xyz;
	vec3 gr_b = texture(grain_tex, (ROT_A * at.xz) * 1.65 + vec2(2.3, -4.1)).xyz;
	vec3 gr = gr_a * 0.60 + gr_b * 0.40;

	float macro_n = fbm4(at.xz * 0.70 + vec2(1.4, -2.8));
	float mid_n = fbm4(at.xz * 2.60 + vec2(-4.1, 2.3));
	float fine_n = fbm4(at.xz * 9.80 + vec2(2.7, -3.5));

	float eps_h = 0.016;
	float scree_m = 0.0;
	float tmp = 0.0;
	float h0 = mud_height(at.xz, bank, scree_m);
	float hx = mud_height(at.xz + vec2(eps_h, 0.0), bank, tmp);
	float hz = mud_height(at.xz + vec2(0.0, eps_h), bank, tmp);
	vec2 proc_slope = vec2(h0 - hx, h0 - hz) * 21.0;

	// Deep moody earthy cave mud (rich warm umber trail + dark glossy wet sludge puddles + creeping olive moss!).
	vec3 trail_earth = vec3(0.245, 0.175, 0.118);
	vec3 wet_mud = vec3(0.076, 0.058, 0.044);
	vec3 dark_sludge = vec3(0.022, 0.020, 0.018);
	vec3 moss_mud = vec3(0.048, 0.112, 0.040);
	vec3 dark_stone = vec3(0.095, 0.105, 0.105);

	float puddle = smoothstep(0.68, 0.88, damp * 0.46 + (1.0 - macro_n) * 0.46 + (1.0 - mid_n) * 0.22) * (1.0 - smoothstep(0.24, 0.64, bank));
	vec3 ground_alb = mix(wet_mud, trail_earth, smoothstep(0.22, 0.78, macro_n * 0.50 + mid_n * 0.32 + gr.z * 0.24));
	ground_alb = mix(ground_alb, dark_sludge, puddle * 0.58);
	ground_alb = mix(ground_alb, dark_stone * (0.70 + 0.58 * fine_n), scree_m * 0.62);

	// Lush irregular moss patches encroaching organically from the rocky walls onto the damp mud margins!
	float moss_creep = smoothstep(0.38, 0.72, fbm4(at.xz * 1.75 + vec2(macro_n * 1.4)) + bank * 0.48 - (1.0 - bank) * 0.12);
	ground_alb = mix(ground_alb, moss_mud * (0.68 + 0.68 * gr.z), moss_creep * (0.44 + 0.54 * bank));

	float micro_ao = mix(0.58, 1.22, smoothstep(0.20, 0.84, h0));
	ground_alb *= (0.76 + 0.48 * gr.z) * micro_ao * (0.84 + 0.32 * fine_n);

	float bank_mix = smoothstep(0.14, 0.80, bank + (mid_n - 0.5) * 0.36);
	vec3 bank_col = mix(vec3(0.036, 0.034, 0.030), vec3(0.056, 0.115, 0.046), smoothstep(0.30, 0.72, macro_n * 0.5 + fine_n * 0.5));
	bank_col *= (0.66 + 0.68 * gr.z) * micro_ao;
	ground_alb = mix(ground_alb, bank_col, bank_mix * 0.85);

	float water_mask = smoothstep(0.18, 0.36, water_d + (mid_n - 0.5) * 0.14);
	float shore_ring = smoothstep(0.03, 0.26, water_d) * (1.0 - water_mask);
	ground_alb = mix(ground_alb, vec3(0.052, 0.102, 0.048), shore_ring * 0.86);

	vec2 w_rip = vec2(
		sin(at.x * 5.2 + at.z * 3.1 + TIME * 1.15) * 0.022 + cos(at.z * 8.4 - at.x * 4.2 - TIME * 0.9) * 0.012,
		cos(at.z * 5.6 - at.x * 2.8 + TIME * 1.05) * 0.022 + sin(at.x * 7.8 + at.z * 4.4 + TIME * 0.8) * 0.012
	);
	vec2 dn = (gr.xy * 2.0 - 1.0) * 0.48 + proc_slope;
	vec3 mud_n = normalize(wn + vec3(dn.x, 0.0, dn.y) * mix(0.72, 0.10, puddle));
	vec3 water_n = normalize(vec3(w_rip.x * 2.6, 1.0, w_rip.y * 2.6));
	vec3 bn = normalize(mix(mud_n, water_n, water_mask));

	vec2 g_uv = (at.xz + bn.xz * 0.22 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.07), g_uv) * smoothstep(vec2(0.99), vec2(0.93), g_uv);
	float in_g = ge.x * ge.y;
	vec2 eps = vec2(1.05 * w3_grid_rect.z, 0.0);
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lpx = texture(w3_grid, clamp(g_uv + eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lnx = texture(w3_grid, clamp(g_uv - eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lpz = texture(w3_grid, clamp(g_uv + eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lnz = texture(w3_grid, clamp(g_uv - eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;

	vec2 grad = vec2(dot(lpx - lnx, LUMA), dot(lpz - lnz, LUMA));
	vec3 l_dir = normalize(vec3(grad.x, max(0.32 * length(grad), 0.20) + 0.45, grad.y));
	float wrap = clamp(dot(bn, l_dir) * 0.92 + 0.26, 0.14, 1.42);
	vec3 l0_soil = mix(vec3(dot(l0, LUMA)), l0, 0.76);
	vec3 direct_raw = l0_soil * wrap * 0.90;
	vec3 direct = direct_raw / (1.0 + dot(direct_raw, LUMA) * 0.46);

	float path_vis = mix(1.0, 0.34, smoothstep(0.14, 0.94, bank));
	float cave_key = clamp(dot(bn, normalize(vec3(-0.35, 0.85, -0.40))) * 0.82 + 0.34, 0.18, 1.32);
	vec3 amb = mix(vec3(0.24, 0.23, 0.22), vec3(0.054, 0.078, 0.078), smoothstep(0.12, 0.85, bank)) * cave_key * path_vis;
	vec3 lit_mud = ground_alb * (amb + direct * (0.58 + 0.42 * path_vis)) * contact_ao;

	vec3 half_v = normalize(l_dir + TO_CAMERA);
	float wet_shine = max(puddle * 0.85, scree_m * 0.35);
	float mud_spec = pow(max(dot(bn, half_v), 0.0001), mix(30.0, 96.0, wet_shine)) * mix(0.16, 0.58, wet_shine);
	lit_mud += (l0 / (1.0 + dot(l0, LUMA) * 0.48)) * mud_spec * contact_ao;

	vec2 r_uv = (at.xz + w_rip * 2.8 - vec2(0.42, 0.42) - w3_grid_rect.xy) * w3_grid_rect.z;
	vec3 l_refl = texture(w3_grid, clamp(r_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 l_water = mix(vec3(0.04, 0.32, 0.27), l_refl, 0.48);
	float w_spec = pow(max(dot(water_n, half_v), 0.0001), 64.0);
	float w_rip_glint = pow(smoothstep(0.42, 0.92, fbm4(at.xz * 4.8 + w_rip * 8.0)), 2.2);
	float scum = smoothstep(0.54, 0.84, fbm4(at.xz * 3.2 + vec2(TIME * 0.03, -TIME * 0.02))) * (1.0 - smoothstep(0.16, 0.65, water_d));
	vec3 deep_water = vec3(0.004, 0.018, 0.017) + (l_water / (1.0 + dot(l_water, LUMA) * 0.80)) * (0.13 + 0.58 * w_spec + 0.28 * w_rip_glint);
	deep_water = mix(deep_water, vec3(0.055, 0.130, 0.068) * (0.50 + direct * 0.50), scum * 0.68);

	vec3 final_col = mix(lit_mud, deep_water, water_mask);
	// Fade far upper floor seamlessly into deep dark cavern-mouth shadow (strictly for single-corridor showcase; off for sunlit entrance & multi-room layouts!).
	float far_sy = ((at.x - 13.0) + (at.z - 13.0)) * 0.70710678;
	float tunnel_fade = (1.0 - smoothstep(-10.2, -5.8, far_sy)) * use_tunnel_fade;
	final_col = mix(final_col, vec3(0.004, 0.011, 0.014), tunnel_fade * 0.96);
	float void_vis = smoothstep(0.02, 0.18, v_col.a);

	ALBEDO = vec3(0.0);
	ROUGHNESS = mix(0.82, 0.10, max(puddle * 0.65, water_mask));
	SPECULAR = 0.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = final_col * void_vis;
}

void light() {
	// Sealed underground swamp grotto.
}
