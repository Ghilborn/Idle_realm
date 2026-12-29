shader_type spatial;
// The sick green light that comes out of the swamp's grotto (Grotto3D). mode 0: the depth of the mouth itself; 1: its light on the ground before it, a fan that
// frays; 2: the haze that hangs in the mouth and creeps out, one upright quad to the camera.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sky;
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform int mode = 0;
const vec3 GLOW = vec3(0.14, 1.0, 0.20);
const vec3 HOT = vec3(0.62, 1.0, 0.42);

void fragment() {
	float t = mod(TIME, 4000.0);
	float beat = 0.90 + 0.07 * sin(t * 0.9) + 0.03 * sin(t * 2.3);
	float day = clamp(dot(w3_sky, vec3(0.33)) * 1.6, 0.0, 1.0);
	if (mode == 0) {
		vec2 u = UV;
		float jag = (texture(noise, u * vec2(1.1, 0.8)).r - 0.5) * 0.16;
		float cap = mix(0.36, 0.95, clamp((u.x - 0.16) / 0.58, 0.0, 1.0)) * mix(1.0, 0.45, smoothstep(0.74, 0.96, u.x));  // (PoiLayer.MOUTH_BACK_VOID_SHADER has the same roof)
		float a = clamp((1.0 - smoothstep(cap - 0.05, cap + 0.06, u.y + jag)) * smoothstep(0.0, 0.12, u.x) * smoothstep(1.0, 0.88, u.x), 0.0, 1.0);
		vec2 d = (u - vec2(0.52, 0.16)) * vec2(1.5, 1.35);
		float mist = texture(noise, u * vec2(0.6, 0.45) + vec2(t * 0.012, -t * 0.020)).r * 0.6 + texture(noise, u * 1.4 - vec2(t * 0.017, t * 0.01)).r * 0.4;
		float core = exp(-dot(d, d) * 7.0);
		float wisps = smoothstep(0.34, 0.66, mist);
		vec3 c = (GLOW * 0.62 * exp(-dot(d, d) * 5.5) * (0.12 + 0.88 * wisps) + HOT * core * core * 0.38 * (0.4 + 0.6 * wisps)) * beat + vec3(0.004, 0.020, 0.006);
		ALBEDO = c * a;
		ALPHA = a;
	} else if (mode == 1) {
		float far = UV.y;  // 0 at the mouth
		float x = (UV.x - 0.5) * 2.0;
		float wide = mix(0.34, 1.0, sqrt(far));
		float side = smoothstep(1.0, 0.25, abs(x) / wide);
		float mist = texture(noise, vec2(x * 0.22, far * 0.35 - t * 0.012)).r;
		ALBEDO = GLOW * side * pow(1.0 - far, 1.6) * (0.45 + 0.9 * mist) * beat * mix(0.34, 0.26, day);
		ALPHA = 0.0;
	} else {
		vec2 u = (UV - 0.5) * 2.0;
		float r = length(u * vec2(1.0, 1.12));
		float mist = texture(noise, UV * 0.55 + vec2(t * 0.010, t * 0.018)).r * 0.55 + texture(noise, UV * 1.2 + vec2(-t * 0.016, t * 0.029)).r * 0.45;
		float air = pow(clamp(1.0 - r, 0.0, 1.0), 1.4) * (0.15 + 1.35 * smoothstep(0.32, 0.72, mist)) * beat;
		vec2 s = vec2(UV.x * 11.0, UV.y * 9.0 + t * 0.22);
		vec2 cell = floor(s);
		float dice = fract(sin(dot(cell, vec2(12.99, 78.23))) * 4375.5);
		vec2 in_ = fract(s) - 0.5 - vec2(sin(t * 0.8 + dice * 20.0), cos(t * 0.6 + dice * 9.0)) * 0.24;
		float mote = step(0.80, dice) * smoothstep(0.075, 0.0, length(in_)) * smoothstep(1.0, 0.6, r) * (0.5 + 0.5 * sin(t * 1.6 + dice * 40.0));
		ALBEDO = GLOW * air * mix(0.15, 0.24, day) + HOT * mote * 0.9;
		ALPHA = 0.0;
	}
	PREMUL_ALPHA_FACTOR = 1.0;
}
