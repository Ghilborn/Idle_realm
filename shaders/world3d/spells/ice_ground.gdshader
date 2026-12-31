shader_type spatial;
// The ground the Frost Wave leaves: clear blue ice with cracks and needles of frost, white at its rim. It melts from the rim inwards.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
#include "res://shaders/world3d/spells/frost.gdshaderinc"
uniform sampler2D frost : filter_linear_mipmap, repeat_enable;
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
instance uniform float age = 0.0;
varying vec3 at;
varying vec2 spot;
uniform vec3 middle = vec3(0.0);
uniform float thin = 0.0;  // 1: only rime, the ground shows through

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	spot = VERTEX.xz;
}

void fragment() {
	float along = UV.x * (reach + 2.4) - 0.6;
	float across = (UV.y - 0.5) * (wide + 2.6);
	if (ring > 0.5) {
		along = length(spot - middle.xz);
		across = 0.0;
	}
	vec2 rough_ = blocks(spot, 1.0);
	float t = age - start - (max(along, 0.0) + (texture(flow, rough_ * 0.45).r - 0.5) * 1.4 + (ring > 0.5 ? 0.35 : 1.0)) / speed;  // (its front is torn)
	if (t < 0.0) {
		discard;
	}
	vec2 p = blocks(spot, 1.0);
	float n = texture(flow, p * 0.17).r, n2 = texture(flow, p * 0.55 + 0.3).r;
	float ragged = (n - 0.5) * 0.95 + (n2 - 0.5) * 0.35;
	float half_ = wide * 0.5 * mix(0.35, 1.0, smoothstep(-0.2, reach * 0.42, along)) * (1.0 + 0.16 * sin(along * 1.9 + n * 5.0) * sign(across + 0.001));  // (a fan, not a carpet)
	half_ *= 1.0 - 0.55 * smoothstep(reach * 0.72, reach + 1.0, along);
	float inside = (ring > 0.5 ? reach + 0.35 - along : min(half_ + 0.30 - abs(across), min(along * 1.6 - 0.35, reach + 0.75 - along - 1.3 * pow(across / (wide * 0.5), 2.0)))) + ragged;
	if (ring < 0.5) {  // a tongue of ice, narrow where it begins; its rim is torn, with needles that run out over the stones
		float u = clamp(along / (reach + 0.4), -0.2, 1.2);
		float breadth = wide * 0.5 * (0.30 + 0.85 * smoothstep(-0.05, 0.55, u)) * sqrt(max(1.0 - pow(max(u - 0.62, 0.0) / 0.42, 2.0), 0.0));
		float n3 = texture(flow, p * 0.33 + 0.6).r;
		float needles = texture(frost, p * 0.42 + 0.2).g;
		inside = min(breadth + 0.15 - abs(across + 0.35 * sin(along * 0.9 + 1.0) * 0.6), along * 1.2 + 0.1) + (n - 0.5) * 1.5 + (n3 - 0.5) * 1.3 + (n2 - 0.5) * 0.5 + needles * 0.45 - 0.05;
		inside = min(inside, 6.0 * min(min(UV.y, 1.0 - UV.y), min(UV.x, 1.0 - UV.x)) * 2.0);
	}
	inside -= 0.55 * exp(-t * 7.0);  // it creeps out from the middle
	float melt = smoothstep(melts - 0.7, melts + 0.7, age);
	inside -= melt * (1.6 + 0.8 * n);
	float lies = smoothstep(0.0, 0.10, inside);
	if (lies <= 0.0) {
		discard;
	}
	vec3 e = normalize((INV_VIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz);
	vec4 top = texture(frost, p * 0.30);
	vec2 deep = p * 0.30 - e.xz * 0.045 * (0.6 + top.b);  // the cracks lie under the surface
	vec4 under = texture(frost, deep);
	vec4 near = texture(frost, p * 0.85 + 0.37);
	vec3 light = calm(light_at(at)) * 1.15;
	float rim = 1.0 - smoothstep(0.0, 0.42, inside);
	float snow = clamp(rim * (0.45 + 0.75 * near.g + 0.3 * n2) + smoothstep(0.42, 0.85, n * 0.7 + near.b * 0.4) * 0.55, 0.0, 1.0);
	float young = exp(-t * 3.2);
	vec3 ice = mix(low * 0.85, mid, under.b * 0.55 + 0.20) * (0.16 + 0.55 * light);
	ice += mix(mid, hot, 0.6) * (under.r * 0.16 + near.r * 0.10) * (0.20 + 0.65 * light);
	ice += hot * (near.g * 0.22 + top.g * 0.12) * (0.2 + light);
	// it shines: the sheet is not flat
	vec3 nrm = normalize(vec3(dFdx(top.a), 0.0, dFdy(top.a)) * 3.0 + vec3((near.a - 0.5) * 0.5, 1.0, (top.a - 0.5) * 0.5));
	float shine = pow(clamp(dot(reflect(-e, nrm), normalize(vec3(-0.35, 0.85, 0.30))), 0.0, 1.0), 40.0);
	ice += hot * shine * 0.65 * (0.25 + light);
	ice = mix(ice, hot * (0.20 + 0.85 * light), snow * 0.85);
	ice += (mid * 1.1 + hot * under.r * 0.8) * young;  // it glows while it freezes
	lies = mix(lies, lies * smoothstep(0.0, 0.9, inside) * (1.0 - 0.75 * smoothstep(0.15, 0.9, t)), thin);
	float a = lies * mix(mix(0.80, 0.94, snow), clamp(0.10 + 0.75 * snow * (0.3 + near.g + top.g * 0.6), 0.0, 0.8), thin);
	ALBEDO = ice * a;
	ALPHA = a;
	PREMUL_ALPHA_FACTOR = 1.0;
}
