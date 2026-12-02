#version 300 es
precision highp float;

in vec2 a_position;
in vec2 a_uv;
in vec4 a_color;

uniform mat4 u_mvp;

out vec2 v_uv;
out vec4 v_tint;

void main() {
    gl_Position = u_mvp * vec4(a_position, 0.0, 1.0);
    v_uv = a_uv;
    v_tint = a_color;
}
