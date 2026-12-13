#version 330 core
in vec2 v_uv;
in vec2 v_world_px;
out vec4 frag_color;

uniform sampler2D u_tex;
uniform vec2 u_target;
uniform float u_amount;
uniform float u_clear_radius;
uniform float u_soft;
uniform float u_keep;
uniform float u_art_scale;

const float BAYER[16] = float[](
     0.0,  8.0,  2.0, 10.0,
    12.0,  4.0, 14.0,  6.0,
     3.0, 11.0,  1.0,  9.0,
    15.0,  7.0, 13.0,  5.0
);

void main() {
    float reach = (u_clear_radius + u_soft) * u_amount;
    if (reach > 0.0) {
        float scale = max(u_art_scale, 0.0001);
        vec2 cell = floor(v_world_px / scale);
        float d = distance(cell + 0.5, u_target / scale);
        float solid = u_soft > 0.0 ? clamp((d - reach) / u_soft + 1.0, 0.0, 1.0) : step(reach, d);
        solid = max(solid, u_keep);
        ivec2 bayer_xy = ivec2(mod(cell, 4.0));
        float bayer_step = (BAYER[bayer_xy.y * 4 + bayer_xy.x] + 0.5) / 16.0;
        if (solid <= bayer_step) {
            discard;
        }
    }
    frag_color = texture(u_tex, v_uv);
}
