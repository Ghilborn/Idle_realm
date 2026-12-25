// Light on people, monsters and movable props: six colours from the set's probes (SetProbes) or, outdoors, from the sky.
// In fragment():  EMISSION = ALBEDO * w3_cube(NORMAL, INV_VIEW_MATRIX);   with render_mode ambient_light_disabled.
instance uniform vec3 cube_0 = vec3(0.0);  // from +x
instance uniform vec3 cube_1 = vec3(0.0);  // from -x
instance uniform vec3 cube_2 = vec3(0.0);  // from above
instance uniform vec3 cube_3 = vec3(0.0);  // from below
instance uniform vec3 cube_4 = vec3(0.0);  // from +z
instance uniform vec3 cube_5 = vec3(0.0);  // from -z

vec3 w3_cube(vec3 view_normal, mat4 inv_view) {
	vec3 n = normalize((inv_view * vec4(view_normal, 0.0)).xyz);
	vec3 q = n * n;
	return q.x * (n.x > 0.0 ? cube_0 : cube_1) + q.y * (n.y > 0.0 ? cube_2 : cube_3) + q.z * (n.z > 0.0 ? cube_4 : cube_5);
}

// People only, never things: the least light a figure is drawn with, so that nobody is lost in a dark corner. What is missing up to
// `least` comes from the front and above, in the colour the place already has, a little towards the blue of the night.
vec3 w3_least(vec3 lit, vec3 view_normal, float least) {
	vec3 mean = (cube_0 + cube_1 + cube_2 + cube_3 + cube_4 + cube_5) / 6.0;
	float have = dot(mean, vec3(0.30, 0.55, 0.15));
	vec3 tone = mix(mean / max(have, 0.001), vec3(0.80, 0.98, 1.45), have > 0.001 ? 0.45 : 1.0);
	float missing = max(least - dot(lit, vec3(0.30, 0.55, 0.15)), 0.0);
	return lit + tone * missing * (0.62 + 0.38 * clamp(view_normal.y * 0.6 + view_normal.z * 0.6, 0.0, 1.0));
}
