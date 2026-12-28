shader_type spatial;
// The dark under each bird of a flock: it goes along with it on foot and pales as it flies up (AmbientLife; fx_birds.gdshaderinc).
render_mode unshaded, shadows_disabled, depth_draw_never, blend_mul, cull_disabled;
#define TIME_ time
uniform float time = 0.0;
#include "res://shaders/world3d/fx_birds.gdshaderinc"
varying float dark;

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	vec2 on;
	vec2 looks;
	float walks;
	float rest_;
	float t = bird_goes(r, on, looks, walks, rest_);
	vec3 fly = flown(r, t, off_to(r));
	float up = smoothstep(0.0, 0.22, t);
	dark = 0.62 * (1.0 - smoothstep(0.1, 1.4, fly.y));
	vec2 side = vec2(looks.y, -looks.x);
	vec2 c = side * VERTEX.x * 0.20 + looks * (VERTEX.y * 0.34 + 0.01);
	vec3 w = MODEL_MATRIX[3].xyz + vec3(on.x, 0.0, on.y) * (1.0 - up) + vec3(fly.x, 0.004, fly.z) + vec3(c.x, 0.0, c.y) * length(MODEL_MATRIX[0].xyz);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	ALBEDO = vec3(1.0 - dark * (1.0 - smoothstep(0.25, 1.0, d)));
}
