#version 330 core
in vec2 v_uv;
out vec4 frag_color;

uniform sampler2D u_tex;
uniform vec4 u_color;

void main() {
    float a = step(0.5, texture(u_tex, v_uv).a) * u_color.a;
    if (a <= 0.0) discard;
    frag_color = vec4(u_color.rgb, a);
}
