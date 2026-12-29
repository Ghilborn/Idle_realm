shader_type spatial;
// AAA Corrupted Oasis Desert Sand & Burnt Scorched Ground Shader (S5-14, BogOasis3D, v3).
// Quintic smooth noise (ZERO blocky cracks or square sparkles!):
// - Warm golden wind-rippled desert sand with organic dunes & micro-grain
// - Deep charred soot-black burnt sand zones around burning palms & the corrupted oasis crater
// - Razor-crisp smoldering glowing crimson-orange ember fissures inside the burnt black sand
// - Directional 5-tap LightGrid firelight + cool violet cavern bounce + monotonic void fade.
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D floor_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D floor_nrm : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec2 origin = vec2(0.0);
uniform vec2 scorch_center = vec2(12.8, 12.6);
uniform float scorch_radius = 4.4;
uniform vec3 sand_tint : source_color = vec3(0.78, 0.56, 0.30);
uniform vec3 burnt_tint : source_color = vec3(0.028, 0.022, 0.026);
uniform vec3 ambient_col = vec3(0.042, 0.068, 0.165);

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 LUMA = vec3(0.30, 0.59, 0.11);
const mat2 ROT_A = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));

varying vec3 world_pos;
varying vec3 world_nrm;
varying vec4 v_col;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

// Analytic C-infinity smooth FBM (ZERO floor/grid seams, ZERO sharp triangle artifacts on any GPU!)
float snoise(vec2 p) {
	float v = 0.0;
	v += sin(p.x * 1.13 + sin(p.y * 0.89 + 0.6)) * 0.35;
	v += cos(p.y * 1.29 - sin(p.x * 1.03 - 1.1)) * 0.30;
	vec2 q = ROT_A * p * 1.97 + vec2(2.7, -1.9);
	v += sin(q.x * 1.21 + cos(q.y * 1.33)) * 0.21;
	vec2 r = ROT_A * q * 1.91 + vec2(-3.4, 4.1);
	v += cos(r.x * 1.15 - sin(r.y * 1.27)) * 0.14;
	return v * 0.5 + 0.5;
}

float fbm(vec2 p) {
	return snoise(p);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_col = COLOR;
}

void fragment() {
	float openness = clamp(v_col.r, 0.0, 1.0);
	float black_fade = clamp(v_col.g, 0.0, 1.0);

	if (black_fade > 0.985) {
		ALBEDO = vec3(0.0);
		ROUGHNESS = 1.0;
		SPECULAR = 0.0;
		EMISSION = vec3(0.0);
	} else {
		vec3 at = world_pos;
		vec3 wn = normalize(world_nrm);
		float block_shade = 1.0;
		if (w3_voxel > 0.0) {
			vec3 cell = floor((world_pos - wn * w3_voxel * 0.35) / w3_voxel);
			vec3 d = (cell + 0.5) * w3_voxel - world_pos;
			d -= wn * dot(d, wn);
			at += d;
			block_shade = 0.88 + 0.24 * h21(cell.xz + cell.y * 7.3);
		}

		vec2 wp = at.xz + origin;
		// Dual-tap rotated seamless fine desert sand grain (zero tile repeat!).
		vec2 uv1 = wp * 0.38;
		vec2 uv2 = ROT_A * (wp * 0.31) + vec2(0.41, 0.67);
		vec3 a1 = texture(floor_albedo, uv1).rgb;
		vec3 a2 = texture(floor_albedo, uv2).rgb;
		vec4 n1 = texture(floor_nrm, uv1);
		vec4 n2v = texture(floor_nrm, uv2);
		float blend_f = fbm(wp * 0.26);
		vec3 grit = mix(a1, a2, blend_f);
		vec4 nr = mix(n1, n2v, blend_f);

		// Sweeping wind-sculpted desert sand ripples + fine tactile desert grain!
		float rip_phase = dot(wp, vec2(0.80, 0.60)) * 5.8 + fbm(wp * 0.55) * 4.2;
		float ripple = sin(rip_phase);
		float ripple_slope = cos(rip_phase);
		float fine_sand = snoise(wp * 4.5) * 0.6 + snoise(ROT_A * wp * 9.5 + vec2(3.1, 7.4)) * 0.4;
		float pebble = smoothstep(0.76, 0.92, snoise(wp * 3.8 + vec2(11.3, 5.7)));
		vec2 sand_bump = vec2(0.80, 0.60) * ripple_slope * 0.36 + (nr.rg * 2.0 - 1.0) * 0.48 + vec2(fine_sand - 0.5) * 0.18;

		// Organic scorched / burnt black sand crater around the central burning oasis & charred palms.
		float dist_sc = length(wp - scorch_center);
		float sc_noise = fbm(wp * 0.55 + vec2(3.7, 8.2));
		float sc_fine = fbm(wp * 2.15 - vec2(5.1, 2.9));
		float scorch = 1.0 - smoothstep(scorch_radius * 0.32, scorch_radius * 1.08, dist_sc + (sc_noise - 0.5) * 2.6);
		float extra_scorch = smoothstep(0.68, 0.86, fbm(wp * 0.44 + vec2(14.2, -9.8))) * smoothstep(8.5, 2.8, dist_sc);
		scorch = clamp(max(scorch, extra_scorch * 0.85), 0.0, 1.0);

		// Domain-warped razor-thin smoldering ember fissures inside the blackened burnt sand (100% C-infinity smooth!).
		vec2 cwarp = vec2(fbm(wp * 0.95 + vec2(1.7, 5.3)), fbm(wp * 0.95 + vec2(8.4, 2.1))) - 0.5;
		float c1_base = max(1.0 - abs(fbm(wp * 1.25 + cwarp * 1.15) * 2.0 - 1.0), 0.0001);
		float c2_base = max(1.0 - abs(fbm(wp * 2.35 - cwarp * 0.85 + vec2(4.2, 9.1)) * 2.0 - 1.0), 0.0001);
		float cr1 = pow(c1_base, 14.0);
		float cr2 = pow(c2_base, 12.0);
		float pulse = 0.62 + 0.38 * sin(TIME * 2.1 + wp.x * 0.65 - wp.y * 0.48);
		float ember_mask = clamp((cr1 * 1.35 + cr2 * 0.55) * smoothstep(0.46, 0.88, scorch), 0.0, 1.0);

		// Golden windswept sand -> singed brown-ash -> charred soot-black burnt sand!
		float l_grit = dot(grit, LUMA);
		vec3 golden_sand = sand_tint * (0.62 + 0.76 * l_grit) * (0.86 + 0.22 * ripple) * (0.86 + 0.28 * fine_sand);
		golden_sand = mix(golden_sand, golden_sand * vec3(0.68, 0.62, 0.56), pebble * 0.55);
		vec3 singed = vec3(0.18, 0.10, 0.06) * (0.62 + 0.72 * l_grit) * (0.84 + 0.32 * fine_sand);
		vec3 charred = burnt_tint * (0.50 + 0.95 * sc_fine);

		vec3 alb = mix(golden_sand, singed, smoothstep(0.10, 0.50, scorch));
		alb = mix(alb, charred, smoothstep(0.45, 0.82, scorch));
		alb *= mix(0.55, 1.0, openness) * block_shade;

		// Smooth floor normal (eliminates flat-shaded triangle facets on low undulating floor slopes!).
		vec3 smooth_wn = normalize(mix(wn, vec3(0.0, 1.0, 0.0), smoothstep(0.05, 0.45, openness)));
		vec3 bn = normalize(vec3(smooth_wn.x + sand_bump.x * (1.0 - scorch * 0.45), smooth_wn.y, smooth_wn.z + sand_bump.y * (1.0 - scorch * 0.45)));

		// Directional 5-tap LightGrid lighting.
		vec2 g_uv = (at.xz - w3_grid_rect.xy) * w3_grid_rect.z;
		vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g_uv) * smoothstep(vec2(0.99), vec2(0.92), g_uv);
		float in_g = ge.x * ge.y;
		vec2 eps = vec2(1.25 * w3_grid_rect.z, 0.0);
		vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
		vec3 lpx = texture(w3_grid, clamp(g_uv + eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
		vec3 lnx = texture(w3_grid, clamp(g_uv - eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
		vec3 lpz = texture(w3_grid, clamp(g_uv + eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
		vec3 lnz = texture(w3_grid, clamp(g_uv - eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;

		vec2 grad = vec2(dot(lpx - lnx, LUMA), dot(lpz - lnz, LUMA));
		vec3 l_dir = normalize(vec3(grad.x, max(0.32 * length(grad), 0.14) + 0.48, grad.y));
		float wrap = clamp(dot(bn, l_dir) * 0.96 + 0.28, 0.10, 1.48);
		vec3 direct_raw = l0 * wrap * 1.18;
		vec3 direct = direct_raw / (1.0 + dot(direct_raw, LUMA) * 0.36);

		vec3 half_v = normalize(l_dir + TO_CAMERA);
		float spec = pow(max(dot(bn, half_v), 0.0001), 36.0) * (0.14 + scorch * 0.16);
		vec3 shine = (l0 / (1.0 + dot(l0, LUMA) * 0.52)) * spec;

		float room_vis = smoothstep(0.008, 0.10, dot(l0, LUMA));
		vec3 cool_amb = ambient_col * (0.72 + 0.65 * openness) * mix(0.32, 1.0, room_vis);

		// Warm fire vs cool moonlit canyon shadow contrast (matches cave.gdshader AAA color split!).
		float fire_luma = dot(direct, LUMA);
		float cool_luma = dot(cool_amb, LUMA);
		float fire_share = fire_luma / (fire_luma + cool_luma * 2.55 + 0.05);
		vec3 cool_alb = mix(vec3(dot(alb, LUMA)) * vec3(0.46, 0.66, 1.42), alb, clamp(fire_share * 1.45 + 0.10, 0.0, 1.0));

		// Razor-crisp glowing fiery red-orange fissures inside charred black sand!
		vec3 crack_col = mix(vec3(0.95, 0.14, 0.14), vec3(1.65, 0.58, 0.10), clamp(cr1 * 1.35, 0.0, 1.0));
		vec3 embers = crack_col * ember_mask * pulse * 1.55;

		float vis = (1.0 - black_fade) * (1.0 - black_fade);
		ALBEDO = cool_alb * vis;
		ROUGHNESS = mix(0.84, 0.56, scorch);
		SPECULAR = 0.0;
		NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
		EMISSION = (cool_alb * (cool_amb + direct) + shine + embers) * vis;
	}
}

void light() {
	// Sealed underground desert cavern.
}
