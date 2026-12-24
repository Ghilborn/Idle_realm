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
