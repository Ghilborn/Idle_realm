shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 True 3D Volumetric Raymarched Meteor Comet Tail (CombatFx, S5-22, v7.1).
// Single 12-triangle oriented box aligned dead-on along the compact asteroid's plunging flight path,
// raymarched in 40 jittered steps through our full-range 64x64x64 Perlin-Worley + Curl 3D fluid noise
// with HIGH optical density, roaring swirling wake flames & 3D-lit billowing charcoal reentry smoke!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform sampler3D vol_noise : filter_linear, repeat_enable;
uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.82);
uniform vec3 mid_color : source_color = vec3(1.0, 0.38, 0.03);
uniform vec3 edge_color : source_color = vec3(0.68, 0.06, 0.01);
uniform vec3 smoke_color : source_color = vec3(0.040, 0.034, 0.038);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float ground_y = 0.0;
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

// Local +Z = trailing back up into the night sky (z01 = 0 at asteroid nose -> 1 at 5.5m rear wake!)
vec3 eval_tail(vec3 p, float post_u, float fade_env) {
	float z01 = clamp(p.z + 0.5, 0.0, 1.0);
	if (z01 <= 0.018 || z01 >= 0.994) {
		return vec3(0.0);
	}

	float flow_t = age * mix(2.8, 0.55, smoothstep(0.0, 0.25, post_u));
	float twist = z01 * 6.4 - flow_t * 1.6 + phase * 6.2831853;
	float ct = cos(twist);
	float st = sin(twist);
	vec2 rp = vec2(p.x * ct - p.y * st, p.x * st + p.y * ct);

	// 1. BOLD 3D Curl displacement widening from tight aerodynamic collar -> roaring turbulent vortex wake!
	vec3 w_uvw = vec3(rp.x * 1.25, rp.y * 1.25, z01 * 1.85 - flow_t * 0.72) + vec3(phase * 4.3);
	vec4 w = texture(vol_noise, w_uvw);
	vec3 curl = (vec3(w.b, w.a, w.r) - 0.5) * mix(0.14, 0.58, pow(z01, 0.68));

	// 2. Two-octave full-range Perlin-Worley fiery eddies & billowing reentry smoke!
	vec3 n_uvw = vec3(rp.x * 1.75, rp.y * 1.75, z01 * 2.45 - flow_t * 1.15) + curl * 0.45 + vec3(phase * 2.1);
	vec4 n1 = texture(vol_noise, n_uvw);
	vec4 n2 = texture(vol_noise, n_uvw * 2.15 + vec3(0.29, 0.61, -flow_t * 0.95) - curl * 0.25);
	float billow = n1.r * 0.60 + n1.g * 0.26 + n2.g * 0.14;

	vec2 wxy = p.xy + curl.xy * mix(0.16, 0.46, z01);
	float r = length(wxy);
	float expand = 1.0 + post_u * 0.62;
	float r_fire = mix(0.16, 0.27, pow(z01, 0.62)) * mix(1.0, 0.55, smoothstep(0.45, 0.85, z01));
	float r_smoke = mix(0.19, 0.44, pow(z01, 0.60)) * expand;

	float nose_in = smoothstep(0.02, 0.08, z01);
	float tail_out = 1.0 - smoothstep(0.76, 0.99, z01);

	// Roaring supersonic flame wake (carved crisp by Perlin-Worley billows, cools smoothly after touchdown!)
	float fire_cool = 1.0 - smoothstep(0.0, 0.24, post_u);
	float fire_z = (1.0 - smoothstep(0.20, 0.64, z01 + (billow - 0.5) * 0.30)) * fire_cool;
	float sdf_f = (r_fire - r) / max(r_fire, 0.04) + (billow - 0.50) * 1.35;
	float d_fire = smoothstep(0.16 + z01 * 0.26, 0.32 + z01 * 0.26, sdf_f) * nose_in * fire_z * fade_env;

	// Sleek translucent backlit vapor & ember trail nested INSIDE the 4 sculpted 3D plasma slipstream ribbons!
	float sm_in = smoothstep(0.14, 0.34, z01 + post_u * 0.42);
	float sdf_s = (r_smoke - r) / max(r_smoke, 0.05) + (billow - 0.50) * 1.25;
	float s_th = mix(0.28, 0.72, smoothstep(0.25, 1.0, post_u));
	float d_smoke = smoothstep(s_th, s_th + 0.22, sdf_s) * sm_in * tail_out * fade_env * (1.0 - smoothstep(0.72, 1.0, post_u));

	// High-contrast temperature: blinding plasma bow-shock -> rich molten orange -> crimson wisps
	float inner = clamp(1.0 - r / max(r_fire * 0.95, 0.04), 0.0, 1.0);
	float z_heat = 1.0 - smoothstep(0.04, 0.54, z01);
	float ridge = pow(max(1.0 - abs(n1.r * 2.0 - 1.0), 0.0001), 2.2);
	float temp = clamp(
		(inner * 0.42 + z_heat * 0.42 + ridge * 0.42 + n2.g * 0.22 - 0.22) * fire_cool,
		0.0, 1.15
	);
	return vec3(d_fire, d_smoke, temp);
}

void fragment() {
	if (life_u <= 0.002 || life_u >= 0.96) {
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

	float impact_u = 0.34;
	float post_u = clamp((life_u - impact_u) / 0.58, 0.0, 1.0);
	float fade_env = smoothstep(0.0, 0.04, life_u) * (1.0 - smoothstep(0.84, 0.96, life_u));

	const int STEPS = 48;
	float dt = (t_exit - t_enter) / float(STEPS);
	float jit = ign(FRAGCOORD.xy + vec2(fract(age * 21.7) * 64.0));

	vec3 accum = vec3(0.0);
	float trans = 1.0;

	for (int i = 0; i < STEPS; i++) {
		float t = t_enter + (float(i) + jit) * dt;
		vec3 p = ro + rd * t;

		float wy = (MODEL_MATRIX * vec4(p, 1.0)).y;
		if (wy < ground_y + 0.04) {
			continue;
		}

		vec3 f = eval_tail(p, post_u, fade_env);
		float d_fire = f.x;
		float d_smoke = f.y;
		float temp = f.z;

		if (d_fire + d_smoke > 0.008) {
			vec3 fire_col = mix(edge_color * 1.15, mid_color * 1.85, smoothstep(0.16, 0.52, temp));
			fire_col = mix(fire_col, mix(mid_color, core_color, 0.72) * 2.20, smoothstep(0.64, 0.90, temp));
			fire_col = mix(fire_col, core_color * 2.65, smoothstep(0.92, 1.14, temp));

			// True 3D sculpted smoke shading: firelight glow from meteor axis + cool moonlit billow rims!
			vec3 smoke_col = smoke_color * 0.45 + w3_sky * 0.10;
			if (d_smoke > 0.02) {
				vec3 to_hot = normalize(vec3(-p.x, -p.y, -0.45) + vec3(1e-4));
				vec3 f_in = eval_tail(p + to_hot * 0.075, post_u, fade_env);
				float occ_in = exp(-f_in.y * 3.2);
				float glow = clamp(f_in.x * 1.45, 0.0, 1.0) * occ_in;
				// Secondary moonlit-sky directional shadow tap so dark smoke has crisp 3D volume!
				vec3 f_sky = eval_tail(p + vec3(-0.04, 0.07, 0.03), post_u, fade_env);
				float sky_vis = exp(-f_sky.y * 2.4);
				smoke_col = smoke_color * (0.35 + 1.05 * sky_vis) + w3_sky * (0.06 + 0.18 * sky_vis);
				smoke_col += mix(edge_color * 1.35, mid_color * 1.85, f_in.z) * glow * 1.15;
			}

			float sigma_f = d_fire * 18.0;
			float sigma_s = d_smoke * 12.5;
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
