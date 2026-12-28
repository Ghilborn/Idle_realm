shader_type spatial;
// Underground Gothic Crypt Masonry Shader (S5-12: scripts/world3d/crypt_3d.gd).
// Drives the repo's existing 3D fieldstone_* and castlestone_* kit walls, plinths, corners, buttresses, piers,
// cutaway parapets/stubs, AND true 3D beveled fieldstone/castlestone brick floors directly from the shared library
// texture arrays (library_albedo.png, library_nrm.png) via sculpted face_stone (64) & face_castle (79):
//   - Real directional 5-tap LightGrid gradient bump & bevel lighting catching every 3D brick & mortar joint
//   - Unified ancient dark charcoal-slate gothic stone palette (cold deep indigo shadows vs fiery amber torchlight)
//   - World-space multi-octave masonry weathering (damp slate patches, dusty seams, mossy mortar) preventing tile repeat
//   - Wall-occluded LightGrid room visibility so disconnected outer corridors stay pitch-black #000000
//   - Monotonic upper-wall void fade above ~1.5-cell height (zero hollow wall top edges)
//   - Exact set_lit.gdshader --voxel=0.0625 block-size parity + w3_hero cutout dither.
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec4 w3_hero;

uniform sampler2DArray lib_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray lib_nrm : repeat_enable, filter_linear_mipmap_anisotropic; // RG=normal, B=roughness, A=AO/cavity
uniform bool use_skin = true;
uniform int skin[64];

uniform vec4 stone_hue = vec4(0.38, 0.41, 0.50, 0.92); // ancient cold charcoal-slate gothic crypt stone
uniform vec3 ambient_col = vec3(0.048, 0.096, 0.262);  // deep cool gothic cobalt-indigo shadows
uniform float wall_darken = 1.0;                        // 0.50 on bright-vertex kit walls to match floors & pillars
uniform float force_layer = -1.0;                       // >=0 overrides vertex COLOR.a layer (e.g. sculpted castle stone medallion)
uniform float detail = 1.0;
uniform float fade_top = 0.0;                           // >0 on tall walls: monotonic black void fade above ~1.96m
uniform float void_y0 = 1.96;
uniform float void_y1 = 2.18;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 CAMERA_RIGHT = vec3(0.7071068, 0.0, -0.7071068);
const vec3 CAMERA_UP = vec3(-0.3535534, 0.8660254, -0.3535534);
const float HOLE_R = 4.2;

varying vec3 world_pos;
varying flat float v_eye;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_eye = dot(INV_VIEW_MATRIX[2].xyz, TO_CAMERA) > 0.999 ? 1.0 : 0.0;
}

void fragment() {
	// Pure pitch-black void skirt quads (flagged by COLOR.a >= 0.99 when force_layer < 0)
	if (force_layer < 0.0 && COLOR.a >= 0.99) {
		ALBEDO = vec3(0.0);
		ROUGHNESS = 1.0;
		SPECULAR = 0.0;
		EMISSION = vec3(0.0);
	} else {
		// Hero cutout dither when behind tall crypt masonry walls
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

		float raw_layer = clamp(floor(COLOR.a * 64.0), 0.0, 63.0);
		float layer = force_layer >= 0.0 ? force_layer : (use_skin ? float(skin[int(raw_layer)]) : raw_layer);

		vec2 uv = UV;
		vec3 at = world_pos;
		vec3 wn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
		vec2 dx = dFdx(UV);
		vec2 dy = dFdy(UV);
		float block = 1.0;
		vec3 tilt = vec3(0.0);

		if (w3_voxel > 0.0) {
			// Exact set_lit.gdshader --voxel=0.0625 block-size snapping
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

		vec3 alb = textureGrad(lib_albedo, vec3(uv, layer), dx, dy).rgb * COLOR.rgb * block;
		const vec3 LUMA = vec3(0.30, 0.59, 0.11);
		if (stone_hue.a > 0.0) {
			// Shift warm village stone cleanly into ancient cold charcoal-slate gothic masonry
			alb = mix(alb, dot(alb, LUMA) * stone_hue.rgb * 1.48, stone_hue.a);
		}
		alb *= wall_darken;

		// Multi-octave world-space ancient stone weathering (damp dark slate patches, dusty seams, subtle floor-crevice moss)
		// Breaks large-scale floor/wall repetition naturally without any greenish cast on vertical masonry!
		float macro_a = vnoise(at.xz * 0.28 + vec2(at.y * 0.42, 3.1));
		float macro_b = vnoise(at.xz * 0.84 + vec2(17.4, at.y * 0.80));
		float damp = smoothstep(0.36, 0.78, macro_a * 0.65 + macro_b * 0.35);
		float moss = smoothstep(0.72, 0.92, vnoise(at.xz * 0.58 + vec2(41.2, 9.7))) * smoothstep(0.08, 0.0, at.y);
		alb *= mix(1.22, 0.58, damp);
		alb = mix(alb, alb * vec3(0.80, 0.88, 0.72), moss * 0.22);

		// Darken wall foot slightly for grounded floor-contact crevice occlusion
		if (fade_top > 0.5) {
			alb *= mix(0.60, 1.0, smoothstep(0.0, 0.28, at.y));
		}

		vec4 nr = textureGrad(lib_nrm, vec3(uv, layer), dx, dy);
		float rough = clamp(nr.b - damp * 0.14, 0.30, 0.96);
		float ao = mix(1.0, nr.a, detail);

		// Tangent-space world normal for crisp raking firelight on every 3D brick face & beveled edge
		vec3 t_nrm = vec3(nr.rg * 2.0 - 1.0, 0.0);
		t_nrm.z = sqrt(max(0.0, 1.0 - dot(t_nrm.xy, t_nrm.xy)));
		vec3 vn = normalize(mix(NORMAL, TANGENT * t_nrm.x + BINORMAL * t_nrm.y + NORMAL * t_nrm.z, detail));
		vec3 bn_w = normalize((INV_VIEW_MATRIX * vec4(vn, 0.0)).xyz);
		if (w3_voxel > 0.0) {
			bn_w = normalize(wn + tilt);
		}

		// --- Directional 5-tap LightGrid Illumination (rich fiery amber focal glow vs deep cool gothic blue shadows) ---
		vec2 g_at = at.xz + wn.xz * (fade_top > 0.5 ? 0.36 : 0.08);
		vec2 g = (g_at - w3_grid_rect.xy) * w3_grid_rect.z;
		vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
		float in_grid = ge.x * ge.y;

		vec2 eps = vec2(1.25 * w3_grid_rect.z, 0.0);
		vec3 l0 = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 lpx = texture(w3_grid, clamp(g + eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 lnx = texture(w3_grid, clamp(g - eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 lpz = texture(w3_grid, clamp(g + eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 lnz = texture(w3_grid, clamp(g - eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;

		vec2 grad = vec2(dot(lpx - lnx, LUMA), dot(lpz - lnz, LUMA));
		float g_len = length(grad);
		vec3 l_dir = normalize(vec3(grad.x, max(0.30 * g_len, 0.08) + (fade_top > 0.5 ? clamp(1.06 - at.y, -0.28, 0.55) * 0.28 : 0.40), grad.y));

		float ndl = dot(bn_w, l_dir);
		float wrap_diff = clamp(ndl * 0.98 + 0.24, 0.06, 1.54);
		float h_falloff = exp(-max(at.y - 1.72, 0.0) * 0.36);
		// Luminance-preserving warm torchlight tone-map: keeps pure rich amber-stone hue at high intensities (zero mustard-yellow shift!)
		vec3 warm_raw = l0 * vec3(1.16, 0.78, 0.46) * wrap_diff * h_falloff;
		if (fade_top < 0.5) {  // floors and what stands on them: pools of light with shadows between, not one even brightness
			warm_raw *= 1.12 * dot(l0, LUMA) / (dot(l0, LUMA) + 0.75);
		}
		float warm_lum = dot(warm_raw, LUMA);
		vec3 warm_diff = warm_raw / (1.0 + warm_lum * 0.34);

		// Subtle worn-slate specular glint on beveled brick edges & damp flagstone patches
		vec3 half_v = normalize(l_dir + TO_CAMERA);
		float spec_pow = mix(72.0, 18.0, rough);
		float spec = pow(max(dot(bn_w, half_v), 0.0), spec_pow) * (1.0 - rough * 0.72) * (0.28 + damp * 0.26);
		float l0_lum = dot(l0, LUMA);
		vec3 shine = (l0 * vec3(1.16, 0.84, 0.54) / (1.0 + l0_lum * 0.40)) * spec * h_falloff * ao;

		// Deep cool gothic cobalt-indigo ambient from upper front-left so camera-facing archways & bricks stay sculpted (never black silhouettes!)
		float local_luma = dot(l0, LUMA);
		float room_vis = smoothstep(0.004, 0.070, local_luma);
		float cool_dir = clamp(dot(bn_w, normalize(vec3(0.32, 0.84, 0.44))) * 0.72 + 0.48, 0.28, 1.38);
		vec3 cool_amb = ambient_col * 1.48 * cool_dir * ao * mix(0.45, 1.0, room_vis);

		float fire_luma = dot(warm_diff, LUMA);
		float cool_luma = dot(cool_amb, LUMA);
		float fire_share = fire_luma / (fire_luma + cool_luma * 1.85 + 0.025);
		vec3 cool_tint = vec3(dot(alb, LUMA)) * vec3(0.74, 0.84, 1.10);
		vec3 warm_tint = alb * vec3(1.12, 0.96, 0.84);
		vec3 final_alb = mix(cool_tint, warm_tint, clamp(fire_share * 1.35 + 0.08, 0.0, 1.0));

		vec3 total_lit = cool_amb + warm_diff * mix(0.28, 1.0, ao);
		if (w3_voxel > 0.0) {
			total_lit *= 0.94 + 0.14 * max(dot(bn_w, vec3(-0.35, 0.82, -0.35)), -0.35);
		}

		// Monotonic height fade on tall wall tops into pitch-black subterranean void (zero hollow cut tops!)
		float vis = 1.0;
		if (fade_top > 0.5) {
			float top_fade = smoothstep(void_y0, void_y1, at.y);
			float cut_top = smoothstep(1.86, 2.08, at.y) * smoothstep(0.55, 0.90, wn.y);
			vis = 1.0 - max(top_fade, cut_top);
			vis = vis * vis;
		}
		// Keep unlit disconnected rooms pitch-black while preserving cool shadows inside lit chambers
		vis *= smoothstep(0.001, 0.018, local_luma);

		ALBEDO = final_alb * vis;
		ROUGHNESS = rough;
		SPECULAR = 0.24;
		if (w3_voxel > 0.0) {
			NORMAL = normalize((VIEW_MATRIX * vec4(bn_w, 0.0)).xyz);
		} else {
			NORMAL_MAP = vec3(nr.rg, 1.0);
			NORMAL_MAP_DEPTH = detail;
		}
		EMISSION = (final_alb * total_lit + shine) * vis;
	}
}

void light() {
	// Underground crypts are sealed from outdoor sunlight/moonlight; all lighting comes from EMISSION.
}
