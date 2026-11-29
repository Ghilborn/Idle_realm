shader_type canvas_item;
// Grass, tall meadow and crops: blades lean with the wind in slow gusts and part round the hero.
// The tile pixels above the tile's ground diamond (v < base_v) are shifted sideways, more the
// higher they are; nothing at the foot moves. `pushers` holds the hero (strength 1) and a short trail
// of where they were (strengths fading on the CPU, GrassSway), so the blades spring back behind.
const int MAX_PUSH = 8;
uniform float cell_px = 64.0;  // texels in one atlas cell
uniform float base_v = 0.72;  // blade tops: tile v where bending starts (1.0 = the whole tile bends, for the low carpet)
uniform float foot_v = 0.75;  // tile v of the ground diamond centre (where a blade stands)
uniform float h_pow = 1.5;
uniform vec4 pushers[MAX_PUSH];  // xy: world position of the feet, z: strength 0-1
uniform float radius = 46.0;
uniform float bend = 15.0;
uniform float squash = 0.5;
uniform float shade = 0.1;
uniform float wind_amp = 2.6;
uniform float wind_speed = 1.7;
uniform float gust_speed = 0.45;
uniform float gust_scale = 0.006;
uniform vec2 wind_dir = vec2(1.0, 0.25);
uniform float wind_on = 1.0;

varying vec2 wpos;
varying float world_per_texel;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	world_per_texel = length(MODEL_MATRIX[0].xy);
}

void fragment() {
	vec2 texsz = vec2(textureSize(TEXTURE, 0));
	vec2 cells = UV * texsz / cell_px;
	vec2 tile = floor(cells);
	vec2 lp = cells - tile;
	float h = clamp((base_v - lp.y) / base_v, 0.0, 1.0);
	h = pow(h, h_pow);  // the tips bend more than the middle: a smooth curve, nothing at the foot
	vec2 off = vec2(0.0);
	float crush = 0.0;
	if (h > 0.0) {
		float wt = world_per_texel * cell_px;
		vec2 foot = wpos + vec2(0.0, (foot_v - lp.y) * wt);  // where this blade stands
		vec2 push = vec2(0.0);
		for (int i = 0; i < MAX_PUSH; i++) {
			vec4 p = pushers[i];
			if (p.z <= 0.001) {
				continue;
			}
			vec2 d = foot - p.xy;
			d.y *= 2.0;  // the ground is a 2:1 diamond
			float dist = length(d);
			float fall = 1.0 - smoothstep(0.0, radius, dist);
			vec2 dir = d / max(dist, 0.001);
			float centre = smoothstep(0.0, radius * 0.3, dist);  // right under the feet: laid flat, not thrown
			push += vec2(dir.x, dir.y * squash) * fall * fall * centre * p.z;
		}
		float pl = length(push);
		push /= max(1.0, pl);  // overlapping pushers add, up to one full bend
		crush = min(pl, 1.0);
		float along = dot(foot, wind_dir);
		float gust = 0.55 + 0.45 * sin(along * gust_scale - TIME * gust_speed);
		float wave = sin(along * 0.035 - TIME * wind_speed + foot.y * 0.02);
		vec2 w = normalize(wind_dir) * wind_amp * wind_on * (gust * 0.75 + wave * 0.5 * gust);
		off = push * bend + w;
		off.y += crush * 2.0;  // flattened a little
	}
	vec2 duv = off * h / world_per_texel / texsz;
	vec2 uv = UV - duv;
	vec2 lo = tile * cell_px / texsz + 0.5 / texsz;
	vec2 hi = (tile + 1.0) * cell_px / texsz - 0.5 / texsz;
	uv = clamp(uv, lo, hi);
	vec4 c = texture(TEXTURE, uv);
	c.rgb *= 1.0 - shade * crush * h;  // trampled blades sit in a little shadow
	COLOR = c;
}
