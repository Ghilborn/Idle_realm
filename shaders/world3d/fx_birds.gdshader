shader_type spatial;
// A handful of town pigeons, one body an instance (AmbientLife.bird).
// COLOR.a says what a corner is: 1 body, 0.75 neck and head, 0.5 wing (VERTEX: folded; UV.x: how far out it lies, UV.y: which side; UV2: spread), 0.25 leg.
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_opaque;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
#define TIME_ time
uniform float time = 0.0;
#include "res://shaders/world3d/fx_birds.gdshaderinc"
varying vec3 tone;

mat3 facing(vec3 way) {
	vec3 z = normalize(way);
	vec3 x = normalize(cross(vec3(0.0, 1.0, 0.0), z));
	return mat3(x, cross(z, x), z);
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	vec2 on;
	vec2 looks;
	float walks;
	float rest_;
	float t = bird_goes(r, on, looks, walks, rest_);
	float up = smoothstep(0.0, 0.22, t);
	vec3 p = VERTEX;
	vec3 n = NORMAL;
	bool head = COLOR.a > 0.7 && COLOR.a < 0.8;
	bool wing = COLOR.a > 0.45 && COLOR.a < 0.55;
	bool leg = COLOR.a < 0.3;
	float stride = time * 15.0 + r.w * 6.0;
	if (wing) {
		float side = UV.y > 0.5 ? 1.0 : -1.0;
		float open = sin(time * 34.0 + r.w * 6.0) * 0.85 + 0.25;
		float bend = open - UV.x * 0.5 * cos(time * 34.0 + r.w * 6.0);  // (the tip follows)
		vec3 spread = vec3(side * (0.03 + cos(bend) * UV2.x), 0.125 + sin(bend) * UV2.x, UV2.y);
		p = mix(p, spread, up);
		n = normalize(mix(n, vec3(-side * sin(bend), cos(bend), 0.0), up));
	}
	if (head) {  // it nods with every step
		p.z += walks * 0.016 * sin(stride) * smoothstep(0.10, 0.16, p.y);
	}
	if (leg) {
		float side = sign(p.x);
		p.z += walks * 0.030 * sin(stride * 0.5 + (side > 0.0 ? 3.14 : 0.0)) * (1.0 - smoothstep(0.0, 0.07, p.y));
		p.y = mix(p.y, 0.07, up);
	} else {  // three pecks while it stands
		float peck = smoothstep(0.12, 0.2, rest_) * (1.0 - smoothstep(0.72, 0.8, rest_)) * smoothstep(-0.2, 0.7, sin(rest_ * 19.0 + r.y * 6.0)) * (1.0 - up) * (1.0 - walks) * step(0.25, fract(r.x * 7.0 + r.z)) * 0.95;
		float c = cos(peck);
		float s = sin(peck);
		vec3 q = p - vec3(0.0, 0.085, 0.0);
		p = vec3(p.x, q.y * c - q.z * s + 0.085, q.y * s + q.z * c);
		n = vec3(n.x, n.y * c - n.z * s, n.y * s + n.z * c);
	}
	vec2 d = off_to(r);
	mat3 turn = facing(mix(vec3(looks.x, 0.0, looks.y), vec3(d.x, 0.55 - 0.2 * r.z, d.y), up));
	float size = length(MODEL_MATRIX[0].xyz);
	vec3 at = MODEL_MATRIX[3].xyz + vec3(on.x, 0.0, on.y) * (1.0 - up) + flown(r, t, d);
	vec3 w = at + turn * p * size;
	n = turn * n;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb;
	vec3 own = COLOR.rgb;
	if (!leg && r.w > 0.9) {  // (one in ten is white with some grey, one in seven brown)
		own = mix(own, vec3(0.36, 0.35, 0.33), 0.8);
	} else if (!leg && r.w < 0.15) {
		own = own.ggg * vec3(1.15, 0.78, 0.55);
	}
	own = pow(own, vec3(1.0 + 0.25 * (r.y - 0.5)));
	float low = leg ? 1.0 : mix(0.55, 1.0, smoothstep(0.045, 0.12, VERTEX.y * 0.0 + p.y));
	tone = own * low * (w3_sky * (0.80 + 0.40 * n.y) + w3_sun * (0.12 + 0.85 * max(dot(n, -w3_sun_dir), 0.0)) + lamp * 0.8);
}

void fragment() {
	ALBEDO = tone;
}
