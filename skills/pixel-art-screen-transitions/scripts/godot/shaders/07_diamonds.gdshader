shader_type canvas_item;
// Diamonds: the screen is cut into tiles, and a black diamond grows in each one, top left tiles first.
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size = 1.0;
uniform float tile = 12.0;      // game pixels per tile

void fragment() {
	vec2 size = 1.0 / SCREEN_PIXEL_SIZE / pixel_size;
	vec2 p = floor(FRAGCOORD.xy / pixel_size) + 0.5;
	vec2 cell = floor(p / tile);
	vec2 f = (p - cell * tile) / tile - 0.5;                        // -0.5 to 0.5 inside the tile
	vec2 cells = ceil(size / tile);
	float delay = (cell.x + cell.y) / max(cells.x + cells.y - 2.0, 1.0);
	COLOR = vec4(0.0, 0.0, 0.0, abs(f.x) + abs(f.y) < progress * 2.0 - delay ? 1.0 : 0.0);
}
