shader_type spatial;
// Tiny lights and motes, one small quad an instance, all moved here: embers, sparks, dust in the air, moths round a lamp.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
uniform int way = 0;  // 0 rise and die (embers), 1 burst (sparks), 2 drift in a box (dust), 3 circle (moths), 4 wander and wink (fireflies)
uniform vec3 room = vec3(0.5, 1.2, 0.5);  // half width, height, half depth in units
uniform float life = 2.2;
uniform float dot_size = 0.03;
uniform vec3 tone : source_color = vec3(1.0, 0.5, 0.12);
instance uniform float power = 1.0;
varying float show;

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	float age = fract(TIME / (life * (0.7 + 0.6 * r.w)) + r.x);
	vec3 at = vec3(0.0);
	show = 1.0;
	if (way == 0) {
		at = vec3((r.y - 0.5) * room.x + sin(TIME * 2.3 + r.z * 9.0) * 0.10 * age, age * room.y * (0.5 + 0.7 * r.w), (r.z - 0.5) * room.z + cos(TIME * 1.9 + r.y * 9.0) * 0.10 * age);
		show = (1.0 - age) * step(0.02, age) * (0.6 + 0.4 * sin(TIME * 17.0 + r.x * 40.0));
	} else if (way == 1) {
		float a = r.y * 6.283;
		at = vec3(cos(a) * room.x * age, room.y * (age * 1.8 - age * age * 2.2), sin(a) * room.z * age);
		show = (1.0 - age) * step(r.z, 0.7);
	} else if (way == 2) {
		at = vec3((fract(r.y + TIME * 0.011) - 0.5) * 2.0 * room.x, fract(r.x + TIME * 0.007 * (r.w - 0.3)) * room.y, (fract(r.z + TIME * 0.009) - 0.5) * 2.0 * room.z);
		at += 0.12 * vec3(sin(TIME * 0.5 + r.w * 20.0), sin(TIME * 0.4 + r.y * 20.0), cos(TIME * 0.45 + r.x * 20.0));
		show = 0.35 + 0.65 * pow(max(sin(TIME * 0.6 + r.w * 30.0), 0.0), 3.0);
	} else if (way == 4) {  // each on its own round (its place is the instance's), at its own height; dark for a while, then a flash as it swings upwards
		float t = TIME * (0.10 + 0.13 * r.w) + r.x * 90.0;
		at = vec3(sin(t * 1.7 + r.z * 6.3) + 0.6 * sin(t * 2.63 + r.y * 6.3), 0.0, cos(t * 1.31 + r.w * 6.3) + 0.6 * sin(t * 3.11 + r.x * 6.3)) * room.x;
		float beat = fract(TIME / (2.6 + 4.2 * r.y) + r.z);
		at.y = 0.12 + room.y * r.z * r.z + 0.22 * sin(t * 2.9 + r.y * 6.3) + 0.35 * smoothstep(0.0, 0.3, beat) * (1.0 - smoothstep(0.3, 1.0, beat));
		at.y = max(at.y, 0.10);
		show = (0.05 + 1.6 * smoothstep(0.0, 0.10, beat) * (1.0 - smoothstep(0.16, 0.34 + 0.2 * r.w, beat))) * (0.45 + 0.75 * r.x);
	} else {
		float a = TIME * (1.6 + r.w * 1.4) + r.x * 6.283;
		at = vec3(cos(a) * room.x * (0.5 + r.y), sin(a * 1.7 + r.z * 6.0) * room.y * 0.5, sin(a * 0.9) * room.z * (0.5 + r.z));
		show = 0.55 + 0.45 * sin(TIME * 23.0 + r.x * 9.0);
	}
	vec4 v = VIEW_MATRIX * MODEL_MATRIX * vec4(at, 1.0);
	v.xy += VERTEX.xy * dot_size * (0.6 + 0.8 * r.w);
	POSITION = PROJECTION_MATRIX * v;
	VERTEX = v.xyz;
}

void fragment() {
	float d = 1.0 - smoothstep(0.1, 0.5, length(UV - 0.5));
	ALBEDO = tone * d * show * power;
}
