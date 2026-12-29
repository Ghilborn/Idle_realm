shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 3D Boiling Pyroclastic Explosion Shader (CombatFx, S5-22, v10).
// Drives 9 clustered 3D vertex-displaced spheres (1 draw call) that erupt into sculpted rolling
// cauliflower magma lobes: blinding white-gold fissures -> rich molten orange -> dark charred
// volcanic charcoal soot crust on grazing 3D Fresnel rims, then cool into billowing dark 3D smoke
// backlit by dying internal firelight before eroding cleanly into ragged wisps!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform float w3_voxel;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.80);
uniform vec3 mid_color : source_color = vec3(1.0, 0.42, 0.04);
uniform vec3 edge_color : source_color = vec3(0.76, 0.08, 0.012);
uniform vec3 smoke_color : source_color = vec3(0.048, 0.036, 0.040);

instance uniform float power = 1.0;
instance uniform float burst_u = 0.0;   // 0..1 explosion lifetime (~0.88s)
instance uniform float age = 0.0;
instance uniform float spread = 0.72;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;
varying vec3 v_to_core;
varying float v_u;
varying float v_seed;
varying float v_is_hero;
varying float v_disp;

// Smooth C-infinity 3D organic billow noise (zero grid artifacts, razor-crisp at any close-up!)
float billow3(vec3 p) {
	float v = sin(p.x * 1.7 + cos(p.y * 1.9 + p.z * 1.3)) * 0.42;
	v += cos(p.y * 2.3 - sin(p.z * 2.1 - p.x * 1.6)) * 0.34;
	vec3 q = p * 2.08 + vec3(3.1, -2.4, 5.7);
	v += sin(q.z * 1.9 + cos(q.x * 2.2 - q.y * 1.8)) * 0.24;
	return v * 0.5 + 0.5;
}

float fbm3(vec3 p) {
	float v = billow3(p) * 0.56;
	vec3 q = p * 2.15 + vec3(4.3, -1.9, 2.7);
	v += billow3(q) * 0.29;
	vec3 r = q * 2.09 + vec3(-3.7, 5.1, -4.2);
	v += billow3(r) * 0.15;
	return v;
}

void vertex() {
	// INSTANCE_CUSTOM: x = wall-plane angle [0..1], y = role (<0.12 core, 0.12..0.55 wall-splash fan, >=0.55 back-rebound jet!), z = speed/size, w = seed
	// Local frame (Basis.looking_at(bolt_dir, UP)): -Z is INTO wall, +Z is SHOOTING BACKWARD toward caster, XY is the impact wall plane!
	vec4 r = INSTANCE_CUSTOM;
	bool is_core = r.y < 0.12;
	bool is_rebound = r.y >= 0.55;
	v_is_hero = is_core ? 1.0 : 0.0;
	v_seed = fract(r.w * 7.13 + phase);

	float delay = is_core ? 0.0 : (is_rebound ? (0.015 + (r.y - 0.55) * 0.09) : (r.w * 0.045));
	float dur = is_core ? 0.90 : (0.84 + 0.24 * r.z);
	float u = clamp((burst_u - delay) / max(dur, 0.1), 0.0, 1.0);
	v_u = u;

	float ang = r.x * 6.2831853 + phase * 6.2831853;
	vec2 wall_rad = vec2(cos(ang), sin(ang) * 0.85 + 0.22);
	float snap = 1.0 - exp(-u * 7.2);

	vec3 lobe_ctr;
	vec3 scale_axes = vec3(1.0);
	if (is_core) {
		// Impact plasma core squashes flat against the wall plane (Z~0.10) and pulses slightly back (+Z)!
		lobe_ctr = vec3(0.0, 0.12 * spread * u, spread * (0.08 + 0.22 * snap));
		scale_axes = vec3(1.18, 1.12, 0.68);
	} else if (!is_rebound) {
		// Wall-splash radial fan: blasts fast sideways & upward ALONG the impact wall plane (ZERO pass-through behind Z=0)!
		float fan_d = spread * (0.34 + 0.62 * r.z) * snap;
		float back_z = spread * (0.08 + 0.24 * r.y) * snap;
		lobe_ctr = vec3(wall_rad.x * fan_d, wall_rad.y * fan_d + 0.28 * spread * u, back_z);
		scale_axes = vec3(1.12, 1.08, 0.72);
	} else {
		// VIOLENT BACK-SHOOTING REBOUND JET: rockets straight backward along +Z toward the caster before curling up!
		float jet_rank = (r.y - 0.55) / 0.45;  // 0..1
		float back_dist = spread * (0.75 + 1.55 * jet_rank) * (1.0 - exp(-u * 6.2));
		float cone_spread = spread * (0.14 + 0.42 * jet_rank) * pow(max(u, 0.0001), 0.65);
		float rise = spread * (0.12 + 0.55 * jet_rank) * pow(max(u, 0.0001), 1.15);
		lobe_ctr = vec3(wall_rad.x * cone_spread, wall_rad.y * cone_spread * 0.65 + rise, back_dist);
		// Elongate along +Z during high-velocity rebound surge!
		scale_axes = vec3(0.86, 0.88, mix(1.42, 1.05, u));
	}

	// 3D rolling vertex displacement: carves turbulent boiling cauliflower magma & smoke billows in real 3D!
	vec3 n_dir = normalize(NORMAL);
	vec3 np = n_dir * 2.35 + vec3(v_seed * 13.7, -u * 3.4 + v_seed * 8.1, -u * 4.2 + v_seed * 5.3);
	float b1 = billow3(np);
	float b2 = billow3(np * 2.05 + vec3(b1 * 1.4, -u * 2.2, b1 * 1.1));
	float crest = pow(max(b1 * 0.65 + b2 * 0.35, 0.0001), 1.25);
	v_disp = crest;

	float grow = mix(0.24, 1.14, pow(max(u, 0.0001), 0.36));
	float rad = spread * (is_core ? 0.52 : (is_rebound ? (0.30 + 0.22 * r.z) : (0.28 + 0.20 * r.z))) * grow;
	float disp_amt = mix(0.18, 0.44, u) * (crest - 0.35);

	vec3 displaced = (VERTEX * scale_axes) * (rad * (1.0 + disp_amt));
	vec3 local_pos = lobe_ctr + displaced;
	// Clamp behind impact wall so no fire ever leaks through the far side of the wall!
	local_pos.z = max(local_pos.z, -0.06 * spread);

	v_obj = n_dir * (1.0 + disp_amt * 0.8);
	v_wpos = (MODEL_MATRIX * vec4(local_pos, 1.0)).xyz;
	vec3 pert_n = normalize(n_dir + vec3(sin(np.y * 2.5), cos(np.z * 2.5), sin(np.x * 2.5)) * 0.32);
	v_wnrm = normalize((MODEL_MATRIX * vec4(pert_n, 0.0)).xyz);
	vec3 blast_heart = (MODEL_MATRIX * vec4(0.0, 0.06 * spread, 0.18 * spread, 1.0)).xyz;
	v_to_core = normalize(blast_heart - v_wpos + vec3(0.0001));

	VERTEX = local_pos;
}

void fragment() {
	if (v_u <= 0.001 || v_u >= 0.999) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 view_w = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, view_w), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.2);

	// High-detail 3D domain-warped fire & smoke erosion noise (scrolls upward as billows roll!).
	vec3 np = v_obj * 2.65 + vec3(v_seed * 19.3, -v_u * 4.2 + v_seed * 11.7, v_seed * 7.9);
	vec3 warp = vec3(
		billow3(np + vec3(2.3, 5.1, 1.7)),
		billow3(np + vec3(7.9, -v_u * 2.0, 4.3)),
		billow3(np + vec3(4.1, 8.2, 9.5))
	) - 0.5;
	float n = fbm3(np + warp * 1.45);
	float detail = billow3(np * 2.4 - warp * 1.1 + vec3(1.9, -v_u * 3.1, 6.4));
	// Sharp glowing molten fracture cracks inside rolling dark soot crust!
	float crack = pow(max(1.0 - abs(n * 2.0 - 1.0), 0.0001), 2.4);

	// Progressive 3D erosion: solid violent fireball -> tearing flame shreds -> wispy dissipating smoke curls!
	float erode_th = mix(0.04, 0.82, smoothstep(0.16, 0.98, v_u));
	float mask_val = n * 0.62 + detail * 0.24 + v_disp * 0.30 + ndv * 0.20;
	float shape = smoothstep(erode_th, erode_th + 0.16, mask_val);
	if (shape < 0.01) {
		discard;
	}

	// 1. Diablo 4 / PoE 2 Temperature Field:
	//    - Blazing hot in early ignition & deep cracks/recesses (`1.0 - v_disp`, `crack`, core-facing side)
	//    - Cools rapidly on raised outer smoke crests & grazing 3D Fresnel edges into dramatic dark volcanic soot!
	float face_core = clamp(dot(wn, normalize(v_to_core)) * 0.65 + 0.35, 0.0, 1.0);
	float cool_env = exp(-v_u * 4.6) * (1.0 - smoothstep(0.42, 0.80, v_u));
	float recess = 1.0 - smoothstep(0.28, 0.86, v_disp);
	float heat = clamp(
		cool_env * (0.68 + 0.42 * v_is_hero)
		+ crack * (0.72 * cool_env + 0.26 * exp(-v_u * 2.4))
		+ recess * 0.46 * cool_env
		+ face_core * 0.26 * cool_env
		- fres * 0.72
		+ (detail - 0.5) * 0.26,
		0.0, 1.38
	);

	// AgX-friendly blackbody ramp: deep volcanic ruby -> searing Diablo orange -> crisp white-gold plasma fissures!
	vec3 fire_rgb = mix(edge_color * 1.65, mid_color * 2.35, smoothstep(0.16, 0.56, heat));
	fire_rgb = mix(fire_rgb, core_color * 2.45, smoothstep(0.84, 1.24, heat));
	// Brief 1-2 frame ignition flash strictly on frame 0..1 (immediately reveals dark-crust/molten-vein structure!).
	fire_rgb += core_color * exp(-v_u * 34.0) * (0.35 + 0.45 * ndv);

	// 2. Sculpted 3D Dark Volcanic Charcoal Soot Smoke (backlit bright orange on inner blast-facing folds!).
	float sky_l = clamp(dot(wn, normalize(vec3(-0.35, 0.85, 0.40))) * 0.55 + 0.45, 0.0, 1.0);
	vec3 soot_rgb = smoke_color * (0.28 + 0.85 * sky_l) + w3_sky * (0.10 + 0.24 * sky_l);
	float ember_backlit = face_core * exp(-v_u * 3.4) * (0.40 + 0.75 * crack + 0.45 * recess);
	soot_rgb += mix(edge_color * 1.6, mid_color * 2.3, clamp(ember_backlit * 1.5, 0.0, 1.0)) * ember_backlit * 1.45;

	// High-contrast blend: blazing fire fissures cut sharply through thick dark rolling 3D volcanic smoke!
	float fire_w = smoothstep(0.24, 0.62, heat);
	float fade = smoothstep(0.0, 0.025, v_u) * (1.0 - smoothstep(0.68, 1.0, v_u));
	float soft_edge = smoothstep(0.05, 0.34, ndv + (n - 0.5) * 0.30);

	float a_fire = clamp(shape * fire_w * fade * 0.96, 0.0, 0.96);
	float a_soot = clamp(shape * soft_edge * fade * (0.86 - 0.22 * v_u), 0.0, 0.88);

	vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.86) * (soot_rgb * a_soot);
	float alpha = a_fire + (1.0 - a_fire) * a_soot;

	float vis = clamp(power, 0.0, 1.5);
	ALBEDO = premul * vis;
	ALPHA = clamp(alpha * min(vis, 1.0), 0.0, 0.98);
	PREMUL_ALPHA_FACTOR = 1.0;
}
