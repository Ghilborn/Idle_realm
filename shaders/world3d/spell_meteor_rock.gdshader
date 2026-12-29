shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Compact Chiseled Single Meteor Asteroid + Small Bouncing Shards (CombatFx, S5-22, v7).
// Instance 0 (custom.w >= 0.5): ONE compact, sculpted, faceted dark basalt asteroid (radius ~0.26m) plunging
//   diagonally out of the night sky with hairline incandescent magma veins & superheated leading bow-shock face!
// Instances 1..14 (custom.w < 0.5): 14 small angular dark basalt shards blasting out of the impact crater,
//   skipping realistically across cobblestones under gravity as their fractured edges cool!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.82);
uniform vec3 mid_color : source_color = vec3(1.0, 0.42, 0.05);
uniform vec3 edge_color : source_color = vec3(0.68, 0.09, 0.015);
uniform vec3 rock_color : source_color = vec3(0.055, 0.044, 0.044);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float radius = 1.22;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;
varying float v_alpha;
varying float v_seed;
varying float v_crevice;
varying float v_is_hero;
varying float v_cool;

float hash31(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float vnoise3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float n000 = hash31(i);
	float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
	float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
	float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
	float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
	float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
	float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
	float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
	return mix(
		mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
		mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
		f.z
	);
}

void vertex() {
	// Mesh vertices are already sculpted faceted asteroid geometry with recessed crevice weight in COLOR.r!
	vec4 r = INSTANCE_CUSTOM;
	float impact_u = 0.34;
	float is_hero = r.w > 0.5 ? 1.0 : 0.0;
	v_is_hero = is_hero;
	v_crevice = COLOR.r;
	v_seed = fract(r.x * 13.7 + r.z * 7.3 + r.w * 29.1 + phase);

	if (is_hero > 0.5) {
		float fu = life_u / impact_u;
		if (fu <= 0.0 || fu >= 1.02) {
			v_alpha = 0.0;
			v_cool = 1.0;
			VERTEX = vec3(0.0);
			v_obj = vec3(0.0);
			v_wpos = vec3(0.0);
			v_wnrm = vec3(0.0, 1.0, 0.0);
		} else {
			float fc = clamp(fu, 0.0, 1.0);
			vec3 sky_off = vec3(-3.2, 8.6, -2.0);
			vec3 landing = vec3(0.0, 0.16, 0.0);
			vec3 ctr = mix(landing + sky_off, landing, pow(fc, 1.35));

			// Compact deadly hero-scale meteorite (radius 0.26m — fits street & Hero scale cleanly!)
			vec3 p = VERTEX * 0.26;
			float rx = fc * 5.8 + phase * 6.283;
			float ry = fc * 4.2 + phase * 3.141;
			float cx = cos(rx); float sx = sin(rx);
			float cy = cos(ry); float sy = sin(ry);
			vec3 p1 = vec3(p.x, p.y * cx - p.z * sx, p.y * sx + p.z * cx);
			vec3 p2 = vec3(p1.x * cy + p1.z * sy, p1.y, -p1.x * sy + p1.z * cy);

			vec3 n0 = normalize(NORMAL);
			vec3 n1 = vec3(n0.x, n0.y * cx - n0.z * sx, n0.y * sx + n0.z * cx);
			vec3 n2 = normalize(vec3(n1.x * cy + n1.z * sy, n1.y, -n1.x * sy + n1.z * cy));

			VERTEX = ctr + p2;
			v_obj = VERTEX - ctr;
			v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
			v_wnrm = normalize((MODEL_MATRIX * vec4(n2, 0.0)).xyz);
			v_alpha = smoothstep(0.0, 0.05, fc);
			v_cool = 1.0;
		}
	} else {
		float du = (life_u - impact_u) / max(1.0 - impact_u, 0.1);
		if (du <= 0.0 || du >= 1.0) {
			v_alpha = 0.0;
			v_cool = 0.0;
			VERTEX = vec3(0.0);
			v_obj = vec3(0.0);
			v_wpos = vec3(0.0);
			v_wnrm = vec3(0.0, 1.0, 0.0);
		} else {
			float t_s = du * 1.38;
			float az = r.x * 6.2831853 + phase * 6.2831853;
			float v_h = mix(0.85, 2.25, r.y) * (radius / 1.22);
			float v_y = mix(2.0, 4.1, fract(r.y * 2.3 + r.z));
			float grav = 11.2;

			float t1 = 2.0 * v_y / grav;
			float y_h = 0.0;
			float drag_x = 0.0;
			if (t_s < t1) {
				y_h = max(v_y * t_s - 0.5 * grav * t_s * t_s, 0.0);
				drag_x = v_h * t_s;
			} else {
				float dt2 = t_s - t1;
				float vy2 = v_y * 0.34;
				float t2 = 2.0 * vy2 / grav;
				if (dt2 < t2) {
					y_h = max(vy2 * dt2 - 0.5 * grav * dt2 * dt2, 0.0);
					drag_x = v_h * t1 + v_h * 0.42 * dt2;
				} else {
					y_h = 0.0;
					drag_x = v_h * t1 + v_h * 0.42 * t2 + v_h * 0.10 * min(dt2 - t2, 0.30);
				}
			}

			// Small crisp realistic meteorite debris shards (0.04m..0.095m!)
			float sz = mix(0.042, 0.095, r.z);
			vec3 ctr = vec3(cos(az) * drag_x, y_h + sz * 0.45, sin(az) * drag_x);
			vec3 p = (VERTEX * vec3(1.25, 0.68, 0.90)) * sz;

			float spin_t = min(t_s, t1 + 0.32);
			float rx = spin_t * (10.0 + 8.0 * r.y) + v_seed * 6.283;
			float ry = spin_t * (7.5 + 6.5 * r.z) + r.x * 6.283;
			float cx = cos(rx); float sx = sin(rx);
			float cy = cos(ry); float sy = sin(ry);
			vec3 p1 = vec3(p.x, p.y * cx - p.z * sx, p.y * sx + p.z * cx);
			vec3 p2 = vec3(p1.x * cy + p1.z * sy, p1.y, -p1.x * sy + p1.z * cy);

			vec3 n0 = normalize(NORMAL);
			vec3 n1 = vec3(n0.x, n0.y * cx - n0.z * sx, n0.y * sx + n0.z * cx);
			vec3 n2 = normalize(vec3(n1.x * cy + n1.z * sy, n1.y, -n1.x * sy + n1.z * cy));

			VERTEX = ctr + p2;
			v_obj = p2 / max(sz, 0.01);
			v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
			v_wnrm = normalize((MODEL_MATRIX * vec4(n2, 0.0)).xyz);
			v_alpha = smoothstep(0.0, 0.025, du) * (1.0 - smoothstep(0.74, 1.0, du));
			v_cool = clamp(1.0 - du * 1.35, 0.0, 1.0);
		}
	}
}

void fragment() {
	if (v_alpha <= 0.01) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.5);

	vec3 key_d = normalize(vec3(-0.48, 0.74, 0.46));
	vec3 fall_d = normalize(vec3(3.2, -8.6, 2.0));
	float key_l = clamp(dot(wn, key_d), 0.0, 1.0);
	float nose_heat = v_is_hero > 0.5 ? clamp(dot(wn, fall_d), 0.0, 1.0) : 0.0;
	float wake_rim = v_is_hero > 0.5 ? clamp(dot(wn, -fall_d), 0.0, 1.0) : 0.15;

	// Crisp dark metallic-basalt rock facets with subtle micro-grain
	float grain = vnoise3(v_obj * 24.0 + vec3(v_seed * 13.0));
	float fine_crack = pow(max(1.0 - abs(vnoise3(v_obj * 14.0 + vec3(v_seed * 7.0)) * 2.0 - 1.0), 0.0001), 5.5);

	// 80% real dark chiseled volcanic rock catching crisp firelight rims!
	vec3 basalt = rock_color * (0.22 + 1.35 * key_l) * (0.76 + 0.48 * grain) + w3_sky * (0.05 + 0.12 * key_l);
	basalt += edge_color * (wake_rim * 0.38 + fres * 0.65 + nose_heat * 0.75) * (0.25 + 0.75 * v_cool);

	// Hairline molten fissures ONLY in deep cleaved crevices + superheated leading shock nose!
	float bow = pow(nose_heat, 2.2) * (0.70 + 0.35 * grain) * v_is_hero;
	float magma_m = clamp((v_crevice * 0.88 + fine_crack * 0.55 + bow * 1.12) * (0.22 + 0.78 * v_cool), 0.0, 1.25);
	vec3 magma = mix(edge_color * 1.45, mid_color * 2.05, smoothstep(0.28, 0.66, magma_m));
	magma = mix(magma, core_color * 2.55, smoothstep(0.84, 1.18, magma_m));

	float glow_w = smoothstep(0.46, 0.82, magma_m);
	vec3 col = mix(basalt, magma, glow_w);

	ALBEDO = col * v_alpha * power;
	ALPHA = v_alpha;
	PREMUL_ALPHA_FACTOR = 1.0;
}
