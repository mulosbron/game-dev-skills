shader_type canvas_item;
render_mode unshaded;

uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size : hint_range(1.0, 32.0) = 1.0;
uniform float block : hint_range(1.0, 16.0) = 2.0;

int bayer_rank(ivec2 cell) {
	int rank = 0;
	for (int bit = 0; bit < 3; bit++) {
		int x = (cell.x >> bit) & 1;
		int y = (cell.y >> bit) & 1;
		int quadrant = 2 * (x ^ y) + y;
		rank = 4 * rank + quadrant;
	}
	return rank;
}

void fragment() {
	ivec2 cell = ivec2(floor(FRAGCOORD.xy / max(pixel_size * block, 1.0)));
	int rank = bayer_rank(cell);
	float threshold = (float(rank) + 0.5) / 64.0;
	float opacity = progress > threshold ? 1.0 : 0.0;
	COLOR = vec4(0.0, 0.0, 0.0, opacity);
}
