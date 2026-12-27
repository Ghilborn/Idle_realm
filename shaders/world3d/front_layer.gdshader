shader_type spatial;
// Lays the picture of all that stands before the hero (FrontLayer) over the finished world, once and at one strength: ten trees behind each
// other fade as one does. There is one point of the layer to each point of the world's picture.
render_mode unshaded, blend_premul_alpha, depth_draw_always, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/see_through.gdshaderinc"
global uniform vec4 w3_hero;
uniform sampler2D layer : filter_nearest, repeat_disable;
uniform vec4 part;  // the part of the picture where something stands: its upper left corner and its size, 0 to 1
uniform vec2 middle;  // the middle of his body, in points
uniform float unit;  // points to a unit
uniform float deep;  // units from the camera's near to its far end

void vertex() {
	POSITION = vec4((part.xy + UV * part.zw) * 2.0 - 1.0, 1.0, 1.0);  // (down the picture, as in FRAGCOORD)
}

void fragment() {
	vec4 c = texelFetch(layer, ivec2(FRAGCOORD.xy), 0);
	if (c.a <= 0.0) {
		discard;
	}
	float not_yet = carried(c.rgb);
	float clear = w3_hero.w > 0.0 ? circle(length(FRAGCOORD.xy - middle) / unit / w3_hero.w) : 0.0;
	// As far away as the thing itself: a house before it still hides it.
	DEPTH = 1.0 - (1.0 - c.a) / 0.98 - (not_yet * clear * FRONT_PULL - 0.08) / deep;
	// It takes a little more light from the world than it gives of its own: a dark crown still shows on bright grass, and a white trunk or a
	// lit crown does not wash him out.
	clear *= 1.0 - not_yet;
	ALBEDO = c.rgb * (1.0 - (1.0 - FRONT_LEFT) * clear);
	ALPHA = 1.0 - (1.0 - FRONT_SHADE) * clear;
}
