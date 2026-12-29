shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Sculpted 3D Tumbling Molten Meteor Boulders (CombatFx, S5-22, v4).
// 12 craggy 3D displaced volcanic asteroid rocks plunging steeply out of the dark night sky (ZERO floating sky portal!),
// spinning physically with dark charred basalt crust, searing incandescent magma fissures across their nose,
// and bursting into fiery molten debris on cobblestone touchdown!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.78);
uniform vec3 mid_color : source_color = vec3(1.0, 0.44, 0.05);
uniform vec3 edge_color : source_color = vec3(0.74, 0.09, 0.015);
uniform vec3 rock_color : source_color = vec3(0.055, 0.042, 0.044);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float radius = 2.4;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;
varying float v_u;
varying float v_alpha;
varying float v_seed;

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
	// INSTANCE_CUSTOM: x = azimuth, y = radial frac, z = spawn delay [0..1], w = rock size/seed
	vec4 r = INSTANCE_CUSTOM;
	v_seed = fract(r.w * 9.31 + phase);
	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float dist = sqrt(r.y) * radius * 0.86;
	vec3 landing = vec3(cos(ang) * dist, 0.06, sin(ang) * dist);

	float spawn_u = r.z * 0.56;
	float fall_dur = 0.24;
	float fu = (life_u - spawn_u) / fall_dur;
	v_u = clamp(fu, 0.0, 1.0);

	if (fu <= 0.0 || fu >= 1.02) {
		v_alpha = 0.0;
		VERTEX = vec3(0.0);
		v_obj = vec3(0.0);
		v_wpos = vec3(0.0);
		v_wnrm = vec3(0.0, 1.0, 0.0);
	} else {
		// Plunging steeply diagonally out of the dark night sky!
		vec3 sky_off = vec3(-2.8, 7.6, -1.9);
		vec3 ctr = mix(landing + sky_off, landing, pow(v_u, 1.42));

		// Craggy irregular asteroid displacement + rapid 3D rock tumble!
		vec3 n_dir = normalize(NORMAL);
		float crag = vnoise3(n_dir * 2.6 + vec3(v_seed * 13.0, v_seed * 7.0, v_seed * 19.0));
		float sz = (0.19 + 0.13 * r.w) * (0.72 + 0.52 * crag);
		vec3 p = VERTEX * sz;

		float rx = v_u * 8.5 + r.w * 6.283;
		float ry = v_u * 6.2 + r.x * 6.283;
		float cx = cos(rx); float sx = sin(rx);
		float cy = cos(ry); float sy = sin(ry);
		vec3 p1 = vec3(p.x, p.y * cx - p.z * sx, p.y * sx + p.z * cx);
		vec3 p2 = vec3(p1.x * cy + p1.z * sy, p1.y, -p1.x * sy + p1.z * cy);
		vec3 n1 = vec3(n_dir.x, n_dir.y * cx - n_dir.z * sx, n_dir.y * sx + n_dir.z * cx);
		vec3 n2 = normalize(vec3(n1.x * cy + n1.z * sy, n1.y, -n1.x * sy + n1.z * cy));

		VERTEX = ctr + p2;
		v_obj = n_dir;
		v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		v_wnrm = normalize((MODEL_MATRIX * vec4(n2, 0.0)).xyz);
		v_alpha = smoothstep(0.0, 0.10, v_u);
	}
}

void fragment() {
	if (v_alpha <= 0.01) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.2);

	// High-contrast charred basalt rock with deep glowing molten magma cracks & blazing leading nose!
	float n1 = vnoise3(v_obj * 3.8 + vec3(v_seed * 17.0));
	float n2 = vnoise3(v_obj * 8.2 + vec3(v_seed * 9.0, n1 * 2.0, 3.1));
	float fissure = pow(max(1.0 - abs(n1 * 2.0 - 1.0), 0.0001), 3.6);
	float fine_crack = pow(max(1.0 - abs(n2 * 2.0 - 1.0), 0.0001), 4.2) * 0.65;

	// Atmospheric reentry heating on the bottom/leading face of the meteor!
	vec3 fall_d = normalize(vec3(2.8, -7.6, 1.9));
	float nose_heat = clamp(dot(wn, fall_d) * 0.75 + 0.25, 0.0, 1.0);

	float lava = clamp(fissure * 1.05 + fine_crack * 0.85 + nose_heat * 0.42 + fres * 0.28, 0.0, 1.18);
	vec3 basalt = rock_color * (0.38 + 0.52 * n2) + w3_sky * 0.08;
	vec3 magma = mix(edge_color * 1.50, mid_color * 1.95, smoothstep(0.28, 0.68, lava));
	magma = mix(magma, core_color * 2.15, smoothstep(0.86, 1.15, lava));

	float glow_w = smoothstep(0.42, 0.80, lava);
	vec3 col = mix(basalt, magma, glow_w);

	ALBEDO = col * v_alpha * power;
	ALPHA = v_alpha;
	PREMUL_ALPHA_FACTOR = 1.0;
}
