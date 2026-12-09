// The mountain surface: vertex colours carry the lighting and colour from the shape;
// this adds fine rock detail (grain, cracks and strata) in world space so it stays
// crisp at any size, and the same circle of transparency around the hero as trees and
// buildings (see see_through.gdshader), but only on strips standing in front of the hero
// (owner 2026-12-08: a mountain fades only when the hero is behind it).
shader_type canvas_item;

uniform vec2 hero_pos = vec2(0.0, 0.0);
uniform float hero_base_y = 0.0;  // world-space y of the hero's feet
uniform float radius = 120.0;
uniform float min_alpha = 0.1;
uniform float enabled = 1.0;
uniform sampler2D detail : repeat_enable, filter_linear_mipmap;

varying vec2 world_pos;
varying float base_y;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	base_y = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).y;  // the strip's ground line (its Y-sort origin)
}

void fragment() {
	vec4 c = COLOR;
	vec4 d1 = texture(detail, world_pos / 210.0);
	vec4 d2 = texture(detail, world_pos / 53.0 + vec2(0.37, 0.61));
	float grain = (d1.r - 0.5) * 0.22 + (d2.r - 0.5) * 0.3;
	float crack = smoothstep(0.0, 0.14, d2.g) * 0.3 + 0.7;
	float crack_big = smoothstep(0.0, 0.08, d1.g) * 0.2 + 0.8;
	c.rgb *= (1.0 + grain) * crack * crack_big;
	float d = distance(world_pos, hero_pos);
	float a = mix(min_alpha, 1.0, smoothstep(radius * 0.7, radius, d));
	float in_front = step(hero_base_y + 4.0, base_y);
	c.a *= mix(1.0, a, enabled * in_front);
	COLOR = c;
}
