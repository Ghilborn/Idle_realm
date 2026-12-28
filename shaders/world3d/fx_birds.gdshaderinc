// How a flock moves (fx_birds, fx_birds_shade): each walks a few steps, stops and pecks; when somebody comes near they fly up and off.
// INSTANCE_CUSTOM: four dice of the bird, the first in turn from 0 to 1.
uniform float gone = 0.0;  // seconds since they took off, or until they land
uniform vec2 away = vec2(1.0, 0.0);
const float SLOT = 3.4;  // seconds: a walk and a rest
const float WALK = 0.42;  // share of it on foot
const float ROOM = 0.42;  // units round its place

vec2 stop_of(vec4 r, float k) {
	vec2 h = fract(sin(vec2(dot(vec3(r.yz, k), vec3(12.99, 78.23, 37.72)), dot(vec3(r.zw, k), vec3(39.35, 11.14, 83.16)))) * 43758.55);
	return vec2(sin(h.x * 6.2832), cos(h.x * 6.2832)) * ROOM * (0.35 + 0.65 * h.y);
}

// -> how long it has been in the air (0 = on the ground); `on` = where on the ground, `way` = where it looks, `walks` = 1 on foot, `rest_` = 0 to 1 while it stands
float bird_goes(vec4 r, out vec2 on, out vec2 way, out float walks, out float rest_) {
	float t = max(gone - r.x * 0.35, 0.0);  // (not all at once)
	float beat = TIME_ / (SLOT * (0.8 + 0.5 * r.y)) + r.z * 20.0;
	float k = floor(beat);
	float f = fract(beat);
	vec2 a = stop_of(r, k - 1.0);
	vec2 b = stop_of(r, k);
	on = mix(a, b, clamp(f / WALK, 0.0, 1.0));
	vec2 was = normalize(a - stop_of(r, k - 2.0) + vec2(0.0001));
	vec2 next = normalize(b - a + vec2(0.0001));
	way = normalize(mix(was, next, smoothstep(0.0, 0.08, f)) + vec2(0.0002, 0.0001));
	walks = step(f, WALK) * (1.0 - step(0.0001, t));
	rest_ = clamp((f - WALK) / (1.0 - WALK), 0.0, 1.0);
	return t;
}

vec3 flown(vec4 r, float t, vec2 d) {
	return vec3(d.x, 0.0, d.y) * (2.6 + r.z) * t * min(t * 1.5, 1.0) + vec3(0.0, 1.5 * t * min(t * 2.0, 1.0), 0.0);
}

vec2 off_to(vec4 r) {
	return normalize(away + vec2(r.y - 0.5, r.w - 0.5) * 1.3);
}
