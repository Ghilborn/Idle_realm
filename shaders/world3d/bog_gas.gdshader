shader_type spatial;
// Curling Volumetric Toxic Green Swamp Gas / Miasma Shader (S5-13, BogOasis3D, v3).
// MultiMeshInstance3D of rising swirling gas wisps hovering off each small swamp water pool:
//   INSTANCE_CUSTOM = (phase [0..1], speed [0..1], sway [0..1], size [0..1]).
// Uses C-infinity analytic domain-warped ripples (ZERO grid seams, ZERO sharp quad edges!).
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 gas_deep : source_color = vec3(0.06, 0.42, 0.16);
uniform vec3 gas_glow : source_color = vec3(0.32, 0.96, 0.44);
uniform float density = 0.42;

varying vec2 v_p;
varying float v_life;
varying float v_seed;

const mat2 ROT = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));

float snoise(vec2 p) {
	float v = sin(p.x * 1.15 + sin(p.y * 0.95 + 0.5)) * 0.38;
	v += cos(p.y * 1.25 - sin(p.x * 1.05 - 0.8)) * 0.34;
	vec2 q = ROT * p * 1.85 + vec2(1.9, -2.3);
	v += sin(q.x * 1.21 + cos(q.y * 1.31)) * 0.28;
	return v * 0.5 + 0.5;
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;  // x: phase, y: speed, z: sway_dir, w: size
	float spd = 0.18 + 0.14 * r.y;
	float u = fract(TIME * spd + r.x);
	v_life = u;
	v_seed = r.x * 11.7 + r.z * 7.3;

	float ang = r.z * 6.2831853 + u * 2.2;
	float rad = (0.08 + 0.34 * r.w) * (0.45 + 0.85 * u);
	float rise = 0.04 + u * (0.68 + 0.42 * r.y);
	vec3 offset = vec3(cos(ang) * rad, rise, sin(ang) * rad);

	float sz = (0.28 + 0.26 * r.w) * mix(0.65, 1.35, u);
	float spin = (r.z > 0.5 ? 1.0 : -1.0) * u * 1.1 + r.x * 6.283;
	float cs = cos(spin);
	float sn = sin(spin);
	vec2 rq = vec2(VERTEX.x * cs - VERTEX.y * sn, VERTEX.x * sn + VERTEX.y * cs);

	// Camera-facing wisp anchored to instance transform origin + rising curl offset.
	vec4 view_pos = VIEW_MATRIX * MODEL_MATRIX * vec4(offset, 1.0);
	view_pos.xy += rq * sz;
	v_p = VERTEX.xy;

	POSITION = PROJECTION_MATRIX * view_pos;
	VERTEX = view_pos.xyz;
}

void fragment() {
	vec2 p = v_p;
	float r = length(p);
	if (r > 1.0) {
		discard;
	}
	vec2 np = p * 2.1 + vec2(v_seed, -TIME * 0.45 + v_life * 1.6);
	vec2 warp = vec2(snoise(np + vec2(2.1, 5.4)), snoise(np + vec2(7.3, 1.8))) - 0.5;
	float n = snoise(np + warp * 1.35);

	float radial = 1.0 - smoothstep(0.12, 0.96, r + (n - 0.5) * 0.36);
	float wisp = smoothstep(0.26, 0.82, n) * radial * radial;
	float fade = smoothstep(0.0, 0.22, v_life) * (1.0 - smoothstep(0.55, 1.0, v_life));

	vec3 col = mix(gas_deep, gas_glow, smoothstep(0.30, 0.88, n * (1.0 - v_life * 0.55)));
	ALBEDO = col;
	ALPHA = clamp(wisp * fade * density, 0.0, 0.72);
}
