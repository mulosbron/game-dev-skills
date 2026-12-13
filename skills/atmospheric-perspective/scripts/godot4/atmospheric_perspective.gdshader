shader_type canvas_item;
// Fades a parallax layer toward the sky colour on the same row.
// Python reference: tools/atmospheric_perspective.py (apply_atmospheric_haze).
// hazed_layer.gd fills in sky_rows, art_top and art_bottom.

uniform sampler2D sky_rows : filter_nearest, repeat_disable;  // 1 px wide, one colour per row
uniform float amount : hint_range(0.0, 1.0) = 0.0;     // haze on the whole layer
uniform float mist : hint_range(0.0, 1.0) = 0.0;       // extra toward the bottom of the art
uniform float strength : hint_range(0.0, 1.0) = 1.0;   // global slider
uniform float art_top = 0.0;      // first opaque row of the texture
uniform float art_bottom = 1.0;   // one past the last opaque row

void fragment() {
	vec4 col = texture(TEXTURE, UV);
	float height = 1.0 / TEXTURE_PIXEL_SIZE.y;
	float row = floor(UV.y * height);
	float depth = clamp((row + 0.5 - art_top) / max(art_bottom - art_top, 1.0), 0.0, 1.0);
	float k = strength * clamp(amount + mist * depth, 0.0, 1.0);
	vec3 sky = texture(sky_rows, vec2(0.5, (row + 0.5) / height)).rgb;
	COLOR = vec4(mix(col.rgb, sky, k), col.a);
}
