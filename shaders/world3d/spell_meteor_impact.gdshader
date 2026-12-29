shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Catastrophic Single-Meteor 3D Pyroclastic Impact Explosion (CombatFx, S5-22, v6).
// Drives 28 sculpted vertex-displaced 3D volcanic blast billows erupting at exact meteor touchdown (u = 0.34):
//   - Role 0 (12 billows): violent radial ground-hugging ring of rolling fire & blast ash surging 2.2m outward!
//   - Role 1 (10 billows): towering central mushrooming volcanic fireball column erupting 2.9m into the night sky!
//   - Role 2 (6 billows): heavy backlit dark volcanic ash & smoke cap curling high above the crater!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.78);
uniform vec3 mid_color : source_color = vec3(1.0, 0.42, 0.04);
uniform vec3 edge_color : source_color = vec3(0.74, 0.09, 0.015);
uniform vec3 smoke_color : source_color = vec3(0.040, 0.032, 0.036);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float radius = 2.25;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;
varying vec3 v_to_axis;
varying float v_u;
varying float v_seed;
varying float v_disp;
varying float v_role;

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

float fbm3(vec3 p) {
	float v = vnoise3(p) * 0.54;
	v += vnoise3(p * 2.18 + vec3(4.2, -3.7, 6.8)) * 0.30;
	v += vnoise3(p * 4.42 + vec3(-5.9, 7.4, -4.3)) * 0.16;
	return v;
}

void vertex() {
	// INSTANCE_CUSTOM: x = azimuth [0..1], y = role (0.0=ground surge, 0.5=fireball column, 1.0=ash cap), z = speed/reach, w = seed
	vec4 r = INSTANCE_CUSTOM;
	float impact_u = 0.34;
	v_role = r.y;
	v_seed = fract(r.x * 13.7 + r.w * 19.1 + phase);

	float delay = r.y * 0.06 + r.w * 0.025;
	float blast_dur = mix(0.46, 0.62, r.y);
	float bu = (life_u - (impact_u + delay)) / blast_dur;
	v_u = clamp(bu, 0.0, 1.0);

	if (bu <= 0.0 || bu >= 1.0) {
		VERTEX = vec3(0.0);
		v_obj = vec3(0.0);
		v_wpos = vec3(0.0);
		v_wnrm = vec3(0.0, 1.0, 0.0);
		v_to_axis = vec3(0.0, 1.0, 0.0);
		v_disp = 0.5;
	} else {
		float ang = r.x * 6.2831853 + phase * 6.2831853;
		float snap = 1.0 - exp(-v_u * 6.2);
		float rise_p = pow(v_u, 0.62);

		vec3 ctr = vec3(0.0);
		float rad = 0.5;
		vec3 aspect = vec3(1.0);
		if (r.y < 0.25) {
			// Ground-hugging radial pyroclastic fire surge rolling across the cobblestones!
			float dist = radius * (0.28 + 0.68 * r.z) * snap;
			float y_h = 0.22 + 0.52 * rise_p * r.z;
			ctr = vec3(cos(ang) * dist, y_h, sin(ang) * dist);
			rad = radius * (0.26 + 0.14 * r.w) * mix(0.35, 1.18, pow(v_u, 0.36));
			aspect = vec3(1.18, 0.78, 1.18);
		} else if (r.y < 0.75) {
			// Towering central volcanic fireball erupting skyward out of the crushed impact crater!
			float dist = radius * 0.34 * r.z * snap;
			float y_h = 0.30 + (1.35 + 1.55 * r.z) * rise_p;
			ctr = vec3(cos(ang) * dist, y_h, sin(ang) * dist);
			rad = radius * (0.30 + 0.16 * r.w) * mix(0.32, 1.24, pow(v_u, 0.38));
			aspect = vec3(0.95, 1.28, 0.95);
		} else {
			// Heavy volcanic mushroom ash cap curling wide above the explosion!
			float dist = radius * (0.32 + 0.42 * r.z) * pow(v_u, 0.55);
			float y_h = 1.10 + (1.45 + 1.15 * r.z) * rise_p;
			ctr = vec3(cos(ang) * dist, y_h, sin(ang) * dist);
			rad = radius * (0.36 + 0.16 * r.w) * mix(0.45, 1.48, pow(v_u, 0.45));
			aspect = vec3(1.22, 0.88, 1.22);
		}

		vec3 n_dir = normalize(NORMAL);
		vec3 np = n_dir * 2.5 + vec3(v_seed * 19.0, -v_u * 5.2, v_seed * 9.0);
		float b1 = vnoise3(np);
		float b2 = vnoise3(np * 2.25 + vec3(b1 * 1.5, -v_u * 3.4, v_seed * 5.0));
		float crest = b1 * 0.60 + b2 * 0.40;
		v_disp = crest;

		vec3 p = ctr + (VERTEX * aspect) * (rad * (0.72 + 0.64 * crest));
		p.y = max(p.y, 0.03);

		VERTEX = p;
		v_obj = n_dir;
		v_wpos = (MODEL_MATRIX * vec4(p, 1.0)).xyz;
		vec3 pert_n = normalize(n_dir + vec3(b1 - 0.5, b2 - 0.5, crest - 0.5) * 0.62);
		v_wnrm = normalize((MODEL_MATRIX * vec4(pert_n, 0.0)).xyz);
		vec3 axis_pt = (MODEL_MATRIX * vec4(0.0, ctr.y * 0.5, 0.0, 1.0)).xyz;
		v_to_axis = normalize(axis_pt - v_wpos + vec3(0.0001));
	}
}

void fragment() {
	if (v_u <= 0.005 || v_u >= 0.995) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.0);

	vec3 np = v_obj * 3.2 + vec3(v_seed * 17.0, -v_u * 4.8, v_seed * 11.0);
	vec3 warp = vec3(
		vnoise3(np + vec3(2.3, 4.1, 1.7)),
		vnoise3(np + vec3(7.1, -v_u * 2.8, 3.9)),
		vnoise3(np + vec3(4.5, 8.2, 6.3))
	) - 0.5;
	float n = fbm3(np + warp * 1.65);
	float fine = vnoise3(np * 3.1 - warp * 1.2 + vec3(3.3, -v_u * 4.0, 5.1));
	float crack = pow(max(1.0 - abs(n * 2.0 - 1.0), 0.0001), 3.1);

	float erode = mix(0.16, 0.86, smoothstep(0.24, 1.0, v_u));
	float shape = smoothstep(erode, erode + 0.14, n * 0.58 + fine * 0.22 + v_disp * 0.26 + ndv * 0.18);
	if (shape < 0.015) {
		discard;
	}

	float face_in = clamp(dot(wn, normalize(v_to_axis)) * 0.65 + 0.35, 0.0, 1.0);
	float ash_bias = smoothstep(0.65, 1.0, v_role);
	float cool = exp(-v_u * mix(3.4, 5.6, ash_bias)) * (1.0 - smoothstep(0.46, 0.84, v_u));
	float heat = clamp(
		cool * (0.78 - 0.42 * ash_bias)
		+ crack * (0.86 * cool + 0.24 * exp(-v_u * 2.4) * (1.0 - ash_bias * 0.6))
		+ face_in * 0.28 * cool
		- fres * 0.76
		+ (fine - 0.5) * 0.24,
		0.0, 1.24
	);

	vec3 fire_rgb = mix(edge_color * 1.45, mid_color * 1.98, smoothstep(0.18, 0.56, heat));
	fire_rgb = mix(fire_rgb, core_color * 2.35, smoothstep(0.84, 1.18, heat));

	float sky_l = clamp(dot(wn, normalize(vec3(-0.35, 0.85, 0.40))) * 0.55 + 0.45, 0.0, 1.0);
	vec3 soot_rgb = smoke_color * (0.26 + 0.78 * sky_l) + w3_sky * (0.07 + 0.18 * sky_l);
	float backlit = face_in * exp(-v_u * 2.6) * (0.32 + 0.68 * crack);
	soot_rgb += mix(edge_color * 1.45, mid_color * 1.90, clamp(backlit * 1.2, 0.0, 1.0)) * backlit * 1.02;

	float fade = smoothstep(0.0, 0.05, v_u) * (1.0 - smoothstep(0.60, 1.0, v_u));
	float fire_w = smoothstep(0.26, 0.62, heat);
	float a_fire = clamp(shape * fire_w * fade * 0.94, 0.0, 0.94);
	float a_soot = clamp(shape * smoothstep(0.08, 0.38, ndv) * fade * (0.84 + 0.10 * ash_bias), 0.0, 0.90);

	vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.84) * (soot_rgb * a_soot);
	float alpha = a_fire + (1.0 - a_fire) * a_soot;
	ALBEDO = premul * power;
	ALPHA = clamp(alpha * min(power, 1.0), 0.0, 0.95);
	PREMUL_ALPHA_FACTOR = 1.0;
}
