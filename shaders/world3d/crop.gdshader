shader_type spatial;
// Corn that stands (Crops3D): stalks with their ears, everything about them made here from a few numbers, and below the ears the mass of
// the field, one bumpy sheet that keeps the ground from showing between them.
// A stalk: VERTEX.xz: its foot in the tuft, UV: across (-1 to 1) and along its part (0 to 1), UV2: its two dice, CUSTOM0.x: 0 stalk, 1 ear, 2 leaf, 3 beard.
// INSTANCE_CUSTOM: height, dice, how ripe, -. The mass has CUSTOM0.x = 9: VERTEX is its place, UV.y 0 at the foot of its side and 1 on top.
render_mode ambient_light_disabled, cull_disabled;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec4 w3_wind;
global uniform vec4 w3_hero;

const vec3 TO_EYE = vec3(0.6123724, 0.5, 0.6123724);
const vec3 NIGHT = vec3(0.92, 1.0, 1.16);
const float EAR = 0.25;  // units long
const float PRESSED = 0.42;  // how much of its height is left where somebody stands

uniform vec2 origin;
uniform vec3 deep = vec3(0.105, 0.043, 0.007);  // between the stalks
uniform vec3 straw = vec3(0.420, 0.235, 0.050);
uniform vec3 gold = vec3(0.400, 0.215, 0.045);
uniform vec3 pale = vec3(0.690, 0.425, 0.115);

varying vec3 at;
varying vec3 across;  // for an ear: the way its side points
varying vec3 axis;
varying float part;
varying float up;  // share of the whole height
varying float wave;
varying vec2 dice;
varying float dim;

float hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

float value(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float pushed(vec2 p) {
	return w3_hero.w > 0.0 ? smoothstep(0.70, 0.25, length(p - w3_hero.xz)) : 0.0;
}

float gust(vec2 c) {  // as the grass has it: gusts run over the field
	float w = TIME * 1.35 - dot(c, w3_wind.xy) * 0.55 + value(c * 0.35) * 3.0;
	return smoothstep(-0.4, 1.0, sin(w) + 0.5 * sin(w * 2.3));
}

void vertex() {
	part = CUSTOM0.x;
	dim = 1.0 - smoothstep(0.15, 0.7, dot(w3_sun, vec3(0.333)));
	vec3 p;
	if (part > 8.0) {
		p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		wave = gust(p.xz + origin);
		float push = pushed(p.xz);
		p.y -= (1.0 - PRESSED) * push * (p.y - MODEL_MATRIX[3].y) * UV.y;
		p.xz += w3_wind.xy * w3_wind.z * wave * 0.10 * UV.y;
		up = UV.y * 0.6;
		axis = vec3(0.0, 1.0, 0.0);
		across = NORMAL;
		dice = vec2(0.5);
	} else {
		vec3 foot = MODEL_MATRIX[3].xyz;
		float turn = INSTANCE_CUSTOM.y * TAU;
		foot.xz += mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * VERTEX.xz;
		vec2 c = foot.xz + origin;
		dice = fract(UV2 + INSTANCE_CUSTOM.y * vec2(7.13, 3.31));
		wave = gust(c);
		float high = INSTANCE_CUSTOM.x * (0.86 + 0.24 * dice.x);
		float push = pushed(foot.xz);
		float a = (dice.y + dice.x * 3.7) * TAU;
		vec2 lean = vec2(cos(a), sin(a)) * (0.07 + 0.12 * dice.x);
		lean += w3_wind.xy * (0.02 + w3_wind.z * (0.02 + 0.18 * wave));
		lean += vec2(sin(TIME * 2.9 + dice.x * TAU), cos(TIME * 2.4 + dice.y * TAU)) * w3_wind.z * 0.025;
		vec2 away = foot.xz - w3_hero.xz;
		lean += away / max(length(away), 0.05) * push * 0.5;
		high *= 1.0 - (1.0 - PRESSED) * push;
		vec3 neck = foot + vec3(lean.x, high - EAR * 0.6, lean.y);
		float nod = 0.25 + 0.95 * dice.y;  // ripe ears hang over
		vec2 way = normalize(lean + w3_wind.xy * 0.03 + vec2(0.001));
		vec3 d = vec3(way.x * sin(nod), cos(nod), way.y * sin(nod));
		vec3 side = normalize(cross(TO_EYE, d));
		float t = UV.y;
		if (part < 0.5) {  // the stalk
			float s = mix(CUSTOM0.y, 1.0, t);
			p = foot + vec3(lean.x * s * s, (high - EAR * 0.6) * s, lean.y * s * s) + vec3(0.7071, 0.0, -0.7071) * UV.x * 0.010;
			d = vec3(0.0, 1.0, 0.0);
			up = s;
		} else if (part < 1.5) {
			float bow = t * t * 0.05;
			p = neck + d * t * EAR * (0.85 + 0.3 * dice.x) + side * UV.x * 0.040 * (0.85 + 0.35 * dice.y) + vec3(way.x, -1.0, way.y) * bow;
			up = 1.0;
		} else if (part < 2.5) {  // a dry leaf
			float s = 0.30 + 0.35 * dice.x;
			vec3 from = foot + vec3(lean.x * s * s, high * s, lean.y * s * s);
			vec2 l = vec2(cos(a * 2.0), sin(a * 2.0));
			p = from + vec3(l.x, 0.75 - t * 0.9, l.y) * t * 0.26 + vec3(0.7071, 0.0, -0.7071) * UV.x * 0.016;
			up = s + 0.1 * t;
		} else {  // its beard
			p = neck + d * EAR * (0.45 + 0.95 * t) + side * (UV.x * 0.007 + CUSTOM0.y * t * 0.075) + vec3(way.x, -1.0, way.y) * t * t * 0.05;
			up = 1.0;
		}
		axis = d;
		across = side;
	}
	at = p;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	vec2 c = at.xz + origin;
	float drift = value(c * 0.45) * 0.6 + value(c * 1.7) * 0.4;  // no field ripens all at once
	vec3 alb;
	vec3 n = vec3(0.0, 1.0, 0.0);
	float shade = 1.0;
	if (part > 8.0) {  // stalks and ears further down, seen between the first ones
		float along = dot(at.xz, vec2(0.7071, -0.7071));
		if (UV.y > 0.93) {
			vec2 q = vec2(along, dot(at.xz, vec2(0.7071)) * 0.55);
			float ears = value(q * vec2(34.0, 13.0) + value(q * 5.0) * 2.0);
			alb = mix(deep, straw * 0.75, smoothstep(0.42, 0.85, ears));
		} else {
			float s = value(vec2(along * 46.0 + value(vec2(along * 8.0, at.y * 5.0)) * 1.6, at.y * 2.2));
			alb = mix(deep * 0.8, straw, smoothstep(0.35, 0.80, s) * smoothstep(-0.1, 1.0, UV.y));
			n = normalize(across);
		}
		shade = mix(0.40, 0.9, UV.y);
	} else {
		float round_ = clamp(UV.x, -1.0, 1.0);
		if (part > 0.5 && part < 1.5) {
			float grain = abs(fract(UV.y * 5.0 + abs(round_) * 0.55) - 0.5) * 2.0;
			alb = mix(gold, pale, clamp(UV.y * 0.55 + dice.x * 0.45, 0.0, 1.0)) * mix(0.62, 1.10, smoothstep(0.0, 0.55, grain)) * mix(1.0, 0.80, step(abs(round_), 0.13));
			n = normalize(TO_EYE * sqrt(1.0 - 0.85 * round_ * round_) + across * round_ + vec3(0.0, 0.55, 0.0));
		} else if (part > 2.5) {
			alb = mix(gold, pale, 0.65);
			n = normalize(TO_EYE + vec3(0.0, 0.8, 0.0));
		} else {
			alb = mix(straw, gold, dice.x * 0.5);
			n = normalize(TO_EYE + across * round_ * 0.6);
			shade = mix(0.35, 0.95, smoothstep(0.1, 0.9, up));
		}
	}
	alb *= mix(vec3(0.84, 0.80, 0.72), vec3(1.10, 1.08, 1.02), drift) * (0.94 + 0.16 * wave * step(0.7, up));
	vec3 sky = mix(w3_sky, NIGHT * dot(w3_sky, vec3(0.30, 0.45, 0.25)), 0.85 * dim) * (1.0 + 0.6 * dim);
	vec3 lit = sky * (0.72 + 0.28 * n.y);
	lit += w3_sun * (0.12 + (1.0 - w3_live_sun) * max(dot(n, -w3_sun_dir), 0.0));
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	const vec3 GREY = vec3(0.30, 0.55, 0.15);
	float grey = 0.55 * dim * dot(lit, GREY) / (dot(lit, GREY) + 2.0 * dot(lamp, GREY) + 0.02);
	alb = mix(alb, dot(alb, GREY) * vec3(0.86, 1.06, 1.0), grey);
	ALBEDO = alb * shade;
	ROUGHNESS = 0.75;
	SPECULAR = 0.2;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	EMISSION = alb * (lit + lamp * 0.8) * shade;
}

void light() {
	float through = 0.25 * max(dot(-VIEW, LIGHT) * 0.5 + 0.5, 0.0);  // the sun shines through ripe ears
	vec3 sun = mix(LIGHT_COLOR, NIGHT * dot(LIGHT_COLOR, vec3(0.30, 0.45, 0.25)), 0.85 * dim);
	DIFFUSE_LIGHT += (max(dot(NORMAL, LIGHT), 0.0) + through) * ATTENUATION * sun / PI;
}
