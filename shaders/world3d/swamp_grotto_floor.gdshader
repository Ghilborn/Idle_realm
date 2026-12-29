shader_type spatial;
// AAA Swamp Grotto Sculpted Corridor Floor Shader (S5-13, BogOasis3D, v10 — C2 quintic gradient noise, ZERO grid dashes!).
// Pure organic analytical height-to-normal mud clods, wet trails, smooth rounded pebbles, mossy root loam,
// and deep dark glossy emerald-black bog cove water reflecting cyan & purple mushroom light!
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D grain_tex : repeat_enable, filter_linear_mipmap_anisotropic;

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

// True C2 Quintic 2D Gradient Perlin Noise (100% smooth second derivatives -> ZERO axis-aligned dashes or grid seams!)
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

float mud_height(vec2 p, float bank) {
	vec2 w = vec2(fbm4(p * 1.45), fbm4(p * 1.45 + vec2(5.2, -3.7))) - 0.5;
	float clods = fbm4(p * 3.1 + w * 0.90);
	float grit = fbm4(p * 11.8 + vec2(4.2, -3.1));
	float ridge = 1.0 - abs(gnoise(p * 6.2 + w * 1.7) * 2.0 - 1.0);
	float stones = smoothstep(0.66, 0.85, gnoise(p * 5.8 + vec2(1.7, -2.3))) * (0.35 + 0.65 * bank);
	return clods * 0.48 + grit * 0.24 + ridge * ridge * 0.14 + stones * 0.30;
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

	vec3 gr_a = texture(grain_tex, at.xz * 0.65).xyz;
	vec3 gr_b = texture(grain_tex, (ROT_A * at.xz) * 1.45 + vec2(2.3, -4.1)).xyz;
	vec3 gr = gr_a * 0.62 + gr_b * 0.38;

	float macro_n = fbm4(at.xz * 0.65 + vec2(1.4, -2.8));
	float mid_n = fbm4(at.xz * 2.35 + vec2(-4.1, 2.3));
	float fine_n = fbm4(at.xz * 8.20 + vec2(2.7, -3.5));

	float eps_h = 0.018;
	float h0 = mud_height(at.xz, bank);
	float hx = mud_height(at.xz + vec2(eps_h, 0.0), bank);
	float hz = mud_height(at.xz + vec2(0.0, eps_h), bank);
	vec2 proc_slope = vec2(h0 - hx, h0 - hz) * 19.0;

	vec3 dry_earth = vec3(0.32, 0.255, 0.185);
	vec3 damp_mud = vec3(0.145, 0.112, 0.082);
	vec3 dark_loam = vec3(0.072, 0.058, 0.046);
	vec3 bank_moss = vec3(0.058, 0.112, 0.048);
	vec3 stone_col = vec3(0.17, 0.18, 0.175);

	float puddle = smoothstep(0.68, 0.90, damp * 0.56 + (1.0 - macro_n) * 0.46) * (1.0 - smoothstep(0.24, 0.62, bank));
	float embedded_stone = smoothstep(0.72, 0.87, gnoise(at.xz * 5.8 + vec2(1.7, -2.3)));

	vec3 ground_alb = mix(damp_mud, dry_earth, smoothstep(0.22, 0.78, macro_n * 0.54 + mid_n * 0.30 + gr.z * 0.22));
	ground_alb = mix(ground_alb, dark_loam, puddle * 0.48);
	ground_alb = mix(ground_alb, stone_col * (0.68 + 0.64 * fine_n), embedded_stone * (0.36 + 0.42 * bank));
	float micro_ao = mix(0.66, 1.18, smoothstep(0.22, 0.82, h0));
	ground_alb *= (0.78 + 0.44 * gr.z) * micro_ao * (0.86 + 0.28 * fine_n);

	float bank_mix = smoothstep(0.10, 0.76, bank + (mid_n - 0.5) * 0.36);
	vec3 bank_col = mix(vec3(0.048, 0.044, 0.038), bank_moss, smoothstep(0.34, 0.74, macro_n * 0.52 + fine_n * 0.48));
	bank_col *= (0.68 + 0.64 * gr.z) * micro_ao;
	ground_alb = mix(ground_alb, bank_col, bank_mix);

	float water_mask = smoothstep(0.18, 0.36, water_d + (mid_n - 0.5) * 0.14);
	float shore_ring = smoothstep(0.03, 0.26, water_d) * (1.0 - water_mask);
	ground_alb = mix(ground_alb, vec3(0.055, 0.098, 0.052), shore_ring * 0.84);

	vec2 w_rip = vec2(
		sin(at.x * 5.2 + at.z * 3.1 + TIME * 1.15) * 0.022 + cos(at.z * 8.4 - at.x * 4.2 - TIME * 0.9) * 0.012,
		cos(at.z * 5.6 - at.x * 2.8 + TIME * 1.05) * 0.022 + sin(at.x * 7.8 + at.z * 4.4 + TIME * 0.8) * 0.012
	);
	vec2 dn = (gr.xy * 2.0 - 1.0) * 0.44 + proc_slope;
	vec3 mud_n = normalize(wn + vec3(dn.x, 0.0, dn.y) * mix(0.66, 0.12, puddle));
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
	vec3 l0_soil = mix(vec3(dot(l0, LUMA)), l0, 0.74);
	vec3 direct_raw = l0_soil * wrap * 0.84;
	vec3 direct = direct_raw / (1.0 + dot(direct_raw, LUMA) * 0.48);

	float path_vis = mix(1.0, 0.36, smoothstep(0.14, 0.94, bank));
	float cave_key = clamp(dot(bn, normalize(vec3(-0.35, 0.85, -0.40))) * 0.82 + 0.34, 0.18, 1.32);
	vec3 amb = mix(vec3(0.27, 0.26, 0.25), vec3(0.058, 0.078, 0.084), smoothstep(0.12, 0.85, bank)) * cave_key * path_vis;
	vec3 lit_mud = ground_alb * (amb + direct * (0.56 + 0.44 * path_vis));

	vec3 half_v = normalize(l_dir + TO_CAMERA);
	float mud_spec = pow(max(dot(bn, half_v), 0.0001), mix(28.0, 76.0, puddle)) * mix(0.12, 0.44, puddle);
	lit_mud += (l0 / (1.0 + dot(l0, LUMA) * 0.55)) * mud_spec;

	vec2 r_uv = (at.xz + w_rip * 2.8 - vec2(0.42, 0.42) - w3_grid_rect.xy) * w3_grid_rect.z;
	vec3 l_refl = texture(w3_grid, clamp(r_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 l_water = mix(vec3(0.04, 0.26, 0.22), l_refl, 0.46);
	float w_spec = pow(max(dot(water_n, half_v), 0.0001), 64.0);
	float w_rip_glint = pow(smoothstep(0.45, 0.95, fbm4(at.xz * 4.5 + w_rip * 8.0)), 2.5);
	float scum = smoothstep(0.54, 0.84, fbm4(at.xz * 3.2 + vec2(TIME * 0.03, -TIME * 0.02))) * smoothstep(0.65, 0.16, water_d);
	vec3 deep_water = vec3(0.004, 0.015, 0.014) + (l_water / (1.0 + dot(l_water, LUMA) * 0.85)) * (0.10 + 0.52 * w_spec + 0.18 * w_rip_glint);
	deep_water = mix(deep_water, vec3(0.055, 0.125, 0.068) * (0.50 + direct * 0.50), scum * 0.68);

	vec3 final_col = mix(lit_mud, deep_water, water_mask);

	ALBEDO = vec3(0.0);
	ROUGHNESS = mix(0.82, 0.10, max(puddle * 0.6, water_mask));
	SPECULAR = 0.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = final_col;
}

void light() {
	// Sealed underground swamp grotto.
}
