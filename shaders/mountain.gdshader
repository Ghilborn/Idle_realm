// The mountain surface: vertex colours carry the lighting and colour from the shape;
// this adds fine rock detail (grain, cracks and strata) in world space so it stays
// crisp at any size, and the same circle of transparency around the hero as trees and
// buildings (see see_through.gdshader).
shader_type canvas_item;

uniform vec2 hero_pos = vec2(0.0, 0.0);
uniform float radius = 120.0;
uniform float min_alpha = 0.1;
uniform float enabled = 1.0;
uniform sampler2D detail : repeat_enable, filter_linear_mipmap;

varying vec2 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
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
	c.a *= mix(1.0, a, enabled);
	COLOR = c;
}
