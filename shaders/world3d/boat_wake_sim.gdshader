shader_type canvas_item;
// The water round the hero's boat (Boat3D): one step of waves on a field that goes with it, made as wake_sim.gdshader has it, but the boat's whole hull pushes through it: the
// water stands up before the bow and runs off to both sides as a wedge of waves, is white along the strakes, and churns for a long way behind the stern.
// r how high the water stands, g how high it stood a step ago, b froth. Two fields take turns: each reads the other.
render_mode unshaded, blend_disabled;
uniform sampler2D before : filter_nearest, repeat_disable;
uniform vec2 shift;  // how far the field has moved on since, in texels
uniform float fresh = 0.0;  // 1: start with still water
uniform float wave = 0.3;  // (speed x time / texel) squared
uniform float keep = 0.99;
uniform float froth_keep = 0.98;
uniform float texel = 0.1;  // units
uniform float time_step = 0.016;
uniform vec4 hull;  // its middle in texels, the way its bow points
uniform vec3 hull_is;  // half its length, half its breadth in units, how fast it goes through the water (units a second)
uniform vec4 blades[2];  // of the oars: texel x, y, which way it is pushed through the water and how hard
uniform vec2 blade_more[2];  // froth, how hard it strikes the water now
uniform float now = 0.0;

uniform float gone = 1.0;  // 0 to 1: it only begins

float dice(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

float breath(float x, float seed) {  // 0 to 1, smooth in time: no two waves of it are alike
	float f = fract(x);
	return mix(dice(vec2(floor(x), seed)), dice(vec2(floor(x) + 1.0, seed)), f * f * (3.0 - 2.0 * f));
}

void fragment() {
	ivec2 size = textureSize(before, 0);
	ivec2 p = ivec2(FRAGCOORD.xy);
	ivec2 q = p + ivec2(round(shift));
	vec4 mid = vec4(0.0);
	float round_ = 0.0;
	float froth = 0.0;
	if (fresh < 0.5) {
		for (int y = -1; y <= 1; y++) {
			for (int x = -1; x <= 1; x++) {
				ivec2 k = q + ivec2(x, y);
				vec4 t = any(lessThan(k, ivec2(0))) || any(greaterThanEqual(k, size)) ? vec4(0.0) : texelFetch(before, k, 0);
				if (x == 0 && y == 0) {
					mid = t;
				} else {
					float w = abs(x) + abs(y) == 2 ? 0.05 : 0.20;
					round_ += t.r * w;
					froth += t.b * w;
				}
			}
		}
	}
	float h = mid.r + (mid.r - mid.g) * keep + (round_ - mid.r) * wave;
	h *= mix(1.0, keep, 0.35);
	float b = mix(mid.b, froth, 0.020) * froth_keep;
	vec2 d = (vec2(p) + 0.5 - hull.xy) * texel;
	float along = dot(d, hull.zw);
	float across = dot(d, vec2(-hull.w, hull.z));
	float a = along / hull_is.x;  // -1 at the stern, 1 at the bow
	float fast = hull_is.z;
	float go = clamp(fast / 1.6, 0.0, 1.5);
	float wide = a > 0.0 ? pow(max(1.0 - pow(min(a, 1.0), 2.1), 0.0), 0.72) : 1.0 - 0.42 * pow(min(-a, 1.0), 2.2);
	float side = abs(across) - wide * hull_is.y;  // units from the strakes, minus: under the boat
	float in_boat = step(abs(a), 1.0) * smoothstep(0.10, -0.15, side);
	float t = time_step;
	h = mix(h, 0.0, in_boat * 0.55);  // it lies on the water: no wave runs on under it
	float bow = exp(-pow((a - 0.86) / 0.16, 2.0)) * exp(-pow(max(side, 0.0) / 0.20, 2.0)) * step(a, 1.14);
	float quarter = exp(-pow((a + 0.92) / 0.15, 2.0)) * exp(-pow(max(side, 0.0) / 0.26, 2.0));
	float beat = breath(now * 3.1, sign(across)) * 0.65 + breath(now * 7.3, sign(across) + 5.0) * 0.5;
	h += (bow * 5.2 * beat - quarter * 1.5) * go * t * gone;
	b += smoothstep(0.10, 0.34, h) * dice(vec2(p) + floor(now * 30.0)) * t * 2.2 * step(0.0, side);  // the crests break
	float shake = 0.5 + 0.5 * sin(now * 7.0 + across * 5.0) * sin(now * 4.3 - across * 9.0);
	float grain = dice(vec2(p) + floor(now * 30.0));
	float lap = exp(-pow((side - 0.05) / 0.10, 2.0)) * step(abs(a), 1.02);  // along the strakes
	b += lap * (0.30 + 1.6 * go * smoothstep(-0.9, 0.7, a) * (0.4 + 0.6 * grain)) * t * 1.15;
	b += bow * go * go * (0.2 + 1.1 * grain) * beat * t * 4.6;
	float churn = exp(-pow((a + 1.06) / 0.07, 2.0)) * exp(-pow(across / (hull_is.y * 0.42), 2.0));  // behind the stern
	b += churn * go * (0.15 + 1.1 * grain * shake) * t * 5.5;
	h += churn * go * (grain - 0.5) * 2.0 * t * 6.0;
	for (int i = 0; i < 2; i++) {
		vec2 e = (vec2(p) + 0.5 - blades[i].xy) * texel / 0.20;
		float r = dot(e, e);
		float g = exp(-r);
		h += dot(e, blades[i].zw) * g;
		h += blade_more[i].y * (1.0 - r) * g * (0.1 + 1.8 * breath(atan(e.y, e.x) * 1.3 + now * 2.0, float(i)));  // (torn: no ring goes out from it)
		b += blade_more[i].x * exp(-r * 0.7) * (0.5 + 0.5 * grain);
	}
	vec2 rim = min(vec2(p), vec2(size) - vec2(p)) / vec2(size);
	float in_ = smoothstep(0.0, 0.07, min(rim.x, rim.y));
	COLOR = vec4(clamp(h, -1.5, 1.5) * mix(0.90, 1.0, in_), mid.r * mix(0.90, 1.0, in_), clamp(b, 0.0, 0.86) * in_, 1.0);
}
