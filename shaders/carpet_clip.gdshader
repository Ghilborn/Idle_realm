// The grass carpet layer's material: the carpet stops at the rim contour of the water's coast (see coast_clip.gdshaderinc).
// A shader that already sits on the layer (the sway) includes the same file and multiplies its alpha by coast_grass_cover.
shader_type canvas_item;
#include "res://shaders/coast_clip.gdshaderinc"

varying vec2 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	vec4 c = COLOR;
	c.a *= coast_grass_cover(wp);
	COLOR = c;
}
