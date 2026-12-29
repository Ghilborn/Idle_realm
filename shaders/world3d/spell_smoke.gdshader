shader_type spatial;
// AAA volumetric billowing pyroclastic smoke & internal-fire backlit plume (CombatFx, S5-22, v8).
// 18 staggered 3D puffs in one MultiMeshInstance3D (1 draw call):
//   INSTANCE_CUSTOM = (azimuth [0..1], elevation [0..1], speed [0..1], size/seed [0..1]).
// Each puff expands explosively with drag, rises thermally, spins gently, and is shaded as a
// true 3D cauliflower cloud: dark volcanic charcoal exterior + blazing molten-orange internal
// firelight glowing from the blast core through turbulent smoke crevices!
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform float w3_voxel;

uniform vec3 mid_color : source_color = vec3(1.0, 0.50, 0.08);
uniform vec3 edge_color : source_color = vec3(0.84, 0.14, 0.02);
uniform vec3 smoke_color : source_color = vec3(0.065, 0.052, 0.058);

instance uniform float power = 1.0;
instance uniform float burst_u = 0.0;   // 0..1 smoke lifetime (~0.95s)
instance uniform float age = 0.0;
instance uniform float spread = 0.65;
instance uniform float phase = 0.0;

varying vec2 v_p;
varying vec2 v_to_core;
varying float v_seed;
varying float v_u;
varying float v_tier;

const mat2 ROT = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float n2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(h21(i), h21(i + vec2(1.0, 0.0)), u.x),
		mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), u.x),
		u.y
	);
}

float fbm(vec2 p) {
	float v = n2(p) * 0.52;
	p = ROT * p * 2.08 + vec2(7.3, 4.1);
	v += n2(p) * 0.28;
	p = ROT * p * 2.05 + vec2(15.2, 9.7);
	v += n2(p) * 0.13;
	p = ROT * p * 2.03 + vec2(23.1, 17.4);
	v += n2(p) * 0.07;
	return v;
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;  // x: azimuth, y: elev/tier, z: speed, w: seed/size
	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float elev = mix(-0.12, 0.92, r.y);
	vec3 dir = normalize(vec3(cos(ang), elev, sin(ang)));

	// Staggered puff birth (0.00..0.09) so smoke erupts immediately around the fireball mantle.
	float delay = r.w * 0.07;
	float u = clamp((burst_u - delay) / max(1.0 - delay, 0.1), 0.0, 1.0);
	v_u = u;
	v_seed = fract(r.w * 7.31 + phase);
	v_tier = r.y;

	// Explosive outward surge with strong aerodynamic drag + thermal mushroom rise.
	float drag_curve = 1.0 - exp(-u * 5.2);
	float dist = spread * (0.20 + 0.92 * r.z) * drag_curve;
	float rise = spread * (0.18 + 0.88 * r.y) * pow(max(u, 0.0001), 0.85);
	vec3 local_pos = dir * dist + vec3(0.0, rise, 0.0);

	// Billowing size growth & gentle curl spin.
	float sz = spread * (0.28 + 0.24 * r.w) * mix(0.45, 1.38, pow(max(u, 0.0001), 0.48));
	float spin = (r.w > 0.5 ? 1.0 : -1.0) * (0.6 + 0.8 * r.z) * u + r.x * 6.2831853;
	float cs = cos(spin);
	float sn = sin(spin);
	vec2 q = VERTEX.xy;
	vec2 rq = vec2(q.x * cs - q.y * sn, q.x * sn + q.y * cs);

	vec4 view_ctr = VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 0.12 * spread, 0.0, 1.0);
	vec4 view_pos = VIEW_MATRIX * MODEL_MATRIX * vec4(local_pos, 1.0);
	// Slight depth offset so outer billows frame cleanly behind/around inner core.
	view_pos.xy += rq * sz;

	vec2 to_c = view_ctr.xy - view_pos.xy;
	v_to_core = length(to_c) > 0.001 ? normalize(to_c) : vec2(0.0, -1.0);
	v_p = q;

	POSITION = PROJECTION_MATRIX * view_pos;
	VERTEX = view_pos.xyz;
}

void fragment() {
	vec2 p = v_p;
	if (w3_voxel > 0.0) {
		float st = clamp(w3_voxel * 1.4, 0.04, 0.12);
		p = floor(p / st) * st + st * 0.5;
	}
	float r = length(p);
	if (r > 1.0 || v_u <= 0.001 || v_u >= 0.999) {
		discard;
	}

	// Turbulent curling cauliflower smoke silhouette (domain-warped 4-octave FBM).
	vec2 np = p * 2.15 + vec2(v_seed * 19.3, -v_u * 1.45 + v_seed * 11.7);
	vec2 warp = vec2(fbm(np + vec2(3.1, 7.4)), fbm(np + vec2(9.2, 1.8))) - 0.5;
	float n = fbm(np + warp * 1.35);
	float detail = fbm(np * 2.2 - warp * 1.1 + vec2(4.7, 8.3));

	// Erode smoke puff organically from edges inward as it cools & dissipates.
	float radial = 1.0 - smoothstep(0.22, 0.96, r + (n - 0.5) * 0.58 + (detail - 0.5) * 0.22);
	float erode_th = smoothstep(0.32, 0.98, v_u) * 0.68;
	float puff = smoothstep(erode_th, erode_th + 0.24, radial * (0.62 + 0.68 * n));
	if (puff < 0.01) {
		discard;
	}

	// Fake 3D spherical billow shading: top-left catches subtle cool night sky,
	// inner core-facing side catches blazing warm crimson-orange firelight from inside the blast!
	float z3 = sqrt(max(1.0 - r * r, 0.02));
	vec3 nrm = normalize(vec3(p.x + (n - 0.5) * 0.85, p.y + (detail - 0.5) * 0.85, z3));
	float sky_l = clamp(dot(nrm, normalize(vec3(-0.35, 0.82, 0.45))) * 0.55 + 0.45, 0.0, 1.0);

	// Subsurface fiery internal glow from the dying detonation heart!
	vec3 core_dir = normalize(vec3(v_to_core.x, v_to_core.y, 0.35));
	float face_core = clamp(dot(nrm, core_dir) * 0.65 + 0.42, 0.0, 1.0);
	float fire_life = exp(-v_u * 4.4) * (1.0 - smoothstep(0.42, 0.78, v_u));
	float crevice = smoothstep(0.32, 0.78, detail) * (0.45 + 0.55 * face_core);
	vec3 internal_fire = mix(edge_color * 1.35, mid_color * 2.10, clamp(fire_life * 1.35 * crevice, 0.0, 1.0)) * fire_life * crevice * 1.55;

	// Dense dark volcanic soot smoke contrasted against blazing internal firelight.
	vec3 soot = smoke_color * (0.34 + 0.78 * sky_l) + w3_sky * (0.14 + 0.24 * sky_l);
	vec3 col = soot + internal_fire;

	float fade_in = smoothstep(0.0, 0.07, v_u);
	float fade_out = 1.0 - smoothstep(0.58, 1.0, v_u);
	float alpha = puff * fade_in * fade_out * 0.86 * min(power, 1.0);

	ALBEDO = col;
	ALPHA = clamp(alpha, 0.0, 0.94);
}
