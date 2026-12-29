shader_type spatial;
// World-space lit 3D cinema rain streaks (Weather3D, task S4-09, v4).
// Three natural depth tiers (fine distant drizzle, mid-ground streaks, soft foreground streaks)
// with subtle turbulent wind-angle scatter so rain feels organic, never rigid CAD lines.
// Glistens cool blue-silver in moonlit shadow and ignites warm spun-gold inside lantern pools!
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_wind;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform vec3 volume_size = vec3(13.5, 9.0, 13.5);
uniform vec3 focus = vec3(0.0);
uniform float intensity = 0.0;
uniform float fall_speed = 16.5;
uniform float streak_length = 0.72;
uniform float streak_width = 0.0080;
uniform float base_y = 0.0;

varying vec3 v_col;
varying float v_alpha;
varying float v_soft;

void vertex() {
	vec4 r = INSTANCE_CUSTOM;  // x,z = volume slot, y = fall phase, w = tier & size seed [0..1]
	if (intensity <= 0.004) {
		POSITION = vec4(2.0, 2.0, 2.0, 1.0);
		v_col = vec3(0.0);
		v_alpha = 0.0;
		v_soft = 0.0;
	} else {
		// Depth tier: 0..0.55 fine background drizzle, 0.55..0.85 mid rain, 0.85..1.0 soft foreground drops.
		float is_bg = step(r.w, 0.55);
		float is_fg = step(0.85, r.w);
		v_soft = is_fg;

		float speed = fall_speed * mix(0.78, 1.28, r.w);
		// Subtle turbulent gust jitter per streak (+/- 7% angle variance) breaks rigid parallelism.
		vec2 gust_jit = vec2(sin(r.x * 91.3 + TIME * 1.4), cos(r.z * 73.7 + TIME * 1.1)) * (0.45 + 0.55 * w3_wind.w);
		vec2 wind_v = w3_wind.xy * (1.6 + 3.6 * w3_wind.z) + gust_jit;
		vec3 vel = vec3(wind_v.x, -speed, wind_v.y);

		vec3 span = volume_size;
		vec3 seed_pos = vec3(r.x * span.x, r.y * span.y, r.z * span.z);
		vec3 drifted = seed_pos + vel * TIME;
		vec3 rel = mod(drifted - focus + span * 0.5, span) - span * 0.5;
		vec3 world_p = vec3(focus.x + rel.x, base_y + mod(drifted.y, span.y), focus.z + rel.z);

		float h_rel = (world_p.y - base_y) / max(span.y, 1.0);
		float h_fade = smoothstep(0.01, 0.14, h_rel) * smoothstep(0.99, 0.74, h_rel);
		float edge_d = max(abs(rel.x) / (span.x * 0.5), abs(rel.z) / (span.z * 0.5));
		float edge_fade = 1.0 - smoothstep(0.70, 1.0, edge_d);

		vec2 g_uv = (world_p.xz - w3_grid_rect.xy) * w3_grid_rect.z;
		float in_grid = step(0.0, g_uv.x) * step(g_uv.x, 1.0) * step(0.0, g_uv.y) * step(g_uv.y, 1.0);
		vec3 lamp = texture(w3_grid, clamp(g_uv, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_grid;
		float lamp_h = smoothstep(6.2, 1.5, world_p.y - base_y);
		lamp *= lamp_h;

		float glint = 0.66 + 0.34 * sin(TIME * 26.0 + r.x * 53.0 + r.z * 37.0);
		// Sweeping wind-driven rain sheets drifting across the street.
		float sheet_wave = 0.76 + 0.24 * sin(dot(world_p.xz, w3_wind.xy) * 0.42 - TIME * 2.4 + r.w * 2.0);
		vec3 sky_col = (w3_sky * 2.25 + w3_sun * 0.42 + vec3(0.052, 0.078, 0.122)) * vec3(0.76, 0.90, 1.15);
		float tier_bright = mix(0.56, 1.10, r.w) * (1.0 - 0.16 * is_fg);
		// Lantern cones ignite falling rain into warm spun-gold curtains.
		float lamp_luma = dot(lamp, vec3(0.30, 0.55, 0.15));
		vec3 warm_cone = lamp * vec3(1.12, 0.96, 0.76) * (2.55 + 1.35 * r.w) * (1.0 + 0.35 * smoothstep(0.08, 0.45, lamp_luma));
		v_col = (sky_col * (0.48 + 0.30 * r.w) + warm_cone) * glint * tier_bright * sheet_wave;
		v_alpha = intensity * h_fade * edge_fade * mix(0.30, 0.60, r.w) * (1.0 - 0.18 * is_bg);

		vec4 vp = VIEW_MATRIX * vec4(world_p, 1.0);
		vec3 vv = (VIEW_MATRIX * vec4(normalize(vel), 0.0)).xyz;
		vec2 dir2 = length(vv.xy) > 0.001 ? normalize(vv.xy) : vec2(0.0, -1.0);
		vec2 perp2 = vec2(-dir2.y, dir2.x);
		float len = streak_length * mix(0.55, 1.38, r.w) * (0.85 + 0.28 * intensity);
		float wid = streak_width * mix(0.58, 1.45, r.w);
		vp.xy += perp2 * VERTEX.x * wid + dir2 * VERTEX.y * len;
		POSITION = PROJECTION_MATRIX * vp;
		VERTEX = vp.xyz;
	}
}

void fragment() {
	float across = abs(UV.x * 2.0 - 1.0);
	// Foreground streaks have softer bokeh-feathered edges; distant drizzle is razor-delicate.
	float w_edge = mix(0.12, 0.42, v_soft);
	float width_mask = smoothstep(1.0, w_edge, across);
	width_mask = width_mask * width_mask;
	float along = UV.y;
	float tail_fade = smoothstep(0.0, 0.38, along) * smoothstep(1.0, 0.72, along);
	float tip_bead = exp(-pow((along - 0.78) * 5.0, 2.0)) * mix(0.55, 0.30, v_soft);
	float shape = width_mask * (tail_fade * 0.64 + tip_bead);
	ALBEDO = v_col * shape * v_alpha;
}
