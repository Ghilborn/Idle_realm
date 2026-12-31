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
varying float v_far;  // from the heart of the blast, in its spread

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
	// v12: Unified organic asymmetric parabolic-bowl + wide conical wall-rebound blast!
	// ZERO rigid 90-degree T-bar, ZERO 3-ball clover silhouette!
	// Local frame (Basis.looking_at(bolt_dir, UP)): -Z is INTO wall, +Z is SHOOTING BACKWARD toward caster, XY is impact plane!
	vec4 r = INSTANCE_CUSTOM;
	bool is_core = r.y < 0.14;
	bool is_rebound = r.y >= 0.58;
	v_is_hero = is_core ? 1.0 : 0.0;
	v_seed = fract(r.w * 7.13 + phase);

	float delay = is_core ? (r.w * 0.015) : (is_rebound ? (0.012 + (r.y - 0.58) * 0.085) : (r.w * 0.042));
	float dur = is_core ? 0.88 : (0.76 + 0.28 * r.z);
	float u = clamp((burst_u - delay) / max(dur, 0.1), 0.0, 1.0);
	v_u = u;

	float ang = r.x * 6.2831853 + phase * 6.2831853;
	// Organic asymmetry: blast vents hotter & wilder upward and slightly diagonally (natural flame buoyancy!).
	float asym = 0.78 + 0.44 * sin(ang * 2.0 + 0.7) + 0.22 * cos(ang * 3.0 - 1.1);
	vec2 rad_dir = vec2(cos(ang), sin(ang) * 0.86 + 0.24);
	float snap = 1.0 - exp(-u * 7.6);
	float swirl = sin(u * 4.5 + r.w * 6.28) * 0.12 * u;

	vec3 lobe_ctr;
	vec3 vel_dir;
	if (is_core) {
		// Molten impact heart pressed against the wall plane (Z~0.10..0.28), boiling slightly back (+Z).
		float c_off = spread * (0.06 + 0.14 * r.y * 5.0) * snap;
		lobe_ctr = vec3(rad_dir.x * c_off, rad_dir.y * c_off + 0.10 * spread * u, spread * (0.08 + 0.26 * snap + r.y * 0.8));
		vel_dir = normalize(vec3(rad_dir.x * 0.3, rad_dir.y * 0.3 + 0.2, 1.0));
	} else if (!is_rebound) {
		// SWEPT PARABOLOID SPLASH CROWN: blasts radially outward AND curves continuously BACKWARD (+Z) like a liquid-fire splash off a wall!
		float crown_t = (r.y - 0.14) / 0.44;  // 0 = near wall rim, 1 = curved mid-bowl bridging seamlessly into rebound cone!
		float radial_d = spread * (0.28 + 0.56 * r.z * asym) * mix(1.0, 0.76, crown_t) * snap;
		float bowl_z = spread * (0.14 + 0.76 * pow(crown_t, 0.92) + 0.22 * (radial_d / max(spread, 0.01))) * snap;
		float rise = spread * (0.16 + 0.36 * u) * u;
		lobe_ctr = vec3(rad_dir.x * radial_d + swirl * spread, rad_dir.y * radial_d + rise, bowl_z);
		vel_dir = normalize(lobe_ctr + vec3(0.0, 0.08, 0.25));
	} else {
		// WIDE TURBULENT CONICAL REBOUND PLUME: expands smoothly into a tearing fiery funnel shooting backward & curling upward!
		float jet_rank = (r.y - 0.58) / 0.42;  // 0..1
		float back_dist = spread * (0.48 + 1.18 * jet_rank * (0.82 + 0.34 * r.z)) * (1.0 - exp(-u * 6.4));
		float cone_r = spread * (0.28 + 0.46 * (1.0 - jet_rank * 0.45) * asym) * pow(max(u, 0.0001), 0.58);
		float rise = spread * (0.14 + 0.56 * jet_rank) * pow(max(u, 0.0001), 1.12);
		lobe_ctr = vec3(rad_dir.x * cone_r + swirl * spread * 1.4, rad_dir.y * cone_r * 0.78 + rise, back_dist);
		vel_dir = normalize(vec3(rad_dir.x * 0.45, rad_dir.y * 0.35 + 0.22, 1.0));
	}

	// 3D rolling vertex displacement + early-ignition directional flame-tongue tearing (ZERO smooth spherical blobs!).
	vec3 n_dir = normalize(NORMAL);
	vec3 np = n_dir * 2.55 + vec3(v_seed * 13.7, -u * 3.8 + v_seed * 8.1, -u * 4.6 + v_seed * 5.3);
	float b1 = billow3(np);
	float b2 = billow3(np * 2.15 + vec3(b1 * 1.5, -u * 2.4, b1 * 1.2));
	float crest = pow(max(b1 * 0.62 + b2 * 0.38, 0.0001), 1.32);
	v_disp = crest;

	// Stretch each lobe slightly along its explosive velocity vector early on -> sharp jagged flame-tongues!
	float streak = mix(0.58, 0.10, smoothstep(0.0, 0.55, u)) * (is_core ? 0.25 : 1.0);
	vec3 stretched = VERTEX + vel_dir * (dot(VERTEX, vel_dir) * streak);

	float grow = mix(0.22, 1.04, pow(max(u, 0.0001), 0.38));
	float rad = spread * (is_core ? 0.42 : (is_rebound ? (0.24 + 0.16 * r.z) : (0.22 + 0.17 * r.z))) * grow;
	float disp_amt = mix(0.28, 0.54, u) * (crest - 0.34);

	vec3 displaced = stretched * (rad * (1.0 + disp_amt));
	vec3 local_pos = lobe_ctr + displaced;
	// Clamp behind impact wall so no fire ever leaks through the far side of the wall!
	local_pos.z = max(local_pos.z, -0.04 * spread);

	v_obj = n_dir * (1.0 + disp_amt * 0.85);
	v_wpos = (MODEL_MATRIX * vec4(local_pos, 1.0)).xyz;
	vec3 pert_n = normalize(n_dir + vec3(sin(np.y * 2.8), cos(np.z * 2.8), sin(np.x * 2.8)) * 0.36);
	v_wnrm = normalize((MODEL_MATRIX * vec4(pert_n, 0.0)).xyz);
	vec3 blast_heart = (MODEL_MATRIX * vec4(0.0, 0.06 * spread, 0.22 * spread, 1.0)).xyz;
	v_to_core = normalize(blast_heart - v_wpos + vec3(0.0001));

	v_far = length(blast_heart - v_wpos) / max(spread * length(MODEL_MATRIX[0].xyz), 0.01);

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
	float cool_env = exp(-v_u * 2.7) * (1.0 - smoothstep(0.50, 0.90, v_u));
	float recess = 1.0 - smoothstep(0.28, 0.86, v_disp);
	float heat = clamp(
		cool_env * (0.24 + 0.36 * v_is_hero)
		+ crack * (1.05 * cool_env + 0.26 * exp(-v_u * 2.4))
		+ recess * 0.46 * cool_env
		+ face_core * 0.26 * cool_env
		- fres * 0.72
		+ (detail - 0.5) * 0.34 + (n - 0.5) * 0.62,
		0.0, 1.38
	);

	// AgX-friendly blackbody ramp: deep volcanic ruby -> searing Diablo orange -> crisp white-gold plasma fissures!
	vec3 fire_rgb = mix(mix(edge_color, mid_color, 0.30) * 1.45, mid_color * 1.55, smoothstep(0.18, 0.72, heat));
	fire_rgb = mix(fire_rgb, core_color * 2.10, smoothstep(0.80, 1.30, heat));
	// Each lobe is round: bright where it faces us and down in its folds, deep red towards its rim.
	fire_rgb *= mix(vec3(0.52, 0.30, 0.26), vec3(1.08), smoothstep(0.12, 0.78, ndv * 0.72 + (1.0 - v_disp) * 0.34 + (n - 0.5) * 0.30));
	fire_rgb *= mix(vec3(1.10), vec3(0.62, 0.36, 0.30), smoothstep(0.45, 1.15, v_far + (n - 0.5) * 0.9) * smoothstep(0.04, 0.30, v_u));
	// Brief 1-2 frame ignition flash strictly on frame 0..1 (immediately reveals dark-crust/molten-vein structure!).
	fire_rgb += mix(mid_color, core_color, 0.5) * exp(-v_u * 40.0) * (0.35 + 0.45 * ndv);

	// 2. Sculpted 3D Dark Volcanic Charcoal Soot Smoke (backlit bright orange on inner blast-facing folds!).
	float sky_l = clamp(dot(wn, normalize(vec3(-0.35, 0.85, 0.40))) * 0.55 + 0.45, 0.0, 1.0);
	vec3 soot_rgb = (smoke_color + vec3(0.085, 0.062, 0.048)) * (0.28 + 0.85 * sky_l) + vec3(dot(w3_sky, vec3(0.333))) * (0.10 + 0.24 * sky_l);
	float ember_backlit = face_core * exp(-v_u * 2.2) * (0.40 + 0.75 * crack + 0.45 * recess);
	soot_rgb += mix(edge_color * 1.6, mid_color * 2.3, clamp(ember_backlit * 1.5, 0.0, 1.0)) * ember_backlit * 1.45;

	// High-contrast blend: blazing fire fissures cut sharply through thick dark rolling 3D volcanic smoke!
	float fire_w = smoothstep(0.16, 0.48, heat);
	float fade = smoothstep(0.0, 0.025, v_u) * (1.0 - smoothstep(0.68, 1.0, v_u));
	float soft_edge = smoothstep(0.10, 0.95, ndv + (n - 0.5) * 0.45) * smoothstep(0.0, 0.42, mask_val - erode_th);  // (smoke, not slabs)

	float a_fire = clamp(shape * fire_w * fade * 0.96, 0.0, 0.96);
	float torn = smoothstep(0.30, 0.66, n * 0.6 + detail * 0.4 + ndv * 0.10);  // the smoke is wisps, not balls
	float a_soot = clamp(shape * soft_edge * torn * fade * (0.52 - 0.20 * v_u), 0.0, 0.52);

	vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.86) * (soot_rgb * a_soot);
	float alpha = a_fire + (1.0 - a_fire) * a_soot;

	float vis = clamp(power, 0.0, 1.5);
	ALBEDO = premul * vis;
	ALPHA = clamp(alpha * min(vis, 1.0), 0.0, 0.98);
	PREMUL_ALPHA_FACTOR = 1.0;
}
