shader_type canvas_item;
render_mode unshaded;

uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size : hint_range(1.0, 32.0) = 1.0;
uniform float bar : hint_range(1.0, 64.0) = 8.0;

void fragment() {
	float row = floor(FRAGCOORD.y / max(pixel_size, 1.0));
	float band_height = max(bar, 1.0);
	float opacity = mod(row, band_height) < band_height * progress ? 1.0 : 0.0;
	COLOR = vec4(0.0, 0.0, 0.0, opacity);
}
