shader_type spatial;
// Mist over the water: a level sheet of drifting wisps that takes the colour of the lamps and mushrooms it hangs between.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sky;
global uniform vec4 w3_hero;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform sampler2D noise : filter_linear, repeat_enable;
uniform float thick = 0.5;
uniform float far = 0.0;  // another part of the noise for every sheet
uniform sampler2D heights : filter_nearest, repeat_enable;
uniform float level_high = 0.8165;
uniform vec2 origin;
varying vec3 at;

float land(vec2 c) {
	vec2 q = c * 2.0;
	ivec2 p = ivec2(floor(q));
	vec2 f = q - floor(q);
	return mix(mix(texelFetch(heights, p & ivec2(511), 0).r, texelFetch(heights, (p + ivec2(1, 0)) & ivec2(511), 0).r, f.x),
			mix(texelFetch(heights, (p + ivec2(0, 1)) & ivec2(511), 0).r, texelFetch(heights, (p + ivec2(1, 1)) & ivec2(511), 0).r, f.x), f.y) * level_high;
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec2 c = (at.xz + origin) * 0.03125 + far;
	vec2 run = vec2(1.0, -0.6) * TIME * 0.006;
	float n = texture(noise, c + run).r * 0.6 + texture(noise, c.yx * 2.3 - run * 1.7).r * 0.3 + texture(noise, c * 5.1 + run * 3.0).r * 0.1;
	float a = smoothstep(0.38, 0.72, n) * thick;
	a *= smoothstep(0.0, 0.45, at.y - land(at.xz + origin));  // (no hard line where it meets the land)
	a *= 0.35 + 0.65 * smoothstep(0.4, 2.6, length(at.xz - w3_hero.xz));  // it parts round the hero
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	ALBEDO = vec3(0.50, 0.62, 0.62) * w3_sky + lamp * 0.22;
	ALPHA = a;
}
