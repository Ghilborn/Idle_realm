shader_type spatial;
// Secondary rising wispy volcanic smoke plume sampling the Navier-Stokes fluid flipbook (CombatFx, S5-22, v9).
// Uses late frames (18..63) of fireball_burst_8x8.png so trailing rising smoke matches the exact fluid
// turbulence of the main detonation (ZERO cotton-ball procedural circles!).
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform float w3_voxel;

uniform sampler2D flipbook : filter_linear_mipmap, repeat_disable;
uniform vec3 mid_color : source_color = vec3(1.0, 0.44, 0.05);
uniform vec3 edge_color : source_color = vec3(0.78, 0.10, 0.015);
uniform vec3 smoke_color : source_color = vec3(0.045, 0.036, 0.040);

instance uniform float power = 1.0;
instance uniform float burst_u = 0.0;   // 0..1 trailing plume lifetime (~1.05s)
instance uniform float age = 0.0;
instance uniform float spread = 0.65;
instance uniform float phase = 0.0;

varying vec2 v_uv;
varying float v_u;
varying float v_seed;

vec4 sample_frame(vec2 cell_uv, float frame_idx) {
	float fi = clamp(frame_idx, 0.0, 63.0);
	float col = mod(fi, 8.0);
	float row = floor(fi / 8.0);
	vec2 inset = clamp(cell_uv, vec2(0.004), vec2(0.996));
	return texture(flipbook, (vec2(col, row) + inset) / 8.0);
}

vec4 sample_smoke_fluid(vec2 cell_uv, float u) {
	float f_cont = mix(18.0, 62.0, clamp(u, 0.0, 1.0));
	float f0 = floor(f_cont);
	float f1 = min(f0 + 1.0, 63.0);
	return mix(sample_frame(cell_uv, f0), sample_frame(cell_uv, f1), fract(f_cont));
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;  // x: azimuth, y: elev, z: speed, w: seed
	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float elev = mix(0.15, 0.90, r.y);
	vec3 dir = normalize(vec3(cos(ang), elev, sin(ang)));

	float delay = 0.06 + r.w * 0.10;
	float u = clamp((burst_u - delay) / max(1.0 - delay, 0.1), 0.0, 1.0);
	v_u = u;
	v_seed = r.w;

	float drag = 1.0 - exp(-u * 3.8);
	float dist = spread * (0.18 + 0.42 * r.z) * drag;
	float rise = spread * (0.28 + 0.78 * r.y) * pow(max(u, 0.0001), 0.85);
	vec3 local_pos = dir * dist + vec3(0.0, rise, 0.0);

	float sz = spread * (0.72 + 0.36 * r.w) * mix(0.65, 1.32, pow(max(u, 0.0001), 0.50));
	float spin = (r.w > 0.5 ? 1.0 : -1.0) * (0.35 + 0.45 * r.z) * u + (r.x - 0.5) * 1.4;
	float cs = cos(spin);
	float sn = sin(spin);
	vec2 q = VERTEX.xy;
	vec2 rq = vec2(q.x * cs - q.y * sn, q.x * sn + q.y * cs);

	vec4 view_pos = VIEW_MATRIX * MODEL_MATRIX * vec4(local_pos, 1.0);
	view_pos.z -= 0.14;
	view_pos.xy += rq * sz;

	float flip_x = r.w > 0.5 ? -1.0 : 1.0;
	v_uv = vec2(q.x * 0.5 * flip_x + 0.5, 0.5 - q.y * 0.5);
	POSITION = PROJECTION_MATRIX * view_pos;
	VERTEX = view_pos.xyz;
}

void fragment() {
	if (v_u <= 0.001 || v_u >= 0.999) {
		discard;
	}
	vec2 uv = v_uv;
	if (w3_voxel > 0.0) {
		float st = clamp(w3_voxel * 0.65, 0.015, 0.045);
		uv = floor(uv / st) * st + st * 0.5;
	}
	vec4 s = sample_smoke_fluid(uv, v_u);
	float soot = s.b * s.a;
	if (soot < 0.015) {
		discard;
	}

	float eps = 0.016;
	float sR = sample_smoke_fluid(uv + vec2(eps, 0.0), v_u).b;
	float sL = sample_smoke_fluid(uv - vec2(eps, 0.0), v_u).b;
	float sD = sample_smoke_fluid(uv + vec2(0.0, eps), v_u).b;
	float sU = sample_smoke_fluid(uv - vec2(0.0, eps), v_u).b;
	vec3 nrm = normalize(vec3((sL - sR) * 4.5, (sD - sU) * 4.5, 0.55));

	float sky_l = clamp(dot(nrm, normalize(vec3(-0.3, 0.85, 0.4))) * 0.55 + 0.45, 0.0, 1.0);
	float under_fire = clamp(dot(nrm, vec3(0.0, -0.85, 0.35)) * 0.7 + 0.25, 0.0, 1.0);
	float fire_life = exp(-v_u * 4.2);

	vec3 col = smoke_color * (0.30 + 0.75 * sky_l) + w3_sky * (0.12 + 0.20 * sky_l);
	col += mix(edge_color, mid_color * 1.4, fire_life) * under_fire * fire_life * (0.4 + 0.6 * s.g) * 0.85;

	float fade = smoothstep(0.0, 0.14, v_u) * (1.0 - smoothstep(0.60, 1.0, v_u));
	ALBEDO = col;
	ALPHA = clamp(soot * fade * 0.78 * min(power, 1.0), 0.0, 0.86);
}
