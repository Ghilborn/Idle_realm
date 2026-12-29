shader_type spatial;
// Split-second volumetric ignition flash & wispy heat-pressure puff (CombatFx, S5-22, v8).
// Replaces the flat neon ring with an asymmetric, razor-brief (0.14s) AAA detonation flash
// + broken tattered heat-wisp collar that sells impact weight without looking like a cartoon hoop!
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform float w3_voxel;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.84);
uniform vec3 mid_color : source_color = vec3(1.0, 0.52, 0.08);
uniform vec3 edge_color : source_color = vec3(0.84, 0.14, 0.02);

instance uniform float power = 1.0;
instance uniform float burst_u = 0.0;   // 0..1 fast flash lifetime (~0.15s)
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

void vertex() {
	// Camera-facing billboard so the detonation flash never reads as a flat horizontal saucer!
	vec4 view_pos = VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0);
	float sc = length(MODEL_MATRIX[0].xyz);
	view_pos.xy += VERTEX.xy * sc;
	POSITION = PROJECTION_MATRIX * view_pos;
	VERTEX = view_pos.xyz;
}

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

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	if (w3_voxel > 0.0) {
		float step_uv = clamp(w3_voxel * 1.5, 0.03, 0.10);
		p = floor(p / step_uv) * step_uv + step_uv * 0.5;
	}
	float r = length(p);
	if (r > 1.0) {
		discard;
	}
	float u = clamp(burst_u, 0.0, 1.0);
	float ang = atan(p.y, p.x);

	// Asymmetric star-burst flare + delicate tattered pressure wisp (NO uniform glowing hoop!).
	float n = n2(vec2(cos(ang) * 3.8 + phase * 8.1, sin(ang) * 3.8 + r * 3.0 - u * 4.0));
	float spikes = n2(vec2(cos(ang) * 9.5 + phase * 5.2, sin(ang) * 9.5 + r * 2.2));
	float flash_core = exp(-r * r * mix(16.0, 8.0, u)) * exp(-u * 6.5);
	float rays = pow(max(spikes, 0.0001), 3.4) * exp(-r * 3.6) * (1.0 - smoothstep(0.0, 0.65, u));

	// Whisper-thin broken heat-wave wisp (very low intensity, breaks apart into wisps).
	float r_front = mix(0.18, 0.92, pow(max(u, 0.0001), 0.55));
	float d = abs(r - (r_front + (n - 0.5) * 0.14));
	float wisp = exp(-d * d * 240.0) * smoothstep(0.35, 0.85, n) * (1.0 - u) * 0.28;

	vec3 col = mix(edge_color * 1.4, mid_color * 1.9, smoothstep(0.0, 0.6, flash_core + rays));
	col = mix(col, core_color * 2.6, clamp(flash_core * 1.2 + rays * 0.6, 0.0, 1.0));

	float fade = (1.0 - smoothstep(0.15, 1.0, u)) * smoothstep(1.0, 0.78, r);
	ALBEDO = col * (flash_core * 0.95 + rays * 0.65 + wisp) * fade * power;
}
