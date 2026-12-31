shader_type spatial;
// The mist that hangs before a waterfall (WaterFalls): soft cards that face the viewer, rise, drift off and thin out. The sun behind them lights them up, a lamp
// near by colours them. INSTANCE_CUSTOM: its dice, how thick, how fast it rises, how far it drifts.
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform vec4 w3_wind;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform sampler2D noise : filter_linear, repeat_enable;
varying float dice;
varying float age;
varying float much;
varying vec3 at;
void vertex() {
	dice = INSTANCE_CUSTOM.x;
	much = INSTANCE_CUSTOM.y;
	age = fract(TIME * (0.17 + 0.09 * fract(dice * 5.3)) + dice);
	float size = length(MODEL_MATRIX[0].xyz) * (0.45 + 0.85 * sqrt(age));
	vec3 p = MODEL_MATRIX[3].xyz + vec3(w3_wind.x, 0.0, w3_wind.y) * age * INSTANCE_CUSTOM.w + vec3(0.0, INSTANCE_CUSTOM.z * age, 0.0);
	at = p;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], vec4(p, 1.0));
	VERTEX *= size;
}
void fragment() {
	vec2 p = UV - 0.5;
	float soft = smoothstep(0.5, 0.0, length(p));
	vec2 drift = vec2(dice * 3.7, TIME * 0.045 + dice);
	float puff = texture(noise, UV * 0.20 + drift).r * 0.6 + texture(noise, UV * 0.47 + drift * 1.7).g * 0.4;
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	float through = max(dot(vec3(0.6123724, 0.5, 0.6123724), w3_sun_dir), 0.0);
	ALBEDO = vec3(0.0);
	EMISSION = vec3(0.78, 0.84, 0.87) * (w3_sky * 1.12 + w3_sun * (0.34 + 0.40 * through)) + lamp * 0.75;
	ALPHA = clamp(soft * soft * smoothstep(0.26, 0.74, puff + soft * 0.16) * smoothstep(0.0, 0.16, age) * smoothstep(1.0, 0.35, age) * much, 0.0, 1.0);
}
void light() {
}
