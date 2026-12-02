shader_type canvas_item;
// Bayer dither: whole blocks switch to black one by one, in the order of an 8 x 8 Bayer matrix.
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size = 1.0;   // screen pixels per game pixel (1 with stretch mode "viewport")
uniform float block = 2.0;        // game pixels per dither block

const int BAYER[64] = int[64](
	 0, 32,  8, 40,  2, 34, 10, 42,
	48, 16, 56, 24, 50, 18, 58, 26,
	12, 44,  4, 36, 14, 46,  6, 38,
	60, 28, 52, 20, 62, 30, 54, 22,
	 3, 35, 11, 43,  1, 33,  9, 41,
	51, 19, 59, 27, 49, 17, 57, 25,
	15, 47,  7, 39, 13, 45,  5, 37,
	63, 31, 55, 23, 61, 29, 53, 21);

void fragment() {
	ivec2 b = ivec2(floor(FRAGCOORD.xy / (pixel_size * block)));
	float threshold = (float(BAYER[(b.y % 8) * 8 + b.x % 8]) + 0.5) / 64.0;
	COLOR = vec4(0.0, 0.0, 0.0, progress > threshold ? 1.0 : 0.0);
}
