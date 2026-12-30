shader_type spatial;
// Sunlit & Corrupted Underground Desert Oasis Water Shader (S5-14, BogOasis3D, v4.1).
// Renders a jewel-like sunlit turquoise-emerald desert oasis pool (matching desert_oasis.jpg)
// with crisp animated underwater sunlight caustics, golden desert sun glints, wet sandy shoreline rim,
// and deep sapphire-teal cenote depths — transitioning smoothly into inky corrupted obsidian-violet
// water catching pulsing crimson & violet reflections where the black crystals erupt!
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform vec3 shallow_col : source_color = vec3(0.025, 0.34, 0.31);
uniform vec3 deep_col : source_color = vec3(0.004, 0.095, 0.165);
uniform vec3 corrupt_col : source_color = vec3(0.012, 0.004, 0.028);
uniform vec2 corrupt_center = vec2(14.55, 11.45);
uniform float corrupt_radius = 2.65;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const mat2 ROT = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));

varying vec3 world_pos;
varying float v_depth;

float snoise(vec2 p) {
	float v = sin(p.x * 1.13 + sin(p.y * 0.91 + 0.6)) * 0.36;
	v += cos(p.y * 1.27 - sin(p.x * 1.07 - 1.1)) * 0.32;
	vec2 q = ROT * p * 1.95 + vec2(2.3, -1.7);
	v += sin(q.x * 1.19 + cos(q.y * 1.31)) * 0.20;
	vec2 r = ROT * q * 1.91 + vec2(-3.1, 4.2);
	v += cos(r.x * 1.11 - sin(r.y * 1.23)) * 0.12;
	return v * 0.5 + 0.5;
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// Vertex COLOR.r carries pre-sampled water depth (water_y - bed_y) from Ground3D heightfield!
	v_depth = COLOR.r;
}

void fragment() {
	vec3 at = world_pos;
	if (w3_voxel > 0.0) {
		at.xz = floor(at.xz / w3_voxel) * w3_voxel + w3_voxel * 0.5;
	}
	float shore_rip = (snoise(at.xz * 1.45 + vec2(TIME * 0.12, -TIME * 0.09)) - 0.5) * 0.032;
	float deep = v_depth + shore_rip;
	if (deep <= 0.002) {
		discard;
	}

	float t = TIME;
	vec2 p1 = at.xz * 2.15 + vec2(t * 0.22, -t * 0.16);
	vec2 p2 = at.xz.yx * 3.45 - vec2(t * 0.18, t * 0.25);
	float w1 = snoise(p1);
	float w2 = snoise(p2);

	vec2 lean = vec2(
		sin(at.x * 5.2 + at.z * 2.6 + t * 1.65) * 0.09 + cos(at.z * 7.8 - at.x * 3.4 - t * 1.35) * 0.055 + (w1 - 0.5) * 0.20,
		cos(at.z * 5.6 - at.x * 2.9 + t * 1.50) * 0.09 + sin(at.x * 7.1 + at.z * 4.0 + t * 1.25) * 0.055 + (w2 - 0.5) * 0.20
	);
	vec3 n = normalize(vec3(lean.x, 1.0, lean.y));
	vec3 refl_dir = reflect(-TO_CAMERA, n);

	// Corrupt gradient: jewel-like sunlit turquoise desert oasis -> inky obsidian-violet near erupting crystals!
	float d_corrupt = length(at.xz - corrupt_center) + (w1 - 0.5) * 0.72;
	float corrupt = 1.0 - smoothstep(corrupt_radius * 0.28, corrupt_radius, d_corrupt);

	float thick = 1.0 - exp(-deep * 3.4);
	vec3 clean_body = mix(shallow_col, deep_col, smoothstep(0.0, 1.0, thick));
	vec3 body = mix(clean_body, corrupt_col, corrupt * 0.90);

	// Rich jewel-like sunlit turquoise-emerald body (matching desert_oasis.jpg) with crisp sky Fresnel!
	vec3 sky_l = max(w3_sky, vec3(0.28, 0.36, 0.46));
	vec3 sun_l = max(w3_sun, vec3(0.95, 0.82, 0.56));
	vec3 col = body * (sky_l * 1.15 + sun_l * 0.62);

	float fres = 0.03 + 0.36 * pow(1.0 - clamp(dot(n, TO_CAMERA), 0.0, 1.0), 3.0);
	col += sky_l * vec3(0.42, 0.78, 0.90) * fres * mix(0.45, 0.18, corrupt);

	// Crisp animated golden underwater sunlight caustics dancing across the turquoise shallows!
	float c1 = snoise(at.xz * 2.75 + vec2(t * 0.28, t * 0.19)) - 0.5;
	float c2 = snoise(at.xz.yx * 2.55 - vec2(t * 0.22, t * 0.24)) - 0.5;
	float caustic = pow(max(1.0 - abs(c1 + c2) * 4.4, 0.0001), 3.2);
	col += sun_l * vec3(0.14, 0.32, 0.28) * caustic * (1.0 - corrupt * 0.85) * exp(-thick * 1.8) * smoothstep(0.02, 0.18, deep);

	// Crisp golden overhead desert sun sparkles on wave crests!
	vec3 sdir = normalize(w3_sun_dir);
	float spec_dot = max(dot(refl_dir, -sdir), 0.0001);
	float glint = pow(spec_dot, 180.0) * 1.25 + pow(spec_dot, 40.0) * 0.18;
	col += sun_l * glint * (1.0 - corrupt * 0.35);

	// Tone-compressed crimson & arcane violet crystal reflections ONLY on sharp water-ripple glints (ZERO milky pink wash!).
	vec2 g_uv = (at.xz + lean * 1.5 - w3_grid_rect.xy) * w3_grid_rect.z;
	float in_g = step(0.0, g_uv.x) * step(g_uv.x, 1.0) * step(0.0, g_uv.y) * step(g_uv.y, 1.0);
	vec3 lamp_raw = texture(w3_grid, clamp(g_uv, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_g;
	float lamp_lum = dot(lamp_raw, vec3(0.30, 0.55, 0.15));
	vec3 lamp_soft = lamp_raw / (1.0 + lamp_lum * 2.4);
	float rip_glint = pow(max(smoothstep(0.42, 0.94, w2), 0.0001), 2.4);
	col += lamp_soft * (0.08 + 0.38 * corrupt) * (0.20 + 0.95 * rip_glint);

	// Soft natural shoreline lap meniscus against the golden desert sand!
	float foam = smoothstep(0.048, 0.005, deep + (w2 - 0.5) * 0.024) * smoothstep(0.42, 0.78, w1) * (1.0 - corrupt * 0.70);
	col = mix(col, vec3(0.76, 0.84, 0.80) * (sky_l * 0.65 + sun_l * 0.48), foam * 0.35);

	ALBEDO = vec3(0.0);
	EMISSION = col;
	ALPHA = clamp(max(mix(0.48, 0.96, thick), foam * 0.55), 0.0, 0.97) * smoothstep(0.002, 0.050, deep);
	ROUGHNESS = 1.0;
}

void light() {
}
