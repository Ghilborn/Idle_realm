shader_type spatial;
// Charred / Burned Desert Flora Shader (S5-14, BogOasis3D, v2).
// Applied directly onto the owner's existing high-detail desert models (de_palm_a/b, de_joshua, de_agave,
// de_cactus_barrel/tall using models_desert / models_desert2 texture arrays — ZERO new detailed models!):
// chars bark & fronds into soot-black burned charcoal with weathered ash highlights and live smoldering
// glowing orange-crimson ember fissures crawling up the lower scorched trunks!
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2DArray lib_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray lib_nrm : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 ambient_col = vec3(0.085, 0.045, 0.135);
uniform float char_amount = 0.90;
uniform float ember_height = 2.05;
uniform float ember_strength = 1.45;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 LUMA = vec3(0.30, 0.59, 0.11);

varying vec3 world_pos;
varying flat float foot_y;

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
	foot_y = MODEL_MATRIX[3].y;
}

void fragment() {
	float layer = floor(COLOR.a * 64.0);
	vec2 uv = UV;
	vec3 at = world_pos;
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec2 dx = dFdx(UV);
	vec2 dy = dFdy(UV);
	float block = 1.0;

	if (w3_voxel > 0.0) {
		vec3 cell = floor((world_pos - wn * w3_voxel * 0.5) / w3_voxel);
		at = (cell + 0.5) * w3_voxel;
		block = 0.88 + 0.24 * h21(cell.xz + cell.y * 5.3);
	}

	vec3 raw_alb = textureGrad(lib_albedo, vec3(uv, layer), dx, dy).rgb * COLOR.rgb * block;
	vec4 nr = textureGrad(lib_nrm, vec3(uv, layer), dx, dy);
	float ao = clamp(nr.a, 0.22, 1.0);
	float luma = dot(raw_alb, LUMA);

	// Charred black charcoal wood + pale dusty ash on upward ridges & dead dried frond tips.
	float high = max(at.y - foot_y, 0.0);
	float ash_edge = smoothstep(0.18, 0.52, luma) * (0.45 + 0.55 * max(wn.y, 0.0));
	vec3 char_col = mix(vec3(0.032, 0.026, 0.028), vec3(0.18, 0.14, 0.12), ash_edge);
	// Lower trunk burned darkest black; upper dead palm fronds keep subtle scorched umber tint.
	float burn_k = clamp(char_amount * mix(1.0, 0.78, smoothstep(1.4, 3.8, high)), 0.0, 1.0);
	vec3 alb = mix(raw_alb * vec3(0.65, 0.52, 0.38), char_col, burn_k);

	// Live smoldering orange-crimson ember cracks crawling up the burned trunk & lower bark!
	float f1 = n2(vec2(at.x * 5.8 + at.z * 5.8, at.y * 4.5));
	float f2 = n2(vec2(at.x * 11.2 - at.z * 9.4, at.y * 9.0 + 3.1));
	float crack = pow(clamp(1.0 - abs(f1 * 2.0 - 1.0), 0.0, 1.0), 6.2) * (0.55 + 0.45 * f2);
	float h_ember = smoothstep(ember_height, 0.05, high);
	float pulse = 0.55 + 0.45 * sin(TIME * 3.1 + at.y * 2.8 + at.x * 1.9);
	vec3 ember_glow = mix(vec3(1.15, 0.16, 0.04), vec3(1.65, 0.68, 0.12), smoothstep(0.25, 0.85, crack)) * crack * h_ember * pulse * ember_strength;

	// Directional LightGrid raking illumination so charred silhouettes pop sharply against firelight!
	vec2 g_uv = (at.xz + wn.xz * 0.28 - w3_grid_rect.xy) * w3_grid_rect.z;
	float in_g = step(0.01, g_uv.x) * step(g_uv.x, 0.99) * step(0.01, g_uv.y) * step(g_uv.y, 0.99);
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 l_dir = normalize(vec3(0.35, 0.55, 0.35));
	float wrap = clamp(dot(wn, l_dir) * 0.85 + 0.35, 0.15, 1.35);
	vec3 direct = (l0 * wrap) / (1.0 + dot(l0, LUMA) * 0.35);

	// Grazing warm/violet rim catch along charred bark & palm fronds so they NEVER vanish into black!
	float fres = pow(1.0 - clamp(abs(dot(wn, TO_CAMERA)), 0.0, 1.0), 2.4);
	vec3 rim = (l0 * 0.45 + ambient_col * 1.6) * fres * 0.55;

	ALBEDO = alb;
	ROUGHNESS = clamp(nr.b, 0.45, 0.96);
	SPECULAR = 0.22;
	NORMAL_MAP = vec3(nr.rg, 1.0);
	EMISSION = alb * (ambient_col * 1.45 * ao + direct * mix(0.35, 1.0, ao)) + rim + ember_glow;
}

void light() {
	// Sealed subterranean desert cavern.
}
