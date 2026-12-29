shader_type spatial;
// The molten floor of the Sunken Maw: dark skin that drifts and tears over slow fire. `wall` = the bare earth behind the rocks of the pit.
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://shaders/world3d/maw_hole.gdshaderinc"
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform bool wall = false;
uniform float molten = -3.6;
varying vec3 at_;

void vertex() {
	at_ = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(in_hole(at_), 1.0)).xyz;
}

void fragment() {
	if (outside(at_)) {
		discard;
	}
	if (wall) {
		float over = at_.y - maw.y - molten;
		float n = texture(noise, vec2(at_.x + at_.z, at_.y * 2.0) * 0.09).r;
		ALBEDO = vec3(0.30, 0.030, 0.008) * exp(-over * 1.1) * (0.5 + n) + vec3(0.006, 0.004, 0.005);
	} else {
		float t = mod(TIME, 4000.0);
		vec2 p = at_.xz * 0.055;
		vec2 bend = vec2(texture(noise, p * 0.8 + t * 0.0016).r, texture(noise, p.yx * 0.8 - t * 0.0013).r) - 0.5;
		float a = texture(noise, p * 1.5 + bend * 0.55 + vec2(t * 0.0021, 0.0)).r;
		float b = texture(noise, p * 4.1 + bend * 1.1 - vec2(0.0, t * 0.003)).r;
		float tear = 1.0 - smoothstep(0.0, 0.085, abs(a - 0.5));
		float fine = 1.0 - smoothstep(0.0, 0.05, abs(b - 0.5));
		float hot = clamp(tear * 0.95 + fine * 0.35 * smoothstep(0.35, 0.6, a) + smoothstep(0.60, 0.85, a) * (0.25 + 0.75 * b), 0.0, 1.0);
		hot *= 0.93 + 0.07 * sin(t * 1.7 + at_.x * 0.7);
		vec3 skin_ = vec3(0.055, 0.006, 0.004) * (0.5 + b);
		vec3 c = mix(skin_, vec3(0.62, 0.022, 0.006), smoothstep(0.05, 0.55, hot));
		c = mix(c, vec3(1.35, 0.20, 0.025), smoothstep(0.55, 1.0, hot));
		ALBEDO = c;
	}
}
