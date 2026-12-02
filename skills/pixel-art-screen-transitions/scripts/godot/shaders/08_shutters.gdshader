shader_type canvas_item;
// Shutters: horizontal bars close from the top of each band, one game pixel row at a time.
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size = 1.0;
uniform float bar = 8.0;        // game pixels per band

void fragment() {
	float y = floor(FRAGCOORD.y / pixel_size);
	COLOR = vec4(0.0, 0.0, 0.0, mod(y, bar) < progress * bar ? 1.0 : 0.0);
}
