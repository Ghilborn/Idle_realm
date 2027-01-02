shader_type spatial;
// The rocks of the mountains, version 6 (RockSection, S5-07): one material for boulders, outcrops, buttresses and peaks. Their skin comes from the
// sheet they share (tools/world3d/pieces/rock_kit.py); the finest grain is laid over it as the camera sees it (the camera never turns), so it is
// drawn out nowhere. Light, night and blocks as in mountain3d.
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

#include "res://shaders/world3d/ground_lies.gdshaderinc"

uniform sampler2D rock_n : repeat_disable, filter_linear_mipmap_anisotropic;  // which way the skin looks in the piece's own space, how open it lies
uniform sampler2D rock_c : source_color, repeat_disable, filter_linear_mipmap_anisotropic;  // its colour, how mossy it is
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;  // how the finest grain leans (across, up), its tone
uniform float grey = 0.0;  // 1 = plain grey stone, to judge the shapes
uniform float wet_sheet = 0.0;  // 1 = the sheet's alpha says how wet the rock is, not how mossy (the cliffs of waterfalls)
uniform float own_foot = 0.0;  // 1 = many stones in one mesh: COLOR.r says how high each point lies over the ground (0 to 4 units)
uniform float inward = 0.0;  // units: the mesh that throws the shadow lies so far inside the one that is seen

const vec3 RIGHT_ = vec3(0.70710678, 0.0, -0.70710678);
const vec3 UP_ = vec3(-0.35355339, 0.8660254, -0.35355339);

varying vec3 at_;
varying flat vec3 ax;
varying flat vec3 ay;
varying flat vec3 az;
varying flat float foot;
varying flat float dice;
varying flat float mirrored;
varying flat float tall;
varying float night;
varying float open_;
varying float over;
varying vec2 own_look;  // of many stones in one mesh: how much darker one is, how mossy its top
varying flat float sandy;  // 1 = in the desert

uniform vec4 stone_hue = vec4(0.0);  // the hue the desert cities give to grey stone, and how much of its own goes (DesertCity)
vec3 sandstone(vec3 c, float much, float up, float own) {  // the same stone in the hue of the desert's (DesertCity): banded a little, as sand was laid down
	float l = dot(c, vec3(0.30, 0.55, 0.15));
	float band = 0.5 + 0.5 * sin(up * 2.6 + own * 3.0 + sin(up * 0.9) * 1.6);
	return mix(c, mix(c, l * stone_hue.rgb * mix(vec3(1.0, 0.90, 0.80), vec3(1.04, 1.06, 1.10), band), stone_hue.a), much);
}

void vertex() {
	VERTEX -= NORMAL * inward;
	at_ = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ax = normalize(MODEL_MATRIX[0].xyz);
	ay = normalize(MODEL_MATRIX[1].xyz);
	az = normalize(MODEL_MATRIX[2].xyz);
	over = COLOR.r * 4.0;
	own_look = COLOR.gb * own_foot;
	foot = INSTANCE_CUSTOM.x;
	dice = INSTANCE_CUSTOM.y;
	tall = INSTANCE_CUSTOM.z;
	mirrored = mod(INSTANCE_CUSTOM.w, 2.0);
	sandy = floor(INSTANCE_CUSTOM.w * 0.5) / 8.0;
}

void fragment() {
	vec2 uv = UV;
	vec3 at = at_;
	float block = 1.0;
	vec3 tilt = vec3(0.0);
	bool blocky = w3_voxel > 0.0;
	if (blocky) {  // as set_lit does it
		vec3 fn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
		vec3 cell = floor((at - fn * w3_voxel * 0.5) / w3_voxel);
		vec3 d = (cell + 0.5) * w3_voxel - at;
		d -= fn * dot(d, fn);
		vec3 px = dFdx(at_);
		vec3 py = dFdy(at_);
		float xx = dot(px, px);
		float xy = dot(px, py);
		float yy = dot(py, py);
		float det = max(xx * yy - xy * xy, 1e-12);
		vec2 k = vec2(yy * dot(d, px) - xy * dot(d, py), xx * dot(d, py) - xy * dot(d, px)) / det;
		uv += dFdx(UV) * k.x + dFdy(UV) * k.y;
		at += d;
		float rnd = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
		vec3 q = -d / (w3_voxel * 0.5);
		float rim = max(abs(q.x), max(abs(q.y), abs(q.z)));
		block = (0.90 + 0.20 * rnd) * mix(1.0, 0.75, smoothstep(0.70, 0.98, rim));
		tilt = q * smoothstep(0.55, 1.0, rim) * 0.5;
	}
	vec4 a = texture(rock_n, uv);
	vec4 c = texture(rock_c, uv);
	float wet = c.a * wet_sheet;
	c.a *= 1.0 - wet_sheet;
	vec3 o = a.xyz * 2.0 - 1.0;
	o.x *= 1.0 - 2.0 * mirrored;
	vec3 wn = normalize(ax * o.x + ay * o.y + az * o.z);
	vec2 seen = vec2(dot(at, RIGHT_), dot(at, UP_));
	vec3 g = texture(grain, vec2(seen.x, -seen.y) * 0.2 + dice).xyz;
	vec3 bn = normalize(wn + (RIGHT_ * (g.x * 2.0 - 1.0) + UP_ * (g.y * 2.0 - 1.0)) * 1.2 * (1.0 - 0.5 * c.a));
	float high = mix(at.y - foot, over, own_foot);
	vec3 alb = c.rgb * mix(0.25 + 1.5 * g.z, 1.0, 0.6 * c.a);
	alb *= 0.90 + 0.20 * fract(dice * 7.3);  // (each piece its own tone, a little)
	alb *= mix(vec3(1.03, 1.0, 0.96), vec3(0.98, 1.0, 1.02), fract(dice * 3.7));
	alb *= mix(0.70, 1.0, smoothstep(-0.05, 0.36, high / tall));  // darker towards the foot
	float turf = own_look.y * smoothstep(0.45, 0.85, bn.y + (g.z - 0.5) * 0.9 + (c.a - 0.3) * 0.5);
	alb = mix(alb * (1.0 - own_look.x), vec3(0.050, 0.085, 0.018) * (0.45 + 1.3 * g.z), 0.75 * turf);
	alb = sandstone(alb, sandy, at.y, dice);
	float damp = (1.0 - sandy) * smoothstep(0.24, 0.0, high + (g.z - 0.5) * 0.4);
	alb = mix(alb, vec3(0.045, 0.055, 0.020), 0.6 * damp);
	float ao = a.w * mix(0.62, 1.0, smoothstep(-0.05, 0.16, high / tall));
	alb = mix(alb, vec3(0.26), grey);
	alb *= block;
	if (blocky) {
		bn = normalize(wn + tilt);
	}
	float dim = night_of(w3_sun);
	vec3 sky = night_grey(w3_sky, dim) * (1.0 + 0.6 * dim);
	vec3 lit = sky * (1.08 + 0.55 * bn.y) * vec3(1.0, 1.0, 0.98);  // (pale stone all round throws light back into the shade)
	lit += w3_sun * (0.10 * (1.0 - 0.5 * max(wn.y, 0.0)) + (1.0 - w3_live_sun) * max(dot(bn, -w3_sun_dir), 0.0));
	lit *= ao;
	vec2 lg = (at.xz + wn.xz * 0.4 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec3 lamp = texture(w3_grid, lg).rgb * w3_grid_rect.w * exp(-max(high - 1.4, 0.0) * 0.8) * mix(1.0, ao, 0.7) * (1.0 - 0.75 * smoothstep(0.38, 0.52, w3_sky.g));
	alb = moon_grey(alb, lit, lamp, dim);
	lit += lamp;
	night = dim;
	open_ = smoothstep(0.02, 0.32, ao);
	ALBEDO = alb;
	ROUGHNESS = 0.86;
	SPECULAR = 0.25;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = alb * lit;
	if (wet > 0.01) {  // water stands on it: the sky shines in every face that leans back
		const vec3 EYE = vec3(0.6123724, 0.5, 0.6123724);
		vec3 film = normalize(mix(wn, bn, 0.35));
		vec3 off = reflect(-EYE, film);
		float shine = 0.04 + 0.60 * pow(1.0 - clamp(dot(film, EYE), 0.0, 1.0), 3.0);
		EMISSION += wet * ao * (sky * shine * (0.25 + 1.1 * smoothstep(0.2, 0.95, off.y)) + w3_sun * 0.22 * pow(max(dot(off, -w3_sun_dir), 0.0), 14.0) + lamp * 0.35 * pow(max(off.y * 0.4 + dot(bn, EYE) * 0.7, 0.0), 6.0));
	}
}

void light() {
	vec3 c = night_grey(LIGHT_COLOR, night) * ATTENUATION * open_ / PI;
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * c;
}
