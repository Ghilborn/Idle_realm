shader_type spatial;
// Black volcanic obsidian crystal shader with pulsing crimson & arcane violet veins (S5-14, BogOasis3D).
// Applied directly onto existing sculpted crystal/stalagmite/peak meshes (mi_crystal_wall_a/b, mi_rock_stalag_a/b, mk_peak_a)
// so sandstone halls appear swallowed by living dark glass — ZERO new detailed models needed.
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform vec3 glass_color : source_color = vec3(0.028, 0.020, 0.042);
uniform vec3 vein_red : source_color = vec3(1.0, 0.12, 0.22);
uniform vec3 vein_violet : source_color = vec3(0.62, 0.16, 1.0);
uniform float pulse_speed = 1.65;
uniform float vein_power = 1.65;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);

varying vec3 world_pos;
varying vec3 world_nrm;
varying flat float seed_phase;
varying flat float red_share;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float n2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x),
		mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	seed_phase = INSTANCE_CUSTOM.x;
	red_share = INSTANCE_CUSTOM.y;
}

void fragment() {
	vec3 at = world_pos;
	vec3 wn = normalize(world_nrm);
	if (w3_voxel > 0.0) {
		at = floor(at / w3_voxel) * w3_voxel + w3_voxel * 0.5;
	}

	// Sharp faceted black volcanic glass micro-facets via triplanar ridge noise.
	float f1 = n2(at.xz * 4.4 + at.y * 2.8);
	float f2 = n2(at.xy * 8.5 - at.z * 6.2);
	float crack = pow(clamp(1.0 - abs(f1 * 2.0 - 1.0), 0.0, 1.0), 8.5);
	float crack2 = pow(clamp(1.0 - abs(f2 * 2.0 - 1.0), 0.0, 1.0), 7.5);

	// Deep slow crimson/violet pulse travelling up the obsidian crystal spires.
	float wave = 0.5 + 0.5 * sin(TIME * pulse_speed - at.y * 2.4 + seed_phase * 6.28318);
	float sub_wave = 0.5 + 0.5 * sin(TIME * (pulse_speed * 1.73) + at.x * 1.4 - at.z * 1.1 + seed_phase * 11.1);
	float pulse = 0.35 + 0.85 * pow(wave, 1.6) + 0.18 * sub_wave;

	// LightGrid illumination (tone-mapped so black volcanic glass NEVER turns pastel white!).
	vec2 g_uv = (at.xz + wn.xz * 0.22 - w3_grid_rect.xy) * w3_grid_rect.z;
	float in_g = step(0.0, g_uv.x) * step(g_uv.x, 1.0) * step(0.0, g_uv.y) * step(g_uv.y, 1.0);
	vec3 lamp_raw = texture(w3_grid, clamp(g_uv, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_g;
	vec3 lamp = lamp_raw / (1.0 + dot(lamp_raw, vec3(0.30, 0.55, 0.15)) * 1.35);

	// Razor-sharp Fresnel volcanic-glass edge reflection on pitch-black obsidian body.
	float ndv = clamp(abs(dot(wn, TO_CAMERA)), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 3.6);
	float facet_spec = pow(max(dot(wn, normalize(vec3(0.42, 0.82, 0.38))), 0.0), 42.0);

	// Blend between deep crimson & arcane violet per crystal cluster + travelling heart glow.
	vec3 vein_col = mix(vein_violet, vein_red, clamp(red_share + 0.22 * sin(at.y * 1.8 - TIME * 1.1), 0.0, 1.0));
	float base_vein = (crack * 0.92 + crack2 * 0.55) * smoothstep(2.2, 0.1, at.y);
	float edge_vein = fres * (0.24 + 0.45 * crack);

	// TRUE BLACK OBSIDIAN: jet-black body (0.015), sharp glossy glass specular, thin pulsing crimson/violet fissures!
	vec3 obs_body = vec3(0.014, 0.010, 0.022);
	vec3 rim_shine = vein_col * edge_vein * (0.38 + 0.62 * pulse);
	vec3 facet_glint = (lamp * 0.58 + vein_col * 0.18) * facet_spec;
	vec3 internal_fire = vein_col * base_vein * pulse * 1.15;

	// Soft top fade above 2.1m so crystal tips blend cleanly into cavern shadow if very tall.
	float top_vis = 1.0 - smoothstep(2.15, 2.55, at.y);

	ALBEDO = obs_body * top_vis;
	ROUGHNESS = 0.08;
	SPECULAR = 0.92;
	EMISSION = (obs_body * (vec3(0.22, 0.12, 0.32) + lamp * 0.45) + rim_shine + facet_glint + internal_fire) * top_vis;
}

void light() {
	// Sealed subterranean cavern; lit strictly via LightGrid + pulsing internal crystal energy.
}
