shader_type canvas_item;
// Pixelate: the picture turns into ever bigger blocks (2, 4, 8, 16 game pixels), then black.
// Each block copies one pixel instead of averaging, so no new colors appear.
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size = 1.0;
uniform sampler2D screen : hint_screen_texture, filter_nearest;

void fragment() {
	float k = floor(progress * 6.0);                                // 0 to 4: blocks of 1 to 16, 5 and up: black
	if (k >= 5.0) {
		COLOR = vec4(0.0, 0.0, 0.0, 1.0);
	} else {
		vec2 size = 1.0 / SCREEN_PIXEL_SIZE / pixel_size;
		float b = exp2(k);
		vec2 p = floor(FRAGCOORD.xy / pixel_size);
		vec2 src = min(floor(p / b) * b + floor(b * 0.5), size - 1.0) + 0.5;   // the block's middle pixel
		COLOR = vec4(texture(screen, src * pixel_size * SCREEN_PIXEL_SIZE).rgb, 1.0);
	}
}
