shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 3D Swirling Flamestrike Spire & Dark Necromancer Shadow-Mist (CombatFx, S5-22, v4).
// mode = 0: Sharp tearing tapered Flamestrike vortex — vertically elongated whipping flame tongues,
//           high-contrast dark volcanic charcoal soot edges, curling smoke crown (ZERO lumpy round blob!).
// mode = 1: Haunting dark obsidian shadow-mist tornado for Summon — genuinely dark smoky wisps threaded
//           with razor-thin glowing royal-amethyst soul veins (ZERO solid white-purple foam pillar!).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.78);
uniform vec3 mid_color : source_color = vec3(1.0, 0.42, 0.04);
uniform vec3 edge_color : source_color = vec3(0.76, 0.08, 0.015);
uniform vec3 smoke_color : source_color = vec3(0.036, 0.028, 0.032);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float radius = 0.72;
instance uniform float height = 2.35;
instance uniform float phase = 0.0;
instance uniform float mode = 0.0; // 0 = Flamestrike spire, 1 = Dark Summon shadow-mist

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;
varying vec3 v_to_axis;
varying float v_u;
varying float v_h;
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

float fbm3(vec3 p) {
	float v = vnoise3(p) * 0.54;
	v += vnoise3(p * 2.13 + vec3(5.2, -3.7, 8.1)) * 0.30;
	v += vnoise3(p * 4.41 + vec3(-7.4, 9.3, -4.6)) * 0.16;
	return v;
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	v_seed = fract(r.w * 11.37 + phase);

	float delay = mode < 0.5 ? (r.y * 0.12 + r.w * 0.04) : (r.w * 0.12);
	float dur = mode < 0.5 ? (0.76 + 0.22 * r.z) : (0.84 + 0.14 * r.z);
	float u = clamp((life_u - delay) / max(dur, 0.15), 0.0, 1.0);
	v_u = u;

	float snap = 1.0 - exp(-u * (mode < 0.5 ? 7.2 : 4.4));
	float h_rank = clamp(r.y * 0.85 + u * (mode < 0.5 ? 0.55 : 0.62), 0.0, 1.25);
	v_h = clamp(h_rank, 0.0, 1.0);

	// Fast upward spiraling flame/shadow tornado!
	float swirl_spd = mode < 0.5 ? 7.0 : 4.2;
	float ang = r.x * 6.2831853 + phase * 6.2831853 + h_rank * 5.2 - age * swirl_spd;

	// Dramatic tapered flame-spire silhouette (wide flaring base -> sharp slender licking tip!)
	float rad_env = mode < 0.5
		? mix(0.92, 0.12, pow(clamp(h_rank, 0.0, 1.0), 0.78))
		: mix(1.05, 0.42, clamp(h_rank, 0.0, 1.0)) * (1.0 - 0.25 * exp(-pow((life_u - 0.56) * 7.0, 2.0)));
	float dist = radius * rad_env * (0.28 + 0.72 * r.z) * snap;
	float y_pos = height * (0.04 + 0.96 * h_rank * snap);

	vec3 ctr = vec3(cos(ang) * dist, y_pos, sin(ang) * dist);

	vec3 n_dir = normalize(NORMAL);
	vec3 np = n_dir * 2.8 + vec3(v_seed * 17.3, -age * 5.6 + v_seed * 9.1, v_seed * 6.7);
	float b1 = vnoise3(np);
	float b2 = vnoise3(np * 2.25 + vec3(b1 * 1.5, -age * 3.4, b1 * 1.2));
	float crest = b1 * 0.58 + b2 * 0.42;
	v_disp = crest;

	// Strong vertical elongation -> tearing licking flame tongues & whipping shadow tendrils (ZERO round potato!)
	float y_stretch = mode < 0.5 ? mix(2.25, 1.45, u) : mix(1.85, 1.35, u);
	float tip_shrink = mix(1.0, 0.36, smoothstep(0.35, 1.0, h_rank));
	vec3 stretched = vec3(VERTEX.x * tip_shrink, VERTEX.y * y_stretch * mix(1.0, 0.65, h_rank), VERTEX.z * tip_shrink);
	// Slight upward shear along spiral tangent so tongues lean dynamically with the vortex!
	vec3 tang = vec3(-sin(ang), 0.0, cos(ang));
	stretched += tang * (VERTEX.y * 0.36);

	float base_r = radius * (mode < 0.5 ? (0.30 + 0.20 * r.w) : (0.34 + 0.24 * r.w)) * mix(0.30, 1.05, pow(max(u, 0.0001), 0.36));
	float disp_amt = mix(0.42, 0.74, u) * (crest - 0.36);
	vec3 local_p = ctr + stretched * (base_r * (1.0 + disp_amt));
	local_p.y = max(local_p.y, 0.02);

	v_obj = vec3(n_dir.x, n_dir.y * 0.55, n_dir.z) * (1.0 + disp_amt * 0.85);
	vec4 w4 = MODEL_MATRIX * vec4(local_p, 1.0);
	v_wpos = w4.xyz;
	vec3 pert_n = normalize(n_dir + vec3(b1 - 0.5, b2 - 0.5, crest - 0.5) * 0.60);
	v_wnrm = normalize((MODEL_MATRIX * vec4(pert_n, 0.0)).xyz);
	vec3 axis_pt = (MODEL_MATRIX * vec4(0.0, y_pos, 0.0, 1.0)).xyz;
	v_to_axis = normalize(axis_pt - v_wpos + vec3(0.0001));
	VERTEX = local_p;
}

void fragment() {
	if (v_u <= 0.004 || v_u >= 0.996) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.0);

	// Vertically rushing turbulent 3D domain-warped FBM!
	vec3 np = v_obj * 3.4 + vec3(v_seed * 21.7, -age * 6.2 + v_seed * 13.3, v_seed * 8.9);
	vec3 warp = vec3(
		vnoise3(np + vec3(2.3, 5.1, 1.7)),
		vnoise3(np + vec3(7.9, -age * 2.8, 4.3)),
		vnoise3(np + vec3(4.1, 8.2, 9.5))
	) - 0.5;
	float n = fbm3(np + warp * 1.65);
	float detail = vnoise3(np * 3.4 - warp * 1.25 + vec3(3.1, -age * 4.2, 5.4));
	float crack = pow(max(1.0 - abs(n * 2.0 - 1.0), 0.0001), 3.4);

	float fade = smoothstep(0.0, 0.05, v_u) * (1.0 - smoothstep(0.62, 1.0, v_u));
	float face_in = clamp(dot(wn, normalize(v_to_axis)) * 0.65 + 0.35, 0.0, 1.0);

	if (mode < 0.5) {
		// Aggressive crisp flame-tongue erosion: sharp jagged tongues & curling dark smoke tips!
		float erode_th = mix(0.28 + v_h * 0.16, 0.86, smoothstep(0.22, 0.98, v_u));
		float mask_v = n * 0.58 + detail * 0.26 + v_disp * 0.24 + ndv * 0.16;
		float shape = smoothstep(erode_th, erode_th + 0.12, mask_v);
		if (shape < 0.015) {
			discard;
		}
		float soft_edge = smoothstep(0.08, 0.40, ndv + (n - 0.5) * 0.30);

		float cool = exp(-v_u * 4.0) * (1.0 - smoothstep(0.42, 0.82, v_u));
		float height_cool = 1.0 - smoothstep(0.10, 0.86, v_h);
		float recess = 1.0 - smoothstep(0.25, 0.82, v_disp);
		float heat = clamp(
			cool * (0.42 + 0.48 * height_cool)
			+ crack * (0.82 * cool + 0.24 * exp(-v_u * 2.2))
			+ recess * 0.38 * cool
			+ face_in * 0.26 * cool
			- fres * 0.78
			+ (detail - 0.5) * 0.28,
			0.0, 1.22
		);

		vec3 fire_rgb = mix(edge_color * 1.55, mid_color * 2.15, smoothstep(0.20, 0.58, heat));
		fire_rgb = mix(fire_rgb, core_color * 2.40, smoothstep(0.84, 1.15, heat));

		float sky_l = clamp(dot(wn, normalize(vec3(-0.35, 0.85, 0.40))) * 0.55 + 0.45, 0.0, 1.0);
		vec3 soot_rgb = smoke_color * (0.24 + 0.75 * sky_l) + w3_sky * (0.06 + 0.16 * sky_l);
		float backlit = face_in * exp(-v_u * 3.2) * (0.30 + 0.65 * crack + 0.35 * recess);
		soot_rgb += mix(edge_color * 1.4, mid_color * 1.9, clamp(backlit * 1.3, 0.0, 1.0)) * backlit * 1.05;

		float fire_w = smoothstep(0.28, 0.64, heat);
		float a_fire = clamp(shape * fire_w * fade * 0.94, 0.0, 0.94);
		float a_soot = clamp(shape * soft_edge * fade * (0.88 - 0.20 * v_u), 0.0, 0.88);

		vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.84) * (soot_rgb * a_soot);
		float alpha = a_fire + (1.0 - a_fire) * a_soot;
		ALBEDO = premul * power;
		ALPHA = clamp(alpha * min(power, 1.0), 0.0, 0.96);
		PREMUL_ALPHA_FACTOR = 1.0;
	} else {
		// Dark Necromancer Shadow-Mist: wispy torn obsidian smoke ribbons + razor-thin amethyst veins (ZERO white blob!)
		float erode_th = mix(0.42 + v_h * 0.12, 0.88, smoothstep(0.32, 1.0, v_u));
		float mask_v = n * 0.62 + detail * 0.28 + ndv * 0.22;
		float shape = smoothstep(erode_th, erode_th + 0.14, mask_v);
		if (shape < 0.015) {
			discard;
		}
		float soft_edge = smoothstep(0.10, 0.46, ndv + (n - 0.5) * 0.28);

		float surge = exp(-pow((life_u - 0.58) * 9.0, 2.0));
		// Razor-thin hairline spectral veins ONLY along sharpest noise ridges!
		float razor_vein = pow(crack, 2.2) * (0.65 + 0.85 * surge) * (1.0 - v_h * 0.35);
		float rim_glint = pow(1.0 - ndv, 3.2) * smoothstep(0.45, 0.82, detail) * (0.35 + 0.45 * surge);

		vec3 dark_mist = vec3(0.016, 0.006, 0.036) + w3_sky * 0.04;
		vec3 vein_rgb = mix(edge_color * 1.15, mid_color * 1.45, smoothstep(0.18, 0.68, razor_vein + rim_glint));
		vein_rgb = mix(vein_rgb, core_color * 1.65, smoothstep(0.82, 1.25, razor_vein * 1.1 + surge * 0.45));

		float a_mist = clamp(shape * soft_edge * fade * 0.72, 0.0, 0.78);
		float a_vein = clamp(shape * smoothstep(0.28, 0.80, razor_vein + rim_glint * 0.6) * fade * 0.88, 0.0, 0.90);
		vec3 premul = vein_rgb * a_vein + (1.0 - a_vein * 0.85) * (dark_mist * a_mist);
		float alpha = a_vein + (1.0 - a_vein) * a_mist;
		ALBEDO = premul * power;
		ALPHA = clamp(alpha * min(power, 1.0), 0.0, 0.90);
		PREMUL_ALPHA_FACTOR = 1.0;
	}
}
