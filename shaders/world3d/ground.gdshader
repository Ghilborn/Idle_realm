shader_type spatial;
// The ground of the whole world as one surface (Ground3D, docs/plans/world_rebuild/GUIDE.md 5.4, stages/stage_2.md S2-04, S2-05).
// What lies where comes from `map`: one texel a cell, a window of 256 x 256 cells that wraps round. The light, the sun and the
// blocks are those of set_lit with stored = false, so houses and ground belong together.
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform vec4 w3_hero;       // the hero's feet, and how far round him what stands before him is clear (set_lit.gdshader)
global uniform vec4 w3_wind;       // wind direction, strength, gustiness (Weather3D)
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2DArray lib_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray lib_nrm : repeat_enable, filter_linear_mipmap_anisotropic;  // normal x, y, roughness, cavity
#include "res://shaders/world3d/ground_lies.gdshaderinc"

uniform sampler2DArray tiles : repeat_enable, filter_linear_mipmap_anisotropic;  // tools/world3d/ground_tiles.py: facing x, z, height, openness
uniform sampler2DArray tiles_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray stones : repeat_enable, filter_nearest;  // steps to the middle of the stone, two dice
uniform sampler2D heights : filter_nearest, repeat_enable;  // 512 x 512: the height at every half cell, in levels
uniform sampler2D dunes : filter_nearest, repeat_enable;  // the same half cells: how far the edge of a dune is (in dunes), how high it is there (DesertDunes.crest_at)
uniform float level_high = 0.8165;  // units of one height level
uniform vec3 hues[64];  // 16 colours for the stones of each paving
uniform vec4 spots[32];  // per kind: tint of the patches, how much of them
uniform sampler2D shoal : filter_linear_mipmap, repeat_enable;  // how much of the land about is water
uniform sampler2D streams : filter_linear, repeat_enable, hint_default_black;  // Ground3D: how near a great river is, how high the land beside it (levels / 4)
uniform float thin_turf = 0.0;  // 1 = grass thins out into sand, with no turf's edge (S4-07)
uniform float water_up = -10.0;  // units: how high clear water stands
uniform sampler2D sea_foam : filter_linear_mipmap, repeat_enable;  // the lace that a wave leaves on the sand (tools/world3d/sea_textures.py)
uniform float surf = 0.0;  // 1 = waves run up the beach and back (S5-06)
uniform float rain = 0.0;  // the weather's wetness, 0 to 1
uniform float cloud_shadow = 0.0;  // drifting cloud shadow strength, 0 to 1 (Weather3D)
uniform float patches = 0.0;  // how bright the sun comes through the crowns of a wood onto its floor (S4-05; WoodLayer); 0 = not at all
uniform float detail = 1.0;  // how strongly bumps shape the light

const float WHOLE = 1.5;  // edge.z: below it two copies lie in patches,
const float SOIL = 3.0;  // the tile of brown soil: the cut edge of the turf shows it
const float HIGH = 0.12;  // units: how high 1 is in a tile of stones,
const float HIGH_BLADES = 0.18;  // and in one of blades
const float TAN = 1.2247449;  // how far the camera's line runs in x and z while it climbs one unit
const int DESERT = 15;  // GroundBlend.DESERT_SAND
const float SAND = 4.0;  // the tile of sand,
const float DUNES = 5.0;  // and the one of its backs: tools/world3d/ground_tiles.py dunes()
const float DUNES_WIDE = 24.0;  // units across
const float HIGH_DUNES = 0.60;
const int WOOD_FLOOR = 29;  // Ground3D.WOOD_FLOOR
const int EARTHEN = 3;  // GroundBlend.DIRT
const vec3 EARTH = vec3(0.070, 0.053, 0.038);

varying vec3 world_pos;
varying vec3 slope;  // the normal of the mesh
varying vec2 dune_way;  // how fast a dune is crossed, along x and z
varying vec2 dune_run;  // the same over a wider stretch: a shade is long, and its end must not tremble
varying float sunny;  // 0 where a stone keeps the sun off its neighbour
varying float pale;  // how far the night is on
varying float gloss;  // how much of the sun is mirrored

float high_at(ivec2 p) {
	return texelFetch(heights, p & ivec2(511), 0).r * level_high;
}

const float LONG_SIDE = 0.60;  // DesertDunes.profile
const float STEEP_SIDE = 0.27;

vec2 ridge_at(ivec2 p) {
	return texelFetch(dunes, p & ivec2(511), 0).rg;
}

float dune_profile(float d) {
	float k = max(1.0 + d / LONG_SIDE, 0.0);
	float m = max(1.0 - d / STEEP_SIDE, 0.0);
	return d < 0.0 ? k * k * (2.0 - k) : 1.3 * m * m / (m + 0.3);
}

float dune_steep(float d) {
	float k = max(1.0 + d / LONG_SIDE, 0.0);
	float m = max(1.0 - d / STEEP_SIDE, 0.0);
	return d < 0.0 ? k * (4.0 - 3.0 * k) / LONG_SIDE : -1.3 / STEEP_SIDE * m * (m + 0.6) / ((m + 0.3) * (m + 0.3));
}

// The edge at a place between the half cells. The way to it starts again in the flat between two dunes.
vec2 ridge_between(vec2 c) {
	vec2 p = c * 2.0;
	ivec2 i = ivec2(floor(p));
	vec2 f = p - floor(p);
	vec2 a = ridge_at(i);
	vec2 b = ridge_at(i + ivec2(1, 0));
	vec2 d = ridge_at(i + ivec2(0, 1));
	vec2 e = ridge_at(i + ivec2(1, 1));
	b.x += round(a.x - b.x);
	d.x += round(a.x - d.x);
	e.x += round(a.x - e.x);
	vec2 q = mix(mix(a, b, f.x), mix(d, e, f.x), f.y);
	q.x = mod(q.x + LONG_SIDE, 1.0) - LONG_SIDE;
	return q;
}

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ivec2 p = ivec2(round((w.xz + origin) * 2.0));
	float h = high_at(p);
	vec2 ridge = ridge_at(p);
	dune_way = vec2(0.0);
	dune_run = vec2(0.0);
	if (ridge.y > 0.0) {  // the corner next to a dune's edge moves onto it: a straight edge, no row of teeth
		dune_way = vec2(ridge_at(p + ivec2(1, 0)).x - ridge_at(p - ivec2(1, 0)).x, ridge_at(p + ivec2(0, 1)).x - ridge_at(p - ivec2(0, 1)).x);
		dune_way -= round(dune_way);
		dune_run = vec2(ridge_at(p + ivec2(4, 0)).x - ridge_at(p - ivec2(4, 0)).x, ridge_at(p + ivec2(0, 4)).x - ridge_at(p - ivec2(0, 4)).x);
		dune_run = (dune_run - round(dune_run - dune_way * 4.0)) * 0.25;
		bool along_x = abs(dune_way.x) > abs(dune_way.y);
		float step_ = -ridge.x / (along_x ? dune_way.x : dune_way.y + 1e-6);
		if (abs(step_) <= 0.25) {
			VERTEX.xz += along_x ? vec2(step_, 0.0) : vec2(0.0, step_);
			w.xz += along_x ? vec2(step_, 0.0) : vec2(0.0, step_);
			h += ridge.y * (1.0 - dune_profile(ridge.x)) * level_high;
		}
	}
	VERTEX.y += h;
	slope = normalize(vec3(high_at(p - ivec2(1, 0)) - high_at(p + ivec2(1, 0)), 1.0, high_at(p - ivec2(0, 1)) - high_at(p + ivec2(0, 1))));
	world_pos = w + vec3(0.0, h, 0.0);
	NORMAL = slope;
}

// One picture: its colour, and its normal as a lean (x, z), roughness and cavity.
void take(float layer, vec2 uv, vec2 dx, vec2 dy, out vec3 alb, out vec4 nr) {
	alb = textureGrad(lib_albedo, vec3(uv, layer), dx, dy).rgb;
	nr = textureGrad(lib_nrm, vec3(uv, layer), dx, dy);
	nr.xy = (nr.xy * 2.0 - 1.0) * vec2(1.0, -1.0);
}

vec3 mean_of(float layer) {
	return textureLod(lib_albedo, vec3(0.5, 0.5, layer), 9.0).rgb;
}

// Loose ground (earth, grass, sand) without a repeat to be seen: two copies of its picture lie in big ragged patches that melt into each
// other, one turned by the 3-4-5 triangle, or only shifted where the wind has combed it. `slow`: three drifts round 0.
void loose(int k, vec2 c, vec2 dx, vec2 dy, vec3 slow, out vec3 alb, out vec4 nr) {
	vec4 l = look[k];
	vec3 a2;
	vec4 n2;
	float s = edge[k].z > WHOLE ? 0.0 : clamp(slow.x * 6.0 + 0.5, 0.0, 1.0);
	if (s < 0.999) {
		take(l.x, c * l.z, dx * l.z, dy * l.z, alb, nr);
	}
	if (s > 0.001) {
		if (edge[k].z < 0.5) {
			const mat2 TURN = mat2(vec2(0.625, -0.46875), vec2(0.46875, 0.625));  // (0.8, 0.6) / 1.28
			take(l.x, TURN * c * l.z, TURN * dx * l.z, TURN * dy * l.z, a2, n2);
			n2.xy = n2.xy * mat2(vec2(0.8, -0.6), vec2(0.6, 0.8));  // (back again: v * M turns the other way)
		} else {
			take(l.x, c * l.z + vec2(0.37, 0.53), dx * l.z, dy * l.z, a2, n2);
		}
		float t = 1.0;
		if (s < 0.999) {
			t = smoothstep(-0.12, 0.12, s * 2.0 - 1.0 + (n2.a - nr.a) * 0.6 * (1.0 - abs(s * 2.0 - 1.0)));
		} else {
			alb = a2;
			nr = n2;
		}
		alb = mix(alb, a2, t);
		nr = mix(nr, n2, t);
	}
	vec3 mean = mean_of(l.x);
	alb = mix(mean, alb, 0.35 + 0.65 * min(edge[k].w, 1.0));  // calmer: nearer to the picture's mean colour,
	alb = max(alb, mean * 0.5) * tone[k].rgb;  // and no black holes
	float p = (slow.y - 0.42 + spots[k].a * 0.84) * 5.0;  // patches of something else
	if (p > -0.4) {
		take(l.y, c * l.w, dx * l.w, dy * l.w, a2, n2);
		a2 = max(a2, mean_of(l.y) * 0.5) * spots[k].rgb;
		float t = smoothstep(-0.30, 0.30, p + (n2.a - nr.a) * 0.6);
		alb = mix(alb, a2, t);
		nr = mix(nr, n2, t);
	}
	nr.xy *= edge[k].w;
	nr.a = mix(1.0 - 0.25 * (1.0 - min(edge[k].w, 1.0)), nr.a, min(edge[k].w, 1.0));
}

// The stone of kind `k` a place belongs to: its middle in cells, two dice.
vec2 stone_of(int k, vec2 c, out vec2 dice) {
	float fine = 512.0 * look[k].z;
	vec2 t = floor(c * fine);
	vec4 v = texelFetch(stones, ivec3(ivec2(mod(t, vec2(512.0))), int(look[k].x + 0.5)), 0);
	dice = v.ba;
	return (t + round(v.rg * 255.0) - 128.0) / fine;
}

// The blades of kind `k` at a place, without a repeat to be seen: two copies, one shifted, in big ragged patches. `high` in units.
void blades(int k, vec2 c, vec2 dx, vec2 dy, float slow, bool blocky, out vec3 alb, out vec4 nr, out float high) {
	vec3 uv = vec3(c * look[k].z, look[k].x);
	if (look[k].x == SAND) {  // the wind's ripples bend
		uv.xy += textureLod(drifts, c / 96.0, 0.0).rg * 0.45;
	}
	dx *= look[k].z * 0.75;  // (a little sharper than the smallest copies would have it: single blades and crumbs)
	dy *= look[k].z * 0.75;
	if (blocky) {
		dx = vec2(0.004, 0.0);
		dy = vec2(0.0, 0.004);
	}
	vec4 sh = textureGrad(tiles, uv, dx, dy);
	vec3 uv2 = uv + vec3(0.37, 0.53, 0.0);
	vec4 sh2 = textureGrad(tiles, uv2, dx, dy);
	float s = slow * 14.0;
	float t = smoothstep(-0.12, 0.12, s + (sh2.b - sh.b) * 1.5);
	alb = mix(textureGrad(tiles_albedo, uv, dx, dy).rgb, textureGrad(tiles_albedo, uv2, dx, dy).rgb, t) * tone[k].rgb;
	if (edge[k].w < 0.6) {  // sand: a little calmer here and there
		vec3 mean = textureLod(tiles_albedo, uv, 7.0).rgb * tone[k].rgb;
		alb = mix(mean, alb, clamp(1.05 + slow * 1.6, 0.75, 1.15));
	}
	sh = mix(sh, sh2, t);
	high = sh.b * HIGH_BLADES;
	vec2 way = sh.rg * 2.0 - 1.0;
	nr = vec4(way / max(sqrt(max(1.0 - dot(way, way), 0.0)), 0.3) * edge[k].w, 0.8, sh.a);
}

float hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1130));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

// Smooth C2 quintic value noise & large domain-warped cumulus cloud shadow field (zero texel blockiness!).
float _cl_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	float a = hash(i);
	float b = hash(i + vec2(1.0, 0.0));
	float c0 = hash(i + vec2(0.0, 1.0));
	float d = hash(i + vec2(1.0, 1.0));
	return mix(mix(a, b, u.x), mix(c0, d, u.x), u.y);
}

float _cloud_bank(vec2 c, vec2 drift) {
	// Fewer, large coherent cumulus banks (~18-24 cells wide) with smooth organic billowing edges (zero blockiness!).
	vec2 p = c / 16.0 - drift;
	vec2 warp = vec2(
		_cl_noise(p * 0.85 + vec2(3.1, 7.4)) - 0.5,
		_cl_noise(p * 0.85 + vec2(11.7, 2.3)) - 0.5
	) * 0.72;
	vec2 q = p + warp;
	float wave = 0.5 + 0.5 * sin(q.x * 2.15 - q.y * 1.35 + (_cl_noise(q * 0.9 + vec2(2.7, 5.1)) - 0.5) * 2.4);
	float puff = _cl_noise(q * 1.55 + vec2(5.2, 9.1));
	return wave * 0.72 + puff * 0.28;
}

// The sun between the leaves, 0 to 1: round soft spots, drawn out the way the light falls, in loose groups. They sway and go out as the crowns move.
float sun_spots(vec2 c, vec2 fall, float wind) {
	vec2 long_ = normalize(fall + vec2(1e-4));
	float stretch = 1.0 + 0.55 * min(length(fall), 1.6);
	float sum = 0.0;
	for (int o = 0; o < 2; o++) {
		float wide = o == 0 ? 1.05 : 0.50;
		vec2 p = (c + (o == 0 ? vec2(0.0) : vec2(5.3, 2.9))) / wide;
		vec2 i = floor(p - 0.5);
		for (int k = 0; k < 4; k++) {
			vec2 q = i + vec2(float(k & 1), float(k >> 1));
			vec2 same = mod(q, 512.0);
			float a = hash(same + 3.7);
			float b = hash(same.yx + 17.9);
			float t = TIME * (0.8 + 0.6 * a) + b * 40.0;
			vec2 mid = q + 0.5 + (vec2(a, b) - 0.5) * 0.62 + vec2(sin(t), cos(t * 0.83)) * (0.10 + 0.20 * wind);
			vec2 d = (p - mid) * wide;
			float along = dot(d, long_) / stretch;
			float far = length(vec2(along, dot(d, vec2(long_.y, -long_.x))));
			float big = wide * (0.20 + 0.24 * fract(a * 7.3 + b));
			float on = smoothstep(0.18, 0.48, hash(same + 41.3)) * (0.52 + 0.48 * sin(t * 0.9 + a * 9.0));
			sum += on * (1.0 - smoothstep(big * 0.55, big, far)) * (o == 0 ? 1.0 : 0.75);
		}
	}
	return min(sum, 1.15);
}

// The backs of sand at a place: how they face (x, z), how high, how open. Two copies lie in slow patches, so none is seen twice.
vec4 dunes_at(vec2 c, vec2 dx, vec2 dy, float t) {
	vec4 a = textureGrad(tiles, vec3(c / DUNES_WIDE, DUNES), dx / DUNES_WIDE, dy / DUNES_WIDE);
	vec4 b = textureGrad(tiles, vec3(c / DUNES_WIDE + vec2(0.41, 0.23), DUNES), dx / DUNES_WIDE, dy / DUNES_WIDE);
	return mix(a, b, t);
}

bool leaf_is_loose(int k) {  // sand, pebbles, a bank
	return k == 0 || k == 4 || k == 5 || k == 10;
}

void fragment() {
	vec3 at = world_pos;
	vec3 wn = normalize(slope);
	vec2 ridge = ridge_between(world_pos.xz + origin);
	if (ridge.y > 0.02) {  // the light breaks at the very edge, not over the half cell round it
		float px = max(fwidth(ridge.x), 1e-4);
		px = px > 0.3 ? 1e-4 : px;
		float steep = mix(dune_steep(min(ridge.x, -1e-5)), dune_steep(max(ridge.x, 1e-5)), smoothstep(-px, px, ridge.x));
		vec2 rise = dune_way * steep * ridge.y * level_high;
		wn = normalize(mix(wn, normalize(vec3(-rise.x, 1.0, -rise.y)), smoothstep(0.02, 0.30, ridge.y)));
	}
	vec2 dx = dFdx(world_pos.xz);
	vec2 dy = dFdy(world_pos.xz);
	bool blocky = w3_voxel > 0.0;
	float block = 1.0;
	vec3 tilt = vec3(0.0);
	if (blocky) {  // as set_lit does it: every point takes the colour and light of its voxel's middle
		vec3 cell = floor((world_pos - wn * w3_voxel * 0.5) / w3_voxel);
		vec3 d = (cell + 0.5) * w3_voxel - world_pos;
		d -= wn * dot(d, wn);
		at += d;
		vec3 same = mod(cell + vec3(origin.x, 0.0, origin.y) / w3_voxel + 0.5, 256.0) - 0.5;  // (the same block after the origin has moved)
		float rnd = fract(sin(dot(round(same), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
		vec3 q = -d / (w3_voxel * 0.5);
		float rim = max(abs(q.x), max(abs(q.y), abs(q.z)));
		rim *= smoothstep(1.0, 3.0, w3_voxel / max(length(dx), 1e-5));  // (blocks smaller than three pixels have no edges: they would only flicker)
		block = (0.93 + 0.14 * rnd) * mix(1.0, 0.80, smoothstep(0.70, 0.98, rim));
		tilt = q * smoothstep(0.55, 1.0, rim) * 0.5;
	}
	vec2 c = at.xz + origin;
	vec2 ragged = texture(noise, c / 24.0).rg;
	vec2 fine = texture(noise, c / 6.0).gr - 0.5;
	vec2 drift = texture(drifts, c / 96.0).rg;
	vec3 slow = vec3(drift.r + (ragged.r - 0.5) * 0.04, texture(drifts, c / 32.0).g + fine.r * 0.10, drift.g);
	vec3 soft = texture(map_soft, c / 256.0).gba;
	float open = soft.x;
	if (w3_hero.w > 0.0 && open < 0.70) {  // the floor of a house that is cut open before the hero gets the light that now falls in
		vec3 d = at - w3_hero.xyz - vec3(0.0, 0.9, 0.0);
		float seen = 1.0 - smoothstep(0.9, 1.15, length(vec2(dot(d, vec3(0.7071068, 0.0, -0.7071068)), dot(d, vec3(-0.3535534, 0.8660254, -0.3535534)))) / w3_hero.w);
		open = mix(open, 1.15, seen * smoothstep(0.70, 0.50, open) * smoothstep(0.0, 1.0, d.x + d.z));
	}

	int first;
	int second;
	float lead;
	vec2 to;
	vec2 kerb = texture(kerbs, c / 256.0 + 0.5 / 512.0).rg;
	float dry = smoothstep(-0.03, 0.05, world_pos.y - water_up + fine.g * 0.10);
	bool kerbed = kerb.g > 0.5;
	// Grass stands on a turf TURF higher than all beside it. What the camera sees at this point of the flat mesh is found on its line:
	// it passes the top of the turf at `top`, the ground below at `foot`; between the two it meets the cut edge of the turf.
	vec2 top = c + vec2(TAN * TURF * 0.5);
	vec2 foot = c - vec2(TAN * TURF * 0.5);
	whose(kerbed ? c : ragged_place(top), kerb, dry, first, second, lead, to);
	float high = grown(first, second, lead, to);
	bool turf = high > 0.0;
	bool on_sand = false;
	float cut = -1.0;  // the edge of the turf: 0 at its foot, 1 under the blades
	float shade = 1.0;  // the sun's share on the ground beside it
	vec3 turf_alb;
	vec4 turf_nr;
	float turf_high;
	vec2 out_ = vec2(0.0);
	if (high > -2.0 || !turf) {
		int k = is_turf(first) ? first : second;
		bool sandy = thin_turf > 0.5 && look[first].x == SAND;
		if (high < 1.9 && !kerbed) {
			whose(ragged_place(foot), kerb, dry, first, second, lead, to);
			float low = grown(first, second, lead, to);
			out_ = -normalize(to + vec2(1e-4));
			if (is_turf(k)) {
				blades(k, top, dx, dy, slow.x + fine.r * 0.03, blocky, turf_alb, turf_nr, turf_high);
				vec2 tuft = texture(noise, c / 4.8 + 0.3).rg - 0.5;
				float x = high + clamp(high - low, -0.5, 0.5) * turf_high * 4.0;
				int beside_ = is_turf(first) ? second : first;
				on_sand = thin_turf > 0.5 && beside_ >= 0 && look[beside_].x == SAND;
				float sparse = on_sand ? smoothstep(1.5, 0.1, high) * (0.10 + 0.34 * smoothstep(0.30, 0.62, texture(noise, c / 9.0 + 0.7).r)) : 0.0;  // on sand it thins out, blade by blade
				turf = x * 0.22 + turf_high + tuft.r * 0.24 - 0.070 - sparse > 0.0;  // blades hang over the edge, and it is bare between them
				turf_alb *= mix(vec3(1.0), vec3(1.14, 1.0, 0.84), smoothstep(0.4, 0.0, high));
			}
			on_sand = on_sand || sandy;
			if (!turf && low > 0.0 && on_sand) {  // (bare sand between the last blades)
				first = is_turf(first) ? (second >= 0 ? second : 10) : first;
				second = -1;
				low = -0.02;
			} else if (!turf && low > 0.0) {
				cut = clamp(low / max(low - min(high, 0.0), 1e-3), 0.0, 1.0);
			} else if (!turf && low > -1.5 && !on_sand) {
				vec2 way = -w3_sun_dir.xz / max(-w3_sun_dir.y, 0.25) * TURF;
				shade = 1.0 - smoothstep(-0.08, 0.06, low + dot(to, way) * 0.9);
			}
			lead = low;
		} else if (turf) {
			blades(k, top, dx, dy, slow.x + fine.r * 0.03, blocky, turf_alb, turf_nr, turf_high);
		}
	}
	float beside = clamp(-lead, 0.0, 2.0);  // how far the turf is from the ground below it
	if (turf) {
		c = top;
	} else {
		c = foot;
		if (!kerbed && is_turf(second)) {  // it goes on under the turf
			second = -1;
			lead = 1.0;
		}
		if (cut >= 0.0) {
			first = is_turf(first) ? (second >= 0 ? second : first) : first;
			second = -1;
		}
	}
	bool border = second >= 0 && !turf && cut < 0.0;
	int stone = -1;  // the kind of paving whose stone lies here
	vec2 mid = vec2(0.0);
	vec2 dice = vec2(0.0);
	float sunk = 0.0;
	int leaf = -1;  // the kind of grass whose blade is seen here
	vec3 leaf_alb;
	vec4 leaf_nr;
	float leaf_high = -1.0;
	int creeps = -1;  // grass that fills the place of a stone which is not there
	int bed = -1;  // loose ground round and between them
	float worn = 0.0;
	if (border && !kerbed && edge[first].z > BLADES && edge[second].z > BLADES) {
		// Two loose grounds (a road through a field): they get into each other, crumb by crumb.
		int hi = tone[first].a >= tone[second].a ? first : second;
		int lo = hi == first ? second : first;
		vec3 a1;
		vec3 a2;
		vec4 n1;
		vec4 n2;
		float h1;
		float h2;
		blades(hi, c, dx, dy, slow.x + fine.r * 0.03, blocky, a1, n1, h1);
		blades(lo, c, dx, dy, slow.x + fine.r * 0.03, blocky, a2, n2, h2);
		int own;
		int b;
		float x;
		vec2 y;
		whose(ragged_place(c + vec2(TAN * h1 * 0.7)), kerb, dry, own, b, x, y);
		x = own == hi ? x : (b == hi ? -x : -1.0);
		vec2 tuft = texture(noise, c / 4.8 + 0.3).rg - 0.5;
		float over = h1 - h2 * 0.7 + x * 0.25 + tuft.r * 0.10;
		float t = blocky ? step(0.0, over) : smoothstep(-0.006, 0.006, over);
		n2.a *= 1.0 - 0.25 * smoothstep(-0.07, 0.0, over);
		leaf = t > 0.5 ? hi : lo;
		leaf_alb = mix(a2, a1, t);
		leaf_nr = mix(n2, n1, t);
		leaf_high = mix(h2, h1, t);
		worn = 1.0;
	}
	if (turf) {
		leaf = is_turf(first) ? first : (is_turf(second) ? second : 7);
		leaf_alb = turf_alb;
		leaf_nr = turf_nr;
		leaf_high = 1.0;
	}
	for (int i = 0; i < 2 && leaf < 0 && cut < 0.0; i++) {
		int k = i == 0 ? first : second;
		if (k < 0) {
			break;
		}
		if (edge[k].z < PAVED) {
			bed = bed < 0 ? k : bed;
		} else if (edge[k].z < BLADES) {  // a stone is whole or not there: the kind at its middle says it
			if (stone < 0) {
				vec2 d2;
				vec2 m = stone_of(k, c, d2);
				int own = first;
				float far = 1.0;
				if (border && !kerbed) {
					int b;
					vec2 y;
					whose(ragged_place(m), kerb.g > 0.2 ? texture(kerbs, m / 256.0 + 0.5 / 512.0).rg : vec2(0.0), dry, own, b, far, y);
				}
				if (own == k) {
					stone = k;
					mid = m;
					dice = d2;
					sunk = border && !kerbed && edge[k == first ? second : first].z > BLADES ? (0.35 + 0.65 * d2.x) * smoothstep(0.55, 0.05, far) : 0.0;
				}
			}
		} else {  // and so is a blade: the kind near its root
			vec3 a;
			vec4 n;
			float h;
			blades(k, c, dx, dy, slow.x + fine.r * 0.03, blocky, a, n, h);
			int own = first;
			if (border && !kerbed) {
				int b;
				float x;
				vec2 y;
				whose(ragged_place(c + vec2(TAN * h * 0.7)) + fine * (0.10 + 0.25 * soft.z), kerb, dry, own, b, x, y);
				if (b == k && tone[k].a > 0.07 && x < (h - 0.055) * 5.0 * soft.z) {
					own = k;  // its tallest blades lean out over the stones
				}
			}
			if (own != k && leaf < 0) {
				creeps = k;
				leaf_alb = a;
				leaf_nr = n;
			}
			if (own == k && h > leaf_high) {
				leaf = k;
				leaf_alb = a;
				leaf_nr = n;
				leaf_high = h;
			}
		}
	}

	if (stone < 0 && leaf < 0 && creeps >= 0 && bed < 0) {
		leaf = creeps;
		leaf_high = 0.02;
		leaf_nr.a *= 0.8;
	}

	vec3 alb = edge[first].z > BLADES ? vec3(0.022, 0.034, 0.012) : EARTH;
	vec4 nr = vec4(0.0, 0.0, 0.92, 0.8);
	float wet = 0.05;
	if (bed >= 0) {
		loose(bed, c, dx, dy, slow, alb, nr);
		wet = edge[bed].x;
		if (stone < 0 && border && bed == first && edge[second].z < PAVED && lead < 0.75) {
			// Loose ground meets loose ground: the thicker one (its rank) ends in a lip that throws a little shade on the other.
			vec3 a2;
			vec4 n2;
			loose(second, c, dx, dy, slow, a2, n2);
			float s = edge[first].y + edge[second].y;
			float sharp = blocky ? 0.004 : 0.035 + 0.25 * max(s - 0.4, 0.0);
			float l = lead + (nr.a - n2.a) * 0.55 * s + fine.g * 0.30 * s;
			float t = smoothstep(-sharp, sharp, l);
			bool high1 = tone[first].a > tone[second].a;
			float thick = clamp(abs(tone[first].a - tone[second].a) * 12.0, 0.0, 1.0);
			float shade = 1.0 - 0.50 * thick * smoothstep(0.30, 0.0, abs(l));
			if (high1) {
				a2 *= shade;
			} else {
				alb *= shade;
			}
			alb = mix(a2, alb, t);
			nr = mix(n2, nr, t);
			float lip = thick * smoothstep(0.22, 0.02, abs(l)) * (high1 ? t : 1.0 - t);
			vec2 out_ = normalize(to + vec2(1e-4)) * (high1 ? -1.0 : 1.0);
			nr.xy += out_ * lip * 0.55;
			alb *= 1.0 + 0.12 * lip;
			wet = mix(edge[second].x, wet, t);
		}
		alb *= 1.0 + slow.z * 0.55 + slow.y * 0.30;
		alb *= mix(vec3(1.0), vec3(1.10, 1.0, 0.82), clamp(slow.x * 1.6, -0.6, 1.0));  // here drier, there greener
	}
	float grassy = 0.0;  // how much of what is seen here is grass
	float in_street = border ? clamp(lead, 0.0, 1.0) : 1.0;
	float relief = -1.0;  // the height of a stone's face
	if (stone >= 0) {
		float size = look[stone].z;
		vec3 uv = vec3(c * size, look[stone].x);
		vec4 sh = textureGrad(tiles, uv, dx * size, dy * size);
		vec3 face = textureGrad(tiles_albedo, uv, dx * size, dy * size).rgb;
		vec2 tile = mod(floor(mid * size), 128.0);
		vec2 r = vec2(hash(tile + dice * 91.7 + 0.3), hash(tile.yx + dice.yx * 57.3 + 7.1));  // (another colour in the next copy of the picture)
		vec3 hue = hues[int(look[stone].y) + int(r.y * 15.99)] * 2.0 * (0.88 + 0.24 * r.x);
		vec2 way = sh.rg * 2.0 - 1.0;
		vec2 lean = way / max(sqrt(max(1.0 - dot(way, way), 0.0)), 0.25);
		float t = smoothstep(0.17, 0.27, sh.b);  // 0 in the joint
		if (blocky) {  // one row of blocks between two stones, and a stone has one colour
			vec2 q;
			vec2 a = stone_of(stone, c + vec2(w3_voxel, 0.0), q) - mid;
			vec2 b = stone_of(stone, c + vec2(0.0, w3_voxel), q) - mid;
			t = max(dot(a, a), dot(b, b)) > 1e-4 ? 0.0 : 1.0;
			float wide = sqrt(clamp((w3_voxel - 0.03) / 0.095, 0.0, 1.0));  // big blocks make wide joints: the paler, so that the street keeps its brightness
			face = vec3(mix(mix(0.17, 0.37, wide), 0.46, t)) * hue;
			sh.a = mix(mix(0.75, 0.95, wide), 1.0, t);
			lean = vec2(0.0);
		} else {
			face *= mix(vec3(1.0), hue, t);
		}
		face *= tone[stone].rgb;
		float close = bed >= 0 ? smoothstep(0.85, 0.25, in_street) : 0.0;  // near loose ground the joints are full of it
		face = mix(face, face * vec3(0.72, 0.70, 0.62), sunk);
		alb = mix(mix(face, alb, close), face, t);
		nr = vec4(mix(lean * 0.4, lean, t), mix(0.95, 0.62, t), sh.a);
		relief = sh.b * t;
		if (border) {  // what grows or lies beside it stands higher
			nr.a *= 1.0 - 0.40 * smoothstep(0.35, 0.0, lead);
		}
		wet = edge[stone].x;
	}
	if (leaf >= 0) {
		float t = stone < 0 ? 1.0 : smoothstep(-0.008, 0.008, leaf_high - (relief < 0.0 ? 0.0 : relief) * HIGH + 0.012 + sunk * 0.055);
		if (blocky) {
			t = step(0.5, t);
		}
		int beside = leaf == first ? second : first;
		if (worn < 0.5 && border && beside >= 0 && tone[beside].a > tone[leaf].a + 0.02) {
			leaf_nr.a *= 1.0 - 0.45 * smoothstep(0.30, 0.0, lead);  // in the shade of the grass
		}
		float even = look[leaf].x == SAND ? 0.10 : 1.0;  // (sand gets its light and dark from its backs)
		leaf_alb *= 1.0 + (slow.z * 0.60 + slow.y * 0.26) * even;
		leaf_alb *= mix(vec3(1.0), vec3(1.22, 1.0, 0.72), clamp(slow.x * 2.2, -0.6, 1.0) * (look[leaf].x == SAND ? 0.0 : 1.0));  // here drier, there greener
		alb = mix(alb, leaf_alb, t);
		grassy = t;
		nr = mix(nr, leaf_nr, t);
		wet = mix(wet, edge[leaf].x, t);
		relief = t > 0.5 ? -1.0 : relief;
	}
	if (cut >= 0.0) {  // the edge of the turf: dark earth with roots, crumbling at its foot
		vec3 uv = vec3(c * 0.16, SOIL);
		vec3 clods = textureGrad(tiles_albedo, uv, dx * 0.16, dy * 0.16).rgb;
		vec4 sh = textureGrad(tiles, uv, dx * 0.16, dy * 0.16);
		// the soil of the place, darker and cooler; roots hang out of it
		alb = clods * tone[3].rgb * mix(vec3(1.0), vec3(0.72, 0.72, 0.74), smoothstep(0.1, 0.95, cut));
		float root = texture(noise, vec2(dot(c, vec2(out_.y, -out_.x)) * 1.7, cut * 0.05 + 0.2)).r;
		alb = mix(alb, vec3(0.135, 0.105, 0.070), smoothstep(0.60, 0.66, root + cut * 0.05) * smoothstep(0.15, 0.5, cut) * 0.7);
		nr = vec4(out_ * 0.4 + (sh.rg * 2.0 - 1.0) * 1.0, 0.95, mix(0.95, 0.80, cut) * sh.a);
		wet = 0.0;
		relief = -1.0;
		grassy = 0.0;
	} else if (!turf && !kerbed) {  // and in its shade the ground
		nr.a *= 1.0 - 0.22 * smoothstep(0.45, 0.0, beside);
	}
	if (kerbed) {  // the stones of the kerb keep some sky off, and dirt gathers at their foot
		float near = smoothstep(0.34, 0.10, abs(kerb.r - 0.5) * 3.643);
		nr.a *= 1.0 - 0.45 * near;
		alb *= 1.0 - 0.18 * near;
	}
	// Sand lies in backs with sharp crests: they lean the light, throw their shade, and the wind ripples only their long sides.
	float back = 0.0;
	float dune_t = 0.0;
	float dune_high = 0.0;
	vec2 dune_lean = vec2(0.0);
	if (leaf == DESERT && !blocky) {  // the desert's dunes are the land itself (DesertDunes): here only small drifts on them. A beach has none.
		back = 0.14 * smoothstep(0.05, 0.9, border ? lead : 1.0) * smoothstep(0.15, 0.95, open) * (0.45 + 0.75 * smoothstep(-0.22, 0.22, slow.z));
		back *= smoothstep(0.02, 0.60, at.y - water_up) * (1.0 - 0.85 * soft.y);
		dune_t = smoothstep(-0.10, 0.10, drift.r + fine.r * 0.05);
		vec4 d = dunes_at(c, dx, dy, dune_t);
		vec3 what = mix(textureGrad(tiles_albedo, vec3(c / DUNES_WIDE, DUNES), dx / DUNES_WIDE, dy / DUNES_WIDE).rgb, textureGrad(tiles_albedo, vec3(c / DUNES_WIDE + vec2(0.41, 0.23), DUNES), dx / DUNES_WIDE, dy / DUNES_WIDE).rgb, dune_t);
		vec2 way = d.rg * 2.0 - 1.0;
		dune_lean = way / max(sqrt(max(1.0 - dot(way, way), 0.0)), 0.35) * back * 1.9;
		dune_high = d.b;
		vec3 mean = textureLod(tiles_albedo, vec3(0.5, 0.5, SAND), 7.0).rgb * tone[leaf].rgb;
		float slip = clamp(what.g * back, 0.0, 1.0);  // the steep side is smooth: its sand has just slid down
		alb = mix(alb, mean * 0.96, slip * 0.75);
		nr.xy *= 1.0 - slip * 0.8;
		alb *= mix(vec3(1.0), mix(vec3(0.90), vec3(1.06), smoothstep(0.02, 0.80, d.b)), back);
		nr.a *= mix(1.0, 0.72 + 0.28 * d.a * smoothstep(-0.05, 0.35, d.b), back);
		nr.xy += dune_lean;
		// The owner's picture of dunes: smooth pale sand along the edge, patches of ripples on the long side, plain ground between two.
		if (ridge.y > 0.02) {
			float big = smoothstep(0.05, 0.8, ridge.y);
			float lee = smoothstep(0.0, 0.012, ridge.x) * smoothstep(0.30, 0.22, ridge.x);
			float band = smoothstep(-0.26 - 0.10 * slow.y, -0.10, ridge.x) * (1.0 - lee) * step(ridge.x, 0.02);
			float plain = max(smoothstep(-0.36, -0.50, ridge.x), smoothstep(0.22, 0.30, ridge.x));
			float patch_ = smoothstep(-0.03, 0.09, texture(drifts, c / 41.0 + 0.3).r * 1.3 + (ragged.g - 0.5) * 0.22 + fine.r * 0.09 + 0.03 - 0.40 * band - 0.30 * plain - 0.12 * lee);
			float stipple = texture(noise, c * 0.83).r * 0.6 + texture(noise, c.yx * 1.9).g * 0.4;
			vec3 calm = mix(mean, alb, 0.35);
			alb = mix(alb, mix(calm * mix(vec3(1.0), vec3(1.10, 1.08, 1.02), band), alb * vec3(0.98, 0.92, 0.84) * (0.72 + 0.44 * stipple), patch_), big);
			alb *= mix(vec3(1.0), vec3(0.90, 0.88, 0.86), plain * (1.0 - patch_) * big);
			nr.xy *= mix(1.0, mix(0.30, 1.05, patch_), big);
			nr.a = mix(nr.a, 1.0, big * (1.0 - patch_) * 0.6);
		}
	}
	// Rain: everything darkens, and water stands selectively in low dips and mortar joints (18-30% puddles).
	float pool = 0.0;
	vec2 puddle_rip = vec2(0.0);
	if (rain > 0.0) {
		float low_ = stone >= 0 ? 0.14 * (1.0 - nr.a) : 0.0;
		float basin = slow.y * 0.42 + (ragged.r - 0.5) * 0.36;
		pool = smoothstep(0.0, 0.11, rain * 0.27 - 0.34 + basin + fine.r * 0.08 + low_) * step(0.001, edge[first].x) * smoothstep(0.28, 0.55, rain);
		if (pool > 0.04 && !blocky) {
			// Subtle organic raindrop ripples inside puddles (varied scales, soft crests).
			for (int ri = 0; ri < 2; ri++) {
				vec2 rp = c * (2.2 + float(ri) * 1.7) + vec2(float(ri) * 17.3, float(ri) * 9.1);
				vec2 rc = floor(rp);
				vec2 rf = fract(rp) - 0.5;
				float rh = hash(rc + vec2(float(ri) * 31.7, 5.3));
				float rt = fract(TIME * (1.25 + 0.55 * float(ri)) + rh);
				// Only ~55% of puddle cells carry an active ripple at a given instant so they look natural, not tiled.
				float active = step(0.45, hash(rc + vec2(floor(TIME * (1.25 + 0.55 * float(ri)) + rh) * 7.1, 13.7)));
				vec2 roff = rf - (vec2(hash(rc + 11.3), hash(rc + 29.7)) - 0.5) * 0.42;
				float rd = length(roff);
				float front = rt * 0.44;
				float wave = (rd - front) * 38.0;
				float amp = exp(-wave * wave * 0.22) * (1.0 - rt) * smoothstep(0.02, 0.10, rt) * rain * pool * active;
				puddle_rip += normalize(roff + vec2(1e-4)) * cos(wave) * amp * 0.18;
			}
		}
	}
	float above = at.y - water_up;
	float froth = 0.0;
	float film = 0.0;
	if (above < 0.75 && leaf_is_loose(first)) {  // the beach: dark and firm where the last waves ran
		float near = smoothstep(0.02, 0.16, textureLod(shoal, (at.xz + origin) / 256.0, 2.0).r);
		float line = (0.24 + 0.16 * (ragged.r - 0.5) * 2.0) * (1.0 - 0.58 * surf);
		float soak = near * smoothstep(line + 0.05 + 0.03 * surf, line - 0.05 - 0.07 * surf, above);  // (firm and dark at the water, dry again three or four steps up)
		wet = max(wet, soak * (1.0 - 0.15 * surf));
		alb *= mix(vec3(1.0), mix(vec3(0.78), vec3(0.84, 0.86, 0.90), surf), soak);
		float wrack = smoothstep(0.075, 0.0, abs(above - line - 0.10 - fine.r * 0.16)) * near;  // what the highest wave left: weed and bits
		float bits = smoothstep(0.60, 0.72, texture(noise, (at.xz + origin) * 0.9).r * 0.6 + texture(noise, (at.zx + origin.yx) * 2.3).g * 0.4 + 0.08 * wrack);
		alb = mix(alb, vec3(0.055, 0.045, 0.022), bits * wrack * 0.8);
		if (surf > 0.5 && near > 0.01) {  // two waves at a time: a thin sheet with a line of foam before it runs up fast, sinks back slowly and leaves its lace behind
			vec2 q = at.xz + origin;
			vec4 web = texture(sea_foam, q / 5.4);
			vec4 fizz = texture(sea_foam, q.yx / 2.3 + 0.3);
			float lace = web.r * 0.68 + fizz.r * 0.30 + fizz.g * 0.20;
			float when = texture(noise, q * 0.013).g * 1.1;
			float bow = (texture(noise, q * 0.12).r - 0.5) * 0.060 + (texture(noise, q * 0.37 + 0.6).g - 0.5) * 0.016;  // tongues of water, no teeth
			for (float k = 0.0; k < 1.5; k += 1.0) {
				float beat = TIME * 0.110 + when + k * 0.5;
				float age = fract(beat);
				float far = (0.06 + 0.13 * texture(noise, q * 0.040 + floor(beat) * 0.37).g) * smoothstep(0.0, 0.30, age) * (1.0 - smoothstep(0.34, 0.98, age));
				float high = above + bow;
				float in_ = smoothstep(far + 0.002, far - 0.006, high) * near;
				float behind = max(far - high, 0.0);
				float much = near * smoothstep(0.01, 0.05, far) * smoothstep(-0.003, 0.003, far - high) * max(exp(-behind * 80.0) * (1.10 - 0.50 * age), exp(-behind * 13.0) * (0.74 - 0.42 * age));
				float left = smoothstep(1.02 - much, 1.24 - much * 0.7, lace + 0.30 * much);
				alb = mix(alb, alb * vec3(0.92, 1.02, 0.90) + vec3(0.010, 0.060, 0.058), in_ * smoothstep(0.0, 0.07, behind) * 0.70);
				wet = max(wet, in_ * 0.55);
				froth = max(froth, left);
				film = max(film, in_);
			}
			alb = mix(alb, vec3(0.70, 0.74, 0.74), froth);
		}
	}
	vec2 stream = textureLod(streams, (at.xz + origin) / 256.0, 0.0).rg;
	if (stream.r > 0.05 && leaf >= 0 && leaf_is_loose(leaf)) {  // the bank of a great river: dark and firm where it has just been, darker still under its water
		float over = above - stream.g * 4.0 * level_high;
		float wander = (ragged.r - 0.5) * 0.12 + fine.r * 0.06;
		float soak = smoothstep(0.10, 0.45, stream.r) * smoothstep(0.200, 0.060, over + wander);
		float under = smoothstep(0.10, 0.45, stream.r) * smoothstep(0.035, -0.045, over + wander * 0.3);
		alb = mix(alb, vec3(dot(alb, vec3(0.30, 0.59, 0.11))) * vec3(1.10, 1.0, 0.84), 0.45 * soak);  // (wet sand is brown, not orange)
		alb *= mix(vec3(1.0), vec3(0.70, 0.69, 0.70), soak) * mix(vec3(1.0), vec3(0.62, 0.66, 0.66), under);
		wet = max(wet, soak * 0.92);
		nr.xy *= 1.0 - 0.45 * under;
	}
	float sheer = smoothstep(0.80, 0.58, wn.y + (ragged.g - 0.5) * 0.16 + fine.r * 0.10);
	vec3 px3 = dFdx(world_pos);
	vec3 py3 = dFdy(world_pos);
	if (sheer > 0.01 && leaf >= 0 && (is_turf(leaf) || leaf == EARTHEN || leaf_is_loose(leaf))) {  // the side of a step in the land: a picture seen from above would be drawn out into streaks
		vec2 side = abs(wn.xz) / max(abs(wn.x) + abs(wn.z), 1e-3);
		vec2 ux = vec2(world_pos.z + origin.y, -world_pos.y);
		vec2 uz = vec2(world_pos.x + origin.x, -world_pos.y);
		vec3 bare = vec3(0.0);
		vec4 bare_nr = vec4(0.0);
		vec3 moss = vec3(0.0);
		vec4 moss_nr = vec4(0.0);
		float up = 0.0;
		for (int i = 0; i < 2; i++) {
			vec2 u = i == 0 ? ux : uz;
			vec2 ex = i == 0 ? vec2(px3.z, -px3.y) : vec2(px3.x, -px3.y);
			vec2 ey = i == 0 ? vec2(py3.z, -py3.y) : vec2(py3.x, -py3.y);
			float part = i == 0 ? side.x : side.y;
			vec3 a;
			vec4 n;
			float h;
			blades(leaf_is_loose(leaf) ? leaf : EARTHEN, u, ex, ey, slow.x + fine.r * 0.03, blocky, a, n, h);
			bare += a * part;
			bare_nr += n * part;
			up -= h * part;
			blades(7, u, ex, ey, slow.x + fine.r * 0.03, blocky, a, n, h);
			moss += a * part;
			moss_nr += n * part;
			up += h * part;
		}
		float green = smoothstep(-0.10, 0.16, (mix(texture(noise, uz / 26.0).r, texture(noise, ux / 26.0).r, side.x) - 0.5) * 1.5 + up * 1.2 + 0.20);
		green *= float(!leaf_is_loose(leaf));
		bare = mix(bare, moss * 0.85, green);
		bare_nr = mix(bare_nr, moss_nr, green);
		alb = mix(alb, bare, sheer);
		nr = mix(nr, bare_nr, sheer);
		grassy *= 1.0 - sheer * (1.0 - green);
	}
	if (above < 0.30 && (first == BOG || first == 14 || first == 6)) {  // a swamp's bank: a strip of bare black mud between the moss and the water
		float strip = smoothstep(0.17, 0.09, above + (ragged.r - 0.5) * 0.12 + fine.g * 0.08);
		alb = mix(alb, vec3(0.040, 0.030, 0.021) * (0.7 + 0.6 * nr.a), strip * 0.88);
		wet = max(wet, strip * 0.9);
	}
	wet = clamp(max(wet, rain * 0.84), 0.0, 1.0);
	alb *= (1.0 - 0.44 * wet * (1.0 - froth)) * mix(1.0, 0.30, pool) * block;
	nr.xy = nr.xy * (1.0 - pool * 0.94) + puddle_rip;
	nr.b = mix(nr.b, 0.03, pool);
	wet = max(wet, pool);

	vec2 lean = nr.xy * detail;
	vec3 nw = normalize(wn + vec3(lean.x, 0.0, lean.y));
	if (blocky) {
		nw = normalize(wn + tilt * (1.0 - pool));
		lean = vec2(0.0);
	}
	float dim = night_of(w3_sun);
	vec3 sky = night_grey(w3_sky, dim);
	sky *= 1.0 + 0.6 * dim;  // (no shadow of the moon is black)
	if (leaf >= 0 && look[leaf].x == SAND) {  // the shade on sand is deep and brown: sand all about throws its own colour into it
		sky *= mix(vec3(0.90, 0.74, 0.70), vec3(1.0), dim);
	}
	vec3 lit = sky * (0.62 + 0.38 * nw.y) * open;
	lit += w3_sun * (0.16 * open + (1.0 - w3_live_sun) * max(dot(nw, -w3_sun_dir), 0.0) * mix(0.35, 1.0, open));
	float shady = 0.0;  // (the crowns keep part of the sun off the floor between them too)
	vec3 spot_light = vec3(0.0);  // where the sun comes through the crowns
	if (patches > 0.0 && (first == WOOD_FLOOR || leaf == WOOD_FLOOR)) {
		vec2 place = at.xz + origin;
		float groups = smoothstep(0.34, 0.62, texture(noise, place / 48.0 + 0.2).r * 0.75 + texture(drifts, place / 96.0 + TIME * 0.0011).g * 0.5 + 0.10);
		float day = smoothstep(0.30, 0.75, dot(w3_sun, vec3(0.30, 0.55, 0.15))) * (1.0 - 0.9 * rain) * (1.0 - 0.6 * cloud_shadow);
		float gaps = sun_spots(place + (fine.rg - 0.5) * 0.16, w3_sun_dir.xz / max(-w3_sun_dir.y, 0.25), w3_wind.z) * mix(0.25, 1.0, groups);
		shady = day * min(patches, 1.0);
		lit *= 1.0 - 0.15 * shady;
		spot_light = w3_sun * vec3(1.10, 1.0, 0.76) * patches * day * gaps * max(dot(nw, -w3_sun_dir), 0.15) * mix(1.0, nr.a, 0.6 * detail);
	}
	lit *= mix(1.0, nr.a, detail);
	vec2 g = (at.xz + lean * 0.7 - w3_grid_rect.xy) * w3_grid_rect.z;  // (a stone's side that leans to the lamp gets more of it)
	vec3 lamp = texture(w3_grid, g).rgb * w3_grid_rect.w * mix(1.0, nr.a, 0.7 * detail);
	lamp = mix(lamp, lamp_on_grass(lamp), clamp(grassy, 0.0, 1.0));
	alb = moon_grey(alb, lit, lamp, dim);
	lit += lamp;
	if (blocky) {
		lit *= 1.0 + dot(tilt, vec3(-0.35, 0.8, -0.35));
	}
	vec3 shine = vec3(0.0);
	if (wet > 0.01) {  // a lamp mirrored in wet ground: seen on the camera's side of it, drawn out along the view, broken by the bumps
		if (rain > 0.01) {
			// Concentrated dark-mirror liquid-gold reflections: bright lamp cores cast warm broken streaks,
			// while unlit puddle water stays deep, glossy night-indigo (never milky white!).
			vec2 pert = lean * 1.65 + puddle_rip * 3.0;
			vec2 m1 = (at.xz - vec2(0.7071) * (0.75 + ragged.r * 0.45) + pert - w3_grid_rect.xy) * w3_grid_rect.z;
			vec2 m2 = (at.xz - vec2(0.7071) * (1.75 + ragged.r * 0.70) + pert * 1.30 - w3_grid_rect.xy) * w3_grid_rect.z;
			vec2 m3 = (at.xz - vec2(0.7071) * (2.95 + ragged.g * 0.85) + pert * 1.65 - w3_grid_rect.xy) * w3_grid_rect.z;
			vec3 raw_far = (texture(w3_grid, m1).rgb * 0.46 + texture(w3_grid, m2).rgb * 0.35 + texture(w3_grid, m3).rgb * 0.19) * w3_grid_rect.w;
			// Non-linear specular curve preserves deep warm gold saturation under AgX without blowing out to beige.
			vec3 spec_lamp = pow(max(raw_far, vec3(0.0)), vec3(1.45)) * vec3(1.12, 0.96, 0.78);
			// Wet stone bevels catch crisp glancing glints on tops facing the light; puddles mirror smoothly.
			float stone_glint = smoothstep(0.28, 0.74, ragged.g * 0.35 + nr.a * 0.55 + max(dot(lean, vec2(-0.7071)), 0.0) * 0.55);
			float mirror_mask = mix(stone_glint * 0.56, 0.94, pool);
			float rip_glint = 1.0 + clamp(dot(puddle_rip, vec2(-0.7071)) * 4.8, -0.34, 0.72);
			vec3 sky_mirror = sky * mix(0.045, 0.24, pool) * open * vec3(0.82, 0.94, 1.18) * rip_glint;
			shine = (spec_lamp * mix(0.32, 0.52, pool) * rip_glint + sky_mirror) * wet * mirror_mask * (1.06 - nr.b * 0.85);
		} else {
			vec2 m = (at.xz - vec2(0.7071) * (1.1 + ragged.r) + lean * 2.2 - w3_grid_rect.xy) * w3_grid_rect.z;
			vec3 far = texture(w3_grid, m).rgb * w3_grid_rect.w;
			shine = (far * 0.30 + sky * (0.025 + 0.10 * pool) * open) * wet * max(pool, smoothstep(0.35, 0.75, ragged.g * 0.5 + nr.a * 0.45)) * (1.1 - nr.b);
		}
	}
	shine = mix(shine + sky * vec3(0.045, 0.055, 0.055) * film * open, shine * 0.2, froth);  // (the sheet mirrors the sky)
	pale = dim;
	sunny = 1.0;
	if (cloud_shadow > 0.01) {
		// Smooth, sweeping cumulus cloud shadows (fewer, larger coherent clouds + wide golden sunbreaks, zero blockiness).
		vec2 w_drift = w3_wind.xy * TIME * (0.20 + 0.10 * w3_wind.z);
		float cl = _cloud_bank(c, w_drift);
		float cl_mask = smoothstep(0.42, 0.65, cl) * cloud_shadow * (1.0 - dim * 0.75);
		sunny *= 1.0 - 0.94 * cl_mask;
		lit *= mix(vec3(1.0), vec3(0.50, 0.60, 0.78), cl_mask * 0.72);
	}
	if (relief >= 0.0 && !blocky) {  // three steps along the pictures towards the sun
		vec3 to_sun = -w3_sun_dir;
		vec2 way = to_sun.xz / max(length(to_sun.xz), 1e-3);
		float climb = to_sun.y / max(length(to_sun.xz), 1e-3) / HIGH;
		float size = look[stone].z;
		for (float s = 0.02; s < 0.085; s += 0.025) {
			float h = textureGrad(tiles, vec3((c + way * s) * size, look[stone].x), dx * size, dy * size).b;
			sunny = min(sunny, 1.0 - smoothstep(0.02, 0.22, h - relief - climb * s));
		}
		sunny = mix(1.0, sunny, detail);
	}
	if (back > 0.01) {  // the shade of a crest on what lies behind it, seen from the sun
		vec2 way = -w3_sun_dir.xz / max(length(w3_sun_dir.xz), 1e-3);
		float climb = max(-w3_sun_dir.y, 0.12) / max(length(w3_sun_dir.xz), 1e-3) * 0.36 / HIGH_DUNES;  // (lower than it stands: long shadows make the land)
		float dark = 0.0;
		for (float s = 0.14; s < 2.6; s *= 1.8) {
			dark = max(dark, dunes_at(c + way * s, dx, dy, dune_t).b - dune_high - climb * s);
		}
		dark = smoothstep(0.0, 0.10, dark * back);
		sunny *= 1.0 - 0.85 * dark;
		lit *= 1.0 - 0.22 * dark;
	}
	if (ridge.y > 0.02) {  // the shade of a dune: how far its edge stands above the sun's line through this place, and that of the dune before it
		vec2 way = w3_sun_dir.xz / max(length(w3_sun_dir.xz), 1e-3);
		float climb = max(-w3_sun_dir.y, 0.12) / max(length(w3_sun_dir.xz), 1e-3);
		float cross_ = dot(dune_run, way);
		float dark = 0.0;
		if (cross_ > 0.004) {
			float d = ridge.x > 0.0 ? ridge.x : ridge.x + 1.0;
			float run = d / cross_;
			float over = (ridge.y - dune_profile(ridge.x) * ridge.y) * level_high - run * climb;
			dark = smoothstep(-0.01, 0.07 + 0.09 * run, over) * smoothstep(0.004, 0.02, cross_);
		}
		float lee = smoothstep(0.0, 0.006, ridge.x) * smoothstep(0.24, 0.05, ridge.x) * smoothstep(0.05, 0.8, ridge.y);
		sunny *= (1.0 - dark) * (1.0 - 0.45 * lee * (1.0 - dim));
		lit *= mix(vec3(1.0), vec3(0.66, 0.60, 0.55), max(dark * 0.8, lee) * (1.0 - dim));
	}
	sunny *= shade * (1.0 - 0.58 * shady);
	ALBEDO = alb;
	ROUGHNESS = nr.b * (1.0 - 0.5 * wet);
	gloss = 0.05 + 0.22 * wet + (relief >= 0.0 ? 0.05 : 0.0);
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	vec3 hill = hill_light(normalize(wn + vec3(dune_lean.x, 0.0, dune_lean.y) * 0.8), w3_sun_dir);
	ALBEDO = alb * hill;
	EMISSION = alb * lit * hill + (alb * 1.6 + vec3(0.016, 0.014, 0.010)) * spot_light * hill + shine;
}

void light() {
	vec3 colour = night_grey(LIGHT_COLOR, pale);
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * sunny * ATTENUATION * colour / PI;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0), mix(120.0, 4.0, ROUGHNESS));
	SPECULAR_LIGHT += s * (1.0 - ROUGHNESS) * gloss * sunny * ATTENUATION * colour / PI;
}
