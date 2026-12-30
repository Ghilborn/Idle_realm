shader_type spatial;
// World-space lit 3D AAA cinema rain streaks (Weather3D, task S4-09, v5).
// Dense layered rain curtains (fine distant veil, driving mid-ground streaks, soft glistening foreground drops)
// synchronized with sweeping long storm wind gusts (`w3_wind`).
// Clearly readable as cool silver-glass threads against dark wet roofs/cobbles, igniting spun-gold inside
// streetlamp cones and flashing electric white-blue during lightning strikes!
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_wind;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform vec3 volume_size = vec3(22.0, 11.5, 22.0);
uniform vec3 focus = vec3(0.0);
uniform float intensity = 0.0;
uniform float fall_speed = 19.0;
uniform float streak_length = 1.02;
uniform float streak_width = 0.0110;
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
		// Depth tier: 0..0.48 dense background rain veil, 0.48..0.84 crisp mid rain, 0.84..1.0 bright foreground drops.
		float is_bg = step(r.w, 0.48);
		float is_fg = step(0.84, r.w);
		v_soft = is_fg;

		float storm_k = smoothstep(0.75, 0.96, w3_wind.z) * smoothstep(0.70, 0.95, w3_wind.w);
		float gust_t = mod(TIME, 6.2);
		float plateau = smoothstep(0.15, 0.85, gust_t) * (1.0 - smoothstep(4.55, 5.45, gust_t));
		float eff_w = w3_wind.z + storm_k * 0.65 * plateau;
		float speed = fall_speed * mix(0.80, 1.32, r.w) * (0.90 + 0.22 * eff_w);
		// Sweeping long-period wind gust slant synchronized with trees, bushes, and hanging shop signs!
		vec2 gust_jit = vec2(sin(r.x * 91.3 + TIME * 1.4), cos(r.z * 73.7 + TIME * 1.1)) * (0.40 + 0.55 * w3_wind.w);
		vec2 wind_v = w3_wind.xy * (1.8 + 4.8 * eff_w) + gust_jit;
		vec3 vel = vec3(wind_v.x, -speed, wind_v.y);

		vec3 span = volume_size;
		vec3 seed_pos = vec3(r.x * span.x, r.y * span.y, r.z * span.z);
		vec3 drifted = seed_pos + vel * TIME;
		vec3 rel = mod(drifted - focus + span * 0.5, span) - span * 0.5;
		vec3 world_p = vec3(focus.x + rel.x, base_y + mod(drifted.y, span.y), focus.z + rel.z);

		float h_rel = (world_p.y - base_y) / max(span.y, 1.0);
		float h_fade = smoothstep(0.01, 0.12, h_rel) * smoothstep(0.99, 0.72, h_rel);
		float edge_d = max(abs(rel.x) / (span.x * 0.5), abs(rel.z) / (span.z * 0.5));
		float edge_fade = 1.0 - smoothstep(0.72, 1.0, edge_d);

		vec2 g_uv = (world_p.xz - w3_grid_rect.xy) * w3_grid_rect.z;
		float in_grid = step(0.0, g_uv.x) * step(g_uv.x, 1.0) * step(0.0, g_uv.y) * step(g_uv.y, 1.0);
		vec3 lamp = texture(w3_grid, clamp(g_uv, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_grid;
		float lamp_h = smoothstep(6.6, 1.4, world_p.y - base_y);
		lamp *= lamp_h;

		float glint = 0.72 + 0.28 * sin(TIME * 24.0 + r.x * 53.0 + r.z * 37.0);
		// Dramatic rolling storm rain-curtain bands sweeping across the plaza with the wind!
		float sheet_wave = 0.68 + 0.42 * (0.5 + 0.5 * sin(dot(world_p.xz, w3_wind.xy) * 0.28 - TIME * 1.9 + r.w * 1.5));
		// Crisp silver-slate specular reflection in night/storm; naturally softer translucent glass threads in daylight.
		float day_k = smoothstep(0.18, 0.85, dot(w3_sun, vec3(0.30, 0.55, 0.15)));
		vec3 sky_col = (w3_sky * mix(2.30, 0.85, day_k) + w3_sun * mix(0.55, 0.22, day_k) + vec3(0.082, 0.118, 0.175)) * vec3(0.78, 0.90, 1.15);
		float tier_bright = mix(0.62, 1.14, r.w) * (1.0 - 0.10 * is_fg);
		float lamp_luma = dot(lamp, vec3(0.30, 0.55, 0.15));
		vec3 warm_cone = lamp * vec3(1.14, 0.96, 0.74) * (2.40 + 1.30 * r.w) * (1.0 + 0.32 * smoothstep(0.08, 0.45, lamp_luma));
		v_col = (sky_col * (0.58 + 0.32 * r.w) + warm_cone) * glint * tier_bright * sheet_wave;
		v_alpha = intensity * h_fade * edge_fade * mix(0.36, 0.68, r.w) * (1.0 - 0.16 * is_bg) * mix(1.0, 0.58, day_k);

		vec4 vp = VIEW_MATRIX * vec4(world_p, 1.0);
		vec3 vv = (VIEW_MATRIX * vec4(normalize(vel), 0.0)).xyz;
		vec2 dir2 = length(vv.xy) > 0.001 ? normalize(vv.xy) : vec2(0.0, -1.0);
		vec2 perp2 = vec2(-dir2.y, dir2.x);
		float gust_len = 1.0 + 0.24 * clamp(w3_wind.z - 0.7, 0.0, 1.2);
		float len = streak_length * mix(0.62, 1.42, r.w) * (0.85 + 0.30 * intensity) * gust_len;
		float wid = streak_width * mix(0.65, 1.38, r.w);
		vp.xy += perp2 * VERTEX.x * wid + dir2 * VERTEX.y * len;
		POSITION = PROJECTION_MATRIX * vp;
		VERTEX = vp.xyz;
	}
}

void fragment() {
	float across = abs(UV.x * 2.0 - 1.0);
	float w_edge = mix(0.16, 0.44, v_soft);
	float width_mask = smoothstep(1.0, w_edge, across);
	width_mask = width_mask * width_mask;
	float along = UV.y;
	float tail_fade = smoothstep(0.0, 0.35, along) * smoothstep(1.0, 0.74, along);
	float tip_bead = exp(-pow((along - 0.78) * 4.8, 2.0)) * mix(0.62, 0.34, v_soft);
	float shape = width_mask * (tail_fade * 0.72 + tip_bead);
	ALBEDO = v_col * shape * v_alpha;
}
