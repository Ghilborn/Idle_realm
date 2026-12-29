shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 True 3D Volumetric Meteor Reentry Trail (CombatFx, S5-22, v6).
// ZERO smooth translucent traffic-cone geometry! Drives 64 sculpted vertex-displaced 3D turbulent
// fire-and-smoke wake clouds shed continuously along the single plunging meteor's diagonal sky path:
//   - Immediately behind the asteroid: violent, tearing white-gold -> blazing orange plasma eddies
//   - Mid-wake: roaring crimson-orange flame curls braided inside billowing dark charcoal smoke
//   - Upper sky wake: thick expanding atmospheric charcoal smoke streak lingering after impact!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.78);
uniform vec3 mid_color : source_color = vec3(1.0, 0.42, 0.04);
uniform vec3 edge_color : source_color = vec3(0.74, 0.09, 0.015);
uniform vec3 smoke_color : source_color = vec3(0.040, 0.032, 0.036);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;
varying vec3 v_to_axis;
varying float v_wu;
varying float v_s;
varying float v_seed;
varying float v_disp;
varying float v_layer;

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
	v += vnoise3(p * 2.15 + vec3(4.7, -3.9, 7.3)) * 0.30;
	v += vnoise3(p * 4.45 + vec3(-6.2, 8.1, -5.4)) * 0.16;
	return v;
}

vec3 up_fallback(vec3 z) {
	return abs(z.y) > 0.92 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0);
}

void vertex() {
	// INSTANCE_CUSTOM: x = path frac s [0..1], y = radial swirl angle [0..1], z = layer (0=core flame, 1=outer smoke), w = seed [0..1]
	vec4 r = INSTANCE_CUSTOM;
	float impact_u = 0.34;
	float s = r.x;
	v_s = s;
	v_layer = r.z;
	v_seed = fract(r.w * 17.3 + r.x * 11.1 + phase);

	// Exact moment the single plunging asteroid blasts through path fraction s!
	// Matches spell_meteor_rock.gdshader: ctr = mix(landing + sky_off, landing, pow(fc, 1.32))
	float pass_u = pow(max(s, 0.0001), 1.0 / 1.32) * impact_u;

	// Outer smoke lingers dramatically in the night sky after impact; inner fire core cools fast behind the rock!
	float wake_dur = mix(0.24, 0.52, r.z) * (0.85 + 0.30 * r.w);
	float wu = (life_u - pass_u) / wake_dur;
	v_wu = clamp(wu, 0.0, 1.0);

	if (wu <= 0.0 || wu >= 1.0) {
		VERTEX = vec3(0.0);
		v_obj = vec3(0.0);
		v_wpos = vec3(0.0);
		v_wnrm = vec3(0.0, 1.0, 0.0);
		v_to_axis = vec3(0.0, 1.0, 0.0);
		v_disp = 0.5;
	} else {
		vec3 sky_off = vec3(-4.2, 10.6, -2.6);
		vec3 landing = vec3(0.0, 0.24, 0.0);
		vec3 back_z = normalize(sky_off);
		vec3 right_x = normalize(cross(up_fallback(back_z), back_z));
		vec3 up_y = normalize(cross(back_z, right_x));

		// Base position along exact asteroid flight path, tucked cleanly behind the plunging boulder's flanks!
		vec3 axis_p = mix(landing + sky_off, landing, s) + back_z * (0.34 + 0.24 * r.z);

		// Tight aerodynamic wake right behind the asteroid -> expanding chaotic vortex clouds further back!
		float ang = r.y * 6.2831853 + phase * 6.2831853 + v_wu * 2.8 * (r.w > 0.5 ? 1.0 : -1.0);
		float wake_spread = mix(0.03, 0.10, r.z) + pow(v_wu, 0.72) * mix(0.24, 0.68, r.z);
		// Gentle thermal buoyancy & wind drift as the atmospheric smoke trail hangs in the night air!
		vec3 drift = vec3(
			sin(s * 9.0 + v_seed * 6.28) * 0.28 * v_wu,
			0.62 * pow(v_wu, 1.15) * (0.45 + 0.55 * r.z),
			cos(s * 7.5 + v_seed * 6.28) * 0.24 * v_wu
		);
		vec3 ctr = axis_p + (right_x * cos(ang) + up_y * sin(ang)) * wake_spread + drift;

		// Sculpt sphere into violent, jagged, tearing fire-and-smoke cloud puff!
		vec3 n_dir = normalize(NORMAL);
		vec3 np = n_dir * 2.7 + vec3(v_seed * 19.0, -age * 4.5 + v_seed * 11.0, v_seed * 7.0);
		float b1 = vnoise3(np);
		float b2 = vnoise3(np * 2.35 + vec3(b1 * 1.6, -age * 3.0, b1 * 1.3));
		float crest = b1 * 0.56 + b2 * 0.44;
		v_disp = crest;

		// Natural tapered flame-wake -> expanding billowing smoke clouds (ZERO smooth egg stretching!)
		float shear_z = mix(1.38, 1.04, smoothstep(0.0, 0.45, v_wu));
		float rad = mix(0.30, 0.54, r.z) * mix(0.50, 1.56, pow(v_wu, 0.52)) * (0.76 + 0.44 * r.w);
		float disp_amt = mix(0.52, 0.84, v_wu) * (crest - 0.40);

		vec3 local_s = vec3(VERTEX.x, VERTEX.y, VERTEX.z * shear_z) * (rad * (1.0 + disp_amt));
		vec3 world_off = right_x * local_s.x + up_y * local_s.y + back_z * local_s.z;
		vec3 p = ctr + world_off;
		p.y = max(p.y, 0.04);

		vec3 pert_n = normalize(n_dir + vec3(b1 - 0.5, b2 - 0.5, crest - 0.5) * 0.65);
		vec3 world_n = normalize(right_x * pert_n.x + up_y * pert_n.y + back_z * pert_n.z);

		VERTEX = p;
		v_obj = n_dir * (1.0 + disp_amt * 0.8);
		v_wpos = (MODEL_MATRIX * vec4(p, 1.0)).xyz;
		v_wnrm = normalize((MODEL_MATRIX * vec4(world_n, 0.0)).xyz);
		vec3 axis_w = (MODEL_MATRIX * vec4(axis_p, 1.0)).xyz;
		v_to_axis = normalize(axis_w - v_wpos + vec3(0.0001));
	}
}

void fragment() {
	if (v_wu <= 0.004 || v_wu >= 0.996) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.0);

	// 3D domain-warped billowing smoke & tearing supersonic flame streaks!
	vec3 np = v_obj * 3.1 + vec3(v_seed * 21.3, -age * 4.6 + v_seed * 13.7, v_seed * 9.1);
	vec3 warp = vec3(
		vnoise3(np + vec3(2.1, 4.7, 1.9)),
		vnoise3(np + vec3(8.3, -age * 2.2, 3.7)),
		vnoise3(np + vec3(3.9, 7.5, 9.1))
	) - 0.5;
	float n = fbm3(np + warp * 1.75);
	float fine = vnoise3(np * 3.0 - warp * 1.3 + vec3(2.7, -age * 3.4, 5.1));
	float crack = pow(max(1.0 - abs(n * 2.0 - 1.0), 0.0001), 3.1);

	// Aggressive grazing-rim silhouette breakup so ZERO smooth sphere/egg outlines EVER appear!
	float rim_erode = (1.0 - smoothstep(0.0, 0.58, ndv)) * 0.44;
	float erode_th = mix(0.30, 0.86, smoothstep(0.16, 0.98, v_wu)) + rim_erode;
	float mask_v = n * 0.58 + fine * 0.26 + v_disp * 0.24 + ndv * 0.14;
	float shape = smoothstep(erode_th, erode_th + 0.11, mask_v);
	if (shape < 0.018) {
		discard;
	}

	float fade = smoothstep(0.0, 0.06, v_wu) * (1.0 - smoothstep(0.56, 1.0, v_wu));
	float soft_edge = smoothstep(0.16, 0.54, ndv + (n - 0.5) * 0.40);
	float face_in = clamp(dot(wn, normalize(v_to_axis)) * 0.65 + 0.35, 0.0, 1.0);

	// Authentic physical reentry wake cooling:
	// - Inner layer (v_layer = 0) right behind asteroid (v_wu < 0.26): roaring white-gold -> blazing orange fire!
	// - Mid wake (v_wu 0.22..0.50): ember filaments glowing inside thick dark charcoal smoke!
	// - Outer/late wake (v_wu > 0.48): dark volumetric atmospheric smoke cloud softly lit by night sky & impact!
	float core_bias = 1.0 - v_layer * 0.62;
	float cool = exp(-v_wu * mix(4.6, 7.2, v_layer)) * (1.0 - smoothstep(0.36, 0.72, v_wu));
	float heat = clamp(
		cool * (0.62 + 0.48 * core_bias)
		+ crack * (0.86 * cool + 0.20 * exp(-v_wu * 3.0) * core_bias)
		+ face_in * 0.26 * cool
		- fres * 0.78
		+ (fine - 0.5) * 0.24,
		0.0, 1.24
	);

	vec3 fire_rgb = mix(edge_color * 1.40, mid_color * 1.95, smoothstep(0.18, 0.56, heat));
	fire_rgb = mix(fire_rgb, core_color * 2.35, smoothstep(0.84, 1.18, heat));

	// Thick volumetric charcoal smoke backlit fiery orange from the core & asteroid below!
	float sky_l = clamp(dot(wn, normalize(vec3(-0.35, 0.85, 0.40))) * 0.55 + 0.45, 0.0, 1.0);
	vec3 soot_rgb = smoke_color * (0.28 + 0.82 * sky_l) + w3_sky * (0.08 + 0.20 * sky_l);
	float backlit = face_in * exp(-v_wu * 2.8) * (0.30 + 0.70 * crack);
	soot_rgb += mix(edge_color * 1.45, mid_color * 1.85, clamp(backlit * 1.2, 0.0, 1.0)) * backlit * 0.92;

	float fire_w = smoothstep(0.26, 0.62, heat);
	float a_fire = clamp(shape * fire_w * fade * 0.92, 0.0, 0.92);
	float smoke_str = mix(0.68, 0.88, v_layer) * smoothstep(0.05, 0.22, v_wu);
	float a_soot = clamp(shape * soft_edge * fade * smoke_str, 0.0, 0.86);

	vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.85) * (soot_rgb * a_soot);
	float alpha = a_fire + (1.0 - a_fire) * a_soot;
	ALBEDO = premul * power;
	ALPHA = clamp(alpha * min(power, 1.0), 0.0, 0.94);
	PREMUL_ALPHA_FACTOR = 1.0;
}
