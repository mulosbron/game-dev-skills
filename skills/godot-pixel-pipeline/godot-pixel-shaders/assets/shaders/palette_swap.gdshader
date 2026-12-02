// palette_swap.gdshader
// Godot 4.x 2D palette-swap shader using an Nx1 indexed palette PNG
shader_type canvas_item;

uniform sampler2D palette_tex : source_color, filter_nearest, repeat_disable;

void fragment() {
    vec4 tex = texture(TEXTURE, UV) * COLOR;
    float luma = dot(tex.rgb, vec3(0.299, 0.587, 0.114));
    vec3 swapped = texture(palette_tex, vec2(clamp(luma, 0.0, 1.0), 0.5)).rgb;
    COLOR = vec4(swapped, tex.a);
}
