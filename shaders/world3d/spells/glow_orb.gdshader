shader_type spatial;
// The orb of the Glow spell, on one card: a ball in which blue light turns, two thin rings on which sparks run, a halo.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
instance uniform float age = 0.0;
instance uniform float power = 1.0;

void vertex() {
	vec4 p = VIEW_MATRIX * MODEL_MATRIX[3];
	p.xy += VERTEX.xy * length(MODEL_MATRIX[0].xyz);
	p.z += 0.4;
	VERTEX = p.xyz;
	POSITION = PROJECTION_MATRIX * p;
}

const float BALL = 0.255;

// Threads of light that wind round the ball, thinner and fainter further out.
float wisps(vec2 p, float r, float turn, float seed) {
	float a = atan(p.y, p.x) / 6.2831853;
	float w = texture(flow, vec2(a * 1.0 + r * 1.5 - turn, r * 0.55 - age * 0.10 + seed)).r - 0.5;
	return texture(flow, vec2(a * 2.0 + r * 2.4 - turn * 2.0 + w * 0.35, r * 0.9 - age * 0.16 + seed + w * 0.25)).g;
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.4 * vec2(1.0, -1.0);
	if (w3_voxel > 0.0) {
		p = blocks(p, 0.6);
	}
	p /= max(power, 0.05);
	float r = length(p);
	float breath = 1.0 + 0.22 * sin(age * 2.6);
	float away = 1.0 - smoothstep(0.55, 1.16, r);
	float w1 = wisps(p, r, age * 0.16, 0.0), w2 = wisps(p * vec2(-1.0, 1.0), r, age * 0.11, 0.5);
	float crown = exp(-max(r - BALL, 0.0) * 7.5);
	vec3 halo = mid * (exp(-r * r * 3.6) * 0.40 + exp(-max(r - BALL, 0.0) * 7.0) * 0.55) * breath;
	halo += mix(mid, hot, 0.30) * (w1 * w1 * 1.6 + w2 * w2 * 1.2) * crown * 1.1;
	vec3 col = halo * away;
	float cover = 0.0;
	float in_ = 1.0 - smoothstep(BALL - 0.016, BALL + 0.004, r);
	if (in_ > 0.0) {
		vec3 n = vec3(p / BALL, 0.0);
		n.z = sqrt(max(1.0 - dot(n.xy, n.xy), 0.0));
		vec2 uv = vec2(atan(n.x, n.z) / 6.2831853 + age * 0.11, n.y * 0.32);
		float w = texture(flow, uv * 1.4 + vec2(0.0, age * 0.06)).r - 0.5;
		float vein = texture(flow, uv * vec2(2.0, 1.5) + w * 0.30 - age * 0.05).g;
		float cloud = texture(flow, uv * vec2(1.0, 1.3) + w * 0.40 + age * 0.04).r;
		float rim = pow(1.0 - n.z, 1.8);
		float heart = exp(-dot(n.xy, n.xy) * 2.6);
		cloud = smoothstep(0.25, 0.75, cloud);
		vec3 ball = mix(low * 1.6 + mid * 0.25, mid * 1.35, cloud) + mix(mid, hot, 0.40) * vein * 0.75 + mix(mid, hot, 0.75) * heart * heart * (0.60 + 0.35 * sin(age * 2.6)) + hot * pow(heart, 9.0) * (1.0 + 0.5 * sin(age * 2.6)) + mix(mid, hot, 0.35) * rim * 1.5;
		ball += hot * exp(-dot(n.xy - vec2(-0.42, 0.46), n.xy - vec2(-0.42, 0.46)) * 30.0) * 0.8;
		col = mix(col, ball, in_);
		cover = in_ * 0.96;
	}
	ALBEDO = col * min(power, 1.0);
	ALPHA = clamp(cover + dot(col, vec3(0.10)) * away, 0.0, 1.0) * min(power, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
