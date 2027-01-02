shader_type spatial;
// Trees, hedges and bushes (tools/world3d/pieces/trees_town.py): set_lit with stored = false, plus leaves cut from a picture, sun
// that shines through them, wind, and trees that go see-through before the hero.
// COLOR.a = layer: 60 a twig of modelled leaves (pictures `sprigs`, `sprigs_nrm`, leaves_town.py; COLOR = light in the crown, hue, brightness),
// 54 a petal (COLOR = its colour), 61 a tuft that faces the camera, 62 a leaf clump (picture `leaves`, COLOR.rgb is a square root), 63 the far card (pictures `cards`, `cards_nrm`),
// 55 a ribbon round a thin twig (pictures `strands`, `strands_nrm`): NORMAL is the way it runs, UV2 = half its width, whole part: how far down it is (0 to 63);
// anything else is a layer of the shared library (bark). UV2 = how far the corner flutters (units), its place in the beat;
// on the far card: how far it stands in front of the piece's foot, 1 on the second of the crossed two.
render_mode ambient_light_disabled, cull_disabled;

global uniform vec3 w3_sky;        // see set_lit.gdshader
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec4 w3_wind;       // the way it blows (world x, z; length 1), strength 0 (still) to 1 (storm), how gusty 0 to 1
global uniform vec4 w3_hero;       // the hero's feet (world x, y, z) and how far round him trees go see-through (units on the screen); 0 = off

uniform sampler2DArray lib_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray lib_nrm : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D leaves : repeat_disable, filter_linear_mipmap;
uniform sampler2D sprigs : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D sprigs_nrm : repeat_disable, filter_linear_mipmap;  // how a leaf faces, how much light it lets through, how open it lies
uniform sampler2D strands : source_color, repeat_disable, filter_linear_mipmap_anisotropic;  // layer 55: long thin twigs that hang, one to a column
uniform sampler2D strands_nrm : repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D bark : source_color, repeat_enable, filter_linear_mipmap_anisotropic;  // four barks one above the other: layer 59 oak, 58 pine, 57 birch, 53 willow
uniform sampler2D bark_nrm : repeat_enable, filter_linear_mipmap_anisotropic;  // how it faces, how open it lies
uniform sampler2D cards : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D cards_nrm : repeat_disable, filter_linear_mipmap;
uniform float autumn = 0.0;  // how many of the leaf trees have turned (0 to 1): they stand together here and there (S4-02); pines never do
uniform float blows = 1.0;  // 0 = stands still (Pieces3D.still_material: bushes, hedges, beds and climbers, until there is weather)
uniform float through = 0.30;  // how much of the sun a leaf lets through

instance uniform float dissolve = 0.0;
#include "res://shaders/world3d/see_through.gdshaderinc"

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);  // Iso3D.TILT; the camera never turns and has no perspective
const vec3 CAMERA_RIGHT = vec3(0.7071068, 0.0, -0.7071068);
const vec3 CAMERA_UP = vec3(-0.3535534, 0.8660254, -0.3535534);

#ifdef FELLED  // (FelledTrees: a tree that falls, and the stumps)
uniform vec4 stands;       // where its foot stood before it fell; w = 0: where it stands now
uniform vec2 slope;        // how the ground rises there along x and z
uniform vec3 whip;         // how far its crown lags behind (x, z of the tree), how high the tree is
uniform float withered = 0.0;  // 1 = all its leaves are gone
uniform float fronds = 0.0;  // 1 = a palm: its long leaves lie down on the ground as its trunk does
#endif

varying vec3 at;           // where the wind has it
varying vec3 rest;         // where it stands in still air: voxels stay on their leaf
varying vec3 facing;
varying flat float tone;   // one tree a little lighter than the next
varying flat float leafy;  // 1 = sun shines through
varying flat float far;    // 1 = the far card
varying flat vec3 ax;      // which way the picture's right and up go
varying flat vec3 ay;
varying flat float mass;   // a twig: how brightly its place in its cloud lies
varying flat float soft;   // 1 = a twig: its clump's light counts as much as its own tilt
varying flat vec3 foot_at; // where its foot stands
varying flat vec3 az;       // and which way the picture itself faces
varying flat float turned;  // how far this tree's leaves have turned
varying flat float eye;    // 1 = drawn for the camera, 0 = for the sun's shadow map

float tone_seed(vec3 p) {
	return fract(dot(floor(mod(p.xz, 768.0) + 0.5), vec2(0.7548777, 0.5698403)));  // (its cell: the same wherever the world's origin lies)
}

void vertex() {
	float layer = floor(COLOR.a * 64.0);
	vec3 foot = MODEL_MATRIX[3].xyz;
	float size = length(MODEL_MATRIX[0].xyz);
	mat3 turn = mat3(MODEL_MATRIX);
#ifdef FELLED
	vec3 own = VERTEX;
	if (whip.z > 0.0) {
		float up_ = clamp(own.y / whip.z, 0.0, 1.0);
		own.xz += whip.xy * up_ * up_ * own.y;
		own.y -= dot(whip.xy, whip.xy) * up_ * up_ * own.y * 0.5;
	}
	rest = (MODEL_MATRIX * vec4(own, 1.0)).xyz;
	vec3 stood = stands.w > 0.5 ? stands.xyz : foot;
	float left = 1.0 - smoothstep(0.0, 0.3, withered - 0.7 * fract(sin(dot(VERTEX, vec3(12.9898, 78.233, 37.719))) * 43758.5453));
	if (stands.w > 0.5) {  // what would go into the ground is pressed flat on it
		float ground = stands.y + dot(slope, rest.xz - stands.xz);
		bool bark_ = fronds > 0.5 || layer > 56.5 && layer < 59.5 || layer > 52.5 && layer < 53.5;
		float under = ground + 0.03 + 0.34 * fract(sin(dot(VERTEX, vec3(39.346, 11.135, 83.155))) * 43758.5453) - rest.y;
		float over_ = rest.y - ground - 0.02;  // (a bough stays round: what is under the ground comes to lie close together on it)
		float bent = over_ > 0.6 ? 0.0 : 0.10 * log(1.0 + exp(over_ / 0.10)) - over_;
		rest.y += (bark_ ? bent : max(under, 0.0)) * smoothstep(0.9, 1.6, own.y);
	}
#else
	rest = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 stood = foot;
#endif
	facing = normalize(turn * NORMAL);
	far = layer > 62.5 ? 1.0 : 0.0;
	eye = dot(INV_VIEW_MATRIX[2].xyz, TO_CAMERA) > 0.999 ? 1.0 : 0.0;
	if (far > 0.5) {  // the card shows the tree as the camera sees it, so it never turns
		rest = foot + VERTEX * size;
	}
	bool tuft = layer > 60.5 && layer < 61.5;
	bool twig = layer > 59.5 && layer < 60.5;
	bool ribbon = layer > 54.5 && layer < 55.5;
	leafy = (layer > 59.5 && far < 0.5 || ribbon) && UV2.x > 0.0 ? 1.0 : 0.0;
	tone = 0.92 + 0.16 * fract(sin(dot(stood.xz, vec2(12.9898, 78.233))) * 43758.5453);
	vec3 rel = rest - foot;
	float high = max(rel.y, 0.0);
	// (waves whose lengths divide the 768 cells by which the world's origin moves)
	vec2 wide = stood.xz * TAU / 768.0;
	float stand = sin(wide.x * 23.0 + 1.9 * sin(wide.y * 17.0)) * 0.5 + sin(wide.y * 29.0 + 1.7 * sin(wide.x * 13.0) + 2.0) * 0.5;  // -1 to 1
	turned = autumn > 0.0 ? smoothstep(0.0, 0.22, stand * 0.36 + 0.28 * tone_seed(stood) - 0.14 - (0.5 - autumn)) : 0.0;
	float tree_seed = fract(sin(dot(stood.xz, vec2(12.9898, 78.233))) * 43758.5453);
	vec2 w_dir = length(w3_wind.xy) > 0.001 ? normalize(w3_wind.xy) : vec2(0.8944, -0.4472);
	// Rigid-crown elastic tree bend:
	// - Daytime breeze stays calm & smooth (matching approved Daytime Tree Wind v2).
	// - Storm (`w3_wind.z > 0.80`) runs a traveling 6.2s gust plateau that ramps up (~0.7s),
	//   HOLDS the whole tree bent over and shaking tightly (~3.8s), then releases (~0.9s)!
	// - Uses true 2D rotation around the cross-wind axis so windward branches lift & leeward branches dip
	//   (ZERO horizontal shear or rubber-warping!).
	float storm_k = smoothstep(0.75, 0.96, w3_wind.z) * smoothstep(0.70, 0.95, w3_wind.w);
	float wave = TIME * 0.85 - dot(foot.xz, w_dir) * 0.20;
	float breeze_gust = 0.50 + 0.50 * mix(sin(TIME * 0.72 + tree_seed * TAU), sin(wave) * 0.74 + sin(wave * 2.0 + 1.2) * 0.26, w3_wind.w);
	float breeze_sway = sin(TIME * 1.38 + tree_seed * TAU) * 0.24 + sin(TIME * 0.64 + tree_seed * 4.7) * 0.14;
	float breeze_ang = w3_wind.z * (0.48 * breeze_gust + breeze_sway * (0.45 + 0.55 * w3_wind.w)) * 0.105;

	// Traveling 6.2s storm gust wave across the town (ramps up, holds bent & shaking 3.8s, releases).
	float gust_t = mod(TIME - dot(foot.xz, w_dir) * 0.045, 6.2);
	float plateau = smoothstep(0.15, 0.85, gust_t) * (1.0 - smoothstep(4.55, 5.45, gust_t));
	float hold_k = 0.22 + 0.95 * plateau;
	float buffet = sin(TIME * 8.4 + tree_seed * 19.3) * 0.022 + sin(TIME * 13.6 + tree_seed * 7.1) * 0.014 + sin(TIME * 4.5 + tree_seed * 3.7) * 0.018;
	float storm_ang = hold_k * 0.215 + buffet * (0.35 + 0.90 * plateau);

	float base_ang = mix(breeze_ang, storm_ang, storm_k);
	// Smooth elastic bend through lower trunk (0..1.75m), then rigid crown tilt above so foliage never shears or warps!
	float bend_t = smoothstep(0.0, 1.75, high);
	float angle = clamp(base_ang * bend_t, -0.28, 0.28);
	float ca = cos(angle);
	float sa = sin(angle);
	float u_along = dot(rel.xz, w_dir);
	float v_piv = max(high - 0.12, 0.0);
	float du = (u_along * ca + v_piv * sa) - u_along;
	float dv = (-u_along * sa + v_piv * ca) - v_piv;
	vec2 cross_w = vec2(-w_dir.y, w_dir.x);
	float cross_shake = sin(TIME * mix(1.05, 5.4, storm_k) + tree_seed * 9.3) * mix(0.018, 0.032, storm_k) * mix(w3_wind.z, hold_k, storm_k) * bend_t * v_piv;
	vec3 move = vec3(w_dir.x * du + cross_w.x * cross_shake, dv, w_dir.y * du + cross_w.y * cross_shake);

	// Tight crisp micro-flutter strictly on leaf sprigs/tufts (capped small so leaves stay locked onto branches!).
	float beat = TIME * (4.4 + 5.2 * (w3_wind.z + 0.65 * storm_k * plateau)) + UV2.y * TAU;
	float flutter_amp = (1.0 - far) * leafy * (tuft || twig ? min(UV2.x, 0.45) * 0.042 : min(UV2.x, 0.12) * 0.28) * (0.25 + 0.65 * (w3_wind.z + 0.55 * storm_k * plateau));
	move += flutter_amp * vec3(sin(beat + foot.x), cos(beat * 1.3 + foot.z) * 0.50, sin(beat * 0.9 + UV2.y * 12.0));
	if (ribbon) {  // hanging willow strands swing cleanly below the bending crown
		float down = floor(UV2.y) / 63.0;
		float sway = sin(TIME * 1.45 - dot(foot.xz, w_dir) * 0.45 + fract(UV2.y) * 2.5 - down * 1.4);
		move = vec3(w_dir.x * du, dv, w_dir.y * du) + vec3(w_dir.x, 0.10, w_dir.y) * w3_wind.z * down * down * (0.14 + 0.16 * sway);
	}
	move *= blows;
	at = rest + move;
	foot_at = foot;
#ifdef FELLED
	foot_at = stood;
#endif
	mass = COLOR.r;
	soft = twig || ribbon ? 1.0 : (layer > 56.5 && layer < 59.5 || layer > 52.5 && layer < 53.5 ? 2.0 : 0.0);
	ax = CAMERA_RIGHT;
	ay = CAMERA_UP;
	if (tuft) {  // four corners in one point: spread them so that the picture looks at whoever looks (the camera, or the sun for its shadow)
		float a = floor(UV2.y) / 64.0 * TAU + sin(beat) * 0.05 * (0.3 + w3_wind.z) * blows;
		vec3 right = eye > 0.5 ? CAMERA_RIGHT : INV_VIEW_MATRIX[0].xyz;
		vec3 up = eye > 0.5 ? CAMERA_UP : INV_VIEW_MATRIX[1].xyz;
		ax = cos(a) * right + sin(a) * up;
		ay = cos(a) * up - sin(a) * right;
		vec2 c = fract(UV * 4.0) * vec2(2.0, -2.0) + vec2(-1.0, 1.0);
		vec3 off = (ax * c.x + ay * c.y) * UV2.x * size;
#ifdef FELLED
		off *= left;
#endif
		rest += off;
		at += off;
		facing = normalize(facing + (ax * c.x + ay * c.y) * 0.5);
	}
	az = facing;
	if (twig) {  // it lies as it grows, but turned towards the camera so far that it is never seen from its edge; its shadow is that of the same twig
		vec3 n = facing - 2.0 * min(dot(facing, TO_CAMERA), 0.0) * TO_CAMERA;
		n = normalize(n + TO_CAMERA * 0.62);
		vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), n));
		vec3 up = cross(n, right);
		float cell = floor(UV.x * 4.0) + 4.0 * floor(UV.y * 4.0);
		float hang = cell > 10.5 ? 0.0 : 0.22;
		if (cell > 12.5 && cell < 13.5) {  // earth, flat on the ground
			n = vec3(0.0, 1.0, 0.0);
			right = normalize(turn * vec3(1.0, 0.0, 0.0));
			up = cross(n, right);
		} else if (cell > 10.5 && cell < 12.5) {  // grass stands upright, however its tree is turned
			n = TO_CAMERA;
			right = CAMERA_RIGHT;
			up = CAMERA_UP;
		}
		float a = floor(UV2.y) / 64.0 * TAU + (cell > 10.5 && cell < 13.5 ? 0.0 : sin(beat * 0.7) * 0.07 * (0.3 + w3_wind.z) * blows);
		ax = cos(a) * right + sin(a) * up;
		ay = cos(a) * up - sin(a) * right;
		az = n;
		vec2 c = fract(UV * 4.0) * vec2(2.0, -2.0) + vec2(-1.0, 1.0);
		vec3 off = (ax * c.x + ay * c.y - n * hang * max(c.y, 0.0)) * UV2.x * size;  // (the tip hangs)
#ifdef FELLED
		off *= left;
#endif
		rest += off;
		at += off;
	}
	if (ribbon) {  // it turns round its own twig to face whoever looks (the camera, or the sun for its shadow)
		vec3 run = facing;
		vec3 side = cross(run, INV_VIEW_MATRIX[2].xyz);
		float across = length(side);
		side = across > 0.02 ? normalize(side) : INV_VIEW_MATRIX[0].xyz;
		ax = side;
		ay = -run;
		az = normalize(cross(side, -run));
		at += side * (fract(UV.x * 16.0) < 0.5 ? -1.0 : 1.0) * UV2.x * size * (eye > 0.5 ? smoothstep(0.10, 0.45, across) : 1.0);  // (one that points at him who looks is no wide patch)
#ifdef FELLED
		at = mix(rest + move, at, left);
#endif
		rest = at;
		facing = normalize(vec3(at.x - foot.x, 0.35 + 0.25 * high * 0.3, at.z - foot.z));
	}
	if (far > 0.5 && eye < 0.5) {
		at -= vec3(0.7071068, 0.5773503, 0.7071068) * UV2.x * size;  // the shadow falls from the foot
	} else if (far > 0.5 && UV2.y > 0.5) {
		at = foot;  // the crossed card stands edge-on to the camera: it is there for the shadow only
	}
	VERTEX = transpose(turn) * (at - foot) / (size * size);
#ifdef FRONT_IN  // what is not yet wholly before him lies on top: it must not be hidden by what is faint already
	vec2 front_at = before_him(at, foot_at, w3_hero);
	vec4 to_eye = VIEW_MATRIX * vec4(at, 1.0);
	to_eye.z += (1.0 - front_at.x) * front_at.y * FRONT_PULL * eye;
	POSITION = PROJECTION_MATRIX * to_eye;
#endif
}

float hash(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

float ragged(vec2 p) {  // soft noise, 0 to 1
	vec2 i = floor(p);
	vec2 f = smoothstep(0.0, 1.0, p - i);
	return mix(mix(hash(i.xyx), hash((i + vec2(1.0, 0.0)).xyx), f.x), mix(hash((i + vec2(0.0, 1.0)).xyx), hash((i + vec2(1.0, 1.0)).xyx), f.x), f.y);
}

void fragment() {
	float layer = floor(COLOR.a * 64.0);
	bool ribbon = layer > 54.5 && layer < 55.5;
	bool wood = layer > 56.5 && layer < 59.5 || layer > 52.5 && layer < 53.5;
	bool twig = layer > 59.5 && layer < 60.5 || ribbon;
	bool clump = twig || layer > 60.5 && layer < 62.5;
	bool card = layer > 62.5;
	bool petal = layer > 53.5 && layer < 54.5;  // a blossom (bushes_town.py): the colour of its corners, and the sun shines through it
	if (dissolve > 0.001 && grain(ivec2(FRAGCOORD.xy)) < dissolve) {
		discard;
	}
	vec2 uv = UV;
	vec2 dx = dFdx(UV);
	vec2 dy = dFdy(UV);
	float block = 1.0;
	vec3 cube = vec3(0.0);
	if (w3_voxel > 0.0) {
		// Leaves lie at every angle, so blocks cut out of them the way set_lit does it would be slivers. Instead the screen is laid out
		// with whole blocks (the steps of the world's own block grid as this camera sees them), and each block takes the leaf at its middle.
		vec3 p = rest / w3_voxel;
		// (one layer of steps would show rows like the scales of a fish: patches of it lie a block nearer or further off)
		vec3 patch = floor(p / 3.0 + (hash(floor(p / 7.0)) - 0.5));
		p -= TO_CAMERA * ((p.x + p.y + p.z - floor(hash(patch) * 3.0)) / (TO_CAMERA.x + TO_CAMERA.y + TO_CAMERA.z));
		vec3 cell = floor(p + 1e-4);
		float level = floor(hash(patch) * 3.0);
		float left = level - (cell.x + cell.y + cell.z);  // steps still to climb: 0 to 2
		for (int i = 0; i < 3; i++) {
			vec3 way = (cell + 1.0 - p) / TO_CAMERA;
			float go = min(way.x, min(way.y, way.z));
			cube = way.y <= go ? vec3(0.0, 1.0, 0.0) : (way.x <= go ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 0.0, 1.0));
			p += TO_CAMERA * go;
			if (left < 0.5) {
				break;
			}
			left -= 1.0;
			cell += cube;
		}
		vec3 e = abs(p - cell - 0.5) * 2.0 * (1.0 - cube);
		vec3 d = (cell + 0.5) * w3_voxel - rest;
		vec2 to = vec2(dot(d, CAMERA_RIGHT), dot(d, CAMERA_UP));
		vec3 px = dFdx(rest);
		vec3 py = dFdy(rest);
		vec2 sx = vec2(dot(px, CAMERA_RIGHT), dot(px, CAMERA_UP));
		vec2 sy = vec2(dot(py, CAMERA_RIGHT), dot(py, CAMERA_UP));
		float det = sx.x * sy.y - sx.y * sy.x;
		vec2 k = abs(det) < 1e-12 ? vec2(0.0) : vec2(to.x * sy.y - to.y * sy.x, sx.x * to.y - sx.y * to.x) / det;
		uv += dx * k.x + dy * k.y;
		// (bark keeps its streaks: blocks above each other are alike)
		float own = clump || card ? hash(cell) : 0.25 * hash(cell) + 0.75 * hash(vec3(cell.x, 0.0, cell.z));
		if (!clump && !card) {
			dx *= 4.0;
			dy *= 4.0;
		}
		block = dot(cube, vec3(0.96, 1.08, 0.86)) * (0.68 + 0.64 * own) * mix(1.0, 0.88, smoothstep(0.76, 1.0, max(e.x, max(e.y, e.z))));
	}
	vec3 n = normalize(facing);
	vec3 alb;
	float picture = ribbon ? 40.0 + floor(uv.x * 16.0) : twig ? floor(uv.x * 4.0) + 4.0 * floor(uv.y * 4.0) : 0.0;
	bool low_grass = picture > 8.5 && picture < 13.5;  // what lies and grows round the foot: lit as the lawn is
	vec4 nr = vec4(0.5, 0.5, 0.75, 1.0);
	float open_leaf = 1.0;  // a modelled leaf: how much light finds it in the crown
	float glow = 1.0;  // and how much comes through it
	if (clump || card) {
		vec4 t = ribbon ? textureGrad(strands, uv, dx * 0.6, dy * 0.6) : twig ? textureGrad(sprigs, uv, dx * 0.5, dy * 0.5) : clump ? textureGrad(leaves, uv, dx, dy) : textureGrad(cards, uv, dx, dy);
		vec2 rows = ribbon ? vec2(2.0, 1.0) : vec2(1.0);  // (the picture of the strands is twice as wide as high)
		vec2 texel = vec2(max(dot(dx * rows, dx * rows), dot(dy * rows, dy * rows)), 0.0);
		float small = max(0.0, 0.5 * log2(texel.x * 1048576.0));  // a small picture of a leaf is mostly half see-through: keep the crown as full as it is near
		float there = t.a * (1.0 + 0.22 * small);
		if (clump && !twig && eye > 0.5) {  // a leaf seen from its edge is a long streak: let it go
			there *= smoothstep(uv.y > 0.5 ? 0.24 : 0.13, uv.y > 0.5 ? 0.52 : 0.38, abs(dot(normalize(cross(dFdx(rest), dFdy(rest))), TO_CAMERA)));
		}
		if (there < 0.5) {
			discard;
		}
		if (twig) {
			vec4 e = ribbon ? textureGrad(strands_nrm, uv, dx * 0.6, dy * 0.6) : textureGrad(sprigs_nrm, uv, dx * 0.5, dy * 0.5);
			vec3 m = vec3(e.rg * 2.0 - 1.0, 0.0);
			m.z = sqrt(max(1.0 - dot(m.xy, m.xy), 0.05));
			n = normalize((ax * m.x + ay * m.y) * 1.1 + az * m.z + facing * 0.5);
			alb = t.rgb * (vec3(0.62, 0.82, 1.30) + vec3(0.56, 0.20, -0.38) * COLOR.g) * COLOR.b;  // (hue: shade is cooler and bluer than the sunlit top)
			if (low_grass) {
				open_leaf = (0.32 + COLOR.r) * mix(0.45, 1.0, e.a);
			} else {  // (the owner approved this shading on 2026-12-25)
				float tree = fract(tone * 37.0) * (picture > 39.5 && picture < 44.5 ? 0.25 : picture > 13.5 ? 0.5 : 1.0);  // no two trees are quite the same green
				alb *= mix(vec3(0.86, 0.97, 1.10), vec3(1.16, 1.0, 0.86), tree);
				alb *= mix(vec3(0.60, 0.70, 0.66), vec3(1.08), smoothstep(-0.75, 0.65, normalize(facing).y));  // (the underside of each bough lies in its own shade)
				open_leaf = (0.21 + 1.22 * pow(COLOR.r, 1.4)) * mix(0.32, 1.0, e.a);
			}
			if (fract(UV2.y) < 0.12 && COLOR.r > 0.3 && !low_grass) {  // some twigs show their leaves from below: a little paler
				alb *= vec3(1.10, 1.12, 1.25);
			}
			if (picture > 39.5 && picture < 44.5) {  // (willows are greyer than the rest)
				alb = mix(dot(alb, vec3(0.30, 0.55, 0.15)) * vec3(0.80, 1.12, 0.62), alb, 0.42) * vec3(1.16, 1.36, 1.16);
			} else if (ribbon) {  // birch, pine, oak
				float grey = dot(alb, vec3(0.30, 0.55, 0.15));
				if (picture < 48.5) {
					alb = mix(grey * vec3(0.86, 1.07, 0.76), alb, 0.55) * vec3(1.42, 1.62, 1.28);
				} else if (picture < 52.5) {
					alb = mix(grey * vec3(0.80, 1.06, 0.84), alb, 0.58) * vec3(1.26, 1.36, 1.12);
				} else {
					alb = mix(grey * vec3(0.86, 1.10, 0.60), alb, 0.72) * vec3(1.32, 1.27, 1.20);
				}
				open_leaf = max(open_leaf, (picture > 52.5 ? 0.38 : 0.50) + 0.20 * COLOR.r) * mix(0.62, 1.0, e.a);  // (no leaf is ever black)
			}
			if (turned > 0.0 && !low_grass && picture > 39.5 && (picture < 48.5 || picture > 52.5)) {
				float leaf_ = clamp(turned * 1.5 - 0.5 + 0.55 * (COLOR.g - 0.5) + 0.35 * COLOR.r, 0.0, 1.0);  // (the sunny side turns first)
				float light_ = dot(alb, vec3(0.30, 0.55, 0.15));
				vec3 gold = picture > 52.5 ? mix(vec3(2.05, 0.72, 0.14), vec3(1.85, 1.05, 0.16), fract(UV2.y * 7.0)) : picture > 44.5 ? vec3(1.90, 1.32, 0.16) : vec3(1.45, 1.35, 0.34);
				alb = mix(alb, light_ * gold * 1.25, leaf_);
			}
			glow = e.b * (0.25 + 0.75 * COLOR.r);
		} else if (clump) {
			alb = COLOR.rgb * COLOR.rgb * t.b;
			n = normalize(n + (ax * (t.r * 2.0 - 1.0) + ay * (t.g * 2.0 - 1.0)) * 0.6);
		} else {
			alb = t.rgb;
			n = normalize(textureGrad(cards_nrm, uv, dx, dy).rgb * 2.0 - 1.0);
		}
	} else if (wood) {
		vec2 band = vec2(uv.x, ((layer < 53.5 ? 3.0 : 59.0 - layer) + (16.0 + 480.0 * fract(uv.y)) / 512.0) / 4.0);
		const vec2 LESS = vec2(1.0, 0.234375);
		vec3 e = textureGrad(bark_nrm, band, dx * LESS, dy * LESS).rgb;
		alb = textureGrad(bark, band, dx * LESS * (layer > 56.5 && layer < 57.5 ? 0.6 : 1.0), dy * LESS * (layer > 56.5 && layer < 57.5 ? 0.6 : 1.0)).rgb * COLOR.rgb;
		alb *= layer > 56.5 && layer < 57.5 ? mix(0.60, 1.30, smoothstep(0.10, 0.55, alb.g)) : 1.0;  // (birch: white skin, crisp marks)
		alb = layer > 57.5 && layer < 58.5 ? mix(vec3(0.190, 0.118, 0.076) * COLOR.rgb, alb, 0.55) : alb;  // (pine: plates, no net)
		nr = vec4(e.rg, 0.85, e.b);
		float low = rest.y - foot_at.y;  // height over the ground
		alb *= mix(vec3(0.50, 0.52, 0.46), vec3(1.0), smoothstep(0.0, 0.7, low + 0.25 * ragged(rest.xz * 5.0)));  // damp and dark where it goes into the ground
		n = normalize(n + ((INV_VIEW_MATRIX * vec4(TANGENT, 0.0)).xyz * (e.r * 2.0 - 1.0) + (INV_VIEW_MATRIX * vec4(BINORMAL, 0.0)).xyz * (e.g * 2.0 - 1.0)) * 1.1);
#ifdef FELLED
	} else if (layer > 50.5 && layer < 51.5) {  // the cut: its rings, darker at the heart, a rim of bark, the marks of the axe
		float round_ = length(uv);
		float wob = ragged(uv * 3.0) * 0.16 + ragged(uv * 9.0) * 0.03;
		float ring = 0.5 + 0.5 * sin((round_ + wob) * 46.0);
		ring = mix(ring, 0.5, clamp(length(dFdx(uv)) * 9.0, 0.0, 1.0));
		float marks = ragged(vec2(uv.x * 3.0, uv.y * 26.0));
		alb = mix(vec3(0.235, 0.125, 0.050), vec3(0.47, 0.305, 0.150), 0.45 * ring + 0.35 * marks + 0.20);
		alb *= mix(vec3(0.66, 0.52, 0.42), vec3(1.0), smoothstep(0.20, 0.52, round_ + wob - 0.08));
		float crack = smoothstep(0.030, 0.0, abs(uv.y * 0.9 - uv.x * 0.35 + 0.06 * sin(uv.x * 9.0))) * smoothstep(0.75, 0.2, round_);
		alb *= 1.0 - 0.55 * crack;
		alb = mix(alb, vec3(0.085, 0.060, 0.042), smoothstep(0.90, 0.97, round_ + 0.05 * ragged(uv * 14.0) - 0.02));
		nr = vec4(0.5, 0.5, 1.0, 1.0);
#endif
	} else if (petal) {
		alb = COLOR.rgb;
		nr = vec4(0.5, 0.5, 1.0, 1.0);
	} else {
		alb = textureGrad(lib_albedo, vec3(uv, layer), dx, dy).rgb;
		alb = (layer > 12.5 && layer < 13.5 ? mix(vec3(0.105, 0.075, 0.052), alb, 0.62) : alb) * COLOR.rgb;  // (bark: its cracks less black)
		nr = textureGrad(lib_nrm, vec3(uv, layer), dx, dy);
	}
	alb *= tone * block;
	if (w3_voxel > 0.0) {
		n = normalize(n + cube * 0.5);
	}
	alb *= twig ? open_leaf : 1.0;
	float thin = twig ? 0.75 * glow : petal ? 0.45 : clump ? through * leafy : (card ? through * 0.8 : 0.0);
	vec3 sky = w3_sky * (clump || card ? mix(vec3(1.0), vec3(1.16, 1.05, 0.62), smoothstep(0.15, 0.40, w3_sky.g)) : vec3(1.0));  // (light that has been through leaves is yellower than the sky)
	vec3 lit = sky * (0.62 + 0.38 * n.y) * (picture > 52.5 ? 1.65 : picture > 44.5 ? 1.40 : 1.0);  // (single twigs let the sky into the crown)
	float face = dot(n, -w3_sun_dir);
	lit += w3_sun * (0.16 + (1.0 - w3_live_sun) * (max(face, 0.0) + thin * max(-face, 0.0)));
	lit *= nr.a;
	bool leaf = clump || card;
	if (leaf && !low_grass) {  // the sky behind a crown catches its edge: by night the moon's blue
		float edge = 1.0 - clamp(dot(twig ? normalize(facing + az) : n, TO_CAMERA), 0.0, 1.0);
		lit += sky * edge * edge * (twig ? 0.12 + 0.35 * COLOR.r + 0.9 * COLOR.r * COLOR.r * smoothstep(0.34, 0.20, w3_sky.g) : 1.0) * (ribbon ? 0.35 : 1.0) * (0.9 + 2.6 * smoothstep(0.34, 0.15, w3_sky.g));
	}
	vec2 g = (at.xz + n.xz * 0.4 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec3 lamp = texture(w3_grid, g).rgb;
	if (low_grass) {
	} else if (leaf) {  // orange light on green comes out as mustard: a leaf keeps some of its own colour
		lamp = mix(lamp, vec3(dot(lamp, vec3(0.3, 0.6, 0.1))), twig ? 0.30 : 0.55) * vec3(0.80, 1.0, 1.05);
		lamp /= 1.0 + 0.35 * dot(lamp, vec3(0.30, 0.55, 0.15)) * w3_grid_rect.w;  // (flowers right beside a flame are not white)
	} else {
		lamp = mix(lamp, vec3(dot(lamp, vec3(0.3, 0.6, 0.1))), 0.35) * 0.8 * exp(-max(at.y - 0.7, 0.0) * 0.9);  // (bark is red enough by itself; under the crown it goes dark)
	}
	lit += lamp * w3_grid_rect.w * exp(-max(at.y - 1.2, 0.0) * (leaf ? 0.55 : 0.8)) * (0.85 - 0.25 * n.y);
	if (leaf) {  // by moonlight the eye sees little colour (as set_lit has it); a lamp brings the green back
		const vec3 GREY = vec3(0.30, 0.55, 0.15);
		float dark = smoothstep(0.34, 0.19, w3_sky.g) * (low_grass ? 0.26 : 0.42);
		dark *= dot(lit, GREY) / (dot(lit, GREY) + 2.0 * dot(lamp * w3_grid_rect.w, GREY) * exp(-max(at.y - 1.2, 0.0) * 0.55) + 0.02);
		alb = mix(alb, dot(alb, GREY) * vec3(0.82, 1.06, 0.70), dark) * (low_grass ? 1.0 : 1.0 - 0.75 * dark);
	}
	ALBEDO = alb;
	ROUGHNESS = twig ? 0.80 : leaf || wood || layer > 55.5 ? 1.0 : nr.b;
	SPECULAR = twig ? 0.012 * open_leaf : leaf || wood || layer > 55.5 ? 0.0 : 0.35;  // (the sun stands behind the trees: shiny leaves would turn the crowns white)
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	if (clump || card || w3_voxel > 0.0 || layer > 56.5 || wood) {
		NORMAL_MAP = vec3(0.5, 0.5, 1.0);
	} else {
		NORMAL_MAP = vec3(nr.rg, 1.0);
	}
	BACKLIGHT = vec3(thin);
	if (wood) {  // wood gets its form from the side the eye expects, whatever the hour
		lit *= 0.92 + 0.42 * dot(n, vec3(-0.45, 0.55, 0.70));
	}
	EMISSION = alb * lit;
	if (!low_grass && (layer > 56.5 || wood || layer < 13.5 && layer > 12.5)) {  // at night the inside of a crown and its wood never go blacker than the grass in its shade
		EMISSION += w3_sky * (leaf ? vec3(0.018, 0.040, 0.026) : vec3(0.030, 0.030, 0.022)) * (leaf ? 1.0 : 1.2) * (0.6 + 0.6 * nr.a) * smoothstep(0.34, 0.15, w3_sky.g);
	}
#ifdef FRONT_IN
	EMISSION += carry(before_him(at, foot_at, w3_hero));
#endif
}

void light() {
	float face = dot(NORMAL, LIGHT);
	float part = 1.0;
	if (soft == 1.0) {
		face = mix(face, 0.62, 0.55);
		part = mix(0.75, 1.0, smoothstep(0.10, 0.70, mass));  // the sun reaches the top of a cloud, not its underside
	} else if (soft == 2.0) {  // where the sun only grazes the trunk its shadow map shows its squares
		face *= smoothstep(0.10, 0.55, dot(normalize((VIEW_MATRIX * vec4(facing, 0.0)).xyz), LIGHT));
	}
	// (light that comes through is let past the crown's own shadow in part: leaves are thin)
	float open_ = max(ATTENUATION, max(far * 0.55, leafy * 0.34));  // (a flat card throws its shadow on itself)
	DIFFUSE_LIGHT += part * (max(face, 0.0) * open_ + BACKLIGHT * max(-face, 0.0) * mix(0.45, 1.0, open_) * vec3(1.15, 1.1, 0.70)) * LIGHT_COLOR / PI;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0), mix(120.0, 4.0, ROUGHNESS));
	SPECULAR_LIGHT += s * (1.0 - ROUGHNESS) * SPECULAR_AMOUNT * ATTENUATION * LIGHT_COLOR / PI;
}
