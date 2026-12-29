shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 True 3D Volumetric Raymarched Flamestrike Vortex (CombatFx, S5-22, v7.2).
// Single 12-triangle bounding volume raymarched in 48 jittered steps through our full-range 64x64x64
// Perlin-Worley + Curl 3D fluid noise texture: tall roaring helical flame tongues climbing 2.1m upward
// off cracked cobblestones into a curling backlit charcoal smoke crown (ZERO stacked spheres, ZERO banding!).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform sampler3D vol_noise : filter_linear, repeat_enable;
uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.80);
uniform vec3 mid_color : source_color = vec3(1.0, 0.36, 0.03);
uniform vec3 edge_color : source_color = vec3(0.68, 0.06, 0.01);
uniform vec3 smoke_color : source_color = vec3(0.038, 0.030, 0.034);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_cam_obj;

float ign(vec2 p) {
	return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715))));
}

void vertex() {
	v_obj = VERTEX;
	v_cam_obj = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
}

vec3 eval_flame(vec3 p, float top_h, float bot_cut, float env) {
	float y01 = clamp(p.y + 0.5, 0.0, 1.0);
	if (y01 <= 0.002 || y01 >= min(top_h + 0.16, 0.998)) {
		return vec3(0.0);
	}

	// Bold helical updraft twisting fluidly upward from cracked cobblestones!
	float twist = y01 * 5.2 - age * 3.4 + phase * 6.2831853;
	float ct = cos(twist);
	float st = sin(twist);
	vec2 rp = vec2(p.x * ct - p.z * st, p.x * st + p.z * ct);

	// 1. Strong 3D Curl fluid displacement
	vec3 w_uvw = vec3(rp.x * 1.10, y01 * 0.85 - age * 1.05, rp.y * 1.10) + vec3(phase * 3.7, 0.0, phase * 5.1);
	vec4 w = texture(vol_noise, w_uvw);
	vec3 curl = (vec3(w.b, w.r, w.a) - 0.5) * mix(0.24, 0.64, pow(y01, 0.72));

	// 2. Two-octave full-range Perlin-Worley fluid billows & tearing flame tongues!
	vec3 n_uvw = vec3(rp.x * 1.40, y01 * 1.10 - age * 1.75, rp.y * 1.40) + curl * 0.46 + vec3(phase * 1.9);
	vec4 n1 = texture(vol_noise, n_uvw);
	vec4 n2 = texture(vol_noise, n_uvw * 2.05 + vec3(0.31, -age * 1.25, 0.67) - curl * 0.24);
	float billow = n1.r * 0.62 + n1.g * 0.24 + n2.g * 0.14;
	float sharp_lick = pow(clamp(n1.g * 0.58 + n2.g * 0.42, 0.0, 1.0), 1.25);

	// Tall dynamic flame silhouette: wide glowing base -> twisting 3-rib vortex spire -> dancing tapered flame tips!
	vec2 wp = p.xz + curl.xz * mix(0.20, 0.48, pow(y01, 0.82));
	float r = length(wp);
	float ang = atan(wp.y, wp.x);
	float ribs = 0.78 + 0.30 * sin(ang * 3.0 + twist * 1.35) + 0.16 * sin(ang * 5.0 - twist * 2.0);
	float base_flare = 0.11 * exp(-y01 * 9.5);
	float col_r = (mix(0.29, 0.085, pow(y01, 0.74)) + base_flare) * ribs;

	float sdf_fire = (col_r - r) / max(col_r, 0.04) + (billow - 0.50) * 1.30 + (sharp_lick - 0.44) * 0.48;

	float top_mask = 1.0 - smoothstep(top_h * 0.72, top_h + 0.06, y01);
	float base_in = smoothstep(0.0, 0.03, y01);
	float fuel_cut = smoothstep(bot_cut * 0.72, bot_cut * 0.72 + 0.26, y01 + (billow - 0.5) * 0.24);
	float fire_life = mix(1.0, fuel_cut, smoothstep(0.0, 0.15, bot_cut));

	// Flames climb high (~2.0m+) cleanly before tapering into curling smoke tips!
	float fire_th = 0.14 + pow(y01, 1.35) * 0.38 + (1.0 - fire_life) * 0.50;
	float d_fire = smoothstep(fire_th, fire_th + 0.20, sdf_fire) * top_mask * base_in * env;

	// Wispy backlit dark charcoal smoke rises gracefully from the upper third & intensifies during burnout!
	float sm_r = col_r * mix(1.18, 1.72, y01) + 0.05 * y01;
	float sdf_smoke = (sm_r - r) / max(sm_r, 0.05) + (billow - 0.48) * 1.22;
	float sm_h = smoothstep(0.38, 0.72, y01 + bot_cut * 0.48) * (1.0 - smoothstep(0.84, 1.0, y01));
	float sm_th = 0.30 - bot_cut * 0.16;
	float d_smoke = smoothstep(sm_th, sm_th + 0.22, sdf_smoke) * sm_h * env * mix(0.75, 1.0, bot_cut);

	// High-contrast physical blackbody temperature: rich molten orange-gold spire -> deep crimson tips!
	float inner = clamp(1.0 - r / max(col_r * 0.96, 0.04), 0.0, 1.0);
	float h_cool = 1.0 - smoothstep(0.08, 0.92, y01);
	float end_cool = mix(1.0, 0.50, bot_cut);
	float ridge = pow(max(1.0 - abs(n1.r * 2.0 - 1.0), 0.0001), 2.1);
	float temp = clamp(
		(inner * 0.46 + h_cool * 0.38 + ridge * 0.42 + sharp_lick * 0.24 - 0.22) * end_cool,
		0.0, 1.15
	);
	return vec3(d_fire, d_smoke, temp);
}

void fragment() {
	if (life_u <= 0.002 || life_u >= 0.998) {
		discard;
	}
	vec3 ro = v_cam_obj;
	vec3 rd = normalize(v_obj - ro);

	vec3 inv_rd = 1.0 / (rd + sign(rd) * 1e-6);
	vec3 t0s = (-0.5 - ro) * inv_rd;
	vec3 t1s = ( 0.5 - ro) * inv_rd;
	vec3 tmin_v = min(t0s, t1s);
	vec3 tmax_v = max(t0s, t1s);
	float t_enter = max(max(tmin_v.x, tmin_v.y), max(tmin_v.z, 0.0));
	float t_exit = min(min(tmax_v.x, tmax_v.y), tmax_v.z);
	if (t_exit <= t_enter + 0.0005) {
		discard;
	}

	float top_h = clamp(pow(life_u / 0.14, 0.72), 0.0, 1.0);
	float bot_cut = smoothstep(0.68, 0.98, life_u);
	float env = smoothstep(0.0, 0.035, life_u) * (1.0 - smoothstep(0.84, 1.0, life_u));

	const int STEPS = 48;
	float dt = (t_exit - t_enter) / float(STEPS);
	float jit = ign(FRAGCOORD.xy + vec2(fract(age * 17.3) * 64.0));

	vec3 accum = vec3(0.0);
	float trans = 1.0;

	for (int i = 0; i < STEPS; i++) {
		float t = t_enter + (float(i) + jit) * dt;
		vec3 p = ro + rd * t;
		vec3 f = eval_flame(p, top_h, bot_cut, env);
		float d_fire = f.x;
		float d_smoke = f.y;
		float temp = f.z;

		if (d_fire + d_smoke > 0.006) {
			vec3 fire_col = mix(edge_color * 1.20, mid_color * 1.85, smoothstep(0.16, 0.50, temp));
			fire_col = mix(fire_col, mix(mid_color, core_color, 0.70) * 2.15, smoothstep(0.64, 0.90, temp));
			fire_col = mix(fire_col, core_color * 2.45, smoothstep(0.92, 1.14, temp));

			vec3 smoke_col = smoke_color * 0.35 + w3_sky * 0.09;
			if (d_smoke > 0.02) {
				vec3 to_core = normalize(vec3(-p.x, -0.26, -p.z) + vec3(1e-4));
				vec3 f_in = eval_flame(p + to_core * 0.075, top_h, bot_cut, env);
				float occ_in = exp(-f_in.y * 3.4);
				float fire_scatter = clamp(f_in.x * 1.5, 0.0, 1.0) * occ_in;
				vec3 f_sky = eval_flame(p + vec3(-0.04, 0.08, 0.04), top_h, bot_cut, env);
				float sky_vis = exp(-f_sky.y * 2.4);
				smoke_col = smoke_color * (0.28 + 0.85 * sky_vis) + w3_sky * (0.05 + 0.14 * sky_vis);
				smoke_col += mix(edge_color * 1.35, mid_color * 1.90, f_in.z) * fire_scatter * 1.20;
			}

			float sigma_f = d_fire * 18.5;
			float sigma_s = d_smoke * 22.0;
			float sigma = sigma_f + sigma_s;
			float step_a = 1.0 - exp(-sigma * dt);
			vec3 emit = (fire_col * sigma_f + smoke_col * sigma_s) / max(sigma, 0.0001);

			accum += trans * emit * step_a;
			trans *= (1.0 - step_a);
			if (trans < 0.015) {
				break;
			}
		}
	}

	float alpha = clamp(1.0 - trans, 0.0, 0.96);
	if (alpha < 0.01) {
		discard;
	}
	ALBEDO = accum * power;
	ALPHA = alpha;
	PREMUL_ALPHA_FACTOR = 1.0;
}
