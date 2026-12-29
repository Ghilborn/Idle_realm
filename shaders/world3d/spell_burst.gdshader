shader_type spatial;
// AAA volumetric directional flame tongues & boiling pyroclastic core (CombatFx, S5-22, v8).
// 16 layered camera-facing fire puffs & velocity-stretched licking flame lances in one MultiMeshInstance3D:
//   INSTANCE_CUSTOM = (azimuth [0..1], tier_elev [0..1], speed [0..1], seed/kind [0..1]).
//   - Inner 4 puffs (r.y < 0.26): boiling incandescent blackbody core that fractures into molten veins.
//   - Outer 12 jets (r.y >= 0.26): asymmetric stretched flame lances whipping outward & curling upward
//     with ragged dark-soot flame tips and razor-crisp cellular fire erosion (ZERO round cartoon blobs!).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform float w3_voxel;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.82);
uniform vec3 mid_color : source_color = vec3(1.0, 0.50, 0.08);
uniform vec3 edge_color : source_color = vec3(0.84, 0.14, 0.02);
uniform vec3 smoke_color : source_color = vec3(0.055, 0.040, 0.044);

instance uniform float power = 1.0;
instance uniform float burst_u = 0.0;   // 0..1 fireball lifetime (~0.56s)
instance uniform float age = 0.0;
instance uniform float spread = 0.56;
instance uniform float phase = 0.0;

varying vec2 v_p;
varying float v_seed;
varying float v_u;
varying float v_is_core;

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
	float v = n2(p) * 0.54;
	p = ROT * p * 2.11 + vec2(6.7, 3.9);
	v += n2(p) * 0.29;
	p = ROT * p * 2.07 + vec2(14.3, 10.1);
	v += n2(p) * 0.17;
	return v;
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;  // x: azimuth, y: tier/elev, z: speed, w: seed
	bool is_core = r.y < 0.26;
	v_is_core = is_core ? 1.0 : 0.0;
	v_seed = fract(r.w * 5.71 + phase);

	float delay = is_core ? 0.0 : (r.w * 0.045);
	float dur_scale = is_core ? 0.72 : (0.76 + 0.34 * r.z);
	float u = clamp((burst_u - delay) / max(dur_scale, 0.1), 0.0, 1.0);
	v_u = u;

	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float elev = is_core ? mix(-0.1, 0.35, r.y / 0.26) : mix(-0.18, 0.96, (r.y - 0.26) / 0.74);
	vec3 dir = normalize(vec3(cos(ang), elev, sin(ang)));

	float snap = 1.0 - exp(-u * 6.8);
	float dist = spread * (is_core ? (0.10 * snap) : ((0.14 + 0.56 * r.z) * snap));
	float rise = spread * (is_core ? 0.16 : (0.14 + 0.54 * r.y)) * pow(max(u, 0.0001), 0.80);
	vec3 local_pos = dir * dist + vec3(0.0, rise, 0.0);

	// Velocity direction for turbulent billowing flame tongues rising & curling organically!
	vec3 vel = dir * (1.0 - 0.60 * u) + vec3(0.0, 0.60 + 0.90 * u, 0.0);
	vec4 view_pos = VIEW_MATRIX * MODEL_MATRIX * vec4(local_pos, 1.0);
	vec3 view_vel = (VIEW_MATRIX * MODEL_MATRIX * vec4(vel, 0.0)).xyz;
	vec2 vdir = length(view_vel.xy) > 0.001 ? normalize(view_vel.xy) : vec2(0.0, 1.0);
	vec2 vperp = vec2(-vdir.y, vdir.x);

	float w_sz = spread * (is_core ? (0.40 + 0.18 * r.w) : (0.28 + 0.18 * r.w)) * mix(0.55, 1.32, pow(max(u, 0.0001), 0.42));
	float stretch = is_core ? 1.06 : mix(1.32, 1.06, u);

	if (is_core) {
		float spin = (r.w > 0.5 ? 1.0 : -1.0) * u * 1.2 + r.x * 6.2831853;
		float cs = cos(spin);
		float sn = sin(spin);
		vec2 rq = vec2(VERTEX.x * cs - VERTEX.y * sn, VERTEX.x * sn + VERTEX.y * cs);
		view_pos.xy += rq * w_sz;
	} else {
		// Stretch flame tongue outward along blast jet; shift slightly forward so root stays anchored in core.
		view_pos.xy += vperp * (VERTEX.x * w_sz) + vdir * ((VERTEX.y + 0.20) * w_sz * stretch);
	}
	v_p = VERTEX.xy;

	POSITION = PROJECTION_MATRIX * view_pos;
	VERTEX = view_pos.xyz;
}

void fragment() {
	vec2 p = v_p;
	if (w3_voxel > 0.0) {
		float st = clamp(w3_voxel * 1.4, 0.04, 0.12);
		p = floor(p / st) * st + st * 0.5;
	}
	if (v_u <= 0.001 || v_u >= 0.999) {
		discard;
	}

	// Soft organic billowing taper (merges seamlessly into chaotic pyroclastic cloud, zero lotus petals!).
	vec2 q = p;
	if (v_is_core < 0.5) {
		float taper = mix(0.94, 1.36, clamp(q.y * 0.5 + 0.5, 0.0, 1.0));
		q.x *= taper;
	}
	float r = length(q);
	if (r > 1.05) {
		discard;
	}

	// Fast upward-advecting 3-octave domain-warped flame turbulence + cellular ridge fissures.
	vec2 np = p * vec2(2.6, 2.2) + vec2(v_seed * 17.1, -v_u * 4.4 + v_seed * 9.3);
	vec2 warp = vec2(fbm(np + vec2(2.4, 5.8)), fbm(np * 1.35 + vec2(8.9, -v_u * 2.5))) - 0.5;
	float n = fbm(np + warp * 1.55);
	float ridge = pow(max(1.0 - abs(n * 2.0 - 1.0), 0.0001), 2.0);

	// Crisp ragged flame silhouette eroding into licking fire wisps (NOT soft foggy gradient!).
	float radial = 1.0 - smoothstep(0.18, 0.94, r + (n - 0.5) * 0.62);
	float erode = mix(0.10, 0.84, smoothstep(0.08, 0.96, v_u));
	float flame_shape = smoothstep(erode, erode + 0.16, radial * (0.52 + 0.78 * n + 0.34 * ridge));
	if (flame_shape < 0.01) {
		discard;
	}

	// Blackbody heat gradient: blinding white-gold center -> roaring orange -> deep ruby -> dark soot tip!
	float heat = clamp(
		(1.0 - v_u * 1.18) * (0.55 + 0.55 * v_is_core)
		+ radial * 0.52
		+ ridge * 0.42
		+ (n - 0.5) * 0.36
		- (1.0 - v_is_core) * max(p.y, 0.0) * 0.32,
		0.0, 1.25
	);

	// Dark soot edge fringe right around the licking flame tips gives dramatic AAA studio contrast!
	float soot_rim = smoothstep(0.10, 0.34, flame_shape) * (1.0 - smoothstep(0.24, 0.52, heat));
	float fire_core = smoothstep(0.18, 0.56, heat) * flame_shape;

	vec3 c1 = mix(edge_color * 1.25, mid_color * 1.65, smoothstep(0.18, 0.58, heat));
	vec3 fire_rgb = mix(c1, core_color * 1.95, smoothstep(0.74, 1.12, heat) * (0.35 + 0.65 * v_is_core));
	// Crisp ignition snap in the first 0.07s only (never clips whole fireball to white!).
	fire_rgb *= (1.0 + exp(-v_u * 18.0) * (0.45 * v_is_core + 0.15));

	float fade = smoothstep(0.0, 0.025, v_u) * (1.0 - smoothstep(0.62, 1.0, v_u));
	float a_fire = clamp(fire_core * fade * 0.95, 0.0, 0.95);
	float a_soot = clamp(soot_rim * fade * 0.72, 0.0, 0.75);

	vec3 premul = fire_rgb * a_fire + (1.0 - a_fire) * (smoke_color * a_soot);
	float alpha = a_fire + (1.0 - a_fire) * a_soot;

	float vis = clamp(power, 0.0, 1.6);
	ALBEDO = premul * vis;
	ALPHA = clamp(alpha * min(vis, 1.0), 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
