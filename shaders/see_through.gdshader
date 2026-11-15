// Circle of transparency (like the classic setting): anything drawn with this material
// fades where it comes within `radius` pixels of the hero, so trees and buildings never
// hide them. The hero, NPCs and the ground don't use it.
shader_type canvas_item;

uniform vec2 hero_pos = vec2(0.0, 0.0);  // world-space centre of the circle
uniform float radius = 72.0;
uniform float min_alpha = 0.3;
uniform float enabled = 1.0;

varying vec2 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	vec4 c = COLOR;  // already the texture times the vertex colour
	float d = distance(world_pos, hero_pos);
	float a = mix(min_alpha, 1.0, smoothstep(radius * 0.7, radius, d));
	c.a *= mix(1.0, a, enabled);
	COLOR = c;
}
