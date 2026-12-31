shader_type spatial;
// Foam round a rock in the surf (StrandLayer): a torn ring that swells and draws back with the waves. On a flat square one unit wide, a little over the water.
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
uniform sampler2D noise : filter_linear, repeat_enable;
uniform sampler2D sea_foam : filter_linear_mipmap, repeat_enable;
varying vec3 at;
varying float own;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	own = fract(MODEL_MATRIX[3].x * 0.37 + MODEL_MATRIX[3].z * 0.61);
}
void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float ang = texture(noise, at.xz * 0.16 + own).r - 0.5;
	float far = length(p) + ang * 0.55;
	float beat = sin(TIME * 0.8 + own * 6.28);
	vec4 web = texture(sea_foam, at.xz / 4.6 + own + vec2(beat * 0.006, TIME * 0.003));
	vec4 fizz = texture(sea_foam, at.zx / 2.0 - vec2(0.0, TIME * 0.005));
	float much = smoothstep(0.98 + 0.05 * beat, 0.34, far);  // thick at the stone, lace further out
	much *= 0.86 + 0.14 * beat;
	float foam = smoothstep(1.02 - much, 1.26 - much * 0.6, web.r * 0.66 + fizz.r * 0.34 + fizz.g * 0.16 + 0.26 * much);
	ALBEDO = vec3(0.0);
	EMISSION = vec3(0.62, 0.68, 0.68) * (w3_sky + w3_sun * 0.55) * (0.82 + 0.18 * web.b);
	ALPHA = clamp(foam, 0.0, 1.0) * 0.92 * smoothstep(1.0, 0.86, length(p));
	ROUGHNESS = 1.0;
}
void light() {
}
