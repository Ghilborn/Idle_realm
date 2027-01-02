shader_type spatial;
// The fishing line (Fishing3D): a band that always turns its breadth to the camera, never thinner than it can be drawn, in the light of the day. It catches the sun in places.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
uniform float breadth = 0.011;  // units
uniform vec3 tint = vec3(0.62, 0.61, 0.55);
varying float thin;
varying float glint;

void vertex() {  // NORMAL: along the line, UV.y: which side, UV.x: how far along
	vec3 along = (VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	vec2 over = normalize(vec2(-along.y, along.x) + vec2(1e-5));
	float pixel = 2.0 / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y);
	float wide = max(breadth, pixel * 1.25);
	thin = breadth / wide;
	vec4 p = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	p.xy += over * UV.y * wide * 0.5;
	glint = pow(0.5 + 0.5 * sin(UV.x * 23.0 + NORMAL.y * 9.0), 6.0);
	VERTEX = p.xyz;
	POSITION = PROJECTION_MATRIX * p;
}

void fragment() {
	ALBEDO = tint * (w3_sky * 1.0 + w3_sun * (0.28 + 0.8 * glint)) + 0.01;
	ALPHA = clamp(0.30 + 0.65 * thin, 0.0, 1.0) * 0.8;
}
