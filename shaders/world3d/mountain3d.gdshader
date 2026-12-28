shader_type spatial;
// The rock of the mountains (Mountains3D, S5-07): crags, spurs, outcrops and boulders. Their form comes from the pieces' own atlas; the upright
// grain of the stone (mo_grain.png), its drifts of colour and the moss in its hollows are laid over all of them by their place in the world,
// so that pieces that stand in each other read as one mountain (both pictures: tools/world3d/pieces/mountain.py). Light, night and blocks as
// in set_lit.
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

#include "res://shaders/world3d/ground_lies.gdshaderinc"

uniform sampler2D rock_a : repeat_disable, filter_linear_mipmap_anisotropic;  // which way the surface faces in the piece's own space, openness
uniform sampler2D rock_b : repeat_disable, filter_linear_mipmap_anisotropic;  // worn edges, tone of the rib, how deep in a crack
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;  // which way the fine grain leans (across, up), how deep it lies, tone of the broken face
uniform sampler2DArray tiles_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;  // the ground's: its lawn colours the moss
uniform vec3 pale : source_color = vec3(0.55, 0.545, 0.535);
uniform vec3 cold : source_color = vec3(0.35, 0.37, 0.39);
uniform vec3 warm : source_color = vec3(0.43, 0.405, 0.37);
uniform vec3 green : source_color = vec3(0.27, 0.32, 0.12);
uniform float moss = 1.0;
uniform bool plain = false;  // the rock behind the pieces: no atlas

varying vec3 at_;
varying flat vec3 ax;
varying flat vec3 ay;
varying flat vec3 az;
varying flat float foot;
varying flat float dice;
varying flat float lowest;  // 1 = it stands on the plain, in its soil
varying flat float mirrored;
varying float night;
varying float open_;
varying float sandy;

uniform vec4 stone_hue = vec4(0.0);  // the hue the desert cities give to grey stone, and how much of its own goes (DesertCity)
vec3 sandstone(vec3 c, float much, float up, float own) {  // the same stone in the hue of the desert's (DesertCity): banded a little, as sand was laid down
	float l = dot(c, vec3(0.30, 0.55, 0.15));
	float band = 0.5 + 0.5 * sin(up * 2.6 + own * 3.0 + sin(up * 0.9) * 1.6);
	return mix(c, mix(c, l * stone_hue.rgb * mix(vec3(1.0, 0.90, 0.80), vec3(1.04, 1.06, 1.10), band), stone_hue.a), much);
}

void vertex() {
	at_ = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ax = normalize(MODEL_MATRIX[0].xyz);
	ay = normalize(MODEL_MATRIX[1].xyz);
	az = normalize(MODEL_MATRIX[2].xyz);
	foot = INSTANCE_CUSTOM.x;
	dice = INSTANCE_CUSTOM.y;
	lowest = INSTANCE_CUSTOM.z;
	mirrored = INSTANCE_CUSTOM.w;
	sandy = UV.x;  // (of what is `plain`)
}

// The grain on a face that looks along `n`: x, y, z: how much it leans in the world, w: how deep it lies; `face`: tone.
vec4 grained(vec3 p, vec3 w, float size, out float face) {
	vec4 a = texture(grain, vec2(p.z, -p.y) / size);
	vec4 b = texture(grain, vec2(p.x, -p.y) / size + 0.37);
	vec4 c = texture(grain, vec2((p.x - p.z) * 0.707, (p.x + p.z) * 0.354 - p.y * 0.866) / size + 0.71);  // (what lies level: as the camera sees it)
	vec2 la = a.xy * 2.0 - 1.0;
	vec2 lb = b.xy * 2.0 - 1.0;
	vec2 lc = c.xy * 2.0 - 1.0;
	face = a.a * w.x + b.a * w.z + c.a * w.y;
	return vec4(vec3(0.0, la.y, la.x) * w.x + vec3(lb.x, lb.y, 0.0) * w.z + (vec3(0.707, 0.0, -0.707) * lc.x + vec3(-0.35, 0.87, -0.35) * lc.y) * w.y, a.b * w.x + b.b * w.z + c.b * w.y);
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
	vec4 a = texture(rock_a, uv);
	vec3 b = texture(rock_b, uv).rgb;
	vec3 o = a.xyz * 2.0 - 1.0;
	o.x *= 1.0 - 2.0 * mirrored;
	float high = at.y - foot;
	if (plain) {
		o = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
		a.w = 0.50;
		b = vec3(0.40, 0.30, 0.5);
	}
	vec3 wn = normalize(ax * o.x + ay * o.y + az * o.z);
	vec3 p = at + vec3(origin.x, 0.0, origin.y);
	vec3 w = pow(abs(wn), vec3(3.0));
	w /= w.x + w.y + w.z;
	float t1;
	float t2;
	vec4 g1 = grained(p, w, 6.0, t1);
	vec4 g2 = grained(p.zyx * vec3(1.0, 1.0, 1.0) + 1.7, w.zyx, 2.4, t2);
	vec3 bn = normalize(wn + g1.xyz * 1.7 + g2.zyx * 0.9);
	float pit = g1.w * 0.6 + g2.w * 0.4;  // 0.66 = level
	// slow drifts of the whole mountain
	vec2 slow = texture(noise, p.xz / 24.0 + p.y * 0.011).rg - 0.5;
	float mid = texture(noise, p.xz / 7.0 + p.y * 0.031).r - 0.5;
	float tone_ = 0.55 * (b.g - 0.5) + 0.55 * (t1 - 0.5) + 0.25 * (t2 - 0.5) + (dice - 0.5) * 0.35;
	vec3 alb = mix(cold, pale, clamp(0.45 + tone_ + slow.y * 0.9 + mid * 0.5, 0.0, 1.0));
	alb = mix(alb, warm, clamp(0.12 + slow.x * 1.3 + mid * 0.9 + (t1 - 0.5) * 0.3, 0.0, 0.55));
	alb *= 0.86 + 0.28 * t1;
	float crack = smoothstep(0.28, 0.66, pit);
	alb *= mix(0.13, 1.0, crack) * mix(0.42, 1.0, smoothstep(0.10, 0.46, b.r)) * (1.0 + 0.30 * smoothstep(0.55, 0.90, b.r));  // dirt in the cracks, worn edges
	float ao = max(a.w, 0.20) * mix(0.60, 1.0, crack);
	float steep = 1.0 - smoothstep(0.15, 0.60, wn.y);
	// water has run down the steep faces
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), wn) + vec3(1e-4, 0.0, 0.0));
	float along = dot(p, side) * 0.21;
	float run = texture(noise, vec2(along, p.y * 0.010 + 0.31)).r * 0.72 + texture(noise, vec2(along * 3.7, p.y * 0.025)).g * 0.28;
	float wet = steep * smoothstep(0.55, 0.67, run);
	alb *= mix(1.0, 0.62, wet);
	// moss: in the hollows and on what lies level, in clumps; the worn edges stay bare
	vec2 seen = vec2(p.x - p.z, (p.x + p.z) * 0.5 - p.y * 1.22);  // (as the camera sees it: nothing is drawn out on a steep face)
	float clump = texture(noise, seen * 0.15).r;
	float tuft = texture(noise, seen * 0.44 + 0.3).g;
	float lie = smoothstep(0.42, 0.82, wn.y + (tuft - 0.5) * 0.5);
	float hollow = smoothstep(0.55, 0.15, b.r) * smoothstep(0.0, 0.45, wn.y);
	float grown_ = smoothstep(0.50, 0.72, max(lie * 0.72, hollow * 0.60) + (clump - 0.5) * 1.5 + (tuft - 0.5) * 0.7 + 0.10 * (0.66 - pit) - 0.30 * smoothstep(0.55, 0.85, b.r)) * moss * (plain ? 0.5 * (1.0 - sandy) : 1.0);
	grown_ *= smoothstep(0.10, 0.40, wn.y + (tuft - 0.5) * 0.4);
	vec3 turf = texture(tiles_albedo, vec3(seen / 6.8, 1.0)).rgb * tone[7].rgb;
	float blade = dot(turf, vec3(0.30, 0.55, 0.15)) / max(dot(textureLod(tiles_albedo, vec3(0.5, 0.5, 1.0), 9.0).rgb * tone[7].rgb, vec3(0.30, 0.55, 0.15)), 1e-3);
	alb *= 1.0 - 0.38 * smoothstep(0.02, 0.25, grown_) * (1.0 - smoothstep(0.25, 0.75, grown_));  // it lies on the stone: a dark rim
	alb = mix(alb, mix(green * 0.75, turf, 0.28) * (0.45 + 0.55 * clamp(blade, 0.2, 1.9)) * (0.65 + 0.7 * tuft), grown_ * 0.92);
	bn = normalize(mix(bn, normalize(wn + vec3(tuft - 0.5, 0.0, clump - 0.5)), grown_ * 0.7));
	alb = sandstone(alb, plain ? sandy : 0.0, at.y, t1) * (plain ? 0.38 : 1.0);  // (it lies in the gaps between the rocks)
	// where it goes into the rock before it, or into the grass
	ao *= mix(mix(0.42, 1.0, smoothstep(-0.2, 3.2, high)), mix(0.70, 1.0, smoothstep(-0.05, 0.4, high)), max(lowest, float(plain)));
	alb = mix(alb, green * 0.42, 0.55 * lowest * smoothstep(0.20, 0.0, high + (tuft - 0.5) * 0.25));
	const float inside = 0.0;
	float gets = (1.0 - inside) * (1.0 - inside);
	alb *= block;
	if (blocky) {
		bn = normalize(wn + tilt);
	}
	float dim = night_of(w3_sun);
	vec3 sky = night_grey(w3_sky, dim) * (1.0 + 0.6 * dim);
	vec3 lit = sky * (0.60 + 0.40 * bn.y);
	lit += w3_sun * (0.17 * (1.0 - 0.5 * max(wn.y, 0.0)) + (1.0 - w3_live_sun) * max(dot(bn, -w3_sun_dir), 0.0));
	lit *= ao * gets * gets;
	vec2 g = (at.xz + wn.xz * 0.4 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec3 lamp = texture(w3_grid, g).rgb * w3_grid_rect.w * exp(-max(high - 1.4, 0.0) * 0.8) * mix(1.0, ao, 0.7) * (1.0 - 0.75 * smoothstep(0.38, 0.52, w3_sky.g) * (1.0 - inside));
	alb = moon_grey(alb, lit, lamp, dim);
	lit += lamp;
	night = dim;
	open_ = gets * smoothstep(0.05, 0.55, ao);
	ALBEDO = alb;
	ROUGHNESS = clamp(mix(0.88, 0.42, wet * (1.0 - grown_)), 0.1, 1.0);
	SPECULAR = 0.30;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = alb * lit;
}

void light() {
	vec3 c = night_grey(LIGHT_COLOR, night) * ATTENUATION * open_ / PI;
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * c;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0), mix(120.0, 4.0, ROUGHNESS));
	SPECULAR_LIGHT += s * (1.0 - ROUGHNESS) * SPECULAR_AMOUNT * c;
}
