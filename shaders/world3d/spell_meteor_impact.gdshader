shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 100% 3D Pyroclastic Meteor Touchdown Explosions (CombatFx, S5-22, v5).
// Drives 36 sculpted vertex-displaced 3D spheres (3 boiling billows per meteor touchdown, 1 draw call!)
// that erupt 3-dimensionally upward off the cobblestones scaled proportionally to each meteor's varied size!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.78);
uniform vec3 mid_color : source_color = vec3(1.0, 0.42, 0.04);
uniform vec3 edge_color : source_color = vec3(0.74, 0.09, 0.015);
uniform vec3 smoke_color : source_color = vec3(0.042, 0.032, 0.036);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float radius = 2.4;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;
varying float v_u;
varying float v_seed;
varying float v_disp;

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
	// INSTANCE_CUSTOM: x = meteor az, y = meteor rad, z = hit_u (touchdown time), w = packed(size_w + lobe_id)
	vec4 r = INSTANCE_CUSTOM;
	float lobe_id = floor(r.w);            // 0, 1, 2 (3 3D lobes per meteor impact!)
	float sz_w = fract(r.w);               // 0..1 meteor size weight!
	v_seed = fract(r.x * 13.7 + lobe_id * 0.37 + phase);

	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float dist = sqrt(r.y) * radius * 0.88;
	vec3 landing = vec3(cos(ang) * dist, 0.05, sin(ang) * dist);

	float blast_dur = mix(0.28, 0.44, sz_w);
	float bu = (life_u - r.z) / blast_dur;
	v_u = clamp(bu, 0.0, 1.0);

	if (bu <= 0.0 || bu >= 1.0) {
		VERTEX = vec3(0.0);
		v_obj = vec3(0.0);
		v_wpos = vec3(0.0);
		v_wnrm = vec3(0.0, 1.0, 0.0);
		v_disp = 0.5;
	} else {
		// Explosion scale directly matches the falling boulder's varied size!
		float blast_r = mix(0.28, 0.88, pow(sz_w, 1.15));
		float snap = 1.0 - exp(-v_u * 6.8);
		float la = lobe_id * 2.094395 + v_seed * 6.283;
		float off_r = (lobe_id < 0.5 ? 0.12 : 0.46) * blast_r * snap;
		float rise = (lobe_id < 0.5 ? 0.55 : 0.32) * blast_r * pow(v_u, 0.65);
		vec3 ctr = landing + vec3(cos(la) * off_r, rise, sin(la) * off_r);

		vec3 n_dir = normalize(NORMAL);
		float b1 = vnoise3(n_dir * 2.6 + vec3(v_seed * 19.0, -v_u * 4.5, v_seed * 9.0));
		float b2 = vnoise3(n_dir * 5.2 + vec3(b1 * 1.4, -v_u * 3.0, v_seed * 5.0));
		float crest = b1 * 0.62 + b2 * 0.38;
		v_disp = crest;

		float rad = blast_r * (lobe_id < 0.5 ? 0.58 : 0.46) * mix(0.32, 1.15, pow(v_u, 0.40));
		vec3 p = ctr + VERTEX * (rad * (0.76 + 0.58 * crest));
		p.y = max(p.y, 0.02);

		VERTEX = p;
		v_obj = n_dir;
		v_wpos = (MODEL_MATRIX * vec4(p, 1.0)).xyz;
		v_wnrm = normalize((MODEL_MATRIX * vec4(normalize(n_dir + vec3(b1 - 0.5, b2 - 0.5, crest - 0.5) * 0.55), 0.0)).xyz);
	}
}

void fragment() {
	if (v_u <= 0.005 || v_u >= 0.995) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.1);

	vec3 np = v_obj * 3.2 + vec3(v_seed * 17.0, -v_u * 4.2, v_seed * 11.0);
	float n1 = vnoise3(np);
	float n2 = vnoise3(np * 2.3 + vec3(n1 * 1.3, -v_u * 2.8, 4.1));
	float n = n1 * 0.60 + n2 * 0.40;
	float crack = pow(max(1.0 - abs(n * 2.0 - 1.0), 0.0001), 3.0);

	float erode = mix(0.14, 0.84, smoothstep(0.24, 1.0, v_u));
	float shape = smoothstep(erode, erode + 0.16, n * 0.66 + v_disp * 0.28 + ndv * 0.20);
	if (shape < 0.015) {
		discard;
	}

	float cool = exp(-v_u * 4.4);
	float heat = clamp(cool * 0.72 + crack * (0.82 * cool + 0.22 * exp(-v_u * 2.2)) - fres * 0.72, 0.0, 1.25);
	vec3 fire_rgb = mix(edge_color * 1.55, mid_color * 2.15, smoothstep(0.18, 0.58, heat));
	fire_rgb = mix(fire_rgb, core_color * 2.45, smoothstep(0.82, 1.15, heat));

	float sky_l = clamp(dot(wn, normalize(vec3(-0.35, 0.85, 0.40))) * 0.55 + 0.45, 0.0, 1.0);
	vec3 soot_rgb = smoke_color * (0.28 + 0.78 * sky_l) + w3_sky * (0.08 + 0.18 * sky_l);
	soot_rgb += mix(edge_color * 1.4, mid_color * 1.9, cool) * cool * (0.35 + 0.65 * crack) * 0.95;

	float fade = smoothstep(0.0, 0.05, v_u) * (1.0 - smoothstep(0.62, 1.0, v_u));
	float fire_w = smoothstep(0.26, 0.64, heat);
	float a_fire = clamp(shape * fire_w * fade * 0.94, 0.0, 0.94);
	float a_soot = clamp(shape * smoothstep(0.08, 0.38, ndv) * fade * 0.86, 0.0, 0.88);
	vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.84) * (soot_rgb * a_soot);
	float alpha = a_fire + (1.0 - a_fire) * a_soot;
	ALBEDO = premul * power;
	ALPHA = clamp(alpha * min(power, 1.0), 0.0, 0.95);
	PREMUL_ALPHA_FACTOR = 1.0;
}
