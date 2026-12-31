shader_type spatial;
// A foot or a hoof pressed into sand, earth or mud, or a wet sole on stone (HeroFx): lies flat on the ground and darkens or lightens it.
render_mode ambient_light_disabled, specular_disabled, blend_mix, depth_draw_never, fog_disabled, cull_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
uniform float now;  // seconds, as INSTANCE_CUSTOM.y counts them
varying flat vec4 about;  // 0 boot, 1 hoof (+ 2 = wet), born, how deep, how blurred
varying flat float life;
varying flat vec2 sun_at;  // the way to the sun, along the print's own axes
varying flat float seed;
varying flat vec3 tone;
varying float rim;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float value(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	about = INSTANCE_CUSTOM;
	life = COLOR.a * 256.0;
	tone = COLOR.rgb;
	vec2 to = -normalize(w3_sun_dir.xz + vec2(1e-5));
	vec3 across = normalize(MODEL_MATRIX[0].xyz), ahead = normalize(MODEL_MATRIX[2].xyz);
	sun_at = vec2(dot(to, across.xz), dot(to, ahead.xz));
	seed = fract(about.y * 7.31);
}

float round_box(vec2 p, vec2 b, float r) {
	vec2 q = abs(p) - b + r;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

// Under 0 inside the print, in units; x across, y to the toe.
float shape(vec2 p) {
	p += (vec2(value(p * 38.0 + seed * 40.0), value(p.yx * 38.0 + seed * 60.0)) - 0.5) * 0.016;
	if (mod(about.x, 2.0) > 0.5) {  // a shoe of iron, open behind
		float ring = abs(length(p * vec2(1.0, 0.90)) - 0.062) - 0.017;
		return max(ring, -(p.y + 0.045));
	}
	float ball = length((p - vec2(0.006, 0.062)) / vec2(0.056, 0.092)) - 1.0;
	float heel = round_box(p - vec2(0.0, -0.100), vec2(0.040, 0.046), 0.034);
	float arch = round_box(p - vec2(0.008, -0.030), vec2(0.026, 0.050), 0.02) + 0.008;
	return min(min(ball * 0.056, heel), arch);
}

float hollow(vec2 p, float blur) {  // 1 on its floor, 0 outside, a low wall of what was pressed aside round it
	float d = shape(p);
	float in_ = 1.0 - smoothstep(-blur, blur * 0.6, d);
	return in_ - 0.42 * exp(-pow((d - blur * 1.3) / (blur * 0.9), 2.0));
}

void fragment() {
	ALBEDO = tone;
	rim = 0.0;
	vec2 p = (UV - 0.5) * vec2(0.41, -0.41);
	float age = mod(now - about.y + 256.0, 256.0);  // (HeroFx.ROUND)
	float left = (1.0 - smoothstep(0.55, 1.0, age / life)) * smoothstep(0.0, 0.05, age);
	if (left <= 0.0) {
		discard;
	}
	float blur = about.w * (1.0 + 1.3 * age / life);
	if (about.x > 1.5) {  // a wet sole: only dark, it dries from its rim
		float d = shape(p);
		float wet = 1.0 - smoothstep(-0.018, 0.004, d + 0.045 * smoothstep(0.35, 1.0, age / life) + (value(p * 60.0 + seed * 9.0) - 0.5) * 0.03);
		EMISSION = w3_sky * 0.10;
		ALPHA = wet * about.z * left;
	} else {
		const float NEAR = 0.007;
		float h = hollow(p, blur);
		vec2 slope = vec2(hollow(p + vec2(NEAR, 0.0), blur) - h, hollow(p + vec2(0.0, NEAR), blur) - h) / NEAR * 0.030;  // (up out of the hollow)
		float faces = dot(slope, sun_at);  // above 0: this wall turns to the sun
		float day = clamp(dot(w3_sun, vec3(0.333)) * 1.2, 0.0, 1.0);
		float dark = (0.52 * max(h, 0.0) + max(-faces, 0.0) * mix(0.25, 0.90, day)) * about.z * left;
		float light = max(faces, 0.0) * 0.42 * day * about.z * left;
		ALPHA = clamp(dark + light, 0.0, 0.80);
		rim = light / max(dark + light, 0.001);
		EMISSION = tone * w3_sky * 0.55 * rim;
	}
}

void light() {  // (only the wall of a print that turns to the sun, and only where the sun gets to)
	DIFFUSE_LIGHT += rim * LIGHT_COLOR * ATTENUATION * 0.36;
}
