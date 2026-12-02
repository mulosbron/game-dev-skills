shader_type canvas_item;
// Iris: a circle of game pixels closes on a point (the player) and opens again around it in the next room.
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size = 1.0;
uniform vec2 center = vec2(0.5);   // where it closes, 0 to 1 across the screen

void fragment() {
	vec2 size = 1.0 / SCREEN_PIXEL_SIZE / pixel_size;              // the screen in game pixels
	vec2 p = floor(FRAGCOORD.xy / pixel_size) + 0.5;              // this game pixel's centre
	vec2 c = center * size;
	float r_max = max(max(length(c), length(c - vec2(size.x, 0.0))),
			max(length(c - vec2(0.0, size.y)), length(c - size)));  // the farthest corner
	COLOR = vec4(0.0, 0.0, 0.0, length(p - c) > (1.0 - progress) * r_max ? 1.0 : 0.0);
}
