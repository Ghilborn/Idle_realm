shader_type spatial;
// Leaves that come down from a tree, one small quad an instance (AmbientLife). The instance stands at the tree's foot and is as wide and as high
// as its crown; everything else is reckoned here: how it sails with the wind, turns over, lies on the ground for a while and is gone.
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_opaque;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_wind;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
varying vec3 tone;
varying float tip;

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	float life = 11.0 + 5.0 * r.w;
	float n = TIME / life + r.x;
	float age = fract(n);
	float again = fract(sin(floor(n) * 12.9898 + r.y * 78.233) * 43758.5453);  // (another place each time)
	float fall = min(age / 0.72, 1.0);
	float a = (r.y + again) * 6.283;
	float out_ = 0.35 + 0.6 * sqrt(fract(r.z + again));
	vec3 at = (MODEL_MATRIX * vec4(cos(a) * out_, (0.45 + 0.35 * r.w) * (1.0 - fall), sin(a) * out_, 1.0)).xyz;
	float air = 1.0 - smoothstep(0.94, 1.0, fall);
	float swing = TIME * (1.5 + r.z) + r.x * 40.0;
	at.xz += w3_wind.xy * w3_wind.z * fall * 2.6 + vec2(sin(swing), cos(swing * 0.8)) * 0.22 * min(fall * 6.0, 1.0) * mix(0.0, 1.0, max(air, 0.0));
	at.y += 0.02 + 0.05 * sin(swing * 2.0) * air;
	float turn = r.y * 6.283 + swing * 0.7 * air;
	float over = air * sin(swing * 1.3) * 1.3;
	vec3 u = vec3(cos(turn) * cos(over), sin(over), sin(turn) * cos(over));
	vec3 v = vec3(-sin(turn), 0.25 * air, cos(turn));
	float size = (0.085 + 0.045 * r.z) * smoothstep(0.0, 0.03, age) * (1.0 - smoothstep(0.93, 1.0, age));
	VERTEX = (inverse(MODEL_MATRIX) * vec4(at + (u * VERTEX.x * 0.62 + v * VERTEX.y) * size, 1.0)).xyz;
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb;
	tone = mix(mix(vec3(0.20, 0.26, 0.05), vec3(0.42, 0.30, 0.05), r.w), vec3(0.40, 0.15, 0.03), step(0.8, again));
	tone *= w3_sky * 0.9 + w3_sun * (0.35 + 0.25 * abs(u.y)) + lamp * 0.8;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float edge = 1.0 - p.y * p.y;
	if (abs(p.x) > edge * (0.75 - 0.25 * p.y)) {
		discard;
	}
	ALBEDO = tone * (abs(p.x) < 0.12 ? 1.25 : 0.95 + 0.12 * sign(p.x));
}
