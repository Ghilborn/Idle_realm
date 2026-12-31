shader_type spatial;
// The sour puddle under the poison gas: it seethes, throws rings and dries up.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
uniform float born = 0.4;
uniform float stays = 5.0;
instance uniform float age = 0.0;
varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float t = age - born;
	if (t < 0.0) {
		discard;
	}
	vec2 w = blocks(at.xz, 1.0);
	vec2 p = blocks(UV * 2.0 - 1.0, 0.55);
	float n = texture(flow, w * 0.24).r;
	float r = length(p) + (n - 0.5) * 0.75;
	float size = 0.80 * (1.0 - exp(-t * 6.0)) * (1.0 - smoothstep(stays - 0.5, stays + 0.8, t) * 0.9);
	float wet = 1.0 - smoothstep(size - 0.16, size, r);
	vec2 cells = texture(flow, w * 0.55 + vec2(sin(age * 0.7), cos(age * 0.6)) * 0.03).ag;
	float seethe = smoothstep(0.10, 0.55, cells.x) * (0.5 + 0.5 * sin(age * 4.0 + cells.x * 9.0 + n * 14.0));
	float rim = smoothstep(size - 0.34, size - 0.10, r) * wet;
	vec3 light = light_at(at);
	vec3 col = mix(low * 0.55, mid * 0.75, seethe * 0.55) * (0.22 + 0.45 * light) + mid * (rim * 0.45 + cells.y * 0.20) + hot * exp(-t * 6.0) * 0.5;
	float a = wet * 0.66;
	ALBEDO = col * a;
	ALPHA = a;
	PREMUL_ALPHA_FACTOR = 1.0;
}
