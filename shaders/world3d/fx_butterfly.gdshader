shader_type spatial;
// Butterflies by day (WildDay): each roams round its own place, now up, now down, rests and flies on. Two wings to an instance (UV.x: 0 at the body, 1 at the tip).
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_opaque;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_wind;
varying vec3 tone;
varying vec3 rim;

vec3 path(vec4 r, float t) {
	return vec3(sin(t * 0.43 + r.y * 40.0) * 1.1 + sin(t * 1.13 + r.z * 20.0) * 0.45, 0.62 + 0.34 * sin(t * 0.71 + r.w * 30.0) + 0.16 * sin(t * 2.9 + r.x * 9.0), cos(t * 0.37 + r.w * 40.0) * 1.1 + cos(t * 0.97 + r.y * 20.0) * 0.45);
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	float t = TIME * (0.85 + 0.4 * r.z) + r.x * 90.0;
	t += 0.9 * sin(t * 0.29);  // (it dawdles, it hurries)
	vec3 here = path(r, t);
	vec3 way = path(r, t + 0.08) - here;
	here.y += 0.07 * sin(t * 9.0);
	float a = atan(way.x, way.z);
	float beat = sin(TIME * (17.0 + 7.0 * r.y) + r.w * 30.0) * 1.05 + 0.35;
	float side = sign(VERTEX.x);
	vec3 p = vec3(VERTEX.x * cos(beat), abs(VERTEX.x) * sin(beat), VERTEX.z);
	p = vec3(p.x * cos(a) + p.z * sin(a), p.y, p.z * cos(a) - p.x * sin(a)) * (1.0 + 0.35 * r.w);
	VERTEX = here + p;
	float k = fract(r.x * 5.3 + r.y);
	vec3 own = k < 0.34 ? vec3(0.46, 0.46, 0.40) : k < 0.58 ? vec3(0.62, 0.48, 0.05) : k < 0.80 ? vec3(0.66, 0.20, 0.02) : vec3(0.10, 0.22, 0.62);
	vec3 light = w3_sky * 0.9 + w3_sun * (0.30 + 0.25 * cos(beat));
	tone = own * light;
	rim = (k < 0.34 ? vec3(0.10, 0.09, 0.08) : vec3(0.035, 0.022, 0.016)) * light;
}

void fragment() {
	// UV.x 0 at the body, 1 at the tip. The fore wing reaches out and forward, the hind wing is a round fan; dark rims, veins and an eye.
	vec2 p = vec2(UV.x, UV.y * 2.0 - 1.0);
	float a = atan(p.y + 0.02, p.x + 0.0001);
	float r = length(vec2(p.x, (p.y + 0.02) * 0.92));
	float fa = (a - 0.72) / 0.42;
	float ha = (a + 0.78) / 0.50;
	float d = min(r / (0.30 + 0.68 * exp(-fa * fa)), r / (0.26 + 0.56 * exp(-ha * ha)));
	bool body = p.x < 0.055 * (1.0 - 0.6 * abs(p.y)) + 0.01 && abs(p.y - 0.04) < 0.58;
	if (d > 1.0 && !body) {
		discard;
	}
	float vein = smoothstep(0.86, 1.0, abs(sin(a * 11.0))) * smoothstep(0.35, 0.6, d) * 0.35;
	float eye = smoothstep(0.16, 0.08, length(p - vec2(0.50, 0.42)) * 1.3) * 0.8;
	ALBEDO = mix(tone * (0.75 + 0.4 * r), rim, clamp(smoothstep(0.80, 0.92, d) + vein + eye, 0.0, 1.0));
	if (body) {
		ALBEDO = rim;
	}
}
