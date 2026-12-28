shader_type spatial;
// Wheel ruts and hoof prints on bare earth (VillageTracks): laid flat on it, they take light away, by day as by night.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, fog_disabled, cull_disabled;

// UV: units across from the middle, units along. COLOR.r: how deep; COLOR.gb: which way "across" points on the ground.
varying flat float towards;  // 1: the light comes from the side that "across" points away from

float hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

float value(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	towards = dot(COLOR.gb * 2.0 - 1.0, normalize(vec2(0.35, 0.94)));
}

void fragment() {
	float along = UV.y;
	float dark = 0.0;
	for (int k = 0; k < 2; k++) {  // the two wheels
		float own = float(k) * 17.0;
		float x = UV.x - (float(k) - 0.5) * 1.04 - (value(vec2(along * 0.45, own)) - 0.5) * 0.16;
		float wide = 0.075 + 0.045 * value(vec2(along * 1.3, own + 5.0));
		float rag = (value(vec2(UV.x * 26.0, along * 13.0)) - 0.5) * 0.035;
		float d = abs(x) + rag;
		float here = smoothstep(0.18, 0.55, value(vec2(along * 0.32, own + 9.0)) + 0.18);  // (worn away in places)
		float cut = 1.0 - smoothstep(wide * 0.55, wide * 1.35, d);
		float wall = clamp(-x * sign(towards) / wide, -1.0, 1.0) * abs(towards);  // the wall that turns its back on the light is the darker one
		dark = max(dark, here * cut * (0.46 + 0.26 * wall + 0.12 * value(vec2(UV.x * 40.0, along * 20.0))));
		dark = max(dark, here * 0.16 * (1.0 - smoothstep(wide, wide * 3.4, d)));  // earth pressed aside
	}
	vec2 cell = vec2(floor(UV.x / 0.26 + 0.5), floor(along / 0.46));  // the horse between them
	if (abs(cell.x) < 1.5) {
		vec2 q = vec2(UV.x - cell.x * 0.26, along - (cell.y + 0.5) * 0.46);
		float dice = hash(cell + 3.7);
		q -= (vec2(dice, hash(cell + 8.1)) - 0.5) * vec2(0.10, 0.20);
		float ring = abs(length(q * vec2(1.0, 0.86)) - 0.058);
		float shoe = (1.0 - smoothstep(0.012, 0.030, ring)) * smoothstep(-0.045, -0.015, q.y);
		dark = max(dark, shoe * step(0.42, dice) * 0.42);
	}
	ALBEDO = vec3(0.0);
	ALPHA = clamp(dark, 0.0, 0.8) * COLOR.r * (1.0 - smoothstep(0.80, 1.0, abs(UV.x)));
}
