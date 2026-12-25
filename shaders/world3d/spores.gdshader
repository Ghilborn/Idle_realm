shader_type spatial;
// Sparks that rise and wander over the swamp. INSTANCE_CUSTOM: four dice.
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled;
varying vec3 tone;
void vertex() {
	vec4 d = INSTANCE_CUSTOM;
	float t = TIME * (0.05 + 0.05 * d.x) + d.y;
	float life = fract(t);
	vec3 p = MODEL_MATRIX[3].xyz + vec3(sin(t * 9.0 + d.z * 6.3) * 0.5, life * 2.6, cos(t * 7.0 + d.w * 6.3) * 0.5);
	float size = (0.030 + 0.030 * d.z) * (0.7 + 0.3 * sin(TIME * 3.0 + d.w * 20.0));
	tone = COLOR.rgb * sin(life * 3.14159);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(INV_VIEW_MATRIX[0].xyz * size, 0.0), vec4(INV_VIEW_MATRIX[1].xyz * size, 0.0), vec4(INV_VIEW_MATRIX[2].xyz, 0.0), vec4(p, 1.0));
}
void fragment() {
	float r = length(UV * 2.0 - 1.0);
	ALBEDO = tone * (max(1.0 - r, 0.0) * 0.5 + 2.0 * smoothstep(0.35, 0.1, r));
}
