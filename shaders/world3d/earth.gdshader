shader_type spatial;
// The earth of a field (Crops3D): a bed that lies higher than the lawn round it, its ridges, its crumbling bank and the clods on it. All of one cell's
// shape is made here from which of its neighbours are field too, so a field costs a few numbers a cell.
// INSTANCE_CUSTOM: which neighbours are missing (8 bits), 1 = its ridges run along y, a clod's size (0: this is a cell of the bed), dice.
// The bank's line and its height are also in Crops3D (wander, BANK, RISE): change them together.
render_mode ambient_light_disabled;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2DArray tiles : repeat_enable, filter_linear_mipmap_anisotropic;  // the ground's own soil (Ground3D.TILES)
uniform sampler2DArray tiles_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec2 origin;

const float SOIL = 3.0;
const float BANK = 0.13;  // units from the border of the cells to the foot of the bank
const float SLOPE = 0.20;  // so wide is the bank
const float BASE = 0.10;  // how high the bed lies in its furrows
const float RIDGE = 0.10;  // and how much higher its ridges
const vec3 NIGHT = vec3(0.92, 1.0, 1.16);

varying vec3 at;
varying vec3 facing;
varying float crest;  // 0 in a furrow, 1 on a ridge
varying float bank;  // 0 at the foot of the bank, 1 on the bed
varying float pale;
varying flat vec2 clod;  // is it one, its dice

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

float wander(vec2 c) {
	return 0.045 * sin(c.x * 1.9 + 1.4 * sin(c.y * 1.3)) + 0.045 * sin(c.y * 2.2 + 1.2 * sin(c.x * 1.5));
}

// How far a place of the cell (0 to 1) lies inside the field, up to 0.9.
float inside(vec2 p, int gone) {
	float x = 0.9, y = 0.9, d = 0.9;
	int bit = 0;
	for (int j = -1; j < 2; j++) {
		for (int i = -1; i < 2; i++) {
			if (i == 0 && j == 0) {
				continue;
			}
			if (((gone >> bit) & 1) == 1) {
				vec2 far = vec2(i > 0 ? 1.0 - p.x : (i < 0 ? p.x : 0.0), j > 0 ? 1.0 - p.y : (j < 0 ? p.y : 0.0));
				d = min(d, length(far));
				x = j == 0 ? min(x, far.x) : x;
				y = i == 0 ? min(y, far.y) : y;
			}
			bit++;
		}
	}
	const float R = 0.45;  // its corners are round
	if (x < R && y < R) {
		d = min(d, R - length(vec2(R - x, R - y)));
	}
	return d;
}

vec3 bed(vec2 p, vec2 c, int gone, bool down) {  // height, crest, bank
	float d = inside(p, gone) - BANK - wander(c) - 0.05 * (value(c * 6.0) - 0.5);
	float s = clamp(d / SLOPE, 0.0, 1.0);
	s = 1.0 - (1.0 - s) * (1.0 - s);  // steep at its foot, round at its shoulder
	float row = ((down ? c.x : c.y) + 0.05 * (value(c * 1.3) - 0.5)) * 2.0;
	float k = 0.5 + 0.5 * cos(row * TAU);
	k = mix(0.45, k * k * (3.0 - 2.0 * k), smoothstep(0.06, 0.42, d));  // the plough was lifted before the edge
	float lumps = value(c * 5.0) * 0.55 + value(c * 11.0) * 0.45 - 0.5;
	float side = down ? min(p.x, 1.0 - p.x) : min(p.y, 1.0 - p.y);
	lumps *= smoothstep(0.0, 0.12, side);  // (the cells inside have fewer points along their ridges: no gaps between the two)
	float h = s * (BASE + RIDGE * k + 0.055 * lumps * (0.5 + 0.5 * k));
	return vec3(d <= 0.0 ? -0.05 : h - 0.02 * (1.0 - s), k, s);
}

void vertex() {
	int gone = int(INSTANCE_CUSTOM.x + 0.5);
	bool down = INSTANCE_CUSTOM.y > 0.5;
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (INSTANCE_CUSTOM.z > 0.0) {
		vec3 foot = MODEL_MATRIX[3].xyz;
		vec2 c = foot.xz + origin;
		vec3 b = bed(fract(c), c, gone, down);
		w = foot + (w - foot) * INSTANCE_CUSTOM.z + vec3(0.0, max(b.x, 0.0) + INSTANCE_CUSTOM.z * 0.25, 0.0);
		facing = normalize(mat3(MODEL_MATRIX) * NORMAL);
		crest = 0.75;
		bank = 1.0;
		clod = vec2(1.0, INSTANCE_CUSTOM.w);
	} else {
		vec2 c = w.xz + origin;
		const float STEP = 0.05;
		vec3 b = bed(VERTEX.xz, c, gone, down);
		float bx = bed(VERTEX.xz + vec2(STEP, 0.0), c + vec2(STEP, 0.0), gone, down).x;
		float bz = bed(VERTEX.xz + vec2(0.0, STEP), c + vec2(0.0, STEP), gone, down).x;
		facing = normalize(vec3(b.x - bx, STEP, b.x - bz));
		w.y += b.x;
		crest = b.y;
		bank = b.z;
		clod = vec2(0.0);
	}
	at = w;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	vec2 c = at.xz + origin;
	vec3 uv = vec3((c + clod.y * 3.0) / 8.0, SOIL);
	vec4 sh = texture(tiles, uv, -0.4);
	vec3 alb = texture(tiles_albedo, uv, -0.4).rgb * vec3(0.185, 0.166, 0.158);
	vec2 way = sh.rg * 2.0 - 1.0;
	vec3 n = normalize(facing + vec3(way.x, 0.0, way.y) * 0.85);
	float dry = value(c * 0.55) * 0.6 + value(c * 2.3) * 0.4;
	alb *= mix(vec3(0.62, 0.58, 0.56), vec3(1.22, 1.17, 1.08), clamp(crest * 0.75 + dry * 0.45 - 0.10, 0.0, 1.0));  // damp below, dry on the ridges
	float open = mix(0.42, 1.0, smoothstep(0.0, 0.75, crest)) * mix(0.55, 1.0, bank) * sh.a;
	open *= mix(1.0, 0.92 + 0.25 * clod.y, clod.x);
	float dim = 1.0 - smoothstep(0.15, 0.7, dot(w3_sun, vec3(0.333)));
	vec3 sky = mix(w3_sky, NIGHT * dot(w3_sky, vec3(0.30, 0.45, 0.25)), 0.85 * dim) * (1.0 + 3.0 * dim);  // (dark earth would be a black hole in the moonlit lawn)
	vec3 lit = sky * (0.62 + 0.38 * n.y) * open;
	lit += w3_sun * (0.16 * open + (1.0 - w3_live_sun) * max(dot(n, -w3_sun_dir), 0.0));
	vec3 lamp = texture(w3_grid, (at.xz + n.xz * 0.4 - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w * open;
	const vec3 GREY = vec3(0.30, 0.55, 0.15);
	float grey = 0.55 * dim * dot(lit, GREY) / (dot(lit, GREY) + 2.0 * dot(lamp, GREY) + 0.02);
	alb = mix(alb, dot(alb, GREY) * vec3(0.86, 1.06, 1.0), grey);
	pale = dim;
	ALBEDO = alb;
	ROUGHNESS = 0.95;
	SPECULAR = 0.1;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	EMISSION = alb * (lit + lamp);
}

void light() {
	vec3 sun = mix(LIGHT_COLOR, NIGHT * dot(LIGHT_COLOR, vec3(0.30, 0.45, 0.25)), 0.85 * pale);
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * sun / PI;
}
