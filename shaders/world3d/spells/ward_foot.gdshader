shader_type spatial;
// Where the bubble of Mage Armour stands on the ground: a ring of light with signs in it that turns slowly.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
uniform sampler2D rune : filter_linear_mipmap, repeat_disable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
uniform float stays = 60.0;
instance uniform float age = 0.0;
instance uniform float hit = 10.0;

void fragment() {
	vec2 p = blocks((UV * 2.0 - 1.0) * 1.25, 1.0);
	float r = length(p);
	float a = age * 0.18;
	vec4 s = texture(rune, mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * p / 0.86 * 0.5 + 0.5);
	float band = smoothstep(0.58, 0.64, r) * (1.0 - smoothstep(0.86, 0.90, r));
	float young = exp(-max(age - 0.3, 0.0) * 2.2);
	float live = smoothstep(0.0, 0.25, age) * (1.0 - smoothstep(stays - 0.5, stays - 0.1, age)) * (0.34 + 1.2 * young + 1.1 * exp(-hit * 4.0));
	float touch = exp(-pow((r - 0.62) / 0.05, 2.0)) * 0.9 + exp(-max(r - 0.62, 0.0) * 5.0) * 0.30 * step(0.62, r);
	ALBEDO = (mix(mid, hot, 0.4) * (s.r + s.g) * band * 0.9 + mid * s.b * band * 0.35 + mid * touch) * live * (1.0 - smoothstep(1.0, 1.25, r));
}
