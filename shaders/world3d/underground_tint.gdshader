shader_type spatial;
// Recolouring underground PBR shader for reused approved crypt/mine atlas pieces (BogOasis3D, S5-13 & S5-14).
// Allows existing cr_* and mi_* pieces to be recoloured cleanly (warm desert sandstone, wet bog slime/moss,
// or dark corrupted obsidian-violet) while receiving directional 5-tap LightGrid lighting, optional top void fade,
// and exact --voxel block-size parity — ZERO edits to shared underground shaders.
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D col_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D nrm_tex : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 tint_hue = vec4(1.0, 1.0, 1.0, 0.0);  // rgb = target hue, a = blend strength (0 = raw, 1 = full recolour)
uniform vec3 ambient_col = vec3(0.05, 0.10, 0.10);
uniform vec3 self_glow = vec3(0.0);
uniform float spec_boost = 0.45;
uniform float fade_top = 0.0;
uniform float void_y0 = 1.96;
uniform float void_y1 = 2.18;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 LUMA = vec3(0.30, 0.59, 0.11);

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = UV;
	vec3 at = world_pos;
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec2 dx = dFdx(UV);
	vec2 dy = dFdy(UV);
	float block = 1.0;

	if (w3_voxel > 0.0) {
		vec3 cell = floor((world_pos - wn * w3_voxel * 0.5) / w3_voxel);
		vec3 d = (cell + 0.5) * w3_voxel - world_pos;
		d -= wn * dot(d, wn);
		at += d;
		float rnd = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
		block = 0.90 + 0.20 * rnd;
	}

	vec3 alb = textureGrad(col_tex, uv, dx, dy).rgb * block;
	if (tint_hue.a > 0.001) {
		float l = max(dot(alb, LUMA), 0.04);
		alb = mix(alb, l * tint_hue.rgb * 1.42, tint_hue.a);
	}
	vec4 nr = textureGrad(nrm_tex, uv, dx, dy);
	float rough = clamp(nr.b, 0.24, 0.96);
	float ao = clamp(nr.a, 0.18, 1.0);

	vec3 t_nrm = vec3(nr.rg * 2.0 - 1.0, 0.0);
	t_nrm.z = sqrt(max(0.0, 1.0 - dot(t_nrm.xy, t_nrm.xy)));
	vec3 vn = normalize(mix(NORMAL, TANGENT * t_nrm.x + BINORMAL * t_nrm.y + NORMAL * t_nrm.z, 0.9));
	vec3 bn_w = normalize((INV_VIEW_MATRIX * vec4(vn, 0.0)).xyz);

	// Directional 5-tap LightGrid lighting (works for green bog light, crimson/violet oasis light, or amber torch!).
	vec2 g_at = at.xz + wn.xz * 0.24;
	vec2 g = (g_at - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
	float in_g = ge.x * ge.y;
	vec2 eps = vec2(1.25 * w3_grid_rect.z, 0.0);
	vec3 l0 = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lpx = texture(w3_grid, clamp(g + eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lnx = texture(w3_grid, clamp(g - eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lpz = texture(w3_grid, clamp(g + eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lnz = texture(w3_grid, clamp(g - eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;

	vec2 grad = vec2(dot(lpx - lnx, LUMA), dot(lpz - lnz, LUMA));
	vec3 l_dir = normalize(vec3(grad.x, max(0.28 * length(grad), 0.14) + 0.35, grad.y));
	float wrap_diff = clamp(dot(bn_w, l_dir) * 0.96 + 0.26, 0.08, 1.48);
	float h_fall = exp(-max(at.y - 1.75, 0.0) * 0.34);
	vec3 direct = l0 * wrap_diff * h_fall;
	direct = direct / (1.0 + dot(direct, LUMA) * 0.36);

	vec3 half_v = normalize(l_dir + TO_CAMERA);
	float spec = pow(max(dot(bn_w, half_v), 0.0), mix(64.0, 14.0, rough)) * (1.0 - rough * 0.65) * spec_boost;
	vec3 shine = (l0 / (1.0 + dot(l0, LUMA) * 0.42)) * spec * h_fall * ao;

	float cool_dir = clamp(dot(bn_w, normalize(vec3(0.30, 0.85, 0.42))) * 0.65 + 0.50, 0.25, 1.35);
	vec3 amb = ambient_col * 1.45 * cool_dir * ao;

	float vis = 1.0;
	if (fade_top > 0.5) {
		float top_fade = smoothstep(void_y0, void_y1, at.y);
		vis = (1.0 - top_fade) * (1.0 - top_fade);
	}

	ALBEDO = alb * vis;
	ROUGHNESS = rough;
	SPECULAR = 0.28;
	NORMAL_MAP = vec3(nr.rg, 1.0);
	EMISSION = (alb * (amb + direct * mix(0.28, 1.0, ao)) + shine + self_glow * (0.65 + 0.35 * sin(TIME * 2.2 + at.x + at.z))) * vis;
}

void light() {
	// Sealed underground chamber.
}
