shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 100% 3D Volumetric Meteor Comet Plume Cones (CombatFx, S5-22, v5).
// Drives 12 sculpted 3D multi-shell comet flame-and-smoke cones wrapping physically around every plunging
// 3D meteor boulder (scaled dynamically to each boulder's varied size — ZERO flat 2D quads!).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.78);
uniform vec3 mid_color : source_color = vec3(1.0, 0.42, 0.04);
uniform vec3 edge_color : source_color = vec3(0.74, 0.09, 0.015);
uniform vec3 smoke_color : source_color = vec3(0.042, 0.032, 0.036);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float radius = 2.4;
instance uniform float phase = 0.0;

varying float v_shell;
varying float v_u;
varying float v_alpha;
varying float v_seed;
varying vec2 v_uv;
varying vec3 v_wnrm;
varying vec3 v_wpos;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

float fbm2(vec2 p) {
	return vnoise2(p) * 0.55 + vnoise2(p * 2.15 + vec2(4.3, -5.1)) * 0.30 + vnoise2(p * 4.45 + vec2(-6.7, 3.2)) * 0.15;
}

vec3 up_fallback(vec3 z) {
	return abs(z.y) > 0.92 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0);
}

void vertex() {
	// INSTANCE_CUSTOM matches _meteor_rock_multimesh 1:1 -> (azimuth, rad, delay, size_w)!
	vec4 r = INSTANCE_CUSTOM;
	v_shell = COLOR.r;
	v_uv = UV;
	v_seed = fract(r.x * 13.7 + r.y * 7.3 + phase);

	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float dist = sqrt(r.y) * radius * 0.88;
	vec3 landing = vec3(cos(ang) * dist, 0.08, sin(ang) * dist);

	float spawn_u = r.z * 0.54;
	float fall_dur = mix(0.21, 0.27, r.w);
	float fu = (life_u - spawn_u) / fall_dur;
	v_u = clamp(fu, 0.0, 1.0);

	if (fu <= 0.0 || fu >= 1.04) {
		v_alpha = 0.0;
		VERTEX = vec3(0.0);
		v_wpos = vec3(0.0);
		v_wnrm = vec3(0.0, 1.0, 0.0);
	} else {
		vec3 sky_off = vec3(-2.85, 7.8, -1.95);
		vec3 head = mix(landing + sky_off, landing, pow(v_u, 1.40));
		// Build 3D orthonormal frame aligned along meteor flight axis (+Z = back up trail, -Z = plunging nose!)
		vec3 back_z = normalize(sky_off);
		vec3 right_x = normalize(cross(up_fallback(back_z), back_z));
		vec3 up_y = normalize(cross(back_z, right_x));

		// Match exact varied rock radius & proportional 3D comet plume length!
		float rock_r = mix(0.11, 0.42, pow(r.w, 1.35));
		float plume_r = rock_r * 1.48;
		float plume_len = mix(1.35, 3.15, pow(r.w, 0.85));

		// Hug the rock's leading nose cleanly and trail the 3D comet plume strictly BEHIND the boulder!
		float tail = UV.y;
		float z_shifted = max(VERTEX.z + 0.26, 0.0) * plume_len - rock_r * 0.92;
		float w_turb = sin(UV.x * 6.2831853 + tail * 7.0 - v_u * 16.0 + v_seed * 12.0) * 0.16 * smoothstep(0.08, 0.75, tail);
		vec3 local_c = vec3(
			(VERTEX.x + NORMAL.x * w_turb) * plume_r,
			(VERTEX.y + NORMAL.y * w_turb) * plume_r,
			z_shifted
		);
		vec3 world_off = right_x * local_c.x + up_y * local_c.y + back_z * local_c.z;
		vec3 world_n = normalize(right_x * NORMAL.x + up_y * NORMAL.y + back_z * NORMAL.z);

		VERTEX = head + world_off;
		v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		v_wnrm = normalize((MODEL_MATRIX * vec4(world_n, 0.0)).xyz);
		v_alpha = smoothstep(0.0, 0.10, v_u) * (1.0 - smoothstep(0.92, 1.0, v_u));
	}
}

void fragment() {
	if (v_alpha <= 0.005) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = abs(dot(wn, vw));
	float soft_rim = smoothstep(0.08, 0.52, ndv);

	float tail = v_uv.y; // 0 = nose wrapping rock -> 1 = far turbulent smoke tail
	float ang = v_uv.x * 6.2831853;
	vec2 np = vec2(cos(ang) * 1.9 + sin(ang) * 1.1, tail * 5.6 - v_u * 9.5 + v_seed * 14.0);
	vec2 warp = vec2(fbm2(np + vec2(2.3, 4.9)), fbm2(np * 1.4 - vec2(v_u * 3.5, 7.1))) - 0.5;
	float n = fbm2(np + warp * 1.55);

	// Dark billowing charcoal smoke in the rear half of the 3D cone
	float smoke_m = smoothstep(0.16, 0.42, tail) * (1.0 - smoothstep(0.58, 1.0, tail)) * smoothstep(0.30, 0.64, n) * soft_rim;
	vec3 smoke_rgb = smoke_color * (0.30 + w3_sky * 1.5) + edge_color * (1.0 - smoothstep(0.18, 0.65, tail)) * 0.48;
	float a_smoke = clamp(smoke_m * 0.72 * v_alpha * (0.45 + 0.55 * v_shell), 0.0, 0.76);

	// Crisp roaring fire licks hugging the rock & peeling back along the 3D comet sheath!
	float fire_len = 1.0 - smoothstep(0.06, 0.74, tail + (n - 0.5) * 0.36);
	float fire_cut = smoothstep(0.28 + tail * 0.28, 0.46 + tail * 0.24, n + (1.0 - tail) * 0.30);
	float fire_m = fire_len * fire_cut * smoothstep(0.02, 0.14, tail) * soft_rim;
	float heat = clamp((1.0 - tail * 1.55) * 0.85 + n * 0.42 - v_shell * 0.30, 0.0, 1.0);
	vec3 fire_rgb = mix(edge_color * 1.55, mid_color * 2.15, smoothstep(0.16, 0.56, heat));
	fire_rgb = mix(fire_rgb, core_color * 2.55, smoothstep(0.68, 0.96, heat));
	float a_fire = clamp(fire_m * 0.90 * v_alpha, 0.0, 0.92);

	vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.85) * (smoke_rgb * a_smoke);
	float alpha = a_fire + (1.0 - a_fire) * a_smoke;
	if (alpha < 0.015) {
		discard;
	}
	ALBEDO = premul * power;
	ALPHA = clamp(alpha, 0.0, 0.94);
	PREMUL_ALPHA_FACTOR = 1.0;
}
