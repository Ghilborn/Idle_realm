shader_type spatial;
// The swamp's glowing plants (the owner's models): their own picture, light from under the cap that runs down the stem, spots that
// shine, and a little more of it all when the hero comes near. The models are 1 unit high, their foot at 0.
render_mode ambient_light_disabled, cull_disabled, world_vertex_coords;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_hero;
global uniform vec4 w3_wind;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform sampler2D picture : source_color, filter_linear_mipmap;
uniform bool painted = false;  // small ones have their colours in their corners (COLOR, sRGB), not in a picture
uniform vec3 glow = vec3(0.1, 0.9, 0.8);
uniform vec3 paint = vec3(1.0);  // the cap in another colour, by as much as `repaint`
uniform float repaint = 0.0;
uniform float cap = 0.62;  // how high the cap begins
uniform float under = 1.0;  // light from below the cap
uniform float all = 0.0;  // light of the whole plant (small ones)
uniform float bend = 0.0;  // small plants sway and lean away from the hero
varying vec3 at;
varying float y;
varying vec3 no;
varying float wake;
varying flat float before;
float bayer(ivec2 p) {
	const float B[16] = {0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0};
	return (B[(p.y & 3) * 4 + (p.x & 3)] + 0.5) / 16.0;
}
void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	float size = length(MODEL_MATRIX[1].xyz);
	y = (VERTEX.y - foot.y) / size;
	no = NORMAL;
	vec3 p = VERTEX;
	float t = TIME * 0.9 + foot.x * 0.7 + foot.z * 0.4;
	p.xz += w3_wind.xy * w3_wind.z * y * y * (0.05 + 0.10 * bend) * (0.6 + 0.4 * sin(t));
	vec2 off = p.xz - w3_hero.xz;
	float far = max(length(off), 0.05);
	p.xz += off / far * bend * y * 0.45 * smoothstep(1.5, 0.2, far) * step(abs(p.y - w3_hero.y), 2.0);
	wake = smoothstep(5.0, 1.0, length(foot.xz - w3_hero.xz)) * 2.5 * step(0.001, w3_hero.w);
	before = step(0.0, dot(foot - w3_hero.xyz, vec3(1.0, 0.0, 1.0)));
	at = p;
	VERTEX = p;
}
void fragment() {
	if (w3_hero.w > 1.5 && before > 0.5 && !painted) {  // what stands between the hero and the camera thins out round him, as the crowns of trees do (leaf.gdshader)
		vec3 d = at - w3_hero.xyz - vec3(0.0, 0.9, 0.0);
		if (dot(d, vec3(0.6123724, 0.5, 0.6123724)) > 0.4) {
			vec2 s = vec2(dot(d, INV_VIEW_MATRIX[0].xyz), dot(d, INV_VIEW_MATRIX[1].xyz));
			float open = 1.0 - smoothstep(0.88, 1.0, length(s) / w3_hero.w);
			if (open * 0.9 > bayer(ivec2(FRAGCOORD.xy))) {
				discard;
			}
		}
	}
	vec3 alb = painted ? pow(COLOR.rgb, vec3(2.2)) * 1.25 : texture(picture, UV).rgb;
	float lum = dot(alb, vec3(0.3, 0.55, 0.15));
	float on_cap = smoothstep(cap - 0.04, cap + 0.06, y);
	alb = mix(alb, paint * (lum * 1.5 + 0.02), repaint * on_cap);
	alb *= 1.0 - 0.42 * on_cap * smoothstep(-0.2, 0.5, no.y);  // (dark on top, so the light comes from below)
	vec3 nw = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	float beat = 0.88 + 0.12 * sin(TIME * 0.8 + at.x * 0.6 + at.z * 0.9) + wake * 0.45;
	float gills = smoothstep(0.15, -0.55, no.y) * smoothstep(cap - 0.10, cap + 0.02, y);
	float stem = exp(-max(cap - y, 0.0) * 4.2) * (1.0 - on_cap) * 0.75;
	float rim = 0.6 * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.5) * on_cap * 0.20;
	float spots = smoothstep(0.42, 0.72, lum) * on_cap * 0.26;
	vec3 lit = w3_sky * (0.45 + 0.55 * max(nw.y, 0.0)) + w3_sun * 0.13;
	lit += texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w * (0.18 + 0.82 * exp(-max(at.y - 1.8, 0.0) * 0.9)) * (0.75 - 0.25 * nw.y);
	vec3 own = glow * beat * under * ((gills * 1.05 + stem) * (alb * 2.2 + 0.10) + rim * 0.5 + spots * 0.9);
	own += glow * beat * all * smoothstep(0.05, 0.35, lum) * (alb * 2.5 + 0.05) * smoothstep(0.0, 0.5, y);
	ALBEDO = alb;
	ROUGHNESS = 0.6;
	SPECULAR = 0.3;
	EMISSION = alb * lit + own;
}
void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT) * 0.8 + 0.2, 0.0) * ATTENUATION * LIGHT_COLOR / PI;
}
