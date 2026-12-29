shader_type spatial;
// Subtle Slanted Golden Desert Sunbeam Shafts pouring down through Canyon Sky Opening (S5-14, BogOasis3D, v3).
// Soft additive volumetric dust shafts that immediately sell bright overhead desert daylight
// entering the cavernous sandstone canyon without washing out contrast!
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 sun_color : source_color = vec3(1.0, 0.88, 0.62);
uniform float intensity = 0.12;

varying vec2 v_uv;
varying vec3 world_pos;

void vertex() {
	v_uv = UV;
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// Soft cross-shaft falloff (stronger near overhead opening, gently fades into golden sand below).
	float across = sin(v_uv.x * 3.14159265);
	across = across * across;
	float along = smoothstep(0.0, 0.22, v_uv.y) * (1.0 - smoothstep(0.55, 1.0, v_uv.y));

	// Delicate drifting ray striations + sunlit dust shimmer.
	float ray = 0.55 + 0.45 * sin(v_uv.x * 19.0 + world_pos.x * 0.7 + sin(TIME * 0.25) * 0.5);
	float dust = 0.75 + 0.25 * sin(v_uv.y * 14.0 - TIME * 0.45 + v_uv.x * 9.0);

	ALBEDO = sun_color * (across * along * ray * dust * intensity);
}
