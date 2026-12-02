shader_type canvas_item;
// Grass, tall meadow and crops: blades lean with the wind in slow gusts and part round the hero.
// The tile pixels above the foot line (v < base_v) are shifted sideways, more the higher they are;
// nothing at the foot moves. `pushers` holds the hero (strength 1) and a short trail of where they
// were (strengths fading on the CPU, GrassSway), so the blades spring back behind.
// Cost: the wind is worked out per vertex (interpolated over the tile), and the parting loop runs
// only on tiles near a pusher (`area` is the box round them, tested per vertex).
const int MAX_PUSH = 6;
uniform float cell_px = 64.0;  // texels in one atlas cell
uniform float base_v = 0.72;  // tile v where bending starts (1.0 = the whole tile bends, for the low carpet)
uniform float foot_v = 0.75;  // tile v of the ground diamond centre (where a blade stands)
uniform float h_pow = 1.5;
uniform vec4 pushers[MAX_PUSH];  // xy: world position of the feet, z: strength 0-1
uniform vec4 area = vec4(1e9, 1e9, -1e9, -1e9);  // min xy, max xy of the pushers, grown by the radius and a tile
uniform float radius = 56.0;
uniform float bend = 22.0;
uniform float squash = 0.5;
uniform float flatten = 3.0;  // px the blades are pressed down at full parting
uniform float shade = 0.1;
uniform float wind_amp = 5.0;
uniform float wind_speed = 1.7;
uniform float gust_speed = 0.45;
uniform float gust_scale = 0.006;
uniform vec2 wind_dir = vec2(1.0, 0.25);
uniform float wind_on = 1.0;
uniform float still_from = 1e9;  // carpet cells from this linear index on (the swamp turf; index = row * columns + column, the sheet is folded) do not bend: its busy texture smeared into streaks
uniform float coast_on = 0.0;  // the carpet's material only (WaterView.bind_coast): swamp carpet stops at the smooth coast rim
#include "res://shaders/coast_clip.gdshaderinc"

varying vec2 wpos;
varying vec2 wind;  // world px a full-height blade leans in the wind here
varying float near;  // > 0 near a pusher
varying float world_per_texel;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	world_per_texel = length(MODEL_MATRIX[0].xy);
	float along = dot(wpos, wind_dir);
	float gust = 0.55 + 0.45 * sin(along * gust_scale - TIME * gust_speed);
	float wave = sin(along * 0.035 - TIME * wind_speed + wpos.y * 0.02);
	wind = normalize(wind_dir) * wind_amp * wind_on * (gust * 0.75 + wave * 0.5 * gust);
	near = (wpos.x > area.x && wpos.y > area.y && wpos.x < area.z && wpos.y < area.w) ? 1.0 : 0.0;
}

void fragment() {
	vec2 texsz = vec2(textureSize(TEXTURE, 0));
	vec2 cells = UV * texsz / cell_px;
	vec2 tile = floor(cells);
	float tile_index = tile.y * floor(texsz.x / cell_px + 0.5) + tile.x;  // the sheet's cells in reading order (TerrainArt.grass_cell)
	vec2 lp = cells - tile;
	float h = clamp((base_v - lp.y) / base_v, 0.0, 1.0);
	h = pow(h, h_pow);  // the tips bend more than the middle: a smooth curve, nothing at the foot
	vec2 off = wind;
	float crush = 0.0;
	if (near > 0.0) {
		vec2 foot = wpos + vec2(0.0, (foot_v - lp.y) * world_per_texel * cell_px);  // where this blade stands
		vec2 push = vec2(0.0);
		for (int i = 0; i < MAX_PUSH; i++) {
			vec4 p = pushers[i];
			vec2 d = foot - p.xy;
			d.y *= 2.0;  // the ground is a 2:1 diamond
			float dist2 = dot(d, d);
			if (p.z > 0.001 && dist2 < radius * radius) {
				float dist = sqrt(dist2);
				float fall = 1.0 - smoothstep(0.0, radius, dist);
				float centre = smoothstep(0.0, radius * 0.15, dist);  // right under the feet: laid flat, not thrown
				vec2 dir = d / max(dist, 0.001);
				push += vec2(dir.x, dir.y * squash) * fall * fall * centre * p.z;
			}
		}
		float pl = length(push);
		push /= max(1.0, pl);  // overlapping pushers add, up to one full bend
		crush = min(pl, 1.0);
		off = off + push * bend;
		off.y += crush * flatten;  // pressed down
	}
	if (tile_index >= still_from) {
		h = 0.0;
		crush = 0.0;
	}
	vec2 uv = UV - off * h / world_per_texel / texsz;
	vec2 lo = tile * cell_px / texsz + 0.5 / texsz;
	vec2 hi = (tile + 1.0) * cell_px / texsz - 0.5 / texsz;
	vec4 c = texture(TEXTURE, clamp(uv, lo, hi));
	c.rgb *= 1.0 - shade * crush * h;  // trampled blades sit in a little shadow
	if (coast_on > 0.5 && tile_index >= still_from) {
		c.a *= coast_grass_cover(wpos);
	}
	COLOR = c;
}
