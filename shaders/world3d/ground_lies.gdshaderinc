// Where which ground lies: shared by the ground (ground.gdshader) and the grass that stands on it (grass.gdshader). Ground3D fills the values.
uniform sampler2D map : filter_nearest, repeat_enable;  // r: kind of ground
uniform sampler2D map_soft : filter_linear, repeat_enable;  // the same. g: openness (how much sky the place sees), b: how far inside a street, a: how ragged borders are
uniform sampler2D kerbs : filter_linear, repeat_enable;  // 512 x 512, half cells: r: above 0.5 on the road's side of a kerb (0.2745 a unit), g: is there one near
uniform sampler2D noise : filter_linear, repeat_enable;  // r, g: ragged edges, -0.5 to 0.5 round 0.5
uniform sampler2D drifts : filter_linear, repeat_enable;  // r, g: slow drifts round 0, finer steps than 8 bits have
uniform vec2 origin;  // the cell drawn at world (0, 0), modulo PERIOD
uniform vec4 look[32];  // per kind: layer, layer of its patches, 1 / span, 1 / span of the patches. From PAVED on: its tile, where its stone colours begin in `hues`, 1 / span, the first kind that looks the same
uniform vec4 tone[32];  // per kind: tint, rank
uniform vec4 edge[32];  // per kind: wetness, half the width of its border, how it is laid (Ground3D.COPIES), how strongly its bumps show
const float PAVED = 2.5;  // above it a tile of real stones,
const float BLADES = 3.5;  // above this one of real blades
const int SETTS = 1;  // GroundBlend.COBBLE
const int BOG = 11;  // GroundBlend.SWAMP_WATER
const float TURF = 0.05;  // units: grass stands this much higher than all it borders on

// Whose ground a place is. The nine cells round it have shares (a quadratic spline: a staircase of cells becomes one smooth line).
// `lead`: by how much the first kind wins; `to`: the way in which it wins more. `dry`: how surely the place lies above the water: bog there
// is not the black bed but the land beside it, which so goes down to the water's edge.
void whose(vec2 p, vec2 kerb, float dry, out int first, out int second, out float lead, out vec2 to) {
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
			k = edge[k].z > PAVED ? int(look[k].w + 0.5) : k;  // (grass of many names is one grass: its cells stand together)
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
	if (dry > 0.0) {
		for (int s = 0; s < n; s++) {
			share[s].x -= kind[s] == BOG ? 2.0 * dry : 0.0;
		}
	}
	if (kerb.g > 0.5) {  // the kerb parts paving and loose land
		for (int s = 0; s < n; s++) {
			bool stony = edge[kind[s]].z > PAVED && edge[kind[s]].z < BLADES;
			share[s].x -= stony == (kerb.r > 0.5) ? 0.0 : 5.0;
		}
	}
	else if (kerb.g > 0.2) {  // no kerb, but the smooth line of a paved country road (Ground3D._road_sides)
		float inside = clamp((kerb.r - 0.5) * 1.3, -0.5, 0.5);
		for (int s = 0; s < n; s++) {
			float rank = tone[kind[s]].a;
			share[s].x = kind[s] == SETTS ? rank + 0.5 + inside : rank + (share[s].x - rank) * (0.6 - inside);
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

bool is_turf(int k) {
	return k >= 0 && edge[k].z > BLADES && tone[k].a > 0.07;
}

// By how much grass wins at a place (below 0: it does not grow there), and the way in which it wins more.
float grown(int first, int second, float lead, inout vec2 to) {
	if (is_turf(first)) {
		return second < 0 ? 2.0 : lead;
	}
	to = -to;
	return is_turf(second) ? -lead : -2.0;
}

vec2 ragged_place(vec2 c) {  // borders wander a little; along a kerb they are straight
	return c + (textureLod(noise, c / 24.0, 3.2).rg - 0.5) * 1.0 * texture(map_soft, c / 256.0).a;
}

const vec3 NIGHT = vec3(0.92, 1.0, 1.16);  // at night the eye loses colour before it loses light: away from the lamps a cool grey, not blue

float night_of(vec3 sun) {
	return 1.0 - smoothstep(0.15, 0.7, dot(sun, vec3(0.333)));
}

vec3 night_grey(vec3 light, float dim) {
	return mix(light, NIGHT * dot(light, vec3(0.30, 0.45, 0.25)), 0.85 * dim);
}

// As set_lit does it: by moonlight things are a grey green, lamplight keeps their colour.
vec3 moon_grey(vec3 alb, vec3 lit, vec3 lamp, float dim) {
	const vec3 GREY = vec3(0.30, 0.55, 0.15);
	float grey = 0.55 * dim * dot(lit, GREY) / (dot(lit, GREY) + 2.0 * dot(lamp, GREY) + 0.02);
	return mix(alb, dot(alb, GREY) * vec3(0.86, 1.06, 1.0), grey);
}

// Hills must read from afar: what leans to the sun is brighter and warmer than the plain, what turns away darker and cooler.
vec3 hill_light(vec3 n, vec3 sun_dir) {
	float more = clamp((dot(n, -sun_dir) + sun_dir.y) * 1.8, -0.40, 0.75);
	return vec3(1.0) + more * vec3(1.0, 0.86, 0.45);
}

// Orange light on green comes out as mustard. Grass keeps some of its own colour under a lamp (the leaves of trees do the same in
// leaf.gdshader), and right beside a flame it takes less, or it would glow.
vec3 lamp_on_grass(vec3 lamp) {
	float all = dot(lamp, vec3(0.3, 0.6, 0.1));
	return mix(lamp, vec3(all), 0.34) * vec3(0.93, 1.0, 0.95) * (1.55 / (1.0 + 0.30 * all));
}
