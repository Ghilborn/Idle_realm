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
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2DArray lib_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray lib_nrm : repeat_enable, filter_linear_mipmap_anisotropic;  // normal x, y, roughness, cavity
uniform sampler2DArray tiles : repeat_enable, filter_linear_mipmap_anisotropic;  // tools/world3d/ground_tiles.py: facing x, z, height, openness
uniform sampler2DArray tiles_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray stones : repeat_enable, filter_nearest;  // steps to the middle of the stone, two dice
uniform sampler2D map : filter_nearest, repeat_enable;  // r: kind of ground
uniform sampler2D map_soft : filter_linear, repeat_enable;  // the same. g: openness (how much sky the place sees), b: how far inside a street, a: how ragged borders are
uniform sampler2D kerbs : filter_linear, repeat_enable;  // 512 x 512, half cells (KerbLines): r: above 0.5 on the road's side of a kerb (0.2745 a unit), g: is there one near
uniform sampler2D heights : filter_nearest, repeat_enable;  // 512 x 512: the height at every half cell, 1/255 = 1/64 level
uniform sampler2D noise : filter_linear, repeat_enable;  // r, g: ragged edges, -0.5 to 0.5 round 0.5
uniform sampler2D drifts : filter_linear, repeat_enable;  // r, g: slow drifts round 0, finer steps than 8 bits have
uniform vec2 origin;  // the cell drawn at world (0, 0), modulo PERIOD
uniform float level_high = 0.8165;  // units of one height level
uniform vec4 look[32];  // per kind: layer, layer of its patches, 1 / span, 1 / span of the patches. From PAVED on: its tile, where its stone colours begin in `hues`, 1 / span
uniform vec3 hues[64];  // 16 colours for the stones of each paving
uniform vec4 tone[32];  // per kind: tint, rank
uniform vec4 spots[32];  // per kind: tint of the patches, how much of them
uniform vec4 edge[32];  // per kind: wetness, half the width of its border, how it is laid (Ground3D.COPIES), how strongly its bumps show
uniform float rain = 0.0;  // the weather's wetness, 0 to 1
uniform float detail = 1.0;  // how strongly bumps shape the light

const float WHOLE = 1.5;  // edge.z: below it two copies lie in patches,
const float PAVED = 2.5;  // above it a tile of real stones,
const float BLADES = 3.5;  // above this one of real blades
const float HIGH = 0.12;  // units: how high 1 is in a tile of stones,
const float HIGH_BLADES = 0.30;  // and in one of blades
const float TAN = 1.2247449;  // how far the camera's line runs in x and z while it climbs one unit
const vec3 EARTH = vec3(0.070, 0.053, 0.038);

varying vec3 world_pos;
varying vec3 slope;  // the normal of the mesh
varying float sunny;  // 0 where a stone keeps the sun off its neighbour
varying float pale;  // how grey the moon is on the ground
varying float gloss;  // how much of the sun is mirrored

float high_at(ivec2 p) {
	return texelFetch(heights, p & ivec2(511), 0).r * 255.0 / 64.0 * level_high;
}

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ivec2 p = ivec2(round((w.xz + origin) * 2.0));
	float h = high_at(p);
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

// Whose ground a place is. The nine cells round it have shares (a quadratic spline: a staircase of cells becomes one smooth line).
// `lead`: by how much the first kind wins; `to`: the way in which it wins more.
void whose(vec2 p, out int first, out int second, out float lead, out vec2 to) {
	vec2 base = floor(p);
	vec2 f = p - base - 0.5;
	vec3 wx = vec3(0.5 * (0.5 - f.x) * (0.5 - f.x), 0.75 - f.x * f.x, 0.5 * (0.5 + f.x) * (0.5 + f.x));
	vec3 wz = vec3(0.5 * (0.5 - f.y) * (0.5 - f.y), 0.75 - f.y * f.y, 0.5 * (0.5 + f.y) * (0.5 + f.y));
	vec3 vx = vec3(f.x - 0.5, -2.0 * f.x, f.x + 0.5);
	vec3 vz = vec3(f.y - 0.5, -2.0 * f.y, f.y + 0.5);
	int kind[9];
	vec3 share[9];
	int n = 0;
	for (int j = 0; j < 3; j++) {
		for (int i = 0; i < 3; i++) {
			int k = int(texelFetch(map, (ivec2(base) + ivec2(i - 1, j - 1)) & ivec2(255), 0).r * 255.0 + 0.5);
			int s = 0;
			while (s < n && kind[s] != k) {
				s++;
			}
			if (s == n) {
				kind[n] = k;
				share[n] = vec3(tone[k].a, 0.0, 0.0);
				n++;
			}
			share[s] += vec3(wx[i] * wz[j], vx[i] * wz[j], wx[i] * vz[j]);
		}
	}
	vec2 kerb = texture(kerbs, (p + 0.25) / 256.0).rg;
	if (kerb.g > 0.5) {  // a kerb parts paving and loose land
		for (int s = 0; s < n; s++) {
			if ((edge[kind[s]].z > PAVED && edge[kind[s]].z < BLADES) != (kerb.r > 0.5)) {
				share[s].x -= 5.0;
			}
		}
	}
	first = kind[0];
	second = -1;
	vec3 most = share[0];
	vec3 next = vec3(-9.0, 0.0, 0.0);
	for (int s = 1; s < n; s++) {
		if (share[s].x > most.x) {
			next = most;
			second = first;
			most = share[s];
			first = kind[s];
		} else if (share[s].x > next.x) {
			next = share[s];
			second = kind[s];
		}
	}
	lead = most.x - next.x;
	to = most.yz - next.yz;
}

vec2 ragged_place(vec2 c) {  // borders wander a little; along a kerb they are straight
	return c + (texture(noise, c / 24.0).rg - 0.5) * 0.95 * texture(map_soft, c / 256.0).a;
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
	dx *= look[k].z;
	dy *= look[k].z;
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

void fragment() {
	vec3 at = world_pos;
	vec3 wn = normalize(slope);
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

	int first;
	int second;
	float lead;
	vec2 to;
	vec2 kerb = texture(kerbs, (c + 0.25) / 256.0).rg;
	bool kerbed = kerb.g > 0.5;
	whose(kerbed ? c : ragged_place(c) + fine * 0.12 * soft.z, first, second, lead, to);
	bool border = second >= 0;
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
	for (int i = 0; i < 2; i++) {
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
				if (border && !kerbed) {  // (a kerb cuts its stones)
					int b;
					vec2 y;
					whose(ragged_place(m), own, b, far, y);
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
			if (border) {
				int b;
				float x;
				vec2 y;
				vec2 root = c + vec2(TAN * h * 0.7);
				whose(kerbed ? root : ragged_place(root) + fine * (0.10 + 0.25 * soft.z), own, b, x, y);
				if (!kerbed && b == k && tone[k].a > tone[own].a && edge[own].z > BLADES && x < (h - 0.055) * 7.0 * soft.z) {
					own = k;  // its tallest tufts stand out on the lower ground beside it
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
			face = vec3(mix(0.17, 0.46, t)) * hue;
			sh.a = 0.75 + 0.25 * t;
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
		if (border && beside >= 0 && tone[beside].a > tone[leaf].a + 0.02) {
			leaf_nr.a *= 1.0 - 0.45 * smoothstep(0.30, 0.0, lead);  // in the shade of the grass
		}
		leaf_alb *= 1.0 + slow.z * 0.34 + slow.y * 0.18;
		leaf_alb *= mix(vec3(1.0), vec3(1.10, 1.0, 0.82), clamp(slow.x, -0.4, 0.6));  // here drier, there greener
		alb = mix(alb, leaf_alb, t);
		nr = mix(nr, leaf_nr, t);
		wet = mix(wet, edge[leaf].x, t);
		relief = t > 0.5 ? -1.0 : relief;
	}
	if (kerbed) {  // the stones of the kerb keep some sky off, and dirt gathers at their foot
		float near = smoothstep(0.34, 0.10, abs(kerb.r - 0.5) * 3.643);
		nr.a *= 1.0 - 0.45 * near;
		alb *= 1.0 - 0.18 * near;
	}
	// Rain: everything darkens, and water stands in the joints and the dips.
	float pool = 0.0;
	if (rain > 0.0) {
		float low_ = stone >= 0 ? 0.12 * (1.0 - nr.a) : 0.0;
		pool = smoothstep(0.0, 0.05, rain * 0.30 - 0.32 + slow.y * 0.6 + fine.r * 0.10 + low_) * step(0.001, edge[first].x);
	}
	wet = clamp(max(wet, rain * 0.75), 0.0, 1.0);
	alb *= (1.0 - 0.35 * wet) * mix(1.0, 0.55, pool) * block;
	nr.xy *= 1.0 - pool * 0.95;
	nr.b = mix(nr.b, 0.05, pool);
	wet = max(wet, pool);

	vec2 lean = nr.xy * detail;
	vec3 nw = normalize(wn + vec3(lean.x, 0.0, lean.y));
	if (blocky) {
		nw = normalize(wn + tilt * (1.0 - pool));
		lean = vec2(0.0);
	}
	// At night the eye loses colour before it loses light: ground away from the lamps is a cool grey, not blue.
	float dim = 1.0 - smoothstep(0.15, 0.7, dot(w3_sun, vec3(0.333)));
	vec3 sky = mix(w3_sky, vec3(0.92, 1.0, 1.16) * dot(w3_sky, vec3(0.30, 0.45, 0.25)), 0.85 * dim);
	vec3 lit = sky * (0.62 + 0.38 * nw.y) * open;
	lit += w3_sun * (0.16 * open + (1.0 - w3_live_sun) * max(dot(nw, -w3_sun_dir), 0.0) * mix(0.35, 1.0, open));
	lit *= mix(1.0, nr.a, detail);
	vec2 g = (at.xz + lean * 0.7 - w3_grid_rect.xy) * w3_grid_rect.z;  // (a stone's side that leans to the lamp gets more of it)
	vec3 lamp = texture(w3_grid, g).rgb * w3_grid_rect.w * mix(1.0, nr.a, 0.7 * detail);
	{  // (as set_lit does it: by moonlight grass is a grey green, lamplight keeps its colour)
		const vec3 GREY = vec3(0.30, 0.55, 0.15);
		float grey = 0.55 * dim * dot(lit, GREY) / (dot(lit, GREY) + 2.0 * dot(lamp, GREY) + 0.02);
		alb = mix(alb, dot(alb, GREY) * vec3(0.86, 1.06, 1.0), grey);
	}
	lit += lamp;
	if (blocky) {
		lit *= 1.0 + dot(tilt, vec3(-0.35, 0.8, -0.35));
	}
	vec3 shine = vec3(0.0);
	if (wet > 0.01) {  // a lamp mirrored in wet ground: seen on the camera's side of it, drawn out along the view, broken by the bumps
		vec2 m = (at.xz - vec2(0.7071) * (1.1 + ragged.r) + lean * 2.2 - w3_grid_rect.xy) * w3_grid_rect.z;
		vec3 far = texture(w3_grid, m).rgb * w3_grid_rect.w;
		shine = (far * 0.30 + sky * (0.025 + 0.10 * pool) * open) * wet * max(pool, smoothstep(0.35, 0.75, ragged.g * 0.5 + nr.a * 0.45)) * (1.1 - nr.b);
	}
	pale = 0.85 * dim;
	sunny = 1.0;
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
	ALBEDO = alb;
	ROUGHNESS = nr.b * (1.0 - 0.5 * wet);
	gloss = 0.05 + 0.22 * wet + (relief >= 0.0 ? 0.05 : 0.0);
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	EMISSION = alb * lit + shine;
}

void light() {
	vec3 colour = mix(LIGHT_COLOR, vec3(0.92, 1.0, 1.16) * dot(LIGHT_COLOR, vec3(0.30, 0.45, 0.25)), pale);
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * sunny * ATTENUATION * colour / PI;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0), mix(120.0, 4.0, ROUGHNESS));
	SPECULAR_LIGHT += s * (1.0 - ROUGHNESS) * gloss * sunny * ATTENUATION * colour / PI;
}
