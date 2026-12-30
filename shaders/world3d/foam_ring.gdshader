shader_type spatial;
// Foam round a rock in the surf (StrandLayer): a torn ring that swells and draws back with the waves. On a flat square one unit wide, a little over the water.
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
uniform sampler2D noise : filter_linear, repeat_enable;
varying vec3 at;
varying float own;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	own = fract(MODEL_MATRIX[3].x * 0.37 + MODEL_MATRIX[3].z * 0.61);
}
void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float ang = texture(noise, at.xz * 0.21 + own).r - 0.5;
	float far = length(p) + ang * 0.42;
	float beat = sin(TIME * 0.9 + own * 6.28);
	float lace = texture(noise, at.xz * 0.95 + vec2(TIME * 0.03, 0.0)).r * 0.6 + texture(noise, at.zx * 2.1 - vec2(0.0, TIME * 0.04)).g * 0.4;
	float edge = 0.62 + 0.10 * beat;
	float ring = smoothstep(edge + 0.05, edge - 0.02, far) * smoothstep(edge - 0.30, edge - 0.03, far);
	float inner = smoothstep(edge, edge - 0.10, far) * 0.55;
	float foam = max(ring * smoothstep(0.36, 0.52, lace + 0.06), inner * smoothstep(0.50, 0.60, lace));
	ALBEDO = vec3(0.0);
	EMISSION = vec3(0.62, 0.68, 0.68) * (w3_sky + w3_sun * 0.55);
	ALPHA = clamp(foam, 0.0, 1.0) * 0.85;
	ROUGHNESS = 1.0;
}
void light() {
}
