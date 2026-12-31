shader_type spatial;
// Drops that fly up where falling water strikes (WaterFalls). Each quad is one drop on its way: thrown up, falling back, drawn out along its flight.
// INSTANCE_CUSTOM: its dice, how hard it was struck, which way it flies (turns), how large.
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
varying float left_;
varying vec3 at;
void vertex() {
	float d = INSTANCE_CUSTOM.x;
	float hard = INSTANCE_CUSTOM.y;
	float life = 0.42 + 0.40 * fract(d * 7.7);
	float turn = floor(TIME / life + d);
	float t = fract(TIME / life + d) * life;
	float r1 = fract(sin((d + turn * 0.137) * 91.7) * 43758.5);
	float r2 = fract(sin((d + turn * 0.219) * 47.3) * 24634.6);
	float way = (INSTANCE_CUSTOM.z + r1 * 0.35) * TAU;
	vec3 v = vec3(cos(way) * (0.35 + 1.1 * r2), 1.1 + 1.9 * r1 * r1 + 0.5 * r2, sin(way) * (0.35 + 1.1 * r2) + 0.35) * (0.55 + 0.55 * hard);
	v = mat3(MODEL_MATRIX) * v;
	vec3 p = MODEL_MATRIX[3].xyz + v * t - vec3(0.0, 3.4, 0.0) * t * t + vec3(r2 - 0.5, 0.0, r1 - 0.5) * 0.25;
	vec3 now = v - vec3(0.0, 6.8, 0.0) * t;
	vec3 seen = (VIEW_MATRIX * vec4(now, 0.0)).xyz;
	vec2 along = normalize(seen.xy + vec2(1e-4));
	float size = 0.016 + 0.030 * INSTANCE_CUSTOM.w;
	vec2 c = VERTEX.xy * vec2(size, size + length(seen.xy) * 0.018);
	vec3 mid = (VIEW_MATRIX * vec4(p, 1.0)).xyz + vec3(vec2(along.y, -along.x) * c.x + along * c.y, 0.0);
	at = p;
	left_ = smoothstep(0.0, 0.08, t / life) * smoothstep(1.0, 0.55, t / life);
	MODELVIEW_MATRIX = mat4(1.0);
	VERTEX = mid;
}
void fragment() {
	float r = length(UV - 0.5) * 2.0;
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	ALBEDO = vec3(0.0);
	EMISSION = vec3(0.86, 0.92, 0.95) * (w3_sky * 1.15 + w3_sun * 0.55 + lamp * 1.1);
	ALPHA = smoothstep(1.0, 0.35, r) * left_ * 0.85;
}
void light() {
}
