shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Realistic Sustained Ground-Upward Flamestrike (CombatFx, S5-22, v6).
// Drives 48 sculpted vertex-displaced 3D roaring flame tongues cycling continuously upward from cracked
// cobblestones across the full 2.15s burn: jagged tearing upward flame licks, physical blackbody fire
// palette (incandescent ground fissures -> saturated orange/crimson tongues -> curling backlit soot tips).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.78);
uniform vec3 mid_color : source_color = vec3(1.0, 0.42, 0.04);
uniform vec3 edge_color : source_color = vec3(0.76, 0.08, 0.015);
uniform vec3 smoke_color : source_color = vec3(0.036, 0.028, 0.032);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float duration = 2.15;
instance uniform float radius = 0.78;
instance uniform float height = 2.65;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;
varying vec3 v_to_axis;
varying float v_u;
varying float v_h;
varying float v_seed;
varying float v_disp;
varying float v_env;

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
	float v = vnoise3(p) * 0.52;
	v += vnoise3(p * 2.13 + vec3(5.2, -3.7, 8.1)) * 0.30;
	v += vnoise3(p * 4.41 + vec3(-7.4, 9.3, -4.6)) * 0.18;
	return v;
}

void vertex() {
	// INSTANCE_CUSTOM: x = azimuth [0..1], y = stagger [0..1], z = reach/speed [0..1], w = seed [0..1]
	vec4 r = INSTANCE_CUSTOM;
	float dur = max(duration, 0.6);

	// Continuous multi-wave flame cycles erupting from the cracked cobblestones!
	// Each flame tongue launches from y = 0, shoots skyward over ~0.58s, curls into backlit smoke,
	// and hands off seamlessly to fresh ground tongues until the spell naturally dies down!
	float cyc_dur = mix(0.48, 0.72, r.z);
	float first_birth = r.y * 0.50;
	float t_rel = age - first_birth;
	float cyc_idx = max(floor(t_rel / cyc_dur), 0.0);
	float birth_t = first_birth + cyc_idx * cyc_dur;
	float u_raw = (age - birth_t) / cyc_dur;

	// Stop spawning brand-new tongues near the end so active flames rise & burn out organically!
	float cutoff_t = dur * (0.64 + 0.10 * r.w);
	float active = (t_rel >= 0.0 && birth_t <= cutoff_t && u_raw >= 0.0 && u_raw < 1.0) ? 1.0 : 0.0;

	v_seed = fract(r.w * 11.37 + cyc_idx * 0.317 + phase);
	v_u = active > 0.5 ? clamp(u_raw, 0.0, 1.0) : 0.0;
	v_env = smoothstep(0.0, 0.06, life_u) * (1.0 - smoothstep(0.84, 1.0, life_u));

	if (active < 0.5) {
		VERTEX = vec3(0.0);
		v_obj = vec3(0.0);
		v_wpos = vec3(0.0);
		v_wnrm = vec3(0.0, 1.0, 0.0);
		v_to_axis = vec3(0.0, 1.0, 0.0);
		v_h = 0.0;
		v_disp = 0.5;
	} else {
		// Lower base tongues hug the hot cobblestone vent; tall spire tongues shoot 2.7m upward!
		float is_base = r.z < 0.30 ? 1.0 : 0.0;
		float climb = pow(max(v_u, 0.0001), 0.78);
		float max_reach = is_base > 0.5 ? mix(0.22, 0.48, r.w) : mix(0.62, 1.16, r.z);
		// Slight overall height taper during the final dying ember phase
		float spell_h_scale = mix(1.0, 0.58, smoothstep(0.55, 0.92, life_u));
		float h_rank = clamp(climb * max_reach * spell_h_scale, 0.0, 1.18);
		v_h = clamp(h_rank, 0.0, 1.0);

		// Organic turbulent swirling thermal updraft (varied per cycle so it never repeats!)
		float ang = r.x * 6.2831853 + cyc_idx * 2.17 + phase * 6.2831853 + h_rank * 3.8 - age * 4.2;

		// Cracked vent footprint at bottom -> sculpted twisting flame pillar -> slender pointed licks at top!
		float rad_env = mix(1.04, 0.14, pow(clamp(h_rank, 0.0, 1.0), 0.68));
		float dist = radius * rad_env * (0.16 + 0.84 * sqrt(r.w)) * (1.0 - exp(-v_u * 9.0));
		// Subtle wind-flicker lateral sway high up in the flame spire!
		float sway = sin(age * 7.5 + h_rank * 4.0 + v_seed * 6.28) * 0.18 * h_rank * h_rank;
		float y_pos = height * h_rank;
		vec3 ctr = vec3(cos(ang) * dist + sway, y_pos, sin(ang) * dist + sway * 0.6);

		// Sculpt sphere into a sharp, tearing, upward-licking flame tongue!
		vec3 n_dir = normalize(NORMAL);
		vec3 np = vec3(n_dir.x * 2.6, n_dir.y * 1.4 - age * 7.2, n_dir.z * 2.6) + vec3(v_seed * 19.3, v_seed * 7.1, v_seed * 13.7);
		float b1 = vnoise3(np);
		float b2 = vnoise3(np * 2.35 + vec3(b1 * 1.6, -age * 4.5, b1 * 1.3));
		float crest = b1 * 0.56 + b2 * 0.44;
		v_disp = crest;

		// Taper top of each individual flame lobe into a sharp pointed flame tip (0.5 -> +1.0 in VERTEX.y)!
		float y01 = clamp(VERTEX.y * 0.5 + 0.5, 0.0, 1.0);
		float flame_taper = mix(1.18, 0.12, pow(y01, 1.15));
		float tall_mul = is_base > 0.5 ? mix(1.65, 1.15, v_u) : mix(2.75, 1.75, v_u);
		float tip_shrink = mix(1.0, 0.42, smoothstep(0.35, 1.0, h_rank));

		vec3 shaped = vec3(
			VERTEX.x * flame_taper * tip_shrink,
			(y01 * 2.0 - 0.55) * tall_mul * mix(1.0, 0.72, h_rank),
			VERTEX.z * flame_taper * tip_shrink
		);
		// Flame tip curls gently with the vortex tangent & thermal sway!
		vec3 tang = vec3(-sin(ang), 0.0, cos(ang));
		shaped += tang * (y01 * 0.42 * (0.4 + 0.6 * crest));
		shaped.x += (b1 - 0.5) * 0.55 * y01;
		shaped.z += (b2 - 0.5) * 0.55 * y01;

		float base_r = radius * mix(0.22, 0.42, r.w) * mix(0.32, 1.05, pow(max(v_u, 0.0001), 0.30));
		float disp_amt = mix(0.45, 0.85, v_u) * (crest - 0.40);
		vec3 local_p = ctr + shaped * (base_r * (1.0 + disp_amt));
		local_p.y = max(local_p.y, 0.015);

		v_obj = vec3(n_dir.x * 1.15, y01 * 1.35, n_dir.z * 1.15) + vec3(0.0, h_rank * 0.6, 0.0);
		vec4 w4 = MODEL_MATRIX * vec4(local_p, 1.0);
		v_wpos = w4.xyz;
		vec3 pert_n = normalize(n_dir + vec3(b1 - 0.5, b2 - 0.5, crest - 0.5) * 0.68);
		v_wnrm = normalize((MODEL_MATRIX * vec4(pert_n, 0.0)).xyz);
		vec3 axis_pt = (MODEL_MATRIX * vec4(0.0, y_pos, 0.0, 1.0)).xyz;
		v_to_axis = normalize(axis_pt - v_wpos + vec3(0.0001));
		VERTEX = local_p;
	}
}

void fragment() {
	if (v_u <= 0.004 || v_u >= 0.996 || v_env <= 0.004) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.0);

	// Upward-advected 3D domain-warped turbulent flame detail (creates realistic tearing fiery ribbons!)
	vec3 np = vec3(v_obj.x * 3.8, v_obj.y * 2.1 - age * 8.2, v_obj.z * 3.8) + vec3(v_seed * 23.1, v_seed * 11.7, v_seed * 17.3);
	vec3 warp = vec3(
		vnoise3(np + vec3(2.3, 5.1, 1.7)),
		vnoise3(np + vec3(7.9, -age * 3.5, 4.3)),
		vnoise3(np + vec3(4.1, 8.2, 9.5))
	) - 0.5;
	float n = fbm3(np + warp * 1.95);
	float fine = vnoise3(np * 3.2 - warp * 1.45 + vec3(3.1, -age * 5.8, 5.4));
	// Sharp glowing internal fire filaments & licking tongues!
	float filament = pow(max(1.0 - abs(n * 2.0 - 1.0), 0.0001), 3.4);

	// Aggressive crisp flame erosion + grazing-rim silhouette breakup (ZERO smooth sphere/egg outlines!)
	float rim_erode = (1.0 - smoothstep(0.0, 0.52, ndv)) * 0.34;
	float erode_th = mix(0.32 + v_h * 0.18, 0.88, smoothstep(0.18, 0.98, v_u)) + rim_erode;
	float mask_v = n * 0.56 + fine * 0.28 + v_disp * 0.24 + ndv * 0.14;
	float shape = smoothstep(erode_th, erode_th + 0.09, mask_v);
	if (shape < 0.02) {
		discard;
	}

	float fade = smoothstep(0.0, 0.06, v_u) * (1.0 - smoothstep(0.68, 1.0, v_u)) * v_env;
	float soft_edge = smoothstep(0.12, 0.44, ndv + (n - 0.5) * 0.36);
	float face_in = clamp(dot(wn, normalize(v_to_axis)) * 0.65 + 0.35, 0.0, 1.0);

	// Authentic blackbody fire temperature profile (cools naturally into deep orange/crimson as spell winds down!)
	float end_cool = mix(1.0, 0.56, smoothstep(0.56, 0.96, life_u));
	float cool = (1.0 - smoothstep(0.08, 0.86, v_u)) * end_cool;
	float h_heat = 1.0 - smoothstep(0.06, 0.90, v_h);
	float heat = clamp(
		cool * (0.28 + 0.44 * h_heat)
		+ filament * (0.64 * cool + 0.20 * h_heat * end_cool)
		+ face_in * 0.18 * cool
		- fres * 0.85
		+ (fine - 0.5) * 0.26,
		0.0, 1.12
	);

	// Rich AgX-balanced realistic fire colors (saturated orange/crimson tongues, restrained gold core!)
	vec3 deep_red = edge_color * 1.10;
	vec3 hot_orange = mid_color * 1.52;
	vec3 bright_gold = mix(mid_color, core_color, 0.65) * 1.68;
	vec3 fire_rgb = mix(deep_red, hot_orange, smoothstep(0.18, 0.56, heat));
	fire_rgb = mix(fire_rgb, bright_gold, smoothstep(0.72, 0.98, heat));
	fire_rgb = mix(fire_rgb, core_color * 1.82, smoothstep(0.98, 1.12, heat));

	// Billowing dark charcoal soot wrapping outer curls & rising tips, warmly backlit from below!
	float sky_l = clamp(dot(wn, normalize(vec3(-0.35, 0.85, 0.40))) * 0.55 + 0.45, 0.0, 1.0);
	vec3 soot_rgb = smoke_color * (0.22 + 0.72 * sky_l) + w3_sky * (0.05 + 0.14 * sky_l);
	float backlit = face_in * (0.25 + 0.75 * h_heat) * (0.28 + 0.72 * filament);
	soot_rgb += mix(edge_color * 1.35, mid_color * 1.75, clamp(backlit, 0.0, 1.0)) * backlit * 0.82;

	float fire_w = smoothstep(0.24, 0.58, heat);
	float a_fire = clamp(shape * fire_w * fade * 0.92, 0.0, 0.92);
	// Smoke concentrates more on upper & aging tongues so the base reads as razor-crisp pure fire!
	float soot_presence = smoothstep(0.22, 0.78, v_u * 0.70 + v_h * 0.55);
	float a_soot = clamp(shape * soft_edge * fade * soot_presence * 0.76, 0.0, 0.78);

	vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.86) * (soot_rgb * a_soot);
	float alpha = a_fire + (1.0 - a_fire) * a_soot;
	ALBEDO = premul * power;
	ALPHA = clamp(alpha * min(power, 1.0), 0.0, 0.95);
	PREMUL_ALPHA_FACTOR = 1.0;
}
