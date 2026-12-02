#version 300 es
precision highp float;

uniform sampler2D u_index_tex; // R = column (0..255), A = alpha; NEAREST, no mipmaps
uniform sampler2D u_lut_tex;   // width = colors, height = rows; NEAREST, no mipmaps
uniform float u_time_of_day;   // 0 = row 0, 2.5 = halfway row 2..3, wraps at rows

in vec2 v_uv;
in vec4 v_tint;

out vec4 fragColor;

void main() {
    vec4 index = texture(u_index_tex, v_uv);
    int column = int(round(index.r * 255.0));
    int rows = textureSize(u_lut_tex, 0).y;
    float t = mod(u_time_of_day, float(rows));
    int a = int(floor(t));
    int b = (a + 1) % rows;
    vec3 fromCol = texelFetch(u_lut_tex, ivec2(column, a), 0).rgb;
    vec3 toCol   = texelFetch(u_lut_tex, ivec2(column, b), 0).rgb;
    fragColor = vec4(mix(fromCol, toCol, t - float(a)), index.a) * v_tint;
}
