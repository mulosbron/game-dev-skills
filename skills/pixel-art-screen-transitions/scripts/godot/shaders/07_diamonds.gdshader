shader_type canvas_item;
render_mode unshaded;

uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size : hint_range(1.0, 32.0) = 1.0;
uniform float tile : hint_range(1.0, 64.0) = 12.0;

void fragment() {
	float scale = max(pixel_size, 1.0);
	float side = max(tile, 1.0);
	vec2 grid_point = (floor(FRAGCOORD.xy / scale) + 0.5) / side;
	vec2 cell = floor(grid_point);
	vec2 offset = abs(fract(grid_point) - 0.5);
	vec2 grid_size = ceil(1.0 / (SCREEN_PIXEL_SIZE * scale * side));
	float diagonal = max(grid_size.x + grid_size.y - 2.0, 1.0);
	float radius = 2.0 * progress - (cell.x + cell.y) / diagonal;
	float opacity = progress >= 1.0 || offset.x + offset.y < radius ? 1.0 : 0.0;
	COLOR = vec4(0.0, 0.0, 0.0, opacity);
}
