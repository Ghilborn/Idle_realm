shader_type spatial;
// Everything that belongs to a set: stored light (6 channels in 2 textures) + live sun + the light grid.
// COLOR.rgb = tint, COLOR.a = layer in the shared texture library. UV = tiling, UV2 = place in the stored light.
// Pieces without stored light (walls, fences, props: bake_piece.py) use the same shader with stored = false.
// Layers 61, 62, 63 glow with fire A, B, C (flames, lit windows). Outdoors, layers 60 to 63 are glass: dark with the sky in it by day.
// Layers from 64 are the outside's own surfaces: no vertex can name them, a skin leads there (SetLibrary.outside).
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;        // sky light now, colour x strength (linear)
global uniform vec3 w3_sun;        // sun or moon now, colour x strength (linear)
global uniform vec3 w3_sun_dir;    // the way the sun's rays go (world), for pieces without stored light
global uniform vec3 w3_sky_in;     // the same three for the rooms of finished sets, whose light is stored (light.json, "inside")
global uniform vec3 w3_sun_in;
global uniform vec3 w3_sun_dir_in;
global uniform float w3_live_sun;  // 1 = a real sun with shadows is on, 0 = use the stored sun
global uniform vec4 w3_grid_rect;  // light grid: world x, z of its corner, 1 / its size in units, strength
global uniform float w3_voxel;      // voxel look: size of a voxel in units (0.04 to 0.08), 0 = off
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec4 w3_hero;       // the hero's feet (world x, y, z), w > 0 when there is one
global uniform float w3_rain;      // weather wetness outdoors (0 = dry, 1 = soaked)
global uniform vec4 w3_wind;       // wind direction, strength, gustiness (Weather3D)

uniform float sail = 0.0;          // 1 = the hero's boat under way (Boat3D): the cloth of its sail breathes in the wind
uniform vec3 wagon = vec3(0.0);    // st_wagon_full on the road (RoadFolk): how far its front and its back wheels have turned (radians), how far its shafts are lifted
uniform vec4 canopy = vec4(0.0);   // ... rgb = the colour its green canvas is dyed, a = how much of it is taken
uniform float sign_sway = 0.0;     // 1.0 on hanging shop signs so they swing rigidly from their top bar in w3_wind

uniform sampler2DArray lib_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray lib_nrm : repeat_enable, filter_linear_mipmap_anisotropic;  // normal x, y, roughness, cavity
uniform sampler2D light_a : filter_linear, repeat_disable;  // sqrt of fire A, B, C
uniform sampler2D light_b : filter_linear, repeat_disable;  // sqrt of sky, sun bounce, sun direct
uniform vec3 range_a = vec3(1.0);
uniform vec3 range_b = vec3(1.0);
uniform bool stored = true;
uniform bool probed = false;  // with stored = false: a loose thing in a room (Pieces3D), its light comes in INSTANCE_CUSTOM
uniform vec2 room = vec2(0.0);  // with stored = false: inside a room, how much of fire A and B is everywhere in it; it sees a third of the sky
uniform bool use_skin = false;
uniform int skin[64];  // layer -> the layer drawn instead: one building in plaster, stone or logs (all 64 must be set)
uniform float glow = 5.0;
uniform float kindled = 0.0;  // 1: all of this model holds painted coals (a smelter that stands alone)
const float LIT_EDGE = 5.0;    // how bright a lit window is at its rim and in its middle
const float LIT_MIDDLE = 14.0;
const float LIT_STAINED = 4.5;  // (less, or its colours burn out)
const float MOON_GREY = 0.62;
uniform float painted = 0.0;  // 1 = the owner's models outdoors: their pictures hold light and shade of their own, so the game's sun and stored openness add less (SetLibrary.painted)
uniform float rainy = 1.0;  // how much of the sky a wet face throws back: less for rough stones in the country (RockLayer) than for slates
uniform float leafy = 0.0;  // 1 = a plant (ForageLayer): the sun shines through its leaves, and rain gives them small glints instead of the sheen of a wet roof
uniform vec4 stone_hue = vec4(0.0);  // rgb = a hue as bright as grey, a = how much of its own the grey stone gives up for it: fieldstone and castles in a desert city (DesertCity)
uniform float open_wall = 0.0;  // a smooth wall of clay outside sees at least so much of the sky: the stored shade of a timber frame that is not there any more (DesertShell)
uniform bool dressed = false;  // the cut stones of a castle too (DesertCastle)
uniform float moonlit = 0.0;  // a flat roof of pale clay gives so much more of the night sky back (DesertShapes): the film would turn it black
uniform float cloth_dye = 0.0;  // 1 = this skin has market stalls, whose painted red cloth takes the colour of its corners (FrontOnly.dyed)
uniform bool all_stone = false;  // every layer is grey stone (kerbs)
uniform float detail = 1.0;  // how strongly surface bumps shape the stored light

uniform float own_fire = 0.0;  // a brazier: how high over its foot its own flame stands
instance uniform vec3 fire_a = vec3(0.0);  // hearth: colour x strength now (flicker, lit or out)
instance uniform vec3 fire_b = vec3(0.0);  // lamps and candles
instance uniform vec3 fire_c = vec3(0.0);  // anything else (forge, magic)
instance uniform vec3 awake = vec3(1.0, 1.0, 100.0);  // how brightly the windows below and above are lit, and how high over the ground the upper floor begins
instance uniform float dissolve = 0.0;     // 1 = gone (roof rows, front walls)
#include "res://shaders/world3d/see_through.gdshaderinc"
instance uniform float hole = 0.0;         // how far this house opens round the hero who stands behind it, 0 to 1
instance uniform float indoors = 0.0;      // 1 = a room of a finished set: its own stored sun instead of the live one of the street

const vec3 BAKED_SUN = vec3(0.4504, -0.7707, 0.4504);  // setkit/core.py SUN_DIR

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 CAMERA_RIGHT = vec3(0.7071068, 0.0, -0.7071068);
const vec3 CAMERA_UP = vec3(-0.3535534, 0.8660254, -0.3535534);
const vec2 SLATE = vec2(0.12, 3.2);  // how much of its blue it loses by day; how much more of the sky it gives back at night
const float HOLE = 5.0;        // units round the middle of the hero's body, on the screen

varying vec3 world_pos;
varying flat vec4 air;  // probed: the mean light, and packed in a: which level way it comes from, how one-sided it is

varying flat float foot;  // the height of the ground it stands on
varying flat float eye;   // 1 = seen by the camera, 0 = by the sun
varying vec2 pane;  // place on a flat pane, 0 to 1 each way (its four corners are four vertices in a row; which corner is first does not matter)

varying flat vec3 foot_at;
#ifdef FRONT_LARGE
varying flat vec2 plane;  // the upright plane through the middle of a piece: across x, z or both (0, 1, 2), and where, from foot_at
#endif

void vertex() {
	int corner = VERTEX_ID & 3;
	pane = vec2(float(corner == 1 || corner == 2), float(corner > 1));
	vec3 v_loc = VERTEX;
	if (sign_sway > 0.5) {
		float hang = max(-v_loc.y - 0.08, 0.0);
		if (hang > 0.0) {
			vec3 piv = MODEL_MATRIX[3].xyz;
			float seed = fract(sin(dot(piv.xz, vec2(12.9898, 78.233))) * 43758.5453);
			// Holds blown-back angle during 3-5s storm gusts while chattering/buffeting tightly on its iron rings!
			float storm_k = smoothstep(0.75, 0.96, w3_wind.z) * smoothstep(0.70, 0.95, w3_wind.w);
			float breeze_a = sin(TIME * 2.6 + seed * 6.283) * (0.05 + 0.18 * w3_wind.z) + 0.10 * w3_wind.z;
			float gust_t = mod(TIME - dot(piv.xz, w3_wind.xy) * 0.045, 6.2);
			float plateau = smoothstep(0.15, 0.85, gust_t) * (1.0 - smoothstep(4.55, 5.45, gust_t));
			float hold_k = 0.22 + 0.95 * plateau;
			float chatter = sin(TIME * 8.5 + seed * 17.1) * 0.055 + sin(TIME * 13.2 + seed * 5.3) * 0.035;
			float storm_a = hold_k * 0.52 + chatter * (0.35 + 0.75 * plateau);
			float ang = clamp(mix(breeze_a, storm_a, storm_k), -0.78, 0.78);
			float sa = sin(ang);
			float ca = cos(ang);
			vec3 w_dir_loc = normalize((inverse(MODEL_MATRIX) * vec4(w3_wind.x, 0.0, w3_wind.y, 0.0)).xyz + vec3(1e-4, 0.0, 0.0));
			v_loc += vec3(w_dir_loc.x * sa * hang, (1.0 - ca) * hang, w_dir_loc.z * sa * hang);
			VERTEX = v_loc;
		}
	}
	if (sail > 0.0) {  // (where the cloth hangs on ha_cog: tools/world3d/fine/boats.py)
		vec3 r = v_loc - vec3(0.396, 5.65, -0.065);
		float f = dot(r.xz, vec2(0.9135, -0.4067));
		float a = dot(r.xz, vec2(-0.4067, -0.9135)) / 1.62;
		float b = (-0.055 - r.y) / 2.95;
		if (f > 0.02 && f < 0.95 && b > 0.01 && b < 1.05 && abs(a) < 1.02) {
			float blow = 0.085 * sin(TIME * 1.25) + 0.050 * sin(TIME * 2.9 + a * 2.5 - b * 3.5) + 0.022 * sin(TIME * 6.1 + a * 7.0 + b * 4.0);
			float full = sin(min(b, 1.0) * 2.5) * (1.0 - a * a) * (0.6 + 0.4 * sail) * blow;
			v_loc.xz += vec2(0.9135, -0.4067) * full;
			VERTEX = v_loc;
		}
	}
	if (wagon.z < 0.0) {  // its wheels (RoadFolk.cut; their hubs: RoadFolk.HUBS)
		vec2 hub = v_loc.z > -0.6 ? (v_loc.x > 0.0 ? vec2(0.3090, -0.0797) : vec2(0.3040, -0.0855)) : (v_loc.x > 0.0 ? vec2(0.4259, -1.4146) : vec2(0.4442, -1.4080));  // (y, z)
		float a = v_loc.z > -0.6 ? wagon.x : wagon.y;
		mat2 turn = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
		v_loc.yz = hub + turn * (v_loc.yz - hub);
		NORMAL.yz = turn * NORMAL.yz;
		TANGENT.yz = turn * TANGENT.yz;
		VERTEX = v_loc;
	} else if (wagon.z > 0.0 && v_loc.z > 0.45 && v_loc.y < 0.6 && abs(v_loc.x) < 0.48) {
		v_loc.y += (v_loc.z - 0.45) * wagon.z;
		v_loc.x *= 1.0 - 0.22 * smoothstep(0.45, 1.35, v_loc.z);  // (to the loops of the harness)
		VERTEX = v_loc;
	}
	world_pos = (MODEL_MATRIX * vec4(v_loc, 1.0)).xyz;
	air = INSTANCE_CUSTOM;
	foot = probed ? 0.0 : MODEL_MATRIX[3].y;
	foot_at = MODEL_MATRIX[3].xyz;
#ifdef FRONT_LARGE
	plane = UV2;
#endif
	eye = dot(INV_VIEW_MATRIX[2].xyz, TO_CAMERA) > 0.999 ? 1.0 : 0.0;
#if defined(FRONT_IN) && !defined(FRONT_LARGE)  // what is not yet wholly before him lies on top: it must not be hidden by what is faint already
	vec2 front_at = before_him(world_pos, foot_at, w3_hero);
	vec4 to_eye = VIEW_MATRIX * vec4(world_pos, 1.0);
	to_eye.z += (1.0 - front_at.x) * front_at.y * FRONT_PULL * eye;
	POSITION = PROJECTION_MATRIX * to_eye;
#endif
}

float sway(float x) {  // -1 to 1
	float f = fract(x);
	vec2 d = fract(sin((floor(x) + vec2(0.0, 1.0)) * 12.9898) * 43758.5453);
	return mix(d.x, d.y, f * f * (3.0 - 2.0 * f)) * 2.0 - 1.0;
}

// The one small flame in the middle of a lantern as it shows on its glass: `p` from that middle, in units.
vec3 in_lantern(vec3 p, vec2 where) {
	vec2 s = vec2(dot(p, CAMERA_RIGHT) - 0.034, dot(p, CAMERA_UP));  // (a little beside the middle: there the lantern's own post stands before it)
	float t = mod(TIME, 1000.0) + fract(dot(where, vec2(0.37, 0.73))) * 40.0;
	float v = (s.y + 0.050) / (0.105 + 0.014 * sway(t * 3.1));
	float x = s.x - (sway(t * 0.9) * 0.010 + sway(t * 4.7) * 0.006) * v * v;
	vec3 c = vec3(0.80, 0.27, 0.035) * (0.16 + 1.0 * exp(-dot(s, s) * 330.0));  // amber glass, brightest round the flame
	if (v > 0.0 && v < 1.0) {
		float wide = 0.044 * pow(v + 0.03, 0.62) * pow(1.0 - v, 0.92);
		float h = sqrt(max(1.0 - x * x / (wide * wide), 0.0));
		c += mix(vec3(1.5, 0.50, 0.07), vec3(2.0, 1.5, 0.75), smoothstep(0.45, 1.05, h + 0.10 - 0.70 * smoothstep(0.35, 1.0, v))) * smoothstep(0.0, 0.5, h) * (1.0 - 0.8 * v * v);
	}
	return c;
}

void fragment() {
	float off = dissolve;
	if (hole > 0.001 && eye > 0.5) {  // only what is nearer to the camera than he is; as the crowns of trees do (leaf.gdshader)
		vec3 d = world_pos - w3_hero.xyz - vec3(0.0, 0.9, 0.0);
		if (dot(d, TO_CAMERA) > 0.35 || fract(COLOR.a * 64.0) > 0.7) {  // (the dark blocks that back a roof go with it, on his far side too: KitHouse.BACKING)
			off = max(off, 0.97 * hole * (1.0 - smoothstep(0.82, 1.0, length(vec2(dot(d, CAMERA_RIGHT), dot(d, CAMERA_UP))) / HOLE)));
		}
	}
	if (off > 0.001) {  // ordered dither: no see-through sorting needed
		const float BAYER[16] = {0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0};
		int px = int(FRAGCOORD.x) % 4;
		int py = int(FRAGCOORD.y) % 4;
		if ((BAYER[py * 4 + px] + 0.5) / 16.0 < off) {
			discard;
		}
	}
	float layer = floor(COLOR.a * 64.0);
	float coals = kindled > 0.5 || (fract(COLOR.a * 64.0) < 0.3 && layer != 62.0) ? 1.0 : 0.0;  // (KitHouse._kindle)
	if (use_skin) {
		layer = float(skin[int(layer)]);
	}
	vec2 uv = UV;
	vec2 uv2 = UV2;
	vec3 at = world_pos;
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec2 dx = dFdx(UV);
	vec2 dy = dFdy(UV);
	float block = 1.0;
	vec3 tilt = vec3(0.0);
	if (w3_voxel > 0.0) {  // every point takes the colour and light of its voxel's middle; the camera has no perspective, so this is exact
		vec3 cell = floor((world_pos - wn * w3_voxel * 0.5) / w3_voxel);
		vec3 d = (cell + 0.5) * w3_voxel - world_pos;
		d -= wn * dot(d, wn);
		vec3 px = dFdx(world_pos);
		vec3 py = dFdy(world_pos);
		float xx = dot(px, px);
		float xy = dot(px, py);
		float yy = dot(py, py);
		float det = max(xx * yy - xy * xy, 1e-12);
		float dpx = dot(d, px);
		float dpy = dot(d, py);
		vec2 k = vec2(yy * dpx - xy * dpy, xx * dpy - xy * dpx) / det;
		uv += dx * k.x + dy * k.y;
		uv2 += dFdx(UV2) * k.x + dFdy(UV2) * k.y;
		at += d;
		float rnd = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
		vec3 q = -d / (w3_voxel * 0.5);  // place on the voxel's face, -1..1
		float edge = max(abs(q.x), max(abs(q.y), abs(q.z)));
		block = (0.90 + 0.20 * rnd) * mix(1.0, 0.72, smoothstep(0.70, 0.98, edge));
		tilt = q * smoothstep(0.55, 1.0, edge) * 0.5;
	}
	vec3 alb = textureGrad(lib_albedo, vec3(uv, layer), dx, dy).rgb * block;
	vec3 paint = alb;
	alb *= mix(COLOR.rgb, sqrt(COLOR.rgb), painted);
	if (stone_hue.a > 0.0 && (all_stone || (dressed && layer == 23.0) || layer == 2.0 || layer == 3.0 || layer == 21.0 || layer == 64.0 || layer == 72.0 || layer == 73.0 || layer == 76.0 || layer == 79.0)) {
		alb = mix(alb, dot(alb, vec3(0.30, 0.55, 0.15)) * stone_hue.rgb, stone_hue.a);
	}
	if (cloth_dye > 0.5 && layer > 14.5 && layer < 15.5 && fract(COLOR.a * 64.0) > 0.65) {  // our own cloth: its colour is in its corners, only the folds are in the picture
		alb = COLOR.rgb * dot(paint, vec3(0.30, 0.55, 0.15)) * 3.4;
	} else if (cloth_dye > 0.5 && layer < 14.5 && fract(COLOR.a * 64.0) > 0.65) {  // red stripes take the dye, yellow ones turn to plain linen
		float red = 1.0 - smoothstep(0.18, 0.46, paint.g / (paint.r + 0.004));
		alb = mix(vec3(0.95, 0.80, 0.56) * max(paint.r, paint.g) * 1.15, COLOR.rgb * paint.r * 2.6, red);
	}
	if (canopy.a > 0.0) {  // (wood and iron are not greener than they are red, and the load lies lower)
		float cloth = smoothstep(0.78, 0.98, (paint.g + 0.002) / (paint.r + 0.002)) * (1.0 - smoothstep(0.72, 0.92, (paint.b + 0.002) / (paint.g + 0.002)));
		cloth *= smoothstep(1.85, 2.05, world_pos.y - foot);
		alb = mix(alb, canopy.rgb * dot(paint, vec3(0.30, 0.55, 0.15)) * 4.6, cloth * canopy.a);
	}
	if (painted > 0.0) {  // calm the picture's own contrast round a middle grey, and bring it up to the film
		alb += vec3(0.020, 0.014, 0.010) * painted;  // (what they paint black is a shady place, not a hole)
		alb *= pow((dot(alb, vec3(0.30, 0.55, 0.15)) + 0.012) / 0.17, -0.32 * painted) * mix(1.0, 1.12, painted);
	}
	vec4 nr = textureGrad(lib_nrm, vec3(uv, layer), dx, dy);
	vec3 a = texture(light_a, uv2).rgb;
	vec3 b = texture(light_b, uv2).rgb;
	a *= a * range_a;
	b *= b * range_b;
	if (open_wall > 0.0 && layer == 5.0) {
		b.r = max(b.r, open_wall);
	}
	vec3 shine = vec3(0.0);
	vec3 lit = a.r * fire_a + a.g * fire_b + a.b * fire_c;
	bool in_room = indoors > 0.5;
	bool street = !in_room && !probed && room.x + room.y == 0.0;  // outdoors
	if (in_room) {
		lit += b.r * w3_sky_in + b.g * w3_sun_in;
		if (stored) {  // the stored sun (tools/world3d/room_sun.py) tells where it gets in, the bumps of the surface what it does there
			vec3 bump = vec3(nr.rg * 2.0 - 1.0, 0.0);
			bump.z = sqrt(max(0.0, 1.0 - dot(bump.xy, bump.xy)));
			vec3 bn = normalize(mix(NORMAL, TANGENT * bump.x + BINORMAL * bump.y + NORMAL * bump.z, detail));
			vec3 to_sun = normalize((VIEW_MATRIX * vec4(-w3_sun_dir_in, 0.0)).xyz);
			float gets_in = clamp(b.b / max(dot(wn, -BAKED_SUN), 0.12), 0.0, 1.0);
			lit += gets_in * max(dot(bn, to_sun), 0.0) * w3_sun_in / mix(1.0, nr.a, detail);  // (the live sun knew nothing of the cavities)
			shine = pow(max(dot(bn, normalize(to_sun + VIEW)), 0.0), mix(120.0, 4.0, nr.b)) * (1.0 - nr.b) * gets_in * w3_sun_in;
		}
	} else {
		// without a live sun: by the angle of the wall, and only where much of the sky is seen (the stored sun stands elsewhere)
		lit += (0.15 + 0.85 * b.r) * w3_sky + (b.g + 0.02 + (1.0 - w3_live_sun) * max(dot(wn, -w3_sun_dir), 0.0) * smoothstep(0.12, 0.45, b.r)) * w3_sun;
	}
	if (!stored && probed) {
		float turn = fract(air.a) * 33.0 / 32.0 * TAU;
		lit = air.rgb * max(0.0, 0.85 + 0.3 * wn.y + floor(air.a) / 63.0 * 1.4 * dot(wn.xz, vec2(cos(turn), sin(turn))));
	} else if (!stored) {  // open sky from above, a little light back from the sunny side, the sun by its angle
		float back = street ? (0.20 - 0.01 * dot(wn.xz, normalize(w3_sun_dir.xz))) * (1.0 - 0.6 * max(wn.y, 0.0)) : 0.11 - 0.08 * dot(wn.xz, normalize(w3_sun_dir.xz));  // (a street throws much light at the walls in the shade)
		lit = w3_sky * (street ? 0.65 + 0.35 * wn.y : 0.20 + 0.13 * wn.y) + (fire_a * room.x + fire_b * room.y) * (0.8 + 0.2 * wn.y) + w3_sun * (back + 0.04 * painted + (1.0 - w3_live_sun) * max(dot(wn, -w3_sun_dir), 0.0));
	}
	lit *= mix(1.0, nr.a, detail);
	vec2 g = (at.xz + wn.xz * 0.4 - w3_grid_rect.xy) * w3_grid_rect.z;  // (walls read the grid a little in front of themselves)
	vec3 lamp = texture(w3_grid, g).rgb * w3_grid_rect.w * exp(-max(at.y - foot - 1.2, 0.0));
	lamp *= mix(1.0, (0.24 + 0.86 * max(dot(wn, vec3(-0.40, 0.78, 0.48)), 0.0)) * (0.35 + 0.75 * nr.a), 0.9 * leafy);  // (small things need form: the grid lights all their sides alike)
	if (own_fire > 0.0) {  // what holds a fire is lit by it only where it faces the flame: outside the iron stays black, and only its coals glow
		float burns_ = dot(lamp, vec3(0.30, 0.55, 0.15));
		float coal = smoothstep(0.10, 0.30, alb.r - alb.b * 1.6) * smoothstep(0.70, 0.80, at.y - foot);
		vec3 to = vec3(foot_at.x, foot + own_fire, foot_at.z) - at;
		float falls = max(dot(wn, normalize(to)), 0.0) / (0.12 + dot(to, to));
		alb = mix(dot(alb, vec3(0.30, 0.55, 0.15)) * vec3(0.30, 0.32, 0.36) + vec3(0.004), alb, coal);
		shine += coal * alb * vec3(1.7, 0.62, 0.20) * min(burns_, 1.2) * (0.5 + 0.9 * falls * 0.3) + (1.0 - coal) * alb * vec3(1.0, 0.52, 0.20) * min(burns_, 1.2) * falls * 0.9;
		lamp *= 0.05;
	}
	if (street) {  // by moonlight the eye sees little colour: grass turns blue-green, red roofs grey; lamplight keeps it
		lamp *= 1.0 - 0.75 * smoothstep(0.38, 0.52, w3_sky.g);  // (nobody sees a lamp in full daylight)
		lamp /= 1.0 + 0.35 * dot(lamp, vec3(0.30, 0.55, 0.15));  // right beside a flame wood and walls keep their colour, not pale
		const vec3 GREY = vec3(0.30, 0.55, 0.15);
		float dark = smoothstep(0.34, 0.19, w3_sky.g) * MOON_GREY;
		dark *= dot(lit, GREY) / (dot(lit, GREY) + 2.0 * dot(lamp, GREY) + 0.02);
		alb = mix(alb, dot(alb, GREY) * vec3(0.86, 1.06, 1.0), dark);
		if (layer > 17.5 && layer < 18.5 && COLOR.b > COLOR.r * 1.7) {  // slate: the one roof as dark as this. Where only the sky lights it, the film would turn it black and blue
			float low = 1.0 - smoothstep(0.24, 0.42, w3_sky.g);  // little by day, all of it from dusk to dawn
			alb = mix(alb, dot(alb, GREY) * vec3(0.92, 1.0, 1.18), mix(SLATE.x, 0.65, low));
			lit += dot(w3_sky, GREY) * vec3(1.04, 1.0, 0.94) * SLATE.y * low * (1.0 - 0.7 * smoothstep(0.05, 0.10, COLOR.r)) * max(wn.y, 0.0) * nr.a;
		}
	}
	if (moonlit > 0.0 && street) {
		lit += dot(w3_sky, vec3(0.30, 0.55, 0.15)) * vec3(0.94, 1.0, 1.10) * moonlit * (1.0 - smoothstep(0.05, 0.21, w3_sky.g)) * max(smoothstep(0.86, 0.97, wn.y), 0.7 * smoothstep(0.30, 0.60, wn.y)) * smoothstep(1.6, 2.2, at.y - foot) * nr.a;  // (roofs of tiles and domes a little less)
	}
	lit += lamp;
	if (!street && layer > 60.5 && layer < 63.5) {  // (also in the rooms of kit houses and on loose things)
		lit += (layer < 61.5 ? fire_a : (layer < 62.5 ? fire_b : fire_c)) * glow;
	} else if (street && layer > 59.5 && layer < 63.5) {
		vec3 fire = layer < 60.5 ? vec3(0.0) : (layer < 61.5 ? fire_a : (layer < 62.5 ? fire_b : fire_c));
		bool stained = layer > 61.5 && layer < 62.5 && fract(COLOR.a * 64.0) > 0.7;  // coloured glass before a lamp that burns all night, whoever sleeps (KitHouse.STAINED)
		float burns = dot(fire, vec3(0.3333)) * sqrt(at.y - foot > awake.z ? awake.y : awake.x);
		vec2 m = pane * (1.0 - pane) * 4.0;
		float middle = m.x * m.y;  // the lamp stands behind the middle of the pane
		vec3 amber = fire / max(max(fire.r, max(fire.g, fire.b)), 0.001);
		amber = amber * amber;  // (deeper than its light: a bright colour is washed out by the film)
		shine = stained ? COLOR.rgb * mix(0.12, LIT_STAINED, 1.0 - smoothstep(0.17, 0.36, w3_sky.g)) : alb * amber * burns * burns * mix(LIT_EDGE, LIT_MIDDLE, middle);
		vec3 up = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, normalize(NORMAL)), 0.0)).xyz;
		float cloud = 0.5 + 0.5 * sin(at.x * 1.7 + at.y * 2.3 - at.z * 1.3) * sin(at.y * 1.1 + (at.x + at.z) * 0.6);
		alb = vec3(0.031, 0.037, 0.058) * (layer < 60.5 ? 0.6 + 1.6 * alb.b : 1.0);
		lit = lit * 0.6 + w3_sky * vec3(0.72, 1.0, 0.92) * (0.35 + 1.5 * cloud * smoothstep(-0.7, 0.5, up.y)) * (1.0 - 0.75 * clamp(burns, 0.0, 1.0));
		nr = vec4(0.5, 0.5, 0.35, 1.0);
	}
	if (layer > 61.5 && layer < 62.5 && fract(COLOR.a * 64.0) < 0.4) {  // the glass of a wall lantern (KitHouse._glaze)
		float burns_ = min(dot(fire_b, vec3(0.3333)), 1.2);
		shine = in_lantern(cross(vec3(0.0, 1.0, 0.0), wn) * (COLOR.g - 0.5) * 0.12 + wn * 0.06 + vec3(0.0, (COLOR.r - 0.5) * 0.19, 0.0), foot_at.xz) * burns_;
		alb = vec3(0.03, 0.035, 0.05);
		lit = min(lit, vec3(0.6));  // (no glow of its own)
	}
	ALBEDO = alb;
	ROUGHNESS = nr.b;
	SPECULAR = 0.35;
	float puddle = layer > 52.5 && layer < 53.5 && wn.y > 0.9 ? 1.0 : 0.0;  // glass that lies flat is standing water (the fishmonger's floor): always wet
	if (puddle > 0.5 || (street && w3_rain > 0.001)) {  // rain-soaked roofs, eaves and damp stonework catch moonlit sky & warm lamp sheen
		float up_wet = smoothstep(0.14, 0.74, wn.y);
		float damp = max(w3_rain * (0.28 + 0.72 * up_wet), puddle * 1.4);
		float patch_w = 0.68 + 0.32 * sin(at.x * 1.35 + at.z * 0.95) * cos(at.z * 1.15 - at.y * 1.6);
		float wet_k = clamp(damp * patch_w, 0.0, 1.0);
		alb *= mix(1.0, 0.76, wet_k * (0.45 + 0.55 * up_wet));
		ROUGHNESS = mix(ROUGHNESS, 0.14, wet_k * up_wet * 0.85);
		SPECULAR = mix(SPECULAR, 0.68, wet_k * up_wet);
		vec3 bn_w = normalize(wn + vec3(nr.r - 0.5, 0.0, nr.g - 0.5) * 0.36);
		float fres = pow(1.0 - max(dot(bn_w, TO_CAMERA), 0.0), 2.6);
		// Rain-slicked slate/tile roof glints: cool silver-blue sky reflection + warm golden lamp catch
		vec3 sky_sheen = (w3_sky * 1.55 + vec3(0.025, 0.042, 0.072)) * vec3(0.84, 0.94, 1.14) * (0.18 + 0.82 * fres) * up_wet;
		vec3 lamp_sheen = lamp * vec3(1.15, 0.88, 0.58) * (0.24 + 0.62 * fres) * (0.35 + 0.65 * up_wet);
		sky_sheen *= 1.0 - leafy * (1.0 - 0.45 * smoothstep(0.55, 0.95, fres + 0.6 * (nr.r + nr.g - 1.0)));
		shine += (sky_sheen * 0.62 * rainy + lamp_sheen * 0.38) * wet_k * nr.a;
		ALBEDO = alb;
	}
	if (w3_voxel > 0.0) {
		NORMAL = normalize((VIEW_MATRIX * vec4(normalize(wn + tilt), 0.0)).xyz);
		lit *= 1.0 + dot(tilt, vec3(-0.35, 0.8, -0.35));
	} else {
		NORMAL_MAP = vec3(nr.rg, 1.0);
		NORMAL_MAP_DEPTH = detail;
	}
	if (coals > 0.5) {  // painted coals and molten metal: they glow by themselves, and patches of them brighten and die down
		float hot = smoothstep(0.17, 0.38, paint.r - paint.b * 2.5);
		vec3 q = floor(at * 14.0);
		float dice_ = fract(sin(dot(q, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
		float slow = sin(TIME * 1.9 + at.x * 2.6 + at.z * 2.1) * 0.6 + sin(TIME * 3.7 - at.x * 4.3 + at.y * 5.1 + at.z * 2.7) * 0.4;
		float quick = sin(TIME * (5.0 + 5.0 * dice_) + dice_ * 40.0);
		float strength = clamp(dot(fire_a, vec3(0.3333)), 0.3, 1.3);
		float glows = exp(1.05 * slow + 0.32 * quick);  // about 0.3 to 3: deep red when it dies down, yellow when it flares
		alb *= 1.0 - 0.97 * hot;
		shine += paint * mix(vec3(1.05, 0.26, 0.10), vec3(1.30, 0.92, 0.55), smoothstep(0.35, 1.7, glows)) * hot * strength * glows * 1.7;
	}
	EMISSION = alb * lit + shine;
#ifdef FRONT_IN
#ifdef FRONT_LARGE
	// Reckoned for each point (between the corners of a large face it would bend), and where the line of sight meets the middle of the wall:
	// all that lies behind each other is drawn nearer by the same, or the mortar would come to lie over its stones.
	vec3 across = plane.x < 0.5 ? vec3(1.0, 0.0, 0.0) : plane.x < 1.5 ? vec3(0.0, 0.0, 1.0) : vec3(0.7071068, 0.0, 0.7071068);
	vec3 middle = world_pos + TO_CAMERA * ((plane.y + dot(across, foot_at) - dot(across, world_pos)) / dot(across, TO_CAMERA));
	vec2 front_here = before_him(middle, foot_at, w3_hero);
	EMISSION -= shine * 0.85 * front_here.x * front_here.y;  // (a lit slit would hang there alone: it is so much brighter than its wall)
	EMISSION += carry(front_here);
	vec4 pulled = PROJECTION_MATRIX * vec4(VERTEX.xy, VERTEX.z + (1.0 - front_here.x) * front_here.y * FRONT_PULL, 1.0);
	DEPTH = pulled.z / pulled.w;
#else
	EMISSION += carry(before_him(world_pos, foot_at, w3_hero));
#endif
#endif
}

void light() {
	// only the live sun or moon reaches this, and only outdoors; the stored light is in EMISSION
	vec3 c = ATTENUATION * LIGHT_COLOR / PI * (1.0 - step(0.5, indoors)) * (1.0 - 0.42 * painted);
	float face = dot(NORMAL, LIGHT);
	DIFFUSE_LIGHT += (max(face, 0.0) + leafy * 0.38 * max(-face, 0.0) * vec3(1.10, 1.08, 0.72)) * c;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0), mix(120.0, 4.0, ROUGHNESS)) * (1.0 - 0.6 * leafy);
	SPECULAR_LIGHT += s * (1.0 - ROUGHNESS) * SPECULAR_AMOUNT * c;
}
