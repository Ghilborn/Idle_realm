shader_type spatial;
// Leaves and chips of wood that something throws up (Scraps3D): each flies as it was thrown, comes down, lies for a while and is gone.
// The instance stands where it starts; its basis says how large it is (x) and how high over the ground it starts (y).
// INSTANCE_CUSTOM: speed along x and z, when it was born, speed upwards. COLOR: its colour, a = 0 a leaf that sails, 1 a chip that drops.
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_opaque;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_wind;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform float now;
uniform float life = 4.5;
varying vec3 tone;
varying flat float chip;

void vertex() {
	float t = mod(now - INSTANCE_CUSTOM.z + 256.0, 256.0);  // (Scraps3D.ROUND)
	chip = step(0.5, COLOR.a);
	float size = length(MODEL_MATRIX[0].xyz);
	float high = MODEL_MATRIX[1].y;
	float dice = fract(sin(dot(INSTANCE_CUSTOM.xy, vec2(12.9898, 78.233)) + INSTANCE_CUSTOM.z) * 43758.5453);
	float drag = mix(2.6 + 1.2 * dice, 0.7, chip);
	float went = (1.0 - exp(-drag * t)) / drag;
	float up = mix(INSTANCE_CUSTOM.w * went - (0.75 + 0.5 * dice) * t * t / (t + 0.5), INSTANCE_CUSTOM.w * t - 4.9 * t * t, chip);
	float air = smoothstep(0.0, 0.12, high + up);  // 0 = it lies
	// (a chip stops where it comes down)
	float land = (INSTANCE_CUSTOM.w + sqrt(max(INSTANCE_CUSTOM.w * INSTANCE_CUSTOM.w + 19.6 * high, 0.0))) / 9.8;
	went = mix(went, (1.0 - exp(-drag * min(t, land))) / drag, chip);
	vec3 at = MODEL_MATRIX[3].xyz + vec3(INSTANCE_CUSTOM.x, 0.0, INSTANCE_CUSTOM.y) * went;
	float swing = t * (4.0 + 3.0 * dice) + dice * 40.0;
	at.xz += (1.0 - chip) * air * (vec2(sin(swing), cos(swing * 0.8)) * 0.12 * min(t, 1.0) + w3_wind.xy * w3_wind.z * t * 0.35);
	at.y += max(up, -high + 0.025 + 0.012 * dice);
	float turn = dice * 6.283 + swing * mix(0.5, 2.4, chip) * air;
	float over = air * sin(swing * 1.3) * mix(1.2, 2.6, chip) + (1.0 - air) * (dice - 0.5) * 0.5;
	vec3 u = vec3(cos(turn) * cos(over), sin(over), sin(turn) * cos(over));
	vec3 v = vec3(-sin(turn), 0.20 * air, cos(turn));
	size *= step(t, life) * smoothstep(0.0, 0.04, t) * (1.0 - smoothstep(life * 0.80, life * (0.86 + 0.14 * dice), t));
	VERTEX = (inverse(MODEL_MATRIX) * vec4(at + (u * VERTEX.x * 0.62 + v * VERTEX.y) * size, 1.0)).xyz;
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	tone = COLOR.rgb * (w3_sky * 0.95 + w3_sun * (0.22 + 0.45 * abs(u.x * 0.3 + v.y + cos(over) * 0.5)) + lamp * 0.7);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	if (chip < 0.5) {
		if (abs(p.x) > (1.0 - p.y * p.y) * (0.80 - 0.25 * p.y)) {
			discard;
		}
		ALBEDO = tone * (abs(p.x) < 0.10 ? 1.25 : 0.95 + 0.12 * sign(p.x));
	} else {
		if (abs(p.x) > 0.55 + 0.35 * p.y) {
			discard;
		}
		ALBEDO = tone * (0.88 + 0.16 * sin(p.x * 14.0));
	}
}
