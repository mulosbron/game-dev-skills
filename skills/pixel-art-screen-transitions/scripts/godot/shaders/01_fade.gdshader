shader_type canvas_item;
// Fade: every pixel blends toward black. On a ColorRect that covers the screen.
uniform float progress : hint_range(0.0, 1.0) = 0.0;   // 0 shows the game, 1 is all black

void fragment() {
	COLOR = vec4(0.0, 0.0, 0.0, progress);
}
