shader_type spatial;
// AAA Underground PBR Shader for reworked Google Colab mine assets (mi_torch_wall, mi_rail_straight, mi_rail_turn).
// Matches set_lit.gdshader & cave.gdshader lighting: LightGrid warm torchlight + cool underground ambient +
// 1024px tangent-space normal/roughness/AO + forged-iron specular glint + --voxel=0.0625 support.
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec4 w3_hero;

uniform sampler2D col_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D nrm_tex : filter_linear_mipmap_anisotropic, repeat_disable; // RG=normal, B=roughness, A=AO
uniform vec3 ambient_col = vec3(0.068, 0.108, 0.202);
uniform float detail = 1.0;
uniform float spec_boost = 0.55;
uniform float ember_glow = 0.0; // >0 on mi_torch_wall so hot red-orange coal cracks in the brazier cup glow warmly!
uniform float shadow_floor = 0.0; // >0 only on crypt props so shadowed floor medallions stay visible in cool slate!
uniform float fade_top = 0.0; // >0 on crypt wall accents & interior archways: matches crypt_stone.gdshader top fade!
uniform float void_y0 = 1.50;
uniform float void_y1 = 1.68;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 CAMERA_RIGHT = vec3(0.7071068, 0.0, -0.7071068);
const vec3 CAMERA_UP = vec3(-0.3535534, 0.8660254, -0.3535534);
const float HOLE_R = 4.2;

varying vec3 world_pos;
varying flat float v_eye;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_eye = dot(INV_VIEW_MATRIX[2].xyz, TO_CAMERA) > 0.999 ? 1.0 : 0.0;
}

void fragment() {
	if (fade_top > 0.5 && w3_hero.w > 0.0 && v_eye > 0.5 && world_pos.y > w3_hero.y + 0.45) {
		vec3 d_hero = world_pos - w3_hero.xyz - vec3(0.0, 0.9, 0.0);
		if (dot(d_hero, TO_CAMERA) > 0.35) {
			float dist2 = length(vec2(dot(d_hero, CAMERA_RIGHT), dot(d_hero, CAMERA_UP)));
			float hole_off = 0.92 * (1.0 - smoothstep(0.75, 1.0, dist2 / HOLE_R));
			if (hole_off > 0.01) {
				const float BAYER[16] = {0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0};
				int px = int(FRAGCOORD.x) % 4;
				int py = int(FRAGCOORD.y) % 4;
				if ((BAYER[py * 4 + px] + 0.5) / 16.0 < hole_off) {
					discard;
				}
			}
		}
	}
	vec2 uv = UV;
	vec3 at = world_pos;
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec2 dx = dFdx(UV);
	vec2 dy = dFdy(UV);
	float block = 1.0;
	vec3 tilt = vec3(0.0);

	if (w3_voxel > 0.0) {
		vec3 cell = floor((world_pos - wn * w3_voxel * 0.5) / w3_voxel);
		vec3 d = (cell + 0.5) * w3_voxel - world_pos;
		d -= wn * dot(d, wn);
		vec3 px = dFdx(world_pos);
		vec3 py = dFdy(world_pos);
		float xx = dot(px, px);
		float xy = dot(px, py);
		float yy = dot(py, py);
		float det = max(xx * yy - xy * xy, 1e-12);
		float dpx = dot(d, px);
		float dpy = dot(d, py);
		vec2 k = vec2(yy * dpx - xy * dpy, xx * dpy - xy * dpx) / det;
		uv += dx * k.x + dy * k.y;
		at += d;
		float rnd = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
		vec3 q = -d / (w3_voxel * 0.5);
		float edge = max(abs(q.x), max(abs(q.y), abs(q.z)));
		block = (0.90 + 0.20 * rnd) * mix(1.0, 0.72, smoothstep(0.70, 0.98, edge));
		tilt = q * smoothstep(0.55, 1.0, edge) * 0.5;
	}

	vec3 alb = textureGrad(col_tex, uv, dx, dy).rgb * block;
	vec4 nr = textureGrad(nrm_tex, uv, dx, dy);
	float rough = clamp(nr.b, 0.20, 0.96);
	float ao = mix(1.0, nr.a, detail);

	// Tangent-space world normal for crisp raking torchlight specular on rusted iron rails & forged torch bands
	vec3 t_nrm = vec3(nr.rg * 2.0 - 1.0, 0.0);
	t_nrm.z = sqrt(max(0.0, 1.0 - dot(t_nrm.xy, t_nrm.xy)));
	vec3 vn = normalize(mix(NORMAL, TANGENT * t_nrm.x + BINORMAL * t_nrm.y + NORMAL * t_nrm.z, detail));
	vec3 bn_w = normalize((INV_VIEW_MATRIX * vec4(vn, 0.0)).xyz);

	// Sample live LightGrid slightly forward of surface normal so wall torches & rails catch warm directional light
	vec2 g = (at.xz + bn_w.xz * 0.35 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
	vec3 lamp = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * ge.x * ge.y;

	// Approximate light gradient in LightGrid so rails & torch sconces get real directional highlight & iron gleam!
	float hstep = max(0.008, w3_grid_rect.z * 0.85);
	float lx1 = dot(texture(w3_grid, clamp(g + vec2(hstep, 0.0), vec2(0.01), vec2(0.99))).rgb, vec3(0.3, 0.6, 0.1));
	float lx0 = dot(texture(w3_grid, clamp(g - vec2(hstep, 0.0), vec2(0.01), vec2(0.99))).rgb, vec3(0.3, 0.6, 0.1));
	float lz1 = dot(texture(w3_grid, clamp(g + vec2(0.0, hstep), vec2(0.01), vec2(0.99))).rgb, vec3(0.3, 0.6, 0.1));
	float lz0 = dot(texture(w3_grid, clamp(g - vec2(0.0, hstep), vec2(0.01), vec2(0.99))).rgb, vec3(0.3, 0.6, 0.1));
	vec3 ldir = normalize(vec3(lx1 - lx0, 0.65, lz1 - lz0));

	float ndl = 0.42 + 0.58 * max(dot(bn_w, ldir), 0.0);
	vec3 view_w = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 half_v = normalize(ldir + view_w);
	// Low roughness (<= 0.36) marks forged steel rail heads vs rough matte wood sleepers (0.92) & torch wood (0.42)!
	float is_metal = 1.0 - smoothstep(0.24, 0.36, rough);
	float fres = pow(1.0 - max(dot(bn_w, view_w), 0.0), 3.0);
	float spec_pow = mix(14.0, 110.0, is_metal);
	float spec = pow(max(dot(bn_w, half_v), 0.0), spec_pow) * 1.45 * is_metal * spec_boost;

	// Dark oil-forged gunmetal iron catches crisp neutral-steel specular gleam; timber stays rich warm matte oak!
	// Mask ambient by wall-occluded local LightGrid luma so disconnected unlit corridors melt into pitch-black!
	float raw_l = dot(lamp, vec3(0.3, 0.6, 0.1));
	float local_l = raw_l > 0.0012 ? max(raw_l, shadow_floor) : 0.0;
	float room_vis = smoothstep(0.025, 0.14, local_l);
	vec3 amb = ambient_col * (0.68 + 0.38 * max(bn_w.y, -0.25)) * ao * room_vis;
	vec3 diff_alb = mix(alb, alb * vec3(0.48, 0.50, 0.54), is_metal);
	vec3 metal_env = ambient_col * vec3(0.32, 0.38, 0.50) * (0.25 + 0.75 * fres) * is_metal * ao * room_vis;
	float prop_vis = smoothstep(0.010, 0.075, local_l);
	vec3 lit = (amb + lamp * ndl * ao) * prop_vis;
	vec3 shine = (lamp * vec3(0.88, 0.92, 0.98) * spec + metal_env) * ao * prop_vis;

	// Subtle glowing ember cores nestled inside the torch brazier cup
	vec3 ember = vec3(0.0);
	if (ember_glow > 0.001) {
		float hot = smoothstep(0.14, 0.45, alb.r - alb.b * 1.8) * smoothstep(0.18, 0.42, alb.r);
		ember = vec3(2.8, 0.85, 0.12) * hot * ember_glow;
	}

	float vis = 1.0;
	if (fade_top > 0.5) {
		float top_fade = smoothstep(void_y0, void_y1, at.y);
		float cut_top = smoothstep(1.38, 1.58, at.y) * smoothstep(0.55, 0.90, wn.y);
		vis = 1.0 - max(top_fade, cut_top);
		vis = vis * vis;
	}

	ALBEDO = diff_alb * vis;
	ROUGHNESS = rough;
	SPECULAR = 0.55 * is_metal;
	if (w3_voxel > 0.0) {
		NORMAL = normalize((VIEW_MATRIX * vec4(normalize(wn + tilt), 0.0)).xyz);
		lit *= 1.0 + dot(tilt, vec3(-0.35, 0.8, -0.35));
	} else {
		NORMAL_MAP = vec3(nr.rg, 1.0);
		NORMAL_MAP_DEPTH = detail;
	}
	EMISSION = (diff_alb * lit + shine + ember) * vis;
}
