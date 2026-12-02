// posterize_dither.gdshader
// Godot 4.x 2D posterize + 4x4 Bayer ordered dithering (sprite or full-screen ColorRect)
shader_type canvas_item;

uniform float levels : hint_range(2.0, 64.0) = 8.0;
uniform float dither_strength : hint_range(0.0, 1.0) = 1.0; // 0.0 = flat posterize

const mat4 BAYER = mat4(
    vec4(0.000, 0.500, 0.125, 0.625),
    vec4(0.750, 0.250, 0.875, 0.375),
    vec4(0.188, 0.688, 0.062, 0.562),
    vec4(0.812, 0.312, 0.938, 0.438)
);

void fragment() {
    vec4 c = COLOR; // Includes texture * modulate
    ivec2 px = ivec2(FRAGCOORD.xy) % 4;
    float d = (BAYER[px.x][px.y] - 0.5) * dither_strength;
    c.rgb = floor((c.rgb + d / levels) * levels + 0.5) / levels;
    COLOR = c;
}
