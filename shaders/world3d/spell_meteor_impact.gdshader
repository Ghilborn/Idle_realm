shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Compact True 3D Volumetric Pyroclastic Meteor Impact (CombatFx, S5-22, v7.2).
// ZERO geometric torus/donut rings & ZERO stacked spheres! Single 12-triangle bounding box raymarched in
// 48 jittered steps through our full-range 64x64x64 Perlin-Worley + Curl 3D fluid noise:
//   - Organic billowing cauliflower fireball erupting directly out of the crushed cobblestone crater
//   - 4 asymmetric tumbling pyroclastic base lobes rolling outward along the stones (no circular donut!)
//   - Dense velvety 3D-lit dark charcoal volcanic smoke wrapping glowing molten magma crevices!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform sampler3D vol_noise : filter_linear, repeat_enable;
uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.82);
uniform vec3 mid_color : source_color = vec3(1.0, 0.38, 0.03);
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

vec3 eval_blast(vec3 p, float bu) {
	float y01 = clamp(p.y + 0.5, 0.0, 1.0);
	if (y01 <= 0.004 || y01 >= 0.995) {
		return vec3(0.0);
	}

	float snap = 1.0 - exp(-bu * 7.2);
	float rise = pow(bu, 0.60);

	// 1. BOLD outward-rolling 3D Curl displacement (completely shatters any geometric symmetry!)
	vec3 rad_dir = normalize(vec3(p.x, y01 * 0.55, p.z) + vec3(1e-4));
	vec3 w_uvw = p * 1.40 - rad_dir * (snap * 0.58) - vec3(0.0, rise * 0.78, 0.0) + vec3(phase * 5.3);
	vec4 w = texture(vol_noise, w_uvw);
	vec3 curl = (vec3(w.b, w.r, w.a) - 0.5) * mix(0.32, 0.62, bu);

	// 2. Two-octave full-range Perlin-Worley cauliflower volcanic billows!
	vec3 n_uvw = p * 1.90 - rad_dir * (snap * 0.80) - vec3(0.0, rise * 0.98, 0.0) + curl * 0.48 + vec3(phase * 2.7);
	vec4 n1 = texture(vol_noise, n_uvw);
	vec4 n2 = texture(vol_noise, n_uvw * 2.15 + vec3(0.37, -bu * 0.85, 0.53) - curl * 0.26);
	float billow = n1.r * 0.60 + n1.g * 0.26 + n2.g * 0.14;
	float crevice = 1.0 - smoothstep(0.20, 0.66, n1.g);

	vec3 wp = p + curl * 0.42;

	// Organic asymmetric volcanic eruption hull (ZERO smooth circular donut ring!):
	// A. Main towering cauliflower fireball rising directly from the crushed cobblestone crater!
	float cap_y = 0.18 + 0.46 * rise;
	float cap_r = mix(0.18, 0.34, pow(bu, 0.40));
	float d_cap = length(vec3(wp.x, (y01 - cap_y) * 0.96, wp.z));
	float sdf_cap = (cap_r - d_cap) / max(cap_r, 0.04);

	// B. Asymmetric ground-level volcanic flare lobes boiling outward across the cobblestones
	float ang = atan(wp.z, wp.x) + phase * 6.2831853;
	float lobe_mod = 0.68 + 0.32 * sin(ang * 3.0 + 0.7) + 0.22 * cos(ang * 5.0 - 1.3);
	float base_r = mix(0.18, 0.38, snap) * lobe_mod;
	float base_h = mix(0.22, 0.30, rise);
	float d_base = length(vec3(wp.x / max(base_r, 0.05), (y01 - 0.12) / max(base_h, 0.05), wp.z / max(base_r, 0.05)));
	float sdf_base = 1.0 - d_base;

	float base_sdf = max(sdf_cap, sdf_base * 0.92);
	float sculpted = base_sdf + (billow - 0.48) * 1.55 + (n2.g - 0.5) * 0.42;

	float fade = smoothstep(0.0, 0.035, bu) * (1.0 - smoothstep(0.68, 1.0, bu));
	float erode_th = mix(0.14, 0.84, smoothstep(0.22, 1.0, bu));
	float d_cloud = smoothstep(erode_th, erode_th + 0.18, sculpted) * smoothstep(0.0, 0.03, y01) * fade;

	// Authentic Diablo 4 pyroclastic fireball temperature:
	// Blinding hot core & deep glowing magma crevices surrounded by thick dark velvety volcanic smoke!
	float blast_cool = exp(-bu * 3.6) * (1.0 - smoothstep(0.46, 0.82, bu));
	float inner = clamp(sdf_cap * 0.80 + 0.38, 0.0, 1.0);
	float temp = clamp(
		blast_cool * (0.46 + 0.64 * inner)
		+ crevice * (0.88 * blast_cool + 0.28 * exp(-bu * 2.4))
		+ (n2.g - 0.5) * 0.22 - 0.24,
		0.0, 1.22
	);

	float fire_frac = smoothstep(0.28, 0.64, temp);
	float d_fire = d_cloud * fire_frac;
	float d_smoke = d_cloud * (1.0 - fire_frac * 0.72) * smoothstep(0.02, 0.16, bu + (1.0 - inner) * 0.45);
	return vec3(d_fire, d_smoke, temp);
}

void fragment() {
	float impact_u = 0.34;
	float bu = (life_u - impact_u) / max(1.0 - impact_u, 0.05);
	if (bu <= 0.002 || bu >= 0.998) {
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

	const int STEPS = 48;
	float dt = (t_exit - t_enter) / float(STEPS);
	float jit = ign(FRAGCOORD.xy + vec2(fract(age * 19.1) * 64.0));

	vec3 accum = vec3(0.0);
	float trans = 1.0;

	for (int i = 0; i < STEPS; i++) {
		float t = t_enter + (float(i) + jit) * dt;
		vec3 p = ro + rd * t;
		vec3 f = eval_blast(p, bu);
		float d_fire = f.x;
		float d_smoke = f.y;
		float temp = f.z;

		if (d_fire + d_smoke > 0.006) {
			vec3 fire_col = mix(edge_color * 1.25, mid_color * 1.90, smoothstep(0.16, 0.52, temp));
			fire_col = mix(fire_col, mix(mid_color, core_color, 0.72) * 2.25, smoothstep(0.64, 0.90, temp));
			fire_col = mix(fire_col, core_color * 2.60, smoothstep(0.92, 1.16, temp));

			vec3 smoke_col = smoke_color * 0.36 + w3_sky * 0.08;
			if (d_smoke > 0.02) {
				vec3 core_pt = vec3(0.0, -0.32 + 0.38 * pow(bu, 0.60), 0.0);
				vec3 to_core = normalize(core_pt - p + vec3(1e-4));
				vec3 f_in = eval_blast(p + to_core * 0.075, bu);
				float occ_in = exp(-f_in.y * 3.8);
				float inner_l = clamp(f_in.x * 1.65, 0.0, 1.0) * occ_in;
				vec3 f_sky = eval_blast(p + vec3(-0.04, 0.08, 0.04), bu);
				float sky_vis = exp(-f_sky.y * 2.8);
				smoke_col = smoke_color * (0.28 + 0.95 * sky_vis) + w3_sky * (0.05 + 0.16 * sky_vis);
				smoke_col += mix(edge_color * 1.35, mid_color * 1.90, f_in.z) * inner_l * 1.28;
			}

			float sigma_f = d_fire * 22.0;
			float sigma_s = d_smoke * 32.0;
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
