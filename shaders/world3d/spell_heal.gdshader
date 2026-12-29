shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Sculpted 3D Braided Healing Ribbons & Sacred Cross/Star Motes (CombatFx, S5-22, v3).
// ZERO ground aura! Real 3D spiraled silk-light ribbons wrapping gracefully around the Hero +
// delicate twinkling emerald-gold 4-point sacred cross/star motes drifting softly skyward!
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(1.0, 0.98, 0.82);
uniform vec3 mid_color : source_color = vec3(0.36, 0.92, 0.48);
uniform vec3 edge_color : source_color = vec3(0.12, 0.62, 0.28);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;
instance uniform float mode = 0.0; // 0 = 3D braided ribbon strips, 1 = rising sacred cross/star motes
instance uniform float spread = 1.0;

varying float v_alpha;
varying float v_heat;
varying vec2 v_uv;
varying float v_strip_id;

void vertex() {
	v_uv = UV;
	v_strip_id = COLOR.r;
	if (mode < 0.5) {
		v_alpha = 1.0;
		v_heat = 1.0;
		POSITION = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
	} else {
		vec4 r = INSTANCE_CUSTOM;
		float t = age;
		float u_m = fract(t * (0.58 + 0.36 * r.z) + r.x);
		float env = smoothstep(0.0, 0.14, life_u) * (1.0 - smoothstep(0.70, 1.0, life_u));
		float ang = r.y * 6.2831853 + t * (1.45 + 1.1 * r.z) * (r.w > 0.5 ? 1.0 : -1.0);
		float rad = (0.34 + 0.52 * r.z) * spread * (1.0 - 0.15 * u_m);
		float y = (0.24 + u_m * 2.15) * spread;
		vec3 pos = vec3(cos(ang) * rad, y, sin(ang) * rad);

		float sz = (0.055 + 0.068 * r.w) * spread * (0.76 + 0.30 * sin(t * 7.5 + r.x * 25.0));
		vec4 vp = VIEW_MATRIX * MODEL_MATRIX * vec4(pos, 1.0);
		vp.xy += VERTEX.xy * sz;
		POSITION = PROJECTION_MATRIX * vp;
		VERTEX = vp.xyz;

		float twinkle = 0.65 + 0.35 * sin(t * 12.0 + r.x * 62.8);
		v_alpha = smoothstep(0.0, 0.14, u_m) * (1.0 - smoothstep(0.60, 1.0, u_m)) * twinkle * env;
		v_heat = clamp(0.42 + 0.58 * r.w, 0.0, 1.0);
	}
}

void fragment() {
	if (mode < 0.5) {
		// Real sculpted 3D silk-light ribbon: UV.x = along ribbon (0=bottom -> 1=top), UV.y = across width (0..1)!
		float along = v_uv.x;
		float across = abs(v_uv.y * 2.0 - 1.0);
		float u = clamp(life_u, 0.0, 1.0);

		// Luminous wave sweeps upward along the 3D ribbon from feet to crown!
		float head = clamp(u * 1.45 - v_strip_id * 0.12, 0.0, 1.25);
		float tail = clamp(head - 0.68, -0.2, 1.0);
		if (along > head || along < tail) {
			discard;
		}
		float rel = clamp((along - tail) / max(head - tail, 0.05), 0.0, 1.0);
		float tip_fade = smoothstep(0.0, 0.38, rel) * (1.0 - smoothstep(0.76, 1.0, rel));
		float ribbon_core = exp(-across * across * 11.0);
		float ribbon_edge = (1.0 - smoothstep(0.25, 0.95, across)) * 0.38;
		float shimmer = 0.80 + 0.20 * sin(along * 26.0 - age * 12.0 + v_strip_id * 6.283);
		float fade = smoothstep(0.0, 0.10, u) * (1.0 - smoothstep(0.70, 1.0, u));

		float e = (ribbon_core * 1.15 + ribbon_edge * 0.45) * tip_fade * shimmer * fade;
		vec3 col = mix(edge_color * 1.25, mid_color * 1.65, smoothstep(0.10, 0.55, e));
		col = mix(col, core_color * 2.15, smoothstep(0.65, 1.15, ribbon_core * rel * 1.25));
		ALBEDO = col * e * power;
	} else {
		vec2 p = UV * 2.0 - 1.0;
		float r = length(p);
		if (r >= 1.0) {
			discard;
		}
		// Delicate razor-clean sacred 4-point cross + subtle diamond star halo!
		float cross_h = (1.0 - smoothstep(0.08, 0.18, abs(p.y))) * (1.0 - smoothstep(0.54, 0.84, abs(p.x)));
		float cross_v = (1.0 - smoothstep(0.08, 0.18, abs(p.x))) * (1.0 - smoothstep(0.54, 0.84, abs(p.y)));
		float cross_s = max(cross_h, cross_v);
		float star = exp(-r * r * 14.0) * 0.68;
		float shape = max(cross_s * 1.15, star) * (1.0 - smoothstep(0.76, 1.0, r));
		vec3 col = mix(mid_color * 1.85, core_color * 2.65, smoothstep(0.35, 0.90, v_heat * shape + star));
		ALBEDO = col * shape * v_alpha * power;
	}
}
