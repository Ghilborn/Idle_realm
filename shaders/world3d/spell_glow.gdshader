shader_type spatial;
// Focused atmospheric bloom & warm heat-scatter halo around bright spell cores & impacts (v2).
// Tighter exponential profile so it frames the sculpted flame tongues without washing them out.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(1.0, 0.94, 0.78);
uniform vec3 halo_color : source_color = vec3(1.0, 0.44, 0.08);

instance uniform float power = 1.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

void vertex() {
	vec3 scale = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(
		vec4(INV_VIEW_MATRIX[0].xyz * scale.x, 0.0),
		vec4(INV_VIEW_MATRIX[1].xyz * scale.y, 0.0),
		vec4(INV_VIEW_MATRIX[2].xyz * scale.z, 0.0),
		MODEL_MATRIX[3]
	);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r >= 1.0) {
		discard;
	}
	float t = age + phase * 9.7;
	float ang = atan(p.y, p.x);
	float rays = 0.90 + 0.10 * sin(ang * 5.0 + t * 5.2) * sin(ang * 3.0 - t * 3.7);
	float outer = exp(-r * r * 6.0) * (1.0 - smoothstep(0.65, 1.0, r)) * rays;
	float inner = exp(-r * r * 24.0);
	float flicker = 0.92 + 0.08 * sin(t * 23.0) + 0.05 * sin(t * 37.0 + 1.4);
	vec3 col = halo_color * (outer * 0.28) + core_color * (inner * 0.36);
	ALBEDO = col * power * flicker;
}
