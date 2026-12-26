shader_type spatial;
// The rock of the mountains (Mountains3D, S5-07): sculpted pieces of cliff, boulders and the mouths of caves and mines. Their form comes from
// the pieces' own atlas (tools/world3d/pieces/mountain.py); beds, moss, wet streaks and the soil at the foot are laid over all of them by
// their place in the world, so that pieces that stand in each other read as one mountain. Light, night and blocks as in set_lit.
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
uniform sampler2D rock_b : repeat_disable, filter_linear_mipmap_anisotropic;  // worn edges, tone of the block, how far in the dark
uniform sampler2DArray lib_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray lib_nrm : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray tiles_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;  // the ground's: its lawn lies on the ledges
uniform float grain = 76.0;  // the layer of rough stone
uniform vec3 pale : source_color = vec3(0.565, 0.55, 0.52);
uniform vec3 cold : source_color = vec3(0.44, 0.455, 0.45);
uniform vec3 warm : source_color = vec3(0.545, 0.475, 0.385);
uniform vec3 green : source_color = vec3(0.30, 0.37, 0.13);
uniform float moss = 1.0;
uniform bool plain = false;  // the rock behind the pieces: no atlas

varying vec3 at_;
varying flat vec3 ax;
varying flat vec3 ay;
varying flat vec3 az;
varying flat float foot;
varying flat float dice;
varying flat float lowest;  // 1 = it stands on the plain, in its soil
varying float night;
varying float open_;

void vertex() {
	at_ = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ax = normalize(MODEL_MATRIX[0].xyz);
	ay = normalize(MODEL_MATRIX[1].xyz);
	az = normalize(MODEL_MATRIX[2].xyz);
	foot = INSTANCE_CUSTOM.x;
	dice = INSTANCE_CUSTOM.y;
	lowest = INSTANCE_CUSTOM.z;
}

vec4 three(sampler2DArray s, vec3 p, vec3 w, float layer) {
	return texture(s, vec3(p.zy, layer)) * w.x + texture(s, vec3(p.xz, layer)) * w.y + texture(s, vec3(p.xy, layer)) * w.z;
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
	float up_there = (1.0 - lowest) * smoothstep(2.4, 0.8, at.y - foot);  // the foot was dark in its picture; on a ledge the sky reaches it
	a.w = mix(a.w, max(a.w, 0.62), up_there);
	b.r = mix(b.r, max(b.r, 0.42), up_there);
	if (plain) {
		vec3 fn = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
		o = fn;
		a.w = 0.62;
		b = vec3(0.5, 0.42, 0.0);
		// its beds and joints are only shaded: a wall seen between the pieces must not look sawn
		vec3 q = at + vec3(origin.x, 0.0, origin.y);
		float run_ = dot(q.xz, vec2(0.7071, -0.7071));
		float y = q.y * 0.085 + (texture(noise, q.xz / 24.0).r - 0.5) * 0.05;
		float bed0 = texture(noise, vec2(0.13, y)).r;
		float step_ = floor(bed0 * 9.0);
		vec2 j = vec2(run_ * 0.115 + step_ * 0.37, 0.61 + step_ * 0.07);
		float lean = texture(noise, vec2(0.13, y + 0.006)).r - texture(noise, vec2(0.13, y - 0.006)).r;
		float turn_ = texture(noise, j + vec2(0.010, 0.0)).g - texture(noise, j - vec2(0.010, 0.0)).g;
		float crack = 1.0 - smoothstep(0.0, 0.09, min(fract(bed0 * 9.0), 1.0 - fract(bed0 * 9.0)));
		float joint = 1.0 - smoothstep(0.0, 0.05, abs(texture(noise, j).g - 0.5));
		o = normalize(fn + vec3(0.0, lean * 3.0, 0.0) + vec3(0.7071, 0.0, -0.7071) * turn_ * 1.5);
		a.w = 0.66 * (1.0 - 0.40 * crack);
		b = vec3(0.5 - 0.12 * max(crack, joint * 0.7) + 0.12 * lean * 5.0, 0.30 + 0.45 * fract(step_ * 0.618 + floor(texture(noise, j).g * 6.0) * 0.37), 0.0);
	}
	vec3 wn = normalize(ax * o.x + ay * o.y + az * o.z);
	vec3 p = at + vec3(origin.x, 0.0, origin.y);
	vec3 w = pow(abs(wn), vec3(4.0));
	w /= w.x + w.y + w.z;
	vec4 g1 = three(lib_nrm, p * 0.55, w, grain);
	vec4 g2 = three(lib_nrm, p.yzx * 1.35 + 0.3, w.yzx, grain);
	vec2 rough = (g1.xy + g2.xy) - 1.0;
	float speck = dot(three(lib_albedo, p * 0.55, w, grain).rgb, vec3(0.33));
	speck /= max(dot(textureLod(lib_albedo, vec3(0.5, 0.5, grain), 9.0).rgb, vec3(0.33)), 0.01);
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), wn) + vec3(1e-4, 0.0, 0.0));
	vec3 bn = normalize(wn + side * rough.x * 0.85 + cross(wn, side) * rough.y * 0.85);
	// slow drifts of the whole mountain, and the beds it was laid down in
	vec2 slow = texture(noise, p.xz / 24.0 + p.y * 0.011).rg - 0.5;
	vec2 fine = texture(noise, vec2(dot(p, vec3(0.31, 0.12, 0.27)), p.y * 0.42 + dot(p, vec3(0.05, 0.0, -0.07)))).rg - 0.5;
	float bed = p.y * 0.62 + slow.x * 1.6 + dot(p.xz, vec2(0.035, -0.022));
	float band = texture(noise, vec2(0.37, bed * 0.115)).r - 0.5;
	float thin = texture(noise, vec2(0.71 + slow.y * 0.02, bed * 0.62)).g - 0.5;
	vec3 alb = mix(cold, pale, clamp(0.55 + band * 2.6 + (b.g - 0.5) * 0.9 + slow.y * 0.8, 0.0, 1.0));
	alb = mix(alb, warm, clamp(0.16 + thin * 1.9 + slow.x * 1.1 + (dice - 0.5) * 0.12, 0.0, 0.75));
	alb *= (0.80 + 0.40 * b.g) * mix(1.0, speck, 0.55);
	alb *= mix(0.62, 1.0, smoothstep(0.14, 0.46, b.r)) * (1.0 + 0.42 * smoothstep(0.54, 0.86, b.r));  // dirt in the joints, worn edges
	float ao = max(a.w, 0.12);
	float high = at.y - foot;
	float steep = 1.0 - smoothstep(0.15, 0.60, wn.y);
	// lichen: pale flecks on what sees the sky
	float lich = smoothstep(0.60, 0.68, texture(noise, p.xz * 0.30 + p.y * 0.23).r * 0.7 + texture(noise, p.zx * 1.1 + p.y * 0.7).g * 0.3) * smoothstep(-0.1, 0.5, wn.y) * ao;
	alb = mix(alb, vec3(0.50, 0.52, 0.42), 0.40 * lich);
	// water has run down the steep faces, from under the ledges
	float along = dot(p, side) * 0.21;
	float run = texture(noise, vec2(along, p.y * 0.012 + 0.31)).r * 0.72 + texture(noise, vec2(along * 3.7, p.y * 0.03)).g * 0.28;
	float wet = steep * smoothstep(0.56, 0.66, run) * smoothstep(-0.10, 0.10, slow.y + 0.03);
	alb *= mix(vec3(1.0), vec3(0.50, 0.51, 0.52), wet * 0.80);
	// moss and turf: on what lies level, in the wet, and in the shade low down
	float lie = wn.y + (texture(noise, p.xz * 0.075).g - 0.5) * 0.8 + (texture(noise, p.xz * 0.31).r - 0.5) * 0.25 + (speck - 1.0) * 0.25 - 0.30 * smoothstep(0.55, 0.9, b.r);
	float grown_ = smoothstep(0.58, 0.86, lie + 0.10 * wet) * moss;
	grown_ = max(grown_, moss * 0.50 * smoothstep(0.54, 0.86, texture(noise, p.xz * 0.21 + p.y * 0.16).r + 0.22 * (1.0 - smoothstep(0.0, 1.3, high)) + 0.10 * (0.5 - b.r)) * (1.0 - smoothstep(0.55, 1.0, steep) * 0.55) * (0.35 + 0.65 * smoothstep(-0.2, 0.4, wn.y)));
	vec3 turf = texture(tiles_albedo, vec3(p.xz / 4.8, 1.0)).rgb * tone[7].rgb;
	float tuft = dot(turf, vec3(0.30, 0.55, 0.15)) / max(dot(textureLod(tiles_albedo, vec3(0.5, 0.5, 1.0), 9.0).rgb * tone[7].rgb, vec3(0.30, 0.55, 0.15)), 1e-3);
	float clump = texture(noise, p.xz * 0.62 + p.y * 0.4).r;
	grown_ = smoothstep(0.30, 0.62, grown_ + (tuft - 1.0) * 0.30 + (clump - 0.5) * 0.9 - 0.22 * smoothstep(0.52, 0.80, b.r));  // it holds on in clumps, and leaves the worn edges bare
	grown_ *= smoothstep(0.16, 0.50, wn.y + (clump - 0.5) * 0.3);
	alb *= 1.0 - 0.38 * smoothstep(0.02, 0.25, grown_) * (1.0 - smoothstep(0.25, 0.75, grown_));  // it lies on the stone: a dark rim
	vec3 moss_ = mix(green * (0.35 + 0.55 * speck), turf * 1.05, smoothstep(0.70, 0.95, wn.y) * 0.75) * (0.50 + 0.50 * clamp(tuft, 0.2, 1.8)) * (0.70 + 0.60 * clump);
	alb = mix(alb, moss_ * (0.8 + 0.4 * b.g), grown_ * 0.94);
	bn = normalize(bn + vec3(texture(noise, p.xz * 1.9).r - 0.5, 0.0, texture(noise, p.zx * 1.9 + 0.4).g - 0.5) * 1.3 * grown_);
	// the soil it stands in
	float soil = smoothstep(0.42 + 0.5 * (fine.x + 0.1), 0.0, high);
	alb = mix(alb, vec3(0.10, 0.078, 0.055) * (0.7 + 0.5 * speck), soil * mix(0.25, 0.75, lowest));
	ao *= 1.0 - mix(0.15, 0.45, lowest) * smoothstep(0.7, 0.0, high);
	float inside = b.b;
	float gets = (1.0 - inside) * (1.0 - inside);
	alb *= block;
	if (blocky) {
		bn = normalize(wn + tilt);
	}
	float dim = night_of(w3_sun);
	vec3 sky = night_grey(w3_sky, dim) * (1.0 + 0.6 * dim);
	vec3 lit = sky * (0.60 + 0.40 * bn.y);
	lit += w3_sun * (0.17 * (1.0 - 0.5 * max(wn.y, 0.0)) + (1.0 - w3_live_sun) * max(dot(bn, -w3_sun_dir), 0.0));
	lit *= ao * gets * gets * mix(1.0, g1.w, 0.6);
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
