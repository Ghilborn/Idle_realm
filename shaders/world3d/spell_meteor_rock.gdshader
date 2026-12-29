shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Single Hero Meteor Asteroid + Shattered Bouncing Meteorite Chunks (CombatFx, S5-22, v6).
// Instance 0 (custom.w >= 0.5): ONE colossal craggy volcanic basalt asteroid plunging diagonally out of the
//   night sky with recessed glowing magma veins & incandescent atmospheric bow-shock heating on its leading nose!
// Instances 1..20 (custom.w < 0.5): 20 angular red-hot meteorite rubble chunks blasting out of the impact
//   crater on touchdown (u >= impact_u), tumbling & bouncing across cobblestones under gravity as they cool!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.78);
uniform vec3 mid_color : source_color = vec3(1.0, 0.42, 0.04);
uniform vec3 edge_color : source_color = vec3(0.74, 0.09, 0.015);
uniform vec3 rock_color : source_color = vec3(0.064, 0.048, 0.046);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float radius = 2.25;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;
varying float v_alpha;
varying float v_seed;
varying float v_crag;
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
	// INSTANCE_CUSTOM:
	//   Hero asteroid (w > 0.5): x=0, y=0, z=0, w=1.0
	//   Shatter chunk (w <= 0.5): x=az [0..1], y=speed [0..1], z=size [0..1], w=seed * 0.45
	vec4 r = INSTANCE_CUSTOM;
	float impact_u = 0.34;
	float is_hero = r.w > 0.5 ? 1.0 : 0.0;
	v_is_hero = is_hero;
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
			v_crag = 0.5;
		} else {
			float fc = clamp(fu, 0.0, 1.0);
			vec3 sky_off = vec3(-4.2, 10.6, -2.6);
			vec3 landing = vec3(0.0, 0.24, 0.0);
			vec3 ctr = mix(landing + sky_off, landing, pow(fc, 1.32));

			// Colossal sculpted craggy volcanic asteroid (0.52m base, jagged faceted ridges!)
			vec3 n_dir = normalize(NORMAL);
			float c1 = vnoise3(n_dir * 2.1 + vec3(v_seed * 15.0, v_seed * 8.0, v_seed * 21.0));
			float c2 = vnoise3(n_dir * 4.8 + vec3(v_seed * 7.0, c1 * 2.2, v_seed * 13.0));
			float c3 = vnoise3(n_dir * 9.2 + vec3(c2 * 1.8, v_seed * 11.0, c1 * 1.5));
			// Deep angular crater pockets & sharp basalt ridges
			float crag = clamp(c1 * 0.56 + c2 * 0.28 + c3 * 0.16, 0.0, 1.0);
			float facet = smoothstep(0.24, 0.78, crag);
			v_crag = crag;

			vec3 aspect = vec3(1.16, 0.84, 0.98);
			vec3 p = (VERTEX * aspect) * (0.52 * (0.62 + 0.66 * facet));

			// Heavy menacing physical asteroid tumble!
			float rx = fc * 5.2 + phase * 6.283;
			float ry = fc * 3.8 + phase * 3.141;
			float cx = cos(rx); float sx = sin(rx);
			float cy = cos(ry); float sy = sin(ry);
			vec3 p1 = vec3(p.x, p.y * cx - p.z * sx, p.y * sx + p.z * cx);
			vec3 p2 = vec3(p1.x * cy + p1.z * sy, p1.y, -p1.x * sy + p1.z * cy);

			vec3 pert_n = normalize(n_dir + vec3(c1 - 0.5, c2 - 0.5, c3 - 0.5) * 1.15);
			vec3 n1 = vec3(pert_n.x, pert_n.y * cx - pert_n.z * sx, pert_n.y * sx + pert_n.z * cx);
			vec3 n2 = normalize(vec3(n1.x * cy + n1.z * sy, n1.y, -n1.x * sy + n1.z * cy));

			VERTEX = ctr + p2;
			v_obj = n_dir;
			v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
			v_wnrm = normalize((MODEL_MATRIX * vec4(n2, 0.0)).xyz);
			v_alpha = smoothstep(0.0, 0.06, fc);
			v_cool = 1.0;
		}
	} else {
		// Shattered meteorite rubble chunks blasting out from the crater on touchdown & bouncing!
		float du = (life_u - impact_u) / max(1.0 - impact_u, 0.1);
		if (du <= 0.0 || du >= 1.0) {
			v_alpha = 0.0;
			v_cool = 0.0;
			VERTEX = vec3(0.0);
			v_obj = vec3(0.0);
			v_wpos = vec3(0.0);
			v_wnrm = vec3(0.0, 1.0, 0.0);
			v_crag = 0.5;
		} else {
			float t_s = du * 1.48; // seconds post-impact
			float az = r.x * 6.2831853 + phase * 6.2831853;
			float v_h = mix(1.25, 3.35, r.y) * (radius / 2.25);
			float v_y = mix(2.4, 5.2, fract(r.y * 2.3 + r.z));
			float grav = 10.8;

			// Exact parabolic flight with crisp first & second cobblestone bounce!
			float t1 = 2.0 * v_y / grav;
			float y_h = 0.0;
			float drag_x = 0.0;
			if (t_s < t1) {
				y_h = max(v_y * t_s - 0.5 * grav * t_s * t_s, 0.0);
				drag_x = v_h * t_s;
			} else {
				float dt2 = t_s - t1;
				float vy2 = v_y * 0.38;
				float t2 = 2.0 * vy2 / grav;
				if (dt2 < t2) {
					y_h = max(vy2 * dt2 - 0.5 * grav * dt2 * dt2, 0.0);
					drag_x = v_h * t1 + v_h * 0.45 * dt2;
				} else {
					y_h = 0.0;
					drag_x = v_h * t1 + v_h * 0.45 * t2 + v_h * 0.14 * min(dt2 - t2, 0.35);
				}
			}

			float sz = mix(0.075, 0.19, r.z);
			vec3 ctr = vec3(cos(az) * drag_x, y_h + sz * 0.55, sin(az) * drag_x);

			vec3 n_dir = normalize(NORMAL);
			float c1 = vnoise3(n_dir * 2.8 + vec3(v_seed * 17.0));
			v_crag = c1;
			vec3 p = (VERTEX * vec3(1.22, 0.72, 0.94)) * (sz * (0.65 + 0.65 * c1));

			// Tumble rapidly while airborne, settle on stones after bounce!
			float spin_t = min(t_s, t1 + 0.38);
			float rx = spin_t * (9.0 + 7.0 * r.y) + v_seed * 6.283;
			float ry = spin_t * (7.0 + 6.0 * r.z) + r.x * 6.283;
			float cx = cos(rx); float sx = sin(rx);
			float cy = cos(ry); float sy = sin(ry);
			vec3 p1 = vec3(p.x, p.y * cx - p.z * sx, p.y * sx + p.z * cx);
			vec3 p2 = vec3(p1.x * cy + p1.z * sy, p1.y, -p1.x * sy + p1.z * cy);

			vec3 pert_n = normalize(n_dir + vec3(c1 - 0.5) * 0.9);
			vec3 n1 = vec3(pert_n.x, pert_n.y * cx - pert_n.z * sx, pert_n.y * sx + pert_n.z * cx);
			vec3 n2 = normalize(vec3(n1.x * cy + n1.z * sy, n1.y, -n1.x * sy + n1.z * cy));

			VERTEX = ctr + p2;
			v_obj = n_dir;
			v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
			v_wnrm = normalize((MODEL_MATRIX * vec4(n2, 0.0)).xyz);
			v_alpha = smoothstep(0.0, 0.03, du) * (1.0 - smoothstep(0.76, 1.0, du));
			v_cool = clamp(1.0 - du * 1.15, 0.0, 1.0);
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
	float fres = pow(1.0 - ndv, 2.3);

	vec3 key_d = normalize(vec3(-0.50, 0.72, 0.48));
	vec3 fall_d = normalize(vec3(4.2, -10.6, 2.6));
	float key_l = clamp(dot(wn, key_d), 0.0, 1.0);
	float nose_heat = v_is_hero > 0.5 ? clamp(dot(wn, fall_d), 0.0, 1.0) : 0.0;
	float wake_rim = v_is_hero > 0.5 ? clamp(dot(wn, -fall_d), 0.0, 1.0) : 0.2;

	// Deep recessed incandescent magma veins inside angular basalt fissures
	float n1 = vnoise3(v_obj * 4.5 + vec3(v_seed * 17.0));
	float n2 = vnoise3(v_obj * 10.5 + vec3(v_seed * 9.0, n1 * 1.8, 3.1));
	float crevice = 1.0 - smoothstep(0.28, 0.62, v_crag);
	float fissure = pow(max(1.0 - abs(n1 * 2.0 - 1.0), 0.0001), 4.4) * (0.50 + 0.75 * crevice);

	// Real 3D chiseled obsidian/basalt stone shading
	vec3 basalt = rock_color * (0.24 + 1.25 * key_l) * (0.68 + 0.54 * n2) + w3_sky * (0.05 + 0.14 * key_l);
	// Warm firelight bounce from surrounding plasma wake / impact crater!
	basalt += edge_color * (wake_rim * 0.42 + fres * 0.68 + nose_heat * 0.72) * (0.35 + 0.65 * v_cool);

	// Superheated white-gold bow-shock nose on plunging hero asteroid + glowing molten cracks
	float bow = pow(nose_heat, 2.1) * (0.62 + 0.48 * n2) * v_is_hero;
	float lava = clamp((fissure * 1.32 + bow * 1.15) * (0.28 + 0.72 * v_cool), 0.0, 1.25);
	vec3 magma = mix(edge_color * 1.50, mid_color * 2.05, smoothstep(0.24, 0.64, lava));
	magma = mix(magma, core_color * 2.55, smoothstep(0.80, 1.16, lava));

	float glow_w = smoothstep(0.36, 0.76, lava);
	vec3 col = mix(basalt, magma, glow_w);

	ALBEDO = col * v_alpha * power;
	ALPHA = v_alpha;
	PREMUL_ALPHA_FACTOR = 1.0;
}
