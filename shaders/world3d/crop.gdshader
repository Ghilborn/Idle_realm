shader_type spatial;
// Corn that stands (Crops3D). Tufts of it are pictures that face the camera, which never turns (tools/world3d/fine/wheat.py: 0.70 x 1.40 units of the
// picture's plane, the foot 0.12 over its lower edge); below their ears lies the mass of the field, one bumpy sheet that keeps the ground from showing.
// A tuft: UV: its place in the picture, v from below. INSTANCE_CUSTOM: size, dice, which picture (0 to 7 wheat, 8 to 11 maize, 12 to 15 cabbages), 1 = it stands at the rim and is seen down to its foot.
// The mass has CUSTOM0.x = 9: VERTEX is its place, UV.y 0 at the foot of its side and 1 on top.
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
const vec3 RIGHT = vec3(0.7071068, 0.0, -0.7071068);
const vec3 UP = vec3(-0.3535534, 0.8660254, -0.3535534);
const vec2 PICTURE = vec2(0.70, 1.40);
const float FOOT = 0.12;
const float PRESSED = 0.42;  // how much of its height is left where somebody stands

uniform sampler2D tufts : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D tufts_nrm : repeat_disable, filter_linear_mipmap;
uniform vec2 origin;
uniform vec3 deep = vec3(0.060, 0.034, 0.010);  // between the stalks
uniform vec3 straw = vec3(0.270, 0.150, 0.036);

varying vec3 at;
varying vec3 facing;
varying float up;  // units over the ground
varying float wave;
varying flat vec4 own;  // is it the mass, dice, which picture, at the rim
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
	dim = 1.0 - smoothstep(0.15, 0.7, dot(w3_sun, vec3(0.333)));
	vec3 p;
	if (CUSTOM0.x > 8.0) {
		p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		wave = gust(p.xz + origin);
		p.y -= (1.0 - PRESSED) * pushed(p.xz) * (p.y - MODEL_MATRIX[3].y) * UV.y;
		p.xz += w3_wind.xy * w3_wind.z * wave * 0.08 * UV.y;
		up = UV.y;
		facing = NORMAL;
		own = vec4(1.0, 0.5, 0.0, 0.0);
	} else {
		vec3 foot = MODEL_MATRIX[3].xyz;
		vec2 c = foot.xz + origin;
		own = vec4(0.0, INSTANCE_CUSTOM.yzw);
		wave = gust(c);
		float push = pushed(foot.xz);
		float y = (UV.y * PICTURE.y - FOOT) * INSTANCE_CUSTOM.x;
		up = y / 0.866;
		float bend = clamp(up, 0.0, 1.2);
		bend *= bend;
		vec2 lean = w3_wind.xy * (w3_wind.z * (0.02 + 0.20 * wave));
		lean += vec2(sin(TIME * 2.9 + own.y * TAU), cos(TIME * 2.4 + own.y * 17.0)) * w3_wind.z * 0.022;
		vec2 away = foot.xz - w3_hero.xz;
		lean += away / max(length(away), 0.05) * push * 0.45;
		lean *= own.z < 7.5 ? 1.0 : (own.z < 11.5 ? 0.45 : 0.0);
		p = foot + RIGHT * (UV.x - 0.5) * PICTURE.x * INSTANCE_CUSTOM.x + UP * y * (1.0 - (1.0 - PRESSED) * push) + TO_EYE * (own.z < 11.5 ? 0.10 : 0.26);  // (nearer to the eye: the same place in the picture, clear of the soil)
		p.xz += lean * bend;
		facing = vec3(0.0, 1.0, 0.0);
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
	if (own.x > 0.5) {  // stalks further down, seen between the first ones
		float along = dot(at.xz, RIGHT.xz);
		float s = value(vec2(along * 52.0 + value(vec2(along * 9.0, at.y * 6.0)) * 1.8, dot(at.xz, vec2(0.7071)) * 3.0 + at.y * 2.5));
		alb = mix(deep, straw, smoothstep(0.40, 0.95, s) * 0.8);
		shade = mix(0.30, 0.85, UV.y);
	} else {
		vec2 uv = vec2((mod(own.z, 4.0) + clamp(UV.x, 0.006, 0.994)) * 0.25, (floor(own.z / 4.0) + 1.0 - clamp(UV.y, 0.003, 0.997)) * 0.25);
		vec4 px = texture(tufts, uv, -0.6);
		if (px.a < 0.38) {
			discard;
		}
		n = normalize(texture(tufts_nrm, uv).xyz * 2.0 - 1.0);
		n = normalize(n + vec3(0.0, 0.30, 0.0));
		alb = px.rgb;
		if (own.z > 7.5) {  // green ones
			alb *= mix(0.74, 1.12, clamp(drift * 0.7 + own.y * 0.4, 0.0, 1.0)) * (own.z < 11.5 ? vec3(0.62, 0.76, 0.56) : vec3(0.66, 0.80, 0.60));
			shade = own.z < 11.5 ? mix(0.22, 1.12, smoothstep(0.10, 1.12, up)) * (1.0 + 0.10 * wave) : mix(0.70, 1.05, smoothstep(-0.05, 0.12, up));
		} else {
		alb *= mix(vec3(0.80, 0.66, 0.46), vec3(1.06, 0.95, 0.76), clamp(drift * 0.75 + own.y * 0.35, 0.0, 1.0)) * (0.94 + 0.16 * wave);
		shade = mix(own.w > 0.5 ? 0.46 : 0.18, 1.06, smoothstep(own.w > 0.5 ? 0.05 : 0.45, 0.98, up));  // the deeper, the less sky
		}
	}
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
	EMISSION = alb * (lit + lamp * 0.55) * shade;
}

void light() {
	float through = 0.25 * max(dot(-VIEW, LIGHT) * 0.5 + 0.5, 0.0);  // the sun shines through ripe ears
	vec3 sun = mix(LIGHT_COLOR, NIGHT * dot(LIGHT_COLOR, vec3(0.30, 0.45, 0.25)), 0.85 * dim);
	DIFFUSE_LIGHT += (max(dot(NORMAL, LIGHT), 0.0) + through) * ATTENUATION * sun / PI;
}
