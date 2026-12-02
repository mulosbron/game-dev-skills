shader_type canvas_item;
// Snow on ground and sprites.
// snow_map is the load-time bake (snow_bake.gd or tools/snow_ice_baker.py):
//   R = stage when this pixel gets snow (0 = never, 1..4)
//   G = snow palette tone index (0..4)
// Everything that is not snow yet receives the winter cool light.

uniform sampler2D snow_map : filter_nearest;
uniform int stage = 0;            // stages landed so far: 0 = none
uniform float cool_amount = 0.0;  // 0 = summer light, 1 = full winter light (sprites use 0.8 * winter)
uniform vec3 tones[5];            // snow palette dark to light

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	vec4 m = texture(snow_map, UV);
	vec3 grey = vec3(c.r * 0.30 + c.g * 0.59 + c.b * 0.11);
	vec3 k = (c.rgb * (1.0 - 0.35 * cool_amount) + grey * (0.35 * cool_amount))
		* (1.0 + cool_amount * vec3(-0.12, -0.05, 0.10));
	COLOR = vec4(clamp(k, 0.0, 1.0), c.a);
	int st = int(round(m.r * 255.0));
	if (st > 0 && st <= stage) {
		int tone_idx = clamp(int(round(m.g * 255.0)), 0, 4);
		COLOR.rgb = tones[tone_idx];
	}
}
