shader_type spatial;
// Secondary 3D toroidal rising dark volcanic smoke ring (CombatFx, S5-22, v10).
// 10 sculpted 3D displaced smoke spheres rolling outward & curling upward around the blast base,
// brightly lit molten orange on their undersides facing the detonation while outer crests stay dark soot!
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform float w3_voxel;

uniform vec3 mid_color : source_color = vec3(1.0, 0.42, 0.04);
uniform vec3 edge_color : source_color = vec3(0.76, 0.08, 0.012);
uniform vec3 smoke_color : source_color = vec3(0.052, 0.040, 0.044);

instance uniform float power = 1.0;
instance uniform float burst_u = 0.0;   // 0..1 smoke lifetime (~1.05s)
instance uniform float age = 0.0;
instance uniform float spread = 0.78;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;
varying vec3 v_to_core;
varying float v_u;
varying float v_seed;

float billow3(vec3 p) {
	float v = sin(p.x * 1.6 + cos(p.y * 1.8 + p.z * 1.4)) * 0.44;
	v += cos(p.y * 2.2 - sin(p.z * 1.9 - p.x * 1.5)) * 0.34;
	vec3 q = p * 2.05 + vec3(2.9, -3.1, 4.7);
	v += sin(q.z * 1.8 + cos(q.x * 2.1 - q.y * 1.7)) * 0.22;
	return v * 0.5 + 0.5;
}

void vertex() {
	// Local frame (Basis.looking_at(bolt_dir, UP)): +Z is shooting BACKWARD off the impact wall, XY is wall plane!
	vec4 r = INSTANCE_CUSTOM;  // x: wall angle, y: role (<0.5 wall-splash fan, >=0.5 back-shooting rebound plume), z: speed, w: seed
	bool is_rebound = r.y >= 0.5;
	float delay = 0.04 + r.w * 0.09;
	float u = clamp((burst_u - delay) / max(1.0 - delay, 0.1), 0.0, 1.0);
	v_u = u;
	v_seed = fract(r.w * 9.17 + phase);

	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float drag = 1.0 - exp(-u * 4.6);
	vec3 ctr;
	if (!is_rebound) {
		// Wall-splash smoke rolling radially outward along the impact plane + rising!
		float fan_d = spread * (0.48 + 0.68 * r.z) * drag;
		ctr = vec3(cos(ang) * fan_d, (sin(ang) * 0.72 + 0.36) * fan_d + spread * 0.45 * u, spread * (0.12 + 0.36 * r.w) * drag);
	} else {
		// Back-rolling volcanic smoke billowing violently BACKWARD along +Z toward the caster before curling upward!
		float jet_u = (r.y - 0.5) * 2.0;
		float back_z = spread * (0.85 + 1.65 * r.z) * drag;
		float cone_r = spread * (0.22 + 0.52 * jet_u) * pow(max(u, 0.0001), 0.68);
		float rise = spread * (0.24 + 0.85 * jet_u) * pow(max(u, 0.0001), 1.05);
		ctr = vec3(cos(ang) * cone_r, sin(ang) * cone_r * 0.65 + rise, back_z);
	}

	vec3 n_dir = normalize(NORMAL);
	vec3 np = n_dir * 2.1 + vec3(v_seed * 11.3, -u * 2.2 + v_seed * 6.7, -u * 2.6 + v_seed * 4.1);
	float b = billow3(np);
	float rad = spread * (0.24 + 0.18 * r.w) * mix(0.45, 1.38, pow(max(u, 0.0001), 0.48));
	vec3 local_pos = ctr + VERTEX * (rad * (0.85 + 0.38 * b));
	local_pos.z = max(local_pos.z, -0.04 * spread);

	v_obj = n_dir;
	v_wpos = (MODEL_MATRIX * vec4(local_pos, 1.0)).xyz;
	v_wnrm = normalize((MODEL_MATRIX * vec4(n_dir, 0.0)).xyz);
	vec3 heart = (MODEL_MATRIX * vec4(0.0, 0.05 * spread, 0.22 * spread, 1.0)).xyz;
	v_to_core = normalize(heart - v_wpos + vec3(0.0001));
	VERTEX = local_pos;
}

void fragment() {
	if (v_u <= 0.001 || v_u >= 0.999) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 view_w = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, view_w), 0.0, 1.0);

	vec3 np = v_obj * 2.4 + vec3(v_seed * 17.1, -v_u * 2.4, v_seed * 8.3);
	float n1 = billow3(np);
	float n2 = billow3(np * 2.1 + vec3(n1 * 1.2, -v_u * 1.5, n1 * 0.9));
	float n = n1 * 0.62 + n2 * 0.38;

	float erode = smoothstep(0.28, 0.98, v_u) * 0.72;
	float puff = smoothstep(erode, erode + 0.24, n * 0.72 + ndv * 0.46);
	if (puff < 0.015) {
		discard;
	}

	float sky_l = clamp(dot(wn, normalize(vec3(-0.32, 0.85, 0.42))) * 0.55 + 0.45, 0.0, 1.0);
	float face_c = clamp(dot(wn, normalize(v_to_core)) * 0.65 + 0.35, 0.0, 1.0);
	float fire_life = exp(-v_u * 4.0) * (1.0 - smoothstep(0.38, 0.76, v_u));

	vec3 col = smoke_color * (0.30 + 0.78 * sky_l) + w3_sky * (0.12 + 0.22 * sky_l);
	col += mix(edge_color * 1.4, mid_color * 2.0, fire_life) * face_c * fire_life * (0.35 + 0.65 * n2) * 1.25;

	float fade = smoothstep(0.0, 0.12, v_u) * (1.0 - smoothstep(0.58, 1.0, v_u));
	ALBEDO = col;
	ALPHA = clamp(puff * smoothstep(0.08, 0.48, ndv) * fade * 0.76 * min(power, 1.0), 0.0, 0.84);
}
