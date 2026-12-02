#version 330 core
in vec2 v_uv;
out vec4 frag_color;

uniform sampler2D u_tex;
uniform vec2 u_texel_size;
uniform vec4 u_color;

void main() {
    float inside = step(0.5, texture(u_tex, v_uv).a);
    float around = min(
        min(texture(u_tex, v_uv + vec2(u_texel_size.x, 0.0)).a, texture(u_tex, v_uv - vec2(u_texel_size.x, 0.0)).a),
        min(texture(u_tex, v_uv + vec2(0.0, u_texel_size.y)).a, texture(u_tex, v_uv - vec2(0.0, u_texel_size.y)).a)
    );
    float a = inside * (1.0 - step(0.5, around)) * u_color.a;
    if (a <= 0.0) discard;
    frag_color = vec4(u_color.rgb, a);
}
