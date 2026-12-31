shader_type spatial;
// Drops that a step throws out of the water (WakeLayer): each flies its bow and is gone where it falls back.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
uniform float now;
varying float there;
varying flat float seed;
const float FALL = 5.2;

void vertex() {  // INSTANCE_CUSTOM: how fast (x, up, z), born; COLOR.r size
	float t = mod(now - INSTANCE_CUSTOM.w + 16.0, 16.0);
	float ends = 2.0 * INSTANCE_CUSTOM.y / FALL;
	there = step(t, ends) * step(0.001, COLOR.r);
	seed = fract(INSTANCE_CUSTOM.x * 13.7 + INSTANCE_CUSTOM.z * 7.1);
	vec3 v = vec3(INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y - FALL * t, INSTANCE_CUSTOM.z);
	vec3 at = MODEL_MATRIX[3].xyz + vec3(INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y - 0.5 * FALL * t, INSTANCE_CUSTOM.z) * t;
	vec3 go = (VIEW_MATRIX * vec4(v, 0.0)).xyz;
	vec2 along = normalize(go.xy + vec2(1e-4));
	float size = COLOR.r * there;
	vec4 p = VIEW_MATRIX * vec4(at, 1.0);
	p.xy += (along * VERTEX.y * (1.0 + 0.55 * length(go.xy)) + vec2(-along.y, along.x) * VERTEX.x) * size;
	p.z += 0.15;
	VERTEX = p.xyz;
	POSITION = PROJECTION_MATRIX * p;
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(p);
	float drop = smoothstep(1.0, 0.55, r);
	float shine = smoothstep(0.55, 0.0, length(p - vec2(-0.25, -0.35)));
	ALBEDO = (vec3(0.42, 0.50, 0.52) + 0.55 * shine) * (w3_sky * 1.2 + w3_sun * 0.6);
	ALPHA = drop * (0.50 + 0.45 * shine) * there;
}
