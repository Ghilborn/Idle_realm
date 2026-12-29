shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 100% 3D Sculpted Tumbling Volcanic Meteor Boulders (CombatFx, S5-22, v5).
// Dramatic 3.8x size variation (tiny molten rock shards -> medium chunks -> massive craggy hero meteors!),
// real 3D directional rock-facet shading on dark charred volcanic basalt crust, recessed glowing magma
// veins, and hot atmospheric reentry glow on the plunging nose (ZERO 2D flatness!).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.78);
uniform vec3 mid_color : source_color = vec3(1.0, 0.42, 0.04);
uniform vec3 edge_color : source_color = vec3(0.74, 0.09, 0.015);
uniform vec3 rock_color : source_color = vec3(0.068, 0.052, 0.050);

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
varying float v_crag;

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
	// INSTANCE_CUSTOM: x = azimuth, y = radial frac, z = spawn delay [0..1], w = varied meteor size [0..1]!
	vec4 r = INSTANCE_CUSTOM;
	v_seed = fract(r.x * 13.7 + r.y * 7.3 + phase);
	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float dist = sqrt(r.y) * radius * 0.88;
	vec3 landing = vec3(cos(ang) * dist, 0.08, sin(ang) * dist);

	float spawn_u = r.z * 0.54;
	float fall_dur = mix(0.21, 0.27, r.w);
	float fu = (life_u - spawn_u) / fall_dur;
	v_u = clamp(fu, 0.0, 1.0);

	if (fu <= 0.0 || fu >= 1.02) {
		v_alpha = 0.0;
		VERTEX = vec3(0.0);
		v_obj = vec3(0.0);
		v_wpos = vec3(0.0);
		v_wnrm = vec3(0.0, 1.0, 0.0);
		v_crag = 0.5;
	} else {
		// Steep dramatic diagonal plunge out of the dark night sky!
		vec3 sky_off = vec3(-2.85, 7.8, -1.95);
		vec3 ctr = mix(landing + sky_off, landing, pow(v_u, 1.40));

		// Dramatic 3.8x meteor size variety: 0.11m jagged shards -> 0.24m chunks -> 0.42m huge hero boulders!
		float sz_base = mix(0.11, 0.42, pow(r.w, 1.35));
		vec3 n_dir = normalize(NORMAL);
		// Sharp chiseled craggy asteroid rock silhouette!
		float c1 = vnoise3(n_dir * 2.4 + vec3(v_seed * 15.0, v_seed * 8.0, v_seed * 21.0));
		float c2 = vnoise3(n_dir * 5.2 + vec3(v_seed * 7.0, c1 * 2.0, v_seed * 13.0));
		float crag = c1 * 0.68 + c2 * 0.32;
		v_crag = crag;

		// Slightly irregular non-spherical rock proportions (elongated angular meteor chunks!)
		vec3 aspect = vec3(1.12, 0.86, 0.96);
		vec3 p = (VERTEX * aspect) * (sz_base * (0.64 + 0.68 * crag));

		// Rapid physical 3D rock tumble!
		float rx = v_u * (6.5 + 7.5 * (1.0 - r.w)) + r.w * 6.283;
		float ry = v_u * (4.8 + 6.2 * (1.0 - r.w)) + r.x * 6.283;
		float cx = cos(rx); float sx = sin(rx);
		float cy = cos(ry); float sy = sin(ry);
		vec3 p1 = vec3(p.x, p.y * cx - p.z * sx, p.y * sx + p.z * cx);
		vec3 p2 = vec3(p1.x * cy + p1.z * sy, p1.y, -p1.x * sy + p1.z * cy);

		vec3 pert_n = normalize(n_dir + vec3(c1 - 0.5, c2 - 0.5, crag - 0.5) * 0.85);
		vec3 n1 = vec3(pert_n.x, pert_n.y * cx - pert_n.z * sx, pert_n.y * sx + pert_n.z * cx);
		vec3 n2 = normalize(vec3(n1.x * cy + n1.z * sy, n1.y, -n1.x * sy + n1.z * cy));

		VERTEX = ctr + p2;
		v_obj = n_dir;
		v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		v_wnrm = normalize((MODEL_MATRIX * vec4(n2, 0.0)).xyz);
		v_alpha = smoothstep(0.0, 0.09, v_u);
	}
}

void fragment() {
	if (v_alpha <= 0.01) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.4);

	// Real 3D directional rock shading: dark shadowed basalt facets + warm orange bounce from fire wake!
	vec3 key_d = normalize(vec3(-0.52, 0.72, 0.45));
	vec3 fall_d = normalize(vec3(2.85, -7.8, 1.95));
	float key_l = clamp(dot(wn, key_d), 0.0, 1.0);
	float nose_heat = clamp(dot(wn, fall_d), 0.0, 1.0);
	float wake_rim = clamp(dot(wn, -fall_d), 0.0, 1.0);

	// Deep recessed molten lava veins ONLY inside rock crevices (so 75% of the rock reads as real dark 3D stone!)
	float n1 = vnoise3(v_obj * 4.2 + vec3(v_seed * 17.0));
	float n2 = vnoise3(v_obj * 9.5 + vec3(v_seed * 9.0, n1 * 1.8, 3.1));
	float crevice = (1.0 - smoothstep(0.32, 0.64, v_crag));
	float fissure = pow(max(1.0 - abs(n1 * 2.0 - 1.0), 0.0001), 4.8) * (0.55 + 0.65 * crevice);

	// 3D sculpted basalt rock lighting
	vec3 basalt = rock_color * (0.28 + 1.15 * key_l) * (0.72 + 0.48 * n2) + w3_sky * (0.06 + 0.14 * key_l);
	// Warm firelight wrapping the rock's outer silhouette from its own burning comet shell!
	basalt += edge_color * (wake_rim * 0.45 + fres * 0.65 + nose_heat * 0.55) * 0.85;

	float lava = clamp(fissure * 1.25 + pow(nose_heat, 2.6) * 0.72 * (0.5 + 0.5 * n2), 0.0, 1.20);
	vec3 magma = mix(edge_color * 1.45, mid_color * 1.95, smoothstep(0.28, 0.68, lava));
	magma = mix(magma, core_color * 2.35, smoothstep(0.84, 1.14, lava));

	float glow_w = smoothstep(0.42, 0.82, lava);
	vec3 col = mix(basalt, magma, glow_w);

	ALBEDO = col * v_alpha * power;
	ALPHA = v_alpha;
	PREMUL_ALPHA_FACTOR = 1.0;
}
