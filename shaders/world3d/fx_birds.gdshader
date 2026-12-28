shader_type spatial;
// A handful of sparrows on the ground, one body an instance (AmbientLife): they peck and hop, and when somebody comes near they fly up and off.
// COLOR.a says what a corner is: 1 body, 0.5 wing (UV.x: how far out it lies, UV.y: which side).
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_opaque;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform float gone = 0.0;  // seconds since they took off, or until they land
uniform vec2 away = vec2(1.0, 0.0);
varying vec3 tone;

mat3 facing(vec3 way) {
	vec3 z = normalize(way);
	vec3 x = normalize(cross(vec3(0.0, 1.0, 0.0), z));
	return mat3(x, cross(z, x), z);
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	float t = max(gone - r.x * 0.35, 0.0);  // (not all at once)
	float up = smoothstep(0.0, 0.25, t);
	vec3 p = VERTEX;
	vec3 n = NORMAL;
	float beat = TIME * (0.9 + r.y) + r.z * 20.0;
	float wing = step(COLOR.a, 0.75);
	if (wing > 0.5) {
		float side = sign(UV.y - 0.5);
		float open = sin(TIME * 38.0 + r.w * 6.0) * 0.95 + 0.25;
		vec3 spread = vec3(side * (0.026 + cos(open) * UV.x), p.y + sin(open) * UV.x, p.z);
		vec3 shut = vec3(side * (0.037 - UV.x * 0.10), p.y - 0.012 + p.z * 0.25 - UV.x * 0.05, p.z * 0.9 - 0.012 - UV.x * 0.55);  // (laid back along the flank)
		p = mix(shut, spread, up);
		n = normalize(mix(vec3(side, 0.6, 0.0), vec3(-side * sin(open), cos(open), 0.0), up));
	}
	float peck = smoothstep(0.55, 0.8, sin(beat * 1.7)) * (0.55 + 0.25 * sin(TIME * 17.0 + r.x * 9.0)) * (1.0 - up);
	float c = cos(peck);
	float s = sin(peck);
	p = vec3(p.x, (p.y - 0.05) * c - p.z * s + 0.05, (p.y - 0.05) * s + p.z * c);
	float hop = max(sin(beat * 6.0), 0.0) * step(0.86, sin(beat * 0.6)) * (1.0 - up);
	float yaw = r.y * 6.283 + floor(beat * 0.35) * 1.3;
	vec2 d = normalize(away + vec2(r.y - 0.5, r.w - 0.5) * 1.3);
	vec3 way = normalize(mix(vec3(sin(yaw), 0.0, cos(yaw)), vec3(d.x, 0.75 - 0.2 * r.z, d.y), up));
	mat3 turn = facing(way);
	float speed = 2.6 + r.z;
	vec3 at = MODEL_MATRIX[3].xyz + vec3(d.x, 0.0, d.y) * speed * t * min(t * 1.5, 1.0) + vec3(0.0, hop * 0.035 + 1.5 * t * min(t * 2.0, 1.0), 0.0);
	vec3 w = at + turn * p * length(MODEL_MATRIX[0].xyz);
	n = turn * n;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb;
	tone = COLOR.rgb * (0.85 + 0.3 * r.w) * (w3_sky * (0.75 + 0.35 * n.y) + w3_sun * (0.15 + 0.6 * max(dot(n, -w3_sun_dir), 0.0)) + lamp * 0.8);
}

void fragment() {
	ALBEDO = tone;
}
