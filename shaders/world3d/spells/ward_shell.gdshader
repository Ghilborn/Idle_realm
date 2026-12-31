shader_type spatial;
// The bubble of Mage Armour: clear glass with a bright rim, six-sided cells that show where light runs over it, a front that closes it from below,
// waves where a blow lands. The caster stays plain to see inside.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform sampler2D rune : filter_linear_mipmap, repeat_disable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
uniform float stays = 60.0;
instance uniform float age = 0.0;
instance uniform float hit = 10.0;  // seconds since the last blow on it
instance uniform vec3 hit_at = vec3(0.0, 0.0, 1.0);
varying vec3 o;
varying vec3 face;

void vertex() {
	o = NORMAL;
	float d = acos(clamp(dot(normalize(o), hit_at), -1.0, 1.0));
	float wave = sin(d * 9.0 - hit * 22.0) * exp(-hit * 6.0) * exp(-d * 1.2);
	VERTEX *= 1.0 + 0.010 * sin(age * 2.6 + o.y * 4.0) + 0.035 * wave;
	face = normalize(mat3(MODEL_MATRIX) * (NORMAL / vec3(0.44, 1.14, 0.44)));
}

// Six-sided cells: x = how near their edge (0 on it), yz = which.
vec3 cell(vec2 p) {
	vec2 r = vec2(1.0, 1.7320508), h = r * 0.5;
	vec2 a = mod(p, r) - h, b = mod(p - h, r) - h;
	vec2 g = dot(a, a) < dot(b, b) ? a : b;
	vec2 q = abs(g);
	return vec3(0.5 - max(q.x, dot(q, normalize(r))), p - g);
}

void fragment() {
	vec3 n = normalize(o);
	vec3 e = normalize((INV_VIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz);
	float look = clamp(dot(normalize(face), e), 0.0, 1.0);
	vec2 uv = vec2(atan(n.z, n.x) / 6.2831853, n.y);
	float grain = w3_voxel > 0.0 ? 1.0 : 0.0;
	// cells on six sides of a cube, so that they stay even up to the crown
	vec3 m = vec3((n.x - n.z) * 0.70711, n.y, (n.x + n.z) * 0.70711);  // (one side faces the eye)
	vec3 q = abs(m);
	vec2 flat_ = q.y > max(q.x, q.z) ? m.xz / q.y : (q.x > q.z ? m.zy / q.x : m.xy / q.z);
	vec3 c = cell(flat_ * 3.6);
	float line = 1.0 - smoothstep(0.015, 0.060, c.x);
	float seed = fract(sin(dot(c.yz, vec2(12.99, 78.23)) + floor(q.y > max(q.x, q.z) ? 3.0 : q.x)) * 43758.5);
	float up = n.y * 0.5 + 0.5;
	float lick = texture(flow, vec2(uv.x * 4.0, uv.y * 0.35 - age * 0.9)).b - 0.5;
	float closes = smoothstep(0.0, 0.55, age) * 1.22 + lick * 0.20 * (1.0 - smoothstep(0.45, 0.6, age));  // it licks upwards like cold fire
	if (up > closes) {
		discard;
	}
	float soft = smoothstep(0.0, 0.14, closes - up + lick * 0.10);
	float front = (exp(-(closes - up) / 0.05) * 0.7 + exp(-(closes - up) / 0.16) * 0.3) * (1.0 - smoothstep(0.50, 0.75, age));
	float young = exp(-max(age - 0.35, 0.0) * 2.4);
	float cloud = texture(flow, vec2(uv.x * 2.0 + age * 0.03, uv.y * 0.35 - age * 0.05)).r;
	float veil = texture(flow, vec2(uv.x * 3.0 - age * 0.05 + cloud * 0.25, uv.y * 0.6 + age * 0.04)).g;
	float fres = pow(1.0 - look, 2.6);
	float rim = pow(1.0 - look, 6.5);
	float runs = exp(-pow((up - fract(age * 0.23) * 1.5 + 0.2 + (cloud - 0.5) * 0.3) / 0.10, 2.0));  // a band of light runs up it
	float wakes = smoothstep(0.80, 1.0, sin(age * 0.9 + seed * 40.0)) * 0.6;  // single cells wake
	float d = acos(clamp(dot(n, hit_at), -1.0, 1.0));
	float blow = exp(-hit * 4.0) * (exp(-pow((d - hit * 4.6) / 0.13, 2.0)) * 1.5 + 0.8 * exp(-pow((d - hit * 4.6 + 0.42) / 0.10, 2.0)) * step(0.09, hit)) * exp(-d * 0.7) + exp(-d * d * 7.0) * exp(-hit * 6.0) * 3.4;
	float cells = line * (0.06 * fres + 0.10 * runs + 0.30 * front + 0.16 * young + 0.8 * blow);  // (the cells show when it closes and when it is struck)
	float plates = (wakes * (0.06 + 0.35 * fres) + runs * 0.05 + front * 0.35 + blow * 0.38 + young * 0.07) * smoothstep(0.02, 0.16, c.x);
	// old signs run round it in a band, a second one higher up the other way
	float signs = 0.0;
	for (int i = 0; i < 2; i++) {
		float v = (n.y - (i == 0 ? -0.10 : 0.62)) / (i == 0 ? 0.135 : 0.10);
		if (abs(v) < 1.0) {
			float b = uv.x * 6.2831853 * 1.0 + age * (i == 0 ? 0.22 : -0.30);
			vec4 s = texture(rune, vec2(cos(b), sin(b)) * (0.845 + v * 0.125) * 0.5 + 0.5);
			signs += (s.g * 1.0 + s.r * 0.5 + s.b * 0.30) * (i == 0 ? 1.0 : 0.6);
		}
	}
	signs *= 0.05 + 0.10 * fres + 0.30 * runs + 0.80 * young + 0.35 * exp(-hit * 3.0);  // (seen when it closes and when it is struck, else only a breath)
	// light like smoke under the glass
	float swirl = texture(flow, vec2(uv.x * 2.0 + n.y * 0.55 - age * 0.06, uv.y * 0.42 + cloud * 0.30 - age * 0.07)).g;
	float ghost = swirl * swirl * (0.22 + 0.75 * fres + 0.35 * young);
	float glass = fres * (0.30 + 0.60 * veil) + rim * 0.62 * (0.55 + 0.75 * veil) + ghost;
	vec2 g2 = (VIEW_MATRIX * vec4(n, 0.0)).xy;
	float ga = atan(g2.y, -g2.x);  // a crescent of light on its shoulder
	float gleam = exp(-pow((length(g2) - 0.80) / 0.035, 2.0)) * smoothstep(0.35, 0.8, ga) * (1.0 - smoothstep(0.9, 1.45, ga)) * 0.40;
	float over = 1.0 - smoothstep(stays - 0.45, stays - 0.05, age);
	float gone = smoothstep(stays - 0.55, stays - 0.40, age) * over;
	if (over < 0.999 && over < seed) {
		discard;  // it goes cell by cell
	}
	vec3 col = mix(low, mid, clamp(glass * 1.3, 0.0, 1.0)) * glass * 1.15 + mix(mid, hot, 0.45) * (cells + signs) + mid * plates + hot * (rim * 0.24 * veil + exp(-d * d * 16.0) * exp(-hit * 7.0) * 1.6 + front * 1.1 + gleam * 0.6) + mix(mid, hot, 0.35) * gone * (line * 1.1 + 0.10);
	ALBEDO = col * soft;
	ALPHA = clamp(fres * 0.20 + plates * 0.35 + front * 0.3 + rim * 0.25, 0.0, 0.8);
	PREMUL_ALPHA_FACTOR = 1.0;
}
