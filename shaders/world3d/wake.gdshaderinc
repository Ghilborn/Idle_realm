// The waves and the froth round whoever wades (WakeLayer), for the sheets of water: xy how the water leans there, z how high it stands, w froth.
uniform sampler2D wake_map : filter_linear, repeat_disable;
uniform vec4 wake_rect = vec4(0.0);  // its corner (x, z), 1 / its breadth, how much of it is there (0: none)

vec4 wake(vec2 p) {
	vec2 u = (p - wake_rect.xy) * wake_rect.z;
	if (wake_rect.w <= 0.0 || u.x <= 0.0 || u.y <= 0.0 || u.x >= 1.0 || u.y >= 1.0) {
		return vec4(0.0);
	}
	vec2 e = 1.0 / vec2(textureSize(wake_map, 0));
	vec3 a = texture(wake_map, u + vec2(e.x, 0.0)).rgb;
	vec3 b = texture(wake_map, u - vec2(e.x, 0.0)).rgb;
	vec3 c = texture(wake_map, u + vec2(0.0, e.y)).rgb;
	vec3 d = texture(wake_map, u - vec2(0.0, e.y)).rgb;
	return vec4(b.r - a.r, d.r - c.r, (a.r + b.r + c.r + d.r) * 0.25, (a.b + b.b + c.b + d.b) * 0.25) * wake_rect.w;
}

// How white the froth is at a place: holes tear open in it as it grows thin. `lace`: a pattern of foam that drifts with the water, 0 to 1.
float wake_white(vec4 w, float lace) {
	return smoothstep(0.78 - w.w * 0.62, 1.02 - w.w * 0.50, lace) * smoothstep(0.03, 0.22, w.w);
}

vec2 wake_place(vec2 p) {  // for that pattern
	return (p - wake_rect.xy);
}
